"""RFO minimisation on a Cartesian BFGS Hessian, in any coordinate system (mission 5.4 and 5.6).

The Hessian is held and updated in Cartesian space. Each step is taken in the non-redundant basis
``U_r`` of the range of the weighted B matrix, with frozen primitives projected out of it and
re-imposed on the new geometry. Everything is in Angstrom, Hartree, Hartree/Angstrom and
Hartree/Angstrom^2.

The rational-function step follows Banerjee, Adams, Simons and Shepard, J. Phys. Chem. 1985, 89,
52. The step machinery here is shared with the saddle-point optimizer.
"""

import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt import __version__
from eta_tsopt.coords.base import CoordinateSystem, wrap_angle
from eta_tsopt.coords.constants import SVD_CUTOFF
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.opt.objective import Objective
from eta_tsopt.traj import TrajectoryRecorder, gradient_norms, next_index
from eta_tsopt.types import Molecule
from eta_tsopt.units import HARTREE_EV

Vector = NDArray[np.float64]

FMAX_PHYSICAL: Final = 0.02 / HARTREE_EV
"""Convergence threshold on physical surfaces, Hartree/Angstrom (0.02 eV/Angstrom)."""

FMAX_SURFACE: Final = 1e-4
"""Convergence threshold on the Muller-Brown surface, in its own units."""

TRUST_RADIUS_MAX: Final = 0.15
"""Largest trust radius on the linearised Cartesian step, Angstrom."""

TRUST_RADIUS_MIN: Final = 1e-10
"""A rejected step that takes the trust radius below this stops the minimiser, Angstrom."""

STOP_REASONS: Final = (
    "converged",
    "max_steps",
    "max_hessian_refreshes",
    "min_trust_radius",
    "calculator_error",
    "coordinate_error",
)
"""Every value ``diagnostics["stop_reason"]`` can take."""

_INITIAL_HESSIANS: Final = ("identity", "exact")
# An update is skipped below these; the RFO denominators below _TINY carry no step.
_UPDATE_SKIP: Final = 1e-12
_TINY: Final = 1e-12


@dataclass(frozen=True)
class MinimizeResult:
    """Outcome of a minimisation.

    Attributes:
        converged: Whether the projected gradient at ``x`` met ``fmax``.
        x: Final coordinates in Angstrom, shape ``(3N,)``, read-only.
        molecule: The template at ``x``.
        energy_eh: Energy at ``x`` in Hartree; ``nan`` if no evaluation succeeded.
        gradient_max: Largest absolute component of the projected Cartesian gradient at ``x``
            in Hartree/Angstrom; ``nan`` if there is none.
        n_grad_calls: Gradient evaluations spent by this run.
        n_hess_calls: Hessian evaluations spent by this run.
        wall_time_sec: Wall time in seconds.
        diagnostics: Stop reason, step counts, settings and per-step records.
    """

    converged: bool
    x: Vector
    molecule: Molecule
    energy_eh: float
    gradient_max: float
    n_grad_calls: int
    n_hess_calls: int
    wall_time_sec: float
    diagnostics: dict[str, Any]


@dataclass(frozen=True)
class ReducedBasis:
    """The non-redundant basis of the range of the weighted B matrix at one geometry.

    Attributes:
        b: Weighted B matrix, shape ``(M, 3N)``.
        b_pinv: Its pseudo-inverse over the kept singular values, shape ``(3N, M)``.
        u_r: Orthonormal basis of its range, shape ``(M, rank)``.
        rank: Number of singular values above ``SVD_CUTOFF``.
    """

    b: Vector
    b_pinv: Vector
    u_r: Vector
    rank: int


def reduced_basis(coords: CoordinateSystem, x: ArrayLike) -> ReducedBasis:
    """Return the reduced step basis of ``coords`` at ``x``; ``coords`` must be built.

    Args:
        coords: A built coordinate system.
        x: Coordinates in Angstrom, shape ``(3N,)``.
    """
    b = coords.b_matrix(x)
    u, s, vt = np.linalg.svd(b, full_matrices=False)
    keep = s > SVD_CUTOFF
    u_r = u[:, keep]
    pinv = (vt[keep].T / s[keep]) @ u_r.T
    return ReducedBasis(b=b, b_pinv=pinv, u_r=u_r, rank=int(keep.sum()))


def frozen_projector(u_r: Vector, indices: Sequence[int]) -> Vector:
    """Return an orthonormal basis of the reduced steps that leave frozen coordinates unchanged.

    Args:
        u_r: Reduced basis, shape ``(M, r)``.
        indices: Rows of the frozen coordinates.

    Returns:
        ``V_free``, shape ``(r, r_free)``: the null space of ``u_r[indices]``, or the identity
        when nothing is frozen.
    """
    rank = u_r.shape[1]
    if not len(indices):
        return np.eye(rank)
    _, s, vt = np.linalg.svd(u_r[list(indices)], full_matrices=True)
    return np.asarray(vt[int(np.sum(s > SVD_CUTOFF)) :].T, dtype=np.float64)


def rfo_min_step(h: Vector, g: Vector) -> Vector:
    """Return the rational-function minimisation step ``-(H - lambda_n I)^-1 g``.

    ``lambda_n`` is the lowest eigenvalue of the augmented matrix ``[[H, g], [g^T, 0]]``. A mode
    whose shifted curvature vanishes (it then has no gradient component) gets no step.

    Args:
        h: Symmetric Hessian, shape ``(n, n)``.
        g: Gradient, shape ``(n,)``.
    """
    augmented = np.block([[h, g[:, None]], [g[None, :], np.zeros((1, 1))]])
    shift = np.linalg.eigvalsh(augmented)[0]
    values, vectors = np.linalg.eigh(h)
    denominator = values - shift
    components = vectors.T @ g
    scaled = np.divide(
        components, denominator, out=np.zeros_like(components), where=denominator > _TINY
    )
    return np.asarray(-vectors @ scaled, dtype=np.float64)


def bfgs_update(h: Vector, d: Vector, y: Vector) -> Vector:
    """Return the BFGS update of ``h`` for the step ``d`` and gradient change ``y``.

    ``h`` itself is returned, unchanged, when ``|y - H d| |d| < 1e-12``, when ``y.d <= 1e-12``,
    or when the curvature ``d.H d`` the formula divides by vanishes.

    Args:
        h: Symmetric Hessian, shape ``(n, n)``; not modified.
        d: Coordinate change, shape ``(n,)``.
        y: Gradient change, shape ``(n,)``.
    """
    hd = h @ d
    curvature = float(d @ hd)
    yd = float(y @ d)
    if (
        np.linalg.norm(y - hd) * np.linalg.norm(d) < _UPDATE_SKIP
        or yd <= _UPDATE_SKIP
        or curvature == 0.0
    ):
        return h
    new = h - np.outer(hd, hd) / curvature + np.outer(y, y) / yd
    return np.asarray(0.5 * (new + new.T), dtype=np.float64)


def base_diagnostics(
    *,
    objective: Objective,
    coords: CoordinateSystem,
    stop_reason: str,
    n_steps: int,
    fmax: float,
    max_steps: int,
    trust_radius_initial: float,
    trust_radius_final: float,
    n_hessian_refreshes: int,
    n_fd_gradient_runs: int,
    backtransform_fallbacks: int,
) -> dict[str, Any]:
    """Return the ``diagnostics`` keys every optimizer reports (mission 5.6).

    ``n_fd_gradient_runs`` is the count spent by this run, not the objective's total.
    """
    return {
        "stop_reason": stop_reason,
        "n_steps": n_steps,
        "fmax": fmax,
        "max_steps": max_steps,
        "trust_radius_initial": trust_radius_initial,
        "trust_radius_final": trust_radius_final,
        "n_hessian_refreshes": n_hessian_refreshes,
        "n_fd_gradient_runs": n_fd_gradient_runs,
        "hessian_method": objective.last_hessian_method,
        "coordinate_system": type(coords).__name__,
        "calculator": type(objective.calculator).__name__,
        "backtransform_fallbacks": backtransform_fallbacks,
        "ts_version": __version__,
    }


class GeodesicMinimizer:
    """RFO minimiser with a Cartesian BFGS Hessian and optionally frozen primitives."""

    def __init__(
        self,
        coords: CoordinateSystem,
        *,
        fmax: float,
        max_steps: int = 200,
        trust_radius: float = TRUST_RADIUS_MAX,
        frozen_primitive_indices: Sequence[int] = (),
        initial_hessian: str = "identity",
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the coordinates and the stopping and step settings.

        Args:
            coords: Coordinate system the steps are taken in; it is rebuilt during a run.
            fmax: Convergence threshold on the largest projected Cartesian gradient component,
                Hartree/Angstrom.
            max_steps: Cap on accepted plus rejected steps.
            trust_radius: Initial trust radius on the Cartesian step, in ``(0, 0.15]`` Angstrom.
            frozen_primitive_indices: Primitives held at their starting values. A rebuild must
                leave the same primitive at each index; only the active primitives of
                ``GeodesicInternals`` (indices 0 to k - 1) are stable in that way.
            initial_hessian: ``"identity"`` (1 Hartree/Angstrom^2) or ``"exact"``.
            recorder: Receives the steps of a relaxation that ends not converged, on the stream
                ``relax`` (none for one that converges); ``None`` (the default) records nothing.
                It never changes a result.

        Raises:
            ValueError: If ``trust_radius`` or ``initial_hessian`` is not allowed.
        """
        if not 0.0 < trust_radius <= TRUST_RADIUS_MAX:
            raise ValueError(f"trust_radius must be in (0, {TRUST_RADIUS_MAX}], got {trust_radius}")
        if initial_hessian not in _INITIAL_HESSIANS:
            raise ValueError(
                f"initial_hessian must be one of {_INITIAL_HESSIANS}, got {initial_hessian!r}"
            )
        self._coords = coords
        self._fmax = float(fmax)
        self._max_steps = max_steps
        self._trust_radius = float(trust_radius)
        self._frozen = tuple(frozen_primitive_indices)
        self._initial_hessian = initial_hessian
        self._recorder = recorder

    def minimize(self, objective: Objective, x0: ArrayLike) -> MinimizeResult:
        """Minimise ``objective`` from ``x0``.

        A calculator or coordinate failure does not raise: the result has ``converged=False``,
        the stop reason, and the last point at which both the evaluation and the coordinates
        succeeded.

        A step that raises the energy is rejected, and the trust radius is halved from the smaller
        of itself and that step's length, so the next trial is a different point. When this takes
        the radius below ``TRUST_RADIUS_MIN`` the run stops with ``min_trust_radius`` at the last
        accepted point.

        Args:
            objective: The calculator bound to its molecule.
            x0: Starting coordinates in Angstrom, shape ``(3N,)``; never modified.

        Raises:
            ValueError: If ``x0`` has another shape or is not finite, or a frozen index is out
                of range.
        """
        started = time.perf_counter()
        counts = (objective.n_grad_calls, objective.n_hess_calls, objective.n_fd_gradient_runs)
        coords, frozen = self._coords, self._frozen
        size = 3 * objective.template.n_atoms
        x = np.array(x0, dtype=np.float64)
        if x.shape != (size,) or not np.isfinite(x).all():
            raise ValueError(f"x0 must be {size} finite values, got shape {x.shape}")

        # The last point with both an evaluation and a projected gradient.
        good_x, good_energy, good_gmax = x, np.nan, np.nan
        radius = self._trust_radius
        n_steps = n_rejected = fallbacks = 0
        deviations: list[float] = []
        # Kept until the stop is known: only a relaxation that fails is recorded (C9).
        steps: list[tuple[Vector, float, float, float]] = []
        error: str | None = None
        try:
            coords.build(x)
            targets, held = self._freeze(x)
            value = objective.at(x, hessian=self._initial_hessian == "exact")
            energy, gradient = value.energy_eh, value.gradient_eh_per_ang
            hessian = value.hessian_eh_per_ang2
            if hessian is None:
                hessian = np.eye(size)

            while True:
                coords.build(x)
                self._check_frozen(held)
                basis = reduced_basis(coords, x)
                free = frozen_projector(basis.u_r, frozen)
                # Columns: the free directions in the weighted internals.
                directions = basis.u_r @ free
                g_free = directions.T @ (basis.b_pinv.T @ gradient)
                gmax = float(np.abs(basis.b.T @ (directions @ g_free)).max())
                good_x, good_energy, good_gmax = x, energy, gmax
                if gmax <= self._fmax:
                    stop_reason = "converged"
                    break
                if n_steps >= self._max_steps:
                    stop_reason = "max_steps"
                    break

                h_q = coords.hessian_to_internal(x, hessian, gradient)
                h_free = directions.T @ h_q @ directions
                h_free = 0.5 * (h_free + h_free.T)
                step = rfo_min_step(h_free, g_free)
                length = float(np.linalg.norm(basis.b_pinv @ (directions @ step)))
                if length > radius:
                    step = step * (radius / length)
                    length = radius
                predicted = float(g_free @ step + 0.5 * step @ h_free @ step)

                moved = coords.step_cartesian(x, (directions @ step) / coords.weights)
                if not moved.converged:
                    fallbacks += 1
                x_new = moved.x
                if frozen:
                    x_new = coords.enforce(x_new, frozen, targets)

                new = objective.at(x_new)
                n_steps += 1
                if self._recorder is not None:
                    gnorm, fmax_cart = gradient_norms(new.gradient_eh_per_ang)
                    steps.append((np.array(x_new), float(new.energy_eh), gnorm, fmax_cart))
                change = new.energy_eh - energy
                ratio = change / predicted if abs(predicted) > _TINY else 1.0
                if change > 0.0:
                    # Rejected: the same x, g and H give the same direction, so the radius has
                    # to drop below this step's length or the same point is evaluated again.
                    radius = min(radius, length) / 2.0
                elif ratio < 0.25:
                    radius /= 2.0
                elif ratio > 0.75 and length >= 0.99 * radius:
                    radius = min(2.0 * radius, TRUST_RADIUS_MAX)

                if change > 0.0:
                    n_rejected += 1
                    # Further halving would end below the floating-point resolution of x.
                    if radius < TRUST_RADIUS_MIN:
                        stop_reason = "min_trust_radius"
                        break
                    continue
                hessian = bfgs_update(hessian, x_new - x, new.gradient_eh_per_ang - gradient)
                x, energy, gradient = x_new, new.energy_eh, new.gradient_eh_per_ang
                if frozen:
                    deviations.append(self._deviation(x, targets))
        except CalculatorError as exc:
            stop_reason, error = "calculator_error", str(exc)
        except CoordinateError as exc:
            stop_reason, error = "coordinate_error", str(exc)

        if self._recorder is not None and stop_reason != "converged":
            self._record_failed(steps, stop_reason)

        diagnostics = base_diagnostics(
            objective=objective,
            coords=coords,
            stop_reason=stop_reason,
            n_steps=n_steps,
            fmax=self._fmax,
            max_steps=self._max_steps,
            trust_radius_initial=self._trust_radius,
            trust_radius_final=radius,
            n_hessian_refreshes=0,
            n_fd_gradient_runs=objective.n_fd_gradient_runs - counts[2],
            backtransform_fallbacks=fallbacks,
        )
        diagnostics["n_rejected"] = n_rejected
        diagnostics["initial_hessian"] = self._initial_hessian
        diagnostics["frozen_max_deviation"] = deviations
        if error is not None:
            diagnostics["error"] = error

        final = np.array(good_x)
        final.flags.writeable = False
        return MinimizeResult(
            converged=stop_reason == "converged",
            x=final,
            molecule=objective.template.with_coordinates(final),
            energy_eh=float(good_energy),
            gradient_max=float(good_gmax),
            n_grad_calls=objective.n_grad_calls - counts[0],
            n_hess_calls=objective.n_hess_calls - counts[1],
            wall_time_sec=time.perf_counter() - started,
            diagnostics=diagnostics,
        )

    def _record_failed(
        self, steps: Sequence[tuple[Vector, float, float, float]], stop_reason: str
    ) -> None:
        """Write the steps of a relaxation that did not converge; the last carries the stop."""
        recorder = self._recorder
        if recorder is None or not steps:
            return
        relax = next_index(recorder, "relax", "relax")
        for number, (x, energy, gnorm, fmax) in enumerate(steps, start=1):
            recorder.frame(
                "relax",
                x,
                relax=relax,
                step=number,
                energy_eh=energy,
                gnorm_eh_per_ang=gnorm,
                fmax_eh_per_ang=fmax,
                stop_reason=stop_reason if number == len(steps) else None,
            )

    def _freeze(self, x: Vector) -> tuple[Vector, dict[int, tuple[str, tuple[int, ...]]]]:
        """Return the targets of the frozen primitives at ``x`` and which primitives they are."""
        if not self._frozen:
            return np.empty(0), {}
        primitives = self._coords.primitives
        bad = [i for i in self._frozen if not 0 <= i < len(primitives)]
        if bad:
            raise ValueError(f"frozen indices {bad} out of range for {len(primitives)} primitives")
        held: dict[int, tuple[str, tuple[int, ...]]] = {
            i: (primitives[i].kind, primitives[i].atoms) for i in self._frozen
        }
        return self._coords.values(x)[list(self._frozen)], held

    def _check_frozen(self, held: dict[int, tuple[str, tuple[int, ...]]]) -> None:
        """Check that a rebuild left every frozen primitive at its index."""
        primitives = self._coords.primitives if held else ()
        for index, identity in held.items():
            if index >= len(primitives) or (
                (primitives[index].kind, primitives[index].atoms) != identity
            ):
                raise CoordinateError(f"frozen primitive {index} changed on rebuild")

    def _deviation(self, x: Vector, targets: Vector) -> float:
        """Return the largest distance of a frozen primitive from its target at ``x``."""
        primitives = self._coords.primitives
        difference = targets - self._coords.values(x)[list(self._frozen)]
        periodic = np.array([primitives[i].kind == "dihedral" for i in self._frozen], dtype=bool)
        difference[periodic] = wrap_angle(difference[periodic])
        return float(np.abs(difference).max())
