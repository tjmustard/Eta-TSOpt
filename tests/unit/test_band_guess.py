"""The band, run-driver and spin tools (release-0.7.0 slice 09). No GFN2."""

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from core_surrogate import CoreSurrogate, reactant
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators.analytical import LEPSCalculator
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.types import EvalResult, Molecule

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "research/cores/v0.7.0/tools"
SNAPSHOT = "research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json"  # noqa: E501
LEPS_R = [["H", 0.0], ["H", 0.74], ["H", 3.0]]
LEPS_P = [["H", 0.0], ["H", 2.26], ["H", 3.0]]


def _tool(name: str) -> ModuleType:
    path = TOOLS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _xyz(path: Path, symbols: list[str], x: Any) -> Path:
    rows = [f"{s} {a} {b} {c}" for s, (a, b, c) in zip(symbols, x, strict=True)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([str(len(symbols)), "", *rows]) + "\n")
    return path


def _line(path: Path, atoms: list[list[Any]]) -> Path:
    return _xyz(path, [a[0] for a in atoms], [(a[1], 0.0, 0.0) for a in atoms])


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def test_band_outputs_deterministic(tmp_path: Path) -> None:
    """All outputs, identical on a second run (but ``wall_s``); the guess is the top image."""
    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    outs = [tmp_path / "a", tmp_path / "b"]
    for out in outs:
        assert tool.run_band(r, p, LEPSCalculator(), 0, 2, out) == 0
    for name in ("r_relaxed.xyz", "p_relaxed.xyz", "guess.xyz"):
        assert (outs[0] / name).read_bytes() == (outs[1] / name).read_bytes()
    first, second = (_json(out / "band.json") for out in outs)
    assert first.pop("wall_s") >= 0 and second.pop("wall_s") >= 0
    assert first == second
    assert first["failure"] is None and first["converged"] is True
    assert (first["band_error"], first["band_failing_image"], first["relax_error"]) == (None,) * 3
    assert first["relax_converged"] == {"r": True, "p": True}
    assert first["relax_graph_changed"] is None
    assert first["n_grad_calls"] > 0
    assert set(first["relax_grad_calls"]) == {"r", "p"}
    assert all(isinstance(n, int) and n > 0 for n in first["relax_grad_calls"].values())
    assert (first["charge"], first["multiplicity"]) == (0, 2)
    assert {b["action"] for b in first["run_diff"]["bonds"]} == {"forming", "breaking"}
    assert first["run_diff"]["keys"]
    symbols, x = tool.read_xyz(outs[0] / "guess.xyz")
    guess = Molecule(symbols=symbols, coordinates=x, charge=0, spin_multiplicity=2)
    energy = LEPSCalculator().evaluate(guess, forces=False).energy_hartree
    assert energy == pytest.approx(max(first["image_energies_eh"][1:-1]), abs=1e-8)
    for path in outs[0].rglob("*"):
        if path.is_file():
            assert str(tmp_path) not in path.read_text()
    # R32: the streams are written and byte-equal on a second run; the record names them.
    for name in first["traj"].values():
        assert (outs[0] / name["path"]).read_bytes() == (outs[1] / name["path"]).read_bytes()


def test_band_streams(tmp_path: Path) -> None:
    """The band always records: every final image, and the highest interior image per iteration."""
    from eta_tsopt.traj import read_trajectory

    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    out = tmp_path / "out"
    assert tool.run_band(r, p, LEPSCalculator(), 0, 2, out) == 0
    band = _json(out / "band.json")
    # Both end points converge, so no relax stream (C9: failed relaxations only).
    assert sorted(band["traj"]) == ["band/L0/band_final", "band/L0/peak_per_iter"]
    final = read_trajectory(out / "band/L0/band_final.xyz")
    assert (
        len(final) == len(band["image_energies_eh"]) == band["traj"]["band/L0/band_final"]["frames"]
    )
    assert [s["image"] for _, _, s in final] == list(range(len(final)))
    assert [s["energy_eh"] for _, _, s in final] == band["image_energies_eh"]
    assert sum(s["climbing"] for _, _, s in final) == 1
    peaks = read_trajectory(out / "band/L0/peak_per_iter.xyz")
    assert [s["iter"] for _, _, s in peaks] == list(range(len(peaks)))
    assert list(peaks[0][2]) == ["iter", "image", "energy_eh", "climbing", "fperp_max_eh_per_ang"]
    assert (
        1 <= min(s["image"] for _, _, s in peaks)
        and max(s["image"] for _, _, s in peaks) <= len(final) - 2
    )


def test_failed_end_relax_is_recorded(tmp_path: Path) -> None:
    """An end point whose relaxation fails writes its path (C9), under its end's name."""
    from eta_tsopt.traj import read_trajectory

    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    original = tool.GeodesicMinimizer

    def capped(coords: Any, **kwargs: Any) -> Any:
        return original(coords, **{**kwargs, "max_steps": 1})

    tool.GeodesicMinimizer = capped
    tool.run_band(r, p, LEPSCalculator(), 0, 2, tmp_path / "out")
    band = _json(tmp_path / "out/band.json")
    assert {"r.relax", "p.relax"} <= set(band["traj"])
    rows = read_trajectory(tmp_path / "out/r.relax.xyz")
    assert [s["stop_reason"] for _, _, s in rows][-1] == "max_steps"


def test_end_relax_cap(tmp_path: Path) -> None:
    """The end relaxes take ``END_RELAX_MAX_STEPS`` (R41); a converged end ignores the cap."""
    tool = _tool("band_guess")
    assert tool.END_RELAX_MAX_STEPS == 500
    original = tool.GeodesicMinimizer

    def run(out: Path, force: int | None) -> list[Any]:
        seen: list[Any] = []

        def recording(coords: Any, **kwargs: Any) -> Any:
            seen.append(kwargs.get("max_steps"))
            if force is not None:
                kwargs = {**kwargs, "max_steps": force}
            return original(coords, **kwargs)

        tool.GeodesicMinimizer = recording
        try:
            r, p = _line(out.parent / "r.xyz", LEPS_R), _line(out.parent / "p.xyz", LEPS_P)
            tool.run_band(r, p, LEPSCalculator(), 0, 2, out)
        finally:
            tool.GeodesicMinimizer = original
        return seen

    committed = run(tmp_path / "a" / "out", None)
    assert committed == [tool.END_RELAX_MAX_STEPS] * 2
    forced = run(tmp_path / "b" / "out", 200)
    assert forced == [tool.END_RELAX_MAX_STEPS] * 2
    for end in ("r", "p"):
        name = f"{end}_relaxed.xyz"
        assert (tmp_path / "a/out" / name).read_bytes() == (tmp_path / "b/out" / name).read_bytes()
    band_a, band_b = _json(tmp_path / "a/out/band.json"), _json(tmp_path / "b/out/band.json")
    assert band_a["relax_converged"] == band_b["relax_converged"]
    assert band_a["relax_grad_calls"] == band_b["relax_grad_calls"]


def test_band_stops_same_graph(tmp_path: Path) -> None:
    """Equal relaxed graphs: exit 1, no guess."""
    tool = _tool("band_guess")
    r = _line(tmp_path / "r.xyz", LEPS_R)
    assert tool.run_band(r, r, LEPSCalculator(), 0, 2, tmp_path / "out") == 1
    assert _json(tmp_path / "out/band.json")["failure"] == "endpoints_same_graph"
    assert not (tmp_path / "out/guess.xyz").exists()


class _Spectator:
    """The core surrogate with one extra, non-interacting atom."""

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        energy, gradient = CoreSurrogate().energy_gradient(np.asarray(state.coords_array())[:6])
        full = np.zeros((7, 3))
        full[:6] = gradient
        return EvalResult(energy_hartree=energy, forces_hartree_per_bohr=-full * 0.529177)


def test_band_stops_no_context(tmp_path: Path) -> None:
    """A metal system whose changing bonds do not touch the metal: exit 1, no guess."""
    tool = _tool("band_guess")
    symbols = ["C", "C", "C", "C", "H", "H", "Pd"]
    far = [0.0, 0.0, 12.0]
    product = [
        [-1.4, -0.7, 0.0],
        [1.4, -0.7, 0.0],
        [-1.4, 0.7, 0.0],
        [1.4, 0.7, 0.0],
        [-2.41, -1.1, 0.0],
        [-2.41, 1.1, 0.0],
    ]
    r = _xyz(tmp_path / "r.xyz", symbols, [*reactant().reshape(-1, 3).tolist(), far])
    p = _xyz(tmp_path / "p.xyz", symbols, [*product, far])
    assert tool.run_band(r, p, _Spectator(), 0, 1, tmp_path / "out") == 1
    assert _json(tmp_path / "out/band.json")["failure"] == "no_context"
    assert not (tmp_path / "out/guess.xyz").exists()


class _Failing:
    """LEPS for ``good`` evaluations, then ``CalculatorRunError``."""

    def __init__(self, good: int) -> None:
        self.good = good

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        if self.good <= 0:
            raise CalculatorRunError("test failure")
        self.good -= 1
        return LEPSCalculator().evaluate(state, forces=forces, hessian=hessian)


class _Counting(_Failing):
    def __init__(self) -> None:
        super().__init__(10**9)


@pytest.mark.parametrize("where", ["relax", "band"])
def test_band_stops_calculator_error(tmp_path: Path, where: str) -> None:
    """A calculator error in the relax or in the CI-NEB: exit 1, no guess."""
    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    good = 0
    if where == "band":
        # Every call of the relaxes succeeds, and a few of the band's.
        counting = _Counting()
        assert tool.run_band(r, p, counting, 0, 2, tmp_path / "full") == 0
        total = 10**9 - counting.good
        good = total - _json(tmp_path / "full/band.json")["n_grad_calls"] + 4
    assert tool.run_band(r, p, _Failing(good), 0, 2, tmp_path / "out") == 1
    band = _json(tmp_path / "out/band.json")
    assert band["failure"] == "calculator_error"
    assert set(band["relax_grad_calls"]) == {"r", "p"}
    assert all(isinstance(n, int) and n >= 0 for n in band["relax_grad_calls"].values())
    assert (band["run_diff"] is None) == (where == "relax")
    assert not (tmp_path / "out/guess.xyz").exists()
    assert (band["band_error"] is None) == (where == "relax")
    assert (band["relax_error"] is None) == (where == "band")
    assert (tmp_path / "out/failing_image.xyz").exists() == (where == "band")


_BAND_KEYS = (
    "band_error",
    "band_failing_image",
    "relax_error",
    "relax_graph_changed",
)


def test_band_error_keys_null_without_error(tmp_path: Path) -> None:
    """A run with no error: the error and guard keys are present and null, no failing image."""
    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    assert tool.run_band(r, p, LEPSCalculator(), 0, 2, tmp_path / "out") == 0
    band = _json(tmp_path / "out/band.json")
    assert {key: band[key] for key in _BAND_KEYS} == dict.fromkeys(_BAND_KEYS)
    assert not (tmp_path / "out/failing_image.xyz").exists()


class _FailingAt:
    """LEPS, but the ``fail_at``-th evaluation (1-based) raises; records what it was sent."""

    def __init__(self, fail_at: int, message: str) -> None:
        self.calls = 0
        self.fail_at = fail_at
        self.message = message
        self.sent: np.ndarray | None = None

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        self.calls += 1
        if self.calls == self.fail_at:
            self.sent = np.array(state.coords_array(), dtype=np.float64).reshape(-1, 3)
            raise CalculatorRunError(self.message)
        return LEPSCalculator().evaluate(state, forces=forces, hessian=hessian)


def test_band_error_recorded(tmp_path: Path) -> None:
    """A band calculator error at a known row: its error, row and the coordinates it was sent."""
    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    counting = _Counting()
    assert tool.run_band(r, p, counting, 0, 2, tmp_path / "full") == 0
    full = _json(tmp_path / "full/band.json")
    relax_calls = 10**9 - counting.good - full["n_grad_calls"]
    # The serial band evaluates rows 0 and K + 1, then rows 1..K: its fifth call is row 3.
    failing = _FailingAt(relax_calls + 5, "xtb stopped at image three")
    assert tool.run_band(r, p, failing, 0, 2, tmp_path / "out") == 1
    band = _json(tmp_path / "out/band.json")
    assert band["failure"] == "calculator_error"
    assert band["band_error"] == "CalculatorRunError: xtb stopped at image three"
    assert band["band_failing_image"] == 3
    assert band["relax_error"] is None
    symbols, coords = tool.read_xyz(tmp_path / "out/failing_image.xyz")
    assert symbols == ["H", "H", "H"]
    assert failing.sent is not None
    np.testing.assert_allclose(coords, failing.sent, rtol=0, atol=1e-10)
    lines = (tmp_path / "out/failing_image.xyz").read_text().splitlines()
    assert lines[1] == "failing image=3"
    assert not (tmp_path / "out/guess.xyz").exists()


class _FailingFar:
    """LEPS, but any geometry with H0-H1 longer than 1.5 Angstrom raises (the product's relax)."""

    def __init__(self, message: str) -> None:
        self.message = message

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        x = np.asarray(state.coords_array()).reshape(-1, 3)
        if float(np.linalg.norm(x[1] - x[0])) > 1.5:
            raise CalculatorRunError(self.message)
        return LEPSCalculator().evaluate(state, forces=forces, hessian=hessian)


def test_relax_error_recorded(tmp_path: Path) -> None:
    """A relax calculator error: that end's error, null for the other, no failing image."""
    tool = _tool("band_guess")
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    assert tool.run_band(r, p, _FailingFar("product relax failed"), 0, 2, tmp_path / "out") == 1
    band = _json(tmp_path / "out/band.json")
    assert band["failure"] == "calculator_error"
    assert band["relax_error"]["r"] is None
    assert "product relax failed" in band["relax_error"]["p"]
    assert (band["band_error"], band["band_failing_image"]) == (None, None)
    assert not (tmp_path / "out/failing_image.xyz").exists()
    assert not (tmp_path / "out/guess.xyz").exists()


def test_band_error_scrubs_home(tmp_path: Path) -> None:
    """An error text holding the home directory is written with ``~`` in its place."""
    tool = _tool("band_guess")
    home = str(Path.home())
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    message = f"xtb failed in {home}/scratch/run and {home}/x"
    assert tool.run_band(r, p, _FailingAt(1, message), 0, 2, tmp_path / "relax") == 1
    counting = _Counting()
    assert tool.run_band(r, p, counting, 0, 2, tmp_path / "full") == 0
    relax_calls = 10**9 - counting.good - _json(tmp_path / "full/band.json")["n_grad_calls"]
    assert tool.run_band(r, p, _FailingAt(relax_calls + 5, message), 0, 2, tmp_path / "band") == 1
    scrubbed = "xtb failed in ~/scratch/run and ~/x"
    assert _json(tmp_path / "band/band.json")["band_error"] == f"CalculatorRunError: {scrubbed}"
    assert _json(tmp_path / "relax/band.json")["relax_error"]["r"].endswith(scrubbed)
    for out in ("relax", "band"):
        assert home not in (tmp_path / out / "band.json").read_text()


def _passing_result() -> dict[str, Any]:
    return {
        "converged": True,
        "irc_verified": True,
        "n_grad_calls": 40,
        "n_hess_calls": 2,
        "diagnostics": {
            "stages": ["tier2"],
            "irc": {"irc_reaction_match": True, "n_below_cutoff": 1},
            "checks": [{"stage": "tier2", "test_failed": None, "soft_mode_overlaps": []}],
        },
    }


class _Fake:
    """A stand-in for ``subprocess.run``: xtb, the band, ``route`` and the spin check.

    ``band_failure`` goes into ``band.json``; ``band_exit`` set writes none and exits with it.
    """

    def __init__(self) -> None:
        self.commands: list[list[str]] = []
        self.band_failure: str | None = None
        self.band_exit: int | None = None

    def __call__(self, command: list[str], **kwargs: Any) -> Any:
        self.commands.append(command)
        if command[-1] == "--version":
            return SimpleNamespace(returncode=0, stdout="   * xtb version 6.8.0 (test)\n")

        def path_of(flag: str) -> Path:
            return Path(kwargs["cwd"]) / command[command.index(flag) + 1]

        if command[1].endswith("band_guess.py"):
            if self.band_exit is not None:
                return SimpleNamespace(returncode=self.band_exit, stdout="")
            out = path_of("--out")
            out.mkdir(parents=True)
            band = {"failure": self.band_failure, "converged": True, "n_grad_calls": 7}
            band |= {"relax_grad_calls": {"r": 5, "p": 6}}
            band |= {"wall_s": 1.0, "run_diff": {"keys": ["k1@Pd", "k2@Pd"]}}
            (out / "band.json").write_text(json.dumps(band))
            for end in ("r", "p"):
                _line(out / f"{end}_relaxed.xyz", LEPS_R)
            return SimpleNamespace(returncode=int(self.band_failure is not None), stdout="")
        if command[1:3] == ["-m", "eta_tsopt"]:
            out = path_of("--out")
            out.mkdir(parents=True)
            (out / "result.json").write_text(json.dumps(_passing_result()))
        else:
            (path_of("--run-dir") / "spin.json").write_text(
                json.dumps({"points": [{"lower": 1}] * 3})
            )
        return SimpleNamespace(returncode=0, stdout="")


def _driver(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[ModuleType, _Fake]:
    """Load ``run_metal`` on a copy of the fixtures, so its default root is under ``tmp_path``."""
    binary = tmp_path / "xtb"
    binary.write_text("")
    binary.chmod(0o755)
    monkeypatch.setenv("ETA_TSOPT_XTB", str(binary))
    tool = _tool("run_metal")
    repo = tmp_path / "repo"
    for fixture in ("metal/pd_oa_arcl/H", "metal/pd_oa_arcl/Me", "heldout/ni"):
        shutil.copytree(REPO / "tests/data" / fixture, repo / "tests/data" / fixture)
    monkeypatch.setattr(tool, "REPO", repo)
    # The snapshot is local-only and its name is the sha256 of real bytes: the tool is told it is
    # there, and the resolved file sits under a tmp root (never read: the fake runs nothing).
    monkeypatch.setenv("ETA_TSOPT_HELDOUT_DIR", str(tmp_path / "heldout"))
    monkeypatch.setattr(tool, "snapshot_status", lambda sha, root=None: "ok")
    fake = _Fake()
    monkeypatch.setattr(subprocess, "run", fake)
    return tool, fake


def test_run_metal_refuses_without_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An absent or mismatched snapshot stops the driver before any ``run.json`` is written."""
    tool, fake = _driver(tmp_path, monkeypatch)
    for state in ("ABSENT", "FAIL:sha256"):
        monkeypatch.setattr(tool, "snapshot_status", lambda sha, root=None, state=state: state)
        assert tool.main(["--rxn", "pd_oa_arcl", "--sub", "H"]) == 2
        assert state in capsys.readouterr().err
    assert fake.commands == []
    assert not (tmp_path / "repo/research/cores/v0.7.0").exists()


def test_run_metal_record_and_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``run.json``, both commands, ``verdict.json`` and the ``RUN`` line, at the default root."""
    tool, fake = _driver(tmp_path, monkeypatch)
    assert tool.main(["--rxn", "pd_oa_arcl", "--sub", "H"]) == 0
    run_dir = tmp_path / "repo/research/cores/v0.7.0/pd_oa_arcl/H"
    text = (run_dir / "run.json").read_text()
    run = json.loads(text)
    fixture = "tests/data/metal/pd_oa_arcl/H"
    state = _json(REPO / fixture / "fixture.json")
    assert (run["rxn"], run["sub"]) == ("pd_oa_arcl", "H")
    assert run["fixture"] == {
        "metadata": f"{fixture}/fixture.json",
        "reactant": f"{fixture}/r_run.xyz",
        "product": f"{fixture}/p_run.xyz",
    }
    for key in ("charge", "multiplicity", "multiplicity_reason"):
        assert run[key] == state[key]
    assert run["snapshot"] == SNAPSHOT
    assert run["root"] == "research/cores/v0.7.0"
    assert run["driver_command"] == [
        "python",
        "research/cores/v0.7.0/tools/run_metal.py",
        "--rxn",
        "pd_oa_arcl",
        "--sub",
        "H",
    ]
    assert run["eta_tsopt_version"] and run["xtb_version"] == "xtb version 6.8.0 (test)"
    assert "spin_points" not in run
    shown = "research/cores/v0.7.0/pd_oa_arcl/H"
    route = run["route_command"]
    assert route[:4] == ["python", "-m", "eta_tsopt", "route"]
    assert route[route.index("--priors") + 1] == SNAPSHOT
    assert "--no-cores" in route and "--no-stage" in route
    assert "--max-grad-calls" not in route
    assert route[route.index("--out") + 1] == f"{shown}/route"
    assert run["band_command"][-1] == f"{shown}/band"
    assert str(tmp_path) not in text and "/home/" not in text
    # What is recorded is what ran, but for the snapshot: the record keeps its name, the run reads
    # the resolved local file.
    resolved = str(tmp_path / "heldout/priors" / SNAPSHOT.rsplit("/", 1)[1])
    ran_route = [resolved if item == SNAPSHOT else item for item in route]
    ran = [c[1:] for c in fake.commands[1:]]
    assert ran == [run["band_command"][1:], ran_route[1:]]
    line = capsys.readouterr().out.strip()
    assert line.startswith(
        "RUN pd_oa_arcl/H verdict=PASS reason=ok band_converged=True band_grad=7 relax_grad=11 "
        "band_wall_s=1.0 route_exit=0 route_grad=40 route_hess=2 route_wall_s="
    )
    assert line.endswith(
        "tiers=tier2 run_diff=k1@Pd,k2@Pd soft_mode_max_overlap=None checks=tier2:pass"
    )
    assert _json(run_dir / "verdict.json")["verdict"] == "PASS"
    print(f"{line}\n{text}")

    # Ni states its spin points and runs the spin check.
    assert tool.main(["--heldout", "ni"]) == 0
    ni = _json(tmp_path / "repo/research/cores/v0.7.0/heldout/ni/run.json")
    assert ni["family"] == "ni" and ni["spin_points"] == [1, 3]
    assert fake.commands[-1][1].endswith("spin_check.py")


def test_run_metal_external_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A root outside the repository is recorded as ``<root>``; another inside one as itself."""
    tool, fake = _driver(tmp_path, monkeypatch)
    root = tmp_path / "work"
    assert tool.main(["--heldout", "ni", "--root", str(root)]) == 0
    text = (root / "heldout/ni/run.json").read_text()
    run = json.loads(text)
    assert run["root"] == "external"
    assert run["driver_command"][-2:] == ["--root", "<root>"]
    assert run["band_command"][-1] == "<root>/heldout/ni/band"
    assert run["route_command"][-1] == "<root>/heldout/ni/route"
    assert "<root>/heldout/ni/band/guess.xyz" in run["route_command"]
    assert str(tmp_path) not in text

    def strings(value: Any) -> list[str]:
        if isinstance(value, dict):
            value = list(value.values())
        if isinstance(value, list):
            return [s for item in value for s in strings(item)]
        return [value] if isinstance(value, str) else []

    assert not [s for s in strings(run) if s.startswith("/")]
    assert str(root / "heldout/ni/route") in fake.commands[2]

    inside = tmp_path / "repo/other"
    assert tool.main(["--rxn", "pd_oa_arcl", "--sub", "H", f"--root={inside}"]) == 0
    run = _json(inside / "pd_oa_arcl/H/run.json")
    assert run["root"] == "other" and run["driver_command"][-2:] == ["--root", "other"]
    assert run["route_command"][-1] == "other/pd_oa_arcl/H/route"


@pytest.mark.parametrize(
    ("failure", "exit_code", "reason"),
    [(None, 3, "band:exit_3"), (None, 0, "band:exit_0"), ("calculator_error", None, None)],
)
def test_failed_band_runs_no_route(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: str | None,
    exit_code: int | None,
    reason: str | None,
) -> None:
    """No ``band.json``, or a failure in it: judged FAIL, and ``route`` never runs."""
    tool, fake = _driver(tmp_path, monkeypatch)
    fake.band_failure, fake.band_exit = failure, exit_code
    root = tmp_path / "work"
    assert tool.main(["--rxn", "pd_oa_arcl", "--sub", "H", "--root", str(root)]) == 0
    verdict = _json(root / "pd_oa_arcl/H/verdict.json")
    assert verdict["verdict"] == "FAIL"
    assert verdict["reason"] == (reason or "band:calculator_error")
    assert verdict["relax_grad"] == (None if exit_code is not None else 11)
    assert not [c for c in fake.commands if c[1:3] == ["-m", "eta_tsopt"]]


def test_run_metal_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """One existing ``run.json`` refuses the whole invocation before anything runs."""
    tool, fake = _driver(tmp_path, monkeypatch)
    existing = tmp_path / "work/pd_oa_arcl/Me/run.json"
    existing.parent.mkdir(parents=True)
    existing.write_text("{}")
    command = ["--rxn", "pd_oa_arcl", "--sub", "H", "--sub", "Me"]
    assert tool.main([*command, "--root", str(tmp_path / "work")]) == 2
    assert capsys.readouterr().out == "RUN pd_oa_arcl/Me verdict=REFUSED reason=exists\n"
    assert fake.commands == [] and existing.read_text() == "{}"
    assert not (tmp_path / "work/pd_oa_arcl/H").exists()


@pytest.mark.parametrize(
    ("band", "exit_code", "change", "spin", "reason"),
    [
        (None, 0, {}, None, None),
        (None, 0, {}, [1, 1, 1], None),
        ("exit_1", None, {}, None, "band:exit_1"),
        ("no_context", None, {}, None, "band:no_context"),
        ("calculator_error", None, {}, [], "band:calculator_error"),
        (None, 1, {"converged": False}, [3], "route_exit_1"),
        (None, 0, {"converged": False, "irc_verified": False}, None, "not_converged"),
        (None, 0, {"irc_verified": False}, None, "irc_not_verified"),
        (None, 0, {"irc_reaction_match": "unchecked"}, None, "reaction_mismatch"),
        (None, 0, {"n_below_cutoff": 2}, [3], "n_below_cutoff_2"),
        (None, 0, {}, [1, 3, 1], "spin_state"),
        (None, 0, {}, [], "spin_state"),
    ],
)
def test_pass_rule(
    band: str | None,
    exit_code: int | None,
    change: dict[str, Any],
    spin: list[int] | None,
    reason: str | None,
) -> None:
    """One synthetic ``result.json`` per FAIL reason, first reason first, and the PASS."""
    result = _passing_result()
    for key, value in change.items():
        target = result if key in result else result["diagnostics"]["irc"]
        target[key] = value
    assert _tool("run_metal").judge(band, exit_code, result, spin) == reason


class _BySpin:
    """The singlet lies below the triplet."""

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        return EvalResult(energy_hartree=float(state.spin_multiplicity))


def test_spin_check(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The ``SPIN`` lines and ``spin.json`` on LEPS (a tie is not lower=1), and the refusal."""
    tool = _tool("spin_check")
    # Charge +1: three H need an even electron count for multiplicities 1 and 3.
    for name in ("band/r_relaxed.xyz", "band/p_relaxed.xyz"):
        _line(tmp_path / name, LEPS_R)
    (tmp_path / "run.json").write_text(json.dumps({"charge": 1}))
    assert tool.run_spin(tmp_path, LEPSCalculator()) == 2
    assert not (tmp_path / "spin.json").exists()
    (tmp_path / "run.json").write_text(json.dumps({"charge": 1, "spin_points": [1, 3]}))
    capsys.readouterr()
    assert tool.run_spin(tmp_path, LEPSCalculator()) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[:2] for line in lines] == [
        ["SPIN", "band/r_relaxed.xyz"],
        ["SPIN", "band/p_relaxed.xyz"],
    ]
    # LEPS ignores the multiplicity: an exact tie, which is not lower=1.
    assert all(line.endswith("lower=3") for line in lines)
    assert all(p["e1_eh"] == p["e3_eh"] for p in _json(tmp_path / "spin.json")["points"])
    assert len(_json(tmp_path / "spin.json")["points"]) == 2
    _line(tmp_path / "route/ts.xyz", LEPS_P)
    assert tool.run_spin(tmp_path, _BySpin()) == 0
    assert [p["lower"] for p in _json(tmp_path / "spin.json")["points"]] == [1, 1, 1]


def _held(directory: Path, shift: float) -> None:
    _line(directory / "route/ts.xyz", [[s, x + shift] for s, x in LEPS_R])
    (directory / "run.json").write_text("{}")
    (directory / "verdict.json").write_text(json.dumps({"verdict": "PASS"}))


def test_heldout_rerun_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``ok`` at RMSD 0 and ``FAIL:no_run``; exit 0 only when every line is ``ok``."""
    tool = _tool("check_heldout")
    committed = tmp_path / "committed"
    monkeypatch.setattr(tool, "COMMITTED", committed)
    _held(committed / "heldout/pd", 0.0)

    def run_metal(command: list[str], **kwargs: Any) -> Any:
        family = command[command.index("--heldout") + 1]
        # A rigid translation: the aligned RMSD is 0.
        _held(Path(command[command.index("--root") + 1]) / "heldout" / family, 1.5)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", run_metal)
    assert tool.main(["rerun", "--work", str(tmp_path / "w")]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "HELDOUT rerun pd verdict=PASS ts_rmsd=0.000000 ok",
        "HELDOUT rerun ni FAIL:no_run",
        "HELDOUT rerun ptir FAIL:no_run",
        "HELDOUT rerun rh FAIL:no_run",
    ]
    for family in ("ni", "ptir", "rh"):
        _held(committed / "heldout" / family, 0.0)
    assert tool.main(["rerun", "--work", str(tmp_path / "w2")]) == 0
    assert all(line.endswith(" ok") for line in capsys.readouterr().out.splitlines())
