"""The R23 driver (release-0.7.0 slice 32). No UMA and no GFN2: the calculator is a stub."""

import hashlib
import importlib.metadata
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.library import covalent_graph
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, IRCVerifier, rigid_mode_basis
from eta_tsopt.types import EvalResult
from eta_tsopt.units import hessian_ang2_to_bohr2

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
TOOLS = REPO / CORES / "tools"
R21 = f"{CORES}/measure-r21/ru-ch3"
R22 = f"{CORES}/measure-r22/ru-ch3-uma"
OUT = f"{CORES}/measure-r23"
RUN_DIR = f"{OUT}/ru-ch3-mode"
GEOMETRY = f"{R22}/p_uma_relaxed.xyz"
REFERENCE = f"{R22}/run.json"
P_RUN = f"{R21}/fixture/p_run.xyz"
FIXTURE = f"{R21}/fixture/fixture.json"
GEOMETRY_SHA256 = "e27d9898b402c67400b7651dd08a02b7baf6285a57deb0113bc85454f1560b6e"
REFERENCE_SHA256 = "6ce8cecdfbbc3527daf00aeeab982fbfd74e91bfab2bb20bcaea5cef0de1e979"
# <Start> of slice 32: the item 0 "No edit" files must keep the blob ids they have here.
START = "945092b"
FROZEN = (
    f"{CORES}/tools/measure_report.py",
    f"{CORES}/tools/measure_2r.py",
    f"{CORES}/tools/measure_r14.py",
    f"{CORES}/tools/measure_r19.py",
    f"{CORES}/tools/measure_r21.py",
    f"{CORES}/tools/measure_r22.py",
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
    "tests/unit/test_measure_r22.py",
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
VERSIONS = {"fairchem-core": "2.26.0", "torch": "2.13.0"}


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


REF = _json(REPO / REFERENCE)


# ---------------------------------------------------------------------------------------------
# The committed inputs.
# ---------------------------------------------------------------------------------------------


def test_inputs_committed() -> None:
    """The geometry and the reference are slice 31's; the graph is E; one soft mode, PASS."""
    tool = _tool("measure_r23")
    assert hashlib.sha256((REPO / GEOMETRY).read_bytes()).hexdigest() == GEOMETRY_SHA256
    assert hashlib.sha256((REPO / REFERENCE).read_bytes()).hexdigest() == REFERENCE_SHA256
    assert tool.SHA256[GEOMETRY] == GEOMETRY_SHA256
    assert tool.SHA256[REFERENCE] == REFERENCE_SHA256
    symbols, x = _xyz(REPO / GEOMETRY)
    _, p_run = _xyz(REPO / P_RUN)
    assert covalent_graph(symbols, x) == tool.measure_r22.expected_graph(symbols, p_run)
    assert (REF["status"], REF["verdict"]) == ("finished", "PASS")
    assert REF["freq"]["n_modes"] == 141 and REF["freq"]["n_imaginary"] == 0
    assert len(REF["freq"]["soft_negative_cm1"]) == 1


# ---------------------------------------------------------------------------------------------
# The modes and the overlaps.
# ---------------------------------------------------------------------------------------------


def _hessian(
    x: np.ndarray, masses: np.ndarray, nu: list[float], chosen: dict[int, np.ndarray] | None = None
) -> np.ndarray:
    """Return a Cartesian Hessian (Eh/A^2) whose projected frequencies are ``nu``.

    ``chosen`` maps a position in ``nu`` to the Cartesian displacement of that mode; each must be
    free of rigid motion and the chosen ones mutually orthogonal once mass weighted.
    """
    chosen = chosen or {}
    rigid = rigid_mode_basis(x.ravel(), masses, "auto")
    root = np.repeat(np.sqrt(masses), 3)
    picked = [root * d / np.linalg.norm(root * d) for d in chosen.values()]
    basis = np.linalg.qr(np.column_stack([rigid, *picked]), mode="complete")[0]
    complement = basis[:, rigid.shape[1] :]
    assert complement.shape[1] == len(nu)
    order = list(chosen) + [k for k in range(len(nu)) if k not in chosen]
    values = np.array([np.sign(nu[k]) * (nu[k] / CM1_PER_SQRT_EH_ANG2_AMU) ** 2 for k in order])
    weighted = complement @ np.diag(values) @ complement.T
    hessian: np.ndarray = weighted * np.outer(root, root)
    return (hessian + hessian.T) / 2.0


def _stretch_free(x: np.ndarray, masses: np.ndarray, a: int, b: int) -> np.ndarray:
    """Return the unit (a, b) stretch with amplitudes over the masses: no rigid motion."""
    xyz = np.reshape(x, (-1, 3))
    u = (xyz[b] - xyz[a]) / np.linalg.norm(xyz[b] - xyz[a])
    d = np.zeros_like(xyz)
    d[a], d[b] = -u / masses[a], u / masses[b]
    flat = d.ravel()
    return np.asarray(flat / np.linalg.norm(flat))


def test_modes_match() -> None:
    """``modes``' frequencies equal slice 31's and IRCVerifier's; q unit off rigid; d unit."""
    tool = _tool("measure_r23")
    symbols = ["O", "O", "H", "H"]
    x = np.array([[0.0, 0.0, 0.0], [1.45, 0.0, 0.0], [-0.3, 0.92, 0.1], [1.75, 0.2, 0.9]]).ravel()
    masses = tool.measure_r22.masses_of(symbols)
    nu = [-60.0, -40.0, 400.0, 900.0, 1300.0, 3600.0]
    hessian = _hessian(x, masses, nu)
    verifier = IRCVerifier(lambda: None, mode="frequencies")  # type: ignore[arg-type, return-value]
    expected = verifier._frequencies(x, hessian, masses).frequencies_cm1
    ours, q, d = tool.modes(x, hessian, masses)
    assert np.allclose(ours, expected, rtol=0.0, atol=1e-9)
    assert np.allclose(ours, tool.measure_r22.frequencies(x, hessian, masses), rtol=0.0, atol=1e-9)
    assert np.allclose(ours, nu, atol=1e-6)
    rigid = rigid_mode_basis(x, masses, "auto")
    assert np.allclose(np.linalg.norm(q, axis=0), 1.0)
    assert np.allclose(rigid.T @ q, 0.0, atol=1e-10)
    assert np.allclose(np.linalg.norm(d, axis=0), 1.0)
    for k in range(d.shape[1]):
        column = d[:, k]
        assert column[np.argmax(np.abs(column))] > 0.0


def test_overlap() -> None:
    """Pure stretch 1.0; H3 alone along Ru6->H3 0.707; perpendicular 0.0; shares sum to 1."""
    tool = _tool("measure_r23")
    symbols, xyz = _xyz(REPO / GEOMETRY)
    x = xyz.ravel()
    assert tool.overlap(x, tool.stretch(x, 6, 3), 6, 3) == pytest.approx(1.0, abs=1e-12)
    u = (xyz[3] - xyz[6]) / np.linalg.norm(xyz[3] - xyz[6])
    along = np.zeros_like(xyz)
    along[3] = u
    assert tool.overlap(x, along.ravel(), 6, 3) == pytest.approx(1 / np.sqrt(2), abs=1e-12)
    side = np.cross(u, [0.0, 0.0, 1.0])
    across = np.zeros_like(xyz)
    across[3] = side / np.linalg.norm(side)
    assert tool.overlap(x, across.ravel(), 6, 3) == pytest.approx(0.0, abs=1e-12)
    mixed = np.random.default_rng(3).normal(size=x.size)
    mixed /= np.linalg.norm(mixed)
    assert tool.shares(mixed).sum() == pytest.approx(1.0)
    top = tool.top_atoms(symbols, mixed)
    assert len(top) == 5 and [t[2] for t in top] == sorted((t[2] for t in top), reverse=True)
    assert top[0][2] == pytest.approx(tool.shares(mixed).max())
    assert tool.top_atoms(symbols, along.ravel())[0] == [3, "H", pytest.approx(1.0)]


# ---------------------------------------------------------------------------------------------
# The driver, with a stub calculator.
# ---------------------------------------------------------------------------------------------


class _Calculator:
    """Stands in for ``UMARuntimeCalculator``: records its construction and every state."""

    built: list[dict[str, Any]] = []
    seen: list[Any] = []
    hessian_ang2: np.ndarray | None = None
    method = "finite_difference"
    raises: Exception | None = None

    def __init__(self, **kwargs: Any) -> None:
        self.built.append(kwargs)
        self.model_name, self.task_name, self.device = kwargs["model_name"], "omol", "cuda"

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        self.seen.append(state)
        n = len(state.symbols)
        if self.raises is not None:
            raise self.raises
        assert hessian and self.hessian_ang2 is not None
        return EvalResult(
            energy_hartree=-1.0,
            forces_hartree_per_bohr=np.full((n, 3), 1e-4),
            hessian_hartree_per_bohr2=hessian_ang2_to_bohr2(self.hessian_ang2),
            hessian_method=self.method,
            hessian_max_asymmetry=0.0,
            fd_gradient_runs=6 * n,
        )


def _repo(repo: Path) -> None:
    """Copy slice 31's record and geometry, slice 30's fixture and the source to a scratch repo."""
    shutil.copytree(REPO / R22, repo / R22)
    shutil.copytree(REPO / f"{R21}/fixture", repo / f"{R21}/fixture")
    shutil.copytree(
        REPO / "src/eta_tsopt",
        repo / "src/eta_tsopt",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    tool = _tool("measure_r23")
    _Calculator.built, _Calculator.seen = [], []
    _Calculator.hessian_ang2, _Calculator.raises = None, None
    _Calculator.method = "finite_difference"
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool, "UMARuntimeCalculator", _Calculator)
    checkpoint = REF["calculator"]["checkpoint_sha256"]
    monkeypatch.setattr(tool.measure_r14, "checkpoint_sha256", lambda: checkpoint)
    monkeypatch.setattr(importlib.metadata, "version", lambda name: VERSIONS.get(name, "0"))
    tree = REF["eta_tsopt_tree_sha256"]
    tool._install_check = tool.measure_r22.install_check  # the real one, for the stale fault
    monkeypatch.setattr(tool.measure_r22, "install_check", lambda: tree)
    return tool


def _geometry() -> tuple[list[str], np.ndarray]:
    return _xyz(REPO / GEOMETRY)


def _far_ch(symbols: list[str], xyz: np.ndarray, n: int) -> list[tuple[int, int]]:
    """Return ``n`` C-H bonds on distinct carbons, the carbons farthest from Ru6 first."""
    pairs = []
    for a, b in sorted(covalent_graph(symbols, xyz.ravel())):
        kinds = {symbols[a]: a, symbols[b]: b}
        if set(kinds) == {"C", "H"}:
            pairs.append((kinds["C"], kinds["H"]))
    pairs.sort(key=lambda p: -float(np.linalg.norm(xyz[p[0]] - xyz[6])))
    picked: list[tuple[int, int]] = []
    for c, h in pairs:
        if c not in {p[0] for p in picked}:
            picked.append((c, h))
    return picked[:n]


def _twist(tool: ModuleType, k: int = 0) -> np.ndarray:
    """Return a rigid-free motion of atoms far from Ru6 (the k-th farthest C-H)."""
    symbols, xyz = _geometry()
    c, h = _far_ch(symbols, xyz, k + 1)[k]
    return _stretch_free(xyz.ravel(), tool.measure_r22.masses_of(symbols), c, h)


def _along(tool: ModuleType, a: int, b: int, target: float) -> np.ndarray:
    """Return a unit rigid-free mode whose Cartesian overlap with the (a, b) stretch is target."""
    symbols, xyz = _geometry()
    x = xyz.ravel()
    part = _stretch_free(x, tool.measure_r22.masses_of(symbols), a, b)
    alpha = target / tool.overlap(x, part, a, b)
    mode = alpha * part + np.sqrt(1.0 - alpha**2) * _twist(tool)
    return np.asarray(mode / np.linalg.norm(mode))


def _spec_hessian(
    tool: ModuleType, nu: list[float] | None = None, chosen: dict[int, np.ndarray] | None = None
) -> np.ndarray:
    symbols, xyz = _geometry()
    nu = list(REF["freq"]["frequencies_cm1"]) if nu is None else nu
    chosen = {0: _twist(tool)} if chosen is None else chosen
    return _hessian(xyz.ravel(), tool.measure_r22.masses_of(symbols), nu, chosen)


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
    assert tool.main(["--item", "me-mode"]) == 2
    assert capsys.readouterr().out == "MEASURE me-mode ru_ins_ch3 REFUSED reason=exists\n"
    assert existing.read_text() == '{"status": "started"}'
    assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    for bad in (["--other"], ["--item", "me-uma"], ["--item", "me-mode", "--report"], []):
        assert tool.main(bad) == 2


def _restamp(tool: ModuleType, monkeypatch: pytest.MonkeyPatch, repo: Path, rel: str) -> None:
    """Record a changed file's new sha256 as the literal, so only the named check refuses it."""
    digest = hashlib.sha256((repo / rel).read_bytes()).hexdigest()
    monkeypatch.setitem(tool.SHA256, rel, digest)


def _fault(tmp_path: Path, tool: ModuleType, monkeypatch: pytest.MonkeyPatch, fault: str) -> str:
    """Plant one fault; return the reason the input check must give."""
    if fault in ("geometry_sha256", "graph"):
        symbols, xyz = _xyz(tmp_path / GEOMETRY)
        if fault == "graph":
            away = (xyz[3] - xyz[6]) / np.linalg.norm(xyz[3] - xyz[6])
            xyz[3] = xyz[3] + 1.0 * away
        else:
            xyz[10] += 1e-4
        _write_xyz(tmp_path / GEOMETRY, symbols, xyz)
        if fault == "graph":
            _restamp(tool, monkeypatch, tmp_path, GEOMETRY)
            return "graph"
        return f"sha256:{GEOMETRY}"
    if fault in ("reference_sha256", "reference"):
        record = _json(tmp_path / REFERENCE)
        record["verdict"] = "FAIL:imaginary" if fault == "reference" else record["verdict"]
        (tmp_path / REFERENCE).write_text(json.dumps(record))
        if fault == "reference":
            _restamp(tool, monkeypatch, tmp_path, REFERENCE)
            return "reference"
        return f"sha256:{REFERENCE}"
    if fault == "stale_install":
        monkeypatch.setattr(tool.measure_r22, "install_check", tool._install_check)
        copy = tmp_path / "installed" / "eta_tsopt"
        shutil.copytree(
            REPO / "src/eta_tsopt", copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        with (copy / "units.py").open("a") as handle:
            handle.write("# stale\n")
        monkeypatch.setattr(tool.measure_r22, "package_dir", lambda: copy)
        return "stale_install"
    if fault == "tree_changed":
        monkeypatch.setattr(tool.measure_r22, "install_check", lambda: "0" * 64)
        return "tree_changed"
    if fault == "calculator_differs":
        monkeypatch.setattr(tool.measure_r14, "checkpoint_sha256", lambda: "cd" * 32)
        return "calculator_differs"
    if fault == "fairchem":
        versions = {**VERSIONS, "fairchem-core": "2.25.0"}
        monkeypatch.setattr(importlib.metadata, "version", lambda name: versions[name])
        return "version:fairchem-core"

    def refuse(**kwargs: Any) -> Any:
        raise RuntimeError("no CUDA device")

    monkeypatch.setattr(tool, "UMARuntimeCalculator", refuse)
    return "calculator_unavailable:no CUDA device"


FAULTS = [
    "geometry_sha256",
    "reference_sha256",
    "graph",
    "reference",
    "stale_install",
    "tree_changed",
    "calculator_differs",
    "fairchem",
    "calculator",
]


@pytest.mark.parametrize("fault", FAULTS)
def test_input_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fault: str,
) -> None:
    """Each planted fault gives exit 4, its reason and nothing written; no Hessian is taken."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    reason = _fault(tmp_path, tool, monkeypatch, fault)
    assert tool.main(["--item", "me-mode"]) == 4
    assert capsys.readouterr().out == f"MEASURE me-mode ru_ins_ch3 INPUT reason={reason}\n"
    assert not (tmp_path / OUT).exists()
    assert _Calculator.seen == []


def _run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, hessian: np.ndarray
) -> tuple[ModuleType, dict[str, Any]]:
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _Calculator.hessian_ang2 = hessian
    assert tool.main(["--item", "me-mode"]) == 0
    return tool, _json(tmp_path / RUN_DIR / "run.json")


def _shifted(k: int, by: float) -> list[float]:
    nu = list(REF["freq"]["frequencies_cm1"])
    nu[k] += by
    return nu


REPRO = ["shift_one", "shift_soft", "second_soft", "below_cutoff"]


@pytest.mark.parametrize("case", ["same", *REPRO])
def test_reproduction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    """The reference spectrum reproduces; a 1.5 cm-1 shift, a second soft or a -60 does not."""
    tool = _tool("measure_r23")
    nu = list(REF["freq"]["frequencies_cm1"])
    chosen = {0: _twist(tool)}
    if case == "shift_one":
        nu = _shifted(140, 1.5)  # the top mode: no neighbour to reorder past
    if case == "shift_soft":
        nu = _shifted(0, 1.5)
    if case == "second_soft":
        nu[1] = -nu[1]
        chosen = {0: _twist(tool), 1: _twist(tool, 1)}
    if case == "below_cutoff":
        nu = sorted([-60.0, *nu[:1], *nu[2:]])
        chosen = {1: _twist(tool)}
    _, run = _run(tmp_path, monkeypatch, _spec_hessian(tool, nu, chosen))
    repro = run["reproduction"]
    assert set(repro) == {
        "max_abs_dev_cm1",
        "soft_dev_cm1",
        "n_modes",
        "n_imaginary",
        "n_soft",
        "tolerance_cm1",
        "reproduced",
    }
    assert repro["tolerance_cm1"] == 1.0 and repro["n_modes"] == [141, 141]
    assert run["character"], "the soft modes are recorded"
    if case == "same":
        assert repro["reproduced"] is True and run["verdict"] == "PASS"
        assert repro["max_abs_dev_cm1"] < 1e-6 and repro["soft_dev_cm1"] < 1e-6
        assert all(c["judged"] for c in run["character"])
        return
    assert repro["reproduced"] is False
    assert run["verdict"] == "FAIL:not_reproduced"
    assert run["checks"] == {
        "finite_difference": True,
        "reproduced": False,
        "not_along_contact": True,
    }
    assert all(c["judged"] is False for c in run["character"])
    if case in ("shift_one", "shift_soft"):
        assert repro["max_abs_dev_cm1"] == pytest.approx(1.5, abs=1e-6)
    if case == "shift_soft":
        assert repro["soft_dev_cm1"] == pytest.approx(1.5, abs=1e-6)
    if case == "second_soft":
        assert repro["n_soft"] == [2, 1] and len(run["character"]) == 2
    if case == "below_cutoff":
        assert repro["n_imaginary"] == [1, 0]


VERDICTS = [
    ("twist", "PASS"),
    ("ru6_h3", "FAIL:along_contact"),
    ("ru6_c0", "FAIL:along_contact"),
    ("analytic", "FAIL:hessian_method"),
]


@pytest.mark.parametrize(("case", "verdict"), VERDICTS)
def test_verdicts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, verdict: str) -> None:
    """Each verdict from a spy Hessian built from chosen modes; every item 2-4 field is written."""
    tool = _tool("measure_r23")
    mode = {
        "ru6_h3": lambda: _along(tool, 6, 3, 0.35),
        "ru6_c0": lambda: _along(tool, 6, 0, 0.35),
    }.get(case, lambda: _twist(tool))()
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _Calculator.hessian_ang2 = _spec_hessian(tool, chosen={0: mode})
    if case == "analytic":
        _Calculator.method = "analytic"
    assert tool.main(["--item", "me-mode"]) == 0
    directory = tmp_path / RUN_DIR
    run = _json(directory / "run.json")
    assert (run["item"], run["rxn"], run["status"], run["exit"]) == (
        "me-mode",
        "ru_ins_ch3",
        "finished",
        0,
    )
    assert run["verdict"] == run["outcome"] == verdict
    assert set(run["checks"]) == {"finite_difference", "reproduced", "not_along_contact"}
    assert run["checks"]["reproduced"] is True
    assert "relax" not in run
    freq = run["freq"]
    assert freq["n_modes"] == 141 and freq["n_imaginary"] == 0
    assert freq["soft_negative_cm1"] == pytest.approx(REF["freq"]["soft_negative_cm1"], abs=1e-6)
    assert freq["at_stationary_point"] is True
    assert freq["hessian_method"] == ("analytic" if case == "analytic" else "finite_difference")
    assert run["gradient"]["reference_relax_gradient_max"] == REF["relax"]["gradient_max"]
    assert run["stages"]["freq"]["hess_calls"] == 1 and set(run["stages"]) == {"freq"}
    (soft,) = run["character"]
    assert soft["freq_cm1"] == pytest.approx(REF["freq"]["soft_negative_cm1"][0], abs=1e-6)
    assert set(soft["overlap"]) == {"Ru6-H3", "Ru6-C0"}
    assert set(soft["overlap_info"]) == {"C0-H3", "Ru6-C1", "C0-C7"}
    assert set(soft["overlap_mass_weighted"]) == {"Ru6-H3", "Ru6-C0"}
    assert len(soft["top_atoms"]) == 5 and soft["judged"] is True
    if case == "ru6_h3":
        assert soft["overlap"]["Ru6-H3"] == pytest.approx(0.35, abs=1e-6)
    if case == "ru6_c0":
        assert soft["overlap"]["Ru6-C0"] == pytest.approx(0.35, abs=1e-6)
    if case in ("twist", "analytic"):
        assert max(soft["overlap"].values()) < 1e-9 and soft["along_contact"] is False
        assert soft["share_ru6_c0_h3"] < 1e-12
        symbols, xyz = _geometry()
        c, h = _far_ch(symbols, xyz, 1)[0]
        assert {soft["top_atoms"][0][0], soft["top_atoms"][1][0]} == {c, h}
    else:
        assert soft["along_contact"] is True
    assert (directory / "history.json").is_file()
    assert sorted(p.name for p in directory.iterdir()) == ["history.json", "run.json"]
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def test_hessian_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A Hessian that raises a calculator error is recorded with exit 1 and no ``freq``."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _Calculator.raises = CalculatorRunError("boom")
    assert tool.main(["--item", "me-mode"]) == 1
    run = _json(tmp_path / RUN_DIR / "run.json")
    assert (run["status"], run["exit"], run["outcome"]) == ("finished", 1, "calculator_error")
    assert run["error"] == "boom"
    assert "freq" not in run and "verdict" not in run and "character" not in run


def test_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Recorded settings are ``settings_r23()``: slice 31's entries, no minimiser, a mode block."""
    tool = _tool("measure_r23")
    hessian = _spec_hessian(tool)
    tool, run = _run(tmp_path, monkeypatch, hessian)
    settings = run["settings"]
    assert settings == json.loads(json.dumps(tool.settings_r23()))
    uma = tool.measure_r22.settings_uma()
    for name in ("UMARuntimeCalculator", "Molecule", "Objective", "freq"):
        assert json.dumps(settings[name], sort_keys=True) == json.dumps(
            json.loads(json.dumps(uma[name])), sort_keys=True
        )
    assert not [k for k in settings if "Minimizer" in k or "Internals" in k]
    assert set(settings) == {
        "UMARuntimeCalculator",
        "Molecule",
        "Objective",
        "freq",
        "mode",
        "me-mode",
    }
    mode = settings["mode"]
    assert {k: v["value"] for k, v in mode.items()} == {
        "projection": "cartesian",
        "threshold": 0.30,
        "contacts": [[6, 3], [6, 0]],
        "info_contacts": [[0, 3], [6, 1], [0, 7]],
        "reproduce_tol_cm1": 1.0,
        "top_atoms": 5,
    }
    assert all(v["source"] == "measurement" and v["why"] for v in mode.values())
    assert _Calculator.built == [
        {"model_name": "uma-s-1p2p1", "task_name": "omol", "device": "cuda", "checkpoint": None}
    ]
    # One Hessian at the geometry as read, at charge 1 and multiplicity 1; no relax.
    assert len(_Calculator.seen) == 1
    (state,) = _Calculator.seen
    assert (state.charge, state.spin_multiplicity) == (1, 1)
    assert np.allclose(np.array(state.coordinates), _geometry()[1], rtol=0.0, atol=1e-12)
    assert run["electronic_state"] == REF["electronic_state"]
    assert run["calculator"] == REF["calculator"]
    assert run["eta_tsopt_tree_sha256"] == REF["eta_tsopt_tree_sha256"]
    assert run["command"] == ["python", f"{CORES}/tools/measure_r23.py", "--item", "me-mode"]
    assert run["reference"] == {"run": REFERENCE, "sha256": REFERENCE_SHA256, "verdict": "PASS"}
    assert run["condition"] == tool.CONDITION and "fail below -50" in run["condition"]
    assert run["inputs"] == {
        GEOMETRY: GEOMETRY_SHA256,
        REFERENCE: REFERENCE_SHA256,
        P_RUN: tool.measure_r22.SHA256[P_RUN],
        FIXTURE: tool.measure_r22.SHA256[FIXTURE],
    }
    assert run["xtb_version"] is None


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named and exits 1; the block is stable and the reading is kept."""
    tool = _tool("measure_r23")
    hessian = _spec_hessian(tool)
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_R23.md"
    assert tool.main(["--report"]) == 1
    text = page.read_text()
    assert text.startswith(tool.TITLE + "\n") and "MEASURE me-mode missing" in text
    page.write_text(text + "\n## Reading\n\nkept  \n")
    _Calculator.hessian_ang2 = hessian
    assert tool.main(["--item", "me-mode"]) == 0
    assert tool.main(["--report"]) == 0
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    assert "MEASURE me-mode ru_ins_ch3 exit=0 stop=completed outcome=PASS" in text
    assert "  freq.frequencies_cm1=141" in text
    assert "MEASURE me-mode missing" not in text
    capsys.readouterr()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_tools_unchanged(path: str) -> None:
    """Item 0's "No edit" files have the blob ids they have at slice 32's Start."""
    assert _git("rev-parse", f"{START}:{path}") == _git("hash-object", path)


@pytest.mark.parametrize("path", R32_EDITABLE)
def test_changed_only_by_r32_slices(path: str) -> None:
    """``path`` at this Start is as at slice 34's Start; only R32 slices changed it (R34)."""
    assert _git("rev-parse", f"{START}:{path}") == _git("rev-parse", f"d57b3d8:{path}")
    subjects = _git("log", "--format=%s", "d57b3d8..HEAD", "--", path).splitlines()
    assert all(subject.endswith(R32_TAGS) for subject in subjects), subjects
    assert _git("hash-object", path) == _git("rev-parse", f"HEAD:{path}")


def test_frozen_records_unchanged() -> None:
    """``git diff --exit-code <Start> -- measure-r21 measure-r22`` holds."""
    done = subprocess.run(
        [
            "git",
            "diff",
            "--exit-code",
            "--quiet",
            START,
            "--",
            f"{CORES}/measure-r21",
            f"{CORES}/measure-r22",
        ],
        cwd=REPO,
        check=False,
    )
    assert done.returncode == 0


def test_committed_run() -> None:
    """A tracked run.json under measure-r23 is finished and whole; no tracked home path.

    At ``<tools>`` no run is committed yet, so the run checks hold vacuously there.
    """
    listed = _git("ls-files", OUT).split()
    for rel in listed:
        assert not HOME_PATH.search((REPO / rel).read_text()), rel
    rel = f"{RUN_DIR}/run.json"
    if rel in listed:
        run = _json(REPO / rel)
        assert (run["item"], run["status"]) == ("me-mode", "finished"), rel
        state = run["electronic_state"]
        assert (state["charge"], state["multiplicity"]) == (1, 1), rel
        assert run["calculator"] == REF["calculator"], rel
        assert {"reference", "condition"} <= set(run), rel
        if run["outcome"] in ("calculator_error", "coordinate_error"):
            assert "error" in run, rel
        else:
            assert {"freq", "reproduction", "character", "checks", "verdict"} <= set(run), rel
