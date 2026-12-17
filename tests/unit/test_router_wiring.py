"""The route wiring (OPR.0.7.0.23): the ``guess`` and ``scan`` stages, on test surfaces only.

Every surface is the conserved-core surrogate or a synthetic three-atom quadratic. No test runs GFN2
or any gate: these prove the mechanics of the two stages, their start points, direction, first
followed mode, named limits and records. They prove no chemistry.
"""

from __future__ import annotations

import json
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from numpy.typing import NDArray
from test_router import (
    SIDES,
    compact_product,
    irc_product,
    no_priors,
    reasons,
    route_surrogate,
    spy_lanczos,
    surrogate_cores,
    surrogate_priors,
)
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.library import CoreTable, diff_reactant_product
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.probe.subspace_2n import _mode_to_cartesian
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.router.universal import ROUTE_PRFO_MAX_HESSIAN_REFRESHES
from eta_tsopt.scan import BracketedBisectionScanner
from eta_tsopt.types import EvalResult, Molecule
from eta_tsopt.units import BOHR_ANGSTROM

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

Coords = NDArray[np.float64]

GUESS_FIELDS = {"actives", "direction_raw", "direction_unit", "settings", "prfo"}
PRFO_FIELDS = {
    "stop_reason",
    "n_steps",
    "n_hessian_refreshes",
    "n_negative_eigenvalues",
    "followed_eigenvalue",
    "mode_overlap",
}
SCAN_FIELDS = {
    "actives",
    "direction_raw",
    "direction_unit",
    "settings",
    "converged",
    "stop_reason",
    "n_records",
    "bracket",
    "best_displacement",
    "best_energy_eh",
    "q0_active_values",
    "bystander_pair",
    "error",
    "relax_stop_reason",
    "prfo",
}
# The ridge of the surrogate is 1.4 along the unit direction; the default 0.85 stops short of it.
SCAN_KWARGS = {"max_total_disp": 2.0}


def fail(name: str) -> Any:
    """A stage runner that fails without a calculator call."""
    return lambda self, outcome, run: setattr(outcome, "reason", "patched")


def fail_stages(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    """Make the named stage runners (``_guess``, ``_tier15``, ...) fail."""
    for name in names:
        monkeypatch.setattr(UniversalTSRouter, name, fail(name))


EARLIER = ("_tier15", "_tier2_direct")


def surrogate_router(**kwargs: Any) -> UniversalTSRouter:
    """A router with no cores and no priors, so that ``guess`` and ``scan`` come first."""
    return UniversalTSRouter(
        cores=CoreTable.empty(),
        priors=no_priors(),
        irc_mode="eigenvalues",
        lanczos_kwargs={"max_steps": 2},
        **kwargs,
    )


def spy_prfo(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Record the keywords of every ``GeodesicPRFOOptimizer`` built."""
    calls: list[dict[str, Any]] = []
    original = GeodesicPRFOOptimizer.__init__

    def init(self: GeodesicPRFOOptimizer, coords: Any, **kwargs: Any) -> None:
        calls.append(dict(kwargs))
        original(self, coords, **kwargs)

    monkeypatch.setattr(GeodesicPRFOOptimizer, "__init__", init)
    return calls


def route_guess(router: UniversalTSRouter, offset: float = 0.01, **kwargs: Any) -> Any:
    """Route the surrogate from a guess ``offset`` off its saddle, with its R and P."""
    return route_surrogate(
        router,
        start=surrogate.saddle_start() + offset,
        reactant=surrogate.reactant(),
        product=compact_product(),
        **kwargs,
    )


def test_stage_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """With R and P the new stages sit after ``2:direct`` and before ``3``; else they never run."""
    fail_stages(monkeypatch, *EARLIER, "_guess", "_scan")
    result = route_guess(surrogate_router())
    assert result.diagnostics["stages"] == ["1.5", "2:direct", "guess", "scan", "3"]
    assert reasons(result) == ["patched", "patched", "patched", "patched", "not_converged"]

    with_actives = route_surrogate(
        surrogate_router(), start=surrogate.saddle_start() + 0.01, active_primitives=SIDES
    )
    assert with_actives.diagnostics["stages"] == ["2:direct", "3"]
    alone = route_surrogate(surrogate_router(), start=surrogate.saddle_start() + 0.01)
    assert alone.diagnostics["stages"] == ["3"]


def test_guess_stage_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """A guess near the saddle, with R and P and no cores or priors, is found by ``guess``."""
    fail_stages(monkeypatch, *EARLIER)
    result = route_guess(surrogate_router())
    diagnostics = result.diagnostics
    assert diagnostics["stages"] == ["1.5", "2:direct", "guess"]
    assert result.tier_used == "guess" and result.method_used == "guess_prfo"
    assert result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True
    record = diagnostics["guess"]
    assert set(record) == GUESS_FIELDS and set(record["prfo"]) == PRFO_FIELDS
    assert [a["action"] for a in record["actives"]] == [
        "forming",
        "forming",
        "breaking",
        "breaking",
    ]
    assert record["settings"]["initial_mode"] == "reaction_direction"
    assert record["settings"]["max_hessian_refreshes"] == 33
    assert record["prfo"]["stop_reason"] == "converged"
    assert "scan" not in diagnostics
    json.dumps(diagnostics, allow_nan=False)


def test_scan_stage_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    """With ``guess`` failed, the scan from R brackets and P-RFO from the bracket converges."""
    fail_stages(monkeypatch, *EARLIER, "_guess")
    result = route_guess(surrogate_router(scanner_kwargs=SCAN_KWARGS))
    diagnostics = result.diagnostics
    assert diagnostics["stages"] == ["1.5", "2:direct", "guess", "scan"]
    assert result.tier_used == "scan" and result.method_used == "scan_prfo"
    assert result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True
    record = diagnostics["scan"]
    assert set(record) == SCAN_FIELDS and set(record["prfo"]) == PRFO_FIELDS
    assert record["converged"] is True and record["stop_reason"] == "converged"
    assert record["settings"]["initial_step_resolved"] >= 0.1  # max(0.1, 2 x step cutoff)
    # Slice 41 (ADR-0072): the rule's inputs are recorded; the C-C-sized surrogate is lighter than
    # the anchor, so it keeps today's step and the record still names m_w and K_INIT.
    assert record["settings"]["k_init_ang_da"] == 5.8
    assert record["settings"]["m_w_da"] is not None and record["settings"]["m_w_da"] > 0.0
    assert record["settings"]["max_total_disp"] == 2.0
    assert record["n_records"] >= 3
    low, high = record["bracket"]
    assert low < record["best_displacement"] < high
    assert record["q0_active_values"] == pytest.approx([2.8, 2.8, 1.4, 1.4], abs=1e-6)
    json.dumps(diagnostics, allow_nan=False)


def test_scan_no_bracket_escalates(monkeypatch: pytest.MonkeyPatch) -> None:
    """A scan that cannot bracket records ``scan:<stop_reason>`` and the cascade goes to ``3``."""
    fail_stages(monkeypatch, *EARLIER, "_guess")
    result = route_guess(surrogate_router(scanner_kwargs={"max_points": 2}))
    stop = result.diagnostics["scan"]["stop_reason"]
    assert result.diagnostics["scan"]["converged"] is False and stop != "converged"
    assert result.diagnostics["stages"] == ["1.5", "2:direct", "guess", "scan", "3"]
    assert reasons(result)[3] == f"scan:{stop}"
    assert "prfo" not in result.diagnostics["scan"]


def test_scan_record_carries_relax_stop_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    """A scan stopped ``relaxation_failed`` records the scanner's ``relax_stop_reason``."""
    fail_stages(monkeypatch, *EARLIER, "_guess")
    scans: list[Any] = []
    original = BracketedBisectionScanner.scan

    def spy(self: BracketedBisectionScanner, *args: Any, **kwargs: Any) -> Any:
        scans.append(original(self, *args, **kwargs))
        return scans[-1]

    monkeypatch.setattr(BracketedBisectionScanner, "scan", spy)
    result = route_guess(surrogate_router(scanner_kwargs={**SCAN_KWARGS, "max_relax_steps": 1}))
    record = result.diagnostics["scan"]
    assert record["stop_reason"] == "relaxation_failed"
    assert len(scans) == 1
    assert record["relax_stop_reason"] == scans[0].diagnostics["relax_stop_reason"]
    assert record["relax_stop_reason"] is not None


def test_direction_and_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each new stage follows the reaction mode and passes the named refresh limit."""
    fail_stages(monkeypatch, *EARLIER)
    calls = spy_prfo(monkeypatch)
    start = surrogate.saddle_start() + 0.01
    # max_steps=1 ends each search at once, so both stages run.
    router = surrogate_router(
        scanner_kwargs=SCAN_KWARGS, prfo_kwargs={"max_steps": 1, "trust_radius": 0.01}
    )
    result = route_guess(router)
    assert result.diagnostics["stages"] == ["1.5", "2:direct", "guess", "scan", "3"]

    r, p = surrogate.reactant().reshape(-1, 3), compact_product().reshape(-1, 3)
    diff = diff_reactant_product(surrogate.SYMBOLS, r.reshape(-1), p.reshape(-1))
    actives = tuple(b.primitive for b in diff.bonds)
    expected_raw = [
        float(np.linalg.norm(p[a.atoms[0]] - p[a.atoms[1]]))
        - float(np.linalg.norm(r[a.atoms[0]] - r[a.atoms[1]]))
        for a in actives
    ]
    unit = np.array(expected_raw) / np.linalg.norm(expected_raw)
    for stage in ("guess", "scan"):
        record = result.diagnostics[stage]
        assert record["direction_raw"] == pytest.approx(expected_raw)
        assert record["direction_unit"] == pytest.approx(list(unit))
    signs = [np.sign(v) for v in expected_raw]
    assert signs == [-1, -1, 1, 1] and [a.action for a in diff.bonds] == [
        "forming",
        "forming",
        "breaking",
        "breaking",
    ]

    guess_call, scan_call = calls[0], calls[1]
    scan = result.diagnostics["scan"]
    assert len(calls) == 2
    np.testing.assert_allclose(
        guess_call["initial_mode"],
        _mode_to_cartesian(surrogate.SYMBOLS, actives, start, unit),
    )
    assert scan["converged"] is True
    assert scan_call["initial_mode"].shape == (3 * len(surrogate.SYMBOLS),)
    for call in (guess_call, scan_call):
        assert call["max_hessian_refreshes"] == 33
        assert call["max_steps"] == 1


def test_scan_mode_is_taken_at_the_bracket(monkeypatch: pytest.MonkeyPatch) -> None:
    """The scan stage's P-RFO starts from the scan's best point, with the mode there."""
    fail_stages(monkeypatch, *EARLIER, "_guess")
    starts: list[Any] = []
    original = GeodesicPRFOOptimizer.optimize

    def optimize(self: GeodesicPRFOOptimizer, objective: Any, x0: Any) -> Any:
        starts.append(np.array(x0, dtype=float))
        return original(self, objective, x0)

    monkeypatch.setattr(GeodesicPRFOOptimizer, "optimize", optimize)
    calls = spy_prfo(monkeypatch)
    result = route_guess(surrogate_router(scanner_kwargs=SCAN_KWARGS))
    assert result.diagnostics["stages"][-1] == "scan"
    (start,) = starts
    diff = diff_reactant_product(
        surrogate.SYMBOLS, surrogate.reactant(), compact_product().reshape(-1)
    )
    actives = tuple(b.primitive for b in diff.bonds)
    unit = np.array(result.diagnostics["scan"]["direction_unit"])
    np.testing.assert_allclose(
        calls[0]["initial_mode"], _mode_to_cartesian(surrogate.SYMBOLS, actives, start, unit)
    )
    # The scan began at R, not at the caller's guess.
    assert np.linalg.norm(start - (surrogate.saddle_start() + 0.01)) > 0.05


def three_atom_start() -> tuple[Coords, Coords, Coords]:
    """The guess, R and P of the two-negative-curvature surface (C-C-C)."""
    half = 1.7

    def at(r01: float, r12: float) -> Coords:
        x = (r01**2 - r12**2) / (4.0 * half)
        y = float(np.sqrt(r01**2 - (x + half) ** 2))
        return np.array([[-half, 0, 0], [x, y, 0], [half, 0, 0]], dtype=np.float64).reshape(-1)

    return at(2.07, 2.03), at(1.55, 2.6), at(2.6, 1.55)


class TwoNegatives:
    """``E = (-A s^2 - B t^2 + K u^2) / 2`` over the bonds 0-1 and 1-2 and the span 0-2.

    ``s`` is the difference and ``t`` the sum of the two bond changes from 2.05 Angstrom over
    sqrt(2), ``u`` the span's change from 3.4. The reaction (0-1 breaks, 1-2 forms) runs along
    ``s``, whose curvature -A is the higher of the two negative ones.
    """

    A, B, K, R0, R02 = 0.1, 0.5, 1.0, 2.05, 3.4

    def energy_gradient(self, x: Coords) -> tuple[float, Coords]:
        """Return the energy and the gradient, Eh and Eh/Angstrom."""
        pos = x.reshape(-1, 3)
        pairs = ((0, 1), (1, 2), (0, 2))
        d = [pos[i] - pos[j] for i, j in pairs]
        r = [float(np.linalg.norm(v)) for v in d]
        a1, a2, a3 = r[0] - self.R0, r[1] - self.R0, r[2] - self.R02
        s, t = (a1 - a2) / np.sqrt(2), (a1 + a2) / np.sqrt(2)
        energy = 0.5 * (-self.A * s**2 - self.B * t**2 + self.K * a3**2)
        slopes = [
            (-self.A * s - self.B * t) / np.sqrt(2),
            (self.A * s - self.B * t) / np.sqrt(2),
            self.K * a3,
        ]
        gradient = np.zeros_like(pos)
        for (i, j), vector, length, slope in zip(pairs, d, r, slopes, strict=True):
            gradient[i] += slope * vector / length
            gradient[j] -= slope * vector / length
        return float(energy), gradient

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Return the energy and forces and, on request, a central-difference Hessian."""
        x = np.asarray(state.coords_array(), dtype=np.float64).reshape(-1)
        energy, gradient = self.energy_gradient(x)
        extra: dict[str, Any] = {}
        if hessian:
            step = 1e-4
            columns = [
                (self.energy_gradient(x + h)[1] - self.energy_gradient(x - h)[1]).reshape(-1)
                / (2 * step)
                for h in step * np.eye(x.size)
            ]
            matrix = np.array(columns)
            extra = {
                "hessian_hartree_per_bohr2": 0.5 * (matrix + matrix.T) * BOHR_ANGSTROM**2,
                "hessian_method": "finite_difference",
                "hessian_max_asymmetry": 0.0,
            }
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM if forces else None,
            **extra,
        )


def test_mode_picks_reaction_not_lowest(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reaction lies along the higher negative curvature: that mode is followed first."""
    fail_stages(monkeypatch, *EARLIER, "_scan", "_tier3")
    guess, reactant, product = three_atom_start()
    molecule = Molecule(
        symbols=["C", "C", "C"],
        coordinates=guess.reshape(-1, 3).tolist(),
        charge=0,
        spin_multiplicity=1,
    )
    router = UniversalTSRouter(
        cores=CoreTable.empty(),
        priors=no_priors(),
        irc=False,
        prfo_kwargs={"max_steps": 1, "trust_radius": 0.01},
    )
    result = router.route(molecule, TwoNegatives(), reactant=reactant, product=product)
    record = result.diagnostics["guess"]
    assert record["direction_unit"] == pytest.approx([-1 / np.sqrt(2), 1 / np.sqrt(2)], abs=1e-9)
    followed = record["prfo"]["followed_eigenvalue"][0]

    # Without the reaction mode, the same search follows the lowest eigenvalue (test_prfo.py).
    lowest = GeodesicPRFOOptimizer(GeodesicInternals(["C", "C", "C"]), max_steps=1).optimize(
        Objective(TwoNegatives(), molecule), guess
    )
    default = lowest.diagnostics["followed_eigenvalue"][0]
    assert followed > default + 0.05
    assert record["prfo"]["mode_overlap"][0] > 0.9


def test_refresh_limit_constant(monkeypatch: pytest.MonkeyPatch) -> None:
    """33 is floor(100 / 3); the caller's ``prfo_kwargs`` apply on top, to the new stages."""
    assert ROUTE_PRFO_MAX_HESSIAN_REFRESHES == 33 == 100 // 3
    fail_stages(monkeypatch, *EARLIER)
    calls = spy_prfo(monkeypatch)
    route_guess(surrogate_router(prfo_kwargs={"max_hessian_refreshes": 5}))
    assert [c["max_hessian_refreshes"] for c in calls] == [5]
    calls.clear()
    route_guess(surrogate_router())
    assert [c["max_hessian_refreshes"] for c in calls] == [33]


def test_earlier_stages_pass_no_new_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stages ``1`` and ``2:direct`` build their P-RFO with neither new keyword."""
    calls = spy_prfo(monkeypatch)
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(router, reactant=surrogate.reactant(), product=irc_product())
    assert result.diagnostics["stages"] == ["1"]
    assert calls and all(
        "max_hessian_refreshes" not in c and "initial_mode" not in c for c in calls
    )
    calls.clear()
    router = UniversalTSRouter(cores=CoreTable.empty(), irc_mode="eigenvalues")
    result = route_surrogate(router, start=surrogate.saddle_start(), active_primitives=SIDES)
    assert result.diagnostics["stages"] == ["2:direct"]
    assert calls and all("max_hessian_refreshes" not in c for c in calls)


def test_scanner_kwargs_validated() -> None:
    """A bad scanner setting raises ``ValueError`` in the constructor, before any route."""
    with pytest.raises(ValueError, match="contraction"):
        UniversalTSRouter(scanner_kwargs={"contraction": 0.9})
    with pytest.raises(ValueError, match="max_points"):
        UniversalTSRouter(scanner_kwargs={"max_points": 1})
    assert isinstance(
        UniversalTSRouter(scanner_kwargs={"max_points": 5})._scanner, (BracketedBisectionScanner)
    )


def test_budget_reaches_new_stages(monkeypatch: pytest.MonkeyPatch) -> None:
    """A budget spent before ``guess`` blocks it with the existing ``budget`` record."""
    fail_stages(monkeypatch, "_tier15")

    def spend(self: UniversalTSRouter, outcome: Any, run: Any) -> None:
        run.objective.at(run.x0)
        outcome.reason = "patched"

    monkeypatch.setattr(UniversalTSRouter, "_tier2_direct", spend)
    result = route_guess(surrogate_router(max_grad_calls=1))
    assert result.diagnostics["stages"] == ["1.5", "2:direct"]
    assert result.diagnostics["budget"]["max_grad_calls"] == 1
    assert reasons(result)[-1] == "budget"
    assert "guess" not in result.diagnostics and "scan" not in result.diagnostics


def test_diagnostics_json_plain(monkeypatch: pytest.MonkeyPatch) -> None:
    """A route through both new stages, with a scan wall (NaN energy), holds no NaN."""
    fail_stages(monkeypatch, *EARLIER)
    router = surrogate_router(
        scanner_kwargs={"initial_step": 1.0, "max_total_disp": 3.0},
        prfo_kwargs={"max_steps": 1, "trust_radius": 0.01},
    )
    seen: list[Any] = []
    original = BracketedBisectionScanner.scan

    def scan(self: BracketedBisectionScanner, *args: Any, **kwargs: Any) -> Any:
        seen.append(original(self, *args, **kwargs))
        return seen[-1]

    monkeypatch.setattr(BracketedBisectionScanner, "scan", scan)
    result = route_guess(router)
    assert result.diagnostics["stages"][-3:] == ["guess", "scan", "3"]
    (scanned,) = seen
    assert any(np.isnan(r.energy_eh) for r in scanned.records)  # a wall record
    scan = result.diagnostics["scan"]
    assert scan["n_records"] >= 2
    json.dumps(result.diagnostics, allow_nan=False)


def test_earlier_success_unchanged() -> None:
    """Routes that succeeded before this slice return the same stages and no new diagnostics."""
    cases = [
        (
            UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues"),
            {"reactant": surrogate.reactant(), "product": irc_product()},
            None,
            ["1"],
            "1",
        ),
        (
            UniversalTSRouter(
                cores=CoreTable.empty(), priors=surrogate_priors(), irc_mode="eigenvalues"
            ),
            {"reactant": surrogate.reactant(), "product": compact_product()},
            None,
            ["1.5"],
            "1.5",
        ),
        (
            UniversalTSRouter(cores=CoreTable.empty(), irc_mode="eigenvalues"),
            {"active_primitives": SIDES},
            surrogate.saddle_start(),
            ["2:direct"],
            "2",
        ),
    ]
    for router, kwargs, start, stages, tier in cases:
        result = route_surrogate(router, start=start, **kwargs)
        assert result.diagnostics["stages"] == stages
        assert result.diagnostics["escalations"] == []
        assert result.tier_used == tier
        assert "guess" not in result.diagnostics and "scan" not in result.diagnostics


def test_lanczos_spy_still_reached(monkeypatch: pytest.MonkeyPatch) -> None:
    """With the new stages failed, ``3`` still starts from the caller's molecule."""
    fail_stages(monkeypatch, *EARLIER, "_guess", "_scan")
    starts = spy_lanczos(monkeypatch)
    start = surrogate.saddle_start() + 0.01
    route_guess(surrogate_router())
    assert len(starts) == 1
    np.testing.assert_allclose(starts[0], start)


def test_scan_record_carries_the_default_step_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    """Slice 45 (ADR-0074): a router with no ``max_relax_steps`` records the 500 default."""
    fail_stages(monkeypatch, *EARLIER, "_guess")
    kwargs = {k: v for k, v in SCAN_KWARGS.items() if k != "max_relax_steps"}
    result = route_guess(surrogate_router(scanner_kwargs=kwargs))
    assert result.diagnostics["scan"]["settings"]["max_relax_steps"] == 500
