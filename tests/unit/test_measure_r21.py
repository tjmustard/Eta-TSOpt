"""The R21 builder and driver (release-0.7.0 slice 30). No GFN2: the relax is a spy."""

import hashlib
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

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.opt.minimize import GeodesicMinimizer
from eta_tsopt.types import EvalResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
TOOLS = REPO / CORES / "tools"
OUT = f"{CORES}/measure-r21"
SOURCE = "tests/data/metal/ru_22_form/H"
ENDS = ("r_run", "r_key", "p_run", "p_key")
# Item -> (rxn, directory, c7, atom 8's element, appended elements, Hn's index).
ITEMS = {
    "me": ("ru_ins_ch3", "ru-ch3", "CH3", "H", [], 48),
    "et": ("ru_ins_c2h5", "ru-et", "CH2CH3", "C", ["H"] * 3, 51),
    "bn": ("ru_ins_bn", "ru-bn", "CH2Ph", "C", ["C"] * 5 + ["H"] * 5, 58),
}
R_EDGES = {
    "me": set(),
    "et": {(8, 48), (8, 49), (8, 50)},
    "bn": {
        (8, 48),
        (48, 49),
        (49, 50),
        (50, 51),
        (51, 52),
        (8, 52),
        *zip(range(48, 53), range(53, 58), strict=True),
    },
}
RUN_BONDS = {((0, 7), "forming"), ((0, 6), "breaking"), ((6, 7), "breaking")}
KEY_BONDS = {((0, 7), "forming"), ((1, 6), "forming"), ((6, 7), "breaking")}
# <Start> of slice 30: the item 0 "No edit" files must keep the blob ids they have here.
START = "6fc76ea"
FROZEN = (
    f"{CORES}/tools/measure_report.py",
    f"{CORES}/tools/measure_2r.py",
    f"{CORES}/tools/measure_r14.py",
    f"{CORES}/tools/measure_r19.py",
    f"{CORES}/tools/build_ru_c7me.py",
    f"{CORES}/tools/build_ru_chph.py",
    f"{CORES}/tools/build_pt_arh.py",
)
# Paths the R32 slices (34, 38-47) edit (R26, R27, R34): they left FROZEN; only those
# slices' commits may change them.
R32_EDITABLE = (
    f"{CORES}/tools/band_guess.py",
    "tests/unit/test_measure_r14.py",
    "tests/unit/test_measure_r19.py",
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


def _tool(name: str) -> ModuleType:
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    # No bytecode under research/cores.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _fixture(item: str) -> str:
    return f"{OUT}/{ITEMS[item][1]}/fixture"


def _relax(item: str) -> str:
    return f"{OUT}/{ITEMS[item][1]}/relax"


def _xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _write_xyz(path: Path, symbols: list[str], x: np.ndarray) -> None:
    rows = [f"{s} {a:.8f} {b:.8f} {c:.8f}" for s, (a, b, c) in zip(symbols, x, strict=True)]
    path.write_text("\n".join([str(len(symbols)), "t", *rows]) + "\n")


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _dihedral(x: np.ndarray, a: int, b: int, c: int, d: int) -> float:
    b0, b1, b2 = x[a] - x[b], x[c] - x[b], x[d] - x[c]
    n1 = b1 / np.linalg.norm(b1)
    v, w = b0 - (b0 @ n1) * n1, b2 - (b2 @ n1) * n1
    return float(np.degrees(np.arctan2(np.cross(n1, v) @ w, v @ w)))


def _keys(diff: Any) -> list[str]:
    return sorted(q.key for q in diff.bonds + diff.angles + diff.dihedrals)


def _bonds(diff: Any) -> set[tuple[tuple[int, ...], str]]:
    return {(tuple(sorted(b.primitive.atoms)), b.action) for b in diff.bonds}


def _ends(item: str) -> dict[str, tuple[list[str], np.ndarray]]:
    return {n: _xyz(REPO / _fixture(item) / f"{n}.xyz") for n in ENDS}


# ---------------------------------------------------------------------------------------------
# The builder and its committed output.
# ---------------------------------------------------------------------------------------------


def test_regenerates(tmp_path: Path) -> None:
    """``build_ru_alkyl.py --out`` gives the committed bytes of all three items, twice."""
    tool = _tool("build_ru_alkyl")
    for name in ("a", "b"):
        assert tool.main(["--out", str(tmp_path / name)]) == 0
        assert sorted(p.name for p in (tmp_path / name).iterdir()) == ["ru-bn", "ru-ch3", "ru-et"]
        for item in ITEMS:
            written = tmp_path / name / ITEMS[item][1] / "fixture"
            committed = REPO / _fixture(item)
            assert sorted(p.name for p in written.iterdir()) == sorted(
                p.name for p in committed.iterdir()
            )
            assert len(list(written.iterdir())) == 5
            for path in written.iterdir():
                assert path.read_bytes() == (committed / path.name).read_bytes(), path


@pytest.mark.parametrize("item", list(ITEMS))
def test_graphs(item: str) -> None:
    """Each end's graph is <H>'s (minus Ru6-C7 in P) plus C7-Hn and R; the diffs and goldens."""
    tool = _tool("build_ru_alkyl")
    hn = ITEMS[item][5]
    ends = _ends(item)
    for name, (symbols, x) in ends.items():
        h_symbols, h_x = _xyz(REPO / SOURCE / f"{name}.xyz")
        expected = covalent_graph(h_symbols, h_x)
        if name[0] == "p":
            expected = expected - {(6, 7)}
        assert covalent_graph(symbols, x) == expected | {(7, hn)} | R_EDGES[item], name
    symbols = ends["r_run"][0]
    run = diff_reactant_product(symbols, ends["r_run"][1], ends["p_run"][1])
    assert _bonds(run) == RUN_BONDS and len(run.bonds) == 3
    assert _keys(run) == sorted(tool.RUN_GOLDEN)
    key = diff_reactant_product(symbols, ends["r_key"][1], ends["p_key"][1])
    assert _bonds(key) == KEY_BONDS and len(key.bonds) == 3
    assert _keys(key) == sorted(tool.KEY_GOLDEN)
    fixture = REPO / _fixture(item)
    assert (fixture / "p_key.xyz").read_bytes() == (fixture / "p_run.xyz").read_bytes()


@pytest.mark.parametrize("item", list(ITEMS))
def test_frame_and_indices(item: str) -> None:
    """Item 1's dihedrals; atoms 0-47 keep <H>'s symbols and, but the built ones, coordinates."""
    _, _, _, element, appended, hn = ITEMS[item]
    built = _tool("build_ru_alkyl").build()[item]
    for name, (symbols, x) in _ends(item).items():
        h_symbols, h_x = _xyz(REPO / SOURCE / f"{name}.xyz")
        # Item 1's 1e-6 degree on the built ends; the 8-decimal files get 1e-5 for rounding.
        exact = _tool("build_ru_c7me").read_xyz(built[f"{name}.xyz"])[1]
        wanted = [(0, 6, 7, 8)] if name[0] == "r" else [(6, 1, 0, 7), (1, 0, 7, 8)]
        for y, tolerance in ((exact, 1e-6), (x, 1e-5)):
            for atoms in wanted:
                assert abs(abs(_dihedral(y, *atoms)) - 180.0) < tolerance, (name, atoms)
        assert symbols[:48] == [*h_symbols[:8], element, *h_symbols[9:]]
        assert symbols[48:] == [*appended, "H"] and len(symbols) == hn + 1
        moved = {8, 9} if name[0] == "r" else {2, 3, 7, 8, 9}
        same = [i for i in range(48) if i not in moved]
        assert np.allclose(x[same], h_x[same], atol=1e-7), name


@pytest.mark.parametrize("item", list(ITEMS))
def test_electronic_state(item: str) -> None:
    """Charge 1, multiplicity 1, the reason's row, an even electron count; every comment line."""
    record = _json(REPO / _fixture(item) / "fixture.json")
    assert (record["charge"], record["multiplicity"]) == (1, 1)
    assert "qitem-20261210165230-08d51d9e" in record["charge_reason"]
    for name in ENDS:
        path = REPO / _fixture(item) / f"{name}.xyz"
        symbols, _ = _xyz(path)
        assert "charge=1 multiplicity=1" in path.read_text().splitlines()[1]
        electrons = sum(ATOMIC_NUMBERS[s] for s in symbols) - 1
        assert record["electrons"] == electrons and electrons % 2 == 0
    assert record["hn"] == ITEMS[item][5] and record["rxn"] == ITEMS[item][0]
    assert record["step"] == "1,2-migratory insertion"
    assert record["bonds"] == {"forming": [[0, 7]], "breaking": [[0, 6], [6, 7]]}
    assert ("ring_turn_deg" in record) is (item == "bn")


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _repo(repo: Path) -> None:
    """Copy the committed ends into a scratch repository."""
    for item in ITEMS:
        shutil.copytree(REPO / _fixture(item), repo / _fixture(item))


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    tool = _tool("measure_r21")
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: SimpleNamespace())
    monkeypatch.setattr(tool.measure, "xtb_version_line", lambda: "xtb version (test)")
    return tool


def _relax_spy(
    monkeypatch: pytest.MonkeyPatch, ends: list[np.ndarray], evaluate: bool = False
) -> list[np.ndarray]:
    """Replace the minimisation: it returns the given geometries in order.

    With ``evaluate``, it first evaluates the objective once at the start, so the calculator sees
    the molecule.
    """
    starts: list[np.ndarray] = []

    def minimize(self: Any, objective: Any, x0: Any) -> Any:
        starts.append(np.array(x0))
        if evaluate:
            objective.at(x0)
        return SimpleNamespace(
            x=ends[len(starts) - 1].ravel(),
            converged=True,
            gradient_max=1e-4,
            energy_eh=-1.0,
            n_grad_calls=7,
            diagnostics={
                "stop_reason": "converged",
                "n_steps": 3,
                "n_rejected": 0,
                "trust_radius_initial": 0.15,
                "trust_radius_final": 0.15,
            },
        )

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    return starts


def _starts(item: str) -> list[np.ndarray]:
    return [_xyz(REPO / _fixture(item) / f"{n}.xyz")[1] for n in ("r_run", "p_run")]


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """For each item, an existing run.json: exit 2, byte-identical, no calculator."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    for item in ITEMS:
        existing = tmp_path / _relax(item) / "run.json"
        existing.parent.mkdir(parents=True)
        existing.write_text('{"status": "started"}')
        assert tool.main(["--item", item]) == 2
        out = capsys.readouterr().out
        assert out == f"MEASURE {item} {ITEMS[item][0]} REFUSED reason=exists\n"
        assert existing.read_text() == '{"status": "started"}'
        assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    for bad in (["--other"], ["--item", "x"], ["--item", "ph"], ["--item", "me", "--report"]):
        assert tool.main(bad) == 2


def _stretch(x: np.ndarray, anchor: int, atom: int, length: float) -> None:
    x[atom] = x[anchor] + length * (x[atom] - x[anchor]) / np.linalg.norm(x[atom] - x[anchor])


def _rewrite(tmp_path: Path, item: str, end: str, change: Any) -> None:
    """Change one start, then record its new sha256, so only the named check can refuse it."""
    path = tmp_path / _fixture(item) / f"{end}.xyz"
    symbols, x = _xyz(path)
    change(x)
    _write_xyz(path, symbols, x)
    record = _json(tmp_path / _fixture(item) / "fixture.json")
    record["outputs"][f"{end}.xyz"] = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / _fixture(item) / "fixture.json").write_text(json.dumps(record))


def _fault(tmp_path: Path, item: str, fault: str) -> str:
    """Plant one fault; return the reason the input check must give."""
    base = tmp_path / _fixture(item)
    if fault == "element":
        for end in ("r_run", "p_run"):
            symbols, x = _xyz(base / f"{end}.xyz")
            symbols[6] = "Os"
            _write_xyz(base / f"{end}.xyz", symbols, x)
        return "atom 6 is not Ru"
    if fault == "n29_h40":
        _rewrite(tmp_path, item, "p_run", lambda x: _stretch(x, 29, 40, 3.0))
        return "N29-H40 is not bonded in p_run"
    if fault == "ru6_c7":
        _rewrite(tmp_path, item, "r_run", lambda x: _stretch(x, 7, 6, 3.5))
        return "Ru6-C7 is not bonded in r_run"
    if fault in ("charge", "multiplicity"):
        record = _json(base / "fixture.json")
        record[fault] = 0 if fault == "charge" else 2
        (base / "fixture.json").write_text(json.dumps(record))
        return fault
    symbols, x = _xyz(base / "r_run.xyz")
    x[0] += 1e-4
    _write_xyz(base / "r_run.xyz", symbols, x)
    return "r_run.xyz differs from fixture.json's sha256"


@pytest.mark.parametrize("item", list(ITEMS))
@pytest.mark.parametrize(
    "fault", ["element", "n29_h40", "ru6_c7", "charge", "multiplicity", "sha256"]
)
def test_input_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    item: str,
    fault: str,
) -> None:
    """Each planted fault gives exit 4, its reason and nothing written."""
    _repo(tmp_path)
    reason = _fault(tmp_path, item, fault)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    assert tool.main(["--item", item]) == 4
    assert capsys.readouterr().out == f"MEASURE {item} {ITEMS[item][0]} INPUT reason={reason}\n"
    assert not (tmp_path / _relax(item)).exists()


@pytest.mark.parametrize("item", list(ITEMS))
def test_settings_and_charge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, item: str) -> None:
    """The recorded settings are ``settings_record("rc")``; the calculator sees charge 1, mult 1."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    seen: list[Any] = []

    def evaluate(state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        seen.append(state)
        return EvalResult(
            energy_hartree=-1.0, forces_hartree_per_bohr=np.zeros((len(state.symbols), 3))
        )

    monkeypatch.setattr(tool.measure, "make_calculator", lambda: SimpleNamespace(evaluate=evaluate))
    expected = json.loads(json.dumps(tool.measure.settings_record("rc")))
    assert tool.measure.SETTINGS[item] is tool.measure.SETTINGS["rc"]
    _relax_spy(monkeypatch, _starts(item), evaluate=True)
    assert tool.main(["--item", item]) == 0
    record = _json(tmp_path / _relax(item) / "run.json")
    assert record["settings"] == expected
    assert record["command"] == ["python", f"{CORES}/tools/measure_r21.py", "--item", item]
    assert record["xtb_version"] == "xtb version (test)"
    assert len(seen) == 2
    assert all((s.charge, s.spin_multiplicity) == (1, 1) for s in seen)
    reason = _json(REPO / _fixture(item) / "fixture.json")["charge_reason"]
    assert record["electronic_state"] == {"charge": 1, "multiplicity": 1, "reason": reason}


def _onto_ru(x: np.ndarray) -> None:
    _stretch(x, 6, 40, 1.5)


def _case(item: str, case: str) -> list[np.ndarray]:
    r, p = (a.copy() for a in _starts(item))
    if case == "proton_p":
        _onto_ru(p)
    elif case == "proton_both":
        _onto_ru(r)
        _onto_ru(p)
    elif case == "metathesis":
        # <H>'s metallacycle (C0's H2 and H3, C7, H8, H9) with Hn on C7 away from its four
        # neighbours: Ru6-C7 kept in P.
        ring = [2, 3, 7, 8, 9]
        p[ring] = _xyz(REPO / SOURCE / "p_run.xyz")[1][ring]
        away = 4 * p[7] - p[[0, 6, 8, 9]].sum(axis=0)
        p[-1] = p[7] + 1.09 * away / np.linalg.norm(away)
    return [r, p]


CASES = [
    ("pass", "PASS"),
    ("proton_p", "FAIL:proton_moved_p+diff"),
    ("proton_both", "FAIL:proton_moved_r+proton_moved_p"),
    ("metathesis", "FAIL:diff"),
]


@pytest.mark.parametrize(("case", "verdict"), CASES)
def test_verdicts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, verdict: str) -> None:
    """Each verdict is ``verdict_ins``'s string, from a spied relax; every item 3 field is there."""
    item = "me"
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    ends = _case(item, case)
    symbols = _xyz(REPO / _fixture(item) / "r_run.xyz")[0]
    if case == "metathesis":
        bonds = _bonds(diff_reactant_product(symbols, *ends))
        assert bonds == {((0, 7), "forming"), ((0, 6), "breaking")}
    starts = _relax_spy(monkeypatch, ends)
    assert tool.main(["--item", item]) == 0
    directory = tmp_path / _relax(item)
    run = _json(directory / "run.json")
    assert tool.verdict_ins(symbols, *ends)[1] == verdict
    assert (run["item"], run["rxn"], run["status"], run["exit"]) == (
        item,
        "ru_ins_ch3",
        "finished",
        0,
    )
    assert run["verdict"] == run["outcome"] == verdict
    assert run["stop_reason"] == "converged/converged"
    assert [s.tolist() for s in starts] == [a.ravel().tolist() for a in _starts(item)]
    assert {
        "relax",
        "relaxed_diff",
        "rc_rule",
        "checks",
        "verdict",
        "contacts",
        "reaction",
        "electronic_state",
        "stages",
        "counts",
        "wall_s",
        "exit",
        "stop_reason",
        "outcome",
        "inputs",
        "settings",
    } <= set(run)
    assert set(run["checks"]) == {"n29_h40_r", "n29_h40_p", "diff_exact"}
    assert set(run["rc_rule"]) == {"rule", "checks", "verdict"}
    assert run["rc_rule"]["verdict"] == tool.measure_r14.verdict_rc(symbols, *ends)[1]
    assert run["reaction"] == {
        "step": "1,2-migratory insertion",
        "bonds": {"forming": [[0, 7]], "breaking": [[0, 6], [6, 7]]},
    }
    for end in ("r", "p"):
        assert set(run["contacts"][end]) == {"start", "relaxed"}
        for stage in ("start", "relaxed"):
            assert set(run["contacts"][end][stage]) == {"ru6_c7", "ru6_hn", "ru6_close"}
        assert {"start", "relaxed", "graph_changes", "converged"} <= set(run["relax"][end])
        assert "h40_nearest_heavy" in run["relax"][end]["relaxed"]
        assert (directory / f"{end}_relaxed.xyz").is_file()
    assert set(run["stages"]) == {"relax_r", "relax_p"}
    assert (directory / "history.json").is_file()
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def test_contacts() -> None:
    """An H at 2.29 A from Ru6 is close and one at 2.31 A is not; a C at 2.59 A and 2.61 A."""
    tool = _tool("measure_r21")
    symbols, x = _xyz(REPO / _fixture("et") / "p_run.xyz")
    direction = (x[51] - x[6]) / np.linalg.norm(x[51] - x[6])
    for atom, element, near, far in ((51, "H", 2.29, 2.31), (8, "C", 2.59, 2.61)):
        assert symbols[atom] == element
        for distance, listed in ((near, True), (far, False)):
            y = x.copy()
            y[atom] = y[6] + distance * direction
            close = tool.contacts_at(symbols, y, 51)["ru6_close"]
            assert ([atom, element] in [c[:2] for c in close]) is listed, (atom, distance)
    start = tool.contacts_at(symbols, x, 51)
    # The start of et's P: only Ru6's two bonded carbons, C1 (sigma) and C16 (the NHC).
    assert [c[:2] for c in start["ru6_close"]] == [[1, "C"], [16, "C"]]
    assert start["ru6_hn"] > 4.0 and start["ru6_c7"] > 4.0


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named and exits 1; the block is stable and the reading is kept."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_R21.md"
    assert tool.main(["--report"]) == 1
    text = page.read_text()
    assert text.startswith(tool.TITLE + "\n")
    assert all(f"MEASURE {item} missing" in text for item in ITEMS)
    page.write_text(text + "\n## Reading\n\nkept  \n")
    for count, item in enumerate(ITEMS, start=1):
        _relax_spy(monkeypatch, _starts(item))
        assert tool.main(["--item", item]) == 0
        assert tool.main(["--report"]) == (0 if count == 3 else 1)
        assert f"MEASURE {item} missing" not in page.read_text()
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    for item in ITEMS:
        line = f"MEASURE {item} {ITEMS[item][0]} exit=0 stop=converged/converged outcome=PASS"
        assert line in text
    capsys.readouterr()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_tools_unchanged(path: str) -> None:
    """Item 0's "No edit" files have the blob ids they have at slice 30's Start."""
    assert _git("rev-parse", f"{START}:{path}") == _git("hash-object", path)


@pytest.mark.parametrize("path", R32_EDITABLE)
def test_changed_only_by_r32_slices(path: str) -> None:
    """``path`` at this Start is as at slice 34's Start; only R32 slices changed it (R34)."""
    assert _git("rev-parse", f"{START}:{path}") == _git("rev-parse", f"d57b3d8:{path}")
    subjects = _git("log", "--format=%s", "d57b3d8..HEAD", "--", path).splitlines()
    assert all(subject.endswith(R32_TAGS) for subject in subjects), subjects
    assert _git("hash-object", path) == _git("rev-parse", f"HEAD:{path}")


def test_frozen_measure_dirs_unchanged() -> None:
    """``git diff --exit-code <Start> -- measure-r14 measure-r19`` holds."""
    done = subprocess.run(
        [
            "git",
            "diff",
            "--exit-code",
            "--quiet",
            START,
            "--",
            f"{CORES}/measure-r14",
            f"{CORES}/measure-r19",
        ],
        cwd=REPO,
        check=False,
    )
    assert done.returncode == 0


def test_committed_runs() -> None:
    """Each tracked run.json under measure-r21 is finished and whole; no tracked home path.

    At ``<tools>`` no run is committed yet, so the run checks hold vacuously there.
    """
    listed = _git("ls-files", OUT).split()
    for rel in listed:
        assert not HOME_PATH.search((REPO / rel).read_text()), rel
    for item in ITEMS:
        rel = f"{_relax(item)}/run.json"
        if rel in listed:
            run = _json(REPO / rel)
            assert (run["item"], run["status"]) == (item, "finished"), rel
            state = run["electronic_state"]
            assert (state["charge"], state["multiplicity"]) == (1, 1), rel
            assert {"checks", "verdict", "rc_rule", "contacts", "reaction"} <= set(run), rel
            assert set(run["relax"]) == {"r", "p"}, rel
