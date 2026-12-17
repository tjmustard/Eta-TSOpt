"""The preview driver (release-0.7.0 slice 47). No GFN2: the route call is a stub."""

import json
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
CORES = REPO / "research" / "cores" / "v0.7.0"
TOOL = CORES / "tools" / "method_preview.py"
HOME_PATH = re.compile(r"/home/|/Users/|/root/|~/|\$HOME|\$\{HOME\}")


def load() -> ModuleType:
    """Load the tool by file path, writing no bytecode."""
    module = ModuleType("method_preview")
    module.__file__ = str(TOOL)
    exec(compile(TOOL.read_text(encoding="utf-8"), str(TOOL), "exec"), module.__dict__)
    return module


def route_result(
    stage: str,
    *,
    reason: str | None = None,
    detail: dict[str, Any] | None = None,
    converged: bool = False,
    stop: str | None = None,
    scan: dict[str, Any] | None = None,
    n_grad: int = 10,
    n_hess: int = 1,
    check: tuple[int, int] = (0, 0),
) -> dict[str, Any]:
    """A ``route`` ``result.json`` as the router writes it, with only the keys the tool reads."""
    escalations = [] if reason is None else [{"from": stage, "to": None, "reason": reason}]
    checks = []
    if stop is not None or converged:
        checks = [
            {
                "stage": stage,
                "converged": converged,
                "optimizer_stop_reason": stop,
                "test_failed": None if converged else "not_converged",
                "n_grad_calls": check[0],
                "n_hess_calls": check[1],
            }
        ]
    diagnostics: dict[str, Any] = {
        "stages": [stage],
        "escalations": [{**e, "detail": detail or {}} for e in escalations],
        "checks": checks,
    }
    if scan is not None:
        diagnostics["scan"] = scan
    return {
        "n_grad_calls": n_grad,
        "n_hess_calls": n_hess,
        "ts_molecule": {"symbols": ["H", "H", "H"]},
        "diagnostics": diagnostics,
    }


@pytest.mark.parametrize(
    ("method", "result", "limit"),
    [
        ("guess", route_result("guess", reason="budget_exhausted"), "budget"),
        ("guess", route_result("guess", converged=True, stop="converged"), "converged"),
        ("guess", route_result("guess"), "converged"),
        (
            "2:direct",
            route_result("2:direct", reason="not_converged", stop="max_hessian_refreshes"),
            "prfo:max_hessian_refreshes",
        ),
        (
            "guess",
            route_result("guess", reason="not_converged", stop="max_steps"),
            "prfo:max_steps",
        ),
        (
            "3",
            route_result("3", reason="not_converged", stop="max_steps"),
            "lanczos:max_steps",
        ),
        (
            "2:direct",
            route_result("2:direct", reason="probe:scan_not_converged"),
            "probe:scan_not_converged",
        ),
        (
            "scan",
            route_result("scan", reason="scan:max_points", scan={"relax_stop_reason": None}),
            "scan:max_points",
        ),
        (
            "scan",
            route_result(
                "scan",
                reason="scan:relaxation_failed",
                scan={"relax_stop_reason": "max_steps"},
            ),
            "scan:relaxation_failed/max_steps",
        ),
        ("1.5", route_result("1.5", reason="seed:no_prior"), "seed:no_prior"),
        (
            "3",
            {
                "diagnostics": {
                    "stages": [],
                    "escalations": [
                        {"from": None, "to": None, "reason": "stage_not_eligible", "detail": {}}
                    ],
                }
            },
            "stage_not_eligible",
        ),
        ("3", {}, "no_result"),
    ],
)
def test_limit_rule(method: str, result: dict[str, Any], limit: str) -> None:
    """The first of budget, converged, then the stopping stage's own cap or stop."""
    assert load().limit_of(method, result) == limit


def test_costs_split_the_search_from_the_check() -> None:
    """The search's cost is the total less the check's, a Hessian counting 6N (N = 3 here)."""
    result = route_result(
        "guess", reason="not_converged", stop="max_steps", n_grad=100, n_hess=5, check=(20, 1)
    )
    record = load().case_record("guess", "r", "H", {"verdict": "FAIL", "reason": "x"}, result)
    assert (record["grad"], record["hess"], record["geq"]) == (80, 4, 80 + 18 * 4)
    assert (record["check_grad"], record["check_hess"], record["check_geq"]) == (20, 1, 38)
    assert record["test_failed"] == "not_converged"


def synthetic_records() -> list[dict[str, Any]]:
    """Records for two methods and two types, in the order ``collect`` writes them."""
    tool = load()
    records = []
    for method, stage in (
        ("1.5", "1.5"),
        ("2:direct", "2:direct"),
        ("guess", "guess"),
        ("scan", "scan"),
        ("3", "3"),
    ):
        for rxn in ("pd_a", "pd_b"):
            for sub in ("H", "Me"):
                if method == "1.5":
                    result = route_result(stage, reason="seed:no_prior", n_grad=0, n_hess=0)
                    verdict = {"verdict": "FAIL", "reason": "route_exit_1", "route_wall_s": 0.5}
                else:
                    passed = sub == "H"
                    result = route_result(
                        stage, converged=passed, stop="converged" if passed else "max_steps"
                    )
                    verdict = {
                        "verdict": "PASS" if passed else "FAIL",
                        "reason": "ok" if passed else "not_converged",
                        "route_wall_s": 10.0 if passed else 30.0,
                    }
                records.append(tool.case_record(method, rxn, sub, verdict, result))
    records.append(tool.case_record("3", "pd_b", "F", {"verdict": "n/a"}, {}))
    return records


def test_records_are_sorted_and_plain() -> None:
    """``sort_keys``, indent 1, a final newline, no home path."""
    tool = load()
    text = tool.records_text(synthetic_records())
    assert text.endswith("}\n]\n")
    assert text == json.dumps(json.loads(text), sort_keys=True, indent=1) + "\n"
    assert not HOME_PATH.search(text)
    first = json.loads(text)[0]
    assert list(first) == sorted(first)
    assert set(first) >= {
        "method",
        "rxn",
        "sub",
        "verdict",
        "reason",
        "test_failed",
        "limit",
        "wall_s",
        "host_job",
    }


def test_report_labels_and_lines() -> None:
    """``1.5`` shows ``n/a (no prior)``, ``3`` is ``3 (from x0)``, and the header lists the caps."""
    tool = load()
    text = tool.report_text(synthetic_records())
    assert "METHOD 1.5 rxn=pd_a passed=n/a (no prior) " in text
    assert "METHOD 3 (from x0) rxn=pd_a passed=1/2 grad=20 hess=2 geq=56 " in text
    assert "median_wall_s=20.000" in text
    assert "PRUN 3 (from x0) pd_b/F verdict=n/a " in text
    assert "| 3 (from x0) | 1/2 | 1/2 |" in text
    assert "| 1.5 | n/a (no prior) | n/a (no prior) |" in text
    assert "BUDGET max_grad_equiv=8000 (search only; a Hessian counts 6N" in text
    assert tool.JOB_NOTE in text
    assert "Job 1 (`ts-v070-preview-2direct`) ran `2:direct` alone; job 2" in text
    for name in (
        "max_relax_steps",
        "P-RFO max_steps",
        "max_hessian_refreshes",
        "Lanczos max_steps",
        "max_points",
        "max_total_disp",
    ):
        assert re.search(rf"^CAP .*{re.escape(name)}.*=\S+$", text, re.MULTILINE), name
    assert not HOME_PATH.search(text)


def test_report_is_deterministic_from_the_records() -> None:
    """The report reads ``records.json`` alone: through the file, byte for byte."""
    tool = load()
    records = synthetic_records()
    through_file = json.loads(tool.records_text(records))
    assert tool.report_text(through_file) == tool.report_text(records)


@pytest.mark.skipif(
    not (CORES / "preview" / "records.json").is_file(), reason="the preview has not run yet"
)
def test_committed_report_regenerates_byte_for_byte() -> None:
    """``PREVIEW.md`` is ``--report`` of the committed ``records.json``; no home path."""
    tool = load()
    text = (CORES / "preview" / "records.json").read_text(encoding="utf-8")
    assert text == tool.records_text(json.loads(text))
    assert (CORES / "PREVIEW.md").read_text(encoding="utf-8") == tool.report_text(json.loads(text))
    assert not HOME_PATH.search(text)
    assert not HOME_PATH.search((CORES / "PREVIEW.md").read_text(encoding="utf-8"))


@pytest.fixture
def tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The tool with ``run_metal``'s route call stubbed and the snapshot file faked."""
    module = load()
    real = module._run_metal()
    calls: list[list[str]] = []

    def call(command: list[str]) -> int:
        calls.append(command)
        out = Path(command[command.index("--out") + 1])
        out.mkdir(parents=True)
        (out / "result.json").write_text(
            json.dumps(route_result("guess", reason="budget_exhausted")), encoding="utf-8"
        )
        return 1

    monkeypatch.setitem(real, "_call", call)
    monkeypatch.setitem(real, "snapshot_file", lambda sha: tmp_path / "snapshot.json")
    monkeypatch.setattr(module, "_run_metal", lambda: real)
    module.calls = calls
    return module


def test_run_case_builds_one_route_command_and_stays_local(
    tool: ModuleType, tmp_path: Path
) -> None:
    """``--traj`` once, the two options, the output under the local root, no home path recorded."""
    root = tmp_path / "local"
    assert tool.run_case("guess", "pd_oa_arbr", "CF3", root, "xtb 6.8.0") is True
    (command,) = tool.calls
    assert command.count("--traj") == 1
    assert command[command.index("--only-stage") + 1] == "guess"
    assert command[command.index("--max-grad-equiv") + 1] == "8000"
    assert "--no-cores" in command and "--no-stage" in command
    assert command[command.index("--out") + 1] == str(
        root / "guess" / "pd_oa_arbr" / "CF3" / "route"
    )
    assert "research/cores/v0.7.0/runs2/pd_oa_arbr/CF3/band/guess.xyz" in command
    case = root / "guess" / "pd_oa_arbr" / "CF3"
    run = json.loads((case / "run.json").read_text())
    recorded = run["route_command"]
    assert recorded[recorded.index("--out") + 1] == "<preview>/guess/pd_oa_arbr/CF3/route"
    assert recorded.count("--traj") == 1
    assert not HOME_PATH.search(json.dumps(run))
    assert {"OMP_NUM_THREADS", "loadavg_1m", "eta_tsopt_version", "xtb_version"} <= set(run)
    verdict = json.loads((case / "verdict.json").read_text())
    assert (verdict["verdict"], verdict["reason"]) == ("FAIL", "route_exit_1")
    record = tool.case_record(
        "guess", "pd_oa_arbr", "CF3", verdict, route_result("guess", reason="budget_exhausted")
    )
    assert record["limit"] == "budget"


def test_one_attempt_per_case(tool: ModuleType, tmp_path: Path) -> None:
    """A case that holds ``run.json`` is refused, and nothing runs."""
    root = tmp_path / "local"
    assert tool.run_case("scan", "pd_oa_arbr", "CF3", root, "v") is True
    tool.calls.clear()
    assert tool.run_case("scan", "pd_oa_arbr", "CF3", root, "v") is False
    assert tool.calls == []


def test_a_case_without_a_band_is_not_run(
    tool: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No ``guess.xyz``: recorded ``n/a (no band)`` and no route."""
    monkeypatch.setattr(tool, "REPO", tmp_path / "empty-repo")
    root = tmp_path / "local"
    assert tool.run_case("3", "pd_oa_arbr", "CF3", root, "v") is True
    assert tool.calls == []
    verdict = json.loads((root / "3" / "pd_oa_arbr" / "CF3" / "verdict.json").read_text())
    assert verdict == {"verdict": "n/a", "reason": "n/a (no band)"}
    assert tool.collect(root, ["pd_oa_arbr"])[0]["reason"] == "n/a (no band)"


def test_collect_orders_by_method_type_and_substituent(tool: ModuleType, tmp_path: Path) -> None:
    """Methods in C4's order, then the type order given, then the panel's substituents."""
    root = tmp_path / "local"
    for method in ("3", "1.5"):
        for rxn in ("pd_b", "pd_a"):
            for sub in ("CF3", "H"):
                case = root / tool.DIRNAME[method] / rxn / sub
                case.mkdir(parents=True)
                (case / "verdict.json").write_text(json.dumps({"verdict": "n/a"}))
    keys = [(r["method"], r["rxn"], r["sub"]) for r in tool.collect(root, ["pd_a", "pd_b"])]
    assert keys == [(m, r, s) for m in ("1.5", "3") for r in ("pd_a", "pd_b") for s in ("H", "CF3")]


def test_every_record_carries_its_host_job() -> None:
    """(R46) ``host_job`` is what ``HOST_JOBS`` gives the method, n/a records included."""
    tool = load()
    for record in synthetic_records():
        expected = next(j for j, ms in tool.HOST_JOBS if record["method"] in ms)
        assert record["host_job"] == expected
    assert tool.HOST_JOBS[0] == ("ts-v070-preview-2direct", ("2:direct",))
    assert tool.HOST_JOBS[1] == ("ts-v070-preview-rest", ("guess", "scan", "3", "1.5"))


def test_report_refuses_records_that_do_not_match_host_jobs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """(R46) a missing, wrong or unknown ``host_job`` writes nothing and exits 2."""
    tool = load()
    monkeypatch.setattr(tool, "REPO", tmp_path)
    (tmp_path / "research/cores/v0.7.0/preview").mkdir(parents=True)
    records = synthetic_records()
    wrong = [dict(r) for r in records]
    wrong[0]["host_job"] = "ts-v070-preview-2direct"
    missing = [{k: v for k, v in r.items() if k != "host_job"} for r in records]
    unknown = [dict(r) for r in records] + [
        {**records[0], "method": "9", "host_job": "ts-v070-preview-rest"}
    ]
    absent = [r for r in records if r["method"] != "scan"]
    for bad in (wrong, missing, unknown, absent):
        (tmp_path / tool.RECORDS).write_text(tool.records_text(bad), encoding="utf-8")
        assert tool.main(["--report"]) == 2
        assert not (tmp_path / tool.REPORT).exists()
    (tmp_path / tool.RECORDS).write_text(tool.records_text(records), encoding="utf-8")
    assert tool.main(["--report"]) == 0
    assert (tmp_path / tool.REPORT).read_text(encoding="utf-8") == tool.report_text(records)
