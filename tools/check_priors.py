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
* ``synthetic``: a failure in a shipped table.
* ``approved``: printed as ``APPROVED key=... by=... commit=...`` and passed; the load already
  requires such a record to sit on an ``approved=True`` entry. A seat never writes one.

Output: one ``PRIOR key=... scheme=... check=pass|by-eye|FAIL:<why>`` line per entry, then
``PRIORS entries= lit= mined= by_eye= gaps= failures=`` (``lit``, ``mined`` and ``by_eye`` count
records). The exit code is 0 only when there are no failures and 2 on an argument error.
"""

import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path

from eta_tsopt.library.schema import MotifEntry, MotifTable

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


def check_entry(entry: MotifEntry, sources: Path, mined: Path | None) -> str:
    """Check one entry against its sources.

    Args:
        entry: The entry.
        sources: The directory of captures.
        mined: The directory of the mined run (``motif_priors_t1x.json`` and ``RUN.md``), or
            ``None``.

    Returns:
        ``pass``, ``by-eye`` (a record only a person can read back) or ``FAIL:<why>``. An entry
        with no ``lit`` or ``mined`` record is ``FAIL:uncited``.
    """
    records = entry.records()
    schemes = [r["scheme"] for r in records]
    if "lit" not in schemes and "mined" not in schemes:
        return "FAIL:uncited"
    if "synthetic" in schemes:
        return "FAIL:synthetic record in a shipped table"
    results: list[str] = []
    for rec in records:
        if rec["scheme"] == "lit":
            results.append(_check_lit(rec, sources))
        elif rec["scheme"] == "mined":
            results.append(_check_mined(entry, mined))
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
    try:
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    try:
        table = MotifTable.load(args.table, allow_synthetic=False)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    lit = mined = by_eye = failures = 0
    for entry in table.entries:
        records = entry.records()
        lit += sum(1 for r in records if r["scheme"] == "lit")
        mined += sum(1 for r in records if r["scheme"] == "mined")
        check = check_entry(entry, args.sources, args.mined)
        by_eye += sum(1 for r in records if r["scheme"] == "lit" and check == "by-eye")
        failures += check.startswith("FAIL")
        scheme = "+".join(sorted({str(r["scheme"]) for r in records}))
        print(f"PRIOR key={entry.motif_key} scheme={scheme} check={check}")
    print(
        f"PRIORS entries={len(table)} lit={lit} mined={mined} by_eye={by_eye} "
        f"gaps={len(table.gaps)} failures={failures}"
    )
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
