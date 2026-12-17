"""Item 2r: the A2 scanner on ``pd_oa_arcl`` with actives and direction from the relaxed ends.

No argument runs the one measurement once into ``research/cores/v0.7.0/measure-2r/pd_oa_arcl/``;
``--report`` writes ``MEASURE_2r.md``. The scanner, search and settings are slice 21's item 2,
loaded unchanged from ``measure.py``; only the actives and the direction differ.

Not a gate attempt. Exit 0: the run finished and was recorded, whatever it found. Exit 1: it
stopped on a calculator or coordinate error (recorded). Exit 2: refused, or a bad argument.
Exit 4: the input check failed; nothing is written.
"""

import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.types import InternalPrimitive

TOOLS_DIR: Final = Path(__file__).resolve().parent


def _load(name: str) -> ModuleType:
    """Load a slice 21 tool by file path, writing no bytecode."""
    path = TOOLS_DIR / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


measure: Final = _load("measure")
measure_report: Final = _load("measure_report")

RXN: Final = "pd_oa_arcl"
OUT: Final = "research/cores/v0.7.0/measure-2r"
# The only typed values: TJ's three atom pairs, in his order, and the elements they name.
BONDS: Final = (((0, 1), "C1-Cl"), ((0, 12), "Pd-Cl"), ((6, 12), "Pd-C6"))
ELEMENTS: Final = {0: "Cl", 1: "C", 6: "C", 12: "Pd"}
SIGNS: Final = (1.0, -1.0, 1.0)
WHY: Final = (
    "TJ item 2r: actives C1-Cl, Pd-Cl, Pd-C6 and the normalised R->P change of their lengths, "
    "read from r_relaxed.xyz and p_relaxed.xyz; item 2 took the fixture's declared bonds with "
    "equal weights"
)
BEGIN: Final = "<!-- BEGIN GENERATED: measure-2r -->"
END: Final = "<!-- END GENERATED: measure-2r -->"
TITLE: Final = "# Item 2r: A2 on Pd with relaxed actives (not a gate attempt)"


class InputError(ValueError):
    """The end points are not what item 2r names."""


class StageRecorder(measure.Recorder):  # type: ignore[misc, name-defined]
    """Slice 21's recorder, with the wall time and counts of each part."""

    def __init__(self, calculator: Any) -> None:
        """Wrap ``calculator``."""
        super().__init__(calculator)
        self.marks: list[tuple[str, float]] = []

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
        """Evaluate and record, noting the finite-difference runs on the history row."""
        result = super().evaluate(state, forces=forces, hessian=hessian)
        self.history[-1]["fd_gradient_runs"] = result.fd_gradient_runs
        return result

    def new_part(self, part: str) -> None:
        """Start a part and note the time."""
        super().new_part(part)
        self.marks.append((part, time.perf_counter()))

    def stages(self, end: float) -> dict[str, dict[str, Any]]:
        """Return each part's wall time and counts, summed from its history rows."""
        times = [t for _, t in self.marks] + [end]
        stages = {}
        for (part, start), stop in zip(self.marks, times[1:], strict=True):
            rows = [r for r in self.history if r["part"] == part]
            stages[part] = {
                "stage_wall_s": round(stop - start, 3),
                "grad_calls": sum(
                    not r["hessian"] and r["gradient_max_eh_per_ang"] is not None for r in rows
                ),
                "hess_calls": sum(r["hessian"] for r in rows),
                "fd_gradient_runs": sum(r["fd_gradient_runs"] for r in rows),
            }
        return stages


def read_inputs(run: Any) -> tuple[np.ndarray, dict[str, Any]]:
    """Read the fixture, R and P; return R and the actives with their direction.

    Raises ``InputError`` before anything is written.
    """
    try:
        run.load()
        diff, r, p = run.relaxed_diff()
    except ValueError as exc:
        raise InputError(str(exc)) from exc
    for atom, element in ELEMENTS.items():
        if atom >= len(run.symbols) or run.symbols[atom] != element:
            raise InputError(f"atom {atom} is not {element}")

    def lengths(x: np.ndarray) -> np.ndarray:
        positions = x.reshape(-1, 3)
        return np.array([np.linalg.norm(positions[i] - positions[j]) for (i, j), _ in BONDS])

    r_values, p_values = lengths(r), lengths(p)
    raw = p_values - r_values
    if tuple(np.sign(raw)) != SIGNS:
        raise InputError("the R->P changes do not have the signs (+, -, +)")
    actions = {tuple(sorted(b.primitive.atoms)): b.action for b in diff.bonds}
    return r, {
        "actives": [
            {"atoms": list(atoms), "label": label, "relaxed_diff_action": actions.get(atoms)}
            for atoms, label in BONDS
        ],
        "r_active_values": r_values.tolist(),
        "p_active_values": p_values.tolist(),
        "direction_raw": raw.tolist(),
        "direction_unit": (raw / np.linalg.norm(raw)).tolist(),
    }


def settings_record(direction_unit: Sequence[float]) -> dict[str, Any]:
    """Return item 2's settings plus the two that differ."""
    return {
        **measure.settings_record(2),
        "2r": {
            "actives": {
                "value": [list(atoms) for atoms, _ in BONDS],
                "source": "measurement",
                "why": WHY,
            },
            "direction": {"value": list(direction_unit), "source": "measurement", "why": WHY},
        },
    }


def measure_2r(
    run: Any, calculator: StageRecorder, x0: np.ndarray, data: dict[str, Any]
) -> tuple[dict[str, Any], str, str, bool]:
    """Scan along the R->P direction, then slice 21's search and check if it bracketed."""
    actives = [InternalPrimitive(kind="bond", atoms=atoms, weight=1.0) for atoms, _ in BONDS]
    calculator.new_part("scan")
    scanner = measure._build(2, "BracketedBisectionScanner")
    scan = scanner.scan(
        run.objective(calculator, x0),
        x0,
        actives,
        data["direction_unit"],
        trajectory_path=run.directory / "scan.xyz",
        **measure._kwargs(2, "BracketedBisectionScanner.scan"),
    )
    diagnostics = scan.diagnostics
    fields: dict[str, Any] = {
        "scan": {
            "converged": scan.converged,
            "stop_reason": scan.stop_reason,
            "n_records": len(scan.records),
            "bracket": scan.bracket,
            "best_displacement": scan.best_displacement,
            "best_index": scan.best_index,
            "best_energy_eh": scan.best_energy_eh,
            "step_cutoff": scan.step_cutoff,
            "final_step": scan.final_step,
            "initial_step_resolved": diagnostics["initial_step"],
            "direction": scan.direction,
            "q0_active_values": scan.q0_active_values,
            "error": diagnostics.get("error"),
            "bystander_pair": diagnostics.get("bystander_pair"),
            "records": [
                {
                    "step_idx": r.step_idx,
                    "displacement": r.displacement,
                    "energy_eh": r.energy_eh,
                    "phase": r.phase,
                    "outcome": r.outcome,
                    "relax_converged": r.relax_converged,
                    "active_values": r.active_values,
                }
                for r in scan.records
            ],
        }
    }
    if not scan.converged:
        errored = scan.stop_reason in measure._ERRORS
        return fields, scan.stop_reason, f"scan:{scan.stop_reason}", errored
    best = np.array(scan.best_coords)
    run.save_xyz("prfo_start.xyz", best)
    outcome: tuple[dict[str, Any], str, str, bool] = measure._search_and_check(
        run, calculator, best, fields
    )
    return outcome


def _stages(calculator: StageRecorder, fields: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Add each stage's stop reason; the IRC has one per side."""
    stages = calculator.stages(time.perf_counter())
    for part, stage in stages.items():
        if part == "irc":
            sides = (fields.get("irc") or {}).get("sides", {})
            stage["stop_reason"] = {name: side["stop_reason"] for name, side in sides.items()}
        else:
            stage["stop_reason"] = (fields.get(part) or {}).get("stop_reason")
    return stages


def run_2r() -> int:
    """Check the inputs, record, run once and record again."""
    directory = measure.REPO / OUT / RXN
    if (directory / "run.json").exists():
        print(f"MEASURE 2r {RXN} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(2, RXN, directory)
    try:
        x0, data = read_inputs(run)
    except InputError as exc:
        print(measure.scrub(f"MEASURE 2r {RXN} INPUT reason={exc}"))
        return 4
    record: dict[str, Any] = measure._header(
        run, settings_record(data["direction_unit"]), measure.xtb_version_line()
    )
    record |= {
        "item": "2r",
        "command": ["python", f"{measure.TOOLS}/measure_2r.py"],
        "status": "started",
        "inputs": run.inputs,
        **data,
    }
    directory.mkdir(parents=True, exist_ok=True)
    measure._write_json(directory / "run.json", record, mode="x")
    calculator: StageRecorder | None = None

    def finish(fields: dict[str, Any]) -> None:
        record.update(fields)
        record["counts"] = (
            calculator.counts()
            if calculator is not None
            else {"grad_calls": 0, "hess_calls": 0, "fd_gradient_runs": 0}
        )
        record["wall_s"] = round(time.perf_counter() - started, 3)
        history = calculator.history if calculator is not None else []
        rows = ",\n".join(json.dumps(measure._jsonable(row), sort_keys=True) for row in history)
        (directory / "history.json").write_text(
            f'{{"evaluations": [\n{rows}\n]}}\n', encoding="utf-8"
        )
        measure._write_json(directory / "run.json", record)

    try:
        calculator = StageRecorder(measure.make_calculator())
        fields, stop, outcome, errored = measure_2r(run, calculator, x0, data)
    except (CalculatorError, CoordinateError) as exc:
        kind = "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"
        fields, stop, outcome, errored = {"error": str(exc)}, kind, kind, True
    except BaseException as exc:
        # Not a result: the record stays "started" and still counts as the attempt.
        finish({"exit": 1, "stop_reason": f"driver_error:{type(exc).__name__}", "error": str(exc)})
        raise
    assert calculator is not None
    code = int(errored)
    finish(
        {
            **fields,
            "stages": _stages(calculator, fields),
            "status": "finished",
            "exit": code,
            "stop_reason": stop,
            "outcome": outcome,
        }
    )
    print(measure._line(record), flush=True)
    return code


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether the run is finished."""
    path = repo / OUT / RXN / "run.json"
    record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    done = record.get("status") == "finished"
    lines = [BEGIN, "```text"]
    if done:
        lines.append(measure._line(record))
        for key in sorted(set(record) - measure_report._COMMON):
            lines.extend(f"  {row}" for row in measure_report._fields(key, record[key]))
    else:
        lines.append("MEASURE 2r missing")
    lines.extend(["```", END])
    return "\n".join(lines), done


def render(text: str, block: str) -> str:
    """Return ``text`` with its generated block replaced by ``block``."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    if not begin or not end:
        raise ValueError("MEASURE_2r.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_2r.md``; print the block; exit 0 iff the run is finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_2r.md"
    if path.is_file():
        text = path.read_text(encoding="utf-8")
    else:
        text = f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the measurement, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        return run_2r()
    if arguments == ["--report"]:
        return report()
    print("usage: measure_2r.py [--report]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
