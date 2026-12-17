"""Mode-following P-RFO saddle search on a Cartesian Hessian (mission 5.5 and 5.6).

One exact Hessian starts the run; after that it is updated by Bofill's formula and recomputed only
when the trust radius collapses, the Hessian keeps the wrong number of negative eigenvalues, or the
index guard rejects a step. The guard returns to a point with exactly one negative eigenvalue when
the step from it reaches a point without exactly one. Each step maximises along one followed mode
and minimises along the rest, in the non-redundant basis of the range of the weighted B matrix.
Everything is in Angstrom, Hartree, Hartree/Angstrom and Hartree/Angstrom^2.

The partitioned rational-function step follows Baker, J. Comput. Chem. 1986, 7, 385, and the update
Bofill, J. Comput. Chem. 1994, 15, 1.
"""

import time
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.base import CoordinateSystem
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.opt.minimize import (
    FMAX_PHYSICAL,
    TRUST_RADIUS_MAX,
    base_diagnostics,
    reduced_basis,
    rfo_min_step,
)
from eta_tsopt.opt.objective import Objective
from eta_tsopt.traj import TrajectoryRecorder, gradient_norms
from eta_tsopt.types import TSResult

Vector = NDArray[np.float64]

# Triggers of an exact-Hessian refresh.
_REFRESH_RADIUS: Final = 1e-3
_REFRESH_STREAK: Final = 3
_NEGATIVE_EIGENVALUE: Final = -1e-6
# Below these an update term, an RFO denominator or a predicted change carries no information.
_UPDATE_SKIP: Final = 1e-12
_TINY: Final = 1e-12


def bofill_update(h: Vector, d: Vector, y: Vector) -> Vector:
    """Return the Bofill update of ``h`` for the step ``d`` and gradient change ``y``.

    With ``xi = y - H d`` it mixes the Murtagh-Sargent (SR1) and Powell-symmetric-Broyden updates
    by ``phi = (xi.d)^2 / (|xi|^2 |d|^2)``. ``h`` itself is returned, unchanged, when
    ``|xi| |d| < 1e-12``.

    Args:
        h: Symmetric Hessian, shape ``(n, n)``; not modified.
        d: Coordinate change, shape ``(n,)``.
        y: Gradient change, shape ``(n,)``.
    """
    xi = y - h @ d
    if np.linalg.norm(xi) * np.linalg.norm(d) < _UPDATE_SKIP:
        return h
    dd = float(d @ d)
    xd = float(xi @ d)
    psb = (np.outer(xi, d) + np.outer(d, xi)) / dd - xd * np.outer(d, d) / dd**2
    phi = 0.0
    murtagh_sargent = np.zeros_like(h)
    if abs(xd) > _UPDATE_SKIP:
        phi = xd**2 / (float(xi @ xi) * dd)
        murtagh_sargent = np.outer(xi, xi) / xd
    new = h + phi * murtagh_sargent + (1.0 - phi) * psb
    return np.asarray(0.5 * (new + new.T), dtype=np.float64)


def _prfo_step(values: Vector, vectors: Vector, g: Vector, followed: int) -> Vector:
    """Return the step uphill along eigenvector ``followed`` and downhill along the others."""
    components = vectors.T @ g
    scaled = np.zeros_like(components)
    curvature, slope = float(values[followed]), float(components[followed])
    shift = 0.5 * curvature + 0.5 * np.sqrt(curvature**2 + 4.0 * slope**2)
    if abs(curvature - shift) > _TINY:
        scaled[followed] = -slope / (curvature - shift)
    others = np.arange(len(values)) != followed
    scaled[others] = rfo_min_step(np.diag(values[others]), components[others])
    return np.asarray(vectors @ scaled, dtype=np.float64)


class GeodesicPRFOOptimizer:
    """Mode-following P-RFO with a trust radius, Bofill updates and bounded Hessian refreshes."""

    def __init__(
        self,
        coords: CoordinateSystem,
        *,
        trust_radius: float = TRUST_RADIUS_MAX,
        fmax: float = FMAX_PHYSICAL,
        max_steps: int = 100,
        max_hessian_refreshes: int = 3,
        initial_mode: ArrayLike | None = None,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the coordinates and the stopping and step settings.

        Args:
            coords: Coordinate system the steps are taken in; it is rebuilt during a run.
            trust_radius: Initial trust radius on the Cartesian step, in ``(0, 0.15]`` Angstrom.
            fmax: Convergence threshold on the largest projected Cartesian gradient component,
                Hartree/Angstrom.
            max_steps: Cap on steps, including those the index guard rejects.
            max_hessian_refreshes: Cap on exact Hessians after the first.
            initial_mode: Cartesian ``(3N,)`` direction; the first followed mode is the one with
                the largest overlap with it. By default the lowest mode is followed.
            recorder: Receives one frame per step on the stream ``prfo``, from values the step
                already holds; ``None`` (the default) records nothing. It never changes a result.

        Raises:
            ValueError: If ``trust_radius`` is out of range, or ``initial_mode`` is not a finite
                non-zero vector.
        """
        if not 0.0 < trust_radius <= TRUST_RADIUS_MAX:
            raise ValueError(f"trust_radius must be in (0, {TRUST_RADIUS_MAX}], got {trust_radius}")
        mode = None
        if initial_mode is not None:
            mode = np.array(initial_mode, dtype=np.float64)
            norm = float(np.linalg.norm(mode))
            if mode.ndim != 1 or not 0.0 < norm < np.inf:
                raise ValueError("initial_mode must be a finite non-zero (3N,) vector")
            mode = mode / norm
        self._coords = coords
        self._trust_radius = float(trust_radius)
        self._fmax = float(fmax)
        self._max_steps = max_steps
        self._max_refreshes = max_hessian_refreshes
        self._initial_mode = mode
        self._recorder = recorder

    def _frame(
        self,
        x: Vector,
        gradient: Vector,
        energy: float,
        step: int,
        followed_eig: float | None,
        n_neg: int | None,
        accepted: bool,
        trust: float,
    ) -> None:
        """Record the point ``x`` the search decided at, from values already computed."""
        if self._recorder is None:
            return
        gnorm, fmax = gradient_norms(gradient)
        self._recorder.frame(
            "prfo",
            x,
            step=step,
            energy_eh=float(energy),
            gnorm_eh_per_ang=gnorm,
            fmax_eh_per_ang=fmax,
            followed_eig=followed_eig,
            n_neg=n_neg,
            accepted=accepted,
            trust_ang=float(trust),
        )

    def optimize(self, objective: Objective, x0: ArrayLike) -> TSResult:
        """Search for a first-order saddle point of ``objective`` from ``x0``.

        A calculator or coordinate failure does not raise: the result has ``converged=False``,
        the stop reason, and the last point at which both the evaluation and the coordinates
        succeeded.

        A step from a point whose internal Hessian has exactly one negative eigenvalue to one
        without exactly one is rejected: the search returns, takes an exact Hessian there (one of
        the refreshes) and halves the trust radius below the rejected step's length.

        Args:
            objective: The calculator bound to its molecule.
            x0: Starting coordinates in Angstrom, shape ``(3N,)``; never modified.

        Returns:
            The result, with ``irc_verified=False`` and no imaginary frequency: only
            ``IRCVerifier.attach`` sets those.

        Raises:
            ValueError: If ``x0`` or ``initial_mode`` has another shape, or ``x0`` is not finite.
        """
        started = time.perf_counter()
        counts = (objective.n_grad_calls, objective.n_hess_calls, objective.n_fd_gradient_runs)
        coords, previous = self._coords, self._initial_mode
        size = 3 * objective.template.n_atoms
        x = np.array(x0, dtype=np.float64)
        if x.shape != (size,) or not np.isfinite(x).all():
            raise ValueError(f"x0 must be {size} finite values, got shape {x.shape}")
        if previous is not None and previous.shape != (size,):
            raise ValueError(f"initial_mode must have shape ({size},), got {previous.shape}")

        good_x, good_energy = x, np.nan
        radius = self._trust_radius
        n_steps = n_rejected = n_refreshes = streak = fallbacks = 0
        # The point the last step left, with the mode followed before it, the step's Cartesian
        # length and that point's count of negative eigenvalues.
        origin: tuple[Vector, float, Vector, Vector | None, float, int] | None = None
        overlaps: list[float] = []
        followed_values: list[float] = []
        negatives: list[int] = []
        singular_values: list[float] = []
        error: str | None = None
        try:
            coords.build(x)
            value = objective.at(x, hessian=True)
            energy, gradient = value.energy_eh, value.gradient_eh_per_ang
            hessian = value.hessian_eh_per_ang2
            assert hessian is not None  # Objective.at raises rather than omit it.

            stop_reason = ""
            while not stop_reason:
                redo = False
                # Runs again after an exact Hessian: a refresh, or a rejected step.
                while True:
                    coords.build(x)
                    basis = reduced_basis(coords, x)
                    g_r = basis.u_r.T @ (basis.b_pinv.T @ gradient)
                    if not redo:
                        singular_values.append(coords.min_singular_value(x))
                    gmax = float(np.abs(basis.b.T @ (basis.u_r @ g_r)).max())
                    good_x, good_energy = x, energy
                    if gmax <= self._fmax:
                        stop_reason = "converged"
                        break
                    if n_steps >= self._max_steps:
                        stop_reason = "max_steps"
                        break

                    h_q = coords.hessian_to_internal(x, hessian, gradient)
                    h_r = basis.u_r.T @ h_q @ basis.u_r
                    values, vectors = np.linalg.eigh(0.5 * (h_r + h_r.T))
                    n_negative = int(np.sum(values < _NEGATIVE_EIGENVALUE))
                    if redo:
                        break
                    negatives.append(n_negative)
                    # The index guard: the step here lost the single negative eigenvalue.
                    rejected = origin is not None and origin[5] == 1 and n_negative != 1
                    if rejected:
                        assert origin is not None
                        self._frame(x, gradient, energy, n_steps, None, n_negative, False, radius)
                        x, energy, gradient, previous, length = origin[:5]
                        good_x, good_energy = x, energy
                        n_rejected += 1
                    else:
                        streak = 0 if n_negative == 1 else streak + 1
                        if radius >= _REFRESH_RADIUS and streak < _REFRESH_STREAK:
                            break
                    if n_refreshes >= self._max_refreshes:
                        stop_reason = "max_hessian_refreshes"
                        if not rejected:
                            # The point returned is x itself; a rejection returns the origin,
                            # which was framed when the search stepped from it.
                            self._frame(
                                x, gradient, energy, n_steps, None, n_negative, True, radius
                            )
                        break
                    value = objective.at(x, hessian=True)
                    energy, gradient = value.energy_eh, value.gradient_eh_per_ang
                    hessian = value.hessian_eh_per_ang2
                    assert hessian is not None
                    n_refreshes += 1
                    # After a rejection the radius must end below the step that failed.
                    radius = min(radius, length) / 2.0 if rejected else TRUST_RADIUS_MAX
                    streak, redo = 0, True
                if stop_reason:
                    break

                to_cartesian = basis.b_pinv @ basis.u_r
                images = to_cartesian @ vectors
                images = images / np.linalg.norm(images, axis=0)
                if previous is None:
                    followed = 0
                else:
                    projections = np.abs(images.T @ previous)
                    followed = int(np.argmax(projections))
                    overlaps.append(float(projections[followed]))
                before, previous = previous, images[:, followed]
                followed_values.append(float(values[followed]))
                self._frame(
                    x, gradient, energy, n_steps, float(values[followed]), n_negative, True, radius
                )

                step = _prfo_step(values, vectors, g_r, followed)
                length = float(np.linalg.norm(to_cartesian @ step))
                if length > radius:
                    step = step * (radius / length)
                    length = radius
                predicted = float(g_r @ step + 0.5 * step @ h_r @ step)

                moved = coords.step_cartesian(x, (basis.u_r @ step) / coords.weights)
                if not moved.converged:
                    fallbacks += 1
                x_new = moved.x
                new = objective.at(x_new)
                n_steps += 1
                if abs(predicted) > _TINY:
                    ratio = (new.energy_eh - energy) / predicted
                    if ratio < 0.25 or ratio > 1.75:
                        radius /= 2.0
                    elif 0.75 <= ratio <= 1.25:
                        radius = min(2.0 * radius, TRUST_RADIUS_MAX)

                origin = (x, energy, gradient, before, length, n_negative)
                hessian = bofill_update(hessian, x_new - x, new.gradient_eh_per_ang - gradient)
                x, energy, gradient = x_new, new.energy_eh, new.gradient_eh_per_ang
            if stop_reason in ("converged", "max_steps"):
                # The point the search ended at has no step of its own.
                self._frame(x, gradient, energy, n_steps, None, None, True, radius)
        except CalculatorError as exc:
            stop_reason, error = "calculator_error", str(exc)
        except CoordinateError as exc:
            stop_reason, error = "coordinate_error", str(exc)

        diagnostics = base_diagnostics(
            objective=objective,
            coords=coords,
            stop_reason=stop_reason,
            n_steps=n_steps,
            fmax=self._fmax,
            max_steps=self._max_steps,
            trust_radius_initial=self._trust_radius,
            trust_radius_final=radius,
            n_hessian_refreshes=n_refreshes,
            n_fd_gradient_runs=objective.n_fd_gradient_runs - counts[2],
            backtransform_fallbacks=fallbacks,
        )
        diagnostics["n_rejected"] = n_rejected
        diagnostics["initial_hessian"] = "exact"
        diagnostics["frozen_max_deviation"] = []
        diagnostics["mode_overlap"] = overlaps
        diagnostics["followed_eigenvalue"] = followed_values
        diagnostics["n_negative_eigenvalues"] = negatives
        diagnostics["min_singular_value"] = singular_values
        if error is not None:
            diagnostics["error"] = error

        return TSResult(
            converged=stop_reason == "converged",
            method_used="prfo",
            tier_used="none",
            ts_molecule=objective.template.with_coordinates(good_x),
            energy_ha=float(good_energy),
            imaginary_freq_cm1=None,
            irc_verified=False,
            n_grad_calls=objective.n_grad_calls - counts[0],
            n_hess_calls=objective.n_hess_calls - counts[1],
            wall_time_sec=time.perf_counter() - started,
            diagnostics=diagnostics,
        )
