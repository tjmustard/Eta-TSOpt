"""Mechanical citation check of a motif-prior table (release-0.5.0, the release gate's step 1).

Run it as ``python -I tools/check_priors.py --table <json> --sources <dir> [--mined <dir>]``. It
loads the table with the shipped load (``allow_synthetic=False``) and checks every entry's
records against the captured sources:

* ``lit``: the capture exists under ``--sources`` and its sha256 equals the record's. A
  ``table_text`` record on an ``.xml`` capture is then read back: the ``table-wrap`` labelled
  ``Table n`` is flattened to cell texts, the row whose first cell equals the locator's row name
  and the column whose header cell equals the locator's column name give one cell, and its text
  must equal ``quote``. Any other capture (a PDF, an image) cannot be parsed with the standard
  library: the record prints ``CHECK-BY-EYE <capture> <locator> <quote>`` and the entry's check is
  ``by-eye`` (the sha256 check still applies).
* ``mined``: ``<mined>/motif_priors_t1x.json`` exists, its sha256 equals the ``output_sha256:``
  line of ``<mined>/RUN.md``, and the entry's numeric fields equal that file's entry for the key.
* ``computed_ts``: the run directory's ``ts.xyz`` and ``result.json`` and the three input files
  hash to the record, the run is verified (the rule ``check_cores.py`` applies to a core), the
  reaction's own bond diff emits the entry's key at the record's atoms, the bond lengths measured
  on ``ts.xyz`` equal the record's values at 6 decimals, and the pinned snapshot (local-only,
  ``library.snapshots``) exists and hashes to the record. Paths resolve against the
  repository root, not the working directory.
  The failures are ``run_missing``, ``ts_sha``, ``result_sha``, ``input_sha``, ``not_verified``,
  ``key``, ``values``, ``no_snapshot`` and ``snapshot_sha``.
* ``computed`` (release-0.7.0, slice 11), for an entry and for a comparison that cites it: per
  observation, the run directory's ``route/ts.xyz`` and ``route/result.json`` hash to the record
  and its ``verdict.json`` says ``PASS``; then every observation is re-measured on its TS, from
  the run's key fixture, through ``tools/derive_panel_priors.py``, and the miner's own statistics
  over them reproduce ``median_val``, ``iqr_val``, ``min_bound`` and ``max_bound`` at 6 decimals.
  The failures are ``missing_run``, ``ts_sha``, ``result_sha``, ``not_verified`` and ``values``.
  Paths resolve against the repository root. A comparison that cites ``computed`` prints one
  ``PRIOR`` line (``scheme=comparison:computed``); other comparisons print none.
* ``synthetic``: a failure in a shipped table.
* ``approved``: printed as ``APPROVED key=... by=... commit=...`` and passed; the load already
  requires such a record to sit on an ``approved=True`` entry. A seat never writes one.

Output: one ``PRIOR key=... scheme=... check=pass|by-eye|FAIL:<why>`` line per entry, then
``PRIORS entries= lit= mined= by_eye= gaps= failures=`` (``lit``, ``mined`` and ``by_eye`` count
records). The exit code is 0 only when there are no failures and 2 on an argument error.
"""

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

from eta_tsopt.library.miner import _rounded, _statistics
from eta_tsopt.library.schema import MotifEntry, MotifTable
from eta_tsopt.library.snapshots import snapshot_status
from eta_tsopt.library.tools import measure_bonds, reaction_bond_atoms

_ROOT = Path(__file__).resolve().parents[1]
_BLOCK = 1 << 20
_LOCATOR = re.compile(r"^Table (\d+), row (.+), column (.+)$")
_OUTPUT_SHA = re.compile(r"^output_sha256:\s*([0-9a-f]{64})\s*$", re.MULTILINE)
_MINED_FIELDS = (
    "median_val",
    "iqr_val",
    "min_bound",
    "max_bound",
    "empirical_k_eff",
    "hammond_slope",
    "sample_count",
)
_MINED_FILE = "motif_priors_t1x.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(_BLOCK):
            digest.update(block)
    return digest.hexdigest()


def _text(element: ET.Element) -> str:
    """Return an element's text with tags stripped and whitespace collapsed."""
    return " ".join("".join(element.itertext()).split())


def _xml_cell(capture: Path, locator: str) -> str | None:
    """Return the text of the cell the locator names in an XML capture, or ``None``."""
    match = _LOCATOR.match(locator)
    if match is None:
        return None
    number, row_name, column = match.groups()
    root = ET.parse(capture).getroot()
    for wrap in root.iter("table-wrap"):
        label = wrap.find("label")
        if label is None or _text(label) != f"Table {number}":
            continue
        rows = [[_text(c) for c in tr if c.tag in ("th", "td")] for tr in wrap.iter("tr")]
        header = next((r for r in rows if column in r), None)
        if header is None:
            return None
        index = header.index(column)
        for row in rows:
            if row and row[0] == row_name and row is not header and index < len(row):
                return row[index]
    return None


def _check_lit(rec: dict[str, object], sources: Path) -> str:
    """Return ``pass``, ``by-eye`` or ``FAIL:<why>`` for one ``lit`` record."""
    capture = sources / str(rec["capture"])
    if not capture.is_file():
        return f"FAIL:capture {rec['capture']} missing"
    if _sha256(capture) != rec["sha256"]:
        return f"FAIL:sha256 of {rec['capture']} differs"
    if rec["read_from"] != "table_text" or capture.suffix != ".xml":
        print(f"CHECK-BY-EYE {rec['capture']} {rec['locator']} {rec['quote']}")
        return "by-eye"
    try:
        cell = _xml_cell(capture, str(rec["locator"]))
    except ET.ParseError as exc:
        return f"FAIL:{rec['capture']} is not parseable XML ({exc})"
    if cell is None:
        return f"FAIL:locator {rec['locator']!r} not found in {rec['capture']}"
    if cell != rec["quote"]:
        return f"FAIL:cell {cell!r} differs from quote {rec['quote']!r}"
    return "pass"


def _check_mined(entry: MotifEntry, mined: Path | None) -> str:
    """Return ``pass`` or ``FAIL:<why>`` for the mined records of one entry."""
    if mined is None:
        return "FAIL:mined record but no --mined directory"
    output = mined / _MINED_FILE
    run = mined / "RUN.md"
    if not output.is_file() or not run.is_file():
        return f"FAIL:{_MINED_FILE} or RUN.md missing in {mined}"
    recorded = _OUTPUT_SHA.search(run.read_text(encoding="utf-8"))
    if recorded is None:
        return "FAIL:RUN.md has no output_sha256 line"
    if _sha256(output) != recorded.group(1):
        return f"FAIL:sha256 of {_MINED_FILE} differs from RUN.md"
    table = json.loads(output.read_text(encoding="utf-8"))
    found = {e["motif_key"]: e for e in table["entries"]}.get(entry.motif_key)
    if found is None:
        return f"FAIL:key not in {_MINED_FILE}"
    for field in _MINED_FIELDS:
        if getattr(entry, field) != found[field]:
            return f"FAIL:{field} differs from {_MINED_FILE}"
    return "pass"


def _verdict_failure(result: dict[str, object]) -> str | None:
    """Return why a ``result.json`` does not verify its TS: ``check_cores.py``'s one rule."""
    path = Path(__file__).resolve().with_name("check_cores.py")
    spec = importlib.util.spec_from_file_location("_check_cores_rule", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    failure = module._verdict_failure(result)
    return None if failure is None else str(failure)


def _check_computed_ts(entry: MotifEntry, rec: dict[str, object], root: Path) -> str:
    """Return ``pass`` or ``FAIL:<why>`` for one ``computed_ts`` record of an entry."""
    run = root / str(rec["run_dir"])
    ts_path, result_path = run / "ts.xyz", run / "result.json"
    if not ts_path.is_file() or not result_path.is_file():
        return "FAIL:run_missing"
    if _sha256(ts_path) != rec["ts_sha256"]:
        return "FAIL:ts_sha"
    if _sha256(result_path) != rec["result_sha256"]:
        return "FAIL:result_sha"
    inputs = rec["inputs"]
    assert isinstance(inputs, dict)
    for item in inputs.values():
        path = root / str(item["path"])
        if not path.is_file() or _sha256(path) != item["sha256"]:
            return "FAIL:input_sha"
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
        failure = _verdict_failure(result if isinstance(result, dict) else {})
    except (OSError, ValueError):
        failure = "unreadable"
    if failure is not None:
        return "FAIL:not_verified"
    try:
        emitted = reaction_bond_atoms(
            root / inputs["reactant"]["path"], root / inputs["product"]["path"]
        )
    except (OSError, ValueError):
        return "FAIL:key"
    atoms = rec["atoms"]
    assert isinstance(atoms, list)
    if emitted.get(entry.motif_key) != tuple(sorted((int(i), int(j)) for i, j in atoms)):
        return "FAIL:key"
    try:
        measured = measure_bonds(ts_path, atoms)
    except (OSError, ValueError):
        return "FAIL:values"
    if measured != rec["values"]:
        return "FAIL:values"
    state = snapshot_status(str(rec["snapshot"]))
    if state == "ABSENT":
        return "FAIL:no_snapshot"
    if state != "ok":
        return "FAIL:snapshot_sha"
    return "pass"


def _load_deriver() -> ModuleType:
    """Load ``tools/derive_panel_priors.py``, the one place a panel observation is measured."""
    path = Path(__file__).resolve().with_name("derive_panel_priors.py")
    spec = importlib.util.spec_from_file_location("_derive_panel_priors_rule", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _check_computed(entry: MotifEntry, rec: dict[str, object], root: Path) -> str:
    """Return ``pass`` or ``FAIL:<why>`` for one ``computed`` record: re-derive it from its runs."""
    deriver = _load_deriver()
    observations = rec["observations"]
    assert isinstance(observations, list)
    measured: dict[str, dict[tuple[str, tuple[int, ...]], float]] = {}
    for obs in observations:
        run = root / str(obs["run_dir"])
        ts_path, result_path = run / "route" / "ts.xyz", run / "route" / "result.json"
        if not (run / "run.json").is_file() or not ts_path.is_file() or not result_path.is_file():
            return "FAIL:missing_run"
        if _sha256(ts_path) != obs["ts_sha256"]:
            return "FAIL:ts_sha"
        if _sha256(result_path) != obs["result_sha256"]:
            return "FAIL:result_sha"
        try:
            verdict = json.loads((run / "verdict.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return "FAIL:not_verified"
        if not isinstance(verdict, dict) or verdict.get("verdict") != "PASS":
            return "FAIL:not_verified"
        if obs["run_dir"] not in measured:
            try:
                found = deriver.measure_run(root, run)
            except (OSError, ValueError):
                return "FAIL:values"
            measured[str(obs["run_dir"])] = {(o.key, o.atoms): o.value for o in found}
    values: list[float] = []
    for obs in observations:
        value = measured[str(obs["run_dir"])].get((entry.motif_key, tuple(obs["atoms"])))
        if value is None:
            return "FAIL:values"
        values.append(value)
    median, iqr, low, high, _, _ = _statistics(entry.primitive_kind, values, [None] * len(values))
    stated = (entry.median_val, entry.iqr_val, entry.min_bound, entry.max_bound)
    if tuple(_rounded(x) for x in (median, iqr, low, high)) != stated:
        return "FAIL:values"
    return "pass"


def check_entry(
    entry: MotifEntry, sources: Path, mined: Path | None, root: Path | None = None
) -> str:
    """Check one entry against its sources.

    Args:
        entry: The entry.
        sources: The directory of captures.
        mined: The directory of the mined run (``motif_priors_t1x.json`` and ``RUN.md``), or
            ``None``.
        root: The repository root, where a ``computed_ts`` record's run and inputs
            sit; ``None`` is the root above this file.

    Returns:
        ``pass``, ``by-eye`` (a record only a person can read back) or ``FAIL:<why>``. An entry
        with no ``lit`` or ``mined`` record is ``FAIL:uncited``.
    """
    records = entry.records()
    schemes = [r["scheme"] for r in records]
    if not {"lit", "mined", "computed_ts", "computed"} & set(schemes):
        return "FAIL:uncited"
    if "synthetic" in schemes:
        return "FAIL:synthetic record in a shipped table"
    results: list[str] = []
    for rec in records:
        if rec["scheme"] == "lit":
            results.append(_check_lit(rec, sources))
        elif rec["scheme"] == "mined":
            results.append(_check_mined(entry, mined))
        elif rec["scheme"] == "computed_ts":
            results.append(_check_computed_ts(entry, rec, _ROOT if root is None else root))
        elif rec["scheme"] == "computed":
            results.append(_check_computed(entry, rec, _ROOT if root is None else root))
        elif rec["scheme"] == "approved":
            print(f"APPROVED key={entry.motif_key} by={rec['by']} commit={rec['commit']}")
    failed = [r for r in results if r.startswith("FAIL")]
    if failed:
        return failed[0]
    return "by-eye" if "by-eye" in results else "pass"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check; return 0 when every entry passes, 1 on a failure, 2 on bad arguments."""
    parser = argparse.ArgumentParser(prog="check_priors.py", description=__doc__)
    parser.add_argument("--table", required=True, type=Path)
    parser.add_argument("--sources", required=True, type=Path)
    parser.add_argument("--mined", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=None, help="the repository root")
    try:
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    try:
        table = MotifTable.load(args.table, allow_synthetic=False)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    root = None if args.root is None else args.root.resolve()
    lit = mined = by_eye = failures = 0
    for entry in table.entries:
        records = entry.records()
        lit += sum(1 for r in records if r["scheme"] == "lit")
        mined += sum(1 for r in records if r["scheme"] == "mined")
        check = check_entry(entry, args.sources, args.mined, root)
        by_eye += sum(1 for r in records if r["scheme"] == "lit" and check == "by-eye")
        failures += check.startswith("FAIL")
        scheme = "+".join(sorted({str(r["scheme"]) for r in records}))
        print(f"PRIOR key={entry.motif_key} scheme={scheme} check={check}")
    for comparison in table.comparisons:
        for rec in comparison.records():
            if rec["scheme"] != "computed":
                continue
            check = _check_computed(comparison, rec, _ROOT if root is None else root)
            failures += check.startswith("FAIL")
            print(f"PRIOR key={comparison.motif_key} scheme=comparison:computed check={check}")
    print(
        f"PRIORS entries={len(table)} lit={lit} mined={mined} by_eye={by_eye} "
        f"gaps={len(table.gaps)} failures={failures}"
    )
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
