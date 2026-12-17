"""Check that a stationary point is a saddle joining two different minima (mission 5.7).

One exact Hessian decides whether there is exactly one imaginary mode. If so, the point is displaced
both ways along it, each side is relaxed with the minimiser, and the two ends must differ from each
other and from the saddle and lie below it. This is an end-point check, not an integration of the
intrinsic reaction coordinate.

The alignment follows Kabsch, Acta Cryst. 1976, A32, 922. Constants are CODATA 2018.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray
from rdkit import Chem

from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.opt.minimize import GeodesicMinimizer, MinimizeResult
from eta_tsopt.opt.objective import Objective
from eta_tsopt.types import TSResult

Vector = NDArray[np.float64]

_HARTREE_JOULE: Final = 4.3597447222071e-18
_AMU_KG: Final = 1.66053906660e-27
_LIGHT_CM_PER_S: Final = 2.99792458e10

CM1_PER_SQRT_EH_ANG2_AMU: Final = math.sqrt(_HARTREE_JOULE / (1e-20 * _AMU_KG)) / (
    2.0 * math.pi * _LIGHT_CM_PER_S
)
"""Wavenumber, cm^-1, of a mass-weighted curvature of 1 Hartree/(Angstrom^2 amu)."""

_MODES: Final = ("frequencies", "eigenvalues")
_RIGID_MODES: Final = ("auto", "none")
# A molecule is linear when its smallest principal moment is this far below its largest.
_LINEAR_MOMENT_RATIO: Final = 1e-4
_ARGUMENT_SOURCE: Final = "argument"
_RDKIT_SOURCE: Final = "rdkit-most-common-isotope"
# The report fields that ``attach`` leaves out of ``diagnostics["irc"]``: they are not scalars.
_NOT_SCALAR: Final = (
    "frequencies_cm1",
    "eigenvalues",
    "soft_imaginary_modes",
    "soft_modes",
    "forward",
    "backward",
)


def rigid_mode_basis(x: ArrayLike, masses: ArrayLike, rigid_modes: str) -> Vector:
    """Return an orthonormal basis of the rigid-body modes in mass-weighted space.

    Args:
        x: Coordinates in Angstrom, shape ``(3N,)``.
        masses: Atomic masses in amu, shape ``(N,)``.
        rigid_modes: ``"auto"`` (translations, and rotations about the principal axes) or
            ``"none"``.

    Returns:
        Shape ``(3N, k)``, with k = 0 for ``"none"``, 3 for one atom, 5 for a linear molecule and
        6 otherwise.

    Raises:
        ValueError: If ``rigid_modes`` is not one of the two.
    """
    if rigid_modes not in _RIGID_MODES:
        raise ValueError(f"rigid_modes must be one of {_RIGID_MODES}, got {rigid_modes!r}")
    r = np.array(x, dtype=np.float64).reshape(-1, 3)
    mass = np.array(masses, dtype=np.float64)
    n_atoms = len(r)
    if rigid_modes == "none":
        return np.zeros((3 * n_atoms, 0))
    weight = np.sqrt(mass)[:, None]
    columns = [(weight * axis).ravel() for axis in np.eye(3)]
    if n_atoms > 1:
        centred = r - mass @ r / mass.sum()
        inertia = np.sum(mass[:, None] * centred**2) * np.eye(3) - (mass[:, None] * centred).T @ (
            centred
        )
        moments, axes = np.linalg.eigh(inertia)
        first = 1 if moments[0] < _LINEAR_MOMENT_RATIO * moments[-1] else 0
        columns.extend((weight * np.cross(axis, centred)).ravel() for axis in axes.T[first:])
    return np.asarray(np.linalg.qr(np.stack(columns, axis=1))[0], dtype=np.float64)


def kabsch_rmsd(a: ArrayLike, b: ArrayLike) -> float:
    """Return the RMSD of two structures after the best translation and proper rotation.

    Args:
        a: Coordinates, shape ``(N, 3)`` or ``(3N,)``.
        b: Coordinates of the same atoms in the same order.

    Returns:
        The RMSD over atoms; centroids are unweighted, and reflections are not allowed.
    """
    p = np.array(a, dtype=np.float64).reshape(-1, 3)
    q = np.array(b, dtype=np.float64).reshape(-1, 3)
    p = p - p.mean(axis=0)
    q = q - q.mean(axis=0)
    u, _, vt = np.linalg.svd(p.T @ q)
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    return float(np.sqrt(np.sum((p @ (u @ vt) - q) ** 2) / len(p)))


@dataclass(frozen=True)
class IRCReport:
    """Everything ``IRCVerifier.verify`` found.

    Attributes:
        irc_verified: The verdict: every check below holds.
        mode: ``"frequencies"`` or ``"eigenvalues"``.
        mode_check: Exactly one mode is below the cutoff.
        n_below_cutoff: Modes below the cutoff.
        imaginary_freq_cm1: Lowest frequency when negative; ``None`` otherwise and in
            ``"eigenvalues"`` mode.
        frequencies_cm1: Ascending frequencies in cm^-1, imaginary ones negative; ``None`` in
            ``"eigenvalues"`` mode.
        eigenvalues: Ascending raw Hessian eigenvalues; ``None`` in ``"frequencies"`` mode.
        soft_imaginary_modes: Negative frequencies not below the cutoff; they do not fail.
        forward: Relaxation from the plus side; ``None`` if it was not run.
        backward: Relaxation from the minus side; ``None`` if it was not run.
        distinct: Both ends differ from each other and from the saddle.
        rmsd_endpoints: Distance between the two ends, Angstrom.
        rmsd_forward_ts: Distance of the forward end from the saddle.
        rmsd_backward_ts: Distance of the backward end from the saddle.
        both_below_ts: Both ends are lower in energy than the saddle.
        energy_ts_eh: Energy at the saddle, Hartree.
        masses_source: ``"argument"`` or ``"rdkit-most-common-isotope"``.
        n_grad_calls: Gradient evaluations spent by this check.
        n_hess_calls: Hessian evaluations spent by this check.
        error: Why the Hessian could not be obtained, or ``None``.
        soft_modes: With ``keep_soft_modes`` in ``"frequencies"`` mode, ``(frequency_cm1,
            cartesian_mode)`` for each mode with ``imag_cutoff_cm1 <= frequency < 0``, the mode a
            unit vector of shape ``(3N,)``; ``None`` otherwise.
    """

    irc_verified: bool
    mode: str
    mode_check: bool
    n_below_cutoff: int
    imaginary_freq_cm1: float | None
    frequencies_cm1: tuple[float, ...] | None
    eigenvalues: tuple[float, ...] | None
    soft_imaginary_modes: tuple[float, ...]
    forward: MinimizeResult | None
    backward: MinimizeResult | None
    distinct: bool
    rmsd_endpoints: float | None
    rmsd_forward_ts: float | None
    rmsd_backward_ts: float | None
    both_below_ts: bool
    energy_ts_eh: float | None
    masses_source: str
    n_grad_calls: int
    n_hess_calls: int
    error: str | None
    soft_modes: tuple[tuple[float, Vector], ...] | None = None


@dataclass(frozen=True)
class _Spectrum:
    """The modes at the saddle and the displacement along the lowest one."""

    n_below_cutoff: int
    imaginary_freq_cm1: float | None
    frequencies_cm1: tuple[float, ...] | None
    eigenvalues: tuple[float, ...] | None
    soft_imaginary_modes: tuple[float, ...]
    displacement: Vector | None
    soft_modes: tuple[tuple[float, Vector], ...] | None = None


def _positive(vector: Vector) -> Vector:
    """Return ``vector`` signed so that its first largest-magnitude component is positive."""
    return -vector if vector[np.argmax(np.abs(vector))] < 0.0 else vector


class IRCVerifier:
    """Imaginary-mode check followed by a relaxation down both sides."""

    def __init__(
        self,
        minimizer_factory: Callable[[], GeodesicMinimizer],
        *,
        mode: str,
        masses: ArrayLike | None = None,
        rigid_modes: str = "auto",
        displacement: float = 0.15,
        imag_cutoff_cm1: float = -50.0,
        eig_cutoff: float = -1e-3,
        distinct_tol: float = 0.1,
        keep_soft_modes: bool = False,
    ) -> None:
        """Set how modes are judged and how the two sides are relaxed.

        Args:
            minimizer_factory: Returns a fresh minimiser; called once per side.
            mode: ``"frequencies"`` for physical surfaces, ``"eigenvalues"`` for model surfaces
                in their own units.
            masses: Atomic masses in amu; by default RDKit's most common isotope of each element.
            rigid_modes: ``"auto"`` removes translations and rotations; ``"none"`` removes nothing.
            displacement: Size of the step off the saddle: Angstrom sqrt(amu) along the
                mass-weighted mode, or Angstrom along the eigenvector.
            imag_cutoff_cm1: A frequency below this counts as imaginary.
            eig_cutoff: An eigenvalue below this counts as negative.
            distinct_tol: Distance in Angstrom above which two structures differ.
            keep_soft_modes: Keep the Cartesian soft modes in the report (``"frequencies"`` mode
                only); nothing else changes.

        Raises:
            ValueError: If ``mode``, ``rigid_modes`` or ``masses`` is not allowed.
        """
        if mode not in _MODES:
            raise ValueError(f"mode must be one of {_MODES}, got {mode!r}")
        if rigid_modes not in _RIGID_MODES:
            raise ValueError(f"rigid_modes must be one of {_RIGID_MODES}, got {rigid_modes!r}")
        given = None
        if masses is not None:
            given = np.array(masses, dtype=np.float64)
            if given.ndim != 1 or not (np.isfinite(given) & (given > 0.0)).all():
                raise ValueError("masses must be one finite positive value per atom")
        self._minimizer_factory = minimizer_factory
        self._mode = mode
        self._masses = given
        self._rigid_modes = rigid_modes
        self._displacement = float(displacement)
        self._imag_cutoff = float(imag_cutoff_cm1)
        self._eig_cutoff = float(eig_cutoff)
        self._distinct_tol = float(distinct_tol)
        self._keep_soft_modes = bool(keep_soft_modes)

    @property
    def cutoff(self) -> float:
        """The cutoff of the mode count: cm^-1 in ``"frequencies"`` mode, else the eigenvalue."""
        return self._imag_cutoff if self._mode == "frequencies" else self._eig_cutoff

    def verify(self, objective: Objective, x_ts: ArrayLike) -> IRCReport:
        """Check the saddle at ``x_ts``.

        A calculator or coordinate failure does not raise: it is reported in the result.

        Args:
            objective: The calculator bound to its molecule.
            x_ts: Coordinates of the saddle in Angstrom, shape ``(3N,)``; never modified.

        Raises:
            ValueError: If ``x_ts`` or ``masses`` does not match the molecule.
        """
        counts = (objective.n_grad_calls, objective.n_hess_calls)
        n_atoms = objective.template.n_atoms
        x = np.array(x_ts, dtype=np.float64)
        if x.shape != (3 * n_atoms,) or not np.isfinite(x).all():
            raise ValueError(f"x_ts must be {3 * n_atoms} finite values, got shape {x.shape}")
        masses, source = self._resolve_masses(objective)

        spectrum = _Spectrum(0, None, None, None, (), None)
        energy: float | None = None
        error: str | None = None
        try:
            value = objective.at(x, hessian=True)
            energy = value.energy_eh
            hessian = value.hessian_eh_per_ang2
            assert hessian is not None  # Objective.at raises rather than omit it.
            if self._mode == "frequencies":
                spectrum = self._frequencies(x, hessian, masses)
            else:
                spectrum = self._eigenvalues(hessian)
        except (CalculatorError, CoordinateError) as exc:
            error = str(exc)

        mode_check = spectrum.n_below_cutoff == 1
        forward = backward = None
        distinct = both_below = False
        rmsd_ends = rmsd_forward = rmsd_backward = None
        if mode_check:
            assert spectrum.displacement is not None and energy is not None
            forward = self._minimizer_factory().minimize(objective, x + spectrum.displacement)
            backward = self._minimizer_factory().minimize(objective, x - spectrum.displacement)
            rmsd_ends = self._distance(forward.x, backward.x)
            rmsd_forward = self._distance(forward.x, x)
            rmsd_backward = self._distance(backward.x, x)
            distinct = all(
                rmsd > self._distinct_tol for rmsd in (rmsd_ends, rmsd_forward, rmsd_backward)
            )
            both_below = forward.energy_eh < energy and backward.energy_eh < energy

        verified = (
            forward is not None
            and backward is not None
            and forward.converged
            and backward.converged
            and distinct
            and both_below
        )
        return IRCReport(
            irc_verified=verified,
            mode=self._mode,
            mode_check=mode_check,
            n_below_cutoff=spectrum.n_below_cutoff,
            imaginary_freq_cm1=spectrum.imaginary_freq_cm1,
            frequencies_cm1=spectrum.frequencies_cm1,
            eigenvalues=spectrum.eigenvalues,
            soft_imaginary_modes=spectrum.soft_imaginary_modes,
            forward=forward,
            backward=backward,
            distinct=distinct,
            rmsd_endpoints=rmsd_ends,
            rmsd_forward_ts=rmsd_forward,
            rmsd_backward_ts=rmsd_backward,
            both_below_ts=both_below,
            energy_ts_eh=energy,
            masses_source=source,
            n_grad_calls=objective.n_grad_calls - counts[0],
            n_hess_calls=objective.n_hess_calls - counts[1],
            error=error,
            soft_modes=spectrum.soft_modes,
        )

    @staticmethod
    def attach(result: TSResult, report: IRCReport) -> TSResult:
        """Return a copy of ``result`` carrying the verdict of ``report``.

        Args:
            result: A search result; not modified.
            report: The check made at its structure.
        """
        scalars = {
            name: getattr(report, name)
            for name in report.__dataclass_fields__
            if name not in _NOT_SCALAR
        }
        update: dict[str, object] = {
            "irc_verified": report.irc_verified,
            "diagnostics": {
                **result.diagnostics,
                "masses_source": report.masses_source,
                "irc": scalars,
            },
        }
        if report.imaginary_freq_cm1 is not None:
            update["imaginary_freq_cm1"] = report.imaginary_freq_cm1
        return result.model_copy(update=update)

    def _resolve_masses(self, objective: Objective) -> tuple[Vector, str]:
        """Return one mass per atom and where it came from."""
        symbols = objective.template.symbols
        if self._masses is not None:
            if len(self._masses) != len(symbols):
                raise ValueError(f"{len(self._masses)} masses for {len(symbols)} atoms")
            return self._masses, _ARGUMENT_SOURCE
        # The lookup eta makes in src/eta_rxncat/thermo/masses.py.
        table = Chem.GetPeriodicTable()
        masses = [table.GetMostCommonIsotopeMass(symbol) for symbol in symbols]
        return np.array(masses, dtype=np.float64), _RDKIT_SOURCE

    def _frequencies(self, x: Vector, hessian: Vector, masses: Vector) -> _Spectrum:
        """Return the spectrum of the mass-weighted Hessian off the rigid modes."""
        inverse_root = np.repeat(1.0 / np.sqrt(masses), 3)
        weighted = hessian * np.outer(inverse_root, inverse_root)
        rigid = rigid_mode_basis(x, masses, self._rigid_modes)
        complement = np.linalg.qr(rigid, mode="complete")[0][:, rigid.shape[1] :]
        values, vectors = np.linalg.eigh(complement.T @ weighted @ complement)
        frequencies = np.sign(values) * np.sqrt(np.abs(values)) * CM1_PER_SQRT_EH_ANG2_AMU
        displacement = None
        if values.size:
            direction = _positive(complement @ vectors[:, 0])
            displacement = self._displacement * inverse_root * direction
        soft_modes = None
        if self._keep_soft_modes:
            soft = []
            for nu, vector in zip(frequencies, vectors.T, strict=True):
                if self._imag_cutoff <= nu < 0.0:
                    cartesian = inverse_root * (complement @ vector)
                    soft.append((float(nu), cartesian / np.linalg.norm(cartesian)))
            soft_modes = tuple(soft)
        return _Spectrum(
            n_below_cutoff=int(np.sum(frequencies < self._imag_cutoff)),
            imaginary_freq_cm1=(
                float(frequencies[0]) if values.size and frequencies[0] < 0.0 else None
            ),
            frequencies_cm1=tuple(float(nu) for nu in frequencies),
            eigenvalues=None,
            soft_imaginary_modes=tuple(
                float(nu) for nu in frequencies if self._imag_cutoff <= nu < 0.0
            ),
            displacement=displacement,
            soft_modes=soft_modes,
        )

    def _eigenvalues(self, hessian: Vector) -> _Spectrum:
        """Return the spectrum of the raw Hessian in working units."""
        values, vectors = np.linalg.eigh(hessian)
        return _Spectrum(
            n_below_cutoff=int(np.sum(values < self._eig_cutoff)),
            imaginary_freq_cm1=None,
            frequencies_cm1=None,
            eigenvalues=tuple(float(value) for value in values),
            soft_imaginary_modes=(),
            displacement=self._displacement * _positive(vectors[:, 0]),
        )

    def _distance(self, a: Vector, b: Vector) -> float:
        """Return the distance between two structures, aligned unless nothing is projected."""
        if self._rigid_modes == "auto":
            return kabsch_rmsd(a, b)
        return float(np.linalg.norm(a - b) / np.sqrt(a.size // 3))
