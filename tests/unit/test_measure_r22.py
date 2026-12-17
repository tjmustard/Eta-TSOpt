"""The R22 driver (release-0.7.0 slice 31). No UMA and no GFN2: the calculator is a stub."""

import hashlib
import importlib.metadata
import inspect
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators import uma_runtime
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, IRCVerifier, rigid_mode_basis
from eta_tsopt.opt.minimize import GeodesicMinimizer
from eta_tsopt.types import EvalResult
from eta_tsopt.units import hessian_ang2_to_bohr2

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
TOOLS = REPO / CORES / "tools"
R21 = f"{CORES}/measure-r21/ru-ch3"
OUT = f"{CORES}/measure-r22"
RUN_DIR = f"{OUT}/ru-ch3-uma"
START_XYZ = f"{R21}/relax/p_relaxed.xyz"
P_RUN = f"{R21}/fixture/p_run.xyz"
FIXTURE = f"{R21}/fixture/fixture.json"
E_ADDED = {(0, 6), (3, 6)}
# <Start> of slice 31: the item 0 "No edit" files must keep the blob ids they have here.
START = "9801e3a"
FROZEN = (
    f"{CORES}/tools/measure_report.py",
    f"{CORES}/tools/measure_2r.py",
    f"{CORES}/tools/measure_r14.py",
    f"{CORES}/tools/measure_r19.py",
    f"{CORES}/tools/measure_r21.py",
    f"{CORES}/tools/build_ru_alkyl.py",
    f"{CORES}/tools/build_ru_c7me.py",
    f"{CORES}/tools/build_ru_chph.py",
)
# Paths the R32 slices (34, 38-47) edit (R26, R27, R34): they left FROZEN; only those
# slices' commits may change them.
R32_EDITABLE = (
    f"{CORES}/tools/band_guess.py",
    "tests/unit/test_measure_r14.py",
    "tests/unit/test_measure_r19.py",
    "tests/unit/test_measure_r21.py",
    f"{CORES}/tools/make_metal_fixtures.py",
    f"{CORES}/tools/run_metal.py",
    "tests/unit/test_metal_fixtures.py",
    "tests/unit/test_measure.py",
    "tests/unit/test_measure_2r.py",
    f"{CORES}/tools/measure.py",
)
R32_TAGS = ("(OPR.0.7.0.34)", *(f"(OPR.0.7.0.{n})" for n in range(38, 48)))
# Built from parts so this file does not match its own homescan.
HOME_PATH = re.compile("/(?:ho" + "me|Users)/[A-Za-z0-9_.-]+")
VERSIONS = {"fairchem-core": "2.26.0", "torch": "2.13.0+cu130"}


def _tool(name: str) -> ModuleType:
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    # No bytecode under research/cores.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _write_xyz(path: Path, symbols: list[str], x: np.ndarray) -> None:
    rows = [f"{s} {a:.10f} {b:.10f} {c:.10f}" for s, (a, b, c) in zip(symbols, x, strict=True)]
    path.write_text("\n".join([str(len(symbols)), "t", *rows]) + "\n")


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _bonds(diff: Any) -> set[tuple[tuple[int, ...], str]]:
    return {(tuple(sorted(b.primitive.atoms)), b.action) for b in diff.bonds}


# ---------------------------------------------------------------------------------------------
# The expected product.
# ---------------------------------------------------------------------------------------------


def test_expected_graph() -> None:
    """E is p_run's graph plus (0, 6) and (3, 6); slice 30's GFN2 product has exactly E."""
    tool = _tool("measure_r22")
    symbols, p_run = _xyz(REPO / P_RUN)
    _, relaxed = _xyz(REPO / START_XYZ)
    _, r_run = _xyz(REPO / f"{R21}/fixture/r_run.xyz")
    base = covalent_graph(symbols, p_run)
    graph = tool.expected_graph(symbols, p_run)
    assert not E_ADDED & base
    assert graph == base | E_ADDED and len(graph) == len(base) + 2
    assert covalent_graph(symbols, relaxed) == graph
    assert _bonds(diff_reactant_product(symbols, r_run, relaxed)) == {
        ((0, 7), "forming"),
        ((3, 6), "forming"),
        ((6, 7), "breaking"),
    }
    assert base | {(3, 6)} != covalent_graph(symbols, relaxed)
    assert base | {(2, 6), (0, 6)} != graph


# ---------------------------------------------------------------------------------------------
# The driver, with a stub calculator.
# ---------------------------------------------------------------------------------------------


def _symmetric(matrix: np.ndarray) -> np.ndarray:
    """Return ``matrix`` made exactly symmetric, as ``EvalResult`` requires."""
    upper = np.triu(matrix)
    return upper + np.triu(matrix, 1).T


class _Calculator:
    """Stands in for ``UMARuntimeCalculator``: records its construction and every state."""

    built: list[dict[str, Any]] = []
    seen: list[Any] = []
    hessian_ang2: np.ndarray | None = None

    def __init__(self, **kwargs: Any) -> None:
        self.built.append(kwargs)
        self.model_name, self.task_name, self.device = kwargs["model_name"], "omol", "cuda"

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        self.seen.append(state)
        n = len(state.symbols)
        if not hessian:
            return EvalResult(energy_hartree=-1.0, forces_hartree_per_bohr=np.zeros((n, 3)))
        assert self.hessian_ang2 is not None
        return EvalResult(
            energy_hartree=-1.0,
            forces_hartree_per_bohr=np.zeros((n, 3)),
            hessian_hartree_per_bohr2=_symmetric(hessian_ang2_to_bohr2(self.hessian_ang2)),
            hessian_method="finite_difference",
            hessian_max_asymmetry=0.0,
            fd_gradient_runs=6 * n,
        )


def _repo(repo: Path) -> None:
    """Copy slice 30's CH3 files, the r21 record and the package source into a scratch repo."""
    shutil.copytree(REPO / R21, repo / R21)
    shutil.copytree(
        REPO / "src/eta_tsopt",
        repo / "src/eta_tsopt",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    tool = _tool("measure_r22")
    _Calculator.built, _Calculator.seen, _Calculator.hessian_ang2 = [], [], None
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool, "UMARuntimeCalculator", _Calculator)
    monkeypatch.setattr(tool.measure_r14, "checkpoint_sha256", lambda: "ab" * 32)
    monkeypatch.setattr(importlib.metadata, "version", lambda name: VERSIONS.get(name, "0"))
    return tool


def _hessian(x: np.ndarray, masses: np.ndarray, nu: list[float]) -> np.ndarray:
    """Return a Cartesian Hessian (Eh/A^2) whose projected frequencies are ``nu``."""
    rigid = rigid_mode_basis(x.ravel(), masses, "auto")
    complement = np.linalg.qr(rigid, mode="complete")[0][:, rigid.shape[1] :]
    assert complement.shape[1] == len(nu)
    values = np.sign(nu) * (np.array(nu) / CM1_PER_SQRT_EH_ANG2_AMU) ** 2
    weighted = complement @ np.diag(values) @ complement.T
    root = np.repeat(np.sqrt(masses), 3)
    hessian: np.ndarray = weighted * np.outer(root, root)
    return hessian


def _spectrum(imag: list[float]) -> list[float]:
    positive = np.linspace(25.0, 3200.0, 141 - len(imag)).tolist()
    return sorted([*imag, *positive])


def _relax_spy(
    monkeypatch: pytest.MonkeyPatch,
    end: np.ndarray,
    converged: bool = True,
    evaluate: bool = False,
    raises: Exception | None = None,
) -> list[np.ndarray]:
    """Replace the minimisation: it returns ``end``; with ``evaluate`` it evaluates the start."""
    starts: list[np.ndarray] = []

    def minimize(self: Any, objective: Any, x0: Any) -> Any:
        starts.append(np.array(x0))
        if raises is not None:
            raise raises
        if evaluate:
            objective.at(x0)
        return SimpleNamespace(
            x=end.ravel(),
            converged=converged,
            gradient_max=1e-4 if converged else 3e-3,
            energy_eh=-1.0,
            n_grad_calls=7,
            diagnostics={
                "stop_reason": "converged" if converged else "max_steps",
                "n_steps": 3 if converged else 200,
                "n_rejected": 0,
                "trust_radius_initial": 0.15,
                "trust_radius_final": 0.15,
            },
        )

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    return starts


def _start() -> tuple[list[str], np.ndarray]:
    return _xyz(REPO / START_XYZ)


def _masses(tool: ModuleType) -> np.ndarray:
    masses: np.ndarray = tool.masses_of(_start()[0])
    return masses


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An existing run.json: exit 2, byte-identical, no calculator; a bad argument exits 2."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool, "UMARuntimeCalculator", lambda **kw: pytest.fail("a calculator"))
    existing = tmp_path / RUN_DIR / "run.json"
    existing.parent.mkdir(parents=True)
    existing.write_text('{"status": "started"}')
    assert tool.main(["--item", "me-uma"]) == 2
    assert capsys.readouterr().out == "MEASURE me-uma ru_ins_ch3 REFUSED reason=exists\n"
    assert existing.read_text() == '{"status": "started"}'
    assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    for bad in (["--other"], ["--item", "me"], ["--item", "me-uma", "--report"], []):
        assert tool.main(bad) == 2


def _restamp(tool: ModuleType, monkeypatch: pytest.MonkeyPatch, repo: Path, rel: str) -> None:
    """Record a changed file's new sha256 as the literal, so only the named check refuses it."""
    digest = hashlib.sha256((repo / rel).read_bytes()).hexdigest()
    monkeypatch.setitem(tool.SHA256, rel, digest)


def _fault(tmp_path: Path, tool: ModuleType, monkeypatch: pytest.MonkeyPatch, fault: str) -> str:
    """Plant one fault; return the reason the input check must give."""
    if fault == "sha256":
        symbols, x = _xyz(tmp_path / START_XYZ)
        x[10] += 1e-4
        _write_xyz(tmp_path / START_XYZ, symbols, x)
        return f"sha256:{START_XYZ}"
    if fault in ("charge", "multiplicity"):
        record = _json(tmp_path / FIXTURE)
        record[fault] = 0 if fault == "charge" else 2
        (tmp_path / FIXTURE).write_text(json.dumps(record))
        _restamp(tool, monkeypatch, tmp_path, FIXTURE)
        return fault
    if fault == "start_graph":
        symbols, x = _xyz(tmp_path / START_XYZ)
        away = (x[3] - x[6]) / np.linalg.norm(x[3] - x[6])
        x[3] = x[3] + 1.0 * away
        _write_xyz(tmp_path / START_XYZ, symbols, x)
        _restamp(tool, monkeypatch, tmp_path, START_XYZ)
        return "start_graph"
    if fault == "fairchem":
        versions = {**VERSIONS, "fairchem-core": "2.25.0"}
        monkeypatch.setattr(importlib.metadata, "version", lambda name: versions[name])
        return "version:fairchem-core"
    if fault == "stale_install":
        copy = tmp_path / "installed" / "eta_tsopt"
        shutil.copytree(
            REPO / "src/eta_tsopt", copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        with (copy / "units.py").open("a") as handle:
            handle.write("# stale\n")
        monkeypatch.setattr(tool, "package_dir", lambda: copy)
        return "stale_install"

    def refuse(**kwargs: Any) -> Any:
        raise RuntimeError("no CUDA device")

    monkeypatch.setattr(tool, "UMARuntimeCalculator", refuse)
    return "calculator_unavailable:no CUDA device"


@pytest.mark.parametrize(
    "fault",
    ["sha256", "charge", "multiplicity", "start_graph", "fairchem", "stale_install", "calculator"],
)
def test_input_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fault: str,
) -> None:
    """Each planted fault gives exit 4, its reason and nothing written."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    reason = _fault(tmp_path, tool, monkeypatch, fault)
    monkeypatch.setattr(GeodesicMinimizer, "minimize", lambda *a: pytest.fail("a relax"))
    assert tool.main(["--item", "me-uma"]) == 4
    assert capsys.readouterr().out == f"MEASURE me-uma ru_ins_ch3 INPUT reason={reason}\n"
    assert not (tmp_path / OUT).exists()


def test_install_check_value(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The tree sha256 is the sha256 of the sorted ``<path> <sha256>`` lines; src passes."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    root = tmp_path / "src/eta_tsopt"
    lines = sorted(
        f"{p.relative_to(root).as_posix()} {hashlib.sha256(p.read_bytes()).hexdigest()}\n"
        for p in root.rglob("*.py")
    )
    assert tool.install_check() == hashlib.sha256("".join(lines).encode()).hexdigest()


def test_frequencies_match_irc() -> None:
    """The driver's frequencies equal ``IRCVerifier._frequencies``; -60 counts, -40 is soft."""
    tool = _tool("measure_r22")
    symbols = ["O", "O", "H", "H"]
    x = np.array([[0.0, 0.0, 0.0], [1.45, 0.0, 0.0], [-0.3, 0.92, 0.1], [1.75, 0.2, 0.9]])
    masses = tool.masses_of(symbols)
    nu = [-60.0, -40.0, 400.0, 900.0, 1300.0, 3600.0]
    hessian = _hessian(x, masses, nu)
    verifier = IRCVerifier(lambda: None, mode="frequencies")  # type: ignore[arg-type, return-value]
    expected = verifier._frequencies(x.ravel(), hessian, masses).frequencies_cm1
    ours = tool.frequencies(x.ravel(), hessian, masses)
    assert np.allclose(ours, expected, rtol=0.0, atol=1e-9)
    assert np.allclose(ours, nu, atol=1e-6)
    record = tool.freq_record(ours, "finite_difference", True)
    assert record["n_imaginary"] == 1 and record["n_modes"] == 6
    assert record["soft_negative_cm1"] == pytest.approx([-40.0])
    assert record["lowest_cm1"] == pytest.approx(nu)
    assert record["masses_source"] == "rdkit-most-common-isotope"


def test_settings_and_charge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Recorded settings are ``settings_uma()``; rc's other entries; the stub sees charge 1."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    symbols, x0 = _start()
    _Calculator.hessian_ang2 = _hessian(x0, _masses(tool), _spectrum([]))
    _relax_spy(monkeypatch, x0, evaluate=True)
    assert tool.main(["--item", "me-uma"]) == 0
    record = _json(tmp_path / RUN_DIR / "run.json")
    expected = json.loads(json.dumps(tool.settings_uma()))
    assert record["settings"] == expected
    rc = json.loads(json.dumps(tool.measure.settings_record("rc")))
    settings = dict(record["settings"])
    uma = settings.pop("UMARuntimeCalculator")
    freq, block = settings.pop("freq"), settings.pop("me-uma")
    rc.pop("XTBCliCalculator")
    assert settings == rc
    defaults = inspect.signature(IRCVerifier).parameters
    assert freq["imag_cutoff_cm1"]["value"] == defaults["imag_cutoff_cm1"].default
    assert freq["rigid_modes"]["value"] == defaults["rigid_modes"].default
    assert defaults["masses"].default is None
    assert freq["masses"]["value"] == "rdkit-most-common-isotope"
    assert freq["hessians"] == {
        "value": 1,
        "source": "measurement",
        "why": "one Hessian at the relaxed end",
    }
    assert uma["_FD_STEP_BOHR"]["value"] == uma_runtime._FD_STEP_BOHR
    assert uma["_FD_STEP_BOHR"]["why"] == "the frequency check's finite-difference Hessian"
    assert uma["device"]["value"] == "cuda" and uma["device"]["source"] == "measurement"
    assert (uma["model_name"]["value"], uma["task_name"]["value"]) == ("uma-s-1p2p1", "omol")
    assert uma["checkpoint"]["value"] is None
    assert block["calculator"]["source"] == "measurement"
    assert "E + UMA" in block["calculator"]["why"]
    assert _Calculator.built == [
        {"model_name": "uma-s-1p2p1", "task_name": "omol", "device": "cuda", "checkpoint": None}
    ]
    # One start evaluation and one Hessian, both at charge 1 and multiplicity 1.
    assert len(_Calculator.seen) == 2
    assert all((s.charge, s.spin_multiplicity) == (1, 1) for s in _Calculator.seen)
    reason = _json(REPO / FIXTURE)["charge_reason"]
    assert record["electronic_state"] == {"charge": 1, "multiplicity": 1, "reason": reason}
    assert record["command"] == ["python", f"{CORES}/tools/measure_r22.py", "--item", "me-uma"]
    assert record["xtb_version"] is None
    assert record["calculator"]["device"] == "cuda"
    assert record["calculator"]["checkpoint_sha256"] == "ab" * 32
    assert record["calculator"]["fairchem_core_version"] == "2.26.0"
    assert set(record["inputs"]) == {START_XYZ, P_RUN, FIXTURE}
    assert re.fullmatch(r"[0-9a-f]{64}", record["eta_tsopt_tree_sha256"])
    assert record["expected_product"]["added"] == [[0, 6], [3, 6]]
    assert "not a pass" in record["expected_product"]["ruling"]


def _moved(x: np.ndarray, atom: int, anchor: int, length: float) -> np.ndarray:
    y = x.copy()
    direction = (y[atom] - y[anchor]) / np.linalg.norm(y[atom] - y[anchor])
    y[atom] = y[anchor] + length * direction
    return y


def _case(x0: np.ndarray, case: str) -> tuple[np.ndarray, bool, list[float]]:
    """Return the relaxed end, whether it converged, and the imaginary frequencies."""
    if case == "not_converged":
        return x0, False, []
    if case == "imaginary":
        return x0, True, [-120.0]
    if case == "ru_h3_open":
        return _moved(x0, 3, 6, 2.6), True, []
    if case == "beta_h_transfer":
        # H3 onto Ru6 (1.60 A), on the side away from C0: C0-H3 is lost.
        y = x0.copy()
        away = (x0[6] - x0[0]) / np.linalg.norm(x0[6] - x0[0])
        y[3] = x0[6] + 1.60 * away
        return y, True, []
    if case == "both":
        return x0, False, [-120.0]
    if case == "soft":
        return x0, True, [-40.0]
    return x0, True, []


CASES = [
    ("pass", "PASS"),
    ("soft", "PASS"),
    ("not_converged", "FAIL:not_converged"),
    ("imaginary", "FAIL:imaginary"),
    ("ru_h3_open", "FAIL:graph"),
    ("beta_h_transfer", "FAIL:graph"),
    ("both", "FAIL:not_converged+imaginary"),
]


@pytest.mark.parametrize(("case", "verdict"), CASES)
def test_verdicts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, verdict: str) -> None:
    """Each verdict from a spied relax and Hessian; every item 3 field is written."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    symbols, x0 = _start()
    end, converged, imag = _case(x0, case)
    _Calculator.hessian_ang2 = _hessian(end, _masses(tool), _spectrum(imag))
    starts = _relax_spy(monkeypatch, end, converged=converged)
    assert tool.main(["--item", "me-uma"]) == 0
    directory = tmp_path / RUN_DIR
    run = _json(directory / "run.json")
    assert (run["item"], run["rxn"], run["status"], run["exit"]) == (
        "me-uma",
        "ru_ins_ch3",
        "finished",
        0,
    )
    assert run["verdict"] == run["outcome"] == verdict
    assert run["stop_reason"] == ("converged" if converged else "max_steps")
    assert [s.tolist() for s in starts] == [x0.ravel().tolist()]
    assert {
        "relax",
        "freq",
        "checks",
        "verdict",
        "stages",
        "counts",
        "wall_s",
        "exit",
        "stop_reason",
        "outcome",
        "gfn2_reference",
        "electronic_state",
        "calculator",
        "expected_product",
        "eta_tsopt_tree_sha256",
        "inputs",
        "settings",
    } <= set(run)
    assert set(run["checks"]) == {"converged", "no_imaginary", "graph_expected"}
    assert {"start", "relaxed", "contacts", "graph_vs_expected", "converged"} <= set(run["relax"])
    assert set(run["relax"]["contacts"]) == {"start", "relaxed"}
    freq = run["freq"]
    assert freq["n_modes"] == 141 and len(freq["frequencies_cm1"]) == 141
    assert freq["lowest_cm1"] == freq["frequencies_cm1"][:7]
    assert freq["n_imaginary"] == sum(v < -50.0 for v in imag)
    assert freq["soft_negative_cm1"] == pytest.approx([v for v in imag if v >= -50.0], abs=1e-6)
    assert freq["at_stationary_point"] is converged
    assert freq["hessian_method"] == "finite_difference"
    assert set(run["stages"]) == {"relax_p", "freq"}
    assert run["stages"]["freq"]["hess_calls"] == 1
    gained_lost = run["relax"]["graph_vs_expected"]
    if case == "beta_h_transfer":
        assert [0, 3] in gained_lost["lost"]
    if case == "ru_h3_open":
        assert [3, 6] in gained_lost["lost"]
    if verdict == "PASS":
        assert gained_lost == {"gained": [], "lost": []}
    gfn2 = run["gfn2_reference"]
    assert gfn2["relaxed"]["ru6_c0"] == pytest.approx(2.3336, abs=1e-4)
    assert {"ru6_c7", "ru6_hn", "ru6_close"} == set(gfn2["contacts"])
    assert (directory / "p_uma_relaxed.xyz").is_file()
    assert (directory / "history.json").is_file()
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def test_relax_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A relax that raises a calculator error is recorded with exit 1 and no ``freq``."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _relax_spy(monkeypatch, _start()[1], raises=CalculatorRunError("boom"))
    assert tool.main(["--item", "me-uma"]) == 1
    run = _json(tmp_path / RUN_DIR / "run.json")
    assert (run["status"], run["exit"], run["outcome"]) == ("finished", 1, "calculator_error")
    assert run["error"] == "boom"
    assert "freq" not in run and "verdict" not in run


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named and exits 1; the block is stable and the reading is kept."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_R22.md"
    assert tool.main(["--report"]) == 1
    text = page.read_text()
    assert text.startswith(tool.TITLE + "\n") and "MEASURE me-uma missing" in text
    page.write_text(text + "\n## Reading\n\nkept  \n")
    symbols, x0 = _start()
    _Calculator.hessian_ang2 = _hessian(x0, _masses(tool), _spectrum([]))
    _relax_spy(monkeypatch, x0)
    assert tool.main(["--item", "me-uma"]) == 0
    assert tool.main(["--report"]) == 0
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    assert "MEASURE me-uma ru_ins_ch3 exit=0 stop=converged outcome=PASS" in text
    assert "  freq.frequencies_cm1=141" in text
    assert "MEASURE me-uma missing" not in text
    capsys.readouterr()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_tools_unchanged(path: str) -> None:
    """Item 0's "No edit" files have the blob ids they have at slice 31's Start."""
    assert _git("rev-parse", f"{START}:{path}") == _git("hash-object", path)


@pytest.mark.parametrize("path", R32_EDITABLE)
def test_changed_only_by_r32_slices(path: str) -> None:
    """``path`` at this Start is as at slice 34's Start; only R32 slices changed it (R34)."""
    assert _git("rev-parse", f"{START}:{path}") == _git("rev-parse", f"d57b3d8:{path}")
    subjects = _git("log", "--format=%s", "d57b3d8..HEAD", "--", path).splitlines()
    assert all(subject.endswith(R32_TAGS) for subject in subjects), subjects
    assert _git("hash-object", path) == _git("rev-parse", f"HEAD:{path}")


def test_frozen_r21_unchanged() -> None:
    """``git diff --exit-code <Start> -- measure-r21`` holds."""
    done = subprocess.run(
        ["git", "diff", "--exit-code", "--quiet", START, "--", f"{CORES}/measure-r21"],
        cwd=REPO,
        check=False,
    )
    assert done.returncode == 0


def test_committed_run() -> None:
    """A tracked run.json under measure-r22 is finished and whole; no tracked home path.

    At ``<tools>`` no run is committed yet, so the run checks hold vacuously there.
    """
    listed = _git("ls-files", OUT).split()
    for rel in listed:
        assert not HOME_PATH.search((REPO / rel).read_text()), rel
    rel = f"{RUN_DIR}/run.json"
    if rel in listed:
        run = _json(REPO / rel)
        assert (run["item"], run["status"]) == ("me-uma", "finished"), rel
        state = run["electronic_state"]
        assert (state["charge"], state["multiplicity"]) == (1, 1), rel
        assert {"calculator", "expected_product", "relax"} <= set(run), rel
        if run["outcome"] in ("calculator_error", "coordinate_error"):
            assert "error" in run, rel
        else:
            assert {"freq", "checks", "verdict"} <= set(run), rel
