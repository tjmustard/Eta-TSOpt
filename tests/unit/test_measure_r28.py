"""The R28 driver (release-0.7.0 slice 35). No GFN2: the router, band and xtb are stubs."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt import cli
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.scan import BracketedBisectionScanner

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = "research/cores/v0.7.0"
OUT = f"{CORES}/measure-r28"
TOOL = REPO / CORES / "tools" / "measure_r28.py"
XTB_MESSAGES = {
    "xtb timed out after 600 s\ntail": "timeout",
    "cannot run /opt/xtb: [Errno 2]": "launch",
    "xtb exited with 1\ntail": "exit_nonzero",
    "xtb wrote no 'gradient' file\ntail": "no_file",
    "cannot parse xtb output: ValueError('x')\ntail": "unparsable",
    "xtb returned a non-finite value\ntail": "non_finite",
}


class Stop(Exception):
    """Raised by a spy router so no calculator is built."""


def load() -> ModuleType:
    """Load the tool by file path, writing no bytecode."""
    module = ModuleType("measure_r28")
    module.__file__ = str(TOOL)
    exec(compile(TOOL.read_text(encoding="utf-8"), str(TOOL), "exec"), module.__dict__)
    return module


@pytest.fixture
def tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The tool on a copy of its inputs under ``tmp_path/repo``; snapshot and xtb stubbed."""
    module = load()
    repo = tmp_path / "repo"
    for paths in (*module.INPUTS.values(), module.SOURCE.values()):
        for path in paths:
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / path, repo / path)
    monkeypatch.setattr(module, "REPO", repo)
    monkeypatch.chdir(repo)
    monkeypatch.setattr(module.snapshots, "snapshot_status", lambda sha: "ok")
    monkeypatch.setattr(module.snapshots, "snapshot_file", lambda sha: repo / "priors.json")
    monkeypatch.setattr(module.run_metal, "_xtb_version_line", lambda: "xtb version 6.8.0 (stub)")
    monkeypatch.setattr(cli, "_load_priors", lambda path: "PRIORS")
    return module


def files_under(root: Path) -> dict[str, bytes]:
    """Every file under ``root`` and its bytes."""
    return {
        str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()
    }


def fake_result(scan: dict[str, Any] | None, *, converged: bool = True) -> Any:
    """A route result with the fields the tool reads."""
    diagnostics: dict[str, Any] = {
        "stages": ["1.5", "2:direct", "guess", "scan"],
        "escalations": [],
        "irc": {"irc_reaction_match": True},
    }
    if scan is not None:
        diagnostics["scan"] = scan
    return SimpleNamespace(
        diagnostics=diagnostics,
        converged=converged,
        irc_verified=converged,
        tier_used="scan",
        method_used="scan_prfo",
        n_grad_calls=12,
        n_hess_calls=3,
        wall_time_sec=1.5,
    )


def scan_of(stop: str, prfo: str | None = None) -> dict[str, Any]:
    """A route scan record that stopped on ``stop``."""
    scan: dict[str, Any] = {
        "converged": stop == "converged",
        "stop_reason": stop,
        "n_records": 7,
        "bracket": [0.4, 0.8] if stop == "converged" else [None, None],
        "best_displacement": 0.6,
        "best_energy_eh": -1.0,
        "settings": {"max_total_disp": 1.11},
        "relax_stop_reason": None,
        "actives": [],
    }
    if prfo is not None:
        scan["prfo"] = {"stop_reason": prfo, "n_steps": 4, "n_hessian_refreshes": 0}
    return scan


@pytest.mark.parametrize("item", ["ni-reach", "rh-reach", "ru-band"])
@pytest.mark.parametrize("status", ["started", "finished"])
def test_refuses_existing(tool: ModuleType, monkeypatch: pytest.MonkeyPatch, item, status):
    """An existing run.json gives exit 2, stays byte-identical, and builds no calculator."""
    run_dir = tool.REPO / OUT / item
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({"status": status}), encoding="utf-8")
    before = files_under(run_dir)

    def forbidden(*args, **kwargs):
        raise AssertionError("a calculator was built")

    monkeypatch.setattr(tool, "check_inputs", forbidden)
    monkeypatch.setattr(cli, "_search", forbidden)
    monkeypatch.setattr(tool.run_metal, "_call", forbidden)
    assert tool.main(["--item", item]) == 2
    assert files_under(run_dir) == before


@pytest.mark.parametrize("argv", [[], ["--item"], ["--item", "pt"], ["--report", "x"], ["-h"]])
def test_bad_argument_exits_2(tool: ModuleType, argv):
    """Any other argument exits 2."""
    assert tool.main(argv) == 2


def _input_case(tool: ModuleType, monkeypatch: pytest.MonkeyPatch, item: str, case: str) -> str:
    if case == "sha256":
        path = tool.INPUTS[item][0]
        with (tool.REPO / path).open("a", encoding="utf-8") as handle:
            handle.write("\n")
        return f"sha256:{path}"
    if case == "command":
        source = tool.REPO / tool.SOURCE[item]
        document = json.loads(source.read_text(encoding="utf-8"))
        key = "route_command" if item in tool.REACH else "band_command"
        document[key][document[key].index("--reactant") + 1] = "tests/data/other.xyz"
        source.write_text(json.dumps(document), encoding="utf-8")
        sha = tool._sha256(source)
        monkeypatch.setitem(tool.SHA256, tool.SOURCE[item], sha)
        return "command"
    if case == "snapshot":
        monkeypatch.setattr(tool.snapshots, "snapshot_status", lambda sha: "ABSENT")
        return "snapshot:ABSENT"

    def broken():
        raise FileNotFoundError("no xtb")

    monkeypatch.setattr(tool.run_metal, "_xtb_version_line", broken)
    return "xtb:no xtb"


@pytest.mark.parametrize(
    ("item", "case"),
    [
        (item, case)
        for item in ("ni-reach", "rh-reach", "ru-band")
        for case in ("sha256", "command", "snapshot", "xtb")
        if not (item == "ru-band" and case == "snapshot")
    ],
)
def test_input_check(tool: ModuleType, monkeypatch, capsys, item, case):
    """Each input failure gives exit 4 and writes nothing."""
    reason = _input_case(tool, monkeypatch, item, case)
    monkeypatch.setattr(cli, "_search", lambda args: pytest.fail("ran"))
    monkeypatch.setattr(tool.run_metal, "_call", lambda command: pytest.fail("ran"))
    assert tool.main(["--item", item]) == 4
    assert capsys.readouterr().out.strip() == f"MEASURE {item} INPUT reason={reason}"
    assert not (tool.REPO / OUT).exists()


def test_inputs_pass_unchanged(tool: ModuleType):
    """The committed inputs pass the check as they stand."""
    for item in tool.ITEMS:
        assert tool.check_inputs(item)["xtb_version"] == "xtb version 6.8.0 (stub)"


def test_reach_constants():
    """REACH is item 3's literals; 0.85 is the package default."""
    tool = load()
    assert tool.REACH == {"ni-reach": 1.11, "rh-reach": 2.56}
    default = BracketedBisectionScanner()._max_total_disp
    assert tool.REACH_WAS == default == 0.85


@pytest.mark.parametrize("item", ["ni-reach", "rh-reach"])
def test_router_gets_cli_args_plus_reach(tool: ModuleType, monkeypatch, item):
    """The tool's router gets exactly what cli._search gives it, plus the reach."""
    calls: list[dict[str, Any]] = []
    original = cli.UniversalTSRouter

    def spy(**kwargs):
        calls.append(kwargs)
        raise Stop

    monkeypatch.setattr(cli, "UniversalTSRouter", spy)
    monkeypatch.setattr(cli, "CoreTable", SimpleNamespace(empty=lambda: "EMPTY"))
    with pytest.raises(Stop):
        tool.main(["--item", item])
    assert cli.UniversalTSRouter is spy  # restored although the route raised

    checked = tool.check_inputs(item)
    args = tool.route_args(item, checked["source"], checked["priors"])
    with pytest.raises(Stop):
        cli._search(args)
    assert len(calls) == 2
    assert calls[0] == {**calls[1], "scanner_kwargs": {"max_total_disp": tool.REACH[item]}}
    assert calls[1]["cores"] == "EMPTY" and calls[1]["learned_staging_path"] is None
    record = json.loads((tool.REPO / OUT / item / "run.json").read_text(encoding="utf-8"))
    assert record["status"] == "started"
    monkeypatch.undo()
    assert cli.UniversalTSRouter is original


def test_route_args_replace_only_priors_and_out(tool: ModuleType):
    """Only ``--priors`` and ``--out`` differ from the recorded command."""
    for item in ("ni-reach", "rh-reach"):
        checked = tool.check_inputs(item)
        source = checked["source"]
        args = tool.route_args(item, source, "P")
        recorded = cli._parser().parse_args(source["route_command"][3:])
        assert vars(args) == {**vars(recorded), "priors": "P", "out": f"{OUT}/{item}/route"}


@pytest.mark.parametrize(
    ("scan", "expected"),
    [
        (scan_of("converged", "converged"), (False, None)),
        (scan_of("displacement_limit"), (True, "scan_no_bracket:displacement_limit")),
        (scan_of("max_points"), (True, "scan_no_bracket:max_points")),
        (scan_of("relaxation_failed"), (True, "scan_no_bracket:relaxation_failed")),
        (scan_of("converged", "max_steps"), (True, "scan_prfo:max_steps")),
    ],
)
def test_reach_refuted(tool: ModuleType, monkeypatch, scan, expected):
    """DIAGNOSIS2's column, from the scan record the route wrote."""
    assert tool.reach_refuted(scan) == expected

    def search(args):
        Path(args.out).mkdir(parents=True)
        return fake_result(scan)

    monkeypatch.setattr(cli, "_search", search)
    monkeypatch.setattr(cli, "_write_result", write_empty_result)
    assert tool.main(["--item", "ni-reach"]) == 0
    record = json.loads((tool.REPO / OUT / "ni-reach" / "run.json").read_text(encoding="utf-8"))
    assert (record["refuted"], record["refuted_by"]) == expected
    assert record["status"] == "finished" and record["route_exit"] == 0
    assert "actives" not in record["scan"]
    if "prfo" in scan:
        assert record["scan"]["prfo"] == {"stop_reason": scan["prfo"]["stop_reason"], "n_steps": 4}


def test_reach_record_header(tool: ModuleType, monkeypatch, capsys):
    """Item 1's header, item 3's fields and the MEASURE line."""
    monkeypatch.setattr(cli, "_search", lambda args: fake_result(scan_of("max_points")))
    monkeypatch.setattr(cli, "_write_result", write_empty_result)
    assert tool.main(["--item", "rh-reach"]) == 0
    record = json.loads((tool.REPO / OUT / "rh-reach" / "run.json").read_text(encoding="utf-8"))
    assert_header(record, "rh-reach")
    assert record["changed"]["now"] == 2.56 and record["changed"]["was"] == 0.85
    assert capsys.readouterr().out.strip() == (
        "MEASURE rh-reach reach=2.56 scan=max_points bracket=none,none scan_prfo=none "
        "refuted=true route_exit=0 tier=scan grad=12 hess=3 wall_s=1.5"
    )


def write_empty_result(out: Path, result: Any) -> None:
    """Stand-in for ``cli._write_result``."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text("{}\n", encoding="utf-8")


HEADER = {
    "item",
    "command",
    "status",
    "inputs",
    "source_run",
    "head",
    "xtb_version",
    "eta_tsopt_version",
    "blobs",
    "changed",
    "electronic_state",
}
REACH_FIELDS = {
    "route_exit",
    "tier_used",
    "method_used",
    "converged",
    "irc_verified",
    "n_grad_calls",
    "n_hess_calls",
    "wall_s",
    "stages",
    "escalations",
    "scan",
    "refuted",
    "refuted_by",
}
BAND_FIELDS = {
    "band_exit",
    "failure",
    "converged",
    "n_grad_calls",
    "band_error",
    "band_failing_image",
    "relax_error",
    "relax_converged",
    "image_energies_eh",
    "wall_s",
    "failing_image_xyz",
    "cause_class",
    "relax_cause_class",
    "refuted",
}


def assert_header(record: dict[str, Any], item: str) -> None:
    """Item 1's header and item 3's or 4's fields are in ``record``."""
    assert HEADER <= record.keys()
    assert record["item"] == item and record["status"] == "finished"
    assert record["command"] == ["python", f"{CORES}/tools/measure_r28.py", "--item", item]
    assert re.fullmatch(r"[0-9a-f]{40}", record["head"])
    assert len(record["blobs"]) == 5
    assert all(re.fullmatch(r"[0-9a-f]{40}", b) for b in record["blobs"].values())
    assert record["source_run"]["path"] == f"{CORES}/runs/{RXN[item]}/H/run.json"
    assert {"charge", "multiplicity"} <= record["electronic_state"].keys()
    assert record["changed"]["why"].startswith("TJ, 'B: measure first'")
    assert (REACH_FIELDS if item != "ru-band" else BAND_FIELDS) <= record.keys()


RXN = {"ni-reach": "ni_oa_arcl", "rh-reach": "rh_52_re", "ru-band": "ru_ins_ch3"}


def _band_spy(tool: ModuleType, calls: list[list[str]], band: dict[str, Any]):
    def call(command):
        calls.append(list(command))
        out = tool.REPO / command[command.index("--out") + 1]
        out.mkdir(parents=True)
        (out / "band.json").write_text(json.dumps(band), encoding="utf-8")
        if band.get("band_error"):
            (out / "failing_image.xyz").write_text("1\n\nH 0 0 0\n", encoding="utf-8")
        return 1 if band.get("failure") else 0

    return call


def test_ru_band_command(tool: ModuleType, monkeypatch, capsys):
    """The band gets the recorded command with only --out changed; no route is called."""
    calls: list[list[str]] = []
    band = {
        "failure": "calculator_error",
        "converged": False,
        "n_grad_calls": 40,
        "band_error": "xtb exited with 1\ntail",
        "band_failing_image": 3,
        "relax_error": None,
        "relax_converged": {"r": True, "p": True},
        "image_energies_eh": [-1.0, -0.9, -1.0],
        "wall_s": 2.0,
    }
    monkeypatch.setattr(tool.run_metal, "_call", _band_spy(tool, calls, band))
    monkeypatch.setattr(cli, "_search", lambda args: pytest.fail("a route ran"))
    assert tool.main(["--item", "ru-band"]) == 0
    source = json.loads((REPO / tool.SOURCE["ru-band"]).read_text(encoding="utf-8"))
    expected = list(source["band_command"])
    expected[expected.index("--out") + 1] = f"{OUT}/ru-band/band"
    assert calls == [expected]
    assert [a for a, b in zip(calls[0], source["band_command"], strict=True) if a != b] == [
        f"{OUT}/ru-band/band"
    ]
    record = json.loads((tool.REPO / OUT / "ru-band" / "run.json").read_text(encoding="utf-8"))
    assert_header(record, "ru-band")
    assert record["band_exit"] == 1 and record["failing_image_xyz"] is True
    assert record["cause_class"] == "exit_nonzero" and record["refuted"] is False
    assert record["relax_cause_class"] == {"r": "none", "p": "none"}
    assert capsys.readouterr().out.strip() == (
        "MEASURE ru-band failure=calculator_error cause=exit_nonzero image=3 refuted=false "
        "grad=40 wall_s=2.0"
    )


def test_ru_cause_class(tool: ModuleType, monkeypatch):
    """Each xtb_cli.py message gives its class; other text gives other; null gives none."""
    for text, name in XTB_MESSAGES.items():
        assert tool.cause_class(text) == name
    assert tool.cause_class("something else") == "other"
    assert tool.cause_class(None) == "none"
    source = (REPO / "src/eta_tsopt/calculators/xtb_cli.py").read_text(encoding="utf-8")
    for needle, _ in tool.CAUSES:
        assert needle.rstrip() in source

    calls: list[list[str]] = []
    band = {"failure": None, "band_error": None, "relax_error": None, "n_grad_calls": 9}
    monkeypatch.setattr(tool.run_metal, "_call", _band_spy(tool, calls, band))
    assert tool.main(["--item", "ru-band"]) == 0
    record = json.loads((tool.REPO / OUT / "ru-band" / "run.json").read_text(encoding="utf-8"))
    assert record["cause_class"] == "none" and record["refuted"] is True
    assert record["failing_image_xyz"] is False


@pytest.mark.parametrize(
    ("text", "relax_class"), [("weird", "other"), ("xtb timed out 1 s", "timeout")]
)
def test_ru_relax_error_is_classed(tool: ModuleType, monkeypatch, text, relax_class):
    """Each relax_error end is classed; the band's own cause stays none."""
    band = {
        "failure": "calculator_error",
        "band_error": None,
        "relax_error": {"r": text, "p": None},
    }
    calls: list[list[str]] = []
    monkeypatch.setattr(tool.run_metal, "_call", _band_spy(tool, calls, band))
    tool.main(["--item", "ru-band"])
    record = json.loads((tool.REPO / OUT / "ru-band" / "run.json").read_text(encoding="utf-8"))
    assert record["cause_class"] == "none" and record["refuted"] is True
    assert record["relax_cause_class"] == {"r": relax_class, "p": "none"}


def test_home_scrubbed(tool: ModuleType, monkeypatch, capsys):
    """An error text and a result.json holding the home directory are written with ~."""
    home = str(Path.home())

    def boom(args):
        raise CalculatorRunError(f"cannot run {home}/bin/xtb: gone")

    monkeypatch.setattr(cli, "_search", boom)
    assert tool.main(["--item", "ni-reach"]) == 1
    record_path = tool.REPO / OUT / "ni-reach" / "run.json"
    text = record_path.read_text(encoding="utf-8")
    assert home not in text
    assert json.loads(text)["error"] == "CalculatorRunError: cannot run ~/bin/xtb: gone"
    assert home not in capsys.readouterr().out

    def search(args):
        Path(args.out).mkdir(parents=True)
        return fake_result(scan_of("converged", "converged"))

    def write(out, result):
        (out / "result.json").write_text(json.dumps({"path": f"{home}/x", "n": 1}) + "\n")

    monkeypatch.setattr(cli, "_search", search)
    monkeypatch.setattr(cli, "_write_result", write)
    assert tool.main(["--item", "rh-reach"]) == 0
    result = (tool.REPO / OUT / "rh-reach" / "route" / "result.json").read_text(encoding="utf-8")
    assert result == json.dumps({"path": "~/x", "n": 1}) + "\n"


def _finished(tool: ModuleType, item: str, **fields: Any) -> None:
    path = tool.REPO / OUT / item / "run.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"item": item, "status": "finished", **fields}), encoding="utf-8")


def test_report_regenerates(tool: ModuleType):
    """The block is byte-stable, text after it is kept, and a missing item exits 1."""
    _finished(tool, "ni-reach", scan=scan_of("converged", "converged"), refuted=False, route_exit=0)
    _finished(tool, "rh-reach", scan=scan_of("max_points"), refuted=True, route_exit=1)
    report = tool.REPO / OUT / "MEASURE_R28.md"
    assert tool.main(["--report"]) == 1
    first = report.read_text(encoding="utf-8")
    assert first.startswith(tool.TITLE + "\n\n" + tool.BEGIN)
    assert "MEASURE ru-band missing" in first
    assert "MEASURE ni-reach reach=1.11 scan=converged bracket=0.4,0.8 scan_prfo=converged" in first
    report.write_text(first + "\n## ni-reach\n\nkept\n", encoding="utf-8")
    assert tool.main(["--report"]) == 1
    second = report.read_text(encoding="utf-8")
    assert second == first + "\n## ni-reach\n\nkept\n"
    (tool.REPO / OUT / "rh-reach" / "run.json").write_text(
        json.dumps({"item": "rh-reach", "status": "started"}), encoding="utf-8"
    )
    assert tool.main(["--report"]) == 1
    assert "MEASURE rh-reach missing" in report.read_text(encoding="utf-8")
    _finished(tool, "rh-reach", scan=scan_of("max_points"), refuted=True, route_exit=1)
    _finished(tool, "ru-band", failure=None, cause_class="none", refuted=True)
    assert tool.main(["--report"]) == 0


def test_committed_runs():
    """Each tracked run.json is finished with its fields; no home path; no H/run.json match.

    Holds vacuously while no run is committed.
    """
    tool = load()
    tracked = subprocess.run(
        ["git", "ls-files", "--", OUT], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split()
    home = re.compile(r"/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+")
    for path in tracked:
        assert not Path(path).match(f"{CORES}/*/H/run.json")
        if path.endswith((".json", ".md", ".xyz", ".log", ".txt")):
            assert not home.search((REPO / path).read_text(encoding="utf-8")), path
    for item in tool.ITEMS:
        path = f"{OUT}/{item}/run.json"
        if path not in tracked:
            continue
        record = json.loads((REPO / path).read_text(encoding="utf-8"))
        assert_header(record, item)
        if item in tool.REACH:
            assert record["changed"]["now"] == tool.REACH[item]
