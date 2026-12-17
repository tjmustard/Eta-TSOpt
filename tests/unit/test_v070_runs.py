"""The Phase G gate record (release-0.7.0 slice 10). No GFN2."""

import json
import re
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "research/cores/v0.7.0"
SNAPSHOT = "research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json"  # noqa: E501
# Mission §5.12's gate table, with §5.10's charge and multiplicity.
GATE = {
    "pd": ("pd_oa_arcl", 0, 1),
    "ni": ("ni_oa_arcl", 0, 1),
    "ptir": ("pt_oa_sih", 0, 1),
    "rh": ("rh_52_re", 0, 1),
    "ru": ("ru_22_form", 0, 1),
}


def _tool(name: str) -> ModuleType:
    path = ROOT / "tools" / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _optional(path: Path) -> dict[str, Any] | None:
    return _json(path) if path.is_file() else None


def _gate_line(text: str, family: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(f"GATE {family} "))


def test_gate_record_regenerates() -> None:
    """The committed ``GATE.md`` is what the committed run directories give."""
    text, recorded, _ = _tool("gate_report").report(ROOT)
    assert recorded == len(GATE)
    assert (ROOT / "GATE.md").read_bytes() == text.encode()


def test_gate_verdicts_follow_rule() -> None:
    """Every ``GATE`` verdict is slice 09's PASS rule on that run's committed files."""
    judge = _tool("run_metal").judge_slice09
    text = (ROOT / "GATE.md").read_text()
    for family, (rxn, _, _) in GATE.items():
        run_dir = ROOT / rxn / "H"
        verdict = _json(run_dir / "verdict.json")
        band = _optional(run_dir / "band/band.json")
        if band is None:
            assert verdict["reason"].startswith("band:exit_")
            reason = verdict["reason"]
        else:
            spin = None
            if family == "ni":
                points = (_optional(run_dir / "spin.json") or {}).get("points", [])
                spin = [point["lower"] for point in points]
            result = _optional(run_dir / "route/result.json") or {}
            reason = judge(band["failure"], verdict["route_exit"], result, spin) or "ok"
        expected = "PASS" if reason == "ok" else "FAIL"
        assert (verdict["verdict"], verdict["reason"]) == (expected, reason)
        assert f" verdict={expected} reason={reason} " in _gate_line(text, family)


def test_gate_run_records() -> None:
    """Charge and multiplicity of §5.10, the pre-v0.7.0 snapshot and no gradient cap."""
    for rxn, charge, multiplicity in GATE.values():
        run = _json(ROOT / rxn / "H/run.json")
        assert (run["rxn"], run["sub"]) == (rxn, "H")
        assert (run["charge"], run["multiplicity"]) == (charge, multiplicity)
        route = run["route_command"]
        assert route[route.index("--priors") + 1] == SNAPSHOT
        assert not [item for item in route if item.startswith("--max-grad-calls")]


def test_no_home_path_in_runs() -> None:
    """No tracked file under the v0.7.0 research folder holds a home path."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "research/cores/v0.7.0"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    )
    files = [name for name in listed.stdout.split("\0") if name]
    assert "research/cores/v0.7.0/GATE.md" in files
    home = re.compile(rb"/(home|Users)/[A-Za-z0-9_.-]+")
    assert not [name for name in files if home.search((REPO / name).read_bytes())]


def _synthetic(root: Path, rxn: str, verdict: str) -> None:
    run_dir = root / rxn / "H"
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text("{}")
    fields: dict[str, Any] = {
        "verdict": verdict,
        "reason": "ok" if verdict == "PASS" else "not_converged",
        "band_converged": True,
        "band_grad": 7,
        "relax_grad": 11,
        "band_wall_s": 1.5,
        "route_exit": 0,
        "route_grad": None,
        "route_hess": 2,
        "route_wall_s": 2.25,
        "tiers": "tier2",
        "run_diff": "k1@Pd",
    }
    (run_dir / "verdict.json").write_text(json.dumps(fields, sort_keys=True))
    if rxn == "ni_oa_arcl":
        point = {"file": "band/r_relaxed.xyz", "e1_eh": -2.0, "e3_eh": -1.0, "lower": 1}
        (run_dir / "spin.json").write_text(json.dumps({"points": [point]}))


def test_gate_require_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Five PASS exit 0, one FAIL exits 1, an absent run is named; the output is exact."""
    tool = _tool("gate_report")
    for name, failed, code in (("pass", None, 0), ("fail", "rh_52_re", 1)):
        root = tmp_path / name
        for rxn, _, _ in GATE.values():
            _synthetic(root, rxn, "FAIL" if rxn == failed else "PASS")
        monkeypatch.setattr(tool, "ROOT", root)
        assert tool.main(["--require-pass"]) == code
        assert tool.main([]) == 0
        text = (root / "GATE.md").read_text()
        assert capsys.readouterr().out == text * 2
    lines = text.splitlines()
    assert lines[0] == tool.HEADER
    assert lines[1] == (
        "GATE pd rxn=pd_oa_arcl verdict=PASS reason=ok band_converged=True band_grad=7 "
        "relax_grad=11 band_wall_s=1.5 route_exit=0 route_grad=None route_hess=2 "
        "route_wall_s=2.25 tiers=tier2 run_diff=k1@Pd"
    )
    assert [line.split()[1] for line in lines[1:6]] == list(GATE)
    assert lines[6] == "SPIN band/r_relaxed.xyz e1=-2.00000000 e3=-1.00000000 lower=1"
    assert lines[7:] == ["GATE totals wall_s=18.750 grad_calls=90 hess_calls=10 passed=4/5"]
    (root / "ru_22_form/H/verdict.json").unlink()
    assert tool.main([]) == 1
    assert "GATE missing ru\n" in (root / "GATE.md").read_text()


def test_gate_grad_totals() -> None:
    """Each ``band.json`` holds the relax counts, and the total is the three-way sum."""
    total = 0
    for rxn, _, _ in GATE.values():
        run_dir = ROOT / rxn / "H"
        band = _json(run_dir / "band/band.json")
        relax = band["relax_grad_calls"]
        assert set(relax) == {"r", "p"} and all(isinstance(n, int) for n in relax.values())
        assert _json(run_dir / "verdict.json")["relax_grad"] == relax["r"] + relax["p"]
        route = _optional(run_dir / "route/result.json") or {}
        total += relax["r"] + relax["p"] + band["n_grad_calls"] + (route.get("n_grad_calls") or 0)
    assert f" grad_calls={total} " in (ROOT / "GATE.md").read_text()


# Slice 33: the second Phase G (TJ's waiver), mission §5.12 with R24's table.
GATE2 = {
    "pd": ("pd_oa_arcl", 0, 1),
    "ni": ("ni_oa_arcl", 0, 1),
    "ptir": ("pt_oa_arh", 0, 1),
    "rh": ("rh_52_re", 0, 1),
    "ru": ("ru_ins_ch3", 1, 1),
}
DECLARED = {
    "pt_oa_arh": {"forming": [[6, 12]], "breaking": [[0, 6], [1, 12]]},
    "ru_ins_ch3": {"forming": [[0, 7], [3, 6]], "breaking": [[6, 7]]},
}


def _bonds(declared: dict[str, list[list[int]]]) -> list[dict[str, Any]]:
    return [
        {"atoms": list(pair), "action": action, "key": f"k{pair}@M"}
        for action, pairs in declared.items()
        for pair in pairs
    ]


def test_gate2_require_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Five PASS with expected in {match, n/a} exit 0; a FAIL or one ``DIFF`` exits 1."""
    tool = _tool("gate_report")
    swapped = {"forming": [[6, 12]], "breaking": [[0, 6], [1, 13]]}
    cases = (("pass", None, None, 0), ("fail", "rh_52_re", None, 1), ("diff", None, swapped, 1))
    for name, failed, pt_diff, code in cases:
        root = tmp_path / name
        for rxn, _, _ in GATE2.values():
            _synthetic(root / "runs", rxn, "FAIL" if rxn == failed else "PASS")
            if rxn in DECLARED:
                band = root / "runs" / rxn / "H/band"
                band.mkdir()
                declared = pt_diff if (pt_diff and rxn == "pt_oa_arh") else DECLARED[rxn]
                document = {"run_diff": {"bonds": _bonds(declared), "keys": []}}
                (band / "band.json").write_text(json.dumps(document))
        monkeypatch.setattr(tool, "ROOT", root)
        assert tool.main(["--attempt", "2", "--require-pass"]) == code
        assert tool.main(["--attempt", "2"]) == 0
        text = (root / "GATE2.md").read_text()
        assert capsys.readouterr().out == text * 2
        assert not (root / "GATE.md").exists()
        lines = text.splitlines()
        assert lines[0] == tool.GATE2_HEADER
        assert [line.split()[1] for line in lines[1:6]] == list(GATE2)
        items = [line.split()[-2:] for line in lines[1:6]]
        if name == "pass":
            assert items == [
                ["expected=n/a", "item=PASS"],
                ["expected=n/a", "item=PASS"],
                ["expected=match", "item=PASS"],
                ["expected=n/a", "item=PASS"],
                ["expected=match", "item=PASS"],
            ]
            assert lines[7:] == ["GATE totals wall_s=18.750 grad_calls=90 hess_calls=10 passed=5/5"]
        elif name == "fail":
            assert items[3] == ["expected=n/a", "item=FAIL"]
            assert lines[7].endswith(" passed=4/5")
        else:
            assert " verdict=PASS " in lines[3]
            assert items[2] == ["expected=DIFF", "item=FAIL"]
            assert lines[7].endswith(" passed=4/5")
    (root / "runs/ru_ins_ch3/H/band/band.json").write_text(json.dumps({"run_diff": None}))
    tool.main(["--attempt", "2"])
    assert "expected=DIFF item=FAIL" in _gate_line((root / "GATE2.md").read_text(), "ru")
    (root / "runs/ru_ins_ch3/H/verdict.json").unlink()
    assert tool.main(["--attempt", "2"]) == 1
    assert "GATE missing ru\n" in (root / "GATE2.md").read_text()


def test_gate_attempt1_unchanged() -> None:
    """``report(ROOT)`` with no attempt argument is the committed ``GATE.md``, byte for byte."""
    text, recorded, passed = _tool("gate_report").report(ROOT)
    assert (ROOT / "GATE.md").read_bytes() == text.encode()
    assert (recorded, passed) == (len(GATE), 0)


RUNS = ROOT / "runs"


def _declared(rxn: str) -> set[tuple[tuple[int, ...], str]] | None:
    fixture = _json(REPO / "tests/data/metal" / rxn / "H/fixture.json")
    declared = fixture.get("expected_run_diff")
    if declared is None:
        return None
    return {(tuple(sorted(p)), action) for action, pairs in declared.items() for p in pairs}


def test_gate2_record_regenerates() -> None:
    """The committed ``GATE2.md`` is what the committed attempt-2 run directories give."""
    text, recorded, _ = _tool("gate_report").report(ROOT, 2)
    assert recorded == len(GATE2)
    assert (ROOT / "GATE2.md").read_bytes() == text.encode()


def test_gate2_items_follow_rule() -> None:
    """Each ``item`` is slice 09's PASS rule on the committed files and ``expected`` recomputed."""
    judge = _tool("run_metal").judge_slice09
    text = (ROOT / "GATE2.md").read_text()
    for family, (rxn, _, _) in GATE2.items():
        run_dir = RUNS / rxn / "H"
        verdict = _json(run_dir / "verdict.json")
        band = _optional(run_dir / "band/band.json")
        if band is None:
            assert verdict["reason"].startswith("band:exit_")
            reason = verdict["reason"]
        else:
            spin = None
            if family == "ni":
                points = (_optional(run_dir / "spin.json") or {}).get("points", [])
                spin = [point["lower"] for point in points]
            result = _optional(run_dir / "route/result.json") or {}
            reason = judge(band["failure"], verdict["route_exit"], result, spin) or "ok"
        outcome = "PASS" if reason == "ok" else "FAIL"
        assert (verdict["verdict"], verdict["reason"]) == (outcome, reason)
        declared = _declared(rxn)
        bonds = ((band or {}).get("run_diff") or {}).get("bonds")
        if declared is None:
            expected = "n/a"
        elif bonds is None:
            expected = "DIFF"
        else:
            got = {(tuple(sorted(b["atoms"])), b["action"]) for b in bonds}
            expected = "match" if got == declared else "DIFF"
        item = "PASS" if outcome == "PASS" and expected in ("match", "n/a") else "FAIL"
        line = _gate_line(text, family)
        assert f" verdict={outcome} reason={reason} " in line
        assert line.endswith(f" expected={expected} item={item}")


def test_gate2_run_records() -> None:
    """§5.10's charge and multiplicity, the pre-v0.7.0 snapshot, no cap, the ``runs`` root."""
    for rxn, charge, multiplicity in GATE2.values():
        run = _json(RUNS / rxn / "H/run.json")
        assert (run["rxn"], run["sub"]) == (rxn, "H")
        assert (run["charge"], run["multiplicity"]) == (charge, multiplicity)
        route = run["route_command"]
        assert route[route.index("--priors") + 1] == SNAPSHOT
        assert not [item for item in route if item.startswith("--max-grad-calls")]
        driver = run["driver_command"]
        assert driver[driver.index("--root") + 1] == "research/cores/v0.7.0/runs"
        assert run["root"] == "research/cores/v0.7.0/runs"


def test_gate2_grad_totals() -> None:
    """Each attempt-2 ``band.json`` holds the relax counts; the total is the three-way sum."""
    total = 0
    for rxn, _, _ in GATE2.values():
        run_dir = RUNS / rxn / "H"
        band = _json(run_dir / "band/band.json")
        relax = band["relax_grad_calls"]
        assert set(relax) == {"r", "p"} and all(isinstance(n, int) for n in relax.values())
        assert _json(run_dir / "verdict.json")["relax_grad"] == relax["r"] + relax["p"]
        route = _optional(run_dir / "route/result.json") or {}
        total += relax["r"] + relax["p"] + band["n_grad_calls"] + (route.get("n_grad_calls") or 0)
    assert f" grad_calls={total} " in (ROOT / "GATE2.md").read_text()


# ---- slice 12: the Pd panel tools and records (no GFN2) ---------------------------------------


def _xyz(path: Path) -> tuple[list[str], list[list[float]]]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], [[float(v) for v in r[1:4]] for r in rows]


def test_core_template_rule() -> None:
    """On the v0.6.0 Pd geometry the rule gives the 7-atom set and the stated order."""
    from eta_tsopt.library import covalent_graph, diff_reactant_product

    tool = _tool("make_core_template")
    data = REPO / "tests/data/pd_phcl"
    symbols, x_r = _xyz(data / "reactant.xyz")
    _, x_p = _xyz(data / "product.xyz")
    diff = diff_reactant_product(symbols, x_r, x_p)
    active = sorted({a for edge in (*diff.forming, *diff.breaking) for a in edge})
    graph = covalent_graph(symbols, x_r)
    order = tool.core_atoms(symbols, graph, active)
    assert set(order) == {0, 1, 2, 6, 12, 13, 17}
    assert order == [12, 13, 17, 0, 1, 2, 6]
    smarts = tool.core_smarts(symbols, graph, order)
    assert smarts == "[#46:1](~[#15:2])~[#15:3].[#17:4]~[#6:5](~[#6:6])~[#6:7]"


def test_core_smarts_ring_and_chain() -> None:
    """A ring closes with ``~<digit>``; every bond of the SMARTS is ``~``."""
    from rdkit import Chem

    tool = _tool("make_core_template")
    ring = tool.core_smarts(["C"] * 4, frozenset({(0, 1), (1, 2), (2, 3), (0, 3)}), [0, 1, 2, 3])
    assert ring == "[#6:1]1~[#6:2]~[#6:3]~[#6:4]~1"
    pattern = Chem.MolFromSmarts(ring)
    assert pattern is not None and pattern.GetNumBonds() == 4
    assert all(b.GetSmarts() == "~" for b in pattern.GetBonds())
    chain = tool.core_smarts(["C", "N", "O"], frozenset({(0, 1)}), [0, 1, 2])
    assert chain == "[#6:1]~[#7:2].[#8:3]"


def test_core_template_of_committed_run() -> None:
    """The gate's Pd H run gives a template that ``CoreTemplate3D`` would accept."""
    tool = _tool("make_core_template")
    document = tool.template_of(ROOT / "runs/pd_oa_arcl/H")
    assert set(document) == {
        "template_id",
        "reaction_class",
        "core_smarts",
        "core_symbols",
        "atom_map",
        "active_primitives",
        "command",
        "inputs",
    }
    assert document["template_id"] == "pd0_pph3x2_arcl_oa_v1"
    assert document["core_symbols"][0] == "Pd"
    assert set(document["inputs"]) == {"guess", "reactant", "product"}
    assert "/home/" not in json.dumps(document)
    n = len(document["atom_map"])
    for primitive in document["active_primitives"]:
        assert primitive["weight"] == 1.0 and all(0 <= i < n for i in primitive["atoms"])


def test_stall_verdict_rule() -> None:
    """Stop on ``core=0`` or a held-out FAIL; the counts stop only when they gate (R30)."""
    verdict = _tool("panel_report").stall_verdict
    assert verdict(30, 0, 5, 0, 5, "PASS", counts_gate=False) == (False, "S+R<40,C+T<15")
    assert verdict(30, 0, 5, 0, 5, "PASS", counts_gate=True) == (True, "S+R<40,C+T<15")
    assert verdict(50, 0, 20, 0, 0, "PASS", counts_gate=False) == (True, "core=0")
    assert verdict(50, 0, 20, 0, 3, "FAIL", counts_gate=False, heldout_gate=True) == (
        True,
        "heldout=FAIL",
    )
    assert verdict(50, 0, 20, 0, 3, "FAIL", counts_gate=False) == (False, "heldout=FAIL")
    assert verdict(50, 0, 20, 0, 0, "FAIL", counts_gate=False) == (True, "core=0,heldout=FAIL")
    assert verdict(50, 0, 20, 0, 3, "n/a", counts_gate=True) == (False, "none")
    assert verdict(30, 0, 5, 0, 0, "FAIL", counts_gate=False, heldout_gate=True)[1] == (
        "S+R<40,C+T<15,core=0,heldout=FAIL"
    )
    constants = _tool("panel_report")
    assert constants.V070_FAMILIES == ("pd",) and constants.V070_COUNTS_GATE is False
    assert constants.V070_HELDOUT_GATE is False


def _synthetic_run(root: Path, rxn: str, verdict: dict[str, Any], template: bool) -> Path:
    directory = root / rxn / "H"
    directory.mkdir(parents=True)
    out = f"research/cores/v0.7.0/runs/{rxn}/H/route"
    (directory / "run.json").write_text(json.dumps({"route_command": ["x", "--out", out]}))
    (directory / "verdict.json").write_text(json.dumps(verdict))
    if template:
        (directory / "template.json").write_text("{}")
    return directory


def test_build_core_table_merges_and_gaps(tmp_path: Path) -> None:
    """A PASS derives and replaces a gap; a FAIL becomes a gap; other families are untouched."""
    from eta_tsopt.library import CoreTable

    tool = _tool("build_core_table")
    shipped = CoreTable.load_shipped()
    table_path = tmp_path / "cores.json"
    other = {"template_id": "zz_other_v1", "reason": "kept"}
    CoreTable(shipped.templates, [*shipped.gaps, other]).dump(table_path)
    runs = Path("research/cores/v0.7.0/runs")
    runs_root = tmp_path / "root" / runs
    tool.REPO = tmp_path / "root"
    ids = {row[1]: row[2] for row in _tool("make_core_template").TYPES if row[0] == "pd"}
    for rxn in ids:
        passed = rxn == "pd_oa_arcl"
        verdict = (
            {"verdict": "PASS", "reason": "ok"}
            if passed
            else {
                "verdict": "FAIL",
                "reason": "route_exit_1",
            }
        )
        _synthetic_run(runs_root, rxn, verdict, template=passed)
    template = next(t for t in shipped.templates).model_dump(mode="json")
    template["template_id"] = ids["pd_oa_arcl"]

    def deriver(spec: Path, run: str) -> tuple[int, str]:
        assert spec.name == "template.json"
        assert run == "research/cores/v0.7.0/runs/pd_oa_arcl/H/route"
        return 0, json.dumps(template)

    lines = tool.build("pd", table_path, runs, deriver)
    assert lines[0] == f"BUILD {ids['pd_oa_arcl']} rxn=pd_oa_arcl core"
    after = CoreTable.load(table_path)
    assert ids["pd_oa_arcl"] in {t.template_id for t in after.templates}
    gaps = {g["template_id"]: g["reason"] for g in after.gaps}
    assert ids["pd_oa_arcl"] not in gaps
    assert gaps[ids["pd_oa_arbr"]] == "v0.7.0 GFN2 run: route_exit_1"
    assert gaps["zz_other_v1"] == "kept"
    first = table_path.read_bytes()
    tool.build("pd", table_path, runs, deriver)
    assert table_path.read_bytes() == first


def test_panel_records_regenerate() -> None:
    """Every committed ``PANEL.md``, ``SUMMARY.md`` and ``STALL.md`` is what the records give."""
    tool = _tool("panel_report")
    for panel in sorted((ROOT / "runs2").glob("*/PANEL.md")):
        assert panel.read_text() == tool.panel_text(panel.parent.name), panel
        assert "/home/" not in panel.read_text()
    summary = ROOT / "runs2/SUMMARY.md"
    if summary.is_file():
        assert summary.read_text() == tool.summary_text()
        assert "/home/" not in summary.read_text()
    stall = ROOT / "STALL.md"
    if stall.is_file():
        expected = "".join(tool.stall_line(f)[0] + "\n" for f in tool.families_run())
        assert stall.read_text() == expected
        assert "/home/" not in expected


def test_strict_rule_on_committed_gate_runs() -> None:
    """Each committed gate run that slice 09's rule passes has no check record under ``judge``."""
    tool = _tool("run_metal")
    seen = 0
    for run_dir in sorted(ROOT.glob("*/H")) + sorted((ROOT / "runs").glob("*/H")):
        verdict, band = _optional(run_dir / "verdict.json"), _optional(run_dir / "band/band.json")
        if verdict is None or band is None:
            continue
        family = run_dir.parent.name.split("_")[0]
        points = (_optional(run_dir / "spin.json") or {}).get("points", [])
        spin = [p["lower"] for p in points] if family == "ni" else None
        result = _optional(run_dir / "route/result.json") or {}
        args = (band["failure"], verdict["route_exit"], result, spin)
        if tool.judge_slice09(*args) is None:
            seen += 1
            assert tool.judge(*args) == "check_record_missing", run_dir
    assert seen >= 1


def _check(stage: str, failed: str | None, overlaps: list[float]) -> dict[str, Any]:
    active = [[0, 1, value] for value in overlaps]
    return {
        "stage": stage,
        "test_failed": failed,
        "soft_mode_overlaps": [{"freq_cm1": -10.0, "active": active}] if overlaps else [],
    }


def _verified(*checks: dict[str, Any]) -> dict[str, Any]:
    return {
        "converged": True,
        "irc_verified": True,
        "diagnostics": {
            "irc": {"irc_reaction_match": True, "n_below_cutoff": 1},
            "checks": list(checks),
        },
    }


def test_soft_mode_along_active_judge() -> None:
    """R23 on Pd: the returned stage's overlaps at or above 0.30 fail; no record fails."""
    tool = _tool("run_metal")
    assert tool.SOFT_MODE_OVERLAP_MAX == 0.30
    ok = _verified(_check("2_direct", None, [0.1, 0.29]))
    assert tool.judge(None, 0, ok, None) is None
    assert tool.soft_mode_max_overlap(ok) == 0.29
    edge = _verified(_check("2_direct", None, [0.3]))
    assert tool.judge(None, 0, edge, None) == "soft_mode_along_active"
    # The returned stage is the last record with test_failed null; earlier failures are ignored.
    later = _verified(_check("1_prfo", "irc", [0.9]), _check("2_direct", None, [0.0]))
    assert tool.judge(None, 0, later, None) is None
    assert tool.judge(None, 0, _verified(), None) == "check_record_missing"
    assert tool.judge(None, 0, _verified(_check("1", "irc", [])), None) == "check_record_missing"
    # The rule sits after n_below_cutoff and before the spin test.
    bad = _verified(_check("2_direct", None, [0.5]))
    assert tool.judge(None, 0, bad, [3]) == "soft_mode_along_active"
    bad["diagnostics"]["irc"]["n_below_cutoff"] = 2
    assert tool.judge(None, 0, bad, None) == "n_below_cutoff_2"
    assert tool.soft_mode_max_overlap(_verified(_check("2_direct", None, []))) is None


def test_verdict_checks_and_traj_command() -> None:
    """``checks`` is ``<stage>:<test_failed|pass>``; the route command carries ``--traj``."""
    tool = _tool("run_metal")
    result = _verified(_check("1_prfo", "irc", []), _check("2_direct", None, []))
    assert tool.checks_summary(result) == "1_prfo:irc,2_direct:pass"
    assert tool.checks_summary({}) == "none"
    band, route = tool._commands("fx", "run", 0, 1, traj=True)
    assert "--traj" in route and "--traj" not in band
    assert "--traj" not in tool._commands("fx", "run", 0, 1)[1]


def _write_pd_run(
    root: Path, rxn: str, sub: str, verdict: str, checks: list[dict[str, Any]]
) -> Path:
    run = root / rxn / sub
    (run / "route").mkdir(parents=True)
    (run / "run.json").write_text("{}")
    fields = dict.fromkeys(_tool("panel_report").FIELDS)
    fields.update(verdict=verdict, reason="ok" if verdict == "PASS" else "x")
    (run / "verdict.json").write_text(json.dumps(fields))
    start = {"source_stage": "2_direct.prfo", "step": 7}
    diagnostics = {"checks": checks, "tier3_start": start}
    (run / "route/result.json").write_text(json.dumps({"diagnostics": diagnostics}))
    return run


def test_summary_lines(tmp_path: Path) -> None:
    """``SUMMARY.md``: PANEL2, HELDOUT, the F12 sentence, RECHECK and ARAR; no home path."""
    tool = _tool("panel_report")
    runs, held = tmp_path / "runs2", tmp_path / "heldout"
    record = {
        "stage": "2_direct",
        "test_failed": "irc",
        "n_below_cutoff": 2,
        "imaginary_cm1": [-120.0, -60.0],
        "soft_imaginary_cm1": [-60.0],
        "forward": {"ran": True, "stop_reason": "converged"},
        "backward": {"ran": False},
        "reaction_match": None,
        "frequencies_cm1": [5.0, -120.0, 9.0, 1.0, 2.0, 3.0, 4.0],
    }
    _write_pd_run(runs, "pd_oa_arbr", "F", "FAIL", [record])
    _write_pd_run(runs, "pd_re_arar", "H", "PASS", [{**record, "test_failed": None}])
    (held / "pd").mkdir(parents=True)
    (held / "pd/verdict.json").write_text(json.dumps({"verdict": "FAIL", "reason": "x"}))
    text = tool.summary_text(runs, held)
    assert text == tool.summary_text(runs, held)
    lines = text.splitlines()
    assert "PANEL2 passed=1/25" in lines
    assert "first panel (slice 12, uncommitted, R31): 3/25" in lines
    assert "HELDOUT pd verdict=FAIL reason=x" in lines
    assert "only out-of-sample evidence for K_INIT (ADR-0072)" in text
    r44 = "so in v0.7.0 K_INIT and ΔE_ill have no out-of-sample evidence (R44)."
    assert r44 in text
    (held / "pd/verdict.json").write_text(json.dumps({"verdict": "PASS", "reason": "ok"}))
    assert r44 not in tool.summary_text(runs, held)
    (held / "pd/verdict.json").write_text(json.dumps({"verdict": "FAIL", "reason": "x"}))
    recheck = next(line for line in lines if line.startswith("RECHECK pd_oa_arbr/F"))
    assert "test_failed=irc n_below_cutoff=2 imaginary_cm1=-120.0,-60.0" in recheck
    assert "forward=true/converged backward=false/None reaction_match=null" in recheck
    assert "ARAR H verdict=PASS reason=ok" in lines
    assert "ARAR H lowest6=-120.00,1.00,2.00,3.00,4.00,5.00" in lines
    assert any(
        line == "CHECKS pd_re_arar/H 2_direct:pass  tier3_start=2_direct.prfo:7" for line in lines
    )
    assert "/home/" not in text and str(tmp_path) not in text


def _synthetic_packed_run(tmp_path: Path) -> Path:
    """A run that was packed by ``traj_pack.py``: two streams, one with ``fmax``."""
    from eta_tsopt.traj import XYZTrajectoryRecorder

    pack = _tool("traj_pack")
    run = tmp_path / "runs/pd_oa_arcl/H"
    route = XYZTrajectoryRecorder(run / "route/traj", ["H", "H"])
    for step, (energy, fmax) in enumerate([(-1.0, 0.5), (-1.5, 0.01), (-1.25, 0.2)]):
        route.frame(
            "2_direct.prfo",
            [[0, 0, 0], [0, 0, 1.0 + step]],
            step=step,
            energy_eh=energy,
            fmax_eh_per_ang=fmax,
        )
    band = XYZTrajectoryRecorder(run / "band", ["H", "H"])
    for image, energy in enumerate([-2.0, -1.75]):
        band.frame("band/L0/band_final", [[0, 0, 0], [0, 0, 1.0]], image=image, energy_eh=energy)
    assert pack.main([str(run)]) == 0
    return run


def test_traj_lines_and_run_md(tmp_path: Path) -> None:
    """``TRAJ`` lines and ``RUN.md`` come from the packed frames, with no home path."""
    tool = _tool("panel_report")
    run = _synthetic_packed_run(tmp_path)
    assert tool.traj_lines(run) == [
        "TRAJ band/band/L0/band_final.xyz.gz frames=2 e_first=-2.00000000 e_last=-1.75000000 "
        "min_fmax_frame=",
        "TRAJ route/traj/2_direct.prfo.xyz.gz frames=3 e_first=-1.00000000 e_last=-1.25000000 "
        "min_fmax_frame=1",
    ]
    text = tool.run_md(run)
    assert text is not None and text == tool.run_md(run)
    assert text.startswith("# RUN pd_oa_arcl/H: ")
    assert "## route/traj/2_direct.prfo.xyz.gz (frames=3)" in text
    assert "| 1 | 1 | -1.50000000 |" in text and "| 1 | 1 | -1.75000000 |" in text
    assert "/home/" not in text and str(tmp_path) not in text
    assert tool.traj_lines(tmp_path / "runs/pd_oa_arcl/Me") == []
    assert tool.run_md(tmp_path / "runs/pd_oa_arcl/Me") is None


def test_panel_text_carries_traj_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """``PANEL.md`` puts a run's ``TRAJ`` lines under its ``RUN`` line; other runs gain none."""
    tool = _tool("panel_report")
    run = _synthetic_packed_run(tmp_path)
    (run / "run.json").write_text("{}")
    verdict = dict.fromkeys(tool.FIELDS)
    verdict.update(verdict="PASS", band_grad=1, relax_grad=1, route_grad=1, route_hess=0)
    (run / "verdict.json").write_text(json.dumps(verdict))
    tool.key_lines = lambda rxn, directories: []
    tool.core_line = lambda rxn, table: "CORE x"
    text = tool.panel_text("pd_oa_arcl", tmp_path / "runs", table=object())
    lines = text.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("RUN pd_oa_arcl/H "))
    assert [line.split()[0] for line in lines[at : at + 4]] == ["RUN", "CHECKS", "TRAJ", "TRAJ"]
    assert lines[at + 4] == "RUN pd_oa_arcl/Me missing"
    assert str(tmp_path) not in text


def test_panel_band_line(tmp_path: Path) -> None:
    """``PANEL.md`` gains a ``BAND`` line after the ``RUN`` line, from ``band/band.json``."""
    tool = _tool("panel_report")
    run = tmp_path / "runs/pd_oa_arcl/H"
    (run / "band").mkdir(parents=True)
    (run / "run.json").write_text("{}")
    verdict = dict.fromkeys(tool.FIELDS)
    verdict.update(verdict="PASS", band_grad=1, relax_grad=1, route_grad=1, route_hess=0)
    (run / "verdict.json").write_text(json.dumps(verdict))
    tool.key_lines = lambda rxn, directories: []
    tool.core_line = lambda rxn, table: "CORE x"

    def panel() -> list[str]:
        return tool.panel_text("pd_oa_arcl", tmp_path / "runs", table=object()).splitlines()

    (run / "band/band.json").write_text(json.dumps({"converged": True}))
    lines = panel()
    at = next(i for i, line in enumerate(lines) if line.startswith("RUN pd_oa_arcl/H "))
    assert lines[at + 1] == "BAND pd_oa_arcl/H levels=n/a"
    levels = [
        {"n_grad_calls": 65, "peak_minus_neighbour_kcal": 0.1, "threshold_kcal": 0.5},
        {"n_grad_calls": 50, "peak_minus_neighbour_kcal": 2.0, "threshold_kcal": 0.02},
    ]
    document = {"refinements": levels, "peak_ill_defined": False, "guess_level": 1}
    (run / "band/band.json").write_text(json.dumps({**document, "n_grad_calls": 115}))
    first = panel()
    assert first[at + 1] == (
        "BAND pd_oa_arcl/H levels=2 peak_ill_defined=false guess_level=1 grad_total=115 "
        "grad_per_level=65,50 margins_kcal=0.1000,2.0000 thresholds_kcal=0.5000,0.0200"
    )
    assert first == panel() and "/home/" not in "\n".join(first)
    (run / "band/band.json").unlink()
    assert not any(line.startswith("BAND ") for line in panel())
