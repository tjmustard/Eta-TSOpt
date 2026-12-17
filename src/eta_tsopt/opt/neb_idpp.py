"""IDPP path seeding and the climbing-image NEB (mission 5.5, 5.6 and 5.8).

The image-dependent pair potential (IDPP) of Smidstrup, Pedersen, Stokbro and Jonsson, J. Chem.
Phys. 2014, 140, 214106, replaces the energy surface with a sum over atom pairs of the squared
mismatch between each current distance and a target distance interpolated linearly between the
reactant and the product. No calculator is called. There are two ways to relax it:

- ``IDPPInterpolator`` minimises each interior image on its own, by L-BFGS-B started from the linear
  interpolation (per-image IDPP). It only removes collisions and claims no smoothness.
- ``IDPPBandInterpolator`` relaxes the images together as a nudged elastic band (band IDPP). It is
  the default of ``idpp_seed``, which falls back to the per-image path when the band does not
  converge.

``ClimbingImageNEB`` then takes such a seed to a climbing-image NEB on the real surface
(Henkelman, Uberuaga and Jonsson, J. Chem. Phys. 2000, 113, 9901), and ``find_ts_b1`` hands its
climbing image to the P-RFO and the IRC check.

The end points are superposed with the proper rotation of Kabsch, Acta Cryst. 1976, A32, 922.
Everything is in Angstrom.
"""

import multiprocessing
import pickle
import time
from collections.abc import Callable, Sequence
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import minimize  # type: ignore[import-untyped]  # no stubs; none may be added

from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.coords.base import CoordinateSystem
from eta_tsopt.errors import CalculatorError
from eta_tsopt.opt.irc import IRCVerifier, kabsch_rmsd
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.traj import TrajectoryRecorder
from eta_tsopt.types import Molecule, TSResult
from eta_tsopt.units import HARTREE_EV

Vector = NDArray[np.float64]

K_IMAGES: Final = 9
"""Default number of interior images."""

IDPP_GTOL: Final = 1e-6
"""Convergence threshold on the gradient of the IDPP objective S, Angstrom^-3."""

IDPP_MAXITER: Final = 2000
"""Most L-BFGS-B iterations per image."""

# An image whose linear start has a pair closer than this is nudged off the collision first.
_COINCIDENT: Final = 1e-3
_NUDGE: Final = 1e-2
# The same endpoints within this RMSD are one structure, Angstrom.
_IDENTICAL: Final = 1e-8
# Floor on a distance in S, so a line-search probe at a collision stays finite.
_D_FLOOR: Final = 1e-12


def _as_coords(x: ArrayLike, name: str) -> NDArray[np.float64]:
    """Return ``x`` as a finite ``(N, 3)`` float array, or raise ``ValueError``."""
    a = np.array(x, dtype=np.float64)
    if a.size == 0 or a.size % 3 != 0 or a.ndim not in (1, 2) or (a.ndim == 2 and a.shape[1] != 3):
        raise ValueError(f"{name} must have shape (N, 3) or (3N,), got {a.shape}")
    if not np.all(np.isfinite(a)):
        raise ValueError(f"{name} holds a non-finite value")
    return a.reshape(-1, 3)


def kabsch_align(mobile: ArrayLike, reference: ArrayLike) -> NDArray[np.float64]:
    """Superpose ``mobile`` on ``reference`` by the best translation and proper rotation.

    The centroids are unweighted, and the rotation has determinant +1, so a mirror image is not
    reflected onto its partner (Kabsch, Acta Cryst. 1976, A32, 922).

    Args:
        mobile: Coordinates to move, shape ``(N, 3)`` or ``(3N,)``.
        reference: Coordinates of the same atoms in the same order.

    Returns:
        The moved coordinates, shape ``(3N,)``, Angstrom.

    Raises:
        ValueError: The shapes differ, or a value is not finite.
    """
    p = _as_coords(mobile, "mobile")
    q = _as_coords(reference, "reference")
    if p.shape != q.shape:
        raise ValueError(f"mobile {p.shape} and reference {q.shape} differ in shape")
    pc = p - p.mean(axis=0)
    qc = q - q.mean(axis=0)
    u, _, vt = np.linalg.svd(pc.T @ qc)
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    moved = pc @ (u @ vt) + q.mean(axis=0)
    return np.asarray(moved.reshape(-1), dtype=np.float64)


def _pair_distances(x: Vector, ii: NDArray[np.intp], jj: NDArray[np.intp]) -> Vector:
    pos = x.reshape(-1, 3)
    return np.asarray(np.linalg.norm(pos[ii] - pos[jj], axis=1), dtype=np.float64)


def _idpp_objective(
    x: Vector, target: Vector, ii: NDArray[np.intp], jj: NDArray[np.intp]
) -> tuple[float, Vector]:
    """Return ``S(x) = sum_{i<j} d^-4 (r - d)^2`` and its analytic gradient.

    ``d`` is the current pair distance and ``r`` the interpolated target. The gradient
    differentiates the weight ``d^-4`` as well:
    ``dS/dd = -2 d^-4 (r - d) - 4 d^-5 (r - d)^2``, chained through ``dd/dx``.
    """
    pos = x.reshape(-1, 3)
    diff = pos[ii] - pos[jj]
    d = np.maximum(np.linalg.norm(diff, axis=1), _D_FLOOR)
    gap = target - d
    s = float(np.sum(d**-4 * gap**2))
    ds_dd = -2.0 * d**-4 * gap - 4.0 * d**-5 * gap**2
    pair_grad = (ds_dd / d)[:, None] * diff
    grad = np.zeros_like(pos)
    np.add.at(grad, ii, pair_grad)
    np.add.at(grad, jj, -pair_grad)
    return s, grad.reshape(-1)


@dataclass(frozen=True, eq=False)
class IDPPPath:
    """An IDPP path between two structures, end points included.

    Attributes:
        path: Shape ``(K + 2, 3N)``, read-only, Angstrom. Row 0 is the reactant exactly as given
            (flattened), row ``K + 1`` the product superposed on it, and rows ``1..K`` the
            minimised images.
        converged: Per interior image, whether L-BFGS-B reported success.
        n_iter: Per interior image, the iterations it took.
        perturbed_images: The 1-based images whose linear start was nudged off a collision.
        max_adjacent_rmsd_ratio: The largest RMSD between neighbouring rows, over the mean spacing
            ``RMSD(row 0, row K + 1) / (K + 1)``. 1.0 is a perfectly even path.
    """

    path: Vector
    converged: tuple[bool, ...]
    n_iter: tuple[int, ...]
    perturbed_images: tuple[int, ...]
    max_adjacent_rmsd_ratio: float


class IDPPInterpolator:
    """Seed a reaction path with K interior images from the IDPP objective, with no calculator."""

    def __init__(
        self,
        n_images: int = K_IMAGES,
        *,
        gtol: float = IDPP_GTOL,
        maxiter: int = IDPP_MAXITER,
        seed: int = 0,
    ) -> None:
        """Set the number of interior images and the per-image solver limits.

        Args:
            n_images: Interior images K, an int of at least 1.
            gtol: Gradient threshold of S, positive, Angstrom^-3.
            maxiter: L-BFGS-B iteration limit per image, an int of at least 1.
            seed: Base of the seeds of the collision nudges (image m uses ``seed + m``).

        Raises:
            ValueError: An argument is out of range.
        """
        if isinstance(n_images, bool) or not isinstance(n_images, int) or n_images < 1:
            raise ValueError(f"n_images must be an int >= 1, got {n_images!r}")
        if isinstance(maxiter, bool) or not isinstance(maxiter, int) or maxiter < 1:
            raise ValueError(f"maxiter must be an int >= 1, got {maxiter!r}")
        if not (gtol > 0.0 and np.isfinite(gtol)):
            raise ValueError(f"gtol must be a positive number, got {gtol!r}")
        self.n_images = n_images
        self.gtol = float(gtol)
        self.maxiter = maxiter
        self.seed = seed

    def interpolate(self, x_r: ArrayLike, x_p: ArrayLike) -> IDPPPath:
        """Return the IDPP path from ``x_r`` to ``x_p``.

        Args:
            x_r: Reactant coordinates, shape ``(3N,)`` or ``(N, 3)``, N at least 2, Angstrom.
            x_p: Product coordinates of the same atoms in the same order.

        Returns:
            The path; a non-converged image is kept and flagged, never raised.

        Raises:
            ValueError: The end points are not finite, differ in shape, hold fewer than two atoms,
                or are the same structure (RMSD below 1e-8 Angstrom after alignment).
        """
        r = _as_coords(x_r, "x_r")
        p = _as_coords(x_p, "x_p")
        if r.shape != p.shape:
            raise ValueError(f"x_r {r.shape} and x_p {p.shape} differ in shape")
        n_atoms = r.shape[0]
        if n_atoms < 2:
            raise ValueError("at least two atoms are required")
        xr = r.reshape(-1)
        xp = kabsch_align(p, r)
        if kabsch_rmsd(xr, xp) < _IDENTICAL:
            raise ValueError("identical end points")

        k = self.n_images
        ii, jj = np.triu_indices(n_atoms, k=1)
        r_react = _pair_distances(xr, ii, jj)
        r_prod = _pair_distances(xp, ii, jj)

        path = np.empty((k + 2, xr.size), dtype=np.float64)
        path[0] = xr
        path[k + 1] = xp
        converged: list[bool] = []
        n_iter: list[int] = []
        perturbed: list[int] = []
        for m in range(1, k + 1):
            xi = m / (k + 1)
            target = (1.0 - xi) * r_react + xi * r_prod
            start = (1.0 - xi) * xr + xi * xp
            if np.min(_pair_distances(start, ii, jj)) < _COINCIDENT:
                u = np.random.default_rng(self.seed + m).standard_normal(xr.size)
                start = start + _NUDGE * u / np.linalg.norm(u)
                perturbed.append(m)
            res = minimize(
                _idpp_objective,
                start,
                args=(target, ii, jj),
                jac=True,
                method="L-BFGS-B",
                options={"gtol": self.gtol, "maxiter": self.maxiter},
            )
            path[m] = res.x
            converged.append(bool(res.success))
            n_iter.append(int(res.nit))

        spacing = kabsch_rmsd(path[0], path[k + 1]) / (k + 1)
        worst = max(kabsch_rmsd(path[i], path[i + 1]) for i in range(k + 1))
        path.setflags(write=False)
        return IDPPPath(
            path=path,
            converged=tuple(converged),
            n_iter=tuple(n_iter),
            perturbed_images=tuple(perturbed),
            max_adjacent_rmsd_ratio=float(worst / spacing),
        )


# ---------------------------------------------------------------------------------------------
# Band IDPP (OPR.0.4.0.6, TJ's Q5-A): the images relaxed together, with the per-image fallback.
# ---------------------------------------------------------------------------------------------

BAND_K_SPRING: Final = 1.0
"""Spring constant of the band, Angstrom^-4 (V_IDPP: Angstrom^-2, its gradient: Angstrom^-3)."""

BAND_FTOL: Final = 1e-3
"""Convergence threshold on the largest force component of the band, Angstrom^-3."""

BAND_MAXITER: Final = 2000
"""Most FIRE iterations of the band."""

BAND_MAX_MOVE: Final = 0.05
"""Largest move of any atom in one FIRE iteration, Angstrom."""

# FIRE constants of Bitzek, Koskinen, Gahler, Moseler, Gumbsch, Phys. Rev. Lett. 2006, 97, 170201.
_FIRE_DT0: Final = 0.05
_FIRE_DT_MAX: Final = 0.5
_FIRE_ALPHA0: Final = 0.1
_FIRE_N_MIN: Final = 5
_FIRE_F_INC: Final = 1.1
_FIRE_F_DEC: Final = 0.5
_FIRE_F_ALPHA: Final = 0.99

IDPP_SEED_METHODS: Final = ("band", "per_image")
"""The two ways ``idpp_seed`` can produce its path."""


def _validate_endpoints(x_r: ArrayLike, x_p: ArrayLike) -> tuple[Vector, Vector, int]:
    """Check the end points as ``IDPPInterpolator.interpolate`` does; return ``(xr, xp', N)``."""
    r = _as_coords(x_r, "x_r")
    p = _as_coords(x_p, "x_p")
    if r.shape != p.shape:
        raise ValueError(f"x_r {r.shape} and x_p {p.shape} differ in shape")
    n_atoms = r.shape[0]
    if n_atoms < 2:
        raise ValueError("at least two atoms are required")
    xr = r.reshape(-1)
    xp = kabsch_align(p, r)
    if kabsch_rmsd(xr, xp) < _IDENTICAL:
        raise ValueError("identical end points")
    return xr, xp, n_atoms


def _adjacent_rmsd_ratio(path: Vector) -> float:
    """The largest RMSD between neighbouring rows over the mean spacing, as ``IDPPPath`` defines."""
    k = path.shape[0] - 2
    spacing = kabsch_rmsd(path[0], path[k + 1]) / (k + 1)
    worst = max(kabsch_rmsd(path[i], path[i + 1]) for i in range(k + 1))
    return float(worst / spacing)


def _improved_tangent(
    x_prev: Vector, x_here: Vector, x_next: Vector, e_prev: float, e_here: float, e_next: float
) -> Vector:
    """The normalised improved tangent of Henkelman and Jonsson, J. Chem. Phys. 2000, 113, 9978."""
    t_plus = x_next - x_here
    t_minus = x_here - x_prev
    if e_next > e_here > e_prev:
        t = t_plus
    elif e_next < e_here < e_prev:
        t = t_minus
    else:
        hi = max(abs(e_next - e_here), abs(e_prev - e_here))
        lo = min(abs(e_next - e_here), abs(e_prev - e_here))
        t = t_plus * hi + t_minus * lo if e_next > e_prev else t_plus * lo + t_minus * hi
    norm = float(np.linalg.norm(t))
    if norm == 0.0:
        # Flat energy (for example a path already on V_IDPP = 0): use the central difference.
        t = t_plus + t_minus
        norm = float(np.linalg.norm(t))
    return np.asarray(t / norm, dtype=np.float64) if norm > 0.0 else np.zeros_like(t)


@dataclass(frozen=True, eq=False)
class IDPPBandPath:
    """A band-IDPP path between two structures, end points included.

    Attributes:
        path: Shape ``(K + 2, 3N)``, read-only, Angstrom. Row 0 is the reactant exactly as given
            (flattened) and row ``K + 1`` the product superposed on it.
        converged: Whether the largest force component fell below ``ftol`` within ``maxiter``.
        n_iter: The FIRE iterations taken (0 when the start already satisfied the threshold).
        fmax: The largest force component over the interior images at the end, Angstrom^-3.
        perturbed_images: The 1-based images whose linear start was nudged off a collision.
        max_adjacent_rmsd_ratio: As ``IDPPPath``: 1.0 is a perfectly even path.
    """

    path: Vector
    converged: bool
    n_iter: int
    fmax: float
    perturbed_images: tuple[int, ...]
    max_adjacent_rmsd_ratio: float


class IDPPBandInterpolator:
    """Relax K interior images together on their own IDPP surfaces, with no calculator.

    The band IDPP of Smidstrup, Pedersen, Stokbro and Jonsson, J. Chem. Phys. 2014, 140, 214106:
    image m sits on its own V_IDPP surface ``S_m``, the images feel the nudged-elastic-band force
    (the improved tangent of Henkelman and Jonsson, J. Chem. Phys. 2000, 113, 9978, the
    perpendicular part of ``-grad S_m`` and a spring along the tangent), and the band moves by FIRE
    (Bitzek et al., Phys. Rev. Lett. 2006, 97, 170201). Convergence counts the spring force, so a
    converged band is also evenly spaced. A band that does not converge is returned and flagged.
    """

    def __init__(
        self,
        n_images: int = K_IMAGES,
        *,
        k_spring: float = BAND_K_SPRING,
        ftol: float = BAND_FTOL,
        maxiter: int = BAND_MAXITER,
        seed: int = 0,
    ) -> None:
        """Set the number of interior images and the band's limits.

        Args:
            n_images: Interior images K, an int of at least 1.
            k_spring: Spring constant, positive, Angstrom^-4.
            ftol: Force threshold, positive, Angstrom^-3.
            maxiter: FIRE iteration limit, an int of at least 1.
            seed: Base of the seeds of the collision nudges (image m uses ``seed + m``).

        Raises:
            ValueError: An argument is out of range.
        """
        if isinstance(n_images, bool) or not isinstance(n_images, int) or n_images < 1:
            raise ValueError(f"n_images must be an int >= 1, got {n_images!r}")
        if isinstance(maxiter, bool) or not isinstance(maxiter, int) or maxiter < 1:
            raise ValueError(f"maxiter must be an int >= 1, got {maxiter!r}")
        if not (ftol > 0.0 and np.isfinite(ftol)):
            raise ValueError(f"ftol must be a positive number, got {ftol!r}")
        if not (k_spring > 0.0 and np.isfinite(k_spring)):
            raise ValueError(f"k_spring must be a positive number, got {k_spring!r}")
        self.n_images = n_images
        self.k_spring = float(k_spring)
        self.ftol = float(ftol)
        self.maxiter = maxiter
        self.seed = seed

    def _forces(
        self,
        path: Vector,
        targets: list[Vector],
        ii: NDArray[np.intp],
        jj: NDArray[np.intp],
    ) -> Vector:
        """The NEB force on every row of ``path`` (zero on the fixed end points)."""
        k = self.n_images
        energy = np.zeros(k + 2)
        grad = np.zeros_like(path)
        for m in range(1, k + 1):
            energy[m], grad[m] = _idpp_objective(path[m], targets[m], ii, jj)
        force = np.zeros_like(path)
        for m in range(1, k + 1):
            tau = _improved_tangent(
                path[m - 1], path[m], path[m + 1], energy[m - 1], energy[m], energy[m + 1]
            )
            spring = self.k_spring * (
                float(np.linalg.norm(path[m + 1] - path[m]))
                - float(np.linalg.norm(path[m] - path[m - 1]))
            )
            force[m] = -(grad[m] - float(grad[m] @ tau) * tau) + spring * tau
        return force

    def interpolate(self, x_r: ArrayLike, x_p: ArrayLike) -> IDPPBandPath:
        """Return the band-IDPP path from ``x_r`` to ``x_p``.

        Args:
            x_r: Reactant coordinates, shape ``(3N,)`` or ``(N, 3)``, N at least 2, Angstrom.
            x_p: Product coordinates of the same atoms in the same order.

        Returns:
            The path; a band that does not converge is kept and flagged, never raised.

        Raises:
            ValueError: The end points are not finite, differ in shape, hold fewer than two atoms,
                or are the same structure (RMSD below 1e-8 Angstrom after alignment).
        """
        xr, xp, n_atoms = _validate_endpoints(x_r, x_p)
        k = self.n_images
        ii, jj = np.triu_indices(n_atoms, k=1)
        r_react = _pair_distances(xr, ii, jj)
        r_prod = _pair_distances(xp, ii, jj)

        path = np.empty((k + 2, xr.size), dtype=np.float64)
        targets: list[Vector] = [r_react]
        perturbed: list[int] = []
        for m in range(k + 2):
            xi = m / (k + 1)
            path[m] = (1.0 - xi) * xr + xi * xp
            if 1 <= m <= k:
                targets.append((1.0 - xi) * r_react + xi * r_prod)
                if np.min(_pair_distances(path[m], ii, jj)) < _COINCIDENT:
                    u = np.random.default_rng(self.seed + m).standard_normal(xr.size)
                    path[m] = path[m] + _NUDGE * u / np.linalg.norm(u)
                    perturbed.append(m)
        targets.append(r_prod)
        path[0] = xr
        path[k + 1] = xp

        velocity = np.zeros_like(path)
        dt = _FIRE_DT0
        alpha = _FIRE_ALPHA0
        n_positive = 0
        converged = False
        it = 0
        fmax = float("inf")
        while True:
            force = self._forces(path, targets, ii, jj)
            fmax = float(np.max(np.abs(force[1 : k + 1])))
            if fmax < self.ftol:
                converged = True
                break
            if it >= self.maxiter:
                break
            power = float(np.sum(force * velocity))
            if power > 0.0:
                n_positive += 1
                velocity = (1.0 - alpha) * velocity + alpha * float(
                    np.linalg.norm(velocity)
                ) * force / float(np.linalg.norm(force))
                if n_positive > _FIRE_N_MIN:
                    dt = min(dt * _FIRE_F_INC, _FIRE_DT_MAX)
                    alpha *= _FIRE_F_ALPHA
            else:
                n_positive = 0
                dt *= _FIRE_F_DEC
                velocity[:] = 0.0
                alpha = _FIRE_ALPHA0
            velocity += dt * force
            step = dt * velocity
            for m in range(1, k + 1):
                biggest = float(np.max(np.linalg.norm(step[m].reshape(-1, 3), axis=1)))
                if biggest > BAND_MAX_MOVE:
                    step[m] *= BAND_MAX_MOVE / biggest
            path[1 : k + 1] += step[1 : k + 1]
            it += 1

        ratio = _adjacent_rmsd_ratio(path)
        path.setflags(write=False)
        return IDPPBandPath(
            path=path,
            converged=converged,
            n_iter=it,
            fmax=fmax,
            perturbed_images=tuple(perturbed),
            max_adjacent_rmsd_ratio=ratio,
        )


@dataclass(frozen=True, eq=False)
class IDPPSeed:
    """The seed path of ``idpp_seed`` and how it was made.

    Attributes:
        path: Shape ``(K + 2, 3N)``, read-only, Angstrom: the band path when ``method == "band"``,
            the per-image path when ``method == "per_image"``.
        method: One of ``IDPP_SEED_METHODS``.
        band: The band result, always present, converged or not.
        per_image: The per-image result, or ``None`` when the band converged.
        max_adjacent_rmsd_ratio: That of the chosen path.
    """

    path: Vector
    method: str
    band: IDPPBandPath
    per_image: IDPPPath | None
    max_adjacent_rmsd_ratio: float


def idpp_seed(
    x_r: ArrayLike,
    x_p: ArrayLike,
    *,
    band: IDPPBandInterpolator | None = None,
    per_image: IDPPInterpolator | None = None,
) -> IDPPSeed:
    """Seed a path with the band IDPP, falling back to the per-image IDPP if the band fails.

    The band is the default. The per-image path (independent L-BFGS-B minimisations) is used only
    when the band does not converge, and ``IDPPSeed.method`` records which one was used. A seed
    from the per-image path only removes collisions: it claims no smoothness, and a hydrogen can
    flip between neighbouring images.

    Args:
        x_r: Reactant coordinates, shape ``(3N,)`` or ``(N, 3)``, Angstrom.
        x_p: Product coordinates of the same atoms in the same order.
        band: The band interpolator; ``IDPPBandInterpolator()`` when ``None``.
        per_image: The fallback interpolator; ``IDPPInterpolator()`` when ``None``.

    Returns:
        The seed, with the band result and, on fallback, the per-image result.

    Raises:
        ValueError: The two interpolators differ in ``n_images``, or the end points are invalid.
    """
    band_interp = IDPPBandInterpolator() if band is None else band
    image_interp = IDPPInterpolator() if per_image is None else per_image
    if band_interp.n_images != image_interp.n_images:
        raise ValueError(
            f"band n_images {band_interp.n_images} and per_image n_images "
            f"{image_interp.n_images} differ"
        )
    band_result = band_interp.interpolate(x_r, x_p)
    if band_result.converged:
        return IDPPSeed(
            path=band_result.path,
            method="band",
            band=band_result,
            per_image=None,
            max_adjacent_rmsd_ratio=band_result.max_adjacent_rmsd_ratio,
        )
    image_result = image_interp.interpolate(x_r, x_p)
    return IDPPSeed(
        path=image_result.path,
        method="per_image",
        band=band_result,
        per_image=image_result,
        max_adjacent_rmsd_ratio=image_result.max_adjacent_rmsd_ratio,
    )


# ---------------------------------------------------------------------------------------------
# CI-NEB (OPR.0.4.0.3): improved tangent, FIRE, climbing switch, and the B1 pipeline.
# ---------------------------------------------------------------------------------------------

K_SPRING: Final = 0.1
"""Spring constant of the NEB, Hartree/Angstrom^2."""

CI_SWITCH_FPERP: Final = 0.15 / HARTREE_EV
"""The climbing image starts when every image's perpendicular force 2-norm is below this, Eh/A."""

FMAX_CI: Final = 0.05 / HARTREE_EV
"""Convergence threshold on the largest force component of the climbing image, Eh/A."""

NEB_EXECUTORS: Final = ("serial", "thread", "process")
"""The ways the image evaluations of one iteration can run."""

NEB_STOP_REASONS: Final = ("converged", "max_iter", "calculator_error")
"""Why ``ClimbingImageNEB.optimize`` stopped."""

# A tangent shorter than this has no direction.
_TANGENT_TINY: Final = 1e-12


class _RowError(Exception):
    """A ``CalculatorError`` of one band row, carried from ``_round`` to ``_run``."""

    def __init__(self, row: int, coords: Vector, error: CalculatorError) -> None:
        super().__init__(row)
        self.row = row
        self.coords = coords
        self.error = error


def _evaluate_image(
    calculator: CalculatorProtocol, template: Molecule, x: Vector
) -> tuple[float, Vector, int]:
    """Evaluate one image on an objective built here and return ``(energy, gradient, n_calls)``.

    Module-level and given only picklable arguments, so that a spawned process can run it. Each call
    owns its ``Objective``, so no objective is ever shared between images or threads.
    """
    objective = Objective(calculator, template)
    value = objective.at(x)
    return value.energy_eh, value.gradient_eh_per_ang, objective.n_grad_calls


def _unit(v: Vector) -> Vector:
    """``v`` normalised, or zeros when it has no direction."""
    norm = float(np.linalg.norm(v))
    return np.asarray(v / norm, dtype=np.float64) if norm > _TANGENT_TINY else np.zeros_like(v)


def _neb_tangent(
    x_prev: Vector,
    x_here: Vector,
    x_next: Vector,
    e_prev: float,
    e_here: float,
    e_next: float,
    fallback: Vector,
) -> Vector:
    """The improved tangent of Henkelman and Jonsson, J. Chem. Phys. 2000, 113, 9978, normalised.

    A tangent shorter than 1e-12 is replaced by the central difference, and if that is also too
    short by ``fallback`` (the previous iteration's tangent of this image).
    """
    t_plus = x_next - x_here
    t_minus = x_here - x_prev
    if e_next > e_here > e_prev:
        t = t_plus
    elif e_next < e_here < e_prev:
        t = t_minus
    else:
        hi = max(abs(e_next - e_here), abs(e_prev - e_here))
        lo = min(abs(e_next - e_here), abs(e_prev - e_here))
        t = t_plus * hi + t_minus * lo if e_next > e_prev else t_plus * lo + t_minus * hi
    if float(np.linalg.norm(t)) < _TANGENT_TINY:
        t = x_next - x_prev
    if float(np.linalg.norm(t)) < _TANGENT_TINY:
        return fallback.copy()
    return _unit(t)


def _positive_finite(name: str, value: object) -> float:
    """Return ``value`` as a positive finite float, or raise ``ValueError``."""
    if isinstance(value, bool) or not isinstance(value, (int, float, np.floating, np.integer)):
        raise ValueError(f"{name} must be a positive finite number, got {value!r}")
    number = float(value)
    if not (np.isfinite(number) and number > 0.0):
        raise ValueError(f"{name} must be a positive finite number, got {value!r}")
    return number


@dataclass(frozen=True, eq=False)
class NEBResult:
    """The outcome of a climbing-image NEB run.

    Attributes:
        converged: Whether the climbing image met ``fmax_ci``.
        stop_reason: One of ``NEB_STOP_REASONS``.
        path: Shape ``(K + 2, 3N)``, read-only, Angstrom: the band at the last evaluated iteration.
        energies_eh: Shape ``(K + 2,)``, read-only, Hartree, of ``path``. An image that was never
            evaluated (a calculator error in the first iteration) is NaN.
        climbing_index: The climbing image (1-based row of ``path``), or ``None`` if the switch
            never fired.
        tangent: Shape ``(3N,)``, read-only: the unit tangent at the climbing image, else at the
            highest-energy interior image.
        n_iter: Fully evaluated iterations; ``n_grad_calls == 2 + K * n_iter`` when the end points
            were evaluated.
        n_grad_calls: The sum of the call counts the evaluations returned, end points included.
        max_perp_force: Per iteration, the largest 2-norm of an interior image's perpendicular
            gradient, Hartree/Angstrom.
        climb_started_at: The 0-based iteration of the switch, or ``None``.
        error: ``f"{type(exc).__name__}: {exc}"`` of the ``CalculatorError`` that stopped the band;
            ``None`` unless ``stop_reason == "calculator_error"``. Stored unscrubbed.
        failing_image: The row of ``path`` (0 to K + 1) whose evaluation raised, the lowest when
            several rows of one round raised; ``None`` unless ``stop_reason`` is
            ``"calculator_error"``.
        failing_coords: Shape ``(3N,)``, read-only, Angstrom: that row as it was sent to the
            calculator; ``None`` unless ``stop_reason`` is ``"calculator_error"``.
    """

    converged: bool
    stop_reason: str
    path: Vector
    energies_eh: Vector
    climbing_index: int | None
    tangent: Vector
    n_iter: int
    n_grad_calls: int
    max_perp_force: tuple[float, ...]
    climb_started_at: int | None
    error: str | None = None
    failing_image: int | None = None
    failing_coords: Vector | None = None


class ClimbingImageNEB:
    """A climbing-image NEB in Cartesian coordinates, optimised by FIRE.

    The images feel the nudged-elastic-band force with the improved tangent (Henkelman and Jonsson,
    J. Chem. Phys. 2000, 113, 9978). When the largest perpendicular force of any image falls below
    ``ci_switch_fperp`` the highest-energy interior image becomes the climbing image and feels the
    inverted-parallel force without a spring (Henkelman, Uberuaga and Jonsson, J. Chem. Phys. 2000,
    113, 9901). The band moves by FIRE (Bitzek, Koskinen, Gahler, Moseler and Gumbsch, Phys. Rev.
    Lett. 2006, 97, 170201). Each iteration evaluates every interior image once, on the serial,
    thread or process executor; the end points are evaluated once and never move.
    """

    def __init__(
        self,
        *,
        k_spring: float = K_SPRING,
        ci_switch_fperp: float = CI_SWITCH_FPERP,
        fmax_ci: float = FMAX_CI,
        max_iter: int = 1000,
        dt0: float = 0.1,
        dt_max: float = 1.0,
        max_atom_step: float = 0.1,
        executor: str = "serial",
        max_workers: int | None = None,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the force, switch, stop and step settings and the executor.

        Args:
            k_spring: Spring constant, Hartree/Angstrom^2.
            ci_switch_fperp: Switch threshold on the perpendicular force 2-norm, Hartree/Angstrom.
            fmax_ci: Convergence threshold on the climbing image's largest force component,
                Hartree/Angstrom.
            max_iter: Iteration limit, an int of at least 1.
            dt0: Initial FIRE time step.
            dt_max: Largest FIRE time step.
            max_atom_step: Largest move of any atom in one iteration, Angstrom.
            executor: One of ``NEB_EXECUTORS``.
            max_workers: Workers of the thread or process pool, an int of at least 1 (required for
                those two, ignored for ``serial``).
            recorder: Receives the highest interior image of each iteration (stream
                ``peak_per_iter``) and, at the end, every image of the reported band (stream
                ``band_final``); ``None`` (the default) records nothing. It never changes a result.

        Raises:
            ValueError: An argument is out of range.
        """
        self.k_spring = _positive_finite("k_spring", k_spring)
        self.ci_switch_fperp = _positive_finite("ci_switch_fperp", ci_switch_fperp)
        self.fmax_ci = _positive_finite("fmax_ci", fmax_ci)
        self.dt0 = _positive_finite("dt0", dt0)
        self.dt_max = _positive_finite("dt_max", dt_max)
        self.max_atom_step = _positive_finite("max_atom_step", max_atom_step)
        if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
            raise ValueError(f"max_iter must be an int >= 1, got {max_iter!r}")
        if executor not in NEB_EXECUTORS:
            raise ValueError(f"executor must be one of {NEB_EXECUTORS}, got {executor!r}")
        if executor != "serial" and (
            isinstance(max_workers, bool) or not isinstance(max_workers, int) or max_workers < 1
        ):
            raise ValueError(f"max_workers must be an int >= 1 for {executor}, got {max_workers!r}")
        self.max_iter = max_iter
        self.executor = executor
        self.max_workers = None if executor == "serial" else max_workers
        self._recorder = recorder

    def optimize(
        self, calculator: CalculatorProtocol, template: Molecule, path: ArrayLike
    ) -> NEBResult:
        """Relax the band ``path`` and climb to the saddle.

        Args:
            calculator: Evaluated once per image per iteration, on this executor.
            template: Supplies everything but the coordinates; never modified.
            path: Shape ``(K + 2, 3N)`` with K at least 1, finite, Angstrom. The first and last rows
                are the end points; they are evaluated once and come back unchanged.

        Returns:
            The result. A calculator error does not raise: the result has
            ``stop_reason == "calculator_error"`` and keeps the band and energies of the last fully
            evaluated iteration.

        Raises:
            ValueError: ``path`` has the wrong shape or a non-finite value, or the process executor
                cannot pickle the calculator and template.
        """
        x = np.array(path, dtype=np.float64)
        n3 = 3 * template.n_atoms
        if x.ndim != 2 or x.shape[0] < 3 or x.shape[1] != n3:
            raise ValueError(f"path must have shape (K + 2, {n3}) with K >= 1, got {x.shape}")
        if not np.all(np.isfinite(x)):
            raise ValueError("path holds a non-finite value")
        if self.executor == "process":
            try:
                pickle.dumps((calculator, template))
            except Exception as exc:
                raise ValueError(
                    f"the process executor needs a picklable calculator and template: {exc}"
                ) from exc

        k = x.shape[0] - 2
        pool: Executor | None = None
        if self.executor == "thread":
            pool = ThreadPoolExecutor(self.max_workers)
        elif self.executor == "process":
            pool = ProcessPoolExecutor(
                self.max_workers, mp_context=multiprocessing.get_context("spawn")
            )
        try:
            return self._run(calculator, template, x, k, pool)
        finally:
            if pool is not None:
                pool.shutdown(wait=True)

    @staticmethod
    def _round(
        pool: Executor | None,
        calculator: CalculatorProtocol,
        template: Molecule,
        rows: Sequence[Vector],
        labels: Sequence[int],
    ) -> list[tuple[float, Vector, int]]:
        """Evaluate ``rows`` and return the outcomes in row order.

        Raises:
            _RowError: The ``CalculatorError`` of the lowest row that raised, with its label (the
                row of the band) and the coordinates it was sent. Other exceptions propagate.
        """
        outcomes: list[tuple[float, Vector, int]] = []
        if pool is None:
            for label, row in zip(labels, rows, strict=True):
                try:
                    outcomes.append(_evaluate_image(calculator, template, row))
                except CalculatorError as exc:
                    raise _RowError(label, np.array(row, dtype=np.float64), exc) from exc
            return outcomes
        futures = [pool.submit(_evaluate_image, calculator, template, row) for row in rows]
        for label, row, future in zip(labels, rows, futures, strict=True):
            try:
                outcomes.append(future.result())
            except CalculatorError as exc:
                raise _RowError(label, np.array(row, dtype=np.float64), exc) from exc
        return outcomes

    def _forces(
        self,
        x: Vector,
        tau: Vector,
        gradient: Vector,
        climbing: int | None,
    ) -> Vector:
        """The force on every interior image (rows ``1..K``), shape ``(K, 3N)``."""
        k = x.shape[0] - 2
        force = np.zeros((k, x.shape[1]))
        for i in range(1, k + 1):
            g, t = gradient[i], tau[i - 1]
            if i == climbing:
                force[i - 1] = -g + 2.0 * float(g @ t) * t
            else:
                spring = self.k_spring * (
                    float(np.linalg.norm(x[i + 1] - x[i])) - float(np.linalg.norm(x[i] - x[i - 1]))
                )
                force[i - 1] = -(g - float(g @ t) * t) + spring * t
        return force

    def _peak_frame(
        self, x: Vector, energy: Vector, it: int, fperp: float, climbing: int | None
    ) -> None:
        """Record the highest interior image of iteration ``it`` from what it just evaluated."""
        if self._recorder is None:
            return
        row = 1 + int(np.argmax(energy[1:-1]))
        self._recorder.frame(
            "peak_per_iter",
            x[row],
            iter=it,
            image=row,
            energy_eh=float(energy[row]),
            climbing=row == climbing,
            fperp_max_eh_per_ang=float(fperp),
        )

    def _final_frames(self, path: Vector, energy: Vector, climbing: int | None) -> None:
        """Record every image of the reported band, end points included."""
        if self._recorder is None:
            return
        for row in range(path.shape[0]):
            self._recorder.frame(
                "band_final",
                path[row],
                image=row,
                energy_eh=float(energy[row]),
                climbing=row == climbing,
            )

    def _run(
        self,
        calculator: CalculatorProtocol,
        template: Molecule,
        x: Vector,
        k: int,
        pool: Executor | None,
    ) -> NEBResult:
        n3 = x.shape[1]
        energy = np.full(k + 2, np.nan)
        gradient = np.zeros_like(x)
        # What the result reports: the last fully evaluated iteration.
        rec_path = x.copy()
        rec_energy = energy.copy()
        tau = np.array([_unit(x[i + 1] - x[i - 1]) for i in range(1, k + 1)]).reshape(k, n3)
        rec_tau = tau.copy()
        climbing: int | None = None
        started: int | None = None
        perp: list[float] = []
        n_grad = 0
        n_iter = 0
        stop = "max_iter"

        velocity = np.zeros((k, n3))
        dt = self.dt0
        alpha = _FIRE_ALPHA0
        n_positive = 0
        error: str | None = None
        failing_image: int | None = None
        failing_coords: Vector | None = None
        try:
            ends = self._round(pool, calculator, template, [x[0], x[k + 1]], (0, k + 1))
            for row, (e, _, count) in zip((0, k + 1), ends, strict=True):
                energy[row] = e
                n_grad += count
            rec_energy = energy.copy()
            for it in range(self.max_iter):
                outcomes = self._round(
                    pool, calculator, template, list(x[1 : k + 1]), range(1, k + 1)
                )
                for i, (e, g, count) in enumerate(outcomes, start=1):
                    energy[i], gradient[i] = e, g
                    n_grad += count
                n_iter = it + 1
                tau = np.array(
                    [
                        _neb_tangent(
                            x[i - 1],
                            x[i],
                            x[i + 1],
                            energy[i - 1],
                            energy[i],
                            energy[i + 1],
                            tau[i - 1],
                        )
                        for i in range(1, k + 1)
                    ]
                ).reshape(k, n3)
                s = max(
                    float(
                        np.linalg.norm(gradient[i] - float(gradient[i] @ tau[i - 1]) * tau[i - 1])
                    )
                    for i in range(1, k + 1)
                )
                perp.append(s)
                self._peak_frame(x, energy, it, s, climbing)
                if climbing is None and s < self.ci_switch_fperp:
                    climbing = 1 + int(np.argmax(energy[1 : k + 1]))
                    started = it
                    velocity[:] = 0.0
                    dt, alpha, n_positive = self.dt0, _FIRE_ALPHA0, 0
                force = self._forces(x, tau, gradient, climbing)
                rec_path, rec_energy, rec_tau = x.copy(), energy.copy(), tau.copy()
                rec_climbing = climbing
                if (
                    climbing is not None
                    and float(np.max(np.abs(force[climbing - 1]))) < self.fmax_ci
                ):
                    stop = "converged"
                    break
                if it + 1 == self.max_iter:
                    break
                power = float(np.sum(force * velocity))
                if power > 0.0:
                    n_positive += 1
                    f_norm = float(np.linalg.norm(force))
                    if f_norm > 0.0:
                        velocity = (1.0 - alpha) * velocity + alpha * float(
                            np.linalg.norm(velocity)
                        ) * force / f_norm
                    if n_positive > _FIRE_N_MIN:
                        dt = min(dt * _FIRE_F_INC, self.dt_max)
                        alpha *= _FIRE_F_ALPHA
                else:
                    n_positive = 0
                    dt *= _FIRE_F_DEC
                    velocity[:] = 0.0
                    alpha = _FIRE_ALPHA0
                velocity += dt * force
                step = dt * velocity
                for m in range(k):
                    biggest = float(np.max(np.linalg.norm(step[m].reshape(-1, 3), axis=1)))
                    if biggest > self.max_atom_step:
                        step[m] *= self.max_atom_step / biggest
                x[1 : k + 1] += step
        except _RowError as failure:
            stop = "calculator_error"
            rec_climbing = climbing if n_iter > 0 else None
            error = f"{type(failure.error).__name__}: {failure.error}"
            failing_image = failure.row
            failing_coords = failure.coords
            failing_coords.setflags(write=False)
        else:
            rec_climbing = climbing

        interior = rec_energy[1 : k + 1]
        if rec_climbing is not None:
            tangent_row = rec_climbing
        elif np.any(np.isfinite(interior)):
            tangent_row = 1 + int(np.nanargmax(interior))
        else:
            tangent_row = 1 + k // 2
        self._final_frames(rec_path, rec_energy, rec_climbing)
        rec_path.setflags(write=False)
        rec_energy.setflags(write=False)
        tangent = rec_tau[tangent_row - 1].copy()
        tangent.setflags(write=False)
        return NEBResult(
            converged=stop == "converged",
            stop_reason=stop,
            path=rec_path,
            energies_eh=rec_energy,
            climbing_index=rec_climbing,
            tangent=tangent,
            n_iter=n_iter,
            n_grad_calls=n_grad,
            max_perp_force=tuple(perp),
            climb_started_at=started,
            error=error,
            failing_image=failing_image,
            failing_coords=failing_coords,
        )


def _idpp_diagnostics(seed: IDPPSeed) -> dict[str, Any]:
    """The JSON-friendly record of how the seed was made."""
    chosen = seed.band if seed.per_image is None else seed.per_image
    return {
        "method": seed.method,
        "band_converged": bool(seed.band.converged),
        "band_n_iter": int(seed.band.n_iter),
        "band_fmax": float(seed.band.fmax),
        "per_image_converged": None
        if seed.per_image is None
        else [bool(c) for c in seed.per_image.converged],
        "perturbed_images": [int(i) for i in chosen.perturbed_images],
        "max_adjacent_rmsd_ratio": float(seed.max_adjacent_rmsd_ratio),
    }


def find_ts_b1(
    calculator: CalculatorProtocol,
    template: Molecule,
    x_r: ArrayLike,
    x_p: ArrayLike,
    *,
    coords_factory: Callable[[], CoordinateSystem],
    idpp: IDPPBandInterpolator | None = None,
    idpp_fallback: IDPPInterpolator | None = None,
    neb: ClimbingImageNEB | None = None,
    prfo_kwargs: dict[str, Any] | None = None,
    irc_mode: str = "frequencies",
    masses: ArrayLike | None = None,
    irc_fmax: float = FMAX_PHYSICAL,
) -> TSResult:
    """Find a transition state blind from two minima: IDPP seed, CI-NEB, P-RFO, IRC (B1).

    The seed is ``idpp_seed`` (the band IDPP, or the per-image IDPP when the band does not
    converge). The CI-NEB then runs on the real surface and its climbing image (else its
    highest-energy interior image) starts an unchanged ``GeodesicPRFOOptimizer`` that follows the
    band's tangent. If that converges, an unchanged ``IRCVerifier`` checks the saddle.

    ``TSResult.converged`` is the P-RFO's flag. A B1 result is a verified transition state only when
    ``converged and irc_verified``. A band that did not converge is still handed to the P-RFO, and
    is recorded in ``diagnostics["neb"]``. A calculator error in the band returns the highest
    interior image, ``converged=False`` and ``tier_used="none"``, with no P-RFO.

    Args:
        calculator: The calculator.
        template: Supplies everything but the coordinates.
        x_r: Reactant minimum, shape ``(3N,)``, Angstrom.
        x_p: Product minimum of the same atoms in the same order.
        coords_factory: Returns a fresh coordinate system for the P-RFO and each IRC side.
        idpp: The band IDPP interpolator (``idpp_seed`` default when ``None``).
        idpp_fallback: The per-image fallback (``idpp_seed`` default when ``None``).
        neb: The CI-NEB (``ClimbingImageNEB()`` when ``None``).
        prfo_kwargs: Extra arguments of ``GeodesicPRFOOptimizer``; not ``initial_mode`` or
            ``coords``, which this function sets.
        irc_mode: ``IRCVerifier`` mode.
        masses: Atomic masses in amu, or ``None`` for the verifier's default.
        irc_fmax: Gradient threshold of the IRC relaxations.

    Returns:
        One ``TSResult``, with ``diagnostics["idpp"]`` and ``diagnostics["neb"]``.

    Raises:
        ValueError: ``prfo_kwargs`` holds ``initial_mode`` or ``coords`` (raised before any
            evaluation), or an argument of a composed class is out of range.
    """
    extra = dict(prfo_kwargs or {})
    forbidden = sorted({"initial_mode", "coords"} & extra.keys())
    if forbidden:
        raise ValueError(f"prfo_kwargs must not set {forbidden}: find_ts_b1 sets them")
    started = time.perf_counter()
    runner = ClimbingImageNEB() if neb is None else neb
    seed = idpp_seed(x_r, x_p, band=idpp, per_image=idpp_fallback)
    band = runner.optimize(calculator, template, seed.path)
    idpp_info = _idpp_diagnostics(seed)

    interior = band.energies_eh[1:-1]
    if band.climbing_index is not None:
        row = band.climbing_index
    elif np.any(np.isfinite(interior)):
        row = 1 + int(np.nanargmax(interior))
    else:
        row = 1 + (band.path.shape[0] - 2) // 2
    x0 = np.array(band.path[row], dtype=np.float64)
    neb_info: dict[str, Any] = {
        "converged": bool(band.converged),
        "stop_reason": band.stop_reason,
        "n_iter": int(band.n_iter),
        "n_grad_calls": int(band.n_grad_calls),
        "climbing_index": band.climbing_index,
        "climb_started_at": band.climb_started_at,
        "max_perp_force": [float(v) for v in band.max_perp_force],
        "energies_eh": [float(v) for v in band.energies_eh],
        "climbing_coords": [float(v) for v in x0],
        "error": band.error,
        "failing_image": band.failing_image,
        "failing_coords": None
        if band.failing_coords is None
        else [float(v) for v in band.failing_coords],
    }

    if band.stop_reason == "calculator_error":
        return TSResult(
            converged=False,
            method_used="idpp_ci_neb_prfo",
            tier_used="none",
            ts_molecule=template.with_coordinates(x0),
            energy_ha=float(band.energies_eh[row]),
            imaginary_freq_cm1=None,
            irc_verified=False,
            n_grad_calls=band.n_grad_calls,
            n_hess_calls=0,
            wall_time_sec=time.perf_counter() - started,
            diagnostics={"stop_reason": "calculator_error", "idpp": idpp_info, "neb": neb_info},
        )

    prfo = GeodesicPRFOOptimizer(coords_factory(), initial_mode=band.tangent, **extra).optimize(
        Objective(calculator, template), x0
    )
    result = prfo
    if prfo.converged:
        ts_x = prfo.ts_molecule.coords_array().ravel()
        report = IRCVerifier(
            lambda: GeodesicMinimizer(coords_factory(), fmax=irc_fmax),
            mode=irc_mode,
            masses=masses,
        ).verify(Objective(calculator, template), ts_x)
        result = IRCVerifier.attach(prfo, report)
    return result.model_copy(
        update={
            "method_used": "idpp_ci_neb_prfo",
            "n_grad_calls": band.n_grad_calls + prfo.n_grad_calls,
            "n_hess_calls": prfo.n_hess_calls,
            "wall_time_sec": time.perf_counter() - started,
            "diagnostics": {**result.diagnostics, "idpp": idpp_info, "neb": neb_info},
        }
    )
