"""Merge one family's metal cores into the shipped core table (release-0.7.0 slice 12, item 6).

``--family <pd|ni|ptir|rh|ru> [--table PATH]`` takes each type of the family in ``TYPES`` order:

- an H run whose ``verdict.json`` is PASS: ``tools/check_cores.py derive`` (a subprocess) turns its
  ``template.json`` and its route directory into the entry, which is added or replaces the id's
  entry or gap;
- any other H run: the gap ``{template_id, reason: "v0.7.0 GFN2 run: <RUN reason>"}`` (a PASS whose
  derive fails adds that failure to the reason).

The table is loaded and dumped through ``CoreTable`` (byte-deterministic). Another family's
templates and gaps, and the gaps of cores no type of the family names, are not touched. No value
is typed here. An H run that does not exist stops the tool before the table is written (exit 2).
"""

import argparse
import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

from eta_tsopt.library.cores import CoreTable, CoreTemplate3D

HERE: Final = Path(__file__).resolve()
REPO: Final = HERE.parents[4]
RUNS: Final = Path("research/cores/v0.7.0/runs2")
TABLE: Final = Path("src/eta_tsopt/library/data/conserved_cores.json")
Deriver = Callable[[Path, str], tuple[int, str]]


def _sibling(name: str) -> dict[str, Any]:
    """Return the namespace of a tool next to this one, loaded without writing bytecode."""
    path = HERE.with_name(f"{name}.py")
    namespace: dict[str, Any] = {"__name__": name, "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def run_derive(template: Path, run: str) -> tuple[int, str]:
    """Run ``check_cores.py derive`` from the repository root; return its exit and stdout."""
    done = subprocess.run(
        [
            sys.executable,
            "-I",
            "tools/check_cores.py",
            "derive",
            "--template",
            str(template),
            "--run",
            run,
        ],
        capture_output=True,
        text=True,
        cwd=REPO,
        check=False,
    )
    return done.returncode, done.stdout


def build(
    family: str, table_path: Path, runs: Path = RUNS, deriver: Deriver = run_derive
) -> list[str]:
    """Merge the family's cores into the table at ``table_path``; return the report lines.

    Raises:
        FileNotFoundError: A type of the family has no H run (nothing is written).
        ValueError: ``family`` has no type, or a PASS run has no ``template.json``.
    """
    types = [t for t in _sibling("make_core_template")["TYPES"] if t[0] == family]
    if not types:
        raise ValueError(f"no type in family {family!r}")
    table = CoreTable.load(table_path)
    templates = {t.template_id: t for t in table.templates}
    gaps = {g["template_id"]: g["reason"] for g in table.gaps}
    lines: list[str] = []
    for _, rxn, template_id, _ in types:
        directory = REPO / runs / rxn / "H"
        verdict = json.loads((directory / "verdict.json").read_text(encoding="utf-8"))
        reason = f"v0.7.0 GFN2 run: {verdict['reason']}"
        if verdict["verdict"] == "PASS":
            spec = directory / "template.json"
            if not spec.is_file():
                raise ValueError(f"{rxn}: PASS run without template.json")
            command = json.loads((directory / "run.json").read_text(encoding="utf-8"))[
                "route_command"
            ]
            out = command[command.index("--out") + 1]
            code, text = deriver(spec, out)
            if code == 0:
                templates[template_id] = CoreTemplate3D.model_validate(json.loads(text))
                gaps.pop(template_id, None)
                lines.append(f"BUILD {template_id} rxn={rxn} core")
                continue
            reason = f"{reason}; {text.strip()}"
        gaps[template_id] = reason
        templates.pop(template_id, None)
        lines.append(f"BUILD {template_id} rxn={rxn} gap reason={reason}")
    entries = [{"template_id": k, "reason": v} for k, v in gaps.items()]
    CoreTable(templates.values(), entries).dump(table_path)
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    """Build the family's part of the table."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--family", required=True, choices=("pd", "ni", "ptir", "rh", "ru"))
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args(argv)
    try:
        lines = build(args.family, args.table)
    except (FileNotFoundError, ValueError) as exc:
        print(f"build_core_table: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
