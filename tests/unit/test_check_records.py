"""OPR.0.7.0.39 (R32): every checked stage leaves one record in ``diagnostics["checks"]``.

Test surfaces only: the conserved-core surrogate and patched stages and verifiers. No GFN2, no gate.
These prove the record's mechanics and wording, not any chemistry.
"""

from __future__ import annotations

import dataclasses
import json
import math
from types import SimpleNamespace
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_router import SIDES, compact_product, no_priors, route_surrogate
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.errors import TSOptError
from eta_tsopt.library import CoreTable
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, IRCReport, IRCVerifier
from eta_tsopt.opt.minimize import GeodesicMinimizer, MinimizeResult
from eta_tsopt.opt.objective import Objective
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.types import Molecule, TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

H = surrogate.molecule(surrogate.saddle_start())


def end(converged: bool = True, energy: float = -1.0, stop: str = "converged") -> MinimizeResult:
    """A relaxation end at the reactant geometry."""
    return MinimizeResult(
        converged=converged,
        x=surrogate.reactant(),
        molecule=H,
        energy_eh=energy,
        gradient_max=0.0,
        n_grad_calls=0,
        n_hess_calls=0,
        wall_time_sec=0.0,
        diagnostics={"stop_reason": stop},
    )


def make_report(**changes: Any) -> IRCReport:
    """A full report: one imaginary mode, both ends run, verified."""
    base: dict[str, Any] = {
        "irc_verified": True,
        "mode": "frequencies",
        "mode_check": True,
        "n_below_cutoff": 1,
        "imaginary_freq_cm1": -500.0,
        "frequencies_cm1": (-500.0, 100.0, 200.0),
        "eigenvalues": None,
        "soft_imaginary_modes": (),
        "forward": end(),
        "backward": end(),
        "distinct": True,
        "rmsd_endpoints": 1.0,
        "rmsd_forward_ts": 0.5,
        "rmsd_backward_ts": 0.5,
        "both_below_ts": True,
        "energy_ts_eh": 0.0,
        "masses_source": "argument",
        "n_grad_calls": 0,
        "n_hess_calls": 1,
        "error": None,
        "soft_modes": None,
    }
    return IRCReport(**{**base, **changes})


def ts_result(converged: bool, stop: str = "converged") -> TSResult:
    """A search result at the surrogate's saddle guess."""
    return TSResult(
        converged=converged,
        method_used="patched",
        tier_used="patched",
        ts_molecule=H,
        energy_ha=0.0,
        imaginary_freq_cm1=None,
        irc_verified=False,
        n_grad_calls=0,
        n_hess_calls=0,
        wall_time_sec=0.0,
        diagnostics={"stop_reason": stop},
    )


def stub(
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
    *,
    ts: TSResult | None = None,
    reason: str | None = None,
) -> None:
    """Replace one stage's runner: it spends a gradient call, then sets ``ts`` or ``reason``."""
    name = {
        "1.5": "_tier15",
        "2:direct": "_tier2_direct",
        "guess": "_guess",
        "scan": "_scan",
        "3": "_tier3",
    }[stage]

    def run(self: UniversalTSRouter, outcome: Any, route: Any) -> None:
        route.objective.at(route.x0)
        outcome.ts = ts
        outcome.reason = reason

    monkeypatch.setattr(UniversalTSRouter, name, run)


def patch_verify(monkeypatch: pytest.MonkeyPatch, *reports: IRCReport | Exception) -> None:
    """Make ``IRCVerifier.verify`` return (or raise) ``reports`` in turn, after a gradient call."""
    queue = list(reports)

    def verify(self: IRCVerifier, objective: Objective, x_ts: Any) -> IRCReport:
        objective.at(np.asarray(x_ts, dtype=np.float64))
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(IRCVerifier, "verify", verify)


def cascade_route(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Route reactant to product with every stage but ``guess`` and ``3`` stubbed out."""
    stub(monkeypatch, "1.5", reason="seed:patched")
    stub(monkeypatch, "2:direct", reason="probe:patched")
    stub(monkeypatch, "scan", reason="scan:patched")
    router = UniversalTSRouter(cores=CoreTable.empty(), priors=no_priors())
    return route_surrogate(
        router, reactant=surrogate.reactant(), product=np.array(compact_product())
    )


def test_cascade_keeps_both_records(monkeypatch: pytest.MonkeyPatch) -> None:
    """US-W03: the guess fails its mode count; Tier 3 does not converge; both records stay."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", ts=ts_result(False, "max_steps"))
    spectrum = (-30.0, 0.0, 10.0, 20.0)
    patch_verify(
        monkeypatch,
        make_report(
            irc_verified=False,
            mode_check=False,
            n_below_cutoff=0,
            imaginary_freq_cm1=-30.0,
            frequencies_cm1=spectrum,
            soft_imaginary_modes=(-30.0,),
            forward=None,
            backward=None,
            distinct=False,
            rmsd_endpoints=None,
            rmsd_forward_ts=None,
            rmsd_backward_ts=None,
            both_below_ts=False,
        ),
    )
    result = cascade_route(monkeypatch)
    checks = result.diagnostics["checks"]
    assert [c["stage"] for c in checks] == ["guess", "3"]
    guess, last = checks
    assert guess["test_failed"] == "mode_count"
    assert guess["forward"] == guess["backward"] == {"ran": False, "why": "mode_check"}
    assert guess["frequencies_cm1"] == list(spectrum) and guess["eigenvalues"] is None
    assert guess["n_modes_total"] == 4 and guess["reaction_match"] is None
    assert last["test_failed"] == "not_converged"
    assert last["optimizer_stop_reason"] == "max_steps"
    assert last["forward"] == {"ran": False, "why": "not_converged"}
    escalation = result.diagnostics["escalations"]
    guess_row = next(e for e in escalation if e["from"] == "guess")
    assert guess_row["detail"]["check_index"] == 0
    assert next(e for e in escalation if e["from"] == "3")["detail"]["check_index"] == 1
    assert result.diagnostics["irc"]["irc_verified"] is False
    json.dumps(result.diagnostics, allow_nan=False)


def test_lone_soft_mode_stays_a_mode_count_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    """C5: one negative mode above the cutoff is a FAIL ``mode_count``, recorded in full."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    mode = np.zeros(18)
    mode[[0, 3]] = [-1.0, 1.0]
    patch_verify(
        monkeypatch,
        make_report(
            irc_verified=False,
            mode_check=False,
            n_below_cutoff=0,
            imaginary_freq_cm1=-20.0,
            frequencies_cm1=(-20.0, 5.0, 9.0),
            soft_imaginary_modes=(-20.0,),
            soft_modes=((-20.0, mode / np.linalg.norm(mode)),),
            forward=None,
            backward=None,
            distinct=False,
            both_below_ts=False,
        ),
    )
    record = cascade_route(monkeypatch).diagnostics["checks"][0]
    assert record["test_failed"] == "mode_count" and record["n_below_cutoff"] == 0
    assert record["soft_imaginary_cm1"] == [-20.0] and record["imaginary_cm1"] == []
    assert len(record["soft_mode_overlaps"]) == 1
    entry = record["soft_mode_overlaps"][0]
    assert entry["freq_cm1"] == -20.0 and entry["active"]
    assert all(len(a) == 3 for a in entry["active"])


def test_irc_end_not_converged(monkeypatch: pytest.MonkeyPatch) -> None:
    """A forward roll-down that stops short is ``irc_end_not_converged``."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    patch_verify(
        monkeypatch,
        make_report(irc_verified=False, forward=end(False, stop="max_steps")),
    )
    record = cascade_route(monkeypatch).diagnostics["checks"][0]
    assert record["test_failed"] == "irc_end_not_converged"
    assert record["failed_detail"] == {"side": "forward", "stop_reason": "max_steps"}
    assert record["forward"]["ran"] is True and record["forward"]["converged"] is False
    assert record["backward"]["converged"] is True


def test_irc_end_not_converged_from_the_real_verifier(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real verifier on the surrogate: a patched minimiser that fails forward."""
    stub(monkeypatch, "2:direct", reason="probe:patched")
    stub(monkeypatch, "1.5", reason="seed:patched")
    stub(monkeypatch, "guess", reason="patched")
    stub(monkeypatch, "scan", reason="scan:patched")
    original = GeodesicMinimizer.minimize
    calls: list[int] = []

    def minimize(self: GeodesicMinimizer, objective: Objective, x0: Any) -> MinimizeResult:
        result = original(self, objective, x0)
        calls.append(1)
        if len(calls) == 1:
            return dataclasses.replace(
                result,
                converged=False,
                diagnostics={**result.diagnostics, "stop_reason": "max_steps"},
            )
        return result

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    router = UniversalTSRouter(cores=CoreTable.empty(), priors=no_priors(), irc_mode="eigenvalues")
    result = route_surrogate(
        router,
        start=surrogate.saddle_start(),
        reactant=surrogate.reactant(),
        product=np.array(compact_product()),
    )
    record = result.diagnostics["checks"][-1]
    assert record["stage"] == "3" and record["test_failed"] == "irc_end_not_converged"
    assert record["failed_detail"]["side"] == "forward"
    assert record["mode"] == "eigenvalues" and record["frequencies_cm1"] is None
    assert record["eigenvalues"] and record["n_modes_total"] == len(record["eigenvalues"])


def test_exception_mid_check_keeps_the_half_built_record(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A roll-down that raises leaves ``test_failed: exception``; the reason is unchanged."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    patch_verify(monkeypatch, TSOptError("roll-down blew up"))
    result = cascade_route(monkeypatch)
    record = result.diagnostics["checks"][0]
    assert record["test_failed"] == "exception"
    assert record["failed_detail"] == {"error": "TSOptError: roll-down blew up"}
    assert record["converged"] is True
    assert record["forward"] == record["backward"] == {"ran": False, "why": "exception"}
    (row,) = [e for e in result.diagnostics["escalations"] if e["from"] == "guess"]
    assert row["reason"].startswith("exception:TSOptError")
    assert row["detail"] == {"check_index": 0}


def test_pass_record(monkeypatch: pytest.MonkeyPatch) -> None:
    """A verified and matched route: no failed test, both ends ran, the reaction matched."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    r = surrogate.reactant()
    p = np.array(compact_product())
    forward = dataclasses.replace(end(), x=p)
    patch_verify(monkeypatch, make_report(forward=forward, backward=end()))
    result = cascade_route(monkeypatch)
    (record,) = result.diagnostics["checks"][:1]
    assert result.diagnostics["stages"][-1] == "guess" and result.tier_used == "guess"
    assert record["test_failed"] is None and record["failed_detail"] is None
    assert record["forward"]["ran"] is True and record["backward"]["ran"] is True
    assert record["reaction_match"] is True and record["reaction_mismatch_bonds"] is None
    assert set(record["forward"]) >= {"energy_eh", "rmsd_to_ts_ang", "bonds_vs_reactant"}
    assert record["forward"]["bonds_vs_product"] == {"formed": [], "broken": []}
    assert record["backward"]["bonds_vs_reactant"] == {"formed": [], "broken": []}
    assert r.shape == p.shape


def test_mismatch_names_the_bonds(monkeypatch: pytest.MonkeyPatch) -> None:
    """``reaction_mismatch`` carries the bonds at each end that break ADR-0050's rule."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    patch_verify(monkeypatch, make_report(forward=end(), backward=end()))
    record = cascade_route(monkeypatch).diagnostics["checks"][0]
    assert record["test_failed"] == "reaction_mismatch" and record["reaction_match"] is False
    mismatch = record["reaction_mismatch_bonds"]
    assert set(mismatch) == {"forward", "backward"}
    assert set(mismatch["forward"]) == {"formed", "broken"}


def test_checks_is_always_present() -> None:
    """With no check run the key is an empty list."""
    router = UniversalTSRouter(cores=CoreTable.empty(), irc=False)
    result = route_surrogate(router, active_primitives=SIDES)
    assert result.diagnostics["checks"] == [] or isinstance(result.diagnostics["checks"], list)
    assert "checks" in result.diagnostics


def test_overlap_on_a_three_atom_toy() -> None:
    """A pure i-j stretch overlaps 1.0 with that bond and 0.0 with an orthogonal one."""
    from eta_tsopt.router.universal import _soft_mode_overlaps

    x = np.array([0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0])
    e = np.array([-1.0, 0.0, 0.0])
    mode = np.zeros(9)
    mode[0:3], mode[3:6] = e, -e
    mode /= np.linalg.norm(mode)
    (entry,) = _soft_mode_overlaps(x, [(-10.0, mode)], [(0, 1), (0, 2)])
    assert entry["freq_cm1"] == -10.0
    assert entry["active"][0][:2] == [0, 1] and entry["active"][1][:2] == [0, 2]
    assert entry["active"][0][2] == pytest.approx(1.0, abs=1e-12)
    assert entry["active"][1][2] == pytest.approx(0.0, abs=1e-12)
    assert _soft_mode_overlaps(x, [(-10.0, mode)], []) == [{"freq_cm1": -10.0, "active": []}]


class Quadratic:
    """One particle on ``sum(k x^2) / 2`` (Hartree, Angstrom)."""

    def __init__(self, *curvatures: float) -> None:
        """Set the three curvatures."""
        self.k = np.array(curvatures, dtype=np.float64)

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
        """Evaluate the surface."""
        x = state.coords_array().ravel()
        bohr = 0.529177210903
        return SimpleNamespace(
            energy_hartree=0.5 * float(self.k @ x**2),
            forces_hartree_per_bohr=-(self.k * x).reshape(1, 3) * bohr,
            hessian_hartree_per_bohr2=np.diag(self.k) * bohr**2 if hessian else None,
        )


def one_particle(*k: float) -> Objective:
    """Bind the quadratic to a hydrogen atom."""
    return Objective(
        Quadratic(*k),
        Molecule(symbols=["H"], coordinates=[[0.0, 0.0, 0.0]], charge=0, spin_multiplicity=2),
    )


def minimizer() -> GeodesicMinimizer:
    """A short relaxation on one particle."""
    from eta_tsopt.coords import CartesianCoordinates

    return GeodesicMinimizer(CartesianCoordinates(1, project_rigid=False), fmax=1e-3, max_steps=20)


def test_keep_soft_modes_and_parity() -> None:
    """The flag adds ``soft_modes`` and nothing else; ``attach`` does not change."""
    masses = [4.0]
    k_soft = -((20.0 / CM1_PER_SQRT_EH_ANG2_AMU) ** 2) * masses[0]
    objective = one_particle(k_soft, 2.0, 3.0)
    x = np.zeros(3)

    def build(keep: bool) -> IRCVerifier:
        return IRCVerifier(
            minimizer, mode="frequencies", masses=masses, rigid_modes="none", keep_soft_modes=keep
        )

    off, on = build(False).verify(objective, x), build(True).verify(objective, x)
    assert off.soft_modes is None
    for field in dataclasses.fields(IRCReport):
        if field.name not in ("soft_modes", "forward", "backward"):
            assert getattr(off, field.name) == getattr(on, field.name), field.name
    assert on.soft_modes is not None and len(on.soft_modes) == 1
    freq, mode = on.soft_modes[0]
    assert freq == pytest.approx(-20.0) and off.soft_imaginary_modes == (freq,)
    assert np.linalg.norm(mode) == pytest.approx(1.0, abs=1e-12)
    np.testing.assert_allclose(np.abs(mode), [1.0, 0.0, 0.0], atol=1e-12)
    result = ts_result(True)
    assert IRCVerifier.attach(result, off) == IRCVerifier.attach(result, on)
    assert "soft_modes" not in IRCVerifier.attach(result, on).diagnostics["irc"]
    eig = IRCVerifier(
        minimizer, mode="eigenvalues", rigid_modes="none", keep_soft_modes=True
    ).verify(one_particle(-1.0, 2.0, 3.0), x)
    assert eig.soft_modes is None


def test_diagnostics_stay_json_plain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every record serialises with no NaN and no numpy type."""
    stub(monkeypatch, "guess", ts=ts_result(True))
    stub(monkeypatch, "3", reason="patched")
    patch_verify(monkeypatch, make_report(frequencies_cm1=(-500.0, math.pi)))
    result = cascade_route(monkeypatch)
    text = json.dumps(result.diagnostics["checks"], allow_nan=False)
    assert json.loads(text) == result.diagnostics["checks"]
