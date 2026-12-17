"""``UniversalTSRouter`` (OPR.0.6.0.2): the cascade, eligibility, containment, counts, AC1, AC2.

Every surface here is a test surface (``core_surrogate``, LEPS) and every template and prior is
synthetic. AC1 proves the routing and projection mechanics only (its P-RFO starts converged); it
proves no chemistry.
"""

from __future__ import annotations

import copy
import functools
import json
from collections.abc import Sequence
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from numpy.typing import NDArray
from test_core_projection import SURROGATE_CORE, SURROGATE_TEMPLATE, bonds, make_template
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import (
    CoreTable,
    CoreTemplate3D,
    MotifEntry,
    MotifTable,
    covalent_graph,
    diff_reactant_product,
    projection,
)
from eta_tsopt.opt.irc import IRCReport, IRCVerifier
from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
from eta_tsopt.opt.minimize import GeodesicMinimizer, MinimizeResult
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.probe.subspace_2n import Subspace2NProber
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.router.universal import _ends_match
from eta_tsopt.types import InternalPrimitive, Molecule, TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

Coords = NDArray[np.float64]

SIDES = bonds(*surrogate.SIDES)
H3_BONDS = bonds((0, 1), (1, 2))


def surrogate_cores() -> CoreTable:
    """The synthetic surrogate template, alone."""
    return CoreTable([SURROGATE_TEMPLATE], allow_synthetic=True)


@functools.cache
def irc_product(hindered: bool = False) -> tuple[float, ...]:
    """The P-side minimum that the surrogate saddle's IRC reaches."""
    objective = Objective(
        surrogate.CoreSurrogate(hindered=hindered), surrogate.molecule(surrogate.reactant())
    )
    saddle = GeodesicPRFOOptimizer(
        GeodesicInternals(surrogate.SYMBOLS), fmax=1e-6, max_steps=300
    ).optimize(objective, surrogate.saddle_start())
    report = IRCVerifier(
        lambda: GeodesicMinimizer(GeodesicInternals(surrogate.SYMBOLS), fmax=1e-4, max_steps=500),
        mode="eigenvalues",
    ).verify(objective, saddle.ts_molecule.coords_array().reshape(-1))
    assert saddle.converged and report.irc_verified
    assert report.forward is not None and report.backward is not None
    (end,) = [
        e.x
        for e in (report.forward, report.backward)
        if covalent_graph(surrogate.SYMBOLS, e.x) == surrogate.P_BONDS
    ]
    return tuple(float(v) for v in end)


def compact_product() -> Coords:
    """A product-graph geometry as compact as ``surrogate.reactant()``."""
    return np.array(
        [
            [-1.4, -0.7, 0.0],
            [1.4, -0.7, 0.0],
            [-1.4, 0.7, 0.0],
            [1.4, 0.7, 0.0],
            [-2.41, -1.1, 0.0],
            [-2.41, 1.1, 0.0],
        ]
    ).reshape(-1)


def surrogate_priors() -> MotifTable:
    """Synthetic priors for the surrogate's changed bonds: the square's side."""
    diff = diff_reactant_product(surrogate.SYMBOLS, surrogate.reactant(), compact_product())
    record = json.dumps({"scheme": "synthetic", "note": "test value"}, sort_keys=True)
    return MotifTable(
        [
            MotifEntry(
                motif_key=key,
                primitive_kind="bond",
                median_val=1.87,
                iqr_val=0.0,
                sample_count=1,
                provenance=[record],
            )
            for key in sorted({b.key for b in diff.bonds})
        ],
        allow_synthetic=True,
    )


def no_priors() -> MotifTable:
    """A table that seeds nothing."""
    return MotifTable([])


class Counter:
    """Counts the calls reaching a calculator."""

    def __init__(self, inner: Any) -> None:
        """Wrap a calculator."""
        self.inner = inner
        self.n_grad = 0
        self.n_hess = 0

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
        """Count and forward."""
        if hessian:
            self.n_hess += 1
        else:
            self.n_grad += 1
        return self.inner.evaluate(state, forces=forces, hessian=hessian)


def route_surrogate(
    router: UniversalTSRouter,
    *,
    hindered: bool = False,
    start: Coords | None = None,
    calculator: Any = None,
    **kwargs: Any,
) -> TSResult:
    """Route the surrogate from ``start`` (by default R)."""
    x = surrogate.reactant() if start is None else start
    calc = surrogate.CoreSurrogate(hindered=hindered) if calculator is None else calculator
    return router.route(surrogate.molecule(x), calc, **kwargs)


def reasons(result: TSResult) -> list[str]:
    """The escalation reasons."""
    return [e["reason"] for e in result.diagnostics["escalations"]]


def test_ac1_router_tier1_direct_prfo() -> None:
    """Un-hindered R+P: Tier 1, no escalation, converged, verified and matched."""
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(router, reactant=surrogate.reactant(), product=irc_product())
    diagnostics = result.diagnostics
    assert result.tier_used == "1" and result.method_used == "core_projection_prfo"
    assert diagnostics["stages"] == ["1"] and diagnostics["escalations"] == []
    assert result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True
    assert diagnostics["projection"]["relax_converged"] is True
    assert diagnostics["projection"]["core_rmsd"] < 0.01
    assert diagnostics["projection"]["core_rmsd_after_prfo"] is not None
    assert diagnostics["learned"] == "off" and diagnostics["energy_finite"] is True
    assert diagnostics["budget"] is None
    print(
        f"AC1 router tier={result.tier_used} escalations={len(diagnostics['escalations'])} "
        f"gate_norm={diagnostics['projection']['gate_norm']:.6f} "
        f"grad={result.n_grad_calls} hess={result.n_hess_calls}"
    )


def test_ac2_gate_escalates_to_tier2() -> None:
    """The hindered surrogate trips the gate and Tier 2 finds the TS from the projection."""
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=irc_product(True)
    )
    diagnostics = result.diagnostics
    gate_norm = diagnostics["projection"]["gate_norm"]
    assert gate_norm > 0.08
    print(f"AC2 precondition gate_norm={gate_norm:.6f}")
    first = diagnostics["escalations"][0]
    assert first["reason"] == "tier1_gate" and first["to"] == "2:projected"
    assert first["detail"] == {"gate_norm": gate_norm, "tier1_gate": 0.08}
    assert "2:projected" in diagnostics["stages"]
    assert result.tier_used == "2" and result.method_used == "subspace_2n"
    assert result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True
    assert diagnostics["probe"] == {"outcome": "ts_search_ran"}
    print(
        f"AC2 surrogate gate_norm={gate_norm:.6f} escalated=tier1_gate->2:projected "
        f"tier={result.tier_used} irc={result.irc_verified} "
        f"match={diagnostics['irc']['irc_reaction_match']}"
    )


def spy_lanczos(monkeypatch: pytest.MonkeyPatch) -> list[Coords]:
    """Record every Lanczos start."""
    seen: list[Coords] = []
    original = GeodesicLanczosRFO.optimize

    def spy(self: GeodesicLanczosRFO, objective: Objective, x0: Any) -> TSResult:
        seen.append(np.array(x0))
        return original(self, objective, x0)

    monkeypatch.setattr(GeodesicLanczosRFO, "optimize", spy)
    return seen


def failing_prober(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    """Make the prober spend one gradient call and raise ``error``."""

    def run(self: Subspace2NProber, objective: Objective, x0: Any, *a: Any, **k: Any) -> Any:
        objective.at(x0)
        raise error

    monkeypatch.setattr(Subspace2NProber, "run", run)


def test_f1_active_mismatch_skips_tier1(monkeypatch: pytest.MonkeyPatch) -> None:
    """A template with other actives is skipped; 1.5 runs; Tier 3 starts from ``molecule``."""
    template = make_template(
        "[#6:1]~[#6:2].[#6:3]~[#6:4]", ["C"] * 4, SURROGATE_CORE, bonds((0, 1), (2, 3))
    )
    failing_prober(monkeypatch, CoordinateError("patched"))
    for name in ("_guess", "_scan"):  # slice 23: the new stages fail, so this test keeps its stage
        monkeypatch.setattr(
            UniversalTSRouter,
            name,
            lambda self, outcome, run: setattr(outcome, "reason", "patched"),
        )
    starts = spy_lanczos(monkeypatch)
    router = UniversalTSRouter(
        cores=CoreTable([template], allow_synthetic=True),
        priors=surrogate_priors(),
        irc_mode="eigenvalues",
        lanczos_kwargs={"max_steps": 2},
    )
    start = surrogate.saddle_start() + 0.01
    result = route_surrogate(
        router, start=start, reactant=surrogate.reactant(), product=compact_product()
    )
    (record,) = result.diagnostics["tier1"]
    assert record["eligible"] is False and record["reason"] == "active_mismatch"
    assert result.diagnostics["stages"] == ["1.5", "guess", "scan", "3"]
    assert "projection" not in result.diagnostics
    assert len(starts) == 1
    np.testing.assert_allclose(starts[0], start)


def test_eligibility_order_and_reasons(monkeypatch: pytest.MonkeyPatch) -> None:
    """Candidates sort by fit then id; each is recorded; only the first eligible one runs."""

    def named(name: str, smarts: str, symbols: list[str], coords: Any) -> CoreTemplate3D:
        template = make_template(smarts, symbols, coords, bonds(*surrogate.SIDES))
        return template.model_copy(update={"template_id": name})

    square = "[#6:1]~[#6:2].[#6:3]~[#6:4]"
    oxygen = "[#8:1]~[#6:2].[#6:3]~[#6:4]"
    table = CoreTable(
        [
            named("nomatch_v1", oxygen, ["O", "C", "C", "C"], SURROGATE_CORE),
            named("wide_v1", square, ["C"] * 4, (3.0 * np.array(SURROGATE_CORE)).tolist()),
            named("b_v1", square, ["C"] * 4, SURROGATE_CORE),
            named("a_v1", square, ["C"] * 4, SURROGATE_CORE),
        ],
        allow_synthetic=True,
    )
    router = UniversalTSRouter(cores=table, irc=False)
    result = route_surrogate(router, active_primitives=SIDES)
    records = result.diagnostics["tier1"]
    assert [r["template_id"] for r in records] == ["a_v1", "b_v1", "wide_v1", "nomatch_v1"]
    assert [r["reason"] for r in records] == [None, None, "fit_rmsd", "no_match"]
    assert [r["eligible"] for r in records] == [True, True, False, False]
    assert result.diagnostics["projection"]["template_id"] == "a_v1"
    assert result.diagnostics["stages"] == ["1"]
    assert result.irc_verified is False
    assert result.diagnostics["irc"]["irc_reaction_match"] == "unchecked"

    monkeypatch.setattr(projection, "CORE_MAX_MATCHES", 2)
    truncated = route_surrogate(router, active_primitives=SIDES)
    assert truncated.diagnostics["tier1"][0]["reason"] == "truncated"


@pytest.mark.parametrize("error", [CoordinateError("patched L2"), ValueError("patched F3")])
def test_f3_error_after_calls_is_recorded(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    """A stage that raises after Tier 1 spent calls is recorded and the cascade goes on."""

    def run(self: Subspace2NProber, *args: Any, **kwargs: Any) -> Any:
        raise error

    monkeypatch.setattr(Subspace2NProber, "run", run)
    for name in ("_guess", "_scan"):  # slice 23: the new stages fail, so this test keeps its stage
        monkeypatch.setattr(
            UniversalTSRouter,
            name,
            lambda self, outcome, run: setattr(outcome, "reason", "patched"),
        )
    router = UniversalTSRouter(
        cores=surrogate_cores(), priors=no_priors(), lanczos_kwargs={"max_steps": 2}
    )
    result = route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=compact_product()
    )
    assert result.diagnostics["stages"] == ["1", "2:projected", "1.5", "guess", "scan", "3"]
    assert reasons(result) == [
        "tier1_gate",
        f"exception:{type(error).__name__}: {error}",
        "seed:no_prior",
        "patched",
        "patched",
        "not_converged",
    ]
    assert result.tier_used == "3" and not result.converged


def test_f3_calculator_error_in_projection() -> None:
    """A ``CalculatorError`` that the projection lets through is contained."""

    class FailsOnce:
        calls = 0

        def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
            self.calls += 1
            if self.calls == 1:
                raise CalculatorError("boom")
            return surrogate.CoreSurrogate().evaluate(state, forces=forces, hessian=hessian)

    router = UniversalTSRouter(cores=surrogate_cores(), lanczos_kwargs={"max_steps": 2})
    result = route_surrogate(router, calculator=FailsOnce(), active_primitives=SIDES)
    first = result.diagnostics["escalations"][0]
    assert first["reason"] == "exception:CalculatorError: boom"
    assert first["to"] == "2:direct"
    assert result.diagnostics["stages"] == ["1", "2:direct", "3"]
    assert result.diagnostics["projection"]["gate_norm"] is None


def test_f3_every_stage_fails_without_raising() -> None:
    """Four atoms on the three-atom LEPS surface: every stage fails; nothing raises."""
    x = np.array([[0, 0, 0], [0.74, 0, 0], [0, 1.5, 0], [0.74, 1.5, 0]], float)
    product = x[[0, 2, 1, 3]]
    molecule = Molecule(symbols=["H"] * 4, coordinates=x.tolist(), charge=0, spin_multiplicity=1)
    template = make_template(
        "[#1:1]~[#1:2].[#1:3]~[#1:4]",
        ["H"] * 4,
        (x - x.mean(axis=0)).tolist(),
        bonds((0, 1), (2, 3), (0, 2), (1, 3)),
    )
    router = UniversalTSRouter(
        cores=CoreTable([template], allow_synthetic=True), priors=no_priors()
    )
    result = router.route(molecule, LEPSCalculator(), reactant=x, product=product)
    assert result.diagnostics["stages"] == ["1", "1.5", "2:direct", "guess", "scan", "3"]
    assert len(result.diagnostics["escalations"]) == 6
    assert result.diagnostics["escalations"][0]["reason"].startswith("exception:Calculator")
    assert result.converged is False and result.irc_verified is False
    json.dumps(result.diagnostics, allow_nan=False)


def test_f3_every_stage_raising_returns_the_guess(monkeypatch: pytest.MonkeyPatch) -> None:
    """With no stage returning a result: the caller's molecule and a NaN energy."""
    failing_prober(monkeypatch, CoordinateError("patched"))

    def optimize(self: GeodesicLanczosRFO, objective: Objective, x0: Any) -> TSResult:
        raise ValueError("patched")

    monkeypatch.setattr(GeodesicLanczosRFO, "optimize", optimize)
    router = UniversalTSRouter(cores=CoreTable.empty())
    molecule = surrogate.molecule(surrogate.reactant())
    result = router.route(molecule, surrogate.CoreSurrogate(), active_primitives=SIDES)
    assert result.ts_molecule == molecule and np.isnan(result.energy_ha)
    assert result.converged is False and result.diagnostics["energy_finite"] is False
    assert (result.tier_used, result.method_used) == ("3", "lanczos_rfo")


def test_other_exceptions_propagate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Only ``TSOptError`` and ``ValueError`` are contained."""
    failing_prober(monkeypatch, RuntimeError("a bug"))
    router = UniversalTSRouter(cores=CoreTable.empty())
    with pytest.raises(RuntimeError, match="a bug"):
        route_surrogate(router, active_primitives=SIDES)


def test_f5_reaction_mismatch_escalates() -> None:
    """An IRC-verified saddle of another reaction is not a success."""
    # The diagonal exchange A-D + B-C: R with atoms B and D swapped.
    other = surrogate.reactant().reshape(-1, 3)[[0, 3, 2, 1, 4, 5]]
    router = UniversalTSRouter(cores=CoreTable.empty(), priors=no_priors(), irc_mode="eigenvalues")
    result = route_surrogate(
        router,
        start=surrogate.saddle_start(),
        reactant=surrogate.reactant(),
        product=other,
    )
    assert "irc_reaction_mismatch" in reasons(result)
    assert result.diagnostics["stages"][-1] == "3"
    assert result.irc_verified is True
    assert result.diagnostics["irc"]["irc_reaction_match"] is False
    assert reasons(result)[-1] == "irc_reaction_mismatch"


AB, CD, AC, BD, XY = (0, 1), (2, 3), (0, 2), (1, 3), (4, 5)


@pytest.mark.parametrize(
    ("forming", "breaking", "first", "second", "expected"),
    [
        (set(), {AB}, {AB, XY}, {XY}, True),
        ({AC}, {AB, CD}, {AB, CD}, {AC, BD}, False),
        ({AC}, {AB, CD}, {AB, CD}, {AC}, True),
        ({AC}, {AB}, {AB, XY}, {AC, XY}, True),
        ({AC}, {AB}, {AB}, {AC, XY}, False),
        ({AC, BD}, set(), {AC}, {AC, BD}, False),
        (set(), {AB}, {AB}, {AB}, False),
    ],
)
def test_f5_ends_match_table(
    forming: set[tuple[int, int]],
    breaking: set[tuple[int, int]],
    first: set[tuple[int, int]],
    second: set[tuple[int, int]],
    expected: bool,
) -> None:
    """R2: the match rule on edge sets, with the ends either way round."""
    assert _ends_match(forming, breaking, frozenset(first), frozenset(second)) is expected
    assert _ends_match(forming, breaking, frozenset(second), frozenset(first)) is expected


def moved(x: Coords, **atoms: tuple[float, float]) -> Coords:
    """Return ``x`` with atoms (named ``a<index>``) put at new in-plane positions."""
    positions = x.reshape(-1, 3).copy()
    for name, (px, py) in atoms.items():
        positions[int(name[1:])] = (px, py, 0.0)
    return positions.reshape(-1)


def route_with_ends(
    monkeypatch: pytest.MonkeyPatch, reactant: Coords, product: Coords, ends: tuple[Coords, Coords]
) -> TSResult:
    """Route from the saddle guess with an IRC patched to verify and reach ``ends``."""

    def verify(self: IRCVerifier, objective: Objective, x_ts: Any) -> IRCReport:
        def end(x: Coords) -> MinimizeResult:
            return MinimizeResult(
                converged=True,
                x=x,
                molecule=surrogate.molecule(x),
                energy_eh=-1.0,
                gradient_max=0.0,
                n_grad_calls=0,
                n_hess_calls=0,
                wall_time_sec=0.0,
                diagnostics={"stop_reason": "converged"},
            )

        return IRCReport(
            irc_verified=True,
            mode="frequencies",
            mode_check=True,
            n_below_cutoff=1,
            imaginary_freq_cm1=None,
            frequencies_cm1=None,
            eigenvalues=None,
            soft_imaginary_modes=(),
            forward=end(ends[0]),
            backward=end(ends[1]),
            distinct=True,
            rmsd_endpoints=1.0,
            rmsd_forward_ts=0.5,
            rmsd_backward_ts=0.5,
            both_below_ts=True,
            energy_ts_eh=0.0,
            masses_source="argument",
            n_grad_calls=0,
            n_hess_calls=0,
            error=None,
        )

    monkeypatch.setattr(IRCVerifier, "verify", verify)
    router = UniversalTSRouter(cores=CoreTable.empty(), priors=no_priors())
    return route_surrogate(
        router, start=surrogate.saddle_start(), reactant=reactant, product=product
    )


def changes(reactant: Coords, product: Coords) -> tuple[set[Any], set[Any]]:
    """The forming and breaking sets of a pair."""
    diff = diff_reactant_product(surrogate.SYMBOLS, reactant, product)
    return set(diff.forming), set(diff.breaking)


def test_f5_bond_breaking_only_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """R2: a diff with no forming bond can match."""
    reactant = surrogate.reactant()
    product = moved(reactant, a1=(4.0, -1.4))
    assert changes(reactant, product) == (set(), {AB})
    result = route_with_ends(monkeypatch, reactant, product, (reactant, product))
    assert result.converged and result.diagnostics["irc"]["irc_reaction_match"] is True
    assert "irc_reaction_mismatch" not in reasons(result)


def test_f5_precomplex_matches(monkeypatch: pytest.MonkeyPatch) -> None:
    """R2: a spectator bond at both IRC ends but not in the caller's R is ignored."""
    far = (-1.1, 6.0)
    reactant = moved(surrogate.reactant(), a5=far)
    product = moved(compact_product(), a5=far)
    assert (2, 5) not in covalent_graph(surrogate.SYMBOLS, reactant)
    ends = (surrogate.reactant(), compact_product())
    assert all((2, 5) in covalent_graph(surrogate.SYMBOLS, end) for end in ends)
    result = route_with_ends(monkeypatch, reactant, product, ends)
    assert result.converged and result.diagnostics["irc"]["irc_reaction_match"] is True
    assert "irc_reaction_mismatch" not in reasons(result)


def test_f5_larger_exchange_mismatches(monkeypatch: pytest.MonkeyPatch) -> None:
    """R2: IRC ends that change a bond outside the caller's diff are another reaction."""
    reactant = surrogate.reactant()
    product = moved(
        reactant,
        a0=(-0.7, -0.7),
        a1=(4.0, -1.4),
        a2=(-0.7, 0.7),
        a3=(4.0, 1.4),
        a4=(-1.1, -1.71),
        a5=(-1.1, 1.71),
    )
    assert changes(reactant, product) == ({AC}, {AB, CD})
    result = route_with_ends(monkeypatch, reactant, product, (reactant, compact_product()))
    assert reasons(result)[-1] == "irc_reaction_mismatch"
    assert result.diagnostics["irc"]["irc_reaction_match"] is False


def test_l1_collinear_h3() -> None:
    """Collinear H3: stage 2 fails or succeeds as measured; the result converges."""
    x = np.array([-0.80, 0, 0, 0, 0, 0, 1.20, 0, 0], float)
    result = UniversalTSRouter(cores=CoreTable.empty()).route(
        leps_state(x), LEPSCalculator(), active_primitives=H3_BONDS
    )
    assert result.converged and result.irc_verified
    print(f"L1 stages={result.diagnostics['stages']} reasons={reasons(result)}")


def test_counts_are_exact() -> None:
    """The proxy totals equal an outer counter, and the per-stage counts sum to them."""
    calculator = Counter(surrogate.CoreSurrogate(hindered=True))
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(
        router, calculator=calculator, reactant=surrogate.reactant(), product=irc_product(True)
    )
    assert (result.n_grad_calls, result.n_hess_calls) == (calculator.n_grad, calculator.n_hess)
    per_stage = result.diagnostics["per_stage"].values()
    assert sum(p["n_grad_calls"] for p in per_stage) == calculator.n_grad
    assert sum(p["n_hess_calls"] for p in per_stage) == calculator.n_hess


def test_budget_stops_after_the_first_stage() -> None:
    """``max_grad_calls=1`` lets the first stage run and no other."""
    router = UniversalTSRouter(cores=surrogate_cores(), max_grad_calls=1)
    result = route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=compact_product()
    )
    assert result.diagnostics["stages"] == ["1"]
    assert reasons(result) == ["tier1_gate", "budget"]
    assert [e["to"] for e in result.diagnostics["escalations"]] == [None, None]
    assert result.diagnostics["budget"] == {"max_grad_calls": 1, "spent": result.n_grad_calls}
    assert result.converged is False


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tier1_gate": 0.0},
        {"tier1_gate": float("nan")},
        {"irc_mode": "other"},
        {"max_grad_calls": 0},
        {"max_grad_calls": 1.5},
        {"max_grad_calls": True},
        {"prfo_kwargs": {"initial_mode": None}},
        {"prfo_kwargs": {"coords": None}},
        {"prober_kwargs": {"executor": "thread"}},
        {"prober_kwargs": {"mode": "rigid"}},
    ],
)
def test_constructor_validation(kwargs: dict[str, Any]) -> None:
    """Each bad setting raises."""
    with pytest.raises(ValueError):
        UniversalTSRouter(cores=CoreTable.empty(), **kwargs)


def test_defaults_load_the_shipped_tables() -> None:
    """``None`` loads the shipped tables; ``relaxed``/``serial`` may be named."""
    UniversalTSRouter(prober_kwargs={"mode": "relaxed", "executor": "serial"})


R = surrogate.reactant()
P = compact_product()
NAN = np.where(np.arange(18) == 0, np.nan, R)


def angle(*atoms: int) -> list[InternalPrimitive]:
    """One angle primitive."""
    return [InternalPrimitive(kind="angle", atoms=atoms, weight=1.0)]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"reactant": R},
        {"product": P},
        {"reactant": R[:-3], "product": P},
        {"reactant": R, "product": P.reshape(2, -1)},
        {"reactant": NAN, "product": P},
        {"reactant": R, "product": NAN},
        {"reactant": R, "product": P, "active_primitives": SIDES},
        {"active_primitives": bonds((0, 6))},
        {"active_primitives": bonds((0, 1), (1, 0))},
        # H4-A-C is collinear below.
        {"active_primitives": angle(4, 0, 2)},
        {"reactant": R, "product": R},
        {"delta_e_rxn_eh": 0.1},
        {"reactant": R, "product": P, "delta_e_rxn_eh": float("inf")},
    ],
)
def test_bad_input_raises_before_any_call(kwargs: dict[str, Any]) -> None:
    """Every bad input raises ``ValueError`` with no calculator call."""
    x = R.copy().reshape(-1, 3)
    x[4] = 2 * x[0] - x[2]
    calculator = Counter(surrogate.CoreSurrogate())
    router = UniversalTSRouter(cores=surrogate_cores())
    with pytest.raises(ValueError):
        router.route(surrogate.molecule(x), calculator, **kwargs)
    assert (calculator.n_grad, calculator.n_hess) == (0, 0)


def plain_only(value: Any) -> None:
    """Fail on anything but plain JSON types."""
    assert type(value) in (dict, list, str, int, float, bool, type(None)), repr(value)
    items: Sequence[Any] = []
    if isinstance(value, dict):
        items = [*value.keys(), *value.values()]
    elif isinstance(value, list):
        items = value
    for item in items:
        plain_only(item)


def test_diagnostics_are_json_plain_and_inputs_unchanged() -> None:
    """Diagnostics serialise, hold no numpy type, and no input is modified."""
    molecule = surrogate.molecule(surrogate.reactant())
    reactant = surrogate.reactant().reshape(-1, 3)
    product = np.array(irc_product(True))
    actives = list(SIDES)
    before = copy.deepcopy((molecule, reactant, product, actives))
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    calculator = surrogate.CoreSurrogate(hindered=True)
    results = [
        router.route(molecule, calculator, reactant=reactant, product=product),
        router.route(molecule, calculator, active_primitives=actives),
    ]
    for result in results:
        json.dumps(result.diagnostics, allow_nan=True)
        plain_only(result.diagnostics)
    assert molecule == before[0] and actives == before[3]
    np.testing.assert_array_equal(reactant, before[1])
    np.testing.assert_array_equal(product, before[2])
