"""Write ``GATE.md`` from the five Phase G run directories (release-0.7.0 §5.12, slice 10).

``[--attempt {1,2}] [--require-pass]``: one ``GATE`` line per family in the gate table's order
(``GATE missing`` for a run with no ``run.json`` and ``verdict.json``), Ni's ``SPIN`` lines and
the totals. Exit 0 when all five runs are recorded; with ``--require-pass``, only when all five
pass; else 1.

Attempt 1 (default) reads ``<rxn>/H`` and writes ``GATE.md`` (slice 10). Attempt 2 (slice 33, TJ's
waiver) reads ``runs/<rxn>/H`` and writes ``GATE2.md``; each line also carries ``expected`` (the
relaxed run diff of ``band.json`` against the fixture's ``expected_run_diff``) and ``item``.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
FIXTURES: Path = Path(__file__).resolve().parents[4] / "tests/data/metal"
"""The gate fixtures ``--attempt 2`` reads ``expected_run_diff`` from (a test may move it)."""
GATE_RUNS: Final = (
    ("pd", "pd_oa_arcl"),
    ("ni", "ni_oa_arcl"),
    ("ptir", "pt_oa_sih"),
    ("rh", "rh_52_re"),
    ("ru", "ru_22_form"),
)
# The ``RUN`` line's order (``run_metal.py``); ``verdict.json`` itself is written key-sorted.
FIELDS: Final = (
    "verdict",
    "reason",
    "band_converged",
    "band_grad",
    "relax_grad",
    "band_wall_s",
    "route_exit",
    "route_grad",
    "route_hess",
    "route_wall_s",
    "tiers",
    "run_diff",
)
HEADER: Final = (
    "# GATE totals: grad_calls = relax_grad + band_grad + route_grad summed over the runs present "
    "(None adds 0); hess_calls = route_hess; spin single points take no gradients and are not "
    "counted."
)
GATE2_RUNS: Final = (
    ("pd", "pd_oa_arcl"),
    ("ni", "ni_oa_arcl"),
    ("ptir", "pt_oa_arh"),
    ("rh", "rh_52_re"),
    ("ru", "ru_ins_ch3"),
)
GATE2_HEADER: Final = (
    "# GATE2 attempt 2 (TJ waiver qitem-20261209080524-2d33ea3784245cea): an item passes iff "
    "verdict=PASS and expected is match or n/a; grad_calls = relax_grad + band_grad + route_grad "
    "summed over the runs present (None adds 0); hess_calls = route_hess; spin single points take "
    "no gradients and are not counted."
)


def _read_json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def expected(run_dir: Path, rxn: str) -> str:
    """Return ``match``, ``DIFF`` or ``n/a``: the relaxed run diff against the declared one."""
    declared = _read_json(FIXTURES / rxn / "H" / "fixture.json").get("expected_run_diff")
    if declared is None:
        return "n/a"
    want = {(tuple(sorted(pair)), action) for action, pairs in declared.items() for pair in pairs}
    path = run_dir / "band" / "band.json"
    run_diff = _read_json(path).get("run_diff") if path.is_file() else None
    if not run_diff:
        return "DIFF"
    got = {(tuple(sorted(b["atoms"])), b["action"]) for b in run_diff.get("bonds", [])}
    return "match" if got == want else "DIFF"


def report(root: Path, attempt: int = 1) -> tuple[str, int, int]:
    """Return the text of ``GATE.md`` (``GATE2.md``), the runs recorded and the items passed."""
    second = attempt == 2
    lines = [GATE2_HEADER if second else HEADER]
    spin: list[str] = []
    verdicts: list[dict[str, Any]] = []
    passed = 0
    for family, rxn in GATE2_RUNS if second else GATE_RUNS:
        run_dir = (root / "runs" if second else root) / rxn / "H"
        if not ((run_dir / "run.json").is_file() and (run_dir / "verdict.json").is_file()):
            lines.append(f"GATE missing {family}")
            continue
        verdict = _read_json(run_dir / "verdict.json")
        verdicts.append(verdict)
        fields = " ".join(f"{key}={verdict[key]}" for key in FIELDS)
        if second:
            match = expected(run_dir, rxn)
            item = verdict["verdict"] == "PASS" and match in ("match", "n/a")
            passed += item
            fields += f" expected={match} item={'PASS' if item else 'FAIL'}"
        else:
            passed += verdict["verdict"] == "PASS"
        lines.append(f"GATE {family} rxn={rxn} {fields}")
        if family == "ni" and (run_dir / "spin.json").is_file():
            spin += [
                f"SPIN {p['file']} e1={p['e1_eh']:.8f} e3={p['e3_eh']:.8f} lower={p['lower']}"
                for p in _read_json(run_dir / "spin.json")["points"]
            ]

    def total(*keys: str) -> Any:
        return sum(v[key] or 0 for v in verdicts for key in keys)

    lines += spin
    lines.append(
        f"GATE totals wall_s={total('band_wall_s', 'route_wall_s'):.3f} "
        f"grad_calls={total('relax_grad', 'band_grad', 'route_grad')} "
        f"hess_calls={total('route_hess')} passed={passed}/{len(GATE_RUNS)}"
    )
    return "\n".join(lines) + "\n", len(verdicts), passed


def main(argv: Sequence[str] | None = None) -> int:
    """Write and print ``GATE.md``; return the exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--attempt", type=int, choices=(1, 2), default=1)
    parser.add_argument("--require-pass", action="store_true")
    args = parser.parse_args(argv)
    text, recorded, passed = report(ROOT, args.attempt)
    (ROOT / ("GATE2.md" if args.attempt == 2 else "GATE.md")).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if (passed if args.require_pass else recorded) == len(GATE_RUNS) else 1


if __name__ == "__main__":
    sys.exit(main())
