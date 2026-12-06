"""IDPP path seeding for the climbing-image NEB (mission 5.5).

The image-dependent pair potential (IDPP) of Smidstrup, Pedersen, Stokbro and Jonsson, J. Chem.
Phys. 2014, 140, 214106, replaces the energy surface with a sum over atom pairs of the squared
mismatch between each current distance and a target distance interpolated linearly between the
reactant and the product. Here each interior image is minimised on its own, by L-BFGS-B started from
the linear interpolation, so the images are never relaxed as a band, and no calculator is called.

The end points are superposed with the proper rotation of Kabsch, Acta Cryst. 1976, A32, 922.
Everything is in Angstrom.
"""

from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import minimize  # type: ignore[import-untyped]  # no stubs; none may be added

from eta_tsopt.opt.irc import kabsch_rmsd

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
