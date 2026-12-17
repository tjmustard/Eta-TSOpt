"""The R14 builder and drivers (release-0.7.0 slice 24). No GFN2 and no UMA."""

import hashlib
import importlib.metadata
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

from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.opt.minimize import GeodesicMinimizer

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
TOOLS = REPO / CORES / "tools"
OUT = f"{CORES}/measure-r14"
C7ME = f"{OUT}/ru-c7me/fixture"
RC_DIR = f"{OUT}/ru-c7me/relax"
U4_DIR = f"{OUT}/4u-pt-uma/pt_oa_sih"
SOURCE = "tests/data/metal/ru_22_form/H"
FROZEN_AT = "83c772e"
RUN_GOLDEN = (
    "C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru",
    "C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru",
)
KEY_GOLDEN = (
    "C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru",
    "C_sp2_cn3--forming:ring4--C_sp2_cn3@Ru",
    "C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3--C_sp2_cn3@Ru",
    "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3@Ru",
)
FROZEN = (
    f"{CORES}/tools/measure_report.py",
    f"{CORES}/tools/measure_2r.py",
    # run_metal.py left this tuple in slice 28 (R18): the snapshot resolver edits it by design.
)
# Paths the R32 slices (34, 38-47) edit (R26, R27, R34): they left FROZEN; only those
# slices' commits may change them.
R32_EDITABLE = (
    f"{CORES}/tools/band_guess.py",
    f"{CORES}/tools/make_metal_fixtures.py",
    "tests/unit/test_metal_fixtures.py",
    "tests/unit/test_measure.py",
    "tests/unit/test_measure_2r.py",
    f"{CORES}/tools/measure.py",
)
R32_TAGS = ("(OPR.0.7.0.34)", *(f"(OPR.0.7.0.{n})" for n in range(38, 48)))
# Built from parts so this file does not match its own homescan.
HOME_PATH = re.compile("/(?:ho" + "me|Users)/[A-Za-z0-9_.-]+|" + r"\.ca" + "che/fairchem")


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


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _write_xyz(path: Path, symbols: list[str], x: np.ndarray) -> None:
    rows = [f"{s} {a:.8f} {b:.8f} {c:.8f}" for s, (a, b, c) in zip(symbols, x, strict=True)]
    path.write_text("\n".join([str(len(symbols)), "t", *rows]) + "\n")


def _volume(x: np.ndarray, tip: int) -> float:
    return float((x[6] - x[7]) @ np.cross(x[0] - x[7], x[tip] - x[7]))


# ---------------------------------------------------------------------------------------------
# The builder and its committed output.
# ---------------------------------------------------------------------------------------------


def test_c7me_regenerates(tmp_path: Path) -> None:
    """``build_ru_c7me.py --out`` gives the committed bytes, twice."""
    builder = _tool("build_ru_c7me")
    for name in ("a", "b"):
        assert builder.main(["--out", str(tmp_path / name)]) == 0
        for written in (tmp_path / name).iterdir():
            assert written.read_bytes() == (REPO / C7ME / written.name).read_bytes(), written.name
        assert len(list((tmp_path / name).iterdir())) == len(list((REPO / C7ME).iterdir())) == 5


def _ends() -> dict[str, tuple[list[str], np.ndarray]]:
    return {n: _xyz(REPO / C7ME / f"{n}.xyz") for n in ("r_run", "r_key", "p_run", "p_key")}


def test_c7me_graphs() -> None:
    """Item 1's four assertions on the committed files, against the literal goldens."""
    ends = _ends()
    originals = {n: _xyz(REPO / SOURCE / f"{n}.xyz") for n in ends}
    for name, (symbols, x) in ends.items():
        h_symbols, h_x = originals[name]
        expected = covalent_graph(h_symbols, h_x) | {(8, 48), (8, 49), (8, 50)}
        assert symbols[8] == "C" and len(symbols) == 51
        assert covalent_graph(symbols, x) == expected, name
    run = diff_reactant_product(ends["r_run"][0], ends["r_run"][1], ends["p_run"][1])
    assert {(tuple(sorted(b.primitive.atoms)), b.action) for b in run.bonds} == {
        ((0, 7), "forming"),
        ((0, 6), "breaking"),
    }
    assert len(run.bonds) == 2
    assert sorted(p.key for p in run.bonds + run.angles + run.dihedrals) == sorted(RUN_GOLDEN)
    key = diff_reactant_product(ends["r_key"][0], ends["r_key"][1], ends["p_key"][1])
    assert sorted(p.key for p in key.bonds + key.angles + key.dihedrals) == sorted(KEY_GOLDEN)
    assert (REPO / C7ME / "p_key.xyz").read_bytes() == (REPO / C7ME / "p_run.xyz").read_bytes()


def test_c7me_indices_kept() -> None:
    """Atoms 0-47 keep their symbols (but 8) and coordinates (but 8, and 9 in p_run)."""
    for name, (symbols, x) in _ends().items():
        h_symbols, h_x = _xyz(REPO / SOURCE / f"{name}.xyz")
        assert symbols[:48] == [*h_symbols[:8], "C", *h_symbols[9:]]
        assert symbols[48:] == ["H", "H", "H"]
        moved = {8, 9} if name.startswith("p_") else {8}
        same = [i for i in range(48) if i not in moved]
        assert np.allclose(x[same], h_x[same], atol=1e-7), name
        assert not np.allclose(x[8], h_x[8], atol=1e-3)


def test_c7me_stereo() -> None:
    """The methyl is anti to the carbene carbon in the product, in plane in the reactant."""
    symbols, p = _xyz(REPO / C7ME / "p_run.xyz")
    record = _json(REPO / C7ME / "fixture.json")
    c16 = record["stereo"]["carbene"]
    assert symbols[c16] == "C" and (6, c16) in covalent_graph(symbols, p)
    assert np.linalg.norm(p[8] - p[c16]) > np.linalg.norm(p[9] - p[c16])
    assert _volume(p, 8) < 0
    assert abs(_volume(_xyz(REPO / C7ME / "r_run.xyz")[1], 8)) < 1e-6
    assert record["stereo"] == {
        "rule": "methyl anti to the NHC in the product",
        "carbene": c16,
        "anti_from_h": 9,
        "syn_from_h": 8,
    }


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _repo(repo: Path) -> None:
    """Copy the committed ends and the Pt fixture into a scratch repository."""
    shutil.copytree(REPO / C7ME, repo / C7ME)
    shutil.copytree(REPO / "tests/data/metal/pt_oa_sih/H", repo / "tests/data/metal/pt_oa_sih/H")


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    tool = _tool("measure_r14")
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: SimpleNamespace())
    monkeypatch.setattr(tool.measure, "xtb_version_line", lambda: "xtb version (test)")
    return tool


class _Calculator:
    """Stands in for ``UMARuntimeCalculator``: records its construction."""

    built: list[dict[str, Any]] = []

    def __init__(self, **kwargs: Any) -> None:
        self.built.append(kwargs)
        self.model_name, self.task_name, self.device = kwargs["model_name"], "omol", "cuda"


def _uma(tool: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    _Calculator.built = []
    monkeypatch.setattr(tool, "UMARuntimeCalculator", _Calculator)
    monkeypatch.setattr(tool, "checkpoint_sha256", lambda: "ab" * 32)
    monkeypatch.setattr(importlib.metadata, "version", lambda name: f"{name}-test")


def _relax_spy(
    monkeypatch: pytest.MonkeyPatch, ends: list[np.ndarray], converged: bool = True
) -> list[np.ndarray]:
    """Replace the minimisation: it returns the given geometries in order; no calculator call."""
    starts: list[np.ndarray] = []

    def minimize(self: Any, objective: Any, x0: Any) -> Any:
        starts.append(np.array(x0))
        return SimpleNamespace(
            x=ends[len(starts) - 1].ravel(),
            converged=converged,
            gradient_max=0.5 if not converged else 1e-4,
            energy_eh=-1.0,
            n_grad_calls=7,
            diagnostics={
                "stop_reason": "converged" if converged else "max_steps",
                "n_steps": 3,
                "n_rejected": 0,
                "trust_radius_initial": 0.15,
                "trust_radius_final": 0.15,
            },
        )

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    return starts


def _committed() -> tuple[np.ndarray, np.ndarray]:
    return _xyz(REPO / C7ME / "r_run.xyz")[1], _xyz(REPO / C7ME / "p_run.xyz")[1]


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """For each item, an existing run.json: exit 2, byte-identical, no calculator."""
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    monkeypatch.setattr(tool, "UMARuntimeCalculator", lambda **kw: pytest.fail("a calculator"))
    for item, directory, rxn in (("rc", RC_DIR, "ru_22_form_c7me"), ("4u", U4_DIR, "pt_oa_sih")):
        existing = tmp_path / directory / "run.json"
        existing.parent.mkdir(parents=True)
        existing.write_text('{"status": "started"}')
        assert tool.main(["--item", item]) == 2
        assert capsys.readouterr().out == f"MEASURE {item} {rxn} REFUSED reason=exists\n"
        assert existing.read_text() == '{"status": "started"}'
        assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    assert tool.main(["--other"]) == 2 and tool.main(["--item", "x"]) == 2


@pytest.mark.parametrize("fault", ["element", "bond", "sha256"])
def test_input_check_rc(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fault: str,
) -> None:
    """A swapped element, a broken N29-H40 start bond, a hand-edited input: exit 4, nothing."""
    _repo(tmp_path)
    path = tmp_path / C7ME / "r_run.xyz"
    symbols, x = _xyz(path)
    if fault == "element":
        symbols[6] = "Os"
        _write_xyz(path, symbols, x)
    elif fault == "bond":
        x[40] = x[29] + 3.0 * (x[40] - x[29]) / np.linalg.norm(x[40] - x[29])
        _write_xyz(path, symbols, x)
        record = _json(tmp_path / C7ME / "fixture.json")
        record["outputs"]["r_run.xyz"] = hashlib.sha256(path.read_bytes()).hexdigest()
        (tmp_path / C7ME / "fixture.json").write_text(json.dumps(record))
    else:
        x[0] += 1e-4
        _write_xyz(path, symbols, x)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    assert tool.main(["--item", "rc"]) == 4
    assert "MEASURE rc ru_22_form_c7me INPUT reason=" in capsys.readouterr().out
    assert not (tmp_path / OUT / "ru-c7me/relax").exists()


def _verdict_ends(case: str) -> tuple[np.ndarray, np.ndarray]:
    r, p = (a.copy().reshape(-1, 3) for a in _committed())
    if case == "proton_moved_r":
        r[40] = r[7] + 1.09 * (r[40] - r[7]) / np.linalg.norm(r[40] - r[7])
    elif case == "proton_moved_p":
        p[40] = p[6] + 1.5 * (p[40] - p[6]) / np.linalg.norm(p[40] - p[6])
    elif case == "diff":
        p[48] = p[6] + 1.7 * (p[48] - p[6]) / np.linalg.norm(p[48] - p[6])
    return r, p


@pytest.mark.parametrize(
    ("case", "verdict"),
    [
        ("pass", "PASS"),
        ("proton_moved_r", "FAIL:proton_moved_r+diff"),
        ("proton_moved_p", "FAIL:proton_moved_p+diff"),
        ("diff", "FAIL:diff"),
    ],
)
@pytest.mark.parametrize("converged", [True, False])
def test_rc_verdicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, verdict: str, converged: bool
) -> None:
    """Each verdict, from a spied relax; an unconverged end keeps it and says so."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    ends = list(_verdict_ends(case))
    starts = _relax_spy(monkeypatch, ends, converged)
    assert tool.main(["--item", "rc"]) == 0
    directory = tmp_path / RC_DIR
    run = _json(directory / "run.json")
    assert (run["item"], run["status"], run["exit"]) == ("rc", "finished", 0)
    assert run["verdict"] == run["outcome"] == verdict
    assert run["stop_reason"] == ("converged/converged" if converged else "max_steps/max_steps")
    assert [s.tolist() for s in starts] == [a.ravel().tolist() for a in _committed()]
    assert {"relax", "relaxed_diff", "checks", "stages", "counts", "wall_s", "settings"} <= set(run)
    assert set(run["checks"]) == {"n29_h40_r", "n29_h40_p", "diff_exact"}
    assert run["checks"]["n29_h40_r"] is (case != "proton_moved_r")
    assert run["checks"]["n29_h40_p"] is (case != "proton_moved_p")
    # A proton that moves in one end only also puts N29-H40 or M-H into the relaxed diff.
    assert run["checks"]["diff_exact"] is (case == "pass")
    for end in ("r", "p"):
        record = run["relax"][end]
        assert record["converged"] is converged
        assert {"start", "relaxed", "graph_changes", "stop_reason", "gradient_max"} <= set(record)
        assert set(record["relaxed"]) >= {"n29_h40", "c7_h40", "ru6_h40", "h40_nearest_heavy"}
        assert (directory / f"{end}_relaxed.xyz").is_file()
    assert run["relaxed_diff"]["bonds"] and run["relaxed_diff"]["keys"]
    assert set(run["stages"]) == {"relax_r", "relax_p"}
    assert (directory / "history.json").is_file()
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def test_rc_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every value is a default; the record holds the calculator, the molecule and the relax."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _relax_spy(monkeypatch, list(_verdict_ends("pass")))
    assert tool.main(["--item", "rc"]) == 0
    settings = _json(tmp_path / RC_DIR / "run.json")["settings"]
    assert set(settings) == {
        "XTBCliCalculator",
        "Molecule",
        "Objective",
        "GeodesicInternals",
        "GeodesicMinimizer",
    }
    minimizer = settings["GeodesicMinimizer"]
    assert minimizer["max_steps"]["value"] == 200 and minimizer["trust_radius"]["value"] == 0.15
    assert all(
        row["source"] != "measurement" for rows in settings.values() for row in rows.values()
    )


def test_4u_calculator_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A construction failure: exit 4, the INPUT line, nothing written."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)

    def refuse(**kwargs: Any) -> None:
        raise CalculatorUnavailableError("device 'cuda' requested but CUDA is not available")

    monkeypatch.setattr(tool, "UMARuntimeCalculator", refuse)
    monkeypatch.setattr(tool.measure, "item4", lambda *a: pytest.fail("item 4 ran"))
    assert tool.main(["--item", "4u"]) == 4
    out = capsys.readouterr().out
    assert out.startswith("MEASURE 4u pt_oa_sih INPUT reason=calculator_unavailable:")
    assert "CUDA" in out
    assert not (tmp_path / OUT / "4u-pt-uma").exists()


def _item4_spy(tool: ModuleType, monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    calls: list[Any] = []

    def item4(run: Any, calculator: Any) -> Any:
        calls.append((run, calculator))
        return {"distances": {"set": {}}}, "converged", "stays", False

    monkeypatch.setattr(tool.measure, "item4", item4)
    return calls


def test_4u_runs_item4_unchanged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The driver calls ``measure.item4`` once, on item 4's pt_oa_sih Run and the 4u directory."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _uma(tool, monkeypatch)
    calls = _item4_spy(tool, monkeypatch)
    assert tool.main(["--item", "4u"]) == 0
    assert len(calls) == 1
    run, calculator = calls[0]
    assert (run.item, run.rxn, run.directory) == (4, "pt_oa_sih", tmp_path / U4_DIR)
    assert isinstance(calculator, tool.StageRecorder)
    assert _Calculator.built == [
        {"model_name": "uma-s-1p2p1", "task_name": "omol", "device": "cuda", "checkpoint": None}
    ]
    record = _json(tmp_path / U4_DIR / "run.json")
    assert (record["item"], record["rxn"], record["status"]) == ("4u", "pt_oa_sih", "finished")
    assert record["outcome"] == "stays" and record["xtb_version"] is None


def test_4u_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Item 4's settings with the calculator replaced, plus the 4u block; no path anywhere."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    _uma(tool, monkeypatch)
    _item4_spy(tool, monkeypatch)
    assert tool.main(["--item", "4u"]) == 0
    record = _json(tmp_path / U4_DIR / "run.json")
    settings = record["settings"]
    base = json.loads(json.dumps(tool.measure.settings_record(4)))
    base.pop("XTBCliCalculator")
    uma = settings.pop("UMARuntimeCalculator")
    block = settings.pop("4u")
    assert settings == base
    assert uma["model_name"]["value"] == "uma-s-1p2p1" and uma["model_name"]["source"] == "default"
    assert uma["task_name"]["value"] == "omol" and uma["task_name"]["source"] == "default"
    assert uma["device"] == {
        "value": "cuda",
        "source": "measurement",
        "why": "the level would run on the GPU in a gate; R14 part 1 section 1",
    }
    assert uma["checkpoint"]["value"] is None and uma["checkpoint"]["source"] == "default"
    assert uma["_INFERENCE_SETTINGS"]["value"] == "high-precision"
    assert uma["_FD_STEP_BOHR"]["value"] == 0.005
    assert block["calculator"]["source"] == "measurement" and "A: UMA test first" in str(block)
    calculator = record["calculator"]
    assert re.fullmatch(r"[0-9a-f]{64}", calculator["checkpoint_sha256"])
    assert {calculator["model_name"], calculator["task_name"], calculator["device"]} == {
        "uma-s-1p2p1",
        "omol",
        "cuda",
    }
    assert calculator["inference_settings"] == "high-precision"
    assert calculator["fairchem_core_version"] and calculator["torch_version"]
    assert not HOME_PATH.search(json.dumps(record)) and str(tmp_path) not in json.dumps(record)


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named and exits 1; the block is stable and the reading is kept."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_R14.md"
    assert tool.main(["--report"]) == 1
    text = page.read_text()
    assert text.startswith(tool.TITLE)
    assert "MEASURE rc missing" in text and "MEASURE 4u missing" in text
    page.write_text(text + "\n## Reading\n\nkept  \n")
    _relax_spy(monkeypatch, list(_verdict_ends("pass")))
    _uma(tool, monkeypatch)
    _item4_spy(tool, monkeypatch)
    assert tool.main(["--item", "rc"]) == 0 and tool.main(["--report"]) == 1
    assert "MEASURE rc missing" not in page.read_text()
    assert tool.main(["--item", "4u"]) == 0 and tool.main(["--report"]) == 0
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    assert "MEASURE rc ru_22_form_c7me exit=0 stop=converged/converged outcome=PASS" in text
    assert "MEASURE 4u pt_oa_sih exit=0 stop=converged outcome=stays" in text
    capsys.readouterr()


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_tools_unchanged(path: str) -> None:
    """Slice 21's and 22's tools and tests, and the fixture and band tools, are byte-identical."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()

    assert git("rev-parse", f"{FROZEN_AT}:{path}") == git("hash-object", path)


@pytest.mark.parametrize("path", R32_EDITABLE)
def test_changed_only_by_r32_slices(path: str) -> None:
    """``path`` at this Start is as at slice 34's Start; only R32 slices changed it (R34)."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
        ).stdout.strip()

    assert git("rev-parse", f"{FROZEN_AT}:{path}") == git("rev-parse", f"d57b3d8:{path}")
    subjects = git("log", "--format=%s", "d57b3d8..HEAD", "--", path).splitlines()
    assert all(subject.endswith(R32_TAGS) for subject in subjects), subjects
    assert git("hash-object", path) == git("rev-parse", f"HEAD:{path}")


def test_committed_runs() -> None:
    """Each tracked run.json under the R14 directory is finished; no tracked file holds a path.

    At ``<tools>`` nothing but the fixture is committed, so the run checks hold vacuously.
    """
    listed = subprocess.run(
        ["git", "ls-files", OUT], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split()
    for rel in listed:
        assert not HOME_PATH.search((REPO / rel).read_text()), rel
    for rel, item in ((f"{RC_DIR}/run.json", "rc"), (f"{U4_DIR}/run.json", "4u")):
        if rel in listed:
            run = _json(REPO / rel)
            assert (run["item"], run["status"]) == (item, "finished"), rel
