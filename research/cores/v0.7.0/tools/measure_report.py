"""Write the generated block of ``MEASURE.md`` from the measurement run records (slice 21).

Reads every ``research/cores/v0.7.0/measure/<item dir>/<rxn>/run.json`` and rewrites only what
lies between the two markers; the reading outside them is kept byte for byte. Exit 0 iff all 11
pairs are present and finished, else 1. Nothing is computed here but the totals.
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

REPO: Final = Path(__file__).resolve().parents[4]
MEASURE: Final = "research/cores/v0.7.0/measure"
BEGIN: Final = "<!-- BEGIN GENERATED: measure -->"
END: Final = "<!-- END GENERATED: measure -->"
PAIRS: Final = (
    ("1-prfo-guess", 1, "pd_oa_arcl"),
    ("1-prfo-guess", 1, "rh_52_re"),
    ("2-a2-prfo", 2, "pd_oa_arcl"),
    ("2-a2-prfo", 2, "ni_oa_arcl"),
    ("2-a2-prfo", 2, "rh_52_re"),
    ("3-probe", 3, "rh_52_re"),
    ("4-pt-frozen", 4, "pt_oa_sih"),
    ("5-band-iter", 5, "ni_oa_arcl"),
    ("5-band-iter", 5, "ru_22_form"),
    ("6-lanczos", 6, "pd_oa_arcl"),
    ("7-ru-nh", 7, "ru_22_form"),
)
# Fields every record has: on the MEASURE line, or the record of how the run was made.
_COMMON: Final = frozenset(
    "item rxn command inputs settings xtb_version eta_tsopt_version status exit stop_reason "
    "outcome counts wall_s".split()
)
# A longer list is shown as its length and last entry; the full list is in run.json.
_SHOWN: Final = 8


def _value(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.6g}"
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, list):
        return "[" + ",".join(_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(f"{k}:{_value(v)}" for k, v in sorted(value.items())) + "}"
    return json.dumps(value)


def _fields(prefix: str, value: Any) -> list[str]:
    """Flatten one result field into ``key=value`` rows."""
    if isinstance(value, dict):
        return [row for k, v in sorted(value.items()) for row in _fields(f"{prefix}.{k}", v)]
    if isinstance(value, list) and len(value) > _SHOWN:
        last = value[-1]
        tail = "" if isinstance(last, dict) else f" {prefix}.last={_value(last)}"
        return [f"{prefix}.n={len(value)}{tail}"]
    return [f"{prefix}={_value(value)}"]


def _record(repo: Path, directory: str, rxn: str) -> dict[str, Any] | None:
    path = repo / MEASURE / directory / rxn / "run.json"
    if not path.is_file():
        return None
    record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return record if record.get("status") == "finished" else None


def generate(repo: Path) -> tuple[str, int]:
    """Return the generated block, markers included, and the number of finished pairs."""
    lines = [BEGIN, "```text"]
    totals = {"grad_calls": 0, "hess_calls": 0, "fd_gradient_runs": 0}
    wall = 0.0
    missing = []
    for directory, item, rxn in PAIRS:
        record = _record(repo, directory, rxn)
        if record is None:
            missing.append(f"MEASURE missing {item} {rxn}")
            continue
        counts = record["counts"]
        for key in totals:
            totals[key] += counts[key]
        wall += record["wall_s"]
        lines.append(
            f"MEASURE {item} {rxn} exit={record['exit']} stop={record['stop_reason']} "
            f"outcome={record['outcome']} grad={counts['grad_calls']} "
            f"hess={counts['hess_calls']} fd_grad={counts['fd_gradient_runs']} "
            f"wall_s={record['wall_s']}"
        )
        for key in sorted(set(record) - _COMMON):
            lines.extend(f"  {row}" for row in _fields(key, record[key]))
    done = len(PAIRS) - len(missing)
    lines.append(
        f"MEASURE totals grad_calls={totals['grad_calls']} hess_calls={totals['hess_calls']} "
        f"fd_gradient_runs={totals['fd_gradient_runs']} wall_s={wall:.3f} "
        f"pairs={done}/{len(PAIRS)}"
    )
    lines.extend(missing)
    lines.extend(["```", END])
    return "\n".join(lines), done


def render(text: str, block: str) -> str:
    """Return ``text`` with its generated block replaced by ``block``."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    if not begin or not end:
        raise ValueError("MEASURE.md has no generated block")
    return head + block + tail


def main(argv: Sequence[str] | None = None) -> int:
    """Write ``MEASURE.md``; print the block; exit 0 iff every pair is finished."""
    if sys.argv[1:] if argv is None else argv:
        print("measure_report takes no arguments", file=sys.stderr)
        return 2
    block, done = generate(REPO)
    path = REPO / MEASURE / "MEASURE.md"
    if path.is_file():
        text = path.read_text(encoding="utf-8")
    else:
        text = f"# Phase G measurements (not a gate attempt)\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done == len(PAIRS) else 1


if __name__ == "__main__":
    sys.exit(main())
