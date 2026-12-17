"""Three R28 measurements after DIAGNOSIS2 (release-0.7.0 slice 35); not a gate attempt.

TJ, verbatim: "B: measure first" (relay row qitem-20261211152337-474bc02e).

``--item ni-reach`` and ``--item rh-reach`` rerun only the ``route`` of the second Phase G's run, on
its committed band outputs, with the route scan's ``max_total_disp`` raised to the run's |dq|
(``REACH``) and nothing else changed: the recorded ``route_command`` is parsed by the CLI's own
parser, ``--priors`` and ``--out`` are replaced, and ``eta_tsopt.cli._search`` runs with
``UniversalTSRouter`` bound to ``scanner_kwargs={"max_total_disp": <reach>}`` for that call only.
``--item ru-band`` reruns Ru's band with ``band_guess.py`` as it stands (slice 34's record fix),
through ``run_metal._call``, and no route. ``--report`` writes ``MEASURE_R28.md``.

``run_metal.py`` is loaded by file path (no bytecode) and ``band_guess.py`` is run as a
subprocess; neither is edited. Every file this tool writes has the home directory written ``~``.

Exit 0: the measurement finished and was recorded, whatever it found. Exit 1: it stopped on a
calculator or coordinate error (recorded). Exit 2: refused, or a bad argument. Exit 4: the input
check failed; nothing is written.
"""

import functools
import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import eta_tsopt
from eta_tsopt import cli
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import snapshots

TOOLS_DIR: Final = Path(__file__).resolve().parent


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS_DIR / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


run_metal: Final = _load("run_metal")

GIT_REPO: Final = run_metal.REPO
"""The checkout ``git`` reads (``head``, ``blobs``)."""
REPO: Path = run_metal.REPO
"""The root inputs are read from and outputs written under (a test points it elsewhere)."""

CORES: Final = "research/cores/v0.7.0"
RUNS: Final = f"{CORES}/runs"
OUT: Final = f"{CORES}/measure-r28"
ITEMS: Final = ("ni-reach", "rh-reach", "ru-band")
RXN: Final = {"ni-reach": "ni_oa_arcl", "rh-reach": "rh_52_re", "ru-band": "ru_ins_ch3"}
REACH: Final = {"ni-reach": 1.11, "rh-reach": 2.56}
REACH_WAS: Final = 0.85
BAND_WAS_COMMIT: Final = "3a3340e"
TJ: Final = "TJ, 'B: measure first' (relay row qitem-20261211152337-474bc02e)"
WHY_REACH: Final = (
    f"{TJ}: the route scan's reach extended to the run's |dq| (DIAGNOSIS2.md, Candidate changes)"
)
WHY_BAND: Final = (
    "TJ, 'B: measure first': Ru's band rerun under the record fix (8d10cd0) to learn the cause; "
    "not a fix"
)
BLOB_FILES: Final = (
    f"{CORES}/tools/band_guess.py",
    f"{CORES}/tools/run_metal.py",
    "src/eta_tsopt/cli.py",
    "src/eta_tsopt/router/universal.py",
    "src/eta_tsopt/scan/bisection.py",
)


def _band_dir(rxn: str) -> str:
    return f"{RUNS}/{rxn}/H/band"


_ENDS: Final = ("guess.xyz", "r_relaxed.xyz", "p_relaxed.xyz")
INPUTS: Final = {
    "ni-reach": tuple(f"{_band_dir('ni_oa_arcl')}/{name}" for name in _ENDS),
    "rh-reach": tuple(f"{_band_dir('rh_52_re')}/{name}" for name in _ENDS),
    "ru-band": tuple(f"tests/data/metal/ru_ins_ch3/H/{end}_run.xyz" for end in ("r", "p")),
}
SOURCE: Final = {item: f"{RUNS}/{rxn}/H/run.json" for item, rxn in RXN.items()}
SHA256: dict[str, str] = {
    f"{RUNS}/ni_oa_arcl/H/band/guess.xyz": "a102007089087f3918fa08d878366e5fe072fb52d520c8dccd1bb3793b9ca590",  # noqa: E501
    f"{RUNS}/ni_oa_arcl/H/band/r_relaxed.xyz": "8d1b8034d1da1d8b82295d1ae7e25965342f6b55d6959ebb8becf89ea057edf6",  # noqa: E501
    f"{RUNS}/ni_oa_arcl/H/band/p_relaxed.xyz": "723bda52834da34181dda7957428d4ce7c729c8065376938fc3c680d284fd5f9",  # noqa: E501
    f"{RUNS}/ni_oa_arcl/H/run.json": "fae01bf08ce3f2fed8ece1c3afbaba6380bb35758b2dbfb5d9ba41a3157cec85",  # noqa: E501
    f"{RUNS}/rh_52_re/H/band/guess.xyz": "97aed32ab6835034b7bcd41c494cb13f153a3167d7c31e02a1c9279fb98fa15e",  # noqa: E501
    f"{RUNS}/rh_52_re/H/band/r_relaxed.xyz": "9835610a88dc5360615a1ddb9d5094011107e4d013d6f9ce74fc7fde63d2f11c",  # noqa: E501
    f"{RUNS}/rh_52_re/H/band/p_relaxed.xyz": "072e1118f11d7a05f697926e42141b42a556c4b1810b2e56b3026cda5d1484e3",  # noqa: E501
    f"{RUNS}/rh_52_re/H/run.json": "67c878ddbee53e5b9dc8bd29cf1e5c66b1ac695aaa68caf20560c6f83ecabf43",  # noqa: E501
    "tests/data/metal/ru_ins_ch3/H/r_run.xyz": "69db01084896014f4122786a2d1697975351dfbe65baf128492f3c030aed4cd5",  # noqa: E501
    "tests/data/metal/ru_ins_ch3/H/p_run.xyz": "3d4aa267c9fe9c23f6db5036f839ec16fc64ad75131a021d55008cc80971db22",  # noqa: E501
    f"{RUNS}/ru_ins_ch3/H/run.json": "a7bd058ffc4550233b0b5645796bdc45992baedf2631ed7c675a42e20217aa33",  # noqa: E501
}  # fmt: skip
CAUSES: Final = (
    ("xtb timed out", "timeout"),
    ("cannot run ", "launch"),
    ("xtb exited with", "exit_nonzero"),
    ("xtb wrote no", "no_file"),
    ("cannot parse xtb output", "unparsable"),
    ("xtb returned a non-finite value", "non_finite"),
)
"""``xtb_cli.py``'s error messages (lines 184-203), matched in order by ``in``."""
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r28 -->"
END: Final = "<!-- END GENERATED: measure-r28 -->"
TITLE: Final = "# R28 measurements: Ni/Rh scan reach and Ru band rerun (not a gate attempt)"


class InputError(Exception):
    """An input check failed; nothing is written and it is not an attempt."""


def scrub(text: str) -> str:
    """Return ``text`` with the home directory written ``~``."""
    return text.replace(str(Path.home()), "~")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments], cwd=GIT_REPO, capture_output=True, text=True, check=True
    )
    return completed.stdout.strip()


def _write_json(path: Path, document: dict[str, Any], mode: str = "w") -> None:
    text = json.dumps(document, sort_keys=True, indent=1, allow_nan=False) + "\n"
    with path.open(mode, encoding="utf-8") as handle:
        handle.write(scrub(text))


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return document if isinstance(document, dict) else None


def _fixture(rxn: str) -> str:
    return f"tests/data/metal/{rxn}/H"


def expected_command(item: str, source: dict[str, Any]) -> list[str]:
    """Return the command attempt 2 recorded for ``item``, rebuilt as ``run_metal`` builds it."""
    rxn = RXN[item]
    band, route = run_metal._commands(
        _fixture(rxn), f"{RUNS}/{rxn}/H", source.get("charge"), source.get("multiplicity")
    )
    return list(route if item in REACH else band)


def check_inputs(item: str) -> dict[str, Any]:
    """Run item 2's input check; return the source run and the xtb version line.

    Raises:
        InputError: With the ``reason`` the ``INPUT`` line prints.
    """
    for path in (*INPUTS[item], SOURCE[item]):
        try:
            digest = _sha256(REPO / path)
        except OSError:
            digest = None
        if digest != SHA256[path]:
            raise InputError(f"sha256:{path}")
    source = json.loads((REPO / SOURCE[item]).read_text(encoding="utf-8"))
    key = "route_command" if item in REACH else "band_command"
    if source.get(key) != expected_command(item, source):
        raise InputError("command")
    checked: dict[str, Any] = {"source": source}
    if item in REACH:
        status = snapshots.snapshot_status(run_metal.PRE_V070_SNAPSHOT)
        if status != "ok":
            raise InputError(f"snapshot:{status}")
        checked["priors"] = str(snapshots.snapshot_file(run_metal.PRE_V070_SNAPSHOT))
    try:
        checked["xtb_version"] = run_metal._xtb_version_line()
    except Exception as exc:  # an environment failure, not an attempt
        raise InputError(f"xtb:{exc}") from exc
    return checked


def changed(item: str) -> dict[str, Any]:
    """Return the one change of ``item``, with TJ's words."""
    if item in REACH:
        return {
            "setting": "UniversalTSRouter.scanner_kwargs.max_total_disp",
            "was": REACH_WAS,
            "now": REACH[item],
            "why": WHY_REACH,
        }
    band = f"{CORES}/tools/band_guess.py"
    return {
        "setting": "band_guess.py",
        "was": _git("rev-parse", f"{BAND_WAS_COMMIT}:{band}"),
        "now": _git("hash-object", band),
        "why": WHY_BAND,
    }


def header(item: str, checked: dict[str, Any]) -> dict[str, Any]:
    """Return the ``run.json`` header item 1 names, with ``status: started``."""
    source = checked["source"]
    return {
        "item": item,
        "command": ["python", f"{CORES}/tools/measure_r28.py", "--item", item],
        "status": "started",
        "inputs": [{"path": p, "sha256": SHA256[p]} for p in INPUTS[item]],
        "source_run": {"path": SOURCE[item], "sha256": SHA256[SOURCE[item]]},
        "head": _git("rev-parse", "HEAD"),
        "xtb_version": checked["xtb_version"],
        "eta_tsopt_version": eta_tsopt.__version__,
        "blobs": {path: _git("hash-object", path) for path in BLOB_FILES},
        "changed": changed(item),
        "electronic_state": {
            "charge": source.get("charge"),
            "multiplicity": source.get("multiplicity"),
        },
    }


# ---------------------------------------------------------------------------------------------
# ni-reach and rh-reach.
# ---------------------------------------------------------------------------------------------


def route_args(item: str, source: dict[str, Any], priors: str) -> Any:
    """Parse the recorded route command; replace only ``--priors`` and ``--out``."""
    args = cli._parser().parse_args(source["route_command"][3:])
    args.priors = priors
    args.out = f"{OUT}/{item}/route"
    return args


def search_with_reach(item: str, args: Any) -> Any:
    """Run ``cli._search`` with the router's scan reach set to ``REACH[item]``, for this call."""
    original = cli.UniversalTSRouter
    cli.UniversalTSRouter = functools.partial(  # type: ignore[misc]
        original, scanner_kwargs={"max_total_disp": REACH[item]}
    )
    try:
        return cli._search(args)
    finally:
        cli.UniversalTSRouter = original  # type: ignore[misc]


def reach_refuted(scan: dict[str, Any] | None) -> tuple[bool, str | None]:
    """DIAGNOSIS2's "refuted by" column for Ni and Rh, applied mechanically."""
    if not scan or scan.get("converged") is not True:
        stop = scan.get("stop_reason") if scan else None
        return True, f"scan_no_bracket:{stop or 'not_run'}"
    prfo = (scan.get("prfo") or {}).get("stop_reason")
    if prfo != "converged":
        return True, f"scan_prfo:{prfo or 'none'}"
    return False, None


def scan_record(scan: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return the route's scan record without its per-point detail."""
    if scan is None:
        return None
    keys = (
        "converged",
        "stop_reason",
        "n_records",
        "bracket",
        "best_displacement",
        "best_energy_eh",
        "settings",
        "relax_stop_reason",
    )
    kept = {key: scan.get(key) for key in keys}
    if isinstance(scan.get("prfo"), dict):
        kept["prfo"] = {key: scan["prfo"].get(key) for key in ("stop_reason", "n_steps")}
    return kept


def measure_reach(item: str, checked: dict[str, Any]) -> dict[str, Any]:
    """Run the route once with the extended reach; return the recorded fields."""
    args = route_args(item, checked["source"], checked["priors"])
    result = search_with_reach(item, args)
    out = Path(args.out)
    cli._write_result(out, result)
    path = out / "result.json"
    text = path.read_text(encoding="utf-8")
    if scrub(text) != text:
        path.write_text(scrub(text), encoding="utf-8")
    diagnostics = result.diagnostics
    match = (diagnostics.get("irc") or {}).get("irc_reaction_match")
    ok = result.converged and (result.irc_verified or args.no_irc) and match is not False
    scan = scan_record(cli._plain(diagnostics.get("scan")))
    refuted, refuted_by = reach_refuted(scan)
    return {
        "route_exit": 0 if ok else 1,
        "tier_used": result.tier_used,
        "method_used": result.method_used,
        "converged": bool(result.converged),
        "irc_verified": bool(result.irc_verified),
        "n_grad_calls": int(result.n_grad_calls),
        "n_hess_calls": int(result.n_hess_calls),
        "wall_s": round(float(result.wall_time_sec), 3),
        "stages": cli._plain(diagnostics.get("stages")),
        "escalations": cli._plain(diagnostics.get("escalations")),
        "scan": scan,
        "refuted": refuted,
        "refuted_by": refuted_by,
    }


# ---------------------------------------------------------------------------------------------
# ru-band.
# ---------------------------------------------------------------------------------------------


def cause_class(text: str | None) -> str:
    """Class a calculator error text by ``xtb_cli.py``'s messages, first match by ``in``."""
    if text is None:
        return "none"
    for needle, name in CAUSES:
        if needle in text:
            return name
    return "other"


def band_command(source: dict[str, Any]) -> list[str]:
    """Return the recorded band command with only ``--out`` replaced."""
    command = list(source["band_command"])
    command[command.index("--out") + 1] = f"{OUT}/ru-band/band"
    return command


def measure_band(checked: dict[str, Any]) -> dict[str, Any]:
    """Run Ru's band once with ``band_guess.py`` as it stands; no route follows."""
    band_exit = run_metal._call(band_command(checked["source"]))
    band_dir = REPO / OUT / "ru-band" / "band"
    band = _read_json(band_dir / "band.json") or {}
    keys = (
        "failure",
        "converged",
        "n_grad_calls",
        "band_error",
        "band_failing_image",
        "relax_error",
        "relax_converged",
        "image_energies_eh",
        "wall_s",
    )
    fields: dict[str, Any] = {"band_exit": band_exit, **{key: band.get(key) for key in keys}}
    fields["band_json"] = bool(band)
    fields["failing_image_xyz"] = (band_dir / "failing_image.xyz").is_file()
    cause = cause_class(fields["band_error"])
    relax_error = fields["relax_error"] or {}
    fields["cause_class"] = cause
    fields["relax_cause_class"] = {end: cause_class(relax_error.get(end)) for end in ("r", "p")}
    fields["refuted"] = cause in ("none", "other")
    return fields


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _value(value: Any) -> str:
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def measure_line(record: dict[str, Any]) -> str:
    """Return the ``MEASURE`` line of a finished record, fields in a fixed order."""
    item = record["item"]
    if record.get("error") is not None:
        return f"MEASURE {item} error={record['error'].splitlines()[0]}"
    if item in REACH:
        scan = record.get("scan") or {}
        bracket = ",".join(_value(v) for v in (scan.get("bracket") or [None, None]))
        prfo = (scan.get("prfo") or {}).get("stop_reason")
        fields = [
            ("reach", REACH[item]),
            ("scan", scan.get("stop_reason")),
            ("bracket", bracket),
            ("scan_prfo", prfo),
            ("refuted", record.get("refuted")),
            ("route_exit", record.get("route_exit")),
            ("tier", record.get("tier_used")),
            ("grad", record.get("n_grad_calls")),
            ("hess", record.get("n_hess_calls")),
            ("wall_s", record.get("wall_s")),
        ]
    else:
        fields = [
            ("failure", record.get("failure")),
            ("cause", record.get("cause_class")),
            ("image", record.get("band_failing_image")),
            ("refuted", record.get("refuted")),
            ("grad", record.get("n_grad_calls")),
            ("wall_s", record.get("wall_s")),
        ]
    return scrub(f"MEASURE {item} " + " ".join(f"{k}={_value(v)}" for k, v in fields))


def run_item(item: str) -> int:
    """Refuse an existing run, check the inputs, record, measure once, record again."""
    directory = REPO / OUT / item
    if (directory / "run.json").exists():
        print(f"MEASURE {item} REFUSED reason=exists")
        return 2
    try:
        checked = check_inputs(item)
    except InputError as exc:
        print(scrub(f"MEASURE {item} INPUT reason={exc}"))
        return 4
    record = header(item, checked)
    directory.mkdir(parents=True, exist_ok=True)
    _write_json(directory / "run.json", record, mode="x")

    code = 0
    try:
        fields = measure_reach(item, checked) if item in REACH else measure_band(checked)
    except (CalculatorError, CoordinateError, ValueError, OSError) as exc:
        fields = {"error": scrub(f"{type(exc).__name__}: {exc}")}
        code = 1
    record = {**record, **fields, "status": "finished"}
    _write_json(directory / "run.json", record)
    print(measure_line(record), flush=True)
    return code


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether every item is finished."""
    lines = [BEGIN, "```text"]
    done = True
    for item in ITEMS:
        record = _read_json(repo / OUT / item / "run.json") or {}
        if record.get("status") == "finished":
            lines.append(measure_line(record))
        else:
            lines.append(f"MEASURE {item} missing")
            done = False
    lines.extend(["```", END])
    return "\n".join(lines), done


def render(text: str, block: str) -> str:
    """Return ``text`` with its generated block replaced by ``block``."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    if not begin or not end:
        raise ValueError("MEASURE_R28.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R28.md``; print the block; exit 0 iff all three items are finished."""
    block, done = generate(REPO)
    path = REPO / OUT / "MEASURE_R28.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run one measurement, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) == 2 and arguments[0] == "--item" and arguments[1] in ITEMS:
        os.chdir(REPO)
        return run_item(arguments[1])
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r28.py --item ni-reach|rh-reach|ru-band | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
