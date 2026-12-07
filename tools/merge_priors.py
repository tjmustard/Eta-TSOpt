"""Merge a mined motif table into the shipped one (release-0.5.0, slice 06, R5-M).

Run it as ``python -I tools/merge_priors.py --table <shipped json> --mined <mined json> --out
<json>``. It exits 0 on success, 1 on a refused input (writing nothing) and 2 on an argument error.

Inputs:

* ``--table`` is loaded with ``MotifTable.load(..., allow_synthetic=False)``. Its entries with no
  ``mined`` record (the literature entries) and its gaps are the base. Its entries that carry a
  ``mined`` record are replaced, and counted as ``replaced=``.
* ``--mined`` is the miner's output (``--min-samples 10``). It is read with the table's own entry
  and record checks, minus the shipping floor, so the tool applies the floor itself and counts
  ``below_floor=``. A ``synthetic`` record is refused.

Refusals (exit 1, nothing written), over every ``mined`` record of ``--mined``:

* a local string under R5-P: it starts with ``/``, ``~`` or a Windows drive, or contains
  ``/home/``, ``/Users/``, ``/root/``, ``~/`` or ``$HOME``. For a ``command`` element of the form
  ``--opt=value`` the value after the first ``=`` is checked too. URLs and DOIs are not local.
  Printed ``REFUSED key=<k> local=<the string>``;
* ``miner`` other than ``eta_tsopt <version>`` of the running package (R5-V). Printed
  ``REFUSED key=<k> miner=<value>``.

The rule is slice 05's item 7(f) as replan R4 wrote it:

* a mined entry with ``sample_count < MIN_SHIPPED_MINED_SAMPLES`` is not copied (``below_floor``);
* every other mined entry is copied unchanged;
* on a key that has a literature entry the mined entry wins iff ``sample_count >=
  MIN_SLOPE_SAMPLES``, else the literature entry does. The loser is dropped, never written to
  ``gaps``, and printed ``SHADOWED key=<k> shipped=<lit|mined> dropped=<lit|mined> mined_n=<n>``
  (a dropped literature entry's line also names its ``capture`` and ``locator``);
* on a gap key the mined entry ships and the gap is removed: ``FILLED key=<k> mined_n=<n>``.

The output is written with ``MotifTable.dump`` and re-loaded with the shipped load; a failed
re-load exits 1 and no ``--out`` is left behind. The summary line is ``MERGE lit=<a> mined=<b>
replaced=<r> gaps=<g> shadowed=<s> filled=<f> below_floor=<n>``.

Stated limit: the tool rebuilds from the shipped table, so a literature entry shadowed earlier,
or a gap filled earlier, is not in its input. At v0.5.0 both counts are 0 (``shadowed=0``,
``filled=0``), so the refresh is exact.
"""

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from eta_tsopt import __version__
from eta_tsopt.library import MIN_SHIPPED_MINED_SAMPLES, MIN_SLOPE_SAMPLES
from eta_tsopt.library.schema import TABLE_SCHEMA, MotifEntry, MotifTable

_URL = re.compile(r"^https?://")
_DOI = re.compile(r"^10\.\d{4,9}/")
_LEADING = re.compile(r"^(?:[/~]|[A-Za-z]:[\\/])")
_MARKERS = ("/home/", "/Users/", "/root/", "~/", "$HOME")


def is_local(text: str) -> bool:
    """Return True if a string is a local path under R5-P (URLs and DOIs never are)."""
    if _URL.match(text) or _DOI.match(text):
        return False
    return _LEADING.match(text) is not None or any(m in text for m in _MARKERS)


def _strings(value: object) -> list[str]:
    """Return every string inside a JSON value; a ``--opt=value`` string also yields its value."""
    if isinstance(value, str):
        found = [value]
        if "=" in value:
            found.append(value.split("=", 1)[1])
        return found
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _strings(item)]
    return []


def _mined_record(entry: MotifEntry) -> dict[str, object] | None:
    return next((r for r in entry.records() if r["scheme"] == "mined"), None)


def _read_mined(path: Path) -> list[MotifEntry]:
    """Read the miner's output: the table's own checks, without the shipping floor."""
    obj = json.loads(path.read_bytes().decode("utf-8"))
    if not isinstance(obj, dict) or set(obj) != {"schema", "entries", "gaps"}:
        raise ValueError("a motif table file needs exactly 'schema', 'entries' and 'gaps'")
    if obj["schema"] != TABLE_SCHEMA:
        raise ValueError(f"unsupported table schema {obj['schema']!r}")
    entries = [MotifEntry.model_validate(e) for e in obj["entries"]]
    table = MotifTable(entries, obj["gaps"], allow_synthetic=True)
    for entry in table.entries:
        if any(r["scheme"] == "synthetic" for r in entry.records()):
            raise ValueError(f"{entry.motif_key}: a synthetic record is not allowed")
    return list(table.entries)


def _refusals(entries: Sequence[MotifEntry]) -> list[str]:
    lines: list[str] = []
    for entry in entries:
        record = _mined_record(entry)
        if record is None:
            continue
        key = entry.motif_key
        lines.extend(f"REFUSED key={key} local={s}" for s in _strings(record) if is_local(s))
        if record["miner"] != f"eta_tsopt {__version__}":
            lines.append(f"REFUSED key={key} miner={record['miner']}")
    return lines


def _lit_where(entry: MotifEntry) -> str:
    lit = next(r for r in entry.records() if r["scheme"] == "lit")
    return f"capture={lit['capture']} locator={lit['locator']}"


def merge(table: MotifTable, mined: Sequence[MotifEntry]) -> tuple[MotifTable, list[str], str]:
    """Apply the 7(f) rule; return the merged table, its SHADOWED/FILLED lines and the summary."""
    base = [e for e in table.entries if _mined_record(e) is None]
    replaced = len(table.entries) - len(base)
    lit = {e.motif_key: e for e in base}
    gaps = {g["key"]: g for g in table.gaps}
    shipped: dict[str, MotifEntry] = dict(lit)
    shadow: dict[str, str] = {}
    filled: dict[str, str] = {}
    below_floor = 0
    for entry in sorted(mined, key=lambda e: e.motif_key):
        key, n = entry.motif_key, entry.sample_count
        if n < MIN_SHIPPED_MINED_SAMPLES:
            below_floor += 1
        elif key in lit:
            if n >= MIN_SLOPE_SAMPLES:
                shipped[key] = entry
                shadow[key] = (
                    f"SHADOWED key={key} shipped=mined dropped=lit mined_n={n} "
                    f"{_lit_where(lit[key])}"
                )
            else:
                shadow[key] = f"SHADOWED key={key} shipped=lit dropped=mined mined_n={n}"
        else:
            shipped[key] = entry
            if key in gaps:
                del gaps[key]
                filled[key] = f"FILLED key={key} mined_n={n}"
    merged = MotifTable(shipped.values(), gaps.values(), allow_synthetic=False)
    lines = [shadow[k] for k in sorted(shadow)] + [filled[k] for k in sorted(filled)]
    n_mined = sum(1 for e in merged.entries if _mined_record(e) is not None)
    summary = (
        f"MERGE lit={len(merged) - n_mined} mined={n_mined} replaced={replaced} "
        f"gaps={len(merged.gaps)} shadowed={len(shadow)} filled={len(filled)} "
        f"below_floor={below_floor}"
    )
    return merged, lines, summary


def main(argv: Sequence[str] | None = None) -> int:
    """Run the merge; return the process exit code."""
    parser = argparse.ArgumentParser(prog="merge_priors", description=__doc__.split("\n")[0])
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--mined", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        table = MotifTable.load(args.table, allow_synthetic=False)
        mined = _read_mined(args.mined)
    except (OSError, ValueError) as exc:
        print(f"REFUSED input={exc}")
        return 1
    refused = _refusals(mined)
    if refused:
        print("\n".join(refused))
        return 1
    try:
        merged, lines, summary = merge(table, mined)
    except ValueError as exc:
        print(f"REFUSED merge={exc}")
        return 1
    scratch = args.out.with_name(args.out.name + ".merge-tmp")
    try:
        merged.dump(scratch)
        MotifTable.load(scratch, allow_synthetic=False)
    except (OSError, ValueError) as exc:
        scratch.unlink(missing_ok=True)
        print(f"REFUSED reload={exc}")
        return 1
    os.replace(scratch, args.out)
    for line in lines:
        print(line)
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
