"""Write or check the ``source`` records of the library tables from the source ledger (R15).

Run it as ``python -I tools/backfill_sources.py --motifs <json> --cores <json> --sources <json>
[--check] [--root <dir>]``. ``--root`` is the repository root, where a ``computed`` core record's
inputs and snapshot sit; it defaults to the root above this file.

A motif-table comparison is an item, like an entry: it gets a ``SOURCES item=comparison:<key>``
line in ``--check``, its ``source`` records are derived and rewritten in write mode, and it counts
toward ``taken`` as ``validate`` counts it (entries, comparisons and cores).

**Write mode** replaces every item's ``source`` records with what ``derive_source_records`` gives
from the ledger and the item's own records, appended after all other records, and sets the ledger's
``taken`` figures to the number of items that carry each DOI. It changes nothing else: before it
writes, the new files minus their ``source`` records and ``taken`` figures must equal the old
ones, and the old files must be exactly what the loaders write back. Any other change is a refusal
(exit 1, nothing written). Running it again on its own output changes no byte.

**--check** writes nothing. It prints ``SOURCES item=<id> ok|FAIL:<why>`` per item, one
``SOURCES ledger=<doi> ok|FAIL:<why>`` per ledger row, then ``SOURCES items=<n> failures=<f>``. The
exit code is 0 only with no failure, 1 on a failure or a table that does not load, 2 on a bad
argument.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from eta_tsopt.library.cores import CoreTable, CoreTemplate3D
from eta_tsopt.library.schema import MotifEntry, MotifTable
from eta_tsopt.library.sources import (
    Ledger,
    cap_faults,
    derive_source_records,
    item_id,
    source_counts,
)

_ROOT = Path(__file__).resolve().parents[1]


class _Refusal(Exception):
    """A write that would change more than the ``source`` records and ``taken``."""


def _without_source(text: str, *rows_keys: str) -> dict[str, Any]:
    """Parse a table file and drop every ``source`` record, for the no-other-change proof."""
    obj = json.loads(text)
    for rows_key in rows_keys:
        for row in obj.get(rows_key, []):
            row["provenance"] = [
                r for r in row["provenance"] if json.loads(r)["scheme"] != "source"
            ]
    return dict(obj)


def _with_source(item: MotifEntry | CoreTemplate3D, records: Sequence[str]) -> Any:
    """Return the item with its ``source`` records replaced, appended after the others."""
    kept = [
        r for r, p in zip(item.provenance, item.records(), strict=True) if p["scheme"] != "source"
    ]
    return type(item).model_validate({**item.model_dump(), "provenance": [*kept, *records]})


def _plan(
    motifs_path: Path, cores_path: Path, sources_path: Path, root: Path
) -> tuple[str, str, str]:
    """Return the new text of the three files, or raise ``_Refusal``."""
    old = {p: p.read_bytes().decode("utf-8") for p in (motifs_path, cores_path, sources_path)}
    motifs = MotifTable.load(motifs_path)
    cores = CoreTable.load(cores_path)
    ledger = Ledger.load(sources_path)
    for path, text in (
        (motifs_path, motifs.to_json()),
        (cores_path, cores.to_json()),
        (sources_path, ledger.to_json()),
    ):
        if old[path] != text:
            raise _Refusal(f"{path.name} is not byte-identical to what the loader writes back")
    entries = [
        _with_source(e, derive_source_records(e, ledger, repo_root=root)) for e in motifs.entries
    ]
    templates = [
        _with_source(t, derive_source_records(t, ledger, repo_root=root)) for t in cores.templates
    ]
    comparisons = [
        _with_source(c, derive_source_records(c, ledger, repo_root=root))
        for c in motifs.comparisons
    ]
    new_motifs = MotifTable(entries, motifs.gaps, comparisons=comparisons)
    new_cores = CoreTable(templates, cores.gaps)
    new_ledger = ledger.with_taken(source_counts([*entries, *comparisons, *templates]))
    texts = (new_motifs.to_json(), new_cores.to_json(), new_ledger.to_json())
    if _without_source(texts[0], "entries", "comparisons") != _without_source(
        old[motifs_path], "entries", "comparisons"
    ):
        raise _Refusal("the motif table would change beyond its source records")
    if _without_source(texts[1], "templates") != _without_source(old[cores_path], "templates"):
        raise _Refusal("the core table would change beyond its source records")
    before, after = json.loads(old[sources_path]), json.loads(texts[2])
    for obj in (before, after):
        for row in obj["sources"]:
            row.pop("taken")
    if before != after:
        raise _Refusal("the ledger would change beyond its taken figures")
    return texts


def _write(args: argparse.Namespace) -> int:
    paths = (Path(args.motifs), Path(args.cores), Path(args.sources))
    try:
        texts = _plan(*paths, Path(args.root))
    except _Refusal as exc:
        print(f"SOURCES refused: {exc}")
        return 1
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for path, text in zip(paths, texts, strict=True):
        path.write_bytes(text.encode("utf-8"))
    print(f"SOURCES written files={len(paths)}")
    return 0


def _item_verdict(item: MotifEntry | CoreTemplate3D, ledger: Ledger, root: Path) -> str:
    try:
        derived = derive_source_records(item, ledger, repo_root=root)
    except (ValueError, OSError) as exc:
        return f"FAIL:{' '.join(str(exc).split())}"
    records = [(r, p) for r, p in zip(item.provenance, item.records(), strict=True)]
    actual = [r for r, p in records if p["scheme"] == "source"]
    if actual != derived:
        return f"FAIL:source records {len(actual)} differ from the {len(derived)} derived"
    if actual and any(p["scheme"] == "source" for _, p in records[: len(records) - len(actual)]):
        return "FAIL:a source record is not after the other records"
    return "ok"


def _check(args: argparse.Namespace) -> int:
    root = Path(args.root)
    try:
        motifs = MotifTable.load(args.motifs)
        cores = CoreTable.load(args.cores)
        ledger = Ledger.load(args.sources)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    items: list[MotifEntry | CoreTemplate3D] = [
        *motifs.entries,
        *motifs.comparisons,
        *cores.templates,
    ]
    compared = {id(c) for c in motifs.comparisons}
    failures = 0
    for item in items:
        verdict = _item_verdict(item, ledger, root)
        failures += verdict != "ok"
        name = f"comparison:{item_id(item)}" if id(item) in compared else item_id(item)
        print(f"SOURCES item={name} {verdict}")
    counts = source_counts(items)
    for row in ledger.rows:
        faults = cap_faults(row)
        if counts.get(row.doi, 0) != row.taken:
            faults.insert(0, f"taken={row.taken} but {counts.get(row.doi, 0)} items carry it")
        failures += bool(faults)
        print(f"SOURCES ledger={row.doi} {'FAIL:' + '; '.join(faults) if faults else 'ok'}")
    print(f"SOURCES items={len(items)} failures={failures}")
    return 0 if failures == 0 else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="backfill_sources.py", description=__doc__)
    parser.add_argument("--motifs", required=True, help="motif table file")
    parser.add_argument("--cores", required=True, help="core table file")
    parser.add_argument("--sources", required=True, help="source ledger file")
    parser.add_argument("--root", default=str(_ROOT), help="repository root (default: above here)")
    parser.add_argument("--check", action="store_true", help="write nothing; verify")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the tool and return its exit code."""
    try:
        args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    return _check(args) if args.check else _write(args)


if __name__ == "__main__":
    sys.exit(main())
