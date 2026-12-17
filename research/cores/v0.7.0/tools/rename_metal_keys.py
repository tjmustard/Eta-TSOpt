"""Re-key the shipped Pd motif keys to their ``@Pd`` metal-context form (release-0.7.0 slice 07).

``--table T`` renames the keys of ``RENAMES`` in the entries and gaps of ``T`` and rewrites it
with ``MotifTable.to_json``. Values, provenance and ``approved`` are untouched. ``--check`` writes
nothing and exits 0 iff ``T`` is already renamed. A relative ``T`` is relative to the
repository root.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from eta_tsopt.library.schema import MotifEntry, MotifTable

REPO: Final = Path(__file__).resolve().parents[4]

RENAMES: Final = {
    key: f"{key}@Pd"
    for key in (
        "C_sp2_cn3--breaking:ring3--Cl_term_cn1",
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2",
        "Cl_term_cn1--forming:ring3--Pd_sd_cn2",
        "C_sp3_cn4--breaking:ring3--Cl_term_cn1",
    )
}


def load(path: Path) -> tuple[MotifTable, bool]:
    """Load a table with its own loader; the flag says it needed the synthetic load."""
    try:
        return MotifTable.load(path), False
    except ValueError:
        return MotifTable.load(path, allow_synthetic=True), True


def renamed(table: MotifTable, *, allow_synthetic: bool) -> MotifTable:
    """Return the table with ``RENAMES`` applied.

    Raises:
        ValueError: If a target key already exists beside its source or among the targets.
    """
    present = {e.motif_key for e in table.entries} | {g["key"] for g in table.gaps}
    clashes = sorted(new for old, new in RENAMES.items() if old in present and new in present)
    if clashes:
        raise ValueError(f"target key already exists: {', '.join(clashes)}")
    entries = [
        MotifEntry.model_validate(
            {**e.model_dump(), "motif_key": RENAMES.get(e.motif_key, e.motif_key)}
        )
        for e in table.entries
    ]
    gaps = [{**g, "key": RENAMES.get(g["key"], g["key"])} for g in table.gaps]
    return MotifTable(entries, gaps, allow_synthetic=allow_synthetic)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the tool; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", required=True, help="motif table, relative to the repository")
    parser.add_argument("--check", action="store_true", help="exit 0 iff already renamed")
    args = parser.parse_args(argv)
    path = REPO / args.table
    try:
        table, synthetic = load(path)
        if args.check:
            keys = {e.motif_key for e in table.entries} | {g["key"] for g in table.gaps}
            left = sorted(keys & set(RENAMES))
            for key in left:
                print(f"NOT RENAMED {key}")
            return 1 if left else 0
        # The file must be the table's own serialisation, or writing it would change more
        # than the keys.
        if path.read_bytes() != table.to_json().encode("utf-8"):
            raise ValueError("the file is not in the table's canonical form")
        renamed(table, allow_synthetic=synthetic).dump(path)
    except (OSError, ValueError) as exc:
        print(f"REFUSED {args.table}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
