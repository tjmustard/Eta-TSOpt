"""Parallel 2N active-subspace Hessian probing.

``Subspace2NProber.probe`` moves each of the N active internal primitives by ``+delta`` and
``-delta``, evaluates the gradient at the 2N points and assembles the N x N Hessian of the active
subspace by central differences. Its spectrum then picks the next move.

Two modes. ``rigid`` evaluates each displaced geometry as it is: a seed is the minimal-norm
Cartesian displacement that puts the active primitives on their targets. ``relaxed`` first
minimises every other degree of freedom with the active primitives frozen, so ``H_active``
approximates the Hessian of the relaxed surface (the Schur complement). Everything is in Angstrom,
Hartree and radians; with mixed active primitives 1 rad counts as 1 Angstrom.

``run`` acts on the decision: a trust-limited subspace P-RFO jump (Case A) or a bracketed scan
along the uphill lowest mode (Case B), then ``GeodesicPRFOOptimizer`` seeded with that mode.

Relaxed mode also guards against rotamer slips. After each round, the heavy spectator atoms of
every pair evaluated in it are compared between ``x+``, ``x-`` and ``x0``. A pair that slipped is
run again from ``x0`` in the next round, at half its displacement and half the relaxation
threshold, a limited number of times.

The 2N tasks are independent and run serially, on threads or on spawned processes. Each owns its
``Objective`` and ``GeodesicInternals``; only the calculator object is shared. A probe costs about
one constrained optimisation of wall time only under ``thread`` with at least 2N workers.
"""

import multiprocessing
import pickle
import time
from collections.abc import Sequence
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass, replace
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt import __version__
from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.coords.constants import LINEAR_ANGLE_DEG
from eta_tsopt.errors import CalculatorError, CalculatorRunError, CoordinateError
from eta_tsopt.opt.minimize import GeodesicMinimizer, MinimizeResult
from eta_tsopt.opt.objective import Objective, ObjectiveValue
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer, _prfo_step
from eta_tsopt.probe._slip import slip_atom_sets, slip_rmsd_between
from eta_tsopt.scan import FMAX_SCAN, MAX_RELAX_STEPS, BracketedBisectionScanner, ScanResult
from eta_tsopt.traj import FrameBuffer, TrajectoryRecorder, next_index
from eta_tsopt.types import InternalPrimitive, Molecule, TSResult

Vector = NDArray[np.float64]

DELTA_BOND_ANG: Final = 0.03
"""Default probe displacement of a bond, Angstrom."""

DELTA_ANGULAR_RAD: Final = 0.05
"""Default probe displacement of an angle or dihedral, radians."""

SLIP_RMSD_ANG: Final = 0.25
"""Spectator RMSD above which a relaxed pair counts as a rotamer slip, Angstrom."""

MAX_SLIP_HALVINGS: Final = 3
"""Retries of a slipped pair, each at half the displacement."""

NEGATIVE_CURVATURE_THRESHOLD: Final = 1e-3
"""An eigenvalue below minus this is negative curvature, Hartree/Angstrom^2."""

ORIENTATION_TOL: Final = 1e-4
"""Smallest ``|g0 . v_min|`` that orients the scan direction, Hartree/Angstrom."""

MIN_K_EFF: Final = 1e-3
"""Floor of the effective force constant handed to the scanner, Hartree/Angstrom^2."""

FMAX_PROBE: Final = FMAX_SCAN / 10
"""Default relaxation threshold of the probe, Hartree/Angstrom."""

JUMP_TRUST_RADIUS_ANG: Final = 0.15
"""Largest Cartesian norm of the direct jump towards the saddle, Angstrom."""

MAX_JUMP_RESCALES: Final = 5
"""Rescales of a jump that is longer than the trust radius."""

V_MIN_TIE_TOL: Final = 1e-8
"""Components of ``v_min`` this close to the largest tie for fixing its sign."""

PROBE_MODES: Final = ("rigid", "relaxed")
PROBE_EXECUTORS: Final = ("serial", "thread", "process")
PROBE_DECISIONS: Final = ("prfo_jump", "scan", "higher_order")
PROBE_STOP_REASONS: Final = (
    "converged",
    "relaxation_failed",
    "calculator_error",
    "coordinate_error",
    "rotamer_slip_unresolved",
)
RUN_OUTCOMES: Final = (
    "ts_search_ran",
    "jump_failed",
    "scan_not_converged",
    "higher_order",
    "probe_not_converged",
)

_ACTIVE_KINDS: Final = ("bond", "angle", "dihedral")
_SIGNS: Final = (1, -1)

TaskKey = tuple[int, int, int]
"""A task's ``(index, sign, round)``."""


def _frozen(array: ArrayLike) -> Vector:
    """Return a read-only float64 copy."""
    copy = np.array(array, dtype=np.float64)
    copy.flags.writeable = False
    return copy


@dataclass(frozen=True)
class ProbeTask:
    """One displaced geometry of the stencil.

    Attributes:
        index: Active primitive that was displaced.
        sign: ``+1`` or ``-1``.
        round: Retry round, 0 for the first.
        delta: Nominal displacement (Angstrom or radians).
        fmax: Relaxation threshold, Hartree/Angstrom; ``None`` in rigid mode.
        target_active_values: Values the N active primitives were put on.
        coords: Evaluated point in Angstrom, shape ``(3M,)``.
        energy_eh: Energy there, Hartree.
        gradient: Cartesian gradient there, Hartree/Angstrom.
        g_active: Active-subspace gradient used in the Hessian (the mode's projection).
        g_active_rows: ``(B_A^T)^+ g_x``, the least-squares fit on the active rows of B.
        g_active_full_pinv: ``[(B^+)^T g_x]`` on the active rows.
        relax_converged: Whether the relaxation converged; ``None`` in rigid mode.
        relax_gradient_max: Its largest projected gradient component; ``None`` in rigid mode.
        n_grad_calls: Gradient evaluations of this task.
        n_hess_calls: Hessian evaluations of this task.
    """

    index: int
    sign: int
    round: int
    delta: float
    fmax: float | None
    target_active_values: tuple[float, ...]
    coords: Vector
    energy_eh: float
    gradient: Vector
    g_active: Vector
    g_active_rows: Vector
    g_active_full_pinv: Vector
    relax_converged: bool | None
    relax_gradient_max: float | None
    n_grad_calls: int
    n_hess_calls: int

    def __post_init__(self) -> None:
        """Make the arrays read-only copies."""
        for name in ("coords", "gradient", "g_active", "g_active_rows", "g_active_full_pinv"):
            object.__setattr__(self, name, _frozen(getattr(self, name)))


@dataclass(frozen=True)
class ProbeResult:
    """Outcome of a probe.

    After a failure ``converged`` is False, ``decision``, ``h_active``, ``eigenvalues``,
    ``eigenvectors`` and ``v_min`` are ``None``, and ``q0_active_values`` and ``g0`` are NaN if
    the probe stopped before they were known.

    Attributes:
        converged: Whether ``H_active`` was assembled.
        stop_reason: One of ``PROBE_STOP_REASONS``.
        mode: ``rigid`` or ``relaxed``.
        decision: One of ``PROBE_DECISIONS``.
        active_primitives: The N active primitives.
        q0_active_values: Their values at the starting point.
        x0_coords: The (relaxed) starting point in Angstrom.
        g0: Active-subspace gradient there, by the mode's projection.
        h_active: Symmetrised ``(N, N)`` Hessian.
        eigenvalues: Its eigenvalues, ascending.
        eigenvectors: Its eigenvectors in columns; the first equals ``v_min``.
        v_min: Eigenvector of the lowest eigenvalue, its sign fixed.
        deltas: Final displacement of each pair.
        rotamer_slip_detected: Whether any pair slipped.
        slip_counts: Halvings of each pair.
        spectator_rmsd: Per pair ``(pair, +/x0, -/x0)`` of the final round, or ``None``.
        tasks: Every finished task, in ``(round, index, sign)`` order, ``+1`` before ``-1``.
        n_grad_calls: Gradient evaluations spent, those of failed tasks included.
        n_hess_calls: Hessian evaluations spent.
        wall_time_sec: Wall time in seconds.
        diagnostics: Settings, noise estimates and, after a failure, ``error`` and
            ``failed_task``.
    """

    converged: bool
    stop_reason: str
    mode: str
    decision: str | None
    active_primitives: tuple[InternalPrimitive, ...]
    q0_active_values: tuple[float, ...]
    x0_coords: Vector
    g0: Vector
    h_active: Vector | None
    eigenvalues: Vector | None
    eigenvectors: Vector | None
    v_min: Vector | None
    deltas: tuple[float, ...]
    rotamer_slip_detected: bool
    slip_counts: tuple[int, ...]
    spectator_rmsd: tuple[tuple[float, float, float] | None, ...]
    tasks: tuple[ProbeTask, ...]
    n_grad_calls: int
    n_hess_calls: int
    wall_time_sec: float
    diagnostics: dict[str, Any]

    def __post_init__(self) -> None:
        """Make the arrays read-only copies."""
        for name in ("x0_coords", "g0", "h_active", "eigenvalues", "eigenvectors", "v_min"):
            value = getattr(self, name)
            if value is not None:
                object.__setattr__(self, name, _frozen(value))


@dataclass(frozen=True)
class ProbeRun:
    """A probe and the search it branched into.

    Attributes:
        probe: The probe.
        outcome: One of ``RUN_OUTCOMES``.
        detail: Why, where the outcome needs saying.
        scan: The scan, if one ran.
        ts: The transition-state search, if one ran.
        jump_coords: Where the direct jump landed, if one was taken.
    """

    probe: ProbeResult
    outcome: str
    detail: str | None
    scan: ScanResult | None
    ts: TSResult | None
    jump_coords: Vector | None

    def __post_init__(self) -> None:
        """Make ``jump_coords`` a read-only copy."""
        if self.jump_coords is not None:
            object.__setattr__(self, "jump_coords", _frozen(self.jump_coords))


@dataclass(frozen=True)
class _TaskSettings:
    """What one task needs besides the system and its target."""

    key: TaskKey
    delta: float
    mode: str
    fmax: float
    max_relax_steps: int
    record: bool = False


@dataclass(frozen=True)
class _TaskFailure:
    """A task that did not finish. Returned, not raised, so that it crosses processes."""

    key: TaskKey
    stop_reason: str
    error: str
    n_grad_calls: int
    n_hess_calls: int
    # The steps of a failed relaxation, when the probe records: (stream, x, scalars).
    frames: tuple[tuple[str, Vector, dict[str, Any]], ...] = ()


class _Stop(Exception):
    """Ends a probe with a stop reason."""

    def __init__(
        self, stop_reason: str, error: str, failed_task: TaskKey | tuple[int, None, int] | str
    ) -> None:
        super().__init__(error)
        self.stop_reason = stop_reason
        self.error = error
        self.failed_task = failed_task


def _error_reason(exc: CalculatorError | CoordinateError) -> str:
    return "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"


def _evaluate(objective: Objective, x: Vector) -> ObjectiveValue:
    """Return the energy and gradient at ``x``, checked to be finite after unit conversion."""
    value = objective.at(x)
    if not (np.isfinite(value.energy_eh) and np.isfinite(value.gradient_eh_per_ang).all()):
        raise CalculatorRunError("non-finite energy or gradient")
    return value


def _projections(
    symbols: Sequence[str], active: tuple[InternalPrimitive, ...], x: Vector, gradient: Vector
) -> tuple[Vector, Vector]:
    """Return the active gradient from the active rows alone and from the full pseudo-inverse."""
    coords = GeodesicInternals(symbols, active_primitives=active)
    coords.build(x)
    n = len(active)
    rows = np.linalg.lstsq(coords.b_matrix(x)[:n].T, gradient, rcond=None)[0]
    full = (coords.b_pinv(x).T @ gradient)[:n]
    return np.asarray(rows, dtype=np.float64), np.asarray(full, dtype=np.float64)


def _relax(
    coords: GeodesicInternals,
    objective: Objective,
    x: Vector,
    n_active: int,
    fmax: float,
    max_steps: int,
    recorder: TrajectoryRecorder | None = None,
) -> MinimizeResult:
    """Minimise from ``x`` with the active primitives (rows 0 to N - 1) frozen."""
    minimizer = GeodesicMinimizer(
        coords,
        fmax=fmax,
        max_steps=max_steps,
        frozen_primitive_indices=range(n_active),
        recorder=recorder,
    )
    return minimizer.minimize(objective, x)


def _relax_failure(result: MinimizeResult) -> tuple[str, str]:
    """Return the probe's stop reason and message for a relaxation that did not converge."""
    # The minimiser reports calculator and coordinate failures instead of raising them.
    reason = result.diagnostics["stop_reason"]
    stop = reason if reason in ("calculator_error", "coordinate_error") else "relaxation_failed"
    message = result.diagnostics.get(
        "error", f"relaxation stopped on {reason}, gradient max {result.gradient_max:.3e}"
    )
    return stop, message


def _run_task(
    calculator: CalculatorProtocol,
    template: Molecule,
    symbols: Sequence[str],
    active: tuple[InternalPrimitive, ...],
    x0: Vector,
    target: Vector,
    settings: _TaskSettings,
) -> ProbeTask | _TaskFailure:
    """Seed, optionally relax and evaluate one displaced geometry.

    Module-level and given only picklable arguments, so that a spawned process can run it.
    """
    objective = Objective(calculator, template)
    index, sign, round_ = settings.key
    n = len(active)
    relaxed = settings.mode == "relaxed"
    gradient_max: float | None = None
    # A task may run in another process: its failed relaxation's steps travel in the failure.
    buffer = FrameBuffer() if settings.record else None

    def failure(stop_reason: str, error: str) -> _TaskFailure:
        return _TaskFailure(
            settings.key,
            stop_reason,
            error,
            objective.n_grad_calls,
            objective.n_hess_calls,
            () if buffer is None else tuple(buffer.frames),
        )

    try:
        coords = GeodesicInternals(symbols, active_primitives=active)
        coords.build(x0)
        x = coords.enforce(x0, range(n), target)
        if relaxed:
            result = _relax(
                coords, objective, x, n, settings.fmax, settings.max_relax_steps, buffer
            )
            if not result.converged:
                return failure(*_relax_failure(result))
            x, gradient_max = result.x, result.gradient_max
        value = _evaluate(objective, x)
        rows, full = _projections(symbols, active, x, value.gradient_eh_per_ang)
    except (CalculatorError, CoordinateError) as exc:
        return failure(_error_reason(exc), str(exc))

    return ProbeTask(
        index=index,
        sign=sign,
        round=round_,
        delta=settings.delta,
        fmax=settings.fmax if relaxed else None,
        target_active_values=tuple(float(v) for v in target),
        coords=x,
        energy_eh=value.energy_eh,
        gradient=value.gradient_eh_per_ang,
        g_active=rows if relaxed else full,
        g_active_rows=rows,
        g_active_full_pinv=full,
        relax_converged=True if relaxed else None,
        relax_gradient_max=gradient_max,
        n_grad_calls=objective.n_grad_calls,
        n_hess_calls=objective.n_hess_calls,
    )


def _fix_sign(vector: Vector) -> Vector:
    """Return ``vector`` with its lowest-index largest component (within the tie) positive."""
    magnitude = np.abs(vector)
    k = int(np.argmax(magnitude >= magnitude.max() - V_MIN_TIE_TOL))
    return np.asarray(vector * np.sign(vector[k]), dtype=np.float64)


def _decide(eigenvalues: Vector, threshold: float) -> str:
    """Return the decision for an ascending spectrum."""
    if eigenvalues[0] >= -threshold:
        return "scan"
    if len(eigenvalues) == 1 or eigenvalues[1] > 0.0:
        return "prfo_jump"
    return "higher_order"


def _is_int(value: object) -> bool:
    return isinstance(value, int | np.integer) and not isinstance(value, bool)


def _mode_to_cartesian(
    symbols: Sequence[str], active: tuple[InternalPrimitive, ...], x: Vector, mode: Vector
) -> Vector:
    """Return the Cartesian direction of the active-subspace ``mode`` at ``x``."""
    coords = GeodesicInternals(symbols, active_primitives=active)
    coords.build(x)
    return np.asarray(np.linalg.pinv(coords.b_matrix(x)[: len(active)]) @ mode, dtype=np.float64)


def _canonical(primitive: InternalPrimitive) -> tuple[str, tuple[int, ...]]:
    atoms = primitive.atoms
    return primitive.kind, min(atoms, atoms[::-1])


class Subspace2NProber:
    """Probe the Hessian of an N-dimensional active internal subspace with 2N gradients."""

    def __init__(
        self,
        *,
        mode: str = "relaxed",
        deltas: Sequence[float] | None = None,
        executor: str = "serial",
        max_workers: int | None = None,
        pre_relax: bool = True,
        fmax: float = FMAX_PROBE,
        max_relax_steps: int = MAX_RELAX_STEPS,
        slip_rmsd: float = SLIP_RMSD_ANG,
        max_slip_halvings: int = MAX_SLIP_HALVINGS,
        negative_curvature_threshold: float = NEGATIVE_CURVATURE_THRESHOLD,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the probe's settings.

        Args:
            mode: ``"relaxed"`` or ``"rigid"``.
            deltas: One displacement per active primitive; by default ``DELTA_BOND_ANG`` for a
                bond and ``DELTA_ANGULAR_RAD`` for an angle or dihedral.
            executor: ``"serial"``, ``"thread"`` or ``"process"``.
            max_workers: Pool size, required for ``thread`` and ``process``; ``serial`` ignores
                it.
            pre_relax: In relaxed mode, relax ``x0`` with the active primitives frozen first.
            fmax: Relaxation threshold, Hartree/Angstrom.
            max_relax_steps: Step cap of each relaxation; default ``MAX_RELAX_STEPS`` (500).
            slip_rmsd: Spectator RMSD that counts as a rotamer slip, Angstrom.
            max_slip_halvings: Retries of a slipped pair.
            negative_curvature_threshold: How far below zero an eigenvalue must be to count as
                negative, Hartree/Angstrom^2.
            recorder: Receives every failed relaxation (stream ``relax``: the pre-relaxation and
                the stencil tasks', in task order, whichever executor ran them) and the P-RFO that
                ``run`` starts (stream ``prfo``), and goes on to the scanner ``run`` builds.
                ``None`` records nothing, and no result depends on it.

        Raises:
            ValueError: If an argument is not allowed.
        """
        if mode not in PROBE_MODES:
            raise ValueError(f"mode must be one of {PROBE_MODES}, got {mode!r}")
        if executor not in PROBE_EXECUTORS:
            raise ValueError(f"executor must be one of {PROBE_EXECUTORS}, got {executor!r}")
        if max_workers is None:
            if executor != "serial":
                raise ValueError(f"the {executor} executor needs max_workers")
        elif not _is_int(max_workers) or max_workers < 1:
            raise ValueError(f"max_workers must be an int >= 1, got {max_workers!r}")
        if deltas is not None:
            steps = np.array(deltas, dtype=np.float64)
            if steps.ndim != 1 or not (np.isfinite(steps) & (steps > 0.0)).all():
                raise ValueError(f"deltas must be finite and > 0, got {deltas!r}")
        if not isinstance(pre_relax, bool):
            raise ValueError(f"pre_relax must be a bool, got {pre_relax!r}")
        if not (np.isfinite(fmax) and fmax > 0.0):
            raise ValueError(f"fmax must be finite and > 0, got {fmax!r}")
        if not _is_int(max_relax_steps) or max_relax_steps < 1:
            raise ValueError(f"max_relax_steps must be an int >= 1, got {max_relax_steps!r}")
        if not slip_rmsd > 0.0:
            raise ValueError(f"slip_rmsd must be > 0, got {slip_rmsd!r}")
        if not _is_int(max_slip_halvings) or max_slip_halvings < 0:
            raise ValueError(f"max_slip_halvings must be an int >= 0, got {max_slip_halvings!r}")
        threshold = negative_curvature_threshold
        if not (np.isfinite(threshold) and threshold > 0.0):
            raise ValueError(
                f"negative_curvature_threshold must be finite and > 0, got {threshold!r}"
            )
        self._mode = mode
        self._deltas = None if deltas is None else tuple(float(d) for d in deltas)
        self._executor = executor
        self._max_workers = max_workers
        self._pre_relax = pre_relax
        self._fmax = float(fmax)
        self._max_relax_steps = int(max_relax_steps)
        self._slip_rmsd = float(slip_rmsd)
        self._max_slip_halvings = int(max_slip_halvings)
        self._threshold = float(threshold)
        self._recorder = recorder

    def probe(
        self,
        objective: Objective,
        x0: ArrayLike,
        active_primitives: Sequence[InternalPrimitive],
        *,
        product_active_values: Sequence[float] | None = None,
    ) -> ProbeResult:
        """Assemble the active-subspace Hessian at ``x0`` and decide the next move.

        Args:
            objective: Supplies the calculator and the template. Its counters are not touched:
                the probe counts on objectives of its own.
            x0: Starting coordinates in Angstrom, shape ``(3M,)``; never modified.
            active_primitives: The N reacting bonds, angles and dihedrals.
            product_active_values: Their values in the product, recorded in the diagnostics.

        Returns:
            The result. A calculator, coordinate or relaxation failure, or a rotamer slip that
            outlasts its retries, does not raise: the result has ``converged=False`` and keeps
            the tasks that finished.

        Raises:
            ValueError: If an argument is not allowed, an angle is or would be displaced out of
                range, or the calculator cannot be pickled for ``process``.
        """
        started = time.perf_counter()
        template = objective.template
        symbols = tuple(template.symbols)
        calculator: Any = objective.calculator
        active = tuple(active_primitives)
        x, deltas, product = self._validate(template, x0, active, product_active_values)
        n = len(active)
        if self._executor == "process":
            try:
                pickle.dumps((calculator, template))
            except Exception as exc:
                raise ValueError(
                    f"the process executor needs a picklable calculator and template: {exc}"
                ) from exc

        q0 = np.full(n, np.nan)
        g0 = np.full(n, np.nan)
        g0_rows: Vector | None = None
        g0_full: Vector | None = None
        tasks: list[ProbeTask] = []
        failures: list[_TaskFailure] = []
        x0_grad_calls = x0_hess_calls = 0
        pre_relaxed = False
        final_deltas = list(deltas)
        n_rounds = 0
        slip_alignment = "not_applicable"
        slip_counts = [0] * n
        slipped_ever = False
        spectator_rmsd: list[tuple[float, float, float] | None] = [None] * n
        stop: _Stop | None = None
        try:
            try:
                coords = GeodesicInternals(symbols, active_primitives=active)
                coords.build(x)
                q0 = coords.values(x)[:n]
            except CoordinateError as exc:
                raise _Stop("coordinate_error", str(exc), "x0") from exc
            targets = self._targets(active, q0, deltas)

            start = Objective(calculator, template)
            try:
                if self._mode == "relaxed" and self._pre_relax:
                    result = _relax(
                        coords, start, x, n, self._fmax, self._max_relax_steps, self._recorder
                    )
                    if not result.converged:
                        raise _Stop(*_relax_failure(result), "x0")
                    x, pre_relaxed = np.array(result.x), True
                value = _evaluate(start, x)
                g0_rows, g0_full = _projections(symbols, active, x, value.gradient_eh_per_ang)
                g0 = g0_rows if self._mode == "relaxed" else g0_full
            except (CalculatorError, CoordinateError) as exc:
                raise _Stop(_error_reason(exc), str(exc), "x0") from exc
            finally:
                x0_grad_calls, x0_hess_calls = start.n_grad_calls, start.n_hess_calls

            if self._mode == "relaxed":
                fit, heavy, slip_alignment = slip_atom_sets(symbols, active, x)

            pending = list(range(n))
            while pending:
                jobs = [
                    (
                        calculator,
                        template,
                        symbols,
                        active,
                        x,
                        targets[i, sign],
                        _TaskSettings(
                            key=(i, sign, n_rounds),
                            delta=final_deltas[i],
                            mode=self._mode,
                            # A retried pair's threshold shrinks with its delta, so that its
                            # noise does not grow.
                            fmax=self._fmax * (final_deltas[i] / deltas[i]),
                            max_relax_steps=self._max_relax_steps,
                            record=self._recorder is not None,
                        ),
                    )
                    for i in pending
                    for sign in _SIGNS
                ]
                n_rounds += 1
                points: dict[tuple[int, int], Vector] = {}
                for outcome in self._run_round(jobs):
                    if isinstance(outcome, ProbeTask):
                        # Rebuilt so that arrays unpickled from a child are read-only again.
                        tasks.append(replace(outcome))
                        points[outcome.index, outcome.sign] = outcome.coords
                    else:
                        failures.append(outcome)
                        self._write_failed_relax(outcome)
                if failures:
                    first = failures[0]
                    raise _Stop(first.stop_reason, first.error, first.key)
                if self._mode == "rigid":
                    break

                slipped = []
                for i in pending:
                    plus, minus = points[i, 1], points[i, -1]
                    rmsds = (
                        slip_rmsd_between(minus, plus, fit, heavy),
                        slip_rmsd_between(plus, x, fit, heavy),
                        slip_rmsd_between(minus, x, fit, heavy),
                    )
                    spectator_rmsd[i] = rmsds
                    if max(rmsds) > self._slip_rmsd:
                        slipped.append(i)
                slipped_ever = slipped_ever or bool(slipped)
                for i in slipped:
                    if slip_counts[i] >= self._max_slip_halvings:
                        worst = max(spectator_rmsd[i] or ())
                        raise _Stop(
                            "rotamer_slip_unresolved",
                            f"pair {i} still slips after {slip_counts[i]} retries, "
                            f"spectator RMSD {worst:.3f} Angstrom",
                            (i, None, n_rounds - 1),
                        )
                for i in slipped:
                    slip_counts[i] += 1
                    final_deltas[i] /= 2.0
                targets = self._targets(active, q0, tuple(final_deltas))
                pending = slipped
        except _Stop as exc:
            stop = exc

        h_active = eigenvalues = eigenvectors = v_min = None
        decision: str | None = None
        asymmetry = noise = margin = None
        lambda_2_within: bool | None = None
        if stop is None:
            h_raw, relax_noise = self._assemble(tasks, final_deltas)
            h_active = 0.5 * (h_raw + h_raw.T)
            eigenvalues, eigenvectors = np.linalg.eigh(h_active)
            eigenvectors[:, 0] = _fix_sign(eigenvectors[:, 0])
            v_min = eigenvectors[:, 0]
            decision = _decide(eigenvalues, self._threshold)

            norm = float(np.linalg.norm(h_raw))
            asymmetry = float(np.linalg.norm(h_raw - h_raw.T)) / norm if norm else 0.0
            noise = max(relax_noise, float(np.abs(h_raw - h_raw.T).max()) / 2.0)
            lowest = float(eigenvalues[0])
            margin = abs(lowest + self._threshold) / noise if noise else float("inf")
            lambda_2_within = bool(n >= 2 and -self._threshold < eigenvalues[1] <= 0.0)

        diagnostics: dict[str, Any] = {
            "mode": self._mode,
            "executor": self._executor,
            "max_workers": self._max_workers,
            "n_tasks": len(tasks),
            "n_rounds": n_rounds,
            "pre_relaxed": pre_relaxed,
            "x0_grad_calls": x0_grad_calls,
            "slip_alignment": slip_alignment,
            "provisional_angle_rule": any(p.kind != "bond" for p in active),
            "hessian_asymmetry": asymmetry,
            "noise_estimate": noise,
            "decision_margin": margin,
            "lambda_2_within_threshold": lambda_2_within,
            "fmax": self._fmax,
            "ts_version": __version__,
            "product_active_values": product,
            "g0_rows": None if g0_rows is None else _frozen(g0_rows),
            "g0_full_pinv": None if g0_full is None else _frozen(g0_full),
        }
        if stop is not None:
            diagnostics["error"] = stop.error
            diagnostics["failed_task"] = stop.failed_task

        # A failed task's calls were spent too.
        spent: list[ProbeTask | _TaskFailure] = [*tasks, *failures]
        return ProbeResult(
            converged=stop is None,
            stop_reason="converged" if stop is None else stop.stop_reason,
            mode=self._mode,
            decision=decision,
            active_primitives=active,
            q0_active_values=tuple(float(v) for v in q0),
            x0_coords=x,
            g0=g0,
            h_active=h_active,
            eigenvalues=eigenvalues,
            eigenvectors=eigenvectors,
            v_min=v_min,
            deltas=tuple(final_deltas),
            rotamer_slip_detected=slipped_ever,
            slip_counts=tuple(slip_counts),
            spectator_rmsd=tuple(spectator_rmsd),
            tasks=tuple(tasks),
            n_grad_calls=x0_grad_calls + sum(t.n_grad_calls for t in spent),
            n_hess_calls=x0_hess_calls + sum(t.n_hess_calls for t in spent),
            wall_time_sec=time.perf_counter() - started,
            diagnostics=diagnostics,
        )

    def run(
        self,
        objective: Objective,
        x0: ArrayLike,
        active_primitives: Sequence[InternalPrimitive],
        *,
        product_active_values: Sequence[float] | None = None,
        masses: Sequence[float] | None = None,
        scanner: BracketedBisectionScanner | None = None,
        prfo_kwargs: dict[str, Any] | None = None,
    ) -> ProbeRun:
        """Probe, then act on the decision.

        ``prfo_jump`` takes a subspace P-RFO jump of at most ``JUMP_TRUST_RADIUS_ANG``, then runs
        ``GeodesicPRFOOptimizer`` seeded with ``v_min``. ``scan`` scans along the uphill-oriented
        ``v_min`` with ``k_eff = max(|lambda_min|, MIN_K_EFF)``, then runs P-RFO from the best
        point if the scan converged. ``higher_order`` and a probe that did not converge stop there.

        Args:
            objective: Supplies the calculator and the template; its counters are not touched.
            x0: Starting coordinates in Angstrom, shape ``(3M,)``; never modified.
            active_primitives: The N reacting bonds, angles and dihedrals.
            product_active_values: Their values in the product; orients Case B when the gradient
                does not.
            masses: Atomic masses in Da for the scan's step cutoff.
            scanner: The Case B scanner; by default ``BracketedBisectionScanner()``.
            prfo_kwargs: Keywords of ``GeodesicPRFOOptimizer``, except ``initial_mode`` and
                ``coords``, which ``run`` sets.

        Returns:
            The probe, the outcome and whichever of the scan, the search and the jump ran.

        Raises:
            ValueError: If ``prfo_kwargs`` holds ``initial_mode`` or ``coords``, or an argument of
                ``probe`` is not allowed.
        """
        extra = dict(prfo_kwargs or {})
        banned = sorted({"initial_mode", "coords"} & extra.keys())
        if banned:
            raise ValueError(f"prfo_kwargs cannot set {banned}: run sets them")
        probe = self.probe(
            objective, x0, active_primitives, product_active_values=product_active_values
        )
        if not probe.converged:
            return ProbeRun(probe, "probe_not_converged", probe.stop_reason, None, None, None)
        if probe.decision == "higher_order":
            return ProbeRun(probe, "higher_order", None, None, None, None)

        symbols = tuple(objective.template.symbols)
        active = tuple(active_primitives)
        assert probe.eigenvalues is not None and probe.eigenvectors is not None
        assert probe.v_min is not None

        if probe.decision == "prfo_jump":
            return self._case_a(objective, probe, symbols, active, extra)
        scan_scanner = (
            BracketedBisectionScanner(recorder=self._recorder) if scanner is None else scanner
        )
        return self._case_b(
            objective, probe, symbols, active, extra, product_active_values, masses, scan_scanner
        )

    def _search(
        self,
        objective: Objective,
        symbols: tuple[str, ...],
        active: tuple[InternalPrimitive, ...],
        start: Vector,
        mode: Vector,
        prfo_kwargs: dict[str, Any],
    ) -> TSResult:
        """Run P-RFO from ``start``, first following the active-subspace ``mode``."""
        optimizer = GeodesicPRFOOptimizer(
            GeodesicInternals(symbols),
            initial_mode=_mode_to_cartesian(symbols, active, start, mode),
            **{"recorder": self._recorder, **prfo_kwargs},
        )
        calculator: Any = objective.calculator
        return optimizer.optimize(Objective(calculator, objective.template), start)

    def _case_a(
        self,
        objective: Objective,
        probe: ProbeResult,
        symbols: tuple[str, ...],
        active: tuple[InternalPrimitive, ...],
        prfo_kwargs: dict[str, Any],
    ) -> ProbeRun:
        """Jump towards the saddle in the subspace, then P-RFO."""
        assert probe.eigenvalues is not None and probe.eigenvectors is not None
        assert probe.v_min is not None
        n = len(active)
        x0 = np.asarray(probe.x0_coords)
        limit = JUMP_TRUST_RADIUS_ANG * (1.0 + 1e-9)
        dq = _prfo_step(probe.eigenvalues, probe.eigenvectors, np.asarray(probe.g0), 0)
        try:
            coords = GeodesicInternals(symbols, active_primitives=active)
            coords.build(x0)
            padded = np.zeros(len(coords.primitives))
            x_jump = x0
            disp = float("inf")
            for rescales in range(MAX_JUMP_RESCALES + 1):
                padded[:n] = dq
                x_jump = np.asarray(coords.step_cartesian(x0, padded, mask=range(n)).x)
                disp = float(np.linalg.norm(x_jump - x0))
                if disp <= limit:
                    break
                if rescales < MAX_JUMP_RESCALES:
                    dq = dq * (JUMP_TRUST_RADIUS_ANG / disp)
        except CoordinateError as exc:
            return ProbeRun(probe, "jump_failed", str(exc), None, None, None)
        if disp > limit:
            detail = (
                f"jump displacement {disp:.4g} Å above {JUMP_TRUST_RADIUS_ANG} Å "
                f"after {MAX_JUMP_RESCALES} rescales"
            )
            return ProbeRun(probe, "jump_failed", detail, None, None, None)
        ts = self._search(objective, symbols, active, x_jump, np.asarray(probe.v_min), prfo_kwargs)
        return ProbeRun(probe, "ts_search_ran", None, None, ts, x_jump)

    def _case_b(
        self,
        objective: Objective,
        probe: ProbeResult,
        symbols: tuple[str, ...],
        active: tuple[InternalPrimitive, ...],
        prfo_kwargs: dict[str, Any],
        product: Sequence[float] | None,
        masses: Sequence[float] | None,
        scanner: BracketedBisectionScanner,
    ) -> ProbeRun:
        """Scan along the uphill ``v_min``, then P-RFO from the best point."""
        assert probe.eigenvalues is not None and probe.v_min is not None
        v_min = np.asarray(probe.v_min)
        sigma, source = self._orientation(probe, active, product)
        direction = sigma * v_min
        detail = f"sigma={sigma:+d} from {source}"
        calculator: Any = objective.calculator
        scan = scanner.scan(
            Objective(calculator, objective.template),
            probe.x0_coords,
            active,
            direction.tolist(),
            masses=masses,
            k_eff=max(abs(float(probe.eigenvalues[0])), MIN_K_EFF),
        )
        if not scan.converged:
            return ProbeRun(probe, "scan_not_converged", detail, scan, None, None)
        best = np.asarray(scan.best_coords)
        ts = self._search(objective, symbols, active, best, direction, prfo_kwargs)
        return ProbeRun(probe, "ts_search_ran", detail, scan, ts, None)

    @staticmethod
    def _orientation(
        probe: ProbeResult,
        active: tuple[InternalPrimitive, ...],
        product: Sequence[float] | None,
    ) -> tuple[int, str]:
        """Return the sign that points ``v_min`` uphill, and what decided it.

        The gradient decides when ``|g0 . v_min|`` exceeds ``ORIENTATION_TOL``; else the product
        direction does, if one is given and not orthogonal; else the sign is ``+1``.
        """
        assert probe.v_min is not None
        v_min = np.asarray(probe.v_min)
        dot = float(np.asarray(probe.g0) @ v_min)
        if abs(dot) > ORIENTATION_TOL:
            return (1 if dot > 0.0 else -1), "gradient"
        if product is not None:
            delta = np.asarray(product, dtype=np.float64) - np.asarray(probe.q0_active_values)
            for i, primitive in enumerate(active):
                if primitive.kind == "dihedral":
                    delta[i] = np.pi - np.mod(np.pi - delta[i], 2.0 * np.pi)
            along = float(delta @ v_min)
            if along != 0.0:
                return (1 if along > 0.0 else -1), "product"
        return 1, "default"

    def _validate(
        self,
        template: Molecule,
        x0: ArrayLike,
        active: tuple[InternalPrimitive, ...],
        product_active_values: Sequence[float] | None,
    ) -> tuple[Vector, tuple[float, ...], tuple[float, ...] | None]:
        """Check the arguments of ``probe``; return ``x0``, the deltas and the product values."""
        size = 3 * template.n_atoms
        x = np.array(x0, dtype=np.float64)
        if x.shape != (size,) or not np.isfinite(x).all():
            raise ValueError(f"x0 must be {size} finite values, got shape {x.shape}")
        n = len(active)
        if n < 1:
            raise ValueError("at least one active primitive is needed")
        for primitive in active:
            if primitive.kind not in _ACTIVE_KINDS:
                raise ValueError(f"an active primitive cannot be a {primitive.kind}")
            if max(primitive.atoms) >= template.n_atoms:
                raise ValueError(f"atoms {primitive.atoms} out of range")
        if len({_canonical(p) for p in active}) != n:
            raise ValueError("duplicate active primitive")
        if self._deltas is None:
            deltas = tuple(
                DELTA_BOND_ANG if p.kind == "bond" else DELTA_ANGULAR_RAD for p in active
            )
        elif len(self._deltas) != n:
            raise ValueError(f"{len(self._deltas)} deltas for {n} active primitives")
        else:
            deltas = self._deltas
        if product_active_values is None:
            return x, deltas, None
        product = np.array(product_active_values, dtype=np.float64)
        if product.shape != (n,) or not np.isfinite(product).all():
            raise ValueError(f"product_active_values must be {n} finite values")
        return x, deltas, tuple(float(v) for v in product)

    def _targets(
        self,
        active: tuple[InternalPrimitive, ...],
        q0: Vector,
        deltas: tuple[float, ...],
    ) -> dict[tuple[int, int], Vector]:
        """Return the active values of each stencil point, keyed ``(index, sign)``.

        Raises:
            ValueError: If an angle is above the linear limit at ``x0``, or a displaced angle
                leaves ``(0, limit]``.
        """
        limit = np.radians(LINEAR_ANGLE_DEG)
        for primitive, value in zip(active, q0, strict=True):
            if primitive.kind == "angle" and value > limit:
                raise ValueError(f"angle {primitive.atoms} is above {LINEAR_ANGLE_DEG} degrees")
        targets: dict[tuple[int, int], Vector] = {}
        for i, primitive in enumerate(active):
            for sign in _SIGNS:
                target = q0.copy()
                target[i] += sign * deltas[i]
                if primitive.kind == "angle" and not 0.0 < target[i] <= limit:
                    raise ValueError(
                        f"angle {primitive.atoms} would be displaced to "
                        f"{np.degrees(target[i]):.3f} degrees"
                    )
                if primitive.kind == "dihedral":
                    # Into (-pi, pi].
                    target[i] = np.pi - np.mod(np.pi - target[i], 2.0 * np.pi)
                targets[i, sign] = target
        return targets

    def _write_failed_relax(self, failure: _TaskFailure) -> None:
        """Write the steps a failed task carried back, as the next relaxation of the stream."""
        recorder = self._recorder
        if recorder is None or not failure.frames:
            return
        relax = next_index(recorder, "relax", "relax")
        for stream, x, scalars in failure.frames:
            recorder.frame(stream, x, **{**scalars, "relax": relax})

    def _run_round(self, jobs: Sequence[tuple[Any, ...]]) -> list[ProbeTask | _TaskFailure]:
        """Run one round of tasks and return their outcomes in task order.

        ``serial`` stops after the first failure. A pool has submitted every task by then, so
        all of them finish.
        """
        if self._executor == "serial":
            outcomes: list[ProbeTask | _TaskFailure] = []
            for job in jobs:
                outcomes.append(_run_task(*job))
                if isinstance(outcomes[-1], _TaskFailure):
                    break
            return outcomes
        pool: Executor
        if self._executor == "thread":
            pool = ThreadPoolExecutor(self._max_workers)
        else:
            pool = ProcessPoolExecutor(
                self._max_workers, mp_context=multiprocessing.get_context("spawn")
            )
        with pool:
            futures = [pool.submit(_run_task, *job) for job in jobs]
            return [future.result() for future in futures]

    @staticmethod
    def _assemble(tasks: Sequence[ProbeTask], deltas: Sequence[float]) -> tuple[Vector, float]:
        """Return the unsymmetrised central-difference Hessian and the relaxation noise.

        The tasks are looked up by key, never by the order they finished in; of several rounds
        of one point the last counts.
        """
        by_key = {(t.index, t.sign): t for t in sorted(tasks, key=lambda t: t.round)}
        n = len(deltas)
        h_raw = np.zeros((n, n))
        relax_noise = 0.0
        for i, delta in enumerate(deltas):
            plus, minus = by_key[i, 1], by_key[i, -1]
            h_raw[i] = (plus.g_active - minus.g_active) / (2.0 * delta)
            residual = (plus.relax_gradient_max or 0.0) + (minus.relax_gradient_max or 0.0)
            relax_noise = max(relax_noise, residual / (2.0 * delta))
        return h_raw, relax_noise
