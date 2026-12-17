"""``UniversalTSRouter``: the A5 stage cascade (mission release-0.6.0, section 5.6).

The stages, in order, each at most once, a stage whose inputs are missing being skipped:

* ``1``: project an eligible conserved core, then P-RFO if the Tier 1 gate passes;
* ``2:projected``: the 2N-subspace prober from the projected geometry;
* ``1.5``: the motif-prior seed from reactant and product, then the prober;
* ``2:direct``: the prober from the caller's geometry;
* ``guess``: P-RFO from the caller's geometry, first following the mode that changes the reaction's
  bonds along the reactant-to-product direction (with reactant and product only);
* ``scan``: the A2 scanner from the reactant along that direction, then the same P-RFO from the
  bracket (with reactant and product only);
* ``3``: Lanczos RFO from the caller's geometry, always last.

A stage succeeds when its search converged, the IRC verified it (unless ``irc=False``) and, with
reactant and product, the two IRC ends are the caller's reactant and product bonding. A failure is
recorded and the next stage runs. An exception means bad input and is raised before any calculator
call; after the first call, a ``TSOptError`` or ``ValueError`` of a stage is recorded instead.

Two options narrow a route (release-0.7.0 slice 47). ``only_stage`` runs one stage and no other. The
hard search budget ``max_grad_equiv`` refuses a call once spent; the stage then ends with the reason
``budget_exhausted`` (beside ``not_converged``, ``irc_not_verified``, ``irc_reaction_mismatch``)
and keeps its partial result; the success check is outside the budget.

With ``learned_staging_path``, a verified and matched search stages its primitive values for a
person to review and merge (``library.overlay``). The learned table is never read or written here.

Units: Angstrom, Hartree, Hartree/Angstrom, radians.
"""

from __future__ import annotations

import inspect
import math
import os
import time
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

import eta_tsopt
from eta_tsopt.coords.constants import LINEAR_ANGLE_DEG
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import BudgetExhaustedError, CoordinateError, TSOptError
from eta_tsopt.library.cores import CoreTable, CoreTemplate3D
from eta_tsopt.library.matcher import ReactionDiff, covalent_graph, diff_reactant_product
from eta_tsopt.library.overlay import _has_path, _inside_package, stage_candidates
from eta_tsopt.library.projection import (
    CORE_FIT_RMSD_MAX_ANG,
    TIER1_GATE_EH_PER_ANG,
    CoreMatch,
    CoreProjection,
    match_core,
    project_conserved_core,
)
from eta_tsopt.library.schema import MotifTable
from eta_tsopt.library.seed import seed_tier15
from eta_tsopt.opt.irc import IRCReport, IRCVerifier, kabsch_rmsd
from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.probe.subspace_2n import DELTA_ANGULAR_RAD, Subspace2NProber, _mode_to_cartesian
from eta_tsopt.scan import BracketedBisectionScanner
from eta_tsopt.traj import TrajectoryRecorder, scoped
from eta_tsopt.types import InternalPrimitive, Molecule, TSResult

Vector = NDArray[np.float64]

_IRC_MODES: Final = ("frequencies", "eigenvalues")
_UNCHECKED: Final = "unchecked"

# stage -> (TSResult.tier_used, TSResult.method_used)
_STAGES: Final = {
    "1": ("1", "core_projection_prfo"),
    "2:projected": ("2", "subspace_2n"),
    "1.5": ("1.5", "tier15_subspace_2n"),
    "2:direct": ("2", "subspace_2n"),
    "guess": ("guess", "guess_prfo"),
    "scan": ("scan", "scan_prfo"),
    "3": ("3", "lanczos_rfo"),
}

ROUTE_PRFO_MAX_HESSIAN_REFRESHES: Final = 33
"""Exact-Hessian refreshes after the first that the ``guess`` and ``scan`` P-RFO may spend.

The value is floor(``max_steps`` / refresh streak) = floor(100 / 3). A refresh for a wrong count of
negative eigenvalues needs 3 consecutive steps without exactly one, so 33 is the most such refreshes
100 steps can ask for: a search whose index stays wrong then ends on the step limit, not on the
refresh limit. All three searches measured at slice 21 (item 1, 2r) stopped on the package
default of 3 after 11, 25 and 12 of their 100 steps. Refreshes after a rejected step can still
reach 33 first; that stop stays ``max_hessian_refreshes`` and is recorded. At most 34 exact
Hessians, each 6 x N gradient runs. The package default of ``GeodesicPRFOOptimizer`` is unchanged.
"""

# The package defaults of the P-RFO keywords, read once so that the diagnostics name them.
_PRFO_DEFAULTS: Final = {
    name: parameter.default
    for name, parameter in inspect.signature(GeodesicPRFOOptimizer.__init__).parameters.items()
    if name in ("trust_radius", "fmax", "max_steps", "max_hessian_refreshes")
}


class _CountingCalculator:
    """Forwards ``evaluate`` and counts the calls, including those that raise.

    With ``max_grad_equiv`` it also keeps the search's cost in gradient equivalents (a Hessian
    counts ``6 * n_atoms``) and refuses a call once that has reached the budget. ``paused`` stops
    both the count and the refusal, for the success check.
    """

    def __init__(
        self, calculator: Any, *, n_atoms: int = 0, max_grad_equiv: int | None = None
    ) -> None:
        self._calculator = calculator
        self._n_atoms = n_atoms
        self.max_grad_equiv = max_grad_equiv
        self.n_grad_calls = 0
        self.n_hess_calls = 0
        self.search_equiv = 0
        self.paused = False
        self.exhausted = False

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
        if not self.paused:
            if self.max_grad_equiv is not None and self.search_equiv >= self.max_grad_equiv:
                self.exhausted = True
                raise BudgetExhaustedError(
                    f"search budget of {self.max_grad_equiv} gradient equivalents spent"
                )
            self.search_equiv += 6 * self._n_atoms if hessian else 1
        if hessian:
            self.n_hess_calls += 1
        else:
            self.n_grad_calls += 1
        return self._calculator.evaluate(state, forces=forces, hessian=hessian)


@dataclass
class _Outcome:
    """What one stage produced; filled as it runs, so an exception keeps what was found."""

    stage: str
    ts: TSResult | None = None
    report: IRCReport | None = None
    match: bool | str = _UNCHECKED
    reason: str | None = None
    detail: dict[str, Any] = field(default_factory=dict)
    check: dict[str, Any] | None = None
    check_index: int | None = None


@dataclass(frozen=True)
class _Reaction:
    """The actives and the reactant-to-product direction, computed once per route.

    ``actives`` are the diff's bonds, forming then breaking. ``raw`` is, per active ``(i, j)``,
    ``|x_P[i] - x_P[j]| - |x_R[i] - x_R[j]|`` in Angstrom (positive for a breaking bond, negative
    for a forming one); ``unit`` is ``raw / ||raw||``.
    """

    actives: tuple[InternalPrimitive, ...]
    actions: tuple[str | None, ...]
    raw: Vector
    unit: Vector


_REFUSED_TESTS: Final = ("mode_count", "not_distinct", "not_below_ts")
"""The check outcomes that refuse a stage's converged end (R32 F5): its candidates are excluded."""


@dataclass(frozen=True)
class _Candidate:
    """An accepted P-RFO or Lanczos step with one negative mode, kept for Tier 3's start."""

    stage: str
    stream: str
    step: int
    x: Vector
    fmax_eh_per_ang: float
    energy_eh: float | None
    n_neg: int
    order: int

    def summary(self) -> dict[str, Any]:
        """The six fields ``diagnostics["tier3_start"]`` records, JSON-plain."""
        return {
            "source_stage": self.stage,
            "stream": self.stream,
            "step": self.step,
            "fmax_eh_per_ang": float(self.fmax_eh_per_ang),
            "energy_eh": self.energy_eh,
            "n_neg": self.n_neg,
        }


class _Candidates:
    """The router's own recorder: keeps the frames Tier 3 may start from (R32 F4).

    Always attached, so the start never depends on a caller's recorder. A frame of a stream
    ending ``.prfo`` or equal to ``3.lanczos`` is kept when it is accepted and its ``n_neg`` is
    1; every other frame is ignored. It writes no file and evaluates nothing.
    """

    def __init__(self) -> None:
        """Start empty."""
        self.candidates: list[_Candidate] = []
        self.refused: set[str] = set()
        self._arrived = 0
        self._stages = {_stream(stage): stage for stage in _STAGES}

    def frame(self, stream: str, x: ArrayLike, **scalars: Any) -> None:
        """Keep the frame if it is an accepted one-negative-mode step of a P-RFO or Lanczos."""
        order = self._arrived
        self._arrived += 1
        if stream == "3.lanczos":
            prefix = "3"
        elif stream.endswith(".prfo"):
            prefix = stream[: -len(".prfo")]
        else:
            return
        stage = self._stages.get(prefix)
        step, fmax = scalars.get("step"), scalars.get("fmax_eh_per_ang")
        if (
            stage is None
            or scalars.get("accepted") is not True
            or scalars.get("n_neg") != 1
            or isinstance(step, bool)
            or not isinstance(step, int)
            or not isinstance(fmax, int | float)
            or not math.isfinite(fmax)
        ):
            return
        point = np.array(x, dtype=np.float64).reshape(-1)
        point.flags.writeable = False
        energy = scalars.get("energy_eh")
        self.candidates.append(
            _Candidate(
                stage,
                stream,
                step,
                point,
                float(fmax),
                _plain(energy) if isinstance(energy, int | float) else None,
                1,
                order,
            )
        )

    def path(self, stream: str) -> Path | None:
        """This recorder writes no file."""
        return None

    def refuse(self, stage: str) -> None:
        """Exclude every candidate of ``stage``: its check refused the converged end."""
        self.refused.add(stage)

    def pick(self) -> tuple[_Candidate | None, _Candidate | None, list[str], int]:
        """Return the best and the runner-up eligible candidates, the refused stages, the count.

        The best has the smallest ``fmax_eh_per_ang``; a tie goes to the earlier frame. The
        refused stages are in stage order; the count is the number of candidates excluded.
        """
        eligible = sorted(
            (c for c in self.candidates if c.stage not in self.refused),
            key=lambda c: (c.fmax_eh_per_ang, c.order),
        )
        excluded = sum(1 for c in self.candidates if c.stage in self.refused)
        refused = [stage for stage in _STAGES if stage in self.refused]
        best = eligible[0] if eligible else None
        runner_up = eligible[1] if len(eligible) > 1 else None
        return best, runner_up, refused, excluded


class _Tee:
    """Forwards each frame to the router's candidate list and to the caller's recorder."""

    def __init__(self, candidates: _Candidates, caller: TrajectoryRecorder) -> None:
        """Pair the internal list with the caller's recorder."""
        self._candidates = candidates
        self._caller = caller

    def frame(self, stream: str, x: ArrayLike, **scalars: Any) -> None:
        """Give the frame to both."""
        self._candidates.frame(stream, x, **scalars)
        self._caller.frame(stream, x, **scalars)

    def path(self, stream: str) -> Path | None:
        """The caller's path of ``stream``."""
        return self._caller.path(stream)

    def last_value(self, stream: str, key: str) -> Any:
        """The caller's ``last_value`` (``None`` when its recorder keeps none)."""
        inner = getattr(self._caller, "last_value", None)
        return None if inner is None else inner(stream, key)


@dataclass
class _Route:
    """The state of one ``route`` call."""

    molecule: Molecule
    proxy: _CountingCalculator
    objective: Objective
    x0: Vector
    reactant: Vector | None
    product: Vector | None
    diff: ReactionDiff | None
    actives: list[InternalPrimitive] | None
    delta_e: float | None
    template: CoreTemplate3D | None = None
    fit_rmsd: float = math.nan
    projection: CoreProjection | None = None
    ran_2_projected: bool = False
    probed_15: bool = False
    reaction: _Reaction | None = None
    diagnostics: dict[str, Any] = field(default_factory=dict)
    candidates: _Candidates = field(default_factory=_Candidates)
    recorder: TrajectoryRecorder | None = None
    """What the stages are built with: the candidate list, teed to the caller's recorder."""

    @property
    def required_bonds(self) -> set[tuple[int, ...]] | None:
        """The F1 set a core's active bonds must equal; ``None`` with the molecule only."""
        if self.diff is not None:
            return {tuple(sorted(e)) for e in (*self.diff.forming, *self.diff.breaking)}
        if self.actives is not None:
            return {tuple(sorted(p.atoms)) for p in self.actives if p.kind == "bond"}
        return None


def _stream(stage: str) -> str:
    """The stage's name as a stream prefix: no colon in a file name."""
    return stage.replace(":", "_")


def _blank_check(stage: str) -> dict[str, Any]:
    """A check record with every key (R32 item 3) and nothing found yet."""
    return {
        "stage": stage,
        "test_failed": None,
        "failed_detail": None,
        "converged": None,
        "optimizer_stop_reason": None,
        "mode": None,
        "cutoff": None,
        "n_below_cutoff": None,
        "n_modes_total": None,
        "frequencies_cm1": None,
        "eigenvalues": None,
        "imaginary_cm1": [],
        "soft_imaginary_cm1": [],
        "soft_mode_overlaps": [],
        "hessian_error": None,
        "forward": None,
        "backward": None,
        "distinct": None,
        "both_below_ts": None,
        "reaction_match": None,
        "reaction_mismatch_bonds": None,
        "energy_ts_eh": None,
        "n_grad_calls": 0,
        "n_hess_calls": 0,
    }


def _first_failure(report: IRCReport) -> tuple[str | None, dict[str, Any] | None]:
    """Return the first failing test of the verifier's own order, and its detail."""
    if report.error is not None:
        return "hessian_error", None
    if not report.mode_check:
        return "mode_count", None
    for side, end in (("forward", report.forward), ("backward", report.backward)):
        assert end is not None
        if not end.converged:
            return "irc_end_not_converged", {
                "side": side,
                "stop_reason": end.diagnostics.get("stop_reason"),
            }
    if not report.distinct:
        return "not_distinct", None
    if not report.both_below_ts:
        return "not_below_ts", None
    return None, None


def _plain(value: float | None) -> float | None:
    """Return a finite float, else ``None``."""
    if value is None or not math.isfinite(value):
        return None
    return float(value)


def _values_at(
    symbols: Sequence[str], primitives: Sequence[InternalPrimitive], x: Vector
) -> list[float]:
    """Return the values of ``primitives`` at ``x``."""
    coords = GeodesicInternals(symbols, list(primitives))
    coords.build(x)
    return [float(v) for v in coords.values(x)[: len(primitives)]]


def _angle(positions: Vector, atoms: tuple[int, ...]) -> float:
    a, b, c = (positions[i] for i in atoms)
    u, v = a - b, c - b
    return float(np.arctan2(np.linalg.norm(np.cross(u, v)), np.dot(u, v)))


def _ends_match(
    forming: Iterable[tuple[int, int]],
    breaking: Iterable[tuple[int, int]],
    first: frozenset[tuple[int, int]],
    second: frozenset[tuple[int, int]],
) -> bool:
    """Whether two IRC end graphs are the elementary step of this bond change, either way round.

    One end holds all of ``forming`` and none of ``breaking``, the other all of ``breaking`` and
    none of ``forming``, and the bonds outside both sets are the same at both ends.
    """
    formed, broken = frozenset(forming), frozenset(breaking)
    changed = formed | broken
    if first - changed != second - changed:
        return False
    ends = (first & changed, second & changed)
    return ends in ((formed, broken), (broken, formed))


def _reaction_match(symbols: Sequence[str], diff: ReactionDiff, report: IRCReport) -> bool:
    """Whether one IRC end is bonded as the product and the other as the reactant."""
    assert report.forward is not None and report.backward is not None
    return _ends_match(
        diff.forming,
        diff.breaking,
        covalent_graph(symbols, report.forward.x),
        covalent_graph(symbols, report.backward.x),
    )


def _pairs(edges: Iterable[tuple[int, int]]) -> list[list[int]]:
    """Return ``edges`` as sorted ``[i, j]`` lists."""
    return [[int(i), int(j)] for i, j in sorted(edges)]


def _soft_mode_overlaps(
    x: Vector, soft_modes: Iterable[tuple[float, Vector]], bonds: Iterable[tuple[int, int]]
) -> list[dict[str, Any]]:
    """Return, per soft mode, its overlap with the stretch of each bond at ``x`` (TJ's R23 measure).

    For a unit Cartesian mode ``d`` and a bond ``(i, j)``, ``b`` is ``+e`` on atom ``i`` and ``-e``
    on atom ``j``, ``e = (x_i - x_j) / |x_i - x_j|``, normalised to 1; the overlap is ``|d . b|``.
    Nothing is compared with a threshold here.
    """
    positions = x.reshape(-1, 3)
    pairs = sorted(bonds)
    records = []
    for freq, mode in soft_modes:
        d = np.asarray(mode, dtype=np.float64).reshape(-1, 3)
        rows = []
        for i, j in pairs:
            e = positions[i] - positions[j]
            length = float(np.linalg.norm(e))
            if length == 0.0:
                overlap = 0.0
            else:
                overlap = abs(float(np.dot(d[i] - d[j], e / length))) / math.sqrt(2.0)
            rows.append([int(i), int(j), overlap])
        records.append({"freq_cm1": float(freq), "active": rows})
    return records


def _end_bonds(
    symbols: Sequence[str], end: Vector, reference: Vector | None
) -> dict[str, list[list[int]]] | None:
    """Return the bonds an IRC end has formed and broken against ``reference``."""
    if reference is None:
        return None
    graph, base = covalent_graph(symbols, end), covalent_graph(symbols, reference)
    return {"formed": _pairs(graph - base), "broken": _pairs(base - graph)}


def _mismatch_bonds(
    diff: ReactionDiff, forward: frozenset[tuple[int, int]], backward: frozenset[tuple[int, int]]
) -> dict[str, dict[str, list[list[int]]]]:
    """Return, per IRC end, the bonds that break the rule of ``_ends_match``.

    The ends take the roles (forward product-like and backward reactant-like, or the reverse) that
    leave fewer violations; a tie goes to forward product-like. A product-like end must hold every
    forming bond and no breaking bond, a reactant-like end the reverse. At an end, ``broken`` is a
    bond the rule needs and the end lacks; ``formed`` is a bond the rule bars and the end has.
    Bonds outside the changed set must agree: at each end, ``formed`` also holds those it has and
    the other end lacks, and ``broken`` those it lacks and the other has.
    """
    formed, broken = frozenset(diff.forming), frozenset(diff.breaking)
    changed = formed | broken

    def violations(
        graph: frozenset[tuple[int, int]],
        other: frozenset[tuple[int, int]],
        need: frozenset[tuple[int, int]],
        bar: frozenset[tuple[int, int]],
    ) -> dict[str, list[list[int]]]:
        return {
            "formed": _pairs((graph & bar) | ((graph - other) - changed)),
            "broken": _pairs((need - graph) | ((other - graph) - changed)),
        }

    options = []
    for need_f, bar_f in ((formed, broken), (broken, formed)):
        first = violations(forward, backward, need_f, bar_f)
        second = violations(backward, forward, bar_f, need_f)
        options.append(
            (
                len(first["formed"])
                + len(first["broken"])
                + len(second["formed"])
                + len(second["broken"]),
                first,
                second,
            )
        )
    _, first, second = min(options, key=lambda option: option[0])
    return {"forward": first, "backward": second}


class UniversalTSRouter:
    """Find a transition state with the richest tier the inputs allow, falling back on failure.

    Through eta's sketched ``find_saddle(state, engine, *, options)`` with a scalar ``options``
    mapping, only Tier 1 (a core match on ``state``) and Tier 3 are reachable, because scalar
    options cannot carry ``reactant``, ``product`` or ``active_primitives``. Mapping ``TSResult``
    to eta's ``TSValidation`` is eta's adapter.
    """

    def __init__(
        self,
        *,
        cores: CoreTable | None = None,
        priors: MotifTable | None = None,
        theory: str | None = None,
        tier1_gate: float = TIER1_GATE_EH_PER_ANG,
        irc: bool = True,
        irc_mode: str = "frequencies",
        max_grad_calls: int | None = None,
        only_stage: str | None = None,
        max_grad_equiv: int | None = None,
        prober_kwargs: Mapping[str, Any] | None = None,
        prfo_kwargs: Mapping[str, Any] | None = None,
        lanczos_kwargs: Mapping[str, Any] | None = None,
        scanner_kwargs: Mapping[str, Any] | None = None,
        learned_staging_path: str | os.PathLike[str] | None = None,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the tables, the success checks and the settings of the stages.

        Args:
            cores: Tier 1 core templates; ``None`` loads the shipped table.
            priors: Tier 1.5 motif priors; ``None`` loads the shipped table.
            theory: The calculator's level of theory, a label.
            tier1_gate: The Tier 1 gate, Hartree/Angstrom, ``> 0``.
            irc: Whether success needs an IRC check.
            irc_mode: ``"frequencies"`` or ``"eigenvalues"``.
            max_grad_calls: Once this many gradient calls are spent, no later stage starts.
            only_stage: One of the stage names; the route runs exactly that stage, if it is
                eligible on the input, and no other.
            max_grad_equiv: A hard budget on the search, in gradient equivalents (a Hessian
                counts ``6 * n_atoms``). A call made once it is spent is refused with
                ``BudgetExhaustedError`` and the stage ends ``budget_exhausted`` with its partial
                result. The success check is outside the budget.
            prober_kwargs: Keywords of ``Subspace2NProber``; the mode is ``"relaxed"`` and the
                executor ``"serial"``.
            prfo_kwargs: Keywords of ``GeodesicPRFOOptimizer``, except ``coords`` and
                ``initial_mode``. The ``guess`` and ``scan`` stages start from
                ``max_hessian_refreshes=ROUTE_PRFO_MAX_HESSIAN_REFRESHES`` and these apply on top.
            lanczos_kwargs: Keywords of ``GeodesicLanczosRFO``.
            scanner_kwargs: Keywords of ``BracketedBisectionScanner``, for the ``scan`` stage.
            learned_staging_path: File that learned candidates are staged into; ``None``
                stages nothing.
            recorder: Handed to every stage's optimizer, prober, scanner and check, each under
                the stage's name (``2:direct`` becomes ``2_direct``), and recorded in
                ``diagnostics["traj"]`` and the check records' ``geometry``. Use one recorder
                per ``route`` call. ``None`` (the default) records nothing; the result does not
                depend on it.

        Raises:
            ValueError: If an argument is not allowed.
        """
        if not (math.isfinite(tier1_gate) and tier1_gate > 0):
            raise ValueError(f"tier1_gate must be finite and > 0, got {tier1_gate}")
        if irc_mode not in _IRC_MODES:
            raise ValueError(f"irc_mode must be one of {_IRC_MODES}, got {irc_mode!r}")
        if max_grad_calls is not None and (
            isinstance(max_grad_calls, bool)
            or not isinstance(max_grad_calls, int)
            or max_grad_calls < 1
        ):
            raise ValueError(f"max_grad_calls must be None or an int >= 1, got {max_grad_calls!r}")
        if only_stage is not None and only_stage not in _STAGES:
            raise ValueError(
                f"only_stage must be None or one of {list(_STAGES)}, got {only_stage!r}"
            )
        if max_grad_equiv is not None and (
            isinstance(max_grad_equiv, bool)
            or not isinstance(max_grad_equiv, int)
            or max_grad_equiv < 1
        ):
            raise ValueError(f"max_grad_equiv must be None or an int >= 1, got {max_grad_equiv!r}")
        self._prfo_kwargs = dict(prfo_kwargs or {})
        banned = sorted({"initial_mode", "coords"} & self._prfo_kwargs.keys())
        if banned:
            raise ValueError(f"prfo_kwargs cannot set {banned}")
        self._prober_kwargs = dict(prober_kwargs or {})
        for name, only in (("executor", "serial"), ("mode", "relaxed")):
            if self._prober_kwargs.get(name, only) != only:
                raise ValueError(f"prober_kwargs[{name!r}] must be {only!r}")
        self._lanczos_kwargs = dict(lanczos_kwargs or {})
        self._scanner_kwargs = dict(scanner_kwargs or {})
        self._recorder = recorder
        self._scanner = BracketedBisectionScanner(**{"recorder": recorder, **self._scanner_kwargs})
        self._staging_path: Path | None = None
        if learned_staging_path is not None:
            path = Path(learned_staging_path)
            if _inside_package(path) or path.is_dir():
                raise ValueError(
                    "learned_staging_path must be a file outside the installed package"
                )
            if isinstance(theory, str) and _has_path(theory):
                raise ValueError("theory must not be a path when learned staging is on")
            self._staging_path = path
        if cores is None:
            cores = CoreTable.load_shipped()
        if priors is None:
            source = resources.files("eta_tsopt.library") / "data" / "motif_priors.json"
            with resources.as_file(source) as path:
                priors = MotifTable.load(os.fspath(path))
        self._cores = cores
        self._priors = priors
        self._theory = theory
        self._tier1_gate = float(tier1_gate)
        self._irc = bool(irc)
        self._irc_mode = irc_mode
        self._max_grad_calls = max_grad_calls
        self._only_stage = only_stage
        self._max_grad_equiv = max_grad_equiv

    def route(
        self,
        molecule: Molecule,
        calculator: Any,
        *,
        reactant: ArrayLike | None = None,
        product: ArrayLike | None = None,
        active_primitives: Sequence[InternalPrimitive] | None = None,
        delta_e_rxn_eh: float | None = None,
    ) -> TSResult:
        """Search for the transition state.

        Args:
            molecule: The caller's guess; supplies the symbols, charge and multiplicity.
            calculator: Any object with ``evaluate(state, *, forces, hessian)``.
            reactant: Reactant coordinates, Angstrom, ``(N, 3)`` or ``(3N,)``; with ``product``.
            product: Product coordinates in the same atom order.
            active_primitives: The reacting primitives; not together with ``product``.
            delta_e_rxn_eh: Reaction energy for the Hammond shift of Tier 1.5.

        Returns:
            The result of the succeeding stage; else of the last stage that returned one; else an
            unconverged result at ``molecule`` with a NaN energy. ``diagnostics`` records the
            stages, escalations and call counts. No input is modified.

        Raises:
            ValueError: On bad input, before any calculator call.
        """
        started = time.perf_counter()
        proxy = _CountingCalculator(
            calculator, n_atoms=molecule.n_atoms, max_grad_equiv=self._max_grad_equiv
        )
        run = self._validate(molecule, proxy, reactant, product, active_primitives, delta_e_rxn_eh)
        run.recorder = (
            run.candidates if self._recorder is None else _Tee(run.candidates, self._recorder)
        )
        run.diagnostics["tier1"] = self._eligibility(run)
        run.diagnostics["checks"] = []

        stages: list[str] = []
        escalations: list[dict[str, Any]] = []
        per_stage: dict[str, dict[str, int]] = {}
        budget: dict[str, int] | None = None
        returned: _Outcome | None = None
        stage: str | None = self._next_stage(None, run)
        if self._only_stage is not None and stage is None:
            escalations.append(
                {
                    "from": None,
                    "to": None,
                    "reason": "stage_not_eligible",
                    "detail": {"stage": self._only_stage},
                }
            )
        while stage is not None:
            outcome = _Outcome(stage)
            before = (proxy.n_grad_calls, proxy.n_hess_calls)
            self._run_stage(outcome, run)
            stages.append(stage)
            per_stage[stage] = {
                "n_grad_calls": proxy.n_grad_calls - before[0],
                "n_hess_calls": proxy.n_hess_calls - before[1],
            }
            if outcome.ts is not None:
                returned = outcome
            if outcome.reason is None:
                break
            following = self._next_stage(stage, run)
            blocked = (
                following is not None
                and self._max_grad_calls is not None
                and proxy.n_grad_calls >= self._max_grad_calls
            )
            detail = outcome.detail
            if outcome.check_index is not None:
                detail = {**detail, "check_index": outcome.check_index}
            escalations.append(
                {
                    "from": stage,
                    "to": None if blocked else following,
                    "reason": outcome.reason,
                    "detail": detail,
                }
            )
            if blocked:
                assert self._max_grad_calls is not None
                budget = {"max_grad_calls": self._max_grad_calls, "spent": proxy.n_grad_calls}
                escalations.append(
                    {"from": stage, "to": None, "reason": "budget", "detail": dict(budget)}
                )
                break
            stage = following

        return self._result(
            run, returned, stages, escalations, per_stage, budget, time.perf_counter() - started
        )

    # --- validation and eligibility

    def _validate(
        self,
        molecule: Molecule,
        proxy: _CountingCalculator,
        reactant: ArrayLike | None,
        product: ArrayLike | None,
        active_primitives: Sequence[InternalPrimitive] | None,
        delta_e_rxn_eh: float | None,
    ) -> _Route:
        n = molecule.n_atoms
        if (reactant is None) != (product is None):
            raise ValueError("reactant and product must both be given, or neither")
        if product is not None and active_primitives is not None:
            raise ValueError("give product or active_primitives, not both")

        def flat(value: ArrayLike, name: str) -> Vector:
            array = np.array(value, dtype=np.float64)
            if array.shape not in ((n, 3), (3 * n,)) or not np.isfinite(array).all():
                raise ValueError(f"{name} must be {n} finite atoms, got shape {array.shape}")
            return array.reshape(-1)

        xr = None if reactant is None else flat(reactant, "reactant")
        xp = None if product is None else flat(product, "product")
        x0 = molecule.coords_array().reshape(-1)

        actives = None
        if active_primitives is not None:
            actives = list(active_primitives)
            seen: set[tuple[str, tuple[int, ...], int | None]] = set()
            upper = math.radians(LINEAR_ANGLE_DEG) - DELTA_ANGULAR_RAD
            for p in actives:
                if max(p.atoms) >= n:
                    raise ValueError(f"atoms {p.atoms} out of range for {n} atoms")
                key = (p.kind, min(p.atoms, p.atoms[::-1]), p.axis)
                if key in seen:
                    raise ValueError(f"duplicate active primitive {p.kind} {p.atoms}")
                seen.add(key)
                if p.kind == "angle":
                    value = _angle(x0.reshape(-1, 3), p.atoms)
                    if not DELTA_ANGULAR_RAD < value <= upper:
                        raise ValueError(
                            f"angle {p.atoms} is {math.degrees(value):.3f} degrees, "
                            "outside the prober's window"
                        )

        if delta_e_rxn_eh is not None:
            if xr is None:
                raise ValueError("delta_e_rxn_eh needs reactant and product")
            if not math.isfinite(delta_e_rxn_eh):
                raise ValueError(f"delta_e_rxn_eh must be finite, got {delta_e_rxn_eh}")

        diff = None
        if xr is not None and xp is not None:
            diff = diff_reactant_product(molecule.symbols, xr, xp)

        return _Route(
            molecule=molecule,
            proxy=proxy,
            objective=Objective(proxy, molecule),
            x0=x0,
            reactant=xr,
            product=xp,
            diff=diff,
            actives=actives,
            delta_e=None if delta_e_rxn_eh is None else float(delta_e_rxn_eh),
        )

    def _eligibility(self, run: _Route) -> list[dict[str, Any]]:
        """Match every template, record each, and set the first eligible one on ``run``."""
        required = run.required_bonds
        x_match = run.x0 if run.reactant is None else run.reactant
        candidates: list[tuple[CoreMatch, CoreTemplate3D]] = [
            (match_core(run.molecule.symbols, x_match, t, required_bonds=required), t)
            for t in self._cores.templates
        ]
        candidates.sort(
            key=lambda c: (c[0].fit_rmsd if c[0].matched else math.inf, c[1].template_id)
        )
        records = []
        for match, template in candidates:
            reason = None
            if not match.matched:
                reason = "no_match"
            elif match.truncated:
                reason = "truncated"
            elif not match.fit_rmsd <= CORE_FIT_RMSD_MAX_ANG:
                reason = "fit_rmsd"
            elif required is not None:
                mapped = {
                    tuple(sorted(match.atom_map[a] for a in p.atoms))
                    for p in template.active_primitives
                }
                if mapped != required:
                    reason = "active_mismatch"
            if reason is None and run.template is None:
                run.template = template
                run.fit_rmsd = match.fit_rmsd
            records.append(
                {
                    "template_id": template.template_id,
                    "n_matches": match.n_matches,
                    "fit_rmsd": _plain(match.fit_rmsd),
                    "eligible": reason is None,
                    "reason": reason,
                }
            )
        return records

    # --- the cascade

    def _next_stage(self, after: str | None, run: _Route) -> str | None:
        """Return the stage that follows ``after`` (``None``: the first)."""
        if self._only_stage is not None:
            if after is None and self._eligible(self._only_stage, run):
                return self._only_stage
            return None
        order = list(_STAGES)
        for stage in order[0 if after is None else order.index(after) + 1 :]:
            if self._eligible(stage, run):
                return stage
        return None

    def _eligible(self, stage: str, run: _Route) -> bool:
        """Whether ``stage``'s condition holds on this input and the stages run so far."""
        if stage == "1":
            return run.template is not None
        if stage == "2:projected":
            return run.projection is not None and run.projection.stop_reason == "projected"
        if stage == "1.5":
            return run.diff is not None
        if stage == "2:direct":
            return not run.ran_2_projected and (
                run.actives is not None or (run.diff is not None and not run.probed_15)
            )
        if stage in ("guess", "scan"):
            return run.diff is not None
        return stage == "3"

    def _run_stage(self, outcome: _Outcome, run: _Route) -> None:
        """Run one stage and its success check, containing its errors after the first call."""
        runner = {
            "1": self._tier1,
            "2:projected": self._tier2_projected,
            "1.5": self._tier15,
            "2:direct": self._tier2_direct,
            "guess": self._guess,
            "scan": self._scan,
            "3": self._tier3,
        }[outcome.stage]
        try:
            runner(outcome, run)
            if run.proxy.exhausted:
                self._budget_out(outcome, run)
            elif outcome.reason is None:
                run.proxy.paused = True  # the check is outside the search budget
                try:
                    self._check(outcome, run)
                finally:
                    run.proxy.paused = False
        except BudgetExhaustedError:
            self._budget_out(outcome, run)
        except (TSOptError, ValueError) as exc:
            if run.proxy.n_grad_calls + run.proxy.n_hess_calls == 0:
                raise
            outcome.reason = f"exception:{type(exc).__name__}: {exc}"
            outcome.detail = {}
            if outcome.check is not None:
                outcome.check["test_failed"] = "exception"
                outcome.check["failed_detail"] = {"error": f"{type(exc).__name__}: {exc}"}
        finally:
            # Whatever the check found stays, however the stage ended.
            if outcome.check is not None:
                for side in ("forward", "backward"):
                    if outcome.check[side] is None:
                        outcome.check[side] = {"ran": False, "why": "exception"}
                outcome.check_index = len(run.diagnostics["checks"])
                run.diagnostics["checks"].append(outcome.check)
                if outcome.check.get("test_failed") in _REFUSED_TESTS:
                    run.candidates.refuse(outcome.stage)

    def _budget_out(self, outcome: _Outcome, run: _Route) -> None:
        """End the stage ``budget_exhausted``, keeping the partial ``outcome.ts``; no check runs."""
        outcome.reason = "budget_exhausted"
        outcome.detail = {
            "max_grad_equiv": self._max_grad_equiv,
            "spent_equiv": run.proxy.search_equiv,
        }

    def _stage_kwargs(self, kwargs: Mapping[str, Any], run: _Route, stage: str) -> dict[str, Any]:
        """Return ``kwargs`` with the recorder of ``stage`` added: always, for the candidates."""
        return {**kwargs, "recorder": scoped(run.recorder, _stream(stage))}

    def _traj_path(self, stream: str) -> str | None:
        """Return the recorder's relative path of ``stream``, or ``None`` if it wrote none."""
        manifest = getattr(self._recorder, "manifest", None)
        entry = None if manifest is None else manifest().get(stream)
        return None if entry is None else str(entry["path"])

    def _tier1(self, outcome: _Outcome, run: _Route) -> None:
        assert run.template is not None
        record: dict[str, Any] = {
            "template_id": run.template.template_id,
            "fit_rmsd": _plain(run.fit_rmsd),
            "core_rmsd": None,
            "relax_converged": None,
            "gate_norm": None,
            "core_cart_grad_norm": None,
            "core_rmsd_after_prfo": None,
        }
        run.diagnostics["projection"] = record
        x_match = run.x0 if run.reactant is None else run.reactant
        projection = project_conserved_core(
            run.objective,
            x_match,
            run.template,
            tier1_gate=self._tier1_gate,
            required_bonds=run.required_bonds,
        )
        run.projection = projection
        record["core_rmsd"] = _plain(projection.core_rmsd)
        record["relax_converged"] = bool(projection.relax_converged)
        record["gate_norm"] = _plain(projection.gate_norm)
        record["core_cart_grad_norm"] = _plain(projection.core_cart_grad_norm)
        if projection.stop_reason != "projected":
            outcome.reason = f"projection:{projection.stop_reason}"
            return
        if not projection.gate_passed:
            outcome.reason = "tier1_gate"
            outcome.detail = {
                "gate_norm": _plain(projection.gate_norm),
                "tier1_gate": self._tier1_gate,
            }
            return
        coords = GeodesicInternals(run.molecule.symbols, list(projection.active))
        outcome.ts = GeodesicPRFOOptimizer(
            coords, **self._stage_kwargs(self._prfo_kwargs, run, outcome.stage)
        ).optimize(run.objective, projection.x)
        positions = outcome.ts.ts_molecule.coords_array()
        record["core_rmsd_after_prfo"] = _plain(
            kabsch_rmsd(positions[list(projection.atom_map)], run.template.core_coords)
        )

    def _probe(
        self,
        outcome: _Outcome,
        run: _Route,
        x: Vector,
        actives: Sequence[InternalPrimitive],
    ) -> None:
        """Run the prober from ``x``; set the stage's search result or its failure."""
        values = None
        if run.product is not None:
            values = _values_at(run.molecule.symbols, actives, run.product)
        prober = Subspace2NProber(
            **self._stage_kwargs({**self._prober_kwargs, "mode": "relaxed"}, run, outcome.stage)
        )
        probe_run = prober.run(
            run.objective,
            x,
            actives,
            product_active_values=values,
            prfo_kwargs=dict(self._prfo_kwargs),
        )
        if outcome.stage != "1.5":
            run.diagnostics["probe"] = {"outcome": probe_run.outcome}
        if probe_run.ts is None:
            outcome.reason = f"probe:{probe_run.outcome}"
            outcome.detail = {"detail": probe_run.detail}
        else:
            outcome.ts = probe_run.ts

    def _tier2_projected(self, outcome: _Outcome, run: _Route) -> None:
        assert run.projection is not None
        run.ran_2_projected = True
        self._probe(outcome, run, run.projection.x, run.projection.active)

    def _tier15(self, outcome: _Outcome, run: _Route) -> None:
        assert run.reactant is not None and run.product is not None
        seed = seed_tier15(
            run.objective,
            run.reactant,
            run.product,
            self._priors,
            hammond_shift=run.delta_e is not None,
            delta_e_rxn_eh=run.delta_e,
        )
        run.diagnostics["seed"] = {"stop_reason": seed.stop_reason, "keys": list(seed.keys)}
        if seed.stop_reason != "seeded":
            outcome.reason = f"seed:{seed.stop_reason}"
        elif not seed.ready_for_probe:
            outcome.reason = "seed:not_ready_for_probe"
        else:
            run.probed_15 = True
            self._probe(outcome, run, seed.x, seed.active)

    def _tier2_direct(self, outcome: _Outcome, run: _Route) -> None:
        actives = run.actives
        if actives is None:
            assert run.diff is not None
            actives = [b.primitive for b in run.diff.bonds]
        self._probe(outcome, run, run.x0, actives)

    def _reaction(self, run: _Route) -> _Reaction:
        """Return the actives and the direction of the caller's reactant and product, once."""
        if run.reaction is None:
            assert run.diff is not None and run.reactant is not None and run.product is not None
            bonds = run.diff.bonds
            xr, xp = run.reactant.reshape(-1, 3), run.product.reshape(-1, 3)
            raw = np.array(
                [
                    float(
                        np.linalg.norm(xp[b.primitive.atoms[0]] - xp[b.primitive.atoms[1]])
                        - np.linalg.norm(xr[b.primitive.atoms[0]] - xr[b.primitive.atoms[1]])
                    )
                    for b in bonds
                ],
                dtype=np.float64,
            )
            norm = float(np.linalg.norm(raw))
            if not 0.0 < norm < math.inf:
                raise ValueError("the reaction direction has no length change")
            run.reaction = _Reaction(
                actives=tuple(b.primitive for b in bonds),
                actions=tuple(b.action for b in bonds),
                raw=raw,
                unit=raw / norm,
            )
        return run.reaction

    def _reaction_record(self, run: _Route) -> dict[str, Any]:
        reaction = self._reaction(run)
        return {
            "actives": [
                {"atoms": list(p.atoms), "action": a}
                for p, a in zip(reaction.actives, reaction.actions, strict=True)
            ],
            "direction_raw": [float(v) for v in reaction.raw],
            "direction_unit": [float(v) for v in reaction.unit],
        }

    def _route_prfo(
        self, outcome: _Outcome, run: _Route, record: dict[str, Any], start: Vector
    ) -> None:
        """P-RFO from ``start``, first following the reaction mode; the settings of item 3."""
        reaction = self._reaction(run)
        stage_kwargs = self._prfo_kwargs_for_stage()
        mode = _mode_to_cartesian(run.molecule.symbols, reaction.actives, start, reaction.unit)
        optimizer = GeodesicPRFOOptimizer(
            GeodesicInternals(run.molecule.symbols),
            **self._stage_kwargs(stage_kwargs, run, outcome.stage),
            initial_mode=mode,
        )
        if outcome.stage == "guess":
            # The scan record's "settings" are the scanner's; its P-RFO takes these same ones.
            record["settings"] = {
                **_PRFO_DEFAULTS,
                **stage_kwargs,
                "initial_mode": "reaction_direction",
            }
        outcome.ts = optimizer.optimize(run.objective, start.copy())
        info = outcome.ts.diagnostics
        record["prfo"] = {
            "stop_reason": info.get("stop_reason"),
            "n_steps": info.get("n_steps"),
            "n_hessian_refreshes": info.get("n_hessian_refreshes"),
            "n_negative_eigenvalues": [int(v) for v in info.get("n_negative_eigenvalues", [])],
            "followed_eigenvalue": [_plain(float(v)) for v in info.get("followed_eigenvalue", [])],
            "mode_overlap": [_plain(float(v)) for v in info.get("mode_overlap", [])],
        }

    def _prfo_kwargs_for_stage(self) -> dict[str, Any]:
        """The P-RFO keywords of ``guess`` and ``scan``: item 3(i) under the caller's own."""
        return {"max_hessian_refreshes": ROUTE_PRFO_MAX_HESSIAN_REFRESHES, **self._prfo_kwargs}

    def _guess(self, outcome: _Outcome, run: _Route) -> None:
        record = self._reaction_record(run)
        run.diagnostics["guess"] = record
        self._route_prfo(outcome, run, record, run.x0)

    def _scan(self, outcome: _Outcome, run: _Route) -> None:
        assert run.reactant is not None
        reaction = self._reaction(run)
        record = self._reaction_record(run)
        run.diagnostics["scan"] = record
        scan = self._scanner.scan(
            run.objective, run.reactant, reaction.actives, [float(v) for v in reaction.unit]
        )
        pair = scan.diagnostics.get("bystander_pair")
        record.update(
            {
                "settings": {
                    "initial_step": self._scanner_kwargs.get("initial_step"),
                    "initial_step_resolved": _plain(scan.diagnostics["initial_step"]),
                    "m_w_da": _plain(scan.diagnostics["m_w_da"]),
                    "k_init_ang_da": _plain(scan.diagnostics["k_init_ang_da"]),
                    **{
                        name: scan.diagnostics[name]
                        for name in (
                            "contraction",
                            "max_total_disp",
                            "max_points",
                            "uphill_tolerance",
                            "fmax",
                            "max_relax_steps",
                        )
                    },
                },
                "converged": bool(scan.converged),
                "stop_reason": scan.stop_reason,
                "n_records": len(scan.records),
                "bracket": [_plain(v) for v in scan.bracket],
                "best_displacement": _plain(scan.best_displacement),
                "best_energy_eh": _plain(scan.best_energy_eh),
                "q0_active_values": [_plain(v) for v in scan.q0_active_values],
                "bystander_pair": None if pair is None else [int(i) for i in pair],
                "error": scan.diagnostics.get("error"),
                "relax_stop_reason": scan.diagnostics.get("relax_stop_reason"),
            }
        )
        if not scan.converged:
            outcome.reason = f"scan:{scan.stop_reason}"
            return
        self._route_prfo(outcome, run, record, np.asarray(scan.best_coords, dtype=np.float64))

    def _tier3(self, outcome: _Outcome, run: _Route) -> None:
        """Lanczos-RFO from the best point earlier stages reached, else from ``x0`` (R32 F4, F5)."""
        best, runner_up, refused, n_excluded = run.candidates.pick()
        record: dict[str, Any] = {
            "source_stage": "x0" if best is None else best.stage,
            "n_candidates": len(run.candidates.candidates),
            "n_excluded": n_excluded,
            "excluded_stages": refused,
            "runner_up": None if runner_up is None else runner_up.summary(),
        }
        if best is not None:
            record = {**best.summary(), **record}
        run.diagnostics["tier3_start"] = record
        coords = GeodesicInternals(run.molecule.symbols)
        outcome.ts = GeodesicLanczosRFO(
            coords, **self._stage_kwargs(self._lanczos_kwargs, run, outcome.stage)
        ).optimize(run.objective, (run.x0 if best is None else best.x).copy())

    def _check(self, outcome: _Outcome, run: _Route) -> None:
        """Success: converged, IRC-verified and, with reactant and product, the same reaction.

        The stage's check record is built on ``outcome.check`` as each test runs (R32), so an
        exception leaves what was found.
        """
        assert outcome.ts is not None
        ts = outcome.ts
        record = _blank_check(outcome.stage)
        record["converged"] = bool(ts.converged)
        record["optimizer_stop_reason"] = ts.diagnostics.get("stop_reason")
        if self._recorder is not None:
            record["geometry"] = {"ts": None, "forward": None, "backward": None}
        if not ts.converged:
            outcome.check = record
            record["test_failed"] = "not_converged"
            record["forward"] = record["backward"] = {"ran": False, "why": "not_converged"}
            outcome.reason = "not_converged"
            outcome.detail = {"stop_reason": ts.diagnostics.get("stop_reason")}
            return
        if not self._irc:
            return
        outcome.check = record
        symbols = run.molecule.symbols
        verifier = IRCVerifier(
            lambda: GeodesicMinimizer(
                GeodesicInternals(symbols),
                **self._stage_kwargs({"fmax": FMAX_PHYSICAL}, run, outcome.stage),
            ),
            mode=self._irc_mode,
            keep_soft_modes=True,
        )
        x_ts = ts.ts_molecule.coords_array().reshape(-1)
        report = verifier.verify(run.objective, x_ts)
        outcome.report = report
        self._record_check(record, outcome.stage, ts, report, x_ts)
        self._fill_check(record, run, report, verifier.cutoff, x_ts)
        if not report.irc_verified:
            outcome.reason = "irc_not_verified"
            outcome.detail = {"n_below_cutoff": int(report.n_below_cutoff)}
            record["test_failed"], record["failed_detail"] = _first_failure(report)
        elif run.diff is not None:
            outcome.match = _reaction_match(symbols, run.diff, report)
            record["reaction_match"] = bool(outcome.match)
            if not outcome.match:
                outcome.reason = "irc_reaction_mismatch"
                record["test_failed"] = "reaction_mismatch"
                assert report.forward is not None and report.backward is not None
                record["reaction_mismatch_bonds"] = _mismatch_bonds(
                    run.diff,
                    covalent_graph(symbols, report.forward.x),
                    covalent_graph(symbols, report.backward.x),
                )

    def _record_check(
        self, record: dict[str, Any], stage: str, ts: TSResult, report: IRCReport, x_ts: Vector
    ) -> None:
        """Write the checked geometry and each roll-down end that ran, from the report."""
        recorder = scoped(self._recorder, _stream(stage))
        if recorder is None:
            return
        recorder.frame(
            "check_ts",
            x_ts,
            energy_eh=_plain(report.energy_ts_eh),
            stop_reason=ts.diagnostics.get("stop_reason"),
        )
        for side, end in (("forward", report.forward), ("backward", report.backward)):
            if end is not None:
                recorder.frame(
                    f"irc_{side}",
                    end.x,
                    energy_eh=_plain(end.energy_eh),
                    stop_reason=end.diagnostics.get("stop_reason"),
                )
        for side, name in (
            ("ts", "check_ts"),
            ("forward", "irc_forward"),
            ("backward", "irc_backward"),
        ):
            record["geometry"][side] = self._traj_path(f"{_stream(stage)}.{name}")

    @staticmethod
    def _fill_check(
        record: dict[str, Any], run: _Route, report: IRCReport, cutoff: float, x_ts: Vector
    ) -> None:
        """Copy what the verifier found into ``record`` (everything but the verdict)."""
        spectrum = report.frequencies_cm1 if report.mode == "frequencies" else report.eigenvalues
        record.update(
            {
                "mode": report.mode,
                "cutoff": cutoff,
                "n_below_cutoff": int(report.n_below_cutoff),
                "n_modes_total": None if spectrum is None else len(spectrum),
                "frequencies_cm1": None
                if report.frequencies_cm1 is None
                else list(report.frequencies_cm1),
                "eigenvalues": None if report.eigenvalues is None else list(report.eigenvalues),
                "imaginary_cm1": [] if spectrum is None else [v for v in spectrum if v < cutoff],
                "soft_imaginary_cm1": list(report.soft_imaginary_modes),
                "hessian_error": report.error,
                "distinct": None if report.forward is None else bool(report.distinct),
                "both_below_ts": None if report.forward is None else bool(report.both_below_ts),
                "energy_ts_eh": _plain(report.energy_ts_eh),
                "n_grad_calls": int(report.n_grad_calls),
                "n_hess_calls": int(report.n_hess_calls),
            }
        )
        bonds = run.required_bonds
        record["soft_mode_overlaps"] = (
            []
            if report.soft_modes is None
            else _soft_mode_overlaps(
                x_ts, report.soft_modes, [(int(i), int(j)) for i, j in sorted(bonds or ())]
            )
        )
        symbols = run.molecule.symbols
        for side, end, rmsd in (
            ("forward", report.forward, report.rmsd_forward_ts),
            ("backward", report.backward, report.rmsd_backward_ts),
        ):
            if end is None:
                why = "hessian_error" if report.error is not None else "mode_check"
                record[side] = {"ran": False, "why": why}
                continue
            record[side] = {
                "ran": True,
                "converged": bool(end.converged),
                "stop_reason": end.diagnostics.get("stop_reason"),
                "energy_eh": _plain(end.energy_eh),
                "rmsd_to_ts_ang": _plain(rmsd),
                "bonds_vs_reactant": _end_bonds(symbols, end.x, run.reactant),
                "bonds_vs_product": _end_bonds(symbols, end.x, run.product),
            }

    # --- the result

    def _result(
        self,
        run: _Route,
        returned: _Outcome | None,
        stages: list[str],
        escalations: list[dict[str, Any]],
        per_stage: dict[str, dict[str, int]],
        budget: dict[str, int] | None,
        wall_time: float,
    ) -> TSResult:
        if returned is not None:
            stage = returned.stage
        else:
            stage = stages[-1] if stages else self._only_stage or "3"
        tier, method = _STAGES[stage]
        ts = None if returned is None else returned.ts
        report = None if returned is None else returned.report
        energy = math.nan if ts is None else ts.energy_ha
        imaginary = None if ts is None else ts.imaginary_freq_cm1
        if report is not None:
            imaginary = report.imaginary_freq_cm1
        irc_verified = report is not None and bool(report.irc_verified)

        diagnostics = {
            **run.diagnostics,
            "stages": stages,
            "escalations": escalations,
            "per_stage": per_stage,
            "irc": {
                "irc_verified": irc_verified,
                "n_below_cutoff": None if report is None else int(report.n_below_cutoff),
                "imaginary_freq_cm1": None if report is None else _plain(report.imaginary_freq_cm1),
                "irc_reaction_match": _UNCHECKED if returned is None else returned.match,
            },
            "learned": self._learn(run, returned),
            "energy_finite": math.isfinite(energy),
            "budget": budget,
        }
        if self._max_grad_equiv is not None:
            diagnostics["budget_equiv"] = {
                "max_grad_equiv": self._max_grad_equiv,
                "spent_equiv": run.proxy.search_equiv,
                "exhausted": run.proxy.exhausted,
            }
        if self._recorder is not None:
            manifest = getattr(self._recorder, "manifest", None)
            diagnostics["traj"] = {} if manifest is None else manifest()
        return TSResult(
            converged=ts is not None and ts.converged,
            method_used=method,
            tier_used=tier,
            ts_molecule=run.molecule if ts is None else ts.ts_molecule,
            energy_ha=energy,
            imaginary_freq_cm1=imaginary,
            irc_verified=irc_verified,
            n_grad_calls=run.proxy.n_grad_calls,
            n_hess_calls=run.proxy.n_hess_calls,
            wall_time_sec=wall_time,
            diagnostics=diagnostics,
        )

    # --- the learned loop (staging only)

    def _learn(self, run: _Route, returned: _Outcome | None) -> str:
        """Stage the returned TS's primitive values; return the ``learned`` diagnostic."""
        if self._staging_path is None:
            return "off"
        if run.diff is None:
            return "skipped:no_reactant_product"
        # A mismatch is the one failure of a search that converged and passed its IRC check.
        if returned is None or returned.reason not in (None, "irc_reaction_mismatch"):
            return "skipped:not_verified"
        if returned.match is not True:
            return "skipped:reaction_mismatch"
        assert returned.ts is not None and returned.report is not None
        actives = [*run.diff.bonds, *run.diff.angles, *run.diff.dihedrals]
        x_ts = returned.ts.ts_molecule.coords_array().reshape(-1)
        try:
            values = _values_at(run.molecule.symbols, [a.primitive for a in actives], x_ts)
        except CoordinateError:
            return "skipped:coordinates"
        if not all(math.isfinite(v) for v in values):
            return "skipped:coordinates"
        run_id = uuid.uuid4().hex
        provenance = {
            "scheme": "learned",
            "tier": _STAGES[returned.stage][0],
            "calculator": type(run.proxy._calculator).__name__,
            "theory": self._theory,
            "eta_tsopt": eta_tsopt.__version__,
            "date": datetime.now(UTC).date().isoformat(),
            "run_id": run_id,
            "irc_verified": True,
            "irc_reaction_match": True,
        }
        candidates = [
            {
                "candidate_id": f"{run_id}:{n}:{active.key}",
                "motif_key": active.key,
                "primitive_kind": active.primitive.kind,
                "value": value,
                "k_eff": None,
                "imag_freq_cm1": _plain(returned.report.imaginary_freq_cm1),
                "provenance": provenance,
            }
            for n, (active, value) in enumerate(zip(actives, values, strict=True))
        ]
        status = stage_candidates(self._staging_path, candidates).status
        return status if status.startswith("staged:") else f"skipped:{status}"
