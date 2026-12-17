"""The measurement driver and its reporter (release-0.7.0 slice 21). No GFN2."""

import hashlib
import inspect
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from core_surrogate import SYMBOLS, CoreSurrogate, reactant, saddle_start
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators.analytical import LEPSCalculator, leps_state
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.opt.neb_idpp import idpp_seed
from eta_tsopt.opt.objective import Objective

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "research/cores/v0.7.0/tools"
CORES = "research/cores/v0.7.0"
PRODUCT = np.array(
    [
        [-1.4, -0.7, 0.0],
        [1.4, -0.7, 0.0],
        [-1.4, 0.7, 0.0],
        [1.4, 0.7, 0.0],
        [-2.41, -1.1, 0.0],
        [-2.41, 1.1, 0.0],
    ]
).reshape(-1)


def _tool(name: str) -> ModuleType:
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _xyz(path: Path, symbols: list[str], x: Any) -> None:
    rows = [f"{s} {a:.6f} {b:.6f} {c:.6f}" for s, (a, b, c) in zip(symbols, np.reshape(x, (-1, 3)))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([str(len(symbols)), "", *rows]) + "\n")


def _surrogate_repo(repo: Path, rxn: str) -> None:
    fixture = repo / "tests/data/metal" / rxn / "H"
    _xyz(fixture / "r_run.xyz", SYMBOLS, reactant())
    _xyz(fixture / "p_run.xyz", SYMBOLS, PRODUCT)
    meta = {"charge": 0, "multiplicity": 1, "eta2_atoms": [0, 1]}
    (fixture / "fixture.json").write_text(json.dumps(meta))
    band = repo / CORES / rxn / "H/band"
    _xyz(band / "guess.xyz", SYMBOLS, saddle_start())
    _xyz(band / "r_relaxed.xyz", SYMBOLS, reactant())
    _xyz(band / "p_relaxed.xyz", SYMBOLS, PRODUCT)


def _driver(repo: Path, monkeypatch: pytest.MonkeyPatch, calculator: Any = None) -> ModuleType:
    tool = _tool("measure")
    monkeypatch.setattr(tool, "REPO", repo)
    monkeypatch.setattr(tool, "make_calculator", lambda: calculator or CoreSurrogate())
    monkeypatch.setattr(tool, "xtb_version_line", lambda: "xtb version (test)")
    return tool


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def _run_dir(tool: ModuleType, repo: Path, item: int, rxn: str) -> Path:
    return Path(repo / CORES / "measure" / tool.ITEM_DIRS[item] / rxn)


def test_refuses_existing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An existing run.json: exit 2, untouched, no calculator."""
    tool = _driver(tmp_path, monkeypatch)

    def forbidden() -> None:
        raise AssertionError("a calculator was constructed")

    monkeypatch.setattr(tool, "make_calculator", forbidden)
    for item, rxn in tool.PLAN:
        existing = _run_dir(tool, tmp_path, item, rxn) / "run.json"
        existing.parent.mkdir(parents=True)
        existing.write_text('{"status": "started"}')
        assert tool.main(["--item", str(item), "--rxn", rxn]) == 2
        assert capsys.readouterr().out == f"MEASURE {item} {rxn} REFUSED reason=exists\n"
        assert existing.read_text() == '{"status": "started"}'
        assert [p.name for p in existing.parent.iterdir()] == ["run.json"]


@pytest.mark.parametrize(("item", "rxn"), [(1, "ni_oa_arcl"), (4, "pd_oa_arcl"), (8, "rh_52_re")])
def test_refuses_unplanned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, item: int, rxn: str
) -> None:
    """A pair outside the plan: exit 2, nothing written."""
    tool = _driver(tmp_path, monkeypatch)
    assert tool.main(["--item", str(item), "--rxn", rxn]) == 2
    assert not (tmp_path / CORES / "measure").exists()


# The two exceptions to "every parameter is a labelled setting" (lead readings, PROOF.md).
_SCAN_TUNABLES = {"masses", "k_eff", "motif_max_bound", "bystander_exempt"}
_RUN_INPUTS = {"active_primitives"}
# Item 3(d) names GeodesicMinimizer.fmax "measurement" although the signature has no default:
# the SPEC's specific line wins over the general rule (lead ruling Q2 A).
_NAMED_MEASUREMENT = (3, "GeodesicMinimizer", "fmax")
# Parameters added to a frozen tool's target after slice 21 (R38): the tool's record stays as it
# was, so each is checked here by its default and left out of the comparison. Keyed by
# ``target.__qualname__``.
_ADDED_AFTER = {
    "IRCVerifier": {"keep_soft_modes": False},
    "GeodesicPRFOOptimizer": {"recorder": None},
    "GeodesicLanczosRFO": {"recorder": None},
    "GeodesicMinimizer": {"recorder": None},
    "Subspace2NProber": {"recorder": None},
    "BracketedBisectionScanner": {"recorder": None},
    "ClimbingImageNEB": {"recorder": None},
}
# Defaults the library changed after slice 21 (R39; ADR-0074): ``(measured default, live default)``.
# The tool still passes the measured value, so its label is checked against the measured default.
# Keyed by ``target.__qualname__``.
_CHANGED_AFTER = {
    "BracketedBisectionScanner": {"max_relax_steps": (200, 500)},
    "Subspace2NProber": {"max_relax_steps": (200, 500)},
}


def test_settings_cover_signatures() -> None:
    """Every parameter is recorded, with the right label."""
    tool = _tool("measure")
    for item in range(1, 7):
        record = tool.settings_record(item)
        for name, (target, values) in tool.SETTINGS[item].items():
            parameters = inspect.signature(target).parameters
            expected = set(parameters) - {"self", "coords"}
            for added, default in _ADDED_AFTER.get(target.__qualname__, {}).items():
                assert parameters[added].default == default, (item, name, added)
                expected.discard(added)
            changed = _CHANGED_AFTER.get(target.__qualname__, {})
            for key, (measured, live) in changed.items():
                assert parameters[key].default == live, (item, name, key)
                assert tool._MEASURED_DEFAULTS[(target, key)] == measured, (item, name, key)
            if name == "BracketedBisectionScanner.scan":
                expected = _SCAN_TUNABLES
            if isinstance(values.get("active_primitives"), tool.Data):
                expected -= _RUN_INPUTS
            rows = record[name]
            assert set(rows) - {"coords"} == expected, (item, name)
            for key, row in rows.items():
                default = parameters[key].default
                if key in changed:
                    default = changed[key][0]
                if target is tool.Molecule:
                    field = tool.Molecule.model_fields[key]
                    default = (
                        inspect.Parameter.empty
                        if field.is_required()
                        else field.get_default(call_default_factory=True)
                    )
                if (item, name, key) == _NAMED_MEASUREMENT:
                    label = "measurement"
                elif default is inspect.Parameter.empty:
                    label = "required"
                elif row["value"] == tool._plain(default):
                    label = "default"
                else:
                    label = "measurement"
                assert row["source"] == label, (item, name, key)


def test_measurement_settings_named() -> None:
    """Only the SPEC's settings are ``measurement``, each why'd."""
    tool = _tool("measure")
    found = {}
    for item in range(1, 8):
        for name, rows in tool.settings_record(item).items():
            for key, row in rows.items():
                if row["source"] == "measurement":
                    assert row["why"]
                    found[item, name, key] = row["value"]
    assert set(found) == {
        (3, "GeodesicMinimizer", "fmax"),
        (3, "GeodesicMinimizer", "frozen_primitive_indices"),
        (4, "geometry", "si_h_target_ang"),
        (4, "frozen.GeodesicMinimizer", "frozen_primitive_indices"),
        (5, "ClimbingImageNEB", "max_iter"),
    }
    assert found[4, "geometry", "si_h_target_ang"] == 1.7
    assert found[5, "ClimbingImageNEB", "max_iter"] == 5000


_FIELDS = (
    "item rxn command inputs settings xtb_version eta_tsopt_version status exit stop_reason "
    "outcome counts wall_s"
).split()
_ITEM_CASES = {
    1: ("pd_oa_arcl", {"prfo", "irc", "irc_reaction_match", "declared_reaction_match"}, ["ts"]),
    2: ("pd_oa_arcl", {"scan"}, ["scan"]),
    3: ("rh_52_re", {"probe", "relax"}, ["relax_end"]),
    4: ("pt_oa_sih", {"frozen", "released", "distances"}, ["frozen", "released"]),
    5: ("ni_oa_arcl", {"band", "guess_vs_r_relaxed"}, ["guess", "band_final"]),
    6: ("pd_oa_arcl", {"lanczos"}, ["lanczos_end"]),
}


@pytest.mark.parametrize("item", sorted(_ITEM_CASES))
def test_items_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, item: int) -> None:
    """Each item writes its record, deterministically but for ``wall_s``."""
    rxn, fields, geometries = _ITEM_CASES[item]
    outputs = []
    for name in ("a", "b"):
        repo = tmp_path / name
        _surrogate_repo(repo, rxn)
        tool = _driver(repo, monkeypatch)
        code = tool.main(["--item", str(item), "--rxn", rxn])
        directory = _run_dir(tool, repo, item, rxn)
        run = _json(directory / "run.json")
        assert code == run["exit"] and code in (0, 1)
        assert run["status"] == "finished"
        assert set(_FIELDS) | fields <= set(run)
        assert run["settings"] == json.loads(json.dumps(tool.settings_record(item)))
        history = _json(directory / "history.json")["evaluations"]
        counts = run["counts"]
        assert counts["hess_calls"] == sum(e["hessian"] for e in history)
        assert counts["grad_calls"] == sum(not e["hessian"] for e in history) > 0
        for geometry in geometries:
            assert (directory / f"{geometry}.xyz").is_file()
        run.pop("wall_s")
        files = {p.name: p.read_bytes() for p in directory.iterdir() if p.name != "run.json"}
        outputs.append((run, files))
        assert not [p for p in directory.iterdir() if str(tmp_path) in p.read_text()]
    assert outputs[0] == outputs[1]
    if item == 6:
        assert "curvature_history.json" in outputs[0][1]
    if item == 5:
        assert "force_history.json" in outputs[0][1]


def test_search_runs_the_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Item 1 from the surrogate's saddle start converges, so the IRC and both matches record."""
    _surrogate_repo(tmp_path, "pd_oa_arcl")
    tool = _driver(tmp_path, monkeypatch)
    assert tool.main(["--item", "1", "--rxn", "pd_oa_arcl"]) == 0
    directory = _run_dir(tool, tmp_path, 1, "pd_oa_arcl")
    run = _json(directory / "run.json")
    assert run["prfo"]["converged"] and run["irc"]["n_below_cutoff"] == 1
    assert isinstance(run["irc_reaction_match"], bool)
    assert (directory / "irc_forward.xyz").is_file()
    assert (directory / "irc_backward.xyz").is_file()


def test_recorder_transparent() -> None:
    """Results pass unchanged; the counts are the Objective's."""
    tool = _tool("measure")
    recorder = tool.Recorder(LEPSCalculator())
    state = leps_state([[0.0, 0, 0], [0.9, 0, 0], [1.9, 0, 0]])
    objective = Objective(recorder, state)
    x = state.coords_array().ravel()
    for step, hessian in ((0.0, False), (0.01, True), (0.02, False)):
        moved = state.with_coordinates(x + step)
        direct = LEPSCalculator().evaluate(moved, forces=True, hessian=hessian)
        through = tool.Recorder(LEPSCalculator()).evaluate(moved, forces=True, hessian=hessian)
        assert through.energy_hartree == direct.energy_hartree
        assert np.array_equal(through.forces_hartree_per_bohr, direct.forces_hartree_per_bohr)
        if hessian:
            assert np.array_equal(
                through.hessian_hartree_per_bohr2, direct.hessian_hartree_per_bohr2
            )
        objective.at(x + step, hessian=hessian)
    assert (recorder.grad_calls, recorder.hess_calls) == (
        objective.n_grad_calls,
        objective.n_hess_calls,
    )
    assert recorder.fd_gradient_runs == objective.n_fd_gradient_runs


def test_idpp_explicit_equals_default() -> None:
    """Item 5's explicit interpolators give the default seed."""
    tool = _tool("measure")
    explicit = idpp_seed(
        reactant(),
        PRODUCT,
        band=tool._build(5, "IDPPBandInterpolator"),
        per_image=tool._build(5, "IDPPInterpolator"),
    )
    default = idpp_seed(reactant(), PRODUCT)
    assert explicit.method == default.method
    assert np.array_equal(explicit.path, default.path)


def test_error_text_scrubbed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A home path in an error is recorded as <home>."""
    home = "/home/" + "someone"

    class Failing:
        def evaluate(self, state: Any, **kwargs: Any) -> Any:
            raise CalculatorRunError(f"no file {home}/xtb and {Path.home()}/xtb")

    _surrogate_repo(tmp_path, "pd_oa_arcl")
    tool = _driver(tmp_path, monkeypatch, Failing())
    assert tool.main(["--item", "6", "--rxn", "pd_oa_arcl"]) == 1
    directory = _run_dir(tool, tmp_path, 6, "pd_oa_arcl")
    text = (directory / "run.json").read_text()
    assert _json(directory / "run.json")["status"] == "finished"
    assert "<home>/xtb and <home>/xtb" in text
    assert home not in text and str(tmp_path) not in text


# A synthetic Ru complex: Ru, an S-N ligand with one N-H, and an NHC.
_RU = [
    ("Ru", 0.0, 0.0, 0.0),
    ("S", 2.3125, 0.0, 0.0),
    ("N", 3.9125, 0.0, 0.0),
    ("H", 4.4125, 0.8625, 0.0),
    ("C", -2.0125, 0.0, 0.0),
    ("N", -2.7125, 1.1625, 0.0),
    ("N", -2.7125, -1.1625, 0.0),
]
_S_H = ("H", 2.3125, 1.3375, 0.0)


def _ru_repo(repo: Path, root: Path) -> None:
    fixture = repo / "tests/data/metal/ru_22_form/H"
    fixture.mkdir(parents=True)
    symbols = [a[0] for a in _RU]
    _xyz(fixture / "r_run.xyz", symbols, [a[1:] for a in _RU])
    (fixture / "fixture.json").write_text(json.dumps({"charge": 0}))
    (repo / CORES / "tools").mkdir(parents=True)
    shutil.copy(TOOLS / "ru_heldout.py", repo / CORES / "tools/ru_heldout.py")
    rows = []
    for case in ("TS_trans", "TS_cis"):
        for part in ("", "/r_key", "/p_key"):
            rel = f"ru/{case}{part}.xyz"
            atoms = [*_RU, _S_H]
            _xyz(root / rel, [a[0] for a in atoms], [a[1:] for a in atoms])
            digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
            rows.append(f"| `{rel}` | `{digest}` |")
    sources = repo / "tests/data/heldout/ru/SOURCES.md"
    sources.parent.mkdir(parents=True)
    sources.write_text("- Charge 0, multiplicity 1 (x).\n\n## Files\n\n" + "\n".join(rows) + "\n")


def _assert_no_coordinates(compare_text: str, run_text: str, source: str) -> None:
    """No decimal number and no source coordinate in item 7's two files.

    ``run.json`` has exactly two decimals of its own (lead ruling Q4 A): the ``v0.7.0`` path
    segment and the value of ``eta_tsopt_version``. Only those are removed, by exact match.
    """
    version = json.loads(run_text)["eta_tsopt_version"]
    field = f'"eta_tsopt_version": {json.dumps(version)}'
    assert field in run_text
    stripped = run_text.replace(field, '"eta_tsopt_version": ""').replace("/v0.7.0/", "//")
    for text in (compare_text, stripped):
        assert not re.search(r"\d\.\d", text)
        for token in source.split():
            if re.search(r"\d\.\d", token):
                assert token not in text


def test_item7_no_coordinates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Counts only; absent or changed files give exit 3."""
    repo, root = tmp_path / "repo", tmp_path / "held"
    _ru_repo(repo, root)
    tool = _driver(repo, monkeypatch)
    monkeypatch.setattr(tool, "make_calculator", lambda: pytest.fail("a calculator"))
    command = ["--item", "7", "--rxn", "ru_22_form"]
    directory = _run_dir(tool, repo, 7, "ru_22_form")

    assert tool.main(command, heldout_root=tmp_path / "absent") == 3
    assert not directory.exists()
    changed = root / "ru/TS_cis.xyz"
    original = changed.read_bytes()
    changed.write_bytes(original + b"\n")
    assert tool.main(command, heldout_root=root) == 3
    assert not directory.exists()
    changed.write_bytes(original)

    assert tool.main(command, heldout_root=root) == 0
    assert sorted(p.name for p in directory.iterdir()) == ["compare.json", "run.json"]
    compare_text = (directory / "compare.json").read_text()
    run_text = (directory / "run.json").read_text()
    source = changed.read_text()
    _assert_no_coordinates(compare_text, run_text, source)
    compare = json.loads(compare_text)
    assert compare["fixture"]["s_ligand"]["n_h_on_s"] == 0
    assert compare["source"]["TS_trans"]["s_ligand"]["n_h_on_s"] == 1
    assert compare["source"]["TS_cis"]["s_ligand"]["n_h_on_n"] == 1
    assert compare["fixture"]["nhc"]["formula"] == "C1N2"
    # The fixture's S (id 1) carries no H; the source's multiset holds no 0.
    assert compare["differ"] == {"TS_trans": [1], "TS_cis": [1]}

    # The check itself: one planted decimal in either file fails it.
    planted_compare = json.dumps({**compare, "planted": 2.3125})
    with pytest.raises(AssertionError):
        _assert_no_coordinates(planted_compare, run_text, source)
    for planted in (2.3125, "v0.8.1", "0.7.0"):
        planted_run = json.dumps({**json.loads(run_text), "planted": planted})
        with pytest.raises(AssertionError):
            _assert_no_coordinates(compare_text, planted_run, source)


def _synthetic_runs(report: ModuleType, repo: Path) -> None:
    for directory, item, rxn in report.PAIRS:
        path = repo / report.MEASURE / directory / rxn / "run.json"
        path.parent.mkdir(parents=True)
        record = {
            "item": item,
            "rxn": rxn,
            "status": "finished",
            "exit": 0,
            "stop_reason": "converged",
            "outcome": "converged",
            "counts": {"grad_calls": 2, "hess_calls": 1, "fd_gradient_runs": 6},
            "wall_s": 1.5,
            "band": {"energy": 1.23456789, "trace": list(range(20))},
        }
        path.write_text(json.dumps(record))


def test_report_regenerates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The block is byte-stable and the reading is kept."""
    report, tool = _tool("measure_report"), _tool("measure")
    assert [(i, r) for _, i, r in report.PAIRS] == list(tool.PLAN)
    assert [d for d, _, _ in report.PAIRS] == [tool.ITEM_DIRS[i] for i, _ in tool.PLAN]
    monkeypatch.setattr(report, "REPO", tmp_path)
    assert report.main([]) == 1
    page = tmp_path / report.MEASURE / "MEASURE.md"
    assert "MEASURE missing 1 pd_oa_arcl" in page.read_text()
    page.write_text(page.read_text() + "\n## Reading\n\nkept  \n")
    _synthetic_runs(report, tmp_path)
    assert report.main([]) == 0
    first = page.read_bytes()
    assert report.main([]) == 0
    assert page.read_bytes() == first
    text = first.decode()
    assert text.endswith("\n## Reading\n\nkept  \n")
    assert "band.energy=1.23457" in text and "band.trace.n=20 band.trace.last=19" in text
    assert "MEASURE totals grad_calls=22 hess_calls=11 fd_gradient_runs=66" in text
    assert "pairs=11/11" in text

    committed = REPO / report.MEASURE / "MEASURE.md"
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", f"{report.MEASURE}/MEASURE.md"],
        cwd=REPO,
        capture_output=True,
        check=False,
    )
    if tracked.returncode == 0:
        page_text = committed.read_text()
        assert report.render(page_text, report.generate(REPO)[0]) == page_text


def test_committed_runs() -> None:
    """Committed run directories are planned, finished and home-free."""
    tool = _tool("measure")
    listed = subprocess.run(
        ["git", "ls-files", f"{CORES}/measure"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    planned = {f"{CORES}/measure/{tool.ITEM_DIRS[i]}/{r}": (i, r) for i, r in tool.PLAN}
    for rel in listed:
        assert not re.search(r"/(?:home|Users)/[A-Za-z0-9_.-]+", (REPO / rel).read_text()), rel
        if rel == f"{CORES}/measure/MEASURE.md":
            continue
        directory = rel.rsplit("/", 1)[0]
        assert directory in planned, rel
        run = _json(REPO / directory / "run.json")
        item, rxn = planned[directory]
        assert (run["item"], run["rxn"], run["status"]) == (item, rxn, "finished")
        assert run["settings"] == json.loads(json.dumps(tool.settings_record(item)))
