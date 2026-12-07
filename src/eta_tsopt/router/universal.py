"""``UniversalTSRouter``: the A5 stage cascade (mission release-0.6.0, section 5.6).

The stages, in order, each at most once, a stage whose inputs are missing being skipped:

* ``1``: project an eligible conserved core, then P-RFO if the Tier 1 gate passes;
* ``2:projected``: the 2N-subspace prober from the projected geometry;
* ``1.5``: the motif-prior seed from reactant and product, then the prober;
* ``2:direct``: the prober from the caller's geometry;
* ``3``: Lanczos RFO from the caller's geometry, always last.

A stage succeeds when its search converged, the IRC verified it (unless ``irc=False``) and, with
reactant and product, the two IRC ends are the caller's reactant and product bonding. A failure is
recorded and the next stage runs. An exception means bad input and is raised before any calculator
call; after the first call, a ``TSOptError`` or ``ValueError`` of a stage is recorded instead.

With ``learned_staging_path``, a verified and matched search stages its primitive values for a
person to review and merge (``library.overlay``). The learned table is never read or written here.

Units: Angstrom, Hartree, Hartree/Angstrom, radians.
"""

from __future__ import annotations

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
from eta_tsopt.errors import CoordinateError, TSOptError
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
from eta_tsopt.probe.subspace_2n import DELTA_ANGULAR_RAD, Subspace2NProber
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
    "3": ("3", "lanczos_rfo"),
}


class _CountingCalculator:
    """Forwards ``evaluate`` and counts the calls, including those that raise."""

    def __init__(self, calculator: Any) -> None:
        self._calculator = calculator
        self.n_grad_calls = 0
        self.n_hess_calls = 0

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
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
    diagnostics: dict[str, Any] = field(default_factory=dict)

    @property
    def required_bonds(self) -> set[tuple[int, ...]] | None:
        """The F1 set a core's active bonds must equal; ``None`` with the molecule only."""
        if self.diff is not None:
            return {tuple(sorted(e)) for e in (*self.diff.forming, *self.diff.breaking)}
        if self.actives is not None:
            return {tuple(sorted(p.atoms)) for p in self.actives if p.kind == "bond"}
        return None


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
        prober_kwargs: Mapping[str, Any] | None = None,
        prfo_kwargs: Mapping[str, Any] | None = None,
        lanczos_kwargs: Mapping[str, Any] | None = None,
        learned_staging_path: str | os.PathLike[str] | None = None,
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
            prober_kwargs: Keywords of ``Subspace2NProber``; the mode is ``"relaxed"`` and the
                executor ``"serial"``.
            prfo_kwargs: Keywords of ``GeodesicPRFOOptimizer``, except ``coords`` and
                ``initial_mode``.
            lanczos_kwargs: Keywords of ``GeodesicLanczosRFO``.
            learned_staging_path: File that learned candidates are staged into; ``None``
                stages nothing.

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
        self._prfo_kwargs = dict(prfo_kwargs or {})
        banned = sorted({"initial_mode", "coords"} & self._prfo_kwargs.keys())
        if banned:
            raise ValueError(f"prfo_kwargs cannot set {banned}")
        self._prober_kwargs = dict(prober_kwargs or {})
        for name, only in (("executor", "serial"), ("mode", "relaxed")):
            if self._prober_kwargs.get(name, only) != only:
                raise ValueError(f"prober_kwargs[{name!r}] must be {only!r}")
        self._lanczos_kwargs = dict(lanczos_kwargs or {})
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
        proxy = _CountingCalculator(calculator)
        run = self._validate(molecule, proxy, reactant, product, active_primitives, delta_e_rxn_eh)
        run.diagnostics["tier1"] = self._eligibility(run)

        stages: list[str] = []
        escalations: list[dict[str, Any]] = []
        per_stage: dict[str, dict[str, int]] = {}
        budget: dict[str, int] | None = None
        returned: _Outcome | None = None
        stage: str | None = self._next_stage(None, run)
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
            escalations.append(
                {
                    "from": stage,
                    "to": None if blocked else following,
                    "reason": outcome.reason,
                    "detail": outcome.detail,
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
        order = list(_STAGES)
        for stage in order[0 if after is None else order.index(after) + 1 :]:
            if stage == "1" and run.template is not None:
                return stage
            if stage == "2:projected" and run.projection is not None:
                if run.projection.stop_reason == "projected":
                    return stage
            if stage == "1.5" and run.diff is not None:
                return stage
            if stage == "2:direct" and not run.ran_2_projected:
                if run.actives is not None or (run.diff is not None and not run.probed_15):
                    return stage
            if stage == "3":
                return stage
        return None

    def _run_stage(self, outcome: _Outcome, run: _Route) -> None:
        """Run one stage and its success check, containing its errors after the first call."""
        runner = {
            "1": self._tier1,
            "2:projected": self._tier2_projected,
            "1.5": self._tier15,
            "2:direct": self._tier2_direct,
            "3": self._tier3,
        }[outcome.stage]
        try:
            runner(outcome, run)
            if outcome.reason is None:
                self._check(outcome, run)
        except (TSOptError, ValueError) as exc:
            if run.proxy.n_grad_calls + run.proxy.n_hess_calls == 0:
                raise
            outcome.reason = f"exception:{type(exc).__name__}: {exc}"
            outcome.detail = {}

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
        outcome.ts = GeodesicPRFOOptimizer(coords, **self._prfo_kwargs).optimize(
            run.objective, projection.x
        )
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
        prober = Subspace2NProber(**{**self._prober_kwargs, "mode": "relaxed"})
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

    def _tier3(self, outcome: _Outcome, run: _Route) -> None:
        coords = GeodesicInternals(run.molecule.symbols)
        outcome.ts = GeodesicLanczosRFO(coords, **self._lanczos_kwargs).optimize(
            run.objective, run.x0.copy()
        )

    def _check(self, outcome: _Outcome, run: _Route) -> None:
        """Success: converged, IRC-verified and, with reactant and product, the same reaction."""
        assert outcome.ts is not None
        if not outcome.ts.converged:
            outcome.reason = "not_converged"
            outcome.detail = {"stop_reason": outcome.ts.diagnostics.get("stop_reason")}
            return
        if not self._irc:
            return
        symbols = run.molecule.symbols
        verifier = IRCVerifier(
            lambda: GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL),
            mode=self._irc_mode,
        )
        report = verifier.verify(run.objective, outcome.ts.ts_molecule.coords_array().reshape(-1))
        outcome.report = report
        if not report.irc_verified:
            outcome.reason = "irc_not_verified"
            outcome.detail = {"n_below_cutoff": int(report.n_below_cutoff)}
        elif run.diff is not None:
            outcome.match = _reaction_match(symbols, run.diff, report)
            if not outcome.match:
                outcome.reason = "irc_reaction_mismatch"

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
        stage = returned.stage if returned is not None else stages[-1]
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
