"""Hessian-free saddle search: Lanczos on finite-difference Hessian-vector products (B0).

``lanczos_lowest`` finds the lowest Ritz pair of a symmetric operator from matrix-vector products
alone (Lanczos 1950, with full reorthogonalisation after Paige 1972). ``GeodesicLanczosRFO`` applies
it to the reduced internal Hessian: at each macro-step the lowest eigenpair comes from
finite-difference Hessian-vector products of the gradient (two gradient calls each, never a
Hessian). The pair is spliced into a Bofill-updated model Hessian by projected replacement, and the
partitioned rational-function step of Baker (J. Comput. Chem. 1986, 7, 385) follows the lowest mode
under the trust rule of the P-RFO optimizer. The update is Bofill, J. Comput. Chem. 1994, 15, 1.

Each product displaces in the weighted internal coordinates first and falls back to a Cartesian
displacement for that product only if a back-transformation fails. Everything is in Angstrom,
Hartree, Hartree/Angstrom and Hartree/Angstrom^2.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.base import CoordinateSystem
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.opt.minimize import (
    FMAX_PHYSICAL,
    TRUST_RADIUS_MAX,
    TRUST_RADIUS_MIN,
    ReducedBasis,
    base_diagnostics,
    reduced_basis,
)
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import _prfo_step, bofill_update
from eta_tsopt.traj import TrajectoryRecorder, gradient_norms
from eta_tsopt.types import TSResult

Vector = NDArray[np.float64]

HVP_EPSILON: Final = 1e-4
"""Displacement of the internal-path product, in weighted internal units."""

HVP_EPSILON_CARTESIAN: Final = 1e-4
"""Displacement of the Cartesian fallback product, Angstrom."""

HVP_PATHS: Final = ("internal", "cartesian")
"""The values of one entry of ``diagnostics["hvp_paths"]``."""

MAX_LANCZOS: Final = 6
"""Lanczos iterations per macro-step while the gradient is above the threshold."""

LANCZOS_TOL_REL: Final = 1e-2
"""Relative residual tolerance of the lowest Ritz value."""

LANCZOS_TOL_ABS: Final = 1e-4
"""Absolute residual tolerance, Hartree per (weighted internal unit) squared."""

MAX_CONSECUTIVE_REJECTIONS: Final = 8
"""Rejections by the Lanczos-sign guard in a row that end the search as ``index_lost``."""

LANCZOS_STOP_REASONS: Final = (
    "converged",
    "not_a_saddle",
    "higher_order_saddle",
    "index_lost",
    "max_steps",
    "min_trust_radius",
    "calculator_error",
    "coordinate_error",
)
"""Every value ``diagnostics["stop_reason"]`` of ``GeodesicLanczosRFO`` can take."""

_BREAKDOWN: Final = 1e-12
_TINY: Final = 1e-12
_MIN_START_NORM: Final = 1e-8


@dataclass(frozen=True)
class LanczosResult:
    """The lowest Ritz pair of a Lanczos run.

    Attributes:
        theta1: Lowest Ritz value, an upper bound of the lowest eigenvalue.
        vector: Its unit Ritz vector, read-only.
        theta2: Second Ritz value, an upper bound of the second eigenvalue; ``nan`` after one
            iteration.
        residual: Lanczos residual of the lowest pair.
        n_iter: Iterations performed.
        n_matvec: Matrix-vector products made (equal to ``n_iter``).
        converged: Whether the residual tolerance, a breakdown or the full dimension was reached.
    """

    theta1: float
    vector: Vector
    theta2: float
    residual: float
    n_iter: int
    n_matvec: int
    converged: bool


def lanczos_lowest(
    matvec: Callable[[Vector], Vector],
    v0: ArrayLike,
    *,
    max_iter: int,
    tol_abs: float = LANCZOS_TOL_ABS,
    tol_rel: float = LANCZOS_TOL_REL,
) -> LanczosResult:
    """Return the lowest Ritz pair of a symmetric operator by the Lanczos method.

    Every product is orthogonalised against all earlier Lanczos vectors, by classical Gram-Schmidt
    applied twice. The run is converged when the residual of the lowest pair is at most
    ``tol_rel * |theta1| + tol_abs``, when the recursion breaks down (an invariant subspace), or
    when the Krylov space has the dimension of the operator.

    Args:
        matvec: Maps a ``(n,)`` array to a ``(n,)`` array; assumed symmetric.
        v0: Start vector, shape ``(n,)``, finite and non-zero; never modified.
        max_iter: Most iterations (and products), at least 1.
        tol_abs: Absolute residual tolerance.
        tol_rel: Relative residual tolerance.

    Returns:
        The lowest Ritz pair and the run's counts.

    Raises:
        ValueError: If ``v0`` is not a finite non-zero vector, ``max_iter`` is not an integer of
            at least 1, or ``matvec`` returns an array of another shape.
    """
    start = np.array(v0, dtype=np.float64)
    norm = float(np.linalg.norm(start)) if start.ndim == 1 else 0.0
    if start.ndim != 1 or not np.isfinite(start).all() or not 0.0 < norm < np.inf:
        raise ValueError("v0 must be a finite non-zero (n,) vector")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int | np.integer) or max_iter < 1:
        raise ValueError(f"max_iter must be an integer of at least 1, got {max_iter!r}")
    n = start.size
    kmax = min(int(max_iter), n)
    q = np.zeros((n, kmax))
    q[:, 0] = start / norm
    alphas: list[float] = []
    betas: list[float] = []
    for k in range(kmax):
        w = np.array(matvec(q[:, k].copy()), dtype=np.float64)
        if w.shape != (n,):
            raise ValueError(f"matvec must return shape ({n},), got {w.shape}")
        alpha = float(q[:, k] @ w)
        w = w - alpha * q[:, k]
        if k:
            w = w - betas[-1] * q[:, k - 1]
        for _ in range(2):
            w = w - q[:, : k + 1] @ (q[:, : k + 1].T @ w)
        beta = float(np.linalg.norm(w))
        alphas.append(alpha)
        t = np.diag(alphas)
        if k:
            t = t + np.diag(betas, 1) + np.diag(betas, -1)
        values, vectors = np.linalg.eigh(t)
        s = vectors[:, 0]
        residual = beta * abs(float(s[-1]))
        converged = (
            residual <= tol_rel * abs(float(values[0])) + tol_abs
            or beta <= _BREAKDOWN * max(1.0, float(np.abs(t).max()))
            or k + 1 == n
        )
        if converged or k + 1 == kmax:
            ritz = q[:, : k + 1] @ s
            ritz = ritz / np.linalg.norm(ritz)
            ritz.flags.writeable = False
            return LanczosResult(
                theta1=float(values[0]),
                vector=ritz,
                theta2=float(values[1]) if k else float("nan"),
                residual=residual,
                n_iter=k + 1,
                n_matvec=k + 1,
                converged=bool(converged),
            )
        betas.append(beta)
        q[:, k + 1] = w / beta
    raise AssertionError("unreachable: the last iteration returns")  # pragma: no cover


class _ReducedHVP:
    """The reduced Hessian-vector product ``A u = U_r^T H_q U_r u`` at one built point.

    ``u`` is a reduced vector, so the weighted internal direction ``U_r u`` lies in the range of
    the B matrix and no redundant component is ever displaced. The coordinates are never rebuilt
    here, so both displacements of every product use one set of primitives and weights.
    """

    def __init__(
        self,
        objective: Objective,
        coords: CoordinateSystem,
        x: Vector,
        basis: ReducedBasis,
        gradient: Vector,
        *,
        epsilon: float,
        epsilon_cartesian: float,
    ) -> None:
        """Hold the point, its basis and gradient, and the curvature term ``C_r``."""
        self._objective = objective
        self._coords = coords
        self._x = x
        self._basis = basis
        self._epsilon = epsilon
        self._epsilon_cartesian = epsilon_cartesian
        self._to_cartesian = basis.b_pinv @ basis.u_r
        curvature = coords.hessian_to_internal(x, np.zeros((x.size, x.size)), gradient)
        self._curvature = basis.u_r.T @ curvature @ basis.u_r

    def internal(self, u: Vector) -> Vector | None:
        """Return ``A u`` from displacements in the weighted internals, or ``None``.

        Both back-transformations run before any gradient call, so a failure costs none. The
        pseudo-inverse of B is taken at each displaced point, which carries the curvature term.
        """
        norm = float(np.linalg.norm(u))
        direction = self._basis.u_r @ (u / norm)
        step = self._epsilon * direction / self._coords.weights
        plus = self._coords.step_cartesian(self._x, step)
        minus = self._coords.step_cartesian(self._x, -step)
        if not (plus.converged and minus.converged):
            return None
        g_plus = self._objective.at(plus.x).gradient_eh_per_ang
        g_minus = self._objective.at(minus.x).gradient_eh_per_ang
        difference = (
            self._coords.b_pinv(plus.x).T @ g_plus - self._coords.b_pinv(minus.x).T @ g_minus
        )
        return np.asarray(
            norm * (self._basis.u_r.T @ difference) / (2.0 * self._epsilon), dtype=np.float64
        )

    def cartesian(self, u: Vector) -> Vector:
        """Return ``A u`` from a Cartesian displacement, with the curvature term added."""
        d = self._to_cartesian @ u
        h = float(np.linalg.norm(d))
        unit = d / h
        eps = self._epsilon_cartesian
        g_plus = self._objective.at(self._x + eps * unit).gradient_eh_per_ang
        g_minus = self._objective.at(self._x - eps * unit).gradient_eh_per_ang
        difference = (g_plus - g_minus) * h / (2.0 * eps)
        return np.asarray(
            self._basis.u_r.T @ (self._basis.b_pinv.T @ difference) + self._curvature @ u,
            dtype=np.float64,
        )

    def __call__(self, u: Vector) -> tuple[Vector, str]:
        """Return ``A u`` and the path taken: the internal one, else the Cartesian one."""
        result = self.internal(u)
        if result is not None:
            return result, "internal"
        return self.cartesian(u), "cartesian"


def _projected_model(h_r: Vector, theta1: float, vector: Vector) -> Vector:
    """Return ``P H P + theta1 v v^T`` with ``P = I - v v^T``: ``v`` becomes an eigenvector."""
    projector = np.eye(len(vector)) - np.outer(vector, vector)
    model = projector @ h_r @ projector + theta1 * np.outer(vector, vector)
    return np.asarray(0.5 * (model + model.T), dtype=np.float64)


@dataclass(frozen=True)
class _Origin:
    """The accepted point the last step left, for the Lanczos-sign guard to return to."""

    x: Vector
    energy: float
    gradient: Vector
    h_x: Vector
    carried: Vector | None
    theta1: float
    lanczos: LanczosResult
    length: float


def _positive_finite(value: float, name: str) -> float:
    """Return ``value`` as a float, or raise ``ValueError`` unless it is positive and finite."""
    number = float(value)
    if not 0.0 < number < np.inf:
        raise ValueError(f"{name} must be positive and finite, got {value}")
    return number


def _at_least_one(value: int, name: str) -> int:
    """Return ``value``, or raise ``ValueError`` unless it is an integer of at least 1."""
    if isinstance(value, bool) or not isinstance(value, int | np.integer) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")
    return int(value)


class GeodesicLanczosRFO:
    """Saddle search from Lanczos on Hessian-vector products, with no Hessian call (B0)."""

    def __init__(
        self,
        coords: CoordinateSystem,
        *,
        trust_radius: float = TRUST_RADIUS_MAX,
        fmax: float = FMAX_PHYSICAL,
        max_steps: int = 200,
        max_lanczos: int = MAX_LANCZOS,
        hvp_epsilon: float = HVP_EPSILON,
        hvp_epsilon_cartesian: float = HVP_EPSILON_CARTESIAN,
        lanczos_tol_abs: float = LANCZOS_TOL_ABS,
        seed: int = 0,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the coordinates and the stopping, step and Lanczos settings.

        Args:
            coords: Coordinate system the steps are taken in; it is rebuilt during a run.
            trust_radius: Initial trust radius on the Cartesian step, in ``(0, 0.15]`` Angstrom.
            fmax: Convergence threshold on the largest projected Cartesian gradient component,
                Hartree/Angstrom.
            max_steps: Cap on steps, including those the Lanczos-sign guard rejects.
            max_lanczos: Lanczos iterations per macro-step while the gradient is above ``fmax``.
            hvp_epsilon: Displacement of the internal-path product, weighted internal units.
            hvp_epsilon_cartesian: Displacement of the Cartesian fallback product, Angstrom.
            lanczos_tol_abs: Absolute residual tolerance of the lowest Ritz pair.
            seed: Seed of the generator that draws a start vector when no mode is carried.
            recorder: Receives one frame per macro-step on the stream ``lanczos``, from values the
                step already holds; ``None`` (the default) records nothing. It never changes a
                result.

        Raises:
            ValueError: If ``trust_radius`` is outside ``(0, 0.15]``, a float setting is not
                positive and finite, an integer setting is below 1 (``seed`` below 0).
        """
        if not 0.0 < trust_radius <= TRUST_RADIUS_MAX:
            raise ValueError(f"trust_radius must be in (0, {TRUST_RADIUS_MAX}], got {trust_radius}")
        if isinstance(seed, bool) or not isinstance(seed, int | np.integer) or seed < 0:
            raise ValueError(f"seed must be an integer of at least 0, got {seed!r}")
        self._coords = coords
        self._trust_radius = float(trust_radius)
        self._fmax = _positive_finite(fmax, "fmax")
        self._max_steps = _at_least_one(max_steps, "max_steps")
        self._max_lanczos = _at_least_one(max_lanczos, "max_lanczos")
        self._epsilon = _positive_finite(hvp_epsilon, "hvp_epsilon")
        self._epsilon_cartesian = _positive_finite(hvp_epsilon_cartesian, "hvp_epsilon_cartesian")
        self._tol_abs = _positive_finite(lanczos_tol_abs, "lanczos_tol_abs")
        self._seed = int(seed)
        self._recorder = recorder

    def _frame(
        self,
        x: Vector,
        gradient: Vector,
        energy: float,
        step: int,
        lanczos: LanczosResult,
        accepted: bool,
    ) -> None:
        """Record the point ``x`` the search decided at, from values already computed."""
        if self._recorder is None:
            return
        gnorm, fmax = gradient_norms(gradient)
        # From the two lowest Ritz values alone: 0, 1 or 2 (2 meaning two or more).
        n_neg = int(lanczos.theta1 < 0.0) + int(lanczos.theta1 < 0.0 and lanczos.theta2 < 0.0)
        self._recorder.frame(
            "lanczos",
            x,
            step=step,
            energy_eh=float(energy),
            gnorm_eh_per_ang=gnorm,
            fmax_eh_per_ang=fmax,
            lambda_min=float(lanczos.theta1),
            lambda_2=float(lanczos.theta2),
            n_neg=n_neg,
            accepted=accepted,
        )

    def optimize(self, objective: Objective, x0: ArrayLike) -> TSResult:
        """Search for a saddle point of ``objective`` from ``x0``, without a Hessian.

        A calculator or coordinate failure does not raise: the result has ``converged=False``,
        the stop reason, and the last point at which both the evaluation and the coordinates
        succeeded.

        ``converged=True`` proves at least one negative curvature direction at a point whose
        projected gradient meets ``fmax``, not exactly one: the lowest Ritz value is negative. A
        second negative Ritz value stops the run as ``higher_order_saddle``. Krylov methods see one
        copy of a degenerate eigenvalue, so a degenerate lowest pair can pass as ``converged``.
        The index of the saddle is verified only by ``IRCVerifier.attach``. A ``mode_overlap``
        jump at a degenerate lowest eigenvalue is expected.

        Args:
            objective: The calculator bound to its molecule.
            x0: Starting coordinates in Angstrom, shape ``(3N,)``; never modified.

        Returns:
            The result, with ``irc_verified=False`` and no imaginary frequency.

        Raises:
            ValueError: If ``x0`` has another shape or is not finite.
        """
        started = time.perf_counter()
        counts = (objective.n_grad_calls, objective.n_hess_calls, objective.n_fd_gradient_runs)
        coords = self._coords
        size = 3 * objective.template.n_atoms
        x = np.array(x0, dtype=np.float64)
        if x.shape != (size,) or not np.isfinite(x).all():
            raise ValueError(f"x0 must be {size} finite values, got shape {x.shape}")

        rng = np.random.default_rng(self._seed)
        good_x, good_energy = x, np.nan
        radius = self._trust_radius
        n_steps = n_rejected = consecutive = fallbacks = n_hvp_fallbacks = 0
        origin: _Origin | None = None
        carried: Vector | None = None
        replan: LanczosResult | None = None
        lambda_min: list[float] = []
        lambda_2: list[float] = []
        iterations: list[int] = []
        lanczos_converged: list[bool] = []
        residuals: list[float] = []
        hvp_gradient_calls: list[int] = []
        hvp_paths: list[list[str]] = []
        overlaps: list[float] = []
        singular_values: list[float] = []
        error: str | None = None
        stop_reason = ""
        try:
            value = objective.at(x)
            energy, gradient = value.energy_eh, value.gradient_eh_per_ang
            h_x = np.eye(size)

            while not stop_reason:
                coords.build(x)
                basis = reduced_basis(coords, x)
                if basis.rank == 0:
                    raise CoordinateError("the coordinates have no internal degree of freedom")
                g_r = basis.u_r.T @ (basis.b_pinv.T @ gradient)
                gmax = float(np.abs(basis.b.T @ (basis.u_r @ g_r)).max())
                good_x, good_energy = x, energy
                to_cartesian = basis.b_pinv @ basis.u_r

                fresh = replan is None
                if replan is not None:
                    lanczos, replan = replan, None
                else:
                    singular_values.append(coords.min_singular_value(x))
                    hvp = _ReducedHVP(
                        objective,
                        coords,
                        x,
                        basis,
                        gradient,
                        epsilon=self._epsilon,
                        epsilon_cartesian=self._epsilon_cartesian,
                    )
                    paths: list[str] = []

                    def matvec(
                        u: Vector, hvp: _ReducedHVP = hvp, paths: list[str] = paths
                    ) -> Vector:
                        product, path = hvp(u)
                        paths.append(path)
                        return product

                    start = None
                    if carried is not None:
                        projected = basis.u_r.T @ (basis.b @ carried)
                        norm = float(np.linalg.norm(projected))
                        if norm >= _MIN_START_NORM:
                            start = projected / norm
                    if start is None:
                        start = rng.standard_normal(basis.rank)
                    before = objective.n_grad_calls
                    lanczos = lanczos_lowest(
                        matvec,
                        start,
                        max_iter=basis.rank if gmax <= self._fmax else self._max_lanczos,
                        tol_abs=self._tol_abs,
                    )
                    lambda_min.append(lanczos.theta1)
                    lambda_2.append(lanczos.theta2)
                    iterations.append(lanczos.n_iter)
                    lanczos_converged.append(lanczos.converged)
                    residuals.append(lanczos.residual)
                    hvp_gradient_calls.append(objective.n_grad_calls - before)
                    hvp_paths.append(paths)
                    n_hvp_fallbacks += paths.count("cartesian")

                image = to_cartesian @ lanczos.vector
                image = image / np.linalg.norm(image)
                if fresh and carried is not None:
                    overlaps.append(abs(float(image @ carried)))

                # The Lanczos-sign guard: the step left a point with a negative lowest value and
                # arrived at one where the converged estimate is not negative.
                if (
                    fresh
                    and origin is not None
                    and origin.theta1 < 0.0
                    and lanczos.converged
                    and lanczos.theta1 >= 0.0
                ):
                    self._frame(x, gradient, energy, n_steps, lanczos, False)
                    x, energy, gradient, h_x = origin.x, origin.energy, origin.gradient, origin.h_x
                    carried, replan = origin.carried, origin.lanczos
                    good_x, good_energy = x, energy
                    radius = min(radius, origin.length) / 2.0
                    origin = None
                    n_rejected += 1
                    n_steps += 1
                    consecutive += 1
                    if radius < TRUST_RADIUS_MIN:
                        stop_reason = "min_trust_radius"
                    elif consecutive >= MAX_CONSECUTIVE_REJECTIONS:
                        stop_reason = "index_lost"
                    elif n_steps >= self._max_steps:
                        stop_reason = "max_steps"
                    continue
                if fresh:
                    consecutive = 0
                self._frame(x, gradient, energy, n_steps, lanczos, True)

                if gmax <= self._fmax:
                    if lanczos.theta2 < 0.0:
                        stop_reason = "higher_order_saddle"
                    elif lanczos.theta1 < 0.0:
                        stop_reason = "converged"
                    else:
                        stop_reason = "not_a_saddle"
                    break
                if n_steps >= self._max_steps:
                    stop_reason = "max_steps"
                    break

                h_q = coords.hessian_to_internal(x, h_x, gradient)
                h_r = basis.u_r.T @ h_q @ basis.u_r
                model = _projected_model(0.5 * (h_r + h_r.T), lanczos.theta1, lanczos.vector)
                values, vectors = np.linalg.eigh(model)
                followed = int(np.argmax(np.abs(vectors.T @ lanczos.vector)))
                step = _prfo_step(values, vectors, g_r, followed)
                length = float(np.linalg.norm(to_cartesian @ step))
                if length > radius:
                    step = step * (radius / length)
                    length = radius
                predicted = float(g_r @ step + 0.5 * step @ model @ step)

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

                origin = _Origin(x, energy, gradient, h_x, carried, lanczos.theta1, lanczos, length)
                carried = image
                h_x = bofill_update(h_x, x_new - x, new.gradient_eh_per_ang - gradient)
                x, energy, gradient = x_new, new.energy_eh, new.gradient_eh_per_ang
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
            n_hessian_refreshes=0,
            n_fd_gradient_runs=objective.n_fd_gradient_runs - counts[2],
            backtransform_fallbacks=fallbacks,
        )
        diagnostics["n_rejected"] = n_rejected
        diagnostics["initial_hessian"] = "model"
        diagnostics["lambda_min"] = lambda_min
        diagnostics["lambda_2"] = lambda_2
        diagnostics["lanczos_iterations"] = iterations
        diagnostics["lanczos_converged"] = lanczos_converged
        diagnostics["lanczos_residual"] = residuals
        diagnostics["n_hvp_gradient_calls"] = hvp_gradient_calls
        diagnostics["hvp_paths"] = hvp_paths
        diagnostics["n_hvp_fallbacks"] = n_hvp_fallbacks
        diagnostics["mode_overlap"] = overlaps
        diagnostics["min_singular_value"] = singular_values
        diagnostics["hvp_epsilon"] = self._epsilon
        diagnostics["hvp_epsilon_cartesian"] = self._epsilon_cartesian
        diagnostics["seed"] = self._seed
        if error is not None:
            diagnostics["error"] = error

        return TSResult(
            converged=stop_reason == "converged",
            method_used="lanczos_rfo",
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
