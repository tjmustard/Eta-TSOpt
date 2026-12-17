"""Derive, check and re-run the conserved-core templates (release-0.6.0, slice 05).

Run it from the repository root; every path in a record is relative to it::

    python -I tools/check_cores.py derive --template <template.json> --run <run dir>
    python -I tools/check_cores.py check --table <json> [--sources <dir>]
    python -I tools/check_cores.py rerun --table <json> --work <dir>

``derive`` prints one ``CoreTemplate3D`` JSON entry built from a finished ``route`` run, or
``DERIVE <id> FAIL:<reason>``. ``check`` re-checks every record of a table against the committed
artifacts and prints one ``CORE`` line per template and a ``CORES`` summary. ``rerun`` runs each
``computed`` record's command again (a GFN2 job; host queue only) and compares the core.

A ``computed`` record names the motif table its run read by sha256, and records keep the logical
name ``research/priors/snapshots/<sha256>.json``. The file is not in the repository: it sits in the
local-only root at ``<root>/priors/<sha256>.json`` (``eta_tsopt.library.snapshots``;
``docs/LICENSING.md``).
``check`` verifies the snapshot (an absent or mismatched file FAILs) and ``rerun`` runs on it, so a
write to the shipped motif table stales no core. A rerun proves that the record is
reproducible on the table its run read; it does not show that the current shipped table re-finds
the core.

``derive`` records only a run whose command named its own snapshot (``--priors``) and its own
artifact directory (``--out``). A rerun reads only the record's snapshot and writes only under the
work directory.

``check`` also scans every file under ``research/cores`` for a home path. A ``.gz`` file is read
decompressed (one that does not decompress is reported), and ``__pycache__`` is skipped, because
git ignores it (R43, slice 49).

The exit code is 0 only when nothing failed and 2 on an argument error.

Units: Angstrom, cm^-1.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import zlib
from collections.abc import Sequence
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

import eta_tsopt
from eta_tsopt.calculators.xtb_cli import resolve_binary
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.library.cores import (
    _HOME_PARTS,
    IMAG_FREQ_TOL,
    CoreTable,
    CoreTemplate3D,
    _is_local_path,
)
from eta_tsopt.library.snapshots import logical_name, snapshot_file, snapshot_status
from eta_tsopt.opt.irc import kabsch_rmsd

CORE_COORD_TOL_ANG: Final = 1e-6
"""A stated rule, not a cited value: per-coordinate tolerance of the re-derivation."""

CORE_RERUN_TOL_ANG: Final = 0.01
"""A stated rule, not a cited value: Kabsch RMSD allowed between a re-run's core and the table."""

CORES_DIR: Final = Path("research/cores")
RECORD_ENV: Final = {"OMP_NUM_THREADS": "1"}
_DECIMALS: Final = 6
_XTB_VERSION: Final = re.compile(r"xtb version (\S+)")
_TEMPLATE_KEYS: Final = (
    "template_id",
    "reaction_class",
    "core_smarts",
    "core_symbols",
    "atom_map",
    "active_primitives",
    "command",
    "inputs",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _priors_sha256() -> str:
    source = resources.files("eta_tsopt.library") / "data" / "motif_priors.json"
    return hashlib.sha256(source.read_bytes()).hexdigest()


def snapshot_path(sha: str) -> Path:
    """Return the logical name, as a path, of the motif table with sha256 ``sha``."""
    return Path(logical_name(sha))


def _snapshot_failure(sha: str) -> str | None:
    """Return why the snapshot of ``sha`` cannot be used, or ``None``."""
    state = snapshot_status(sha)
    if state == "ABSENT":
        return "no_snapshot"
    return None if state == "ok" else "snapshot_sha"


def _option_tokens(command: Sequence[str], option: str) -> list[tuple[int, str, str | None]]:
    """Return ``(index, name, value)`` of each token of a command that spells ``option``.

    ``route``'s parser accepts argparse abbreviations, so a token is ``option`` or a prefix of it
    of at least three characters (``--p``, ``--o``), in the space or the ``=`` form.
    """
    found: list[tuple[int, str, str | None]] = []
    index = 0
    while index < len(command):
        name, equals, value = command[index].partition("=")
        if len(name) >= 3 and option.startswith(name):
            if equals:
                found.append((index, name, value))
            elif index + 1 < len(command):
                found.append((index, name, command[index + 1]))
                index += 1
            else:
                found.append((index, name, None))
        index += 1
    return found


def _priors_tokens(command: Sequence[str]) -> list[tuple[int, str, str | None]]:
    return _option_tokens(command, "--priors")


def _own_out(command: Sequence[str], directory: str) -> bool:
    """Return whether the command has out tokens and each is ``--out`` naming ``directory``."""
    tokens = _option_tokens(command, "--out")
    return bool(tokens) and all(name == "--out" and value == directory for _, name, value in tokens)


def _canonical_priors(command: Sequence[str], sha: str) -> bool:
    """Return whether every priors token is ``--priors`` naming the snapshot of ``sha``."""
    snapshot = snapshot_path(sha).as_posix()
    return all(
        name == "--priors" and value == snapshot for _, name, value in _priors_tokens(command)
    )


def _without_tokens(command: Sequence[str]) -> list[str]:
    """Return the command without its priors and out tokens and their space-form values."""
    dropped: set[int] = set()
    for index, _, value in _priors_tokens(command) + _option_tokens(command, "--out"):
        dropped.add(index)
        if "=" not in command[index] and value is not None:
            dropped.add(index + 1)
    return [item for index, item in enumerate(command) if index not in dropped]


def _derived_priors_sha256(command: Sequence[str]) -> str:
    """Return the sha256 of the motif table the run of ``command`` read.

    Raises:
        ValueError: ``priors_path`` or ``no_snapshot``, as the message.
    """
    tokens = _priors_tokens(command)
    values = {value for _, _, value in tokens}
    bad = any(name != "--priors" or value is None for _, name, value in tokens)
    if not tokens or bad or len(values) > 1:
        raise ValueError("priors_path")
    value = str(values.pop())
    if Path(value).is_file():
        raise ValueError("priors_path")  # a file in the repository is never the snapshot's name
    sha = Path(value).stem
    state = snapshot_status(sha)
    if state == "ABSENT":
        raise ValueError("no_snapshot")
    if state != "ok" or value != logical_name(sha):
        raise ValueError("priors_path")
    return sha


def _read_xyz(path: Path) -> tuple[list[str], NDArray[np.float64]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _centred(x: NDArray[np.float64], atom_map: Sequence[int]) -> NDArray[np.float64]:
    """Return the mapped atoms minus their centroid (the table's frame)."""
    core = x[list(atom_map)]
    return np.asarray(core - core.mean(axis=0), dtype=np.float64)


def _xtb_version() -> str:
    """Return the version number the xtb binary reports."""
    completed = subprocess.run(
        [str(resolve_binary(None)), "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    found = _XTB_VERSION.search(completed.stdout)
    if found is None:
        raise CalculatorUnavailableError("xtb --version printed no version")
    return found[1]


def _verdict_failure(result: dict[str, Any]) -> str | None:
    """Return why a ``result.json`` does not verify its TS, or ``None``."""
    irc = result.get("diagnostics", {}).get("irc", {})
    if result.get("converged") is not True:
        return "not_converged"
    if result.get("irc_verified") is not True:
        return "irc_not_verified"
    if irc.get("irc_reaction_match") is not True:
        return "reaction_mismatch"
    if irc.get("n_below_cutoff") != 1:
        return "n_imaginary"
    return None


def _derive_entry(spec: dict[str, Any], run: str) -> dict[str, Any]:
    """Build the table entry of one run.

    The run's command must name its own snapshot and its own artifact directory.

    Raises:
        ValueError: With the failure reason as the message.
    """
    directory = Path(run)
    ts_path, result_path = directory / "ts.xyz", directory / "result.json"
    if not ts_path.is_file() or not result_path.is_file():
        raise ValueError("no_result")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    failure = _verdict_failure(result)
    if failure is not None:
        raise ValueError(failure)
    freq = result["diagnostics"]["irc"]["imaginary_freq_cm1"]
    if freq is None or not freq < 0:
        raise ValueError("imag_freq")
    symbols, x = _read_xyz(ts_path)
    atom_map = spec["atom_map"]
    if [symbols[i] for i in atom_map] != spec["core_symbols"]:
        raise ValueError("core_symbols")
    priors_sha256 = _derived_priors_sha256(spec["command"])
    if not _own_out(spec["command"], directory.as_posix()):
        raise ValueError("out_path")
    record = {
        "scheme": "computed",
        "template_id": spec["template_id"],
        "command": spec["command"],
        "env": RECORD_ENV,
        "calculator": "xtb",
        "method": "GFN2-xTB",
        "xtb_version": _xtb_version(),
        "xtb_version_source": "xtb --version run by check_cores derive",
        "eta_tsopt_version": eta_tsopt.__version__,
        "inputs": {
            role: {"path": path, "sha256": _sha256(Path(path))}
            for role, path in spec["inputs"].items()
        },
        "priors_sha256": priors_sha256,
        "artifact_dir": Path(run).as_posix(),
        "ts_sha256": _sha256(ts_path),
        "result_sha256": _sha256(result_path),
        "atom_map": atom_map,
        "frame": "centroid",
        "tier_used": result["tier_used"],
        "irc_verified": True,
        "irc_reaction_match": True,
        "n_imaginary": result["diagnostics"]["irc"]["n_below_cutoff"],
        "imag_freq_cm1": freq,
        "charge": result["ts_molecule"]["charge"],
        "multiplicity": result["ts_molecule"]["spin_multiplicity"],
        "date": datetime.now(UTC).date().isoformat(),
    }
    bounds = sorted((freq * (1 - IMAG_FREQ_TOL), freq * (1 + IMAG_FREQ_TOL)))
    template = CoreTemplate3D.model_validate(
        {
            "template_id": spec["template_id"],
            "reaction_class": spec["reaction_class"],
            "core_smarts": spec["core_smarts"],
            "core_symbols": spec["core_symbols"],
            "core_coords": [
                [round(float(v), _DECIMALS) for v in row] for row in _centred(x, atom_map)
            ],
            "active_primitives": spec["active_primitives"],
            "expected_imag_freq_range": [round(v, _DECIMALS) for v in bounds],
            "approved": False,
            "provenance": [json.dumps(record, sort_keys=True)],
        }
    )
    return template.model_dump(mode="json")


def derive(template: str, run: str) -> int:
    """Print the table entry of a run; return the exit code.

    Only a run whose command named its own snapshot and its own artifact directory is recorded.
    """
    spec = json.loads(Path(template).read_text(encoding="utf-8"))
    name = spec.get("template_id", "?")
    try:
        if set(spec) != set(_TEMPLATE_KEYS):
            raise ValueError(f"template.json needs exactly the keys {list(_TEMPLATE_KEYS)}")
        entry = _derive_entry(spec, run)
    except (ValueError, KeyError, OSError, CalculatorUnavailableError) as exc:
        print(f"DERIVE {name} FAIL:{' '.join(str(exc).split())}")
        return 1
    print(json.dumps(entry, sort_keys=True, indent=1))
    return 0


def _has_home_part(text: str) -> bool:
    return any(part in text for part in _HOME_PARTS)


def _record_paths(record: dict[str, Any]) -> list[str]:
    """Return the path-valued strings of a raw ``computed`` record."""
    inputs, env, command = record.get("inputs"), record.get("env"), record.get("command")
    values: list[Any] = [record.get("artifact_dir")]
    values += command if isinstance(command, list) else []
    values += list(env.values()) if isinstance(env, dict) else []
    if isinstance(inputs, dict):
        values += [e.get("path") for e in inputs.values() if isinstance(e, dict)]
    return [v for v in values if isinstance(v, str)]


def _home_paths(table: Path) -> list[str]:
    """Return the names (template ids, or files) that hold a local or home path."""
    names: set[str] = set()
    raw = json.loads(table.read_text(encoding="utf-8"))
    owners: dict[Path, str] = {}
    for template in raw.get("templates", []):
        name = str(template.get("template_id"))
        for text in template.get("provenance", []):
            record = json.loads(text)
            if record.get("scheme") != "computed":
                continue
            owners[Path(str(record.get("artifact_dir")))] = name
            if any(_is_local_path(v) for v in _record_paths(record)):
                names.add(name)
    for path in sorted(CORES_DIR.rglob("*")):
        if "__pycache__" in path.parts or not path.is_file():
            continue  # git ignores __pycache__; this check guards committed records
        if _has_home_part(_record_text(path)):
            names.add(owners.get(path.parent, path.as_posix()))
    return sorted(names)


def _record_text(path: Path) -> str:
    """Return a file's text; a ``.gz`` is read decompressed (one that is not gzip reads dirty)."""
    if path.name.endswith(".gz"):
        try:
            with gzip.open(path, "rt", encoding="utf-8", errors="replace") as handle:
                return handle.read()
        except (OSError, EOFError, zlib.error):
            return _HOME_PARTS[0]  # an undecompressable .gz is reported, never skipped (R43)
    return path.read_text(encoding="utf-8", errors="replace")


def _capture_exists(sources: Path | None, digest: str) -> bool:
    if sources is None or not sources.is_dir():
        return False
    return any(p.is_file() and _sha256(p) == digest for p in sources.rglob("*"))


def _check_computed(template: CoreTemplate3D, record: dict[str, Any]) -> str | None:
    """Return why a ``computed`` record fails against its artifacts, or ``None``."""
    directory = Path(record["artifact_dir"])
    if not directory.is_dir():
        return "artifact_dir"
    ts_path, result_path = directory / "ts.xyz", directory / "result.json"
    if not ts_path.is_file() or _sha256(ts_path) != record["ts_sha256"]:
        return "ts_sha256"
    if not result_path.is_file():
        return "result_sha256"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if _verdict_failure(result) is not None:
        return "verdict"
    if _sha256(result_path) != record["result_sha256"]:
        return "result_sha256"
    for entry in record["inputs"].values():
        path = Path(entry["path"])
        if not path.is_file() or _sha256(path) != entry["sha256"]:
            return "input_sha256"
    _, x = _read_xyz(ts_path)
    difference = np.abs(_centred(x, record["atom_map"]) - np.array(template.core_coords))
    if not float(difference.max()) <= CORE_COORD_TOL_ANG:
        return "core_coords"
    if result["diagnostics"]["irc"]["imaginary_freq_cm1"] != record["imag_freq_cm1"]:
        return "imag_freq"
    return None


def _summary(table: CoreTable | None, failures: int) -> None:
    templates = () if table is None else table.templates
    schemes = [{r["scheme"] for r in t.records()} for t in templates]
    print(
        f"CORES entries={len(templates)} computed={sum('computed' in s for s in schemes)} "
        f"lit={sum('lit' in s for s in schemes)} gaps={0 if table is None else len(table.gaps)} "
        f"failures={failures}"
    )


def check(table_path: str, sources: str | None) -> int:
    """Check a table against its artifacts; return the exit code."""
    path = Path(table_path)
    try:
        # Before the load, which refuses a local path without saying which template has it.
        dirty = _home_paths(path)
        if dirty:
            for name in dirty:
                print(f"CORE {name} FAIL:home_path")
            _summary(None, len(dirty))
            return 1
        table = CoreTable.load(path)
    except (ValueError, OSError) as exc:
        print(f"CORE table FAIL:load:{' '.join(str(exc).split())}")
        _summary(None, 1)
        return 1
    failures = 0
    for template in table.templates:
        failure = None
        for record in template.records():
            if record["scheme"] == "computed":
                failure = (
                    failure
                    or _check_computed(template, record)
                    or _snapshot_failure(record["priors_sha256"])
                    or (
                        None
                        if _canonical_priors(record["command"], record["priors_sha256"])
                        else "priors_path"
                    )
                    or (None if _own_out(record["command"], record["artifact_dir"]) else "out_path")
                )
            elif record["scheme"] == "lit" and not _capture_exists(
                None if sources is None else Path(sources), record["artifact_sha256"]
            ):
                failure = failure or "capture"
        failures += failure is not None
        print(f"CORE {template.template_id} " + ("ok" if failure is None else f"FAIL:{failure}"))
    _summary(table, failures)
    return 1 if failures else 0


def _rerun_one(template: CoreTemplate3D, record: dict[str, Any], work: Path) -> str:
    """Run one record's command again and return its ``RERUN`` line.

    The run reads the committed snapshot of the record's motif table, so it proves that the record
    is reproducible on the table its run read. It does not show that the current shipped table
    re-finds the core. It reads only the record's snapshot and writes only under ``work``: every
    priors and out token of the record is replaced.
    """
    verified = match = False
    rmsd = float("nan")
    snapshot = _snapshot_failure(record["priors_sha256"])
    priors = {None: "same", "no_snapshot": "missing", "snapshot_sha": "mismatch"}[snapshot]
    command = _without_tokens(record["command"])
    outs = _option_tokens(record["command"], "--out")
    out = work / template.template_id
    failure = None
    if snapshot is not None:
        failure = snapshot
    elif command[:3] != ["python", "-m", "eta_tsopt"] or all(v is None for _, _, v in outs):
        failure = "command"
    else:
        # Both go where the first out token stood, counted in the items that are kept.
        at = len(_without_tokens(record["command"][: outs[0][0]]))
        # The run reads the resolved file; nothing records it (the record keeps the logical name).
        resolved = str(snapshot_file(record["priors_sha256"]))
        command[at:at] = ["--priors", resolved, "--out", str(out)]
        # The record's env goes on top of ours: the xtb binary is named only by the environment.
        completed = subprocess.run(
            [sys.executable, *command[1:]], env={**os.environ, **record["env"]}, check=False
        )
        result_path = out / "result.json"
        if not result_path.is_file():
            failure = f"route_exit_{completed.returncode}"
        else:
            result = json.loads(result_path.read_text(encoding="utf-8"))
            irc = result["diagnostics"]["irc"]
            verified = result["irc_verified"] is True
            match = irc["irc_reaction_match"] is True
            _, x = _read_xyz(out / "ts.xyz")
            rmsd = kabsch_rmsd(x[list(record["atom_map"])], template.core_coords)
            if result["converged"] is not True:
                failure = "not_converged"
            elif not verified:
                failure = "irc_not_verified"
            elif not match:
                failure = "reaction_mismatch"
            elif completed.returncode != 0:
                failure = f"route_exit_{completed.returncode}"
            elif not rmsd <= CORE_RERUN_TOL_ANG:
                failure = "core_rmsd"
    status = "ok" if failure is None else f"FAIL:{failure}"
    return (
        f"RERUN {template.template_id} priors={priors} verified={verified} match={match} "
        f"core_rmsd={rmsd:.6f} {status}"
    )


def rerun(table_path: str, work: str) -> int:
    """Re-run every ``computed`` record's command; return the exit code."""
    try:
        table = CoreTable.load(table_path)
    except (ValueError, OSError) as exc:
        print(f"CORE table FAIL:load:{' '.join(str(exc).split())}")
        _summary(None, 1)
        return 1
    directory = Path(work).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    failures = 0
    for template in table.templates:
        for record in template.records():
            if record["scheme"] != "computed":
                continue
            sys.stdout.flush()
            line = _rerun_one(template, record, directory)
            failures += not line.endswith(" ok")
            print(line, flush=True)
    _summary(table, failures)
    return 1 if failures else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run one subcommand and return its exit code."""
    parser = argparse.ArgumentParser(prog="check_cores")
    commands = parser.add_subparsers(dest="action", required=True)
    derived = commands.add_parser("derive", help="print the table entry of a finished run")
    derived.add_argument("--template", required=True)
    derived.add_argument("--run", required=True)
    checked = commands.add_parser("check", help="check a table against its artifacts")
    checked.add_argument("--table", required=True)
    checked.add_argument("--sources")
    again = commands.add_parser("rerun", help="run each recorded command again (host job)")
    again.add_argument("--table", required=True)
    again.add_argument("--work", required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code or 0)
    if args.action == "derive":
        return derive(args.template, args.run)
    if args.action == "check":
        return check(args.table, args.sources)
    return rerun(args.table, args.work)


if __name__ == "__main__":
    sys.exit(main())
