"""The passive trajectory recorder (release-0.7.0 slice 40, R32): parity, passivity, keys, C9.

Every surface is a test surface (``core_surrogate``, LEPS).
"""

from __future__ import annotations

import copy
import gzip
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_router import Counter, irc_product, route_surrogate, surrogate_cores
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
from eta_tsopt.opt.minimize import GeodesicMinimizer
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.traj import (
    ScopedRecorder,
    TrajectoryRecorder,
    XYZTrajectoryRecorder,
    gradient_norms,
    read_trajectory,
)
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

SYMBOLS = surrogate.SYMBOLS
SCALARS = "energy_eh gnorm_eh_per_ang fmax_eh_per_ang".split()
KEYS = {
    "prfo": ["step", *SCALARS, "followed_eig", "n_neg", "accepted", "trust_ang"],
    "lanczos": ["step", *SCALARS, "lambda_min", "lambda_2", "n_neg", "accepted"],
    "relax": ["relax", "step", *SCALARS, "stop_reason"],
    "check_ts": ["energy_eh", "stop_reason"],
    "irc_forward": ["energy_eh", "stop_reason"],
    "irc_backward": ["energy_eh", "stop_reason"],
}


def _recorder(root: Path) -> XYZTrajectoryRecorder:
    return XYZTrajectoryRecorder(root, SYMBOLS)


def _same_result(a: TSResult, b: TSResult) -> None:
    assert (a.converged, a.n_grad_calls, a.n_hess_calls) == (
        b.converged,
        b.n_grad_calls,
        b.n_hess_calls,
    )
    assert a.energy_ha == b.energy_ha or (np.isnan(a.energy_ha) and np.isnan(b.energy_ha))
    assert a.ts_molecule.coordinates == b.ts_molecule.coordinates
    assert a.tier_used == b.tier_used and a.method_used == b.method_used


def _without_traj(diagnostics: dict[str, Any]) -> dict[str, Any]:
    stripped = copy.deepcopy(diagnostics)
    stripped.pop("traj", None)
    for check in stripped.get("checks", []):
        check.pop("geometry", None)
    return stripped


def _saddle_objective(calculator: Any = None) -> Objective:
    calc = surrogate.CoreSurrogate() if calculator is None else calculator
    return Objective(calc, surrogate.molecule(surrogate.saddle_start()))


def _prfo(recorder: TrajectoryRecorder | None, objective: Objective) -> TSResult:
    optimizer = GeodesicPRFOOptimizer(
        GeodesicInternals(SYMBOLS), fmax=1e-6, max_steps=300, recorder=recorder
    )
    return optimizer.optimize(objective, surrogate.saddle_start() + 0.05)


def _lanczos(recorder: TrajectoryRecorder | None, objective: Objective) -> TSResult:
    optimizer = GeodesicLanczosRFO(
        GeodesicInternals(SYMBOLS), fmax=1e-3, max_steps=40, recorder=recorder
    )
    return optimizer.optimize(objective, surrogate.saddle_start() + 0.05)


def _route(recorder: TrajectoryRecorder | None, hindered: bool, calculator: Any = None) -> TSResult:
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues", recorder=recorder)
    return route_surrogate(
        router,
        hindered=hindered,
        calculator=calculator,
        reactant=surrogate.reactant(),
        product=irc_product(hindered),
    )


@pytest.mark.parametrize("hindered", [False, True])
def test_parity_route(tmp_path: Path, hindered: bool) -> None:
    """A full route gives the same counts, result and diagnostics with a recorder and without."""
    plain = _route(None, hindered)
    recorder = _recorder(tmp_path / "traj")
    recorded = _route(recorder, hindered)
    _same_result(plain, recorded)
    assert _without_traj(recorded.diagnostics) == plain.diagnostics
    assert "traj" not in plain.diagnostics
    assert all("geometry" not in c for c in plain.diagnostics["checks"])
    # What was recorded is described, relative to the recorder's root.
    traj = recorded.diagnostics["traj"]
    assert traj and all(not Path(v["path"]).is_absolute() for v in traj.values())
    assert {n: v["frames"] for n, v in traj.items()} == recorder.streams()
    for check in recorded.diagnostics["checks"]:
        assert set(check["geometry"]) == {"ts", "forward", "backward"}
        for path in filter(None, check["geometry"].values()):
            assert (tmp_path / "traj" / path).is_file()


@pytest.mark.parametrize("which", ["prfo", "lanczos", "minimize"])
def test_parity_each_optimizer(tmp_path: Path, which: str) -> None:
    """Each optimizer alone: equal results and diagnostics with the recorder on or off."""
    if which == "minimize":

        def run(recorder: TrajectoryRecorder | None) -> Any:
            minimizer = GeodesicMinimizer(
                GeodesicInternals(SYMBOLS), fmax=1e-9, max_steps=3, recorder=recorder
            )
            objective = Objective(
                surrogate.CoreSurrogate(), surrogate.molecule(surrogate.reactant())
            )
            return minimizer.minimize(objective, surrogate.reactant())

        a, b = run(None), run(_recorder(tmp_path / "t"))
        assert np.array_equal(a.x, b.x) and a.energy_eh == b.energy_eh
        assert (a.converged, a.n_grad_calls) == (b.converged, b.n_grad_calls)
        assert a.diagnostics == b.diagnostics
        return
    runner = _prfo if which == "prfo" else _lanczos
    a = runner(None, _saddle_objective())
    b = runner(_recorder(tmp_path / "t"), _saddle_objective())
    _same_result(a, b)
    assert a.diagnostics == b.diagnostics
    assert "traj" not in b.diagnostics and "geometry" not in b.diagnostics


def test_passive_counting_calculator(tmp_path: Path) -> None:
    """The calculator sees the same calls with a recorder as without: every class, and a route."""
    for hindered in (False, True):
        counts = []
        for recorder in (None, _recorder(tmp_path / f"r{hindered}")):
            counter = Counter(surrogate.CoreSurrogate(hindered=hindered))
            _route(recorder, hindered, calculator=counter)
            counts.append((counter.n_grad, counter.n_hess))
        assert counts[0] == counts[1] and counts[0][0] > 0
    for runner in (_prfo, _lanczos):
        counts = []
        for recorder in (None, _recorder(tmp_path / runner.__name__)):
            counter = Counter(surrogate.CoreSurrogate())
            runner(recorder, _saddle_objective(counter))
            counts.append((counter.n_grad, counter.n_hess))
        assert counts[0] == counts[1] and counts[0][0] > 0


def _check_keys(recorder: XYZTrajectoryRecorder) -> dict[str, int]:
    seen: dict[str, int] = {}
    for stream, frames in recorder.streams().items():
        kind = stream.rsplit(".", 1)[-1]
        if kind not in KEYS:
            continue
        rows = read_trajectory(recorder.root / f"{stream}.xyz")
        assert len(rows) == frames > 0
        for symbols, x, scalars in rows:
            assert symbols == SYMBOLS and x.shape == (6, 3)
            assert list(scalars) == KEYS[kind], stream
        seen[kind] = seen.get(kind, 0) + frames
    return seen


def test_keys_of_every_stream(tmp_path: Path) -> None:
    """Each stream's frames carry exactly the keys of the slice's table, in its order."""
    seen: dict[str, int] = {}
    for hindered in (False, True):
        recorder = _recorder(tmp_path / f"route{hindered}")
        _route(recorder, hindered)
        for kind, n in _check_keys(recorder).items():
            seen[kind] = seen.get(kind, 0) + n
    assert {"prfo", "check_ts", "irc_forward", "irc_backward"} <= set(seen)
    recorder = _recorder(tmp_path / "lanczos")
    _lanczos(recorder, _saddle_objective())
    assert "lanczos" in _check_keys(recorder)
    recorder = _recorder(tmp_path / "relax")
    GeodesicMinimizer(
        GeodesicInternals(SYMBOLS), fmax=1e-9, max_steps=3, recorder=recorder
    ).minimize(
        Objective(surrogate.CoreSurrogate(), surrogate.molecule(surrogate.reactant())),
        surrogate.reactant(),
    )
    assert "relax" in _check_keys(recorder)


def test_prfo_frames_follow_the_steps(tmp_path: Path) -> None:
    """One frame per step decision plus the end point; rejected steps are ``accepted=False``."""
    recorder = _recorder(tmp_path / "t")
    result = _prfo(recorder, _saddle_objective())
    rows = read_trajectory(tmp_path / "t/prfo.xyz")
    accepted = [s for _, _, s in rows if s["accepted"]]
    rejected = [s for _, _, s in rows if not s["accepted"]]
    assert len(rejected) == result.diagnostics["n_rejected"]
    assert accepted[-1]["step"] == result.diagnostics["n_steps"] and accepted[-1]["n_neg"] is None
    last_x = rows[-1][1].reshape(-1)
    assert np.allclose(last_x, result.ts_molecule.coords_array().reshape(-1))
    gnorm, fmax = rows[-1][2]["gnorm_eh_per_ang"], rows[-1][2]["fmax_eh_per_ang"]
    assert 0.0 <= fmax <= gnorm


def _failing_minimizer(recorder: TrajectoryRecorder | None, steps: int) -> Any:
    minimizer = GeodesicMinimizer(
        GeodesicInternals(SYMBOLS), fmax=1e-9, max_steps=steps, recorder=recorder
    )
    objective = Objective(surrogate.CoreSurrogate(), surrogate.molecule(surrogate.reactant()))
    return minimizer.minimize(objective, surrogate.reactant())


def test_c9_failed_relaxation_is_recorded_converged_is_not(tmp_path: Path) -> None:
    """A relaxation capped at 3 steps that fails writes 3 frames; one that converges, none."""
    recorder = _recorder(tmp_path / "t")
    failed = _failing_minimizer(recorder, 3)
    assert not failed.converged and failed.diagnostics["stop_reason"] == "max_steps"
    rows = read_trajectory(tmp_path / "t/relax.xyz")
    assert [s["step"] for _, _, s in rows] == [1, 2, 3]
    assert [s["stop_reason"] for _, _, s in rows] == [None, None, "max_steps"]
    assert {s["relax"] for _, _, s in rows} == {0}
    # A second failed relaxation on the same stream is the next ``relax``.
    _failing_minimizer(recorder, 2)
    rows = read_trajectory(tmp_path / "t/relax.xyz")
    assert [s["relax"] for _, _, s in rows] == [0, 0, 0, 1, 1]

    converged = GeodesicMinimizer(
        GeodesicInternals(SYMBOLS), fmax=1e-3, max_steps=300, recorder=_recorder(tmp_path / "ok")
    ).minimize(
        Objective(surrogate.CoreSurrogate(), surrogate.molecule(surrogate.reactant())),
        surrogate.reactant(),
    )
    assert converged.converged
    assert not (tmp_path / "ok").exists()


def test_scoped_recorder_prefixes_streams(tmp_path: Path) -> None:
    """A scoped view writes under its prefix and forwards ``path`` and ``last_value``."""
    recorder = _recorder(tmp_path / "t")
    view = ScopedRecorder(recorder, "band/L0", "/")
    view.frame("band_final", np.zeros(18), image=0)
    assert (tmp_path / "t/band/L0/band_final.xyz").is_file()
    assert view.path("scan.points") == tmp_path / "t/band/L0/scan.points.xyz"
    assert view.last_value("band_final", "image") == 0


def test_round_trip_plain_and_gzip(tmp_path: Path) -> None:
    """``read_trajectory`` returns the frames written, scalar types included."""
    recorder = _recorder(tmp_path / "t")
    rng = np.random.default_rng(3)
    written = []
    for step in range(3):
        x = rng.normal(size=(6, 3))
        scalars = {
            "step": step,
            "energy_eh": -0.1 * step - 1e-17,
            "ok": step % 2 == 0,
            "why": None if step else "converged",
            "big": float("inf") if step == 2 else 1.5,
        }
        recorder.frame("a/b", x, **scalars)
        written.append((x, scalars))
    assert recorder.streams() == {"a/b": 3}
    assert recorder.manifest() == {"a/b": {"path": "a/b.xyz", "frames": 3}}
    plain = tmp_path / "t/a/b.xyz"
    packed = tmp_path / "packed.xyz.gz"
    packed.write_bytes(gzip.compress(plain.read_bytes()))
    for source in (plain, packed):
        rows = read_trajectory(source)
        assert len(rows) == 3
        for (symbols, x, scalars), (x_in, scalars_in) in zip(rows, written, strict=True):
            assert symbols == SYMBOLS
            assert np.array_equal(x, x_in)
            assert scalars == scalars_in
            assert [type(v) for v in scalars.values()] == [type(v) for v in scalars_in.values()]


def test_frame_checks(tmp_path: Path) -> None:
    """A wrong atom count and a string with whitespace are refused; the stream is untouched."""
    recorder = _recorder(tmp_path / "t")
    with pytest.raises(ValueError, match="atoms"):
        recorder.frame("s", np.zeros((5, 3)), step=0)
    with pytest.raises(ValueError, match="whitespace"):
        recorder.frame("s", np.zeros((6, 3)), why="two words")
    assert recorder.streams() == {}
    assert gradient_norms(np.array([3.0, -4.0])) == (5.0, 4.0)


def test_scanner_writes_its_points_at_the_recorder_path(tmp_path: Path) -> None:
    """The scanner's ADR-0020 file lands at ``path("scan.points")`` and reads back."""
    from eta_tsopt.scan import BracketedBisectionScanner
    from eta_tsopt.types import InternalPrimitive, Molecule

    recorder = _recorder(tmp_path / "t")
    template = Molecule(
        symbols=["H", "H", "H"],
        coordinates=[[0.0, 0.0, 0.0], [0.74, 0.0, 0.0], [3.0, 0.0, 0.0]],
        charge=0,
        spin_multiplicity=2,
    )
    scanner = BracketedBisectionScanner(recorder=recorder)
    result = scanner.scan(
        Objective(LEPSCalculator(), template),
        np.array([0.0, 0.0, 0.0, 0.74, 0.0, 0.0, 3.0, 0.0, 0.0]),
        [InternalPrimitive(kind="bond", atoms=(1, 2), weight=1.0)],
        [1.0],
    )
    assert "trajectory_error" not in result.diagnostics
    rows = read_trajectory(tmp_path / "t/scan.points.xyz")
    assert len(rows) == len(result.records)
    assert recorder.streams()["scan.points"] == len(result.records)


def test_prfo_end_frame_on_a_refresh_cap_stop(tmp_path: Path) -> None:
    """A non-rejected ``max_hessian_refreshes`` stop frames the point the result returns."""
    recorder = _recorder(tmp_path / "t")
    optimizer = GeodesicPRFOOptimizer(
        GeodesicInternals(SYMBOLS), max_steps=50, max_hessian_refreshes=0, recorder=recorder
    )
    objective = Objective(surrogate.CoreSurrogate(), surrogate.molecule(surrogate.reactant()))
    result = optimizer.optimize(objective, surrogate.reactant())
    assert result.diagnostics["stop_reason"] == "max_hessian_refreshes"
    assert result.diagnostics["n_rejected"] == 0
    rows = read_trajectory(tmp_path / "t/prfo.xyz")
    _, x, scalars = rows[-1]
    assert np.array_equal(x.reshape(-1), result.ts_molecule.coords_array().reshape(-1))
    assert scalars["step"] == result.diagnostics["n_steps"] and scalars["accepted"] is True


def _stencil_probe(recorder: Any, executor: str = "serial") -> Any:
    from eta_tsopt.calculators.analytical import leps_state
    from eta_tsopt.probe import Subspace2NProber
    from eta_tsopt.types import InternalPrimitive

    x0 = np.array([-0.8, 0, 0, 0, 0, 0, 1.0, 0.5, 0])
    active = (
        InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0),
        InternalPrimitive(kind="bond", atoms=(1, 2), weight=1.0),
    )
    prober = Subspace2NProber(
        pre_relax=False,
        max_relax_steps=1,
        fmax=1e-12,
        executor=executor,
        max_workers=None if executor == "serial" else 2,
        recorder=recorder,
    )
    return prober.probe(Objective(LEPSCalculator(), leps_state(x0)), x0, active)


@pytest.mark.parametrize("executor", ["serial", "thread", "process"])
def test_stencil_relaxation_failure_is_recorded(tmp_path: Path, executor: str) -> None:
    """A stencil task whose relaxation fails writes its path, on every executor; results agree."""
    plain = _stencil_probe(None, executor)
    recorder = XYZTrajectoryRecorder(tmp_path / "t", ["H", "H", "H"])
    recorded = _stencil_probe(recorder, executor)
    assert not recorded.converged and recorded.stop_reason == plain.stop_reason
    assert recorded.n_grad_calls == plain.n_grad_calls
    for key in ("error", "failed_task", "n_tasks"):
        assert recorded.diagnostics[key] == plain.diagnostics[key]
    rows = read_trajectory(tmp_path / "t/relax.xyz")
    assert rows and list(rows[0][2]) == KEYS["relax"]
    assert rows[-1][2]["stop_reason"] == "max_steps"
    assert {s["relax"] for _, _, s in rows} == set(range(len({s["relax"] for _, _, s in rows})))
