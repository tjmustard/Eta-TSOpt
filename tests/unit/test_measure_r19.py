"""The R19 builders and driver (release-0.7.0 slice 29). No GFN2: the relax is a spy."""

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

from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.opt.minimize import GeodesicMinimizer

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
TOOLS = REPO / CORES / "tools"
OUT = f"{CORES}/measure-r19"
PH = f"{OUT}/ru-chph/fixture"
PH_DIR = f"{OUT}/ru-chph/relax"
PA = f"{OUT}/pt-arh/fixture"
PA_DIR = f"{OUT}/pt-arh/relax"
SOURCE = "tests/data/metal/ru_22_form/H"
C7ME = f"{CORES}/measure-r14/ru-c7me/fixture"
ENDS = ("r_run", "r_key", "p_run", "p_key")
# <Start> of slice 29: the item 0 "No edit" files must keep the blob ids they have here.
START = "b5b2576"
FROZEN = (
    f"{CORES}/tools/measure_report.py",
    f"{CORES}/tools/measure_2r.py",
    f"{CORES}/tools/measure_r14.py",
    f"{CORES}/tools/build_ru_c7me.py",
)
# Paths the R32 slices (34, 38-47) edit (R26, R27, R34): they left FROZEN; only those
# slices' commits may change them.
R32_EDITABLE = (
    f"{CORES}/tools/band_guess.py",
    "tests/unit/test_measure_r14.py",
    f"{CORES}/tools/make_metal_fixtures.py",
    f"{CORES}/tools/run_metal.py",
    "tests/unit/test_metal_fixtures.py",
    "tests/unit/test_measure.py",
    "tests/unit/test_measure_2r.py",
    f"{CORES}/tools/measure.py",
)
R32_TAGS = ("(OPR.0.7.0.34)", *(f"(OPR.0.7.0.{n})" for n in range(38, 48)))
PT_RUN_GOLDEN = {
    "H_s_cn1--forming:ring3--Pt_sd_cn4@Pt",
    "C_sp3_cn4--breaking:ring3--H_s_cn1@Pt",
    "C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt",
}
PT_KEY_GOLDEN = {
    "C_sp2_cn3--forming:ring3--Pt_sd_cn2@Pt",
    "H_s_cn1--forming:ring3--Pt_sd_cn2@Pt",
    "C_sp2_cn3--breaking:ring3--H_s_cn1@Pt",
}
PHENYL_EDGES = {
    (8, 48),
    (48, 49),
    (49, 50),
    (50, 51),
    (51, 52),
    (8, 52),
    *zip(range(48, 53), range(53, 58), strict=True),
}
# Built from parts so this file does not match its own homescan.
HOME_PATH = re.compile("/(?:ho" + "me|Users)/[A-Za-z0-9_.-]+")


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


def _volume(x: np.ndarray) -> float:
    return float((x[6] - x[7]) @ np.cross(x[0] - x[7], x[8] - x[7]))


def _keys(diff: Any) -> set[str]:
    return {q.key for q in diff.bonds + diff.angles + diff.dihedrals}


def _bonds(diff: Any) -> set[tuple[tuple[int, ...], str]]:
    return {(tuple(sorted(b.primitive.atoms)), b.action) for b in diff.bonds}


def _ends(fixture: str) -> dict[str, tuple[list[str], np.ndarray]]:
    return {n: _xyz(REPO / fixture / f"{n}.xyz") for n in ENDS}


# ---------------------------------------------------------------------------------------------
# The builders and their committed output.
# ---------------------------------------------------------------------------------------------


def _regenerates(tmp_path: Path, builder: str, fixture: str) -> None:
    tool = _tool(builder)
    for name in ("a", "b"):
        assert tool.main(["--out", str(tmp_path / name)]) == 0
        for written in (tmp_path / name).iterdir():
            assert written.read_bytes() == (REPO / fixture / written.name).read_bytes(), written
        assert len(list((tmp_path / name).iterdir())) == len(list((REPO / fixture).iterdir())) == 5


def test_ph_regenerates(tmp_path: Path) -> None:
    """``build_ru_chph.py --out`` gives the committed bytes, twice."""
    _regenerates(tmp_path, "build_ru_chph", PH)


def test_pa_regenerates(tmp_path: Path) -> None:
    """``build_pt_arh.py --out`` gives the committed bytes, twice."""
    _regenerates(tmp_path, "build_pt_arh", PA)


def test_ph_orientation() -> None:
    """The [2+2] dihedrals, the ring plane and the signed volumes; the recorded target's sign."""
    ends = _ends(PH)
    record = _json(REPO / PH / "fixture.json")
    orientation = record["orientation"]
    target = orientation["target_deg"]
    assert target in (90.0, -90.0)
    p_volume = _volume(ends["p_run"][1])
    assert p_volume < 0
    builder = _tool("build_ru_chph")
    wanted = (((0, 6, 7, 8), target), ((0, 6, 7, 9), -target), ((6, 7, 8, 48), 0.0))
    for name in ("r_run", "r_key"):
        symbols, source = _xyz(REPO / SOURCE / f"{name}.xyz")
        built = builder.reactant(source, symbols, target)[1]
        for x, tolerance in ((built, 1e-6), (ends[name][1], 1e-5)):
            # Item 1's 1e-6 degree on the built ends; the 8-decimal files add up to ~1e-6 degree
            # of rounding (H9 reads 1.2e-6 from r_run.xyz), so the committed files get 1e-5.
            for atoms, want in wanted:
                got = _dihedral(x, *atoms)
                assert abs((got - want + 180.0) % 360.0 - 180.0) < tolerance, (name, atoms, got)
            assert _volume(x) * p_volume > 0, name
        assert np.allclose(built, ends[name][1], atol=1e-8), name
    # The other target puts C8 on the other side of the Ru6-C7-C0 plane: the opposite sign.
    symbols, r_run = _xyz(REPO / SOURCE / "r_run.xyz")
    other = builder.reactant(r_run, symbols, -target)[1]
    assert _volume(other) * p_volume < 0
    assert orientation["rotated"] == [8, 9] and orientation["axis"] == [6, 7]
    assert orientation["dihedral"] == [0, 6, 7, 8]
    assert orientation["ring_plane"] == "carbene plane (Ru6, C7, C8)"
    assert set(orientation["start_deg"]) == {"r_run", "r_key"}
    assert set(orientation["signed_volume"]) == {"r_run", "r_key", "p_run"}
    assert all(v < 0 for v in orientation["signed_volume"].values())
    assert record["c7"] == "CHPh" and record["c7_orient"] == "2+2"
    assert 0 <= record["ring_turn_deg"] <= 179
    assert record["stereo"] == {
        "rule": "phenyl anti to the NHC in the product",
        "carbene": 16,
        "anti_from_h": 9,
        "syn_from_h": 8,
    }


def test_ph_graphs() -> None:
    """Each end is <H>'s graph plus the 11 phenyl edges; the run and key diffs' goldens."""
    golden = _tool("build_ru_c7me")
    ends = _ends(PH)
    for name, (symbols, x) in ends.items():
        h_symbols, h_x = _xyz(REPO / SOURCE / f"{name}.xyz")
        assert len(symbols) == 58 and symbols[8] == "C"
        assert covalent_graph(symbols, x) == covalent_graph(h_symbols, h_x) | PHENYL_EDGES, name
    run = diff_reactant_product(ends["r_run"][0], ends["r_run"][1], ends["p_run"][1])
    assert _bonds(run) == {((0, 7), "forming"), ((0, 6), "breaking")} and len(run.bonds) == 2
    assert sorted(_keys(run)) == sorted(golden.RUN_GOLDEN)
    key = diff_reactant_product(ends["r_key"][0], ends["r_key"][1], ends["p_key"][1])
    assert sorted(_keys(key)) == sorted(golden.KEY_GOLDEN)
    assert (REPO / PH / "p_key.xyz").read_bytes() == (REPO / PH / "p_run.xyz").read_bytes()


def test_ph_indices_kept() -> None:
    """Atoms 0-47 keep <H>'s symbols (but 8) and coordinates (but 8 and 9); 48-57 the phenyl."""
    for name, (symbols, x) in _ends(PH).items():
        h_symbols, h_x = _xyz(REPO / SOURCE / f"{name}.xyz")
        assert symbols[:48] == [*h_symbols[:8], "C", *h_symbols[9:]]
        assert symbols[48:53] == ["C"] * 5 and symbols[53:] == ["H"] * 5
        same = [i for i in range(48) if i not in (8, 9)]
        assert np.allclose(x[same], h_x[same], atol=1e-7), name
    assert (REPO / PH / "p_run.xyz").read_bytes() != (REPO / C7ME / "p_run.xyz").read_bytes()


def test_pa_graphs() -> None:
    """Item 2's graphs, diffs and goldens, the atom order and the reaction source."""
    ends = _ends(PA)
    expected = ["C"] * 6 + ["H"] * 6 + ["Pt", "P", "C", "C", "P"] + ["H"] * 8
    for name, (symbols, _) in ends.items():
        assert symbols == expected, name
    r_symbols, r_x = ends["r_run"]
    graph_r = covalent_graph(r_symbols, r_x)
    assert {(0, 12), (1, 12), (0, 6), (12, 13), (12, 16)} <= graph_r and (6, 12) not in graph_r
    graph_k = covalent_graph(*ends["r_key"])
    assert not {(0, 12), (1, 12)} & graph_k and (0, 6) in graph_k
    graph_p = covalent_graph(*ends["p_run"])
    assert {(0, 12), (6, 12), (12, 13), (12, 16)} <= graph_p
    assert not {(0, 6), (1, 12)} & graph_p
    run = diff_reactant_product(r_symbols, r_x, ends["p_run"][1])
    assert _bonds(run) == {((0, 6), "breaking"), ((6, 12), "forming"), ((1, 12), "breaking")}
    # The run diff's bond keys are the golden; its one angle key follows from those bonds.
    assert {b.key for b in run.bonds} == PT_RUN_GOLDEN
    key = diff_reactant_product(r_symbols, ends["r_key"][1], ends["p_key"][1])
    assert _bonds(key) == {((0, 12), "forming"), ((6, 12), "forming"), ((0, 6), "breaking")}
    assert _keys(key) == PT_KEY_GOLDEN and not key.angles and not key.dihedrals
    assert (REPO / PA / "p_key.xyz").read_bytes() == (REPO / PA / "p_run.xyz").read_bytes()
    record = _json(REPO / PA / "fixture.json")
    assert record["reaction_source"] == {
        "doi": "10.1021/ja0396908",
        "taken": "reaction identity only; no number, structure or SI",
        "ruling": "TJ (i), advisor row qitem-20261209223858-7c25fc87",
    }
    assert (record["rxn"], record["charge"], record["multiplicity"]) == ("pt_oa_arh", 0, 1)
    assert record["eta2_atoms"] == [0, 1] and record["active_atoms"] == [0, 6, 12]
    assert set(record["dhpe"]) == {"conformer", "order", "bite_deg"}


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _repo(repo: Path) -> None:
    """Copy the committed ends into a scratch repository."""
    shutil.copytree(REPO / PH, repo / PH)
    shutil.copytree(REPO / PA, repo / PA)


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    tool = _tool("measure_r19")
    monkeypatch.setattr(tool.measure, "REPO", repo)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: SimpleNamespace())
    monkeypatch.setattr(tool.measure, "xtb_version_line", lambda: "xtb version (test)")
    return tool


def _relax_spy(
    monkeypatch: pytest.MonkeyPatch, ends: list[np.ndarray], converged: tuple[bool, bool]
) -> list[np.ndarray]:
    """Replace the minimisation: it returns the given geometries in order; no calculator call."""
    starts: list[np.ndarray] = []

    def minimize(self: Any, objective: Any, x0: Any) -> Any:
        starts.append(np.array(x0))
        done = converged[len(starts) - 1]
        return SimpleNamespace(
            x=ends[len(starts) - 1].ravel(),
            converged=done,
            gradient_max=1e-4 if done else 0.5,
            energy_eh=-1.0,
            n_grad_calls=7,
            diagnostics={
                "stop_reason": "converged" if done else "max_steps",
                "n_steps": 3,
                "n_rejected": 0,
                "trust_radius_initial": 0.15,
                "trust_radius_final": 0.15,
            },
        )

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    return starts


def _starts(fixture: str) -> tuple[np.ndarray, np.ndarray]:
    return _xyz(REPO / fixture / "r_run.xyz")[1], _xyz(REPO / fixture / "p_run.xyz")[1]


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """For each item, an existing run.json: exit 2, byte-identical, no calculator."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    for item, directory, rxn in (("ph", PH_DIR, "ru_22_form_chph"), ("pa", PA_DIR, "pt_oa_arh")):
        existing = tmp_path / directory / "run.json"
        existing.parent.mkdir(parents=True)
        existing.write_text('{"status": "started"}')
        assert tool.main(["--item", item]) == 2
        assert capsys.readouterr().out == f"MEASURE {item} {rxn} REFUSED reason=exists\n"
        assert existing.read_text() == '{"status": "started"}'
        assert [p.name for p in existing.parent.iterdir()] == ["run.json"]
    for bad in (["--other"], ["--item", "x"], ["--item", "rc"], ["--item", "ph", "--report"]):
        assert tool.main(bad) == 2


def _fault(tmp_path: Path, fixture: str, fault: str, element: tuple[int, str], bond: Any) -> None:
    path = tmp_path / fixture / "r_run.xyz"
    symbols, x = _xyz(path)
    if fault == "element":
        # Swapped in both starts, so the element check, not the atom-order read, refuses it.
        for end in ("r_run", "p_run"):
            swapped, y = _xyz(tmp_path / fixture / f"{end}.xyz")
            swapped[element[0]] = element[1]
            _write_xyz(tmp_path / fixture / f"{end}.xyz", swapped, y)
    elif fault == "bond":
        bond(x)
        _write_xyz(path, symbols, x)
        record = _json(tmp_path / fixture / "fixture.json")
        record["outputs"]["r_run.xyz"] = hashlib.sha256(path.read_bytes()).hexdigest()
        (tmp_path / fixture / "fixture.json").write_text(json.dumps(record))
    else:
        x[0] += 1e-4
        _write_xyz(path, symbols, x)


REASONS = {
    ("ph", "element"): "atom 6 is not Ru",
    ("ph", "bond"): "N29-H40 is not bonded in r_run",
    ("ph", "sha256"): "r_run.xyz differs from fixture.json's sha256",
    ("pa", "element"): "atom 12 is not Pt",
    ("pa", "bond"): "C0-Pt12 is not bonded in r_run",
    ("pa", "sha256"): "r_run.xyz differs from fixture.json's sha256",
}


@pytest.mark.parametrize("fault", ["element", "bond", "sha256"])
def test_input_check_ph(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], fault: str
) -> None:
    """A swapped element, a broken N29-H40 start bond, a hand-edited input: exit 4, nothing."""
    _repo(tmp_path)

    def stretch(x: np.ndarray) -> None:
        x[40] = x[29] + 3.0 * (x[40] - x[29]) / np.linalg.norm(x[40] - x[29])

    _fault(tmp_path, PH, fault, (6, "Os"), stretch)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    assert tool.main(["--item", "ph"]) == 4
    out = capsys.readouterr().out
    assert out == f"MEASURE ph ru_22_form_chph INPUT reason={REASONS['ph', fault]}\n"
    assert not (tmp_path / PH_DIR).exists()


@pytest.mark.parametrize("fault", ["element", "bond", "sha256"])
def test_input_check_pa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], fault: str
) -> None:
    """A swapped element, a broken Pt12-C0 start bond, a hand-edited input: exit 4, nothing."""
    _repo(tmp_path)

    def lift(x: np.ndarray) -> None:
        centroid = x[:6].mean(axis=0)
        x[12] = x[12] + 1.5 * (x[12] - centroid) / np.linalg.norm(x[12] - centroid)

    _fault(tmp_path, PA, fault, (12, "Pd"), lift)
    tool = _driver(tmp_path, monkeypatch)
    monkeypatch.setattr(tool.measure, "make_calculator", lambda: pytest.fail("a calculator"))
    assert tool.main(["--item", "pa"]) == 4
    out = capsys.readouterr().out
    assert out == f"MEASURE pa pt_oa_arh INPUT reason={REASONS['pa', fault]}\n"
    assert not (tmp_path / PA_DIR).exists()


def _pass(fixture: str) -> list[np.ndarray]:
    return [a.copy() for a in _starts(fixture)]


def test_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each item's recorded settings equal ``measure.settings_record("rc")``."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    expected = json.loads(json.dumps(tool.measure.settings_record("rc")))
    assert tool.measure.SETTINGS["ph"] is tool.measure.SETTINGS["pa"] is tool.measure.SETTINGS["rc"]
    for item, fixture, directory in (("ph", PH, PH_DIR), ("pa", PA, PA_DIR)):
        _relax_spy(monkeypatch, _pass(fixture), (True, True))
        assert tool.main(["--item", item]) == 0
        record = _json(tmp_path / directory / "run.json")
        assert record["settings"] == expected, item
        assert record["command"] == ["python", f"{CORES}/tools/measure_r19.py", "--item", item]
        assert record["xtb_version"] == "xtb version (test)"


def _ph_case(case: str) -> list[np.ndarray]:
    r, p = _pass(PH)

    def onto_ru(x: np.ndarray) -> None:
        x[40] = x[6] + 1.5 * (x[40] - x[6]) / np.linalg.norm(x[40] - x[6])

    if case == "proton_p":
        onto_ru(p)
    elif case == "proton_both":
        onto_ru(r)
        onto_ru(p)
    return [r, p]


@pytest.mark.parametrize(
    ("case", "verdict"),
    [
        ("pass", "PASS"),
        ("proton_p", "FAIL:proton_moved_p+diff"),
        ("proton_both", "FAIL:proton_moved_r+proton_moved_p"),
    ],
)
def test_ph_verdicts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str, verdict: str
) -> None:
    """Each verdict is ``verdict_rc``'s string, from a spied relax; every item 3 field is there."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    ends = _ph_case(case)
    starts = _relax_spy(monkeypatch, ends, (True, True))
    assert tool.main(["--item", "ph"]) == 0
    directory = tmp_path / PH_DIR
    run = _json(directory / "run.json")
    symbols = _xyz(REPO / PH / "r_run.xyz")[0]
    assert tool.measure_r14.verdict_rc(symbols, *ends)[1] == verdict
    assert (run["item"], run["rxn"], run["status"], run["exit"]) == (
        "ph",
        "ru_22_form_chph",
        "finished",
        0,
    )
    assert run["verdict"] == run["outcome"] == verdict
    assert run["stop_reason"] == "converged/converged"
    assert [s.tolist() for s in starts] == [a.ravel().tolist() for a in _starts(PH)]
    assert {
        "relax",
        "relaxed_diff",
        "checks",
        "verdict",
        "stages",
        "counts",
        "wall_s",
        "exit",
        "stop_reason",
        "outcome",
        "orientation",
        "phenyl_h40_min_ang",
        "inputs",
        "settings",
    } <= set(run)
    assert set(run["checks"]) == {"n29_h40_r", "n29_h40_p", "diff_exact"}
    assert run["orientation"] == _json(REPO / PH / "fixture.json")["orientation"]
    for end in ("r", "p"):
        contact = run["phenyl_h40_min_ang"][end]
        assert set(contact) == {"start", "relaxed"} and contact["relaxed"] > 0
        assert {"start", "relaxed", "graph_changes", "converged"} <= set(run["relax"][end])
        assert (directory / f"{end}_relaxed.xyz").is_file()
    assert set(run["stages"]) == {"relax_r", "relax_p"}
    assert (directory / "history.json").is_file()
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def _pa_case(case: str) -> list[np.ndarray]:
    r, p = _pass(PA)
    if case == "slipped":
        # Turn the ring about its normal so C1 and C2 sit where C0 and C1 were: eta-2 on (1, 2).
        centroid = r[:6].mean(axis=0)
        normal = np.cross(r[0] - centroid, r[1] - centroid)
        normal /= np.linalg.norm(normal)
        a, b = r[1] - centroid, r[0] - centroid
        angle = np.arctan2(np.cross(a, b) @ normal, a @ b)
        k = np.array(
            [[0, -normal[2], normal[1]], [normal[2], 0, -normal[0]], [-normal[1], normal[0], 0]]
        )
        turn = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
        r[:12] = centroid + (r[:12] - centroid) @ turn.T
    elif case == "ch_broken":
        r[6] = r[0] + 2.5 * (r[6] - r[0]) / np.linalg.norm(r[6] - r[0])
    elif case == "pt_h":
        p[17] = p[12] + 1.6 * (p[17] - p[12]) / np.linalg.norm(p[17] - p[12])
    return [r, p]


@pytest.mark.parametrize(
    ("case", "converged", "verdict"),
    [
        ("pass", (True, True), "PASS"),
        ("pass", (False, True), "FAIL:r_not_converged"),
        ("slipped", (True, True), "FAIL:r_graph+diff"),
        ("ch_broken", (True, True), "FAIL:r_graph+diff"),
        ("pt_h", (True, True), "FAIL:p_graph+diff"),
    ],
)
def test_pa_verdicts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    converged: tuple[bool, bool],
    verdict: str,
) -> None:
    """Each verdict is ``verdict_pa``'s string, from a spied relax; every item 4 field is there."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    ends = _pa_case(case)
    starts = _relax_spy(monkeypatch, ends, converged)
    assert tool.main(["--item", "pa"]) == 0
    directory = tmp_path / PA_DIR
    run = _json(directory / "run.json")
    symbols = _xyz(REPO / PA / "r_run.xyz")[0]
    r0, p0 = _starts(PA)
    stop = "converged" if converged[0] else "max_steps"
    assert tool.verdict_pa(symbols, r0, p0, *ends, stop)[1] == verdict
    if case == "slipped":
        graph = covalent_graph(symbols, ends[0])
        assert {(1, 12), (2, 12)} <= graph and (0, 12) not in graph
    assert (run["item"], run["rxn"], run["status"], run["exit"]) == (
        "pa",
        "pt_oa_arh",
        "finished",
        0,
    )
    assert run["verdict"] == run["outcome"] == verdict
    assert [s.tolist() for s in starts] == [a.ravel().tolist() for a in _starts(PA)]
    assert {
        "relax",
        "relaxed_diff",
        "checks",
        "verdict",
        "stages",
        "counts",
        "wall_s",
        "exit",
        "stop_reason",
        "outcome",
        "reaction_source",
        "inputs",
        "settings",
    } <= set(run)
    assert set(run["checks"]) == {"r_converged", "r_graph_kept", "p_graph_kept", "diff_exact"}
    assert run["checks"]["r_converged"] is converged[0]
    assert run["reaction_source"] == _json(REPO / PA / "fixture.json")["reaction_source"]
    for end in ("r", "p"):
        record = run["relax"][end]
        assert {"start", "relaxed", "graph_changes", "converged", "stop_reason"} <= set(record)
        assert set(record["relaxed"]) == {
            "pt12_c0",
            "pt12_c1",
            "c0_h6",
            "pt12_h6",
            "c0_c1",
            "pt12_p13",
            "pt12_p16",
            "h6_nearest_heavy",
        }
        assert (directory / f"{end}_relaxed.xyz").is_file()
    assert run["relaxed_diff"]["bonds"] and run["relaxed_diff"]["keys"]
    assert set(run["stages"]) == {"relax_r", "relax_p"}
    assert (directory / "history.json").is_file()
    assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]


def test_report_regenerates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A missing run is named and exits 1; the block is stable and the reading is kept."""
    _repo(tmp_path)
    tool = _driver(tmp_path, monkeypatch)
    page = tmp_path / OUT / "MEASURE_R19.md"
    assert tool.main(["--report"]) == 1
    text = page.read_text()
    assert text.startswith(tool.TITLE + "\n")
    assert "MEASURE ph missing" in text and "MEASURE pa missing" in text
    page.write_text(text + "\n## Reading\n\nkept  \n")
    _relax_spy(monkeypatch, _pass(PH), (True, True))
    assert tool.main(["--item", "ph"]) == 0 and tool.main(["--report"]) == 1
    assert "MEASURE ph missing" not in page.read_text()
    assert "MEASURE pa missing" in page.read_text()
    _relax_spy(monkeypatch, _pass(PA), (True, True))
    assert tool.main(["--item", "pa"]) == 0 and tool.main(["--report"]) == 0
    first = page.read_bytes()
    assert tool.main(["--report"]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    assert "MEASURE ph ru_22_form_chph exit=0 stop=converged/converged outcome=PASS" in text
    assert "MEASURE pa pt_oa_arh exit=0 stop=converged/converged outcome=PASS" in text
    capsys.readouterr()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_tools_unchanged(path: str) -> None:
    """Item 0's "No edit" files have the blob ids they have at slice 29's Start."""
    assert _git("rev-parse", f"{START}:{path}") == _git("hash-object", path)


@pytest.mark.parametrize("path", R32_EDITABLE)
def test_changed_only_by_r32_slices(path: str) -> None:
    """``path`` at this Start is as at slice 34's Start; only R32 slices changed it (R34)."""
    assert _git("rev-parse", f"{START}:{path}") == _git("rev-parse", f"d57b3d8:{path}")
    subjects = _git("log", "--format=%s", "d57b3d8..HEAD", "--", path).splitlines()
    assert all(subject.endswith(R32_TAGS) for subject in subjects), subjects
    assert _git("hash-object", path) == _git("rev-parse", f"HEAD:{path}")


def test_frozen_measure_r14_unchanged() -> None:
    """``git diff --exit-code <Start> -- research/cores/v0.7.0/measure-r14`` holds."""
    done = subprocess.run(
        ["git", "diff", "--exit-code", "--quiet", START, "--", f"{CORES}/measure-r14"],
        cwd=REPO,
        check=False,
    )
    assert done.returncode == 0


def test_committed_runs() -> None:
    """Each tracked run.json under measure-r19 is finished; no tracked file holds a home path.

    At ``<tools>`` no run is committed yet, so the run checks hold vacuously there.
    """
    listed = _git("ls-files", OUT).split()
    for rel in listed:
        assert not HOME_PATH.search((REPO / rel).read_text()), rel
    for rel, item in ((f"{PH_DIR}/run.json", "ph"), (f"{PA_DIR}/run.json", "pa")):
        if rel in listed:
            run = _json(REPO / rel)
            assert (run["item"], run["status"]) == (item, "finished"), rel
            assert {"relax", "checks", "verdict"} <= set(run), rel
            assert ("orientation" if item == "ph" else "reaction_source") in run, rel
