"""OPR.0.7.0.42 (R32 F4, F5): Tier 3 starts from the best point the route has reached.

Test surfaces only: the conserved-core surrogate and patched stages and verifiers. No GFN2. These
prove the rule and its record, not whether the new start helps (that is slice 46, after slice 45).
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_check_records import end, ts_result
from test_router import SIDES, Counter, compact_product, no_priors, route_surrogate  # noqa: F401
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.library import CoreTable
from eta_tsopt.opt.irc import IRCReport, IRCVerifier
from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.router.universal import _Candidates
from eta_tsopt.traj import XYZTrajectoryRecorder, scoped
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

# (step, fmax, n_neg, accepted): one frame of a stream
Frame = tuple[int, float, int | None, bool]


def point(tag: float) -> Any:
    """A geometry that is distinct per ``tag`` and identifies the frame."""
    return surrogate.reactant() + 0.001 * tag


def emit(route: Any, stage: str, stream: str, frames: Sequence[Frame], base: float) -> None:
    """Write ``frames`` the way a stage's optimizer does, through the route's recorder."""
    recorder = scoped(route.recorder, stage.replace(":", "_"))
    assert recorder is not None
    for step, fmax, n_neg, accepted in frames:
        recorder.frame(
            stream,
            point(base + step),
            step=step,
            energy_eh=-1.0 - 0.01 * step,
            fmax_eh_per_ang=fmax,
            n_neg=n_neg,
            accepted=accepted,
        )


def stub(
    monkeypatch: pytest.MonkeyPatch,
    stage: str,
    *,
    frames: Sequence[Frame] = (),
    stream: str = "prfo",
    base: float = 0.0,
    ts: TSResult | None = None,
    reason: str | None = None,
) -> None:
    """Replace one stage's runner: it frames ``frames``, spends a call, sets ``ts``/``reason``."""
    name = {
        "1.5": "_tier15",
        "2:direct": "_tier2_direct",
        "guess": "_guess",
        "scan": "_scan",
    }[stage]

    def run(self: UniversalTSRouter, outcome: Any, route: Any) -> None:
        emit(route, stage, stream, frames, base)
        route.objective.at(route.x0)
        outcome.ts = ts
        outcome.reason = reason

    monkeypatch.setattr(UniversalTSRouter, name, run)


def verify_with(monkeypatch: pytest.MonkeyPatch, **changes: Any) -> None:
    """Every check's verifier returns the same report, with ``changes``."""
    from test_check_records import make_report

    report: IRCReport = make_report(**changes)

    def verify(self: IRCVerifier, objective: Objective, x_ts: Any) -> IRCReport:
        objective.at(np.asarray(x_ts, dtype=np.float64))
        return report

    monkeypatch.setattr(IRCVerifier, "verify", verify)


def spy_start(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Record Tier 3's start; the search returns unconverged at once."""
    seen: list[Any] = []

    def optimize(self: GeodesicLanczosRFO, objective: Objective, x0: Any) -> TSResult:
        seen.append(np.array(x0))
        objective.at(np.asarray(x0, dtype=np.float64))
        return ts_result(False, "max_steps")

    monkeypatch.setattr(GeodesicLanczosRFO, "optimize", optimize)
    return seen


def run_route(*, recorder: Any = None) -> TSResult:
    """Route reactant to product through the stubbed ``1.5``, ``2:direct``; real ``3``."""
    router = UniversalTSRouter(cores=CoreTable.empty(), priors=no_priors(), recorder=recorder)
    return route_surrogate(
        router, reactant=surrogate.reactant(), product=np.array(compact_product())
    )


def quiet_stages(monkeypatch: pytest.MonkeyPatch) -> None:
    """``1.5`` and ``2:direct`` stop at once and leave no frame."""
    stub(monkeypatch, "1.5", reason="seed:patched")
    stub(monkeypatch, "2:direct", reason="probe:patched")


def cascade(
    monkeypatch: pytest.MonkeyPatch, *, guess: Sequence[Frame], scan: Sequence[Frame]
) -> Any:
    """``guess`` converges and fails ``mode_count``; ``scan`` does not converge (no refusal)."""
    quiet_stages(monkeypatch)
    stub(monkeypatch, "guess", frames=guess, base=100.0, ts=ts_result(True))
    stub(monkeypatch, "scan", frames=scan, base=200.0, ts=ts_result(False, "max_steps"))
    verify_with(monkeypatch, irc_verified=False, mode_check=False)
    return spy_start(monkeypatch)


GUESS: list[Frame] = [(0, 0.30, 1, True), (1, 0.01, 1, True), (2, 0.20, 1, True)]
SCAN: list[Frame] = [(0, 0.40, 1, True), (1, 0.05, 1, True), (2, 0.07, 1, True)]


def test_the_pick_after_a_refused_stage(monkeypatch: pytest.MonkeyPatch) -> None:
    """Guess is refused ``mode_count``; Tier 3 starts at the scan frame of smallest fmax."""
    seen = cascade(monkeypatch, guess=GUESS, scan=SCAN)
    result = run_route()
    start = result.diagnostics["tier3_start"]
    assert len(seen) == 1 and np.array_equal(seen[0], point(201.0))
    assert start["source_stage"] == "scan" and start["stream"] == "scan.prfo"
    assert start["step"] == 1 and start["fmax_eh_per_ang"] == 0.05 and start["n_neg"] == 1
    assert start["excluded_stages"] == ["guess"]
    assert start["n_candidates"] == 6 and start["n_excluded"] == 3
    assert start["runner_up"] == {
        "source_stage": "scan",
        "stream": "scan.prfo",
        "step": 2,
        "fmax_eh_per_ang": 0.07,
        "energy_eh": -1.02,
        "n_neg": 1,
    }
    assert result.diagnostics["checks"][0]["test_failed"] == "mode_count"
    json.dumps(result.diagnostics["tier3_start"])


def test_the_exclusion_is_by_stage_not_by_radius(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused-stage frame with the smallest fmax of all is not picked, however near."""
    seen = cascade(monkeypatch, guess=[(0, 1e-9, 1, True)], scan=[(0, 0.5, 1, True)])
    start = run_route().diagnostics["tier3_start"]
    assert start["source_stage"] == "scan" and np.array_equal(seen[0], point(200.0))
    assert start["excluded_stages"] == ["guess"] and start["runner_up"] is None


@pytest.mark.parametrize("test_failed", ["not_distinct", "not_below_ts"])
def test_every_named_refusal_excludes(monkeypatch: pytest.MonkeyPatch, test_failed: str) -> None:
    """``not_distinct`` and ``not_below_ts`` refuse a stage as ``mode_count`` does."""
    seen = cascade(monkeypatch, guess=[(0, 1e-9, 1, True)], scan=[(0, 0.5, 1, True)])
    changes: dict[str, bool] = (
        {"distinct": False} if test_failed == "not_distinct" else {"both_below_ts": False}
    )
    changes["irc_verified"] = False
    verify_with(monkeypatch, **changes)
    start = run_route().diagnostics["tier3_start"]
    assert start["excluded_stages"] == ["guess"] and np.array_equal(seen[0], point(200.0))


def test_a_stage_not_refused_keeps_its_candidates(monkeypatch: pytest.MonkeyPatch) -> None:
    """``not_converged`` is no refusal: the stage's best frame is the start."""
    seen = cascade(monkeypatch, guess=GUESS, scan=SCAN)
    stub(monkeypatch, "guess", frames=GUESS, base=100.0, ts=ts_result(False, "max_steps"))
    start = run_route().diagnostics["tier3_start"]
    assert start["source_stage"] == "guess" and start["step"] == 1
    assert start["excluded_stages"] == [] and start["n_excluded"] == 0
    assert np.array_equal(seen[0], point(101.0))


def test_no_candidate_starts_at_x0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Frames that are rejected or have n_neg != 1 are not candidates: the start is x0."""
    bad: list[Frame] = [
        (0, 0.01, 0, True),
        (1, 0.01, 2, True),
        (2, 0.01, 1, False),
        (3, 0.01, None, True),
    ]
    seen = cascade(monkeypatch, guess=bad, scan=bad)
    start = run_route().diagnostics["tier3_start"]
    assert start["source_stage"] == "x0" and start["runner_up"] is None
    assert start["n_candidates"] == 0 and start["n_excluded"] == 0
    assert np.array_equal(seen[0], surrogate.reactant())
    assert set(start) == {
        "source_stage",
        "n_candidates",
        "n_excluded",
        "excluded_stages",
        "runner_up",
    }


def test_the_tie_goes_to_the_earlier_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two equal fmax frames: the one that arrived first."""
    seen = cascade(
        monkeypatch,
        guess=[(0, 0.5, 1, True)],
        scan=[(0, 0.1, 1, True), (1, 0.1, 1, True)],
    )
    start = run_route().diagnostics["tier3_start"]
    assert start["step"] == 0 and np.array_equal(seen[0], point(200.0))
    assert start["runner_up"]["step"] == 1


def test_lanczos_frames_of_a_stage_count(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ``.prfo`` stream and ``3.lanczos`` are sources; a ``.relax`` stream is not."""
    candidates = _Candidates()
    scalars: dict[str, Any] = {"step": 0, "fmax_eh_per_ang": 0.1, "n_neg": 1, "accepted": True}
    x = surrogate.reactant()
    for stream in ("guess.relax", "scan", "guess.check_ts", "1.5.prfo", "3.lanczos", "x.prfo"):
        candidates.frame(stream, x, energy_eh=0.0, **scalars)
    assert [(c.stage, c.stream) for c in candidates.candidates] == [
        ("1.5", "1.5.prfo"),
        ("3", "3.lanczos"),
    ]
    assert not candidates.candidates[0].x.flags.writeable
    assert candidates.path("guess.prfo") is None


def test_route_result_does_not_depend_on_a_recorder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """F4: the same route with an XYZ recorder and with none."""
    seen = cascade(monkeypatch, guess=GUESS, scan=SCAN)
    plain = run_route()
    recorder = XYZTrajectoryRecorder(
        tmp_path / "traj", surrogate.molecule(surrogate.reactant()).symbols
    )
    recorded = run_route(recorder=recorder)
    assert plain.diagnostics["tier3_start"] == recorded.diagnostics["tier3_start"]
    assert np.array_equal(seen[0], seen[1])
    for name in (
        "converged",
        "method_used",
        "tier_used",
        "energy_ha",
        "irc_verified",
        "n_grad_calls",
        "n_hess_calls",
        "imaginary_freq_cm1",
    ):
        assert getattr(plain, name) == getattr(recorded, name), name
    assert "traj" in recorded.diagnostics and "traj" not in plain.diagnostics
    assert (tmp_path / "traj" / "scan.prfo.xyz").exists()
    stripped = json.loads(json.dumps(recorded.diagnostics))
    stripped.pop("traj")
    for record in stripped["checks"]:
        assert set(record.pop("geometry")) == {"ts", "forward", "backward"}
    assert "geometry" not in json.dumps(plain.diagnostics["checks"])
    assert stripped == json.loads(json.dumps(plain.diagnostics))


def test_no_tier3_no_record(monkeypatch: pytest.MonkeyPatch) -> None:
    """A route that stops before Tier 3 has no ``tier3_start`` key."""
    quiet_stages(monkeypatch)
    stub(monkeypatch, "guess", frames=GUESS, ts=ts_result(True))
    stub(monkeypatch, "scan", reason="scan:patched")
    verify_with(monkeypatch, forward=dataclasses.replace(end(), x=np.array(compact_product())))
    result = run_route()
    assert result.diagnostics["stages"][-1] == "guess"
    assert "tier3_start" not in result.diagnostics


class Drop:
    """A recorder that drops every frame."""

    def frame(self, stream: str, x: Any, **scalars: Any) -> None:
        """Drop it."""

    def path(self, stream: str) -> None:
        """No file."""
        return None


def optimize_with(recorder: Any, lanczos: bool) -> tuple[int, int, np.ndarray[Any, Any], int]:
    """One search on the surrogate with ``recorder``: calls, geometry and step count."""
    molecule = surrogate.molecule(surrogate.saddle_start())
    counter = Counter(surrogate.CoreSurrogate())
    objective = Objective(counter, molecule)
    coords = GeodesicInternals(molecule.symbols)
    optimizer: Any = (
        GeodesicLanczosRFO(coords, recorder=recorder)
        if lanczos
        else GeodesicPRFOOptimizer(coords, recorder=recorder)
    )
    result = optimizer.optimize(objective, surrogate.saddle_start() + 0.05)
    return (
        counter.n_grad,
        counter.n_hess,
        result.ts_molecule.coords_array(),
        int(result.diagnostics.get("n_steps", -1)),
    )


@pytest.mark.parametrize("lanczos", [False, True])
def test_attached_candidates_are_passive(lanczos: bool) -> None:
    """The calculator sees the same calls with ``_Candidates`` as with a recorder that drops all."""
    kept, scope = _Candidates(), "3" if lanczos else "guess"
    with_candidates = optimize_with(scoped(kept, scope), lanczos)
    with_drop = optimize_with(scoped(Drop(), scope), lanczos)
    assert with_candidates[:2] == with_drop[:2] and with_candidates[3] == with_drop[3]
    assert np.array_equal(with_candidates[2], with_drop[2])
    assert kept.candidates, "the search framed at least one accepted one-negative-mode step"
