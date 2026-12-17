"""Each TS method alone on slice 46's 25 Pd bands, and the v0.7.0 preview report (slice 47).

``--method <m> (--rxn <rxn> --sub <sub> [--sub ...] | --all)``: run one method on those cases, the
``route`` CLI with ``--only-stage <m> --max-grad-equiv 8000``. ``m`` is one of ``1.5``,
``2:direct``, ``guess``, ``scan`` or ``3``. Every case starts from the files of slice 46's band
(``runs2/<rxn>/<sub>/band/``), on the pre-v0.7.0 priors snapshot and ``--no-cores``. The runs write
only under the local root ``<home>/.hacf/ts-hacf/runs/v0.7.0/preview/<method>/<rxn>/<sub>/``, never
inside the repository (R32 F13). One attempt each: a case that holds ``run.json`` is refused
(exit 2). Exit 0 iff every case was judged.

``--collect`` reads that root and writes ``preview/records.json``; ``--report`` writes
``PREVIEW.md`` from ``records.json`` alone (the caps in its header are read from the code).
The budget is on the search only; the success check always runs and is costed on its own.
"""

import argparse
import inspect
import json
import os
import statistics
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import eta_tsopt

HERE: Final = Path(__file__).resolve()
REPO: Final = HERE.parents[4]
CORES: Final = Path("research/cores/v0.7.0")
RUNS2: Final = CORES / "runs2"
RECORDS: Final = CORES / "preview" / "records.json"
REPORT: Final = CORES / "PREVIEW.md"
LOCAL_ROOT: Final = Path(".hacf") / "ts-hacf" / "runs" / "v0.7.0" / "preview"
"""Under the home directory: the preview's runs and frames, local-only (F13)."""
METHODS: Final = ("1.5", "2:direct", "guess", "scan", "3")
"""TJ's C4, in the order the records and the report keep."""
DIRNAME: Final = {"1.5": "1.5", "2:direct": "2direct", "guess": "guess", "scan": "scan", "3": "3"}
LABELS: Final = {"3": "3 (from x0)"}
BUDGET: Final = 8000
PANEL_SUBS: Final = ("H", "Me", "OMe", "F", "CF3")
NO_BAND: Final = "n/a (no band)"
NO_PRIOR: Final = "n/a (no prior)"
HOST_JOBS: Final = (
    ("ts-v070-preview-2direct", ("2:direct",)),
    ("ts-v070-preview-rest", ("guess", "scan", "3", "1.5")),
)
JOB_NOTE: Final = (
    "Job 1 (`ts-v070-preview-2direct`) ran `2:direct` alone; job 2 (`ts-v070-preview-rest`) ran "
    "`guess`, `scan`, `3 (from x0)` and `1.5` together, as four processes at once. Wall times are "
    "not comparable across those two jobs, and within job 2 only between runs of the same method; "
    "gradients and Hessians are the primary cost."
)


class JobGroupingError(ValueError):
    """The records do not match ``HOST_JOBS``; ``--report`` writes nothing."""


def host_job(method: str) -> str | None:
    """Return the host job that ran ``method``, or None when ``HOST_JOBS`` does not name it."""
    for job, methods in HOST_JOBS:
        if method in methods:
            return job
    return None


def check_job_grouping(records: Sequence[dict[str, Any]]) -> None:
    """Raise ``JobGroupingError`` unless the (method, host_job) pairs equal ``HOST_JOBS``'s."""
    expected = {(m, job) for job, methods in HOST_JOBS for m in methods}
    for record in records:
        if record.get("host_job") is None:
            raise JobGroupingError(f"record {record.get('method')} has no host_job")
        if host_job(record["method"]) is None:
            raise JobGroupingError(f"method {record['method']} is not in HOST_JOBS")
    found = {(r["method"], r["host_job"]) for r in records}
    if found != expected:
        raise JobGroupingError(f"records hold {sorted(found)}, HOST_JOBS holds {sorted(expected)}")


def _sibling(path: Path) -> dict[str, Any]:
    """Return the namespace of a sibling script, loaded without writing bytecode."""
    namespace: dict[str, Any] = {"__name__": path.stem, "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def _run_metal() -> dict[str, Any]:
    return _sibling(HERE.with_name("run_metal.py"))


def pd_types() -> list[str]:
    """Return the Pd reaction types in panel order."""
    types = _sibling(HERE.with_name("make_core_template.py"))["TYPES"]
    return [row[1] for row in types if row[0] == "pd"]


def label(method: str) -> str:
    """Return the name a method is shown under."""
    return LABELS.get(method, method)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return document if isinstance(document, dict) else None


def _dump(document: Any) -> str:
    return json.dumps(document, sort_keys=True, indent=1) + "\n"


def local_root() -> Path:
    """Return the default local root, under the person's home."""
    return Path.home() / LOCAL_ROOT


# --- the limit rule and the record of one case


def _stage_check(result: dict[str, Any], stage: str) -> dict[str, Any] | None:
    checks = result.get("diagnostics", {}).get("checks")
    mine = [c for c in checks or [] if isinstance(c, dict) and c.get("stage") == stage]
    return mine[-1] if mine else None


def limit_of(method: str, result: dict[str, Any]) -> str:
    """Return what ended the search of ``method`` in ``result`` (a ``route`` ``result.json``).

    The first that applies: ``budget`` (``budget_exhausted``); ``converged``; else the stopping
    stage's own cap or stop, read from its record: ``probe:<reason>``, ``prfo:<stop_reason>``,
    ``scan:<stop_reason>`` (with ``/<relax_stop_reason>`` when the scan's relaxation stopped it),
    ``lanczos:<stop_reason>``, or ``seed:no_prior`` for ``1.5``.
    """
    diagnostics = result.get("diagnostics")
    if not isinstance(diagnostics, dict) or "stages" not in diagnostics:
        return "no_result"
    escalations = [e for e in diagnostics.get("escalations", []) if e.get("from") in (method, None)]
    reason = escalations[-1]["reason"] if escalations else None
    if reason == "budget_exhausted":
        return "budget"
    if reason == "stage_not_eligible":
        return "stage_not_eligible"
    record = _stage_check(result, method)
    if record is not None and record.get("converged"):
        return "converged"
    if reason is None:
        return "converged"
    if record is not None:  # the search ran and stopped on its own cap or stop
        stop = record.get("optimizer_stop_reason")
        return f"{'lanczos' if method == '3' else 'prfo'}:{stop}"
    if reason.startswith("scan:"):
        relax = (diagnostics.get("scan") or {}).get("relax_stop_reason")
        return reason if relax is None else f"{reason}/{relax}"
    return str(reason)


def _n_atoms(result: dict[str, Any]) -> int:
    molecule = result.get("ts_molecule") or {}
    return len(molecule.get("symbols") or [])


def case_record(
    method: str, rxn: str, sub: str, verdict: dict[str, Any] | None, result: dict[str, Any]
) -> dict[str, Any]:
    """Return the committed record of one case from its ``verdict.json`` and ``result.json``."""
    base: dict[str, Any] = {"method": method, "rxn": rxn, "sub": sub, "host_job": host_job(method)}
    if verdict is None or verdict.get("verdict") == "n/a":
        return {
            **base,
            "verdict": "n/a",
            "reason": NO_BAND,
            "test_failed": None,
            "limit": "n/a",
            **{k: None for k in ("grad", "hess", "geq", "check_grad", "check_hess", "check_geq")},
            "wall_s": None,
        }
    checks = result.get("diagnostics", {}).get("checks") or []
    check_grad = sum(int(c.get("n_grad_calls") or 0) for c in checks)
    check_hess = sum(int(c.get("n_hess_calls") or 0) for c in checks)
    n = _n_atoms(result)
    grad = int(result.get("n_grad_calls") or 0) - check_grad
    hess = int(result.get("n_hess_calls") or 0) - check_hess
    last = checks[-1] if checks else {}
    return {
        **base,
        "verdict": verdict["verdict"],
        "reason": verdict["reason"],
        "test_failed": last.get("test_failed"),
        "limit": limit_of(method, result),
        "grad": grad,
        "hess": hess,
        "geq": grad + 6 * n * hess,
        "check_grad": check_grad,
        "check_hess": check_hess,
        "check_geq": check_grad + 6 * n * check_hess,
        "wall_s": verdict.get("route_wall_s"),
    }


# --- the runs


def _route_command(method: str, rxn: str, sub: str, out: str, priors: str) -> list[str]:
    """Return slice 46's route command for this case, as ``run_metal`` builds it (R44)."""
    module = _run_metal()
    fixture = f"tests/data/metal/{rxn}/{sub}"
    state = _read_json(REPO / fixture / "fixture.json") or {}
    _, route = module["_commands"](
        fixture,
        (RUNS2 / rxn / sub).as_posix(),
        state["charge"],
        state["multiplicity"],
        priors,
        traj=True,
    )
    at = route.index("--out")
    route[at + 1] = out
    route += ["--only-stage", method, "--max-grad-equiv", str(BUDGET)]
    return route


def run_case(method: str, rxn: str, sub: str, root: Path, version: str) -> bool:
    """Record, run and judge one case. Return ``False`` if a prior ``run.json`` refused it."""
    case = root / DIRNAME[method] / rxn / sub
    if (case / "run.json").exists():
        print(f"PRUN {label(method)} {rxn}/{sub} verdict=REFUSED reason=exists")
        return False
    band = REPO / RUNS2 / rxn / sub / "band"
    case.mkdir(parents=True, exist_ok=True)
    recorded_out = f"<preview>/{DIRNAME[method]}/{rxn}/{sub}/route"
    module = _run_metal()
    run: dict[str, Any] = {
        "method": method,
        "rxn": rxn,
        "sub": sub,
        "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS"),
        "loadavg_1m": os.getloadavg()[0],
        "eta_tsopt_version": eta_tsopt.__version__,
        "xtb_version": version,
        "budget": {"max_grad_equiv": BUDGET, "scope": "search only"},
    }
    if not (band / "guess.xyz").is_file():
        run["no_band"] = True
        (case / "run.json").write_text(_dump(run), encoding="utf-8")
        (case / "verdict.json").write_text(
            _dump({"verdict": "n/a", "reason": NO_BAND}), encoding="utf-8"
        )
        print(f"PRUN {label(method)} {rxn}/{sub} verdict=n/a reason={NO_BAND}", flush=True)
        return True
    recorded = _route_command(method, rxn, sub, recorded_out, module["SNAPSHOT"])
    actual_priors = str(module["snapshot_file"](module["PRE_V070_SNAPSHOT"]))
    actual = _route_command(method, rxn, sub, (case / "route").as_posix(), actual_priors)
    run["route_command"] = recorded
    (case / "run.json").write_text(_dump(run), encoding="utf-8")
    started = time.perf_counter()
    route_exit = module["_call"](actual)
    wall = time.perf_counter() - started
    result = _read_json(case / "route" / "result.json") or {}
    reason = module["judge"](None, route_exit, result, None)
    verdict = {
        "verdict": "PASS" if reason is None else "FAIL",
        "reason": reason or "ok",
        "route_exit": route_exit,
        "route_wall_s": round(wall, 3),
    }
    (case / "verdict.json").write_text(_dump(verdict), encoding="utf-8")
    record = case_record(method, rxn, sub, verdict, result)
    print(
        f"PRUN {label(method)} {rxn}/{sub} verdict={record['verdict']} "
        f"test_failed={record['test_failed']} limit={record['limit']} geq={record['geq']} "
        f"check_geq={record['check_geq']} wall_s={record['wall_s']}",
        flush=True,
    )
    return True


# --- collect and report


def collect(root: Path, types: Sequence[str]) -> list[dict[str, Any]]:
    """Return the records of every case under ``root``, in method, type, substituent order."""
    records: list[dict[str, Any]] = []
    for method in METHODS:
        for rxn in types:
            for sub in PANEL_SUBS:
                case = root / DIRNAME[method] / rxn / sub
                verdict = _read_json(case / "verdict.json")
                if verdict is None:
                    continue
                result = _read_json(case / "route" / "result.json") or {}
                records.append(case_record(method, rxn, sub, verdict, result))
    return records


def records_text(records: Sequence[dict[str, Any]]) -> str:
    """Return ``records.json``: sorted keys, indent 1, a final newline."""
    return _dump(list(records))


def caps() -> list[tuple[str, Any]]:
    """Return every internal cap with its value, read from the code now."""
    from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
    from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
    from eta_tsopt.probe.subspace_2n import Subspace2NProber
    from eta_tsopt.router.universal import ROUTE_PRFO_MAX_HESSIAN_REFRESHES
    from eta_tsopt.scan import BracketedBisectionScanner

    def default(owner: Any, name: str) -> Any:
        return inspect.signature(owner.__init__).parameters[name].default

    return [
        ("prober max_relax_steps", default(Subspace2NProber, "max_relax_steps")),
        ("P-RFO max_steps", default(GeodesicPRFOOptimizer, "max_steps")),
        ("P-RFO max_hessian_refreshes (guess, scan)", ROUTE_PRFO_MAX_HESSIAN_REFRESHES),
        ("Lanczos max_steps", default(GeodesicLanczosRFO, "max_steps")),
        ("scanner max_points", default(BracketedBisectionScanner, "max_points")),
        ("scanner max_total_disp", default(BracketedBisectionScanner, "max_total_disp")),
    ]


def _num(value: float) -> str:
    return str(value) if isinstance(value, int) else f"{value:.3f}"


def report_text(records: Sequence[dict[str, Any]]) -> str:
    """Return ``PREVIEW.md`` from ``records`` alone (and the caps, read from the code).

    Raises ``JobGroupingError`` when the records do not match ``HOST_JOBS``.
    """
    check_job_grouping(records)
    lines = [
        "# PREVIEW v0.7.0: each method alone on the Pd panel (method_preview.py --report).",
        f"BUDGET max_grad_equiv={BUDGET} (search only; a Hessian counts 6N; the success check is "
        "outside it, costed in check_geq)",
        *[f"CAP {name}={value}" for name, value in caps()],
        JOB_NOTE,
        "passed=k/n counts the cases that ran; a case with no band is n/a on its PRUN line.",
    ]
    types: list[str] = []
    for record in records:
        if record["rxn"] not in types:
            types.append(record["rxn"])
    table: dict[tuple[str, str], str] = {}
    for method in METHODS:
        for rxn in types:
            mine = [r for r in records if r["method"] == method and r["rxn"] == rxn]
            ran = [r for r in mine if r["verdict"] != "n/a"]
            if not mine:
                continue
            no_prior = bool(ran) and all(r["limit"] == "seed:no_prior" for r in ran)
            passed = f"{sum(r['verdict'] == 'PASS' for r in ran)}/{len(ran)}"
            walls = [r["wall_s"] for r in ran if r["wall_s"] is not None]
            shown = NO_PRIOR if no_prior and method == "1.5" else passed
            table[(method, rxn)] = shown
            total = {k: sum(r[k] or 0 for r in ran) for k in ("grad", "hess", "geq", "check_geq")}
            median = _num(statistics.median(walls)) if walls else "n/a"
            lines.append(
                f"METHOD {label(method)} rxn={rxn} passed={shown} grad={total['grad']} "
                f"hess={total['hess']} geq={total['geq']} check_geq={total['check_geq']} "
                f"wall_s={_num(sum(walls))} median_wall_s={median}"
            )
    for record in records:
        lines.append(
            f"PRUN {label(record['method'])} {record['rxn']}/{record['sub']} "
            f"verdict={record['verdict']} test_failed={record['test_failed']} "
            f"limit={record['limit']} geq={record['geq']} check_geq={record['check_geq']} "
            f"wall_s={record['wall_s']}"
        )
    lines += ["", "| method | " + " | ".join(types) + " |", "|---|" + "---|" * len(types)]
    for method in METHODS:
        if any((method, rxn) in table for rxn in types):
            cells = [table.get((method, rxn), "n/a") for rxn in types]
            lines.append(f"| {label(method)} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Run, collect or report; see the module docstring."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--method", choices=METHODS)
    parser.add_argument("--rxn")
    parser.add_argument("--sub", action="append")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--root", type=Path, help="the local root (default: in your home)")
    args = parser.parse_args(sys.argv[1:] if argv is None else list(argv))
    root = local_root() if args.root is None else args.root
    modes = [args.method is not None, args.collect, args.report]
    if sum(modes) != 1:
        parser.error("give exactly one of --method, --collect and --report")
    if args.collect:
        (REPO / RECORDS).parent.mkdir(parents=True, exist_ok=True)
        (REPO / RECORDS).write_text(records_text(collect(root, pd_types())), encoding="utf-8")
        return 0
    if args.report:
        document = json.loads((REPO / RECORDS).read_text(encoding="utf-8"))
        try:
            text = report_text(document)
        except JobGroupingError as error:
            print(f"method_preview: {error}; PREVIEW.md was not written", file=sys.stderr)
            return 2
        (REPO / REPORT).write_text(text, encoding="utf-8")
        return 0
    if args.all == (args.rxn is not None):
        parser.error("give --all, or --rxn with at least one --sub")
    if args.rxn is not None and not args.sub:
        parser.error("--rxn needs at least one --sub")
    module = _run_metal()
    status = module["snapshot_status"](module["PRE_V070_SNAPSHOT"])
    if status != "ok":
        print(
            f"method_preview: the priors snapshot is {status}; no run was started", file=sys.stderr
        )
        return 2
    cases = (
        [(rxn, sub) for rxn in pd_types() for sub in PANEL_SUBS]
        if args.all
        else [(args.rxn, sub) for sub in args.sub or []]
    )
    version = module["_xtb_version_line"]()
    for rxn, sub in cases:
        if not run_case(args.method, rxn, sub, root, version):
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
