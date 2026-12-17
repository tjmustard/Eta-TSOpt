"""Merge a mined or a computed motif table into the shipped one.

Run it as ``python -I tools/merge_priors.py --table <shipped json> --mined <mined json> --out
<json>`` (release-0.5.0, slice 06, R5-M) or with ``--computed <candidates json>`` in place of
``--mined`` (release-0.7.0, slice 11; see "The computed merge"). Exactly one of the two. It exits
0 on success, 1 on a refused input (writing nothing) and 2 on an argument error.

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

The computed merge (``--computed C``, the output of ``tools/derive_panel_priors.py``)
----------------------------------------------------------------------------------

``C`` is read with the table's own entry and record checks. Refusals (exit 1, nothing written),
each printed ``REFUSED key=<k> ...``:

* ``local=<s>``: a local path in a ``computed`` record;
* ``on=mined`` or ``on=gap``: the key is a mined key or a gap key of ``--table``;
* ``averaged``: the merge would make one value from two sources: a candidate that cites anything
  besides ``computed``, a ``computed_ts`` or ``computed`` entry already on the key, or a ``lit``
  entry on a key with no metal context (the F28 precedence below covers metal-context keys only);
* ``source=<why>``: the ``source`` records cannot be derived (a DOI with no ledger row).

Precedence (F28, the lead's ruling): on a metal-context key with a ``lit`` entry the computed
entry becomes the entry and the ``lit`` entry moves to ``comparisons`` unchanged
(``MOVED key=<k> lit->comparisons``); otherwise the computed entry is added (``ADDED key=<k>
n=<n>``). Nothing is averaged. Every added entry carries the ``source`` records that
``derive_source_records`` gives (the shipped ledger, or ``--sources``); a moved ``lit`` entry
keeps its own byte for byte. Candidate gaps are added to the table's gaps, except on a key that
holds an entry (a gap beside an entry would collide). ``comparisons`` already in ``--table`` are
kept. ``--root`` (default: the repository root) is where the observation runs and the snapshot
sit, for the ``source`` records. The summary line is ``MERGE added=<a> moved=<m> gaps=<g>
refused=<r>``. The ledger's ``taken`` counts are then brought up to date with
``tools/backfill_sources.py``.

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
from eta_tsopt.library.schema import TABLE_SCHEMA, MotifEntry, MotifTable, parse_key
from eta_tsopt.library.sources import Ledger, derive_source_records

_ROOT = Path(__file__).resolve().parents[1]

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


def _read_computed(path: Path) -> tuple[list[MotifEntry], list[dict[str, str]]]:
    """Read a candidate table of ``computed`` entries and its gaps (no shipping floor)."""
    obj = json.loads(path.read_bytes().decode("utf-8"))
    if not isinstance(obj, dict) or set(obj) != {"schema", "entries", "gaps"}:
        raise ValueError("a candidate file needs exactly 'schema', 'entries' and 'gaps'")
    if obj["schema"] != TABLE_SCHEMA:
        raise ValueError(f"unsupported table schema {obj['schema']!r}")
    table = MotifTable(
        [MotifEntry.model_validate(e) for e in obj["entries"]], obj["gaps"], allow_synthetic=True
    )
    for entry in table.entries:
        if not any(r["scheme"] == "computed" for r in entry.records()):
            raise ValueError(f"{entry.motif_key}: a candidate entry needs a computed record")
    return list(table.entries), list(table.gaps)


def _schemes(entry: MotifEntry) -> set[str]:
    return {str(r["scheme"]) for r in entry.records()}


def merge_computed(
    table: MotifTable,
    candidates: Sequence[MotifEntry],
    cand_gaps: Sequence[dict[str, str]],
    ledger: Ledger,
    root: Path,
) -> tuple[MotifTable | None, list[str]]:
    """Apply the F28 rule; return the merged table (``None`` when refused) and the output lines."""
    present = {e.motif_key: e for e in table.entries}
    gap_keys = {g["key"] for g in table.gaps}
    refused: list[str] = []
    for entry in sorted(candidates, key=lambda e: e.motif_key):
        key = entry.motif_key
        record = next(r for r in entry.records() if r["scheme"] == "computed")
        refused.extend(f"REFUSED key={key} local={s}" for s in _strings(record) if is_local(s))
        existing = present.get(key)
        if existing is not None and _mined_record(existing) is not None:
            refused.append(f"REFUSED key={key} on=mined")
        elif key in gap_keys:
            refused.append(f"REFUSED key={key} on=gap")
        elif _schemes(entry) - {"computed", "source"} or (
            existing is not None
            and (
                _schemes(existing) & {"computed", "computed_ts"}
                or "lit" not in _schemes(existing)
                or parse_key(key).context is None
            )
        ):
            refused.append(f"REFUSED key={key} averaged")
    if not refused:
        entries = dict(present)
        comparisons = list(table.comparisons)
        lines: list[str] = []
        moved = added = 0
        for candidate in sorted(candidates, key=lambda e: e.motif_key):
            key = candidate.motif_key
            try:
                records = derive_source_records(candidate, ledger, repo_root=root)
            except (OSError, ValueError) as exc:
                refused.append(f"REFUSED key={key} source={exc}")
                continue
            sourced = MotifEntry.model_validate(
                {**candidate.model_dump(), "provenance": [*candidate.provenance, *records]}
            )
            if key in entries:
                comparisons.append(entries[key])
                lines.append(f"MOVED key={key} lit->comparisons")
                moved += 1
            else:
                lines.append(f"ADDED key={key} n={candidate.sample_count}")
                added += 1
            entries[key] = sourced
        gaps = {(g["key"], g["reason"]): g for g in table.gaps}
        for gap in cand_gaps:
            if gap["key"] not in entries:
                gaps[(gap["key"], gap["reason"])] = gap
        kept = len(gaps) - len(table.gaps)
        if not refused:
            merged = MotifTable(
                entries.values(), gaps.values(), allow_synthetic=False, comparisons=comparisons
            )
            lines.append(f"MERGE added={added} moved={moved} gaps={kept} refused=0")
            return merged, lines
    return None, [*refused, f"MERGE added=0 moved=0 gaps=0 refused={len(refused)}"]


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


def _write_reloaded(merged: MotifTable, out: Path) -> bool:
    """Write the table beside ``out``, re-load it with the shipped load, then move it into place."""
    scratch = out.with_name(out.name + ".merge-tmp")
    try:
        merged.dump(scratch)
        MotifTable.load(scratch, allow_synthetic=False)
    except (OSError, ValueError) as exc:
        scratch.unlink(missing_ok=True)
        print(f"REFUSED reload={exc}")
        return False
    os.replace(scratch, out)
    return True


def _main_computed(args: argparse.Namespace) -> int:
    try:
        table = MotifTable.load(args.table, allow_synthetic=False)
        candidates, cand_gaps = _read_computed(args.computed)
        ledger = Ledger.load(args.sources)
    except (OSError, ValueError) as exc:
        print(f"REFUSED input={exc}")
        return 1
    merged, lines = merge_computed(table, candidates, cand_gaps, ledger, args.root.resolve())
    if merged is None:
        print("\n".join(lines))
        return 1
    if not _write_reloaded(merged, args.out):
        return 1
    print("\n".join(lines))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the merge; return the process exit code."""
    parser = argparse.ArgumentParser(prog="merge_priors", description=__doc__.split("\n")[0])
    parser.add_argument("--table", type=Path, required=True)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--mined", type=Path)
    which.add_argument("--computed", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", type=Path, default=None, help="--computed: the ledger file")
    parser.add_argument("--root", type=Path, default=_ROOT, help="--computed: the repository root")
    args = parser.parse_args(argv)
    if args.computed is not None:
        return _main_computed(args)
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
    if not _write_reloaded(merged, args.out):
        return 1
    for line in lines:
        print(line)
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
