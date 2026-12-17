"""The item 2r driver (release-0.7.0 slice 22). No GFN2."""

import json
import re
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from core_surrogate import CoreSurrogate
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.scan import BracketedBisectionScanner
from eta_tsopt.types import EvalResult
from eta_tsopt.units import BOHR_ANGSTROM

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "research/cores/v0.7.0/tools"
CORES = "research/cores/v0.7.0"
OUT = f"{CORES}/measure-2r"
RXN = "pd_oa_arcl"
# Atoms 0 = Cl, 1 = C, 6 = C, 12 = Pd, as item 2r names them; the rest are far-apart hydrogens.
BIG = ["Cl", "C", "H", "H", "H", "H", "C", "H", "H", "H", "H", "H", "Pd"]
R_CHOSEN = (1.75, 2.55, 2.45)
P_CHOSEN = (2.95, 2.25, 2.95)
# Three atoms with all three distances active, so each scan point's relax has nothing left to move.
TRIANGLE = ["C", "C", "C"]
TRIANGLE_BONDS = (((0, 1), "AB"), ((0, 2), "AC"), ((1, 2), "BC"))


def _tool() -> ModuleType:
    path = TOOLS / "measure_2r.py"
    module = ModuleType("measure_2r")
    module.__file__ = str(path)
    # No bytecode under research/cores.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _xyz(path: Path, symbols: list[str], x: Any) -> None:
    rows = [f"{s} {a:.6f} {b:.6f} {c:.6f}" for s, (a, b, c) in zip(symbols, np.reshape(x, (-1, 3)))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([str(len(symbols)), "", *rows]) + "\n")


def _repo(
    repo: Path, symbols: list[str], r: Any, p: Any, p_symbols: list[str] | None = None
) -> None:
    fixture = repo / "tests/data/metal" / RXN / "H"
    _xyz(fixture / "r_run.xyz", symbols, r)
    _xyz(fixture / "p_run.xyz", symbols, p)
    (fixture / "fixture.json").write_text(json.dumps({"charge": 0, "multiplicity": 1}))
    band = repo / CORES / RXN / "H/band"
    _xyz(band / "r_relaxed.xyz", symbols, r)
    _xyz(band / "p_relaxed.xyz", p_symbols or symbols, p)


def _triangle(ab: float, ac: float, bc: float) -> np.ndarray:
    x = (ab**2 + ac**2 - bc**2) / (2 * ab)
    return np.array([[0.0, 0.0, 0.0], [ab, 0.0, 0.0], [x, np.sqrt(ac**2 - x**2), 0.0]]).reshape(-1)


def _big(lengths: tuple[float, float, float]) -> np.ndarray:
    """A 13-atom geometry with the chosen Cl0-C1, Cl0-Pd12 and C6-Pd12 lengths."""
    c_cl, pd_cl, pd_c = lengths
    x = np.array([[20.0 + 4.0 * i, 20.0, 0.0] for i in range(len(BIG))])
    x[0] = [0.0, 0.0, 0.0]
    x[1] = [-c_cl, 0.0, 0.0]
    x[12] = [pd_cl, 0.0, 0.0]
    x[6] = [pd_cl, pd_c, 0.0]
    return x.reshape(-1)


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch, calculator: Any = None) -> ModuleType:
    tool = _tool()
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: calculator or CoreSurrogate())
    monkeypatch.setattr(tool.measure, "xtb_version_line", lambda: "xtb version (test)")
    return tool


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _spy(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Replace the scan by a recorder of its direction; no calculator call."""
    seen: list[Any] = []

    def scan(self: Any, objective: Any, x0: Any, actives: Any, direction: Any, **kw: Any) -> Any:
        seen.append((list(actives), np.array(direction)))
        return SimpleNamespace(
            converged=False,
            stop_reason="no_barrier_found",
            records=(),
            bracket=None,
            best_displacement=0.0,
            best_index=0,
            best_energy_eh=0.0,
            step_cutoff=0.01,
            final_step=0.01,
            diagnostics={"initial_step": 0.1},
            direction=list(direction),
            q0_active_values=[],
        )

    monkeypatch.setattr(BracketedBisectionScanner, "scan", scan)
    return seen


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An existing run.json: exit 2, untouched, no calculator."""
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    existing = tmp_path / OUT / RXN / "run.json"
    existing.parent.mkdir(parents=True)
    existing.write_text('{"status": "started"}')
    assert tool.main([]) == 2
    assert capsys.readouterr().out == f"MEASURE 2r {RXN} REFUSED reason=exists\n"
    assert existing.read_text() == '{"status": "started"}'
    assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    assert tool.main(["--other"]) == 2


def test_direction_from_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The direction is P - R per active, normalised, and is what the scanner gets."""
    _repo(tmp_path, BIG, _big(R_CHOSEN), _big(P_CHOSEN))
    tool = _driver(tmp_path, monkeypatch)
    seen = _spy(monkeypatch)
    assert tool.main([]) == 0
    run = _json(tmp_path / OUT / RXN / "run.json")
    raw = np.subtract(P_CHOSEN, R_CHOSEN)
    assert run["r_active_values"] == pytest.approx(R_CHOSEN, abs=1e-6)
    assert run["p_active_values"] == pytest.approx(P_CHOSEN, abs=1e-6)
    assert run["direction_raw"] == pytest.approx(raw, abs=1e-6)
    assert run["direction_unit"] == pytest.approx(raw / np.linalg.norm(raw), abs=1e-6)
    actives, direction = seen[0]
    assert direction.tolist() == run["direction_unit"]
    assert [tuple(a.atoms) for a in actives] == [(0, 1), (0, 12), (6, 12)]
    assert {a.kind for a in actives} == {"bond"} and {a.weight for a in actives} == {1.0}
    assert [a["label"] for a in run["actives"]] == ["C1-Cl", "Pd-Cl", "Pd-C6"]
    assert np.sign(direction).tolist() == [1.0, -1.0, 1.0]
    assert len(set(np.abs(direction).round(6))) == 3


def test_direction_not_equal_weights(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Never +-1 per active, so not item 2's rule either."""
    _repo(tmp_path, BIG, _big(R_CHOSEN), _big(P_CHOSEN))
    tool = _driver(tmp_path, monkeypatch)
    seen = _spy(monkeypatch)
    assert tool.main([]) == 0
    direction = seen[0][1]
    assert np.ptp(np.abs(direction)) > 0.1
    item2 = np.array([1.0, -1.0, 1.0]) / np.sqrt(3.0)
    assert not np.allclose(direction, item2, atol=1e-2)


@pytest.mark.parametrize("fault", ["element", "order", "sign"])
def test_input_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    """A wrong element, atom order or sign: exit 4, nothing written."""
    symbols, p_symbols, p = list(BIG), None, _big(P_CHOSEN)
    if fault == "element":
        symbols[12] = "Ni"
    elif fault == "order":
        p_symbols = list(BIG)
        p_symbols[0], p_symbols[1] = p_symbols[1], p_symbols[0]
    else:
        p = _big((P_CHOSEN[0], 2.75, P_CHOSEN[2]))
    _repo(tmp_path, symbols, _big(R_CHOSEN), p, p_symbols)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    assert tool.main([]) == 4
    assert not (tmp_path / OUT).exists()


def test_settings_recorded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Item 2's settings, plus the two that differ."""
    _repo(tmp_path, BIG, _big(R_CHOSEN), _big(P_CHOSEN))
    tool = _driver(tmp_path, monkeypatch)
    _spy(monkeypatch)
    assert tool.main([]) == 0
    settings = _json(tmp_path / OUT / RXN / "run.json")["settings"]
    block = settings.pop("2r")
    assert settings == json.loads(json.dumps(tool.measure.settings_record(2)))
    assert set(block) == {"actives", "direction"}
    for row in block.values():
        assert row["source"] == "measurement" and row["why"]


class _Springs:
    """Harmonic pair springs at a reference geometry: any scan from it only goes uphill."""

    def __init__(self, reference: np.ndarray) -> None:
        self.reference = reference.reshape(-1, 3)

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        x = np.asarray(state.coords_array(), dtype=np.float64)
        energy, gradient = self._energy_gradient(x)
        extra: dict[str, Any] = {}
        if hessian:
            columns = []
            for shift in 1e-4 * np.eye(x.size):
                plus = self._energy_gradient(x + shift.reshape(-1, 3))[1]
                minus = self._energy_gradient(x - shift.reshape(-1, 3))[1]
                columns.append((plus - minus).reshape(-1) / 2e-4)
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

    def _energy_gradient(self, x: np.ndarray) -> tuple[float, np.ndarray]:
        energy, gradient = 0.0, np.zeros_like(x)
        for i in range(len(x)):
            for j in range(i + 1, len(x)):
                delta = x[i] - x[j]
                r = float(np.linalg.norm(delta))
                stretch = r - float(np.linalg.norm(self.reference[i] - self.reference[j]))
                energy += 0.05 * stretch**2
                gradient[i] += 0.1 * stretch * delta / r
                gradient[j] -= 0.1 * stretch * delta / r
        return energy, gradient


class _Barrier(_Springs):
    """The springs plus a tall Gaussian bump in the A-B length, so a scan crosses a ridge."""

    def _energy_gradient(self, x: np.ndarray) -> tuple[float, np.ndarray]:
        energy, gradient = super()._energy_gradient(x)
        delta = x[0] - x[1]
        r = float(np.linalg.norm(delta))
        offset = r - 1.65
        bump = 1.0 * float(np.exp(-((offset / 0.15) ** 2)))
        slope = bump * (-2.0 * offset / 0.15**2)
        gradient[0] += slope * delta / r
        gradient[1] -= slope * delta / r
        return energy + bump, gradient


@pytest.mark.parametrize("branch", ["brackets", "does_not"])
def test_run_records(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str) -> None:
    """The whole path on each branch, deterministic but for the wall times."""
    outputs = []
    for name in ("a", "b"):
        repo = tmp_path / name
        reactant = _triangle(1.4, 2.4, 1.6)
        _repo(repo, TRIANGLE, reactant, _triangle(2.2, 1.8, 2.2))
        calculator = (_Barrier if branch == "brackets" else _Springs)(reactant)
        tool = _driver(repo, monkeypatch, calculator)
        monkeypatch.setattr(tool, "BONDS", TRIANGLE_BONDS)
        monkeypatch.setattr(tool, "ELEMENTS", {0: "C", 1: "C", 2: "C"})
        code = tool.main([])
        directory = repo / OUT / RXN
        run = _json(directory / "run.json")
        assert code == run["exit"] and code in (0, 1)
        assert (run["item"], run["status"]) == ("2r", "finished")
        assert {
            "actives",
            "r_active_values",
            "p_active_values",
            "direction_raw",
            "direction_unit",
            "scan",
            "stages",
            "counts",
            "wall_s",
        } <= set(run)
        assert set(run["scan"]) >= {"stop_reason", "records", "bracket", "bystander_pair"}
        assert (directory / "scan.xyz").is_file()
        assert run["scan"]["converged"] is (branch == "brackets")
        searched = ["prfo_start.xyz", "ts.xyz"]
        if branch == "brackets":
            assert {"prfo", "irc", "irc_reaction_match", "declared_reaction_match"} <= set(run)
            assert all((directory / f).is_file() for f in searched)
            assert len(run["prfo"]["n_negative_eigenvalues"]) >= 1
            if run["irc"] is not None:
                assert (directory / "irc_forward.xyz").is_file()
                assert (directory / "irc_backward.xyz").is_file()
        else:
            assert run["outcome"] == f"scan:{run['scan']['stop_reason']}"
            assert not any((directory / f).exists() for f in searched)
        for key in ("grad_calls", "hess_calls", "fd_gradient_runs"):
            assert sum(s[key] for s in run["stages"].values()) == run["counts"][key]
        run.pop("wall_s")
        for stage in run["stages"].values():
            assert stage.pop("stage_wall_s") >= 0 and "stop_reason" in stage
        files = {p.name: p.read_bytes() for p in directory.iterdir() if p.name != "run.json"}
        outputs.append((run, files))
        assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]
    assert outputs[0] == outputs[1]


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named; the block is stable and the reading is kept."""
    _repo(tmp_path, BIG, _big(R_CHOSEN), _big(P_CHOSEN))
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_2r.md"
    assert tool.main(["--report"]) == 1
    assert "MEASURE 2r missing" in page.read_text()
    page.write_text(page.read_text() + "\n## Reading\n\nkept  \n")
    _spy(monkeypatch)
    assert tool.main([]) == 0
    assert tool.main(["--report"]) == 0
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.startswith(tool.TITLE) and text.endswith("\n## Reading\n\nkept  \n")
    assert "MEASURE 2r pd_oa_arcl exit=0 stop=no_barrier_found" in text
    assert "direction_unit=[" in text
    capsys.readouterr()


@pytest.mark.parametrize(
    "path",
    [
        f"{CORES}/tools/measure_report.py",
    ],
)
def test_slice21_tools_unchanged(path: str) -> None:
    """Slice 21's tools and test are byte-identical to dc2c614."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()

    assert git("rev-parse", f"dc2c614:{path}") == git("hash-object", path)


def test_committed_run() -> None:
    """The committed record, if any.

    At ``<tools>`` nothing is committed yet, so this holds vacuously.
    """
    listed = subprocess.run(
        ["git", "ls-files", OUT], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split()
    for rel in listed:
        assert not re.search(r"/(?:home|Users)/[A-Za-z0-9_.-]+", (REPO / rel).read_text()), rel
    record = f"{OUT}/{RXN}/run.json"
    if record not in listed:
        return
    run = _json(REPO / record)
    assert (run["item"], run["status"]) == ("2r", "finished")
    assert [round(v, 4) for v in run["r_active_values"]] == [1.7428, 2.5642, 2.4609]
    assert [round(v, 4) for v in run["p_active_values"]] == [2.9494, 2.2577, 2.9571]
    raw = np.subtract(run["p_active_values"], run["r_active_values"])
    assert run["direction_raw"] == pytest.approx(raw)
    assert run["direction_unit"] == pytest.approx(raw / np.linalg.norm(raw))
    tool = _tool()
    expected = tool.settings_record(run["direction_unit"])
    assert run["settings"] == json.loads(json.dumps(expected))
