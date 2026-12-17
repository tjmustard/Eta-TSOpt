"""Two one-attempt measurements of R14 (release-0.7.0 slice 24); neither is a gate attempt.

``--item rc`` relaxes both ends of the Ru gate item with C7 as CHCH3 at GFN2, as the gate relaxes
them, and judges the advisor's rule. ``--item 4u`` reruns slice 21's item 4 (Pt Si-H) at UMA
``uma-s-1p2p1`` (omol) on the GPU. ``--report`` writes ``MEASURE_R14.md``. Slice 21's tools are
loaded unchanged from ``measure.py``; only the ends (rc) and the calculator (4u) differ.

Exit 0: the run finished and was recorded, whatever it found. Exit 1: it stopped on a calculator
or coordinate error (recorded). Exit 2: refused, or a bad argument. Exit 4: the input check failed,
or the UMA calculator could not be constructed; nothing is written.
"""

import hashlib
import importlib.metadata
import inspect
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

from eta_tsopt.calculators import uma_runtime
from eta_tsopt.calculators.uma_runtime import UMARuntimeCalculator
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import covalent_graph, diff_reactant_product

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

OUT: Final = "research/cores/v0.7.0/measure-r14"
C7ME: Final = f"{OUT}/ru-c7me/fixture"
RC_DIR: Final = f"{OUT}/ru-c7me/relax"
U4_DIR: Final = f"{OUT}/4u-pt-uma/pt_oa_sih"
RC_RXN: Final = "ru_22_form_c7me"
U4_RXN: Final = "pt_oa_sih"
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r14 -->"
END: Final = "<!-- END GENERATED: measure-r14 -->"
TITLE: Final = "# R14 checks: Ru C7 methyl relax and Pt item 4 at UMA (not gate attempts)"
# Atoms of the 51-atom ends, 0-based, as the slice names them.
ELEMENTS: Final = {0: "C", 6: "Ru", 7: "C", 8: "C", 29: "N", 40: "H"}
N29, H40 = 29, 40
DISTANCES: Final = {
    "n29_h40": (29, 40),
    "c7_h40": (7, 40),
    "ru6_h40": (6, 40),
    "c0_c7": (0, 7),
    "ru6_c0": (6, 0),
    "ru6_c1": (6, 1),
    "c7_c8": (7, 8),
}
UMA_MODEL: Final = "uma-s-1p2p1"
UMA_TASK: Final = "omol"
UMA_DEVICE: Final = "cuda"
WHY_4U: Final = (
    "TJ, 'A: UMA test first (Rec)' (advisor row qitem-20261209163548-f46381e3): item 4 at UMA "
    "uma-s-1p2p1 (omol) in place of GFN2; every other setting is item 4's"
)
WHY_DEVICE: Final = "the level would run on the GPU in a gate; R14 part 1 section 1"

# The Ru relax check's settings: every value is the package default, as band_guess.py passes.
measure.SETTINGS["rc"] = {
    **measure._COMMON,
    "GeodesicInternals": measure._INTERNALS,
    "GeodesicMinimizer": measure._minimizer(),
}


class InputError(ValueError):
    """The inputs are not what the item names."""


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


# ---------------------------------------------------------------------------------------------
# Item rc: the Ru relax check.
# ---------------------------------------------------------------------------------------------


def read_inputs_rc(run: Any) -> tuple[np.ndarray, np.ndarray]:
    """Read and check the two substituted starting ends; return their coordinates.

    Raises ``InputError`` before anything is written.
    """
    base = f"{C7ME}/"
    try:
        fixture = json.loads(run.text(f"{base}fixture.json"))
        symbols, r = run.xyz(f"{base}r_run.xyz")
        run.symbols = symbols
        _, p = run.xyz(f"{base}p_run.xyz")
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    if len(symbols) != 51:
        raise InputError(f"{len(symbols)} atoms, not 51")
    for atom, element in ELEMENTS.items():
        if symbols[atom] != element:
            raise InputError(f"atom {atom} is not {element}")
    for name, x in (("r_run", r), ("p_run", p)):
        if (N29, H40) not in covalent_graph(symbols, x):
            raise InputError(f"N29-H40 is not bonded in {name}")
        recorded = fixture["outputs"].get(f"{name}.xyz")
        if run.inputs[f"{base}{name}.xyz"] != recorded:
            raise InputError(f"{name}.xyz differs from fixture.json's sha256")
    run.meta = {"charge": fixture["charge"], "multiplicity": fixture["multiplicity"]}
    return r, p


def _distance(x: np.ndarray, i: int, j: int) -> float:
    positions = x.reshape(-1, 3)
    return float(np.linalg.norm(positions[i] - positions[j]))


def _geometry(symbols: Sequence[str], x: np.ndarray) -> dict[str, Any]:
    """Return the named distances and the nearest heavy atom of H40."""
    heavy = [(_distance(x, H40, i), i) for i, s in enumerate(symbols) if s != "H"]
    nearest, atom = min(heavy)
    return {
        **{name: _distance(x, i, j) for name, (i, j) in DISTANCES.items()},
        "h40_nearest_heavy": {"atom": atom, "element": symbols[atom], "ang": nearest},
    }


def _diff_record(symbols: Sequence[str], r: np.ndarray, p: np.ndarray) -> dict[str, Any]:
    diff = diff_reactant_product(symbols, r, p)
    return {
        "bonds": [
            {"atoms": sorted(b.primitive.atoms), "action": b.action, "key": b.key}
            for b in diff.bonds
        ],
        "keys": sorted(q.key for q in diff.bonds + diff.angles + diff.dihedrals),
    }


def verdict_rc(symbols: Sequence[str], r: np.ndarray, p: np.ndarray) -> tuple[dict[str, Any], str]:
    """Return the checks and the verdict of the advisor's rule on the relaxed ends."""
    n29_r = (N29, H40) in covalent_graph(symbols, r)
    n29_p = (N29, H40) in covalent_graph(symbols, p)
    bonds = {
        (tuple(sorted(b.primitive.atoms)), b.action)
        for b in diff_reactant_product(symbols, r, p).bonds
    }
    exact = bonds == {((0, 7), "forming"), ((0, 6), "breaking")}
    failing = [
        name
        for name, ok in (("proton_moved_r", n29_r), ("proton_moved_p", n29_p), ("diff", exact))
        if not ok
    ]
    checks = {"n29_h40_r": n29_r, "n29_h40_p": n29_p, "diff_exact": exact}
    return checks, "PASS" if not failing else "FAIL:" + "+".join(failing)


def measure_rc(
    run: Any, calculator: StageRecorder, r: np.ndarray, p: np.ndarray
) -> tuple[dict[str, Any], str, str, bool]:
    """Relax both ends as the gate does (``band_guess.run_band``) and judge the rule."""
    symbols = run.symbols
    starts = {"r": r, "p": p}
    relaxed: dict[str, np.ndarray] = {}
    records: dict[str, Any] = {}
    stops: list[str] = []
    fields: dict[str, Any] = {"relax": records}
    for name, start in starts.items():
        calculator.new_part(f"relax_{name}")
        result = run.minimizer("GeodesicMinimizer", run.internals()).minimize(
            run.objective(calculator, start), start
        )
        x = np.array(result.x)
        relaxed[name] = x
        run.save_xyz(f"{name}_relaxed.xyz", x, f"{name}_relaxed")
        record = measure._relax_record(result)
        stops.append(record["stop_reason"])
        records[name] = {
            **record,
            "start": _geometry(symbols, start),
            "relaxed": _geometry(symbols, x),
            "graph_changes": run.graph_changes(x, start),
        }
        if record["stop_reason"] in measure._ERRORS:
            stop = f"{stops[0]}/{stops[1]}" if len(stops) == 2 else f"{stops[0]}/not_run"
            return fields, stop, record["stop_reason"], True
    fields["relaxed_diff"] = _diff_record(symbols, relaxed["r"], relaxed["p"])
    fields["checks"], verdict = verdict_rc(symbols, relaxed["r"], relaxed["p"])
    fields["verdict"] = verdict
    return fields, "/".join(stops), verdict, False


# ---------------------------------------------------------------------------------------------
# Item 4u: slice 21's item 4 at UMA.
# ---------------------------------------------------------------------------------------------


def settings_4u() -> dict[str, Any]:
    """Return item 4's settings with the calculator entry replaced, plus the ``4u`` block."""
    parameters = inspect.signature(uma_runtime.UMARuntimeCalculator).parameters
    chosen = {
        "model_name": (UMA_MODEL, None),
        "task_name": (UMA_TASK, None),
        "device": (UMA_DEVICE, WHY_DEVICE),
        "checkpoint": (None, "fairchem's Hugging Face cache, read with local_files_only=True"),
    }
    rows: dict[str, Any] = {}
    for key, (value, why) in chosen.items():
        default = parameters[key].default
        source = "default" if value == default else "measurement"
        rows[key] = {"value": value, "source": source, "why": why}
    rows["_INFERENCE_SETTINGS"] = {
        "value": uma_runtime._INFERENCE_SETTINGS,
        "source": "default",
        "why": "module constant",
    }
    rows["_FD_STEP_BOHR"] = {
        "value": uma_runtime._FD_STEP_BOHR,
        "source": "default",
        "why": "module constant; unused, item 4 takes no Hessian",
    }
    record = {
        ("UMARuntimeCalculator" if name == "XTBCliCalculator" else name): (
            rows if name == "XTBCliCalculator" else entry
        )
        for name, entry in measure.settings_record(4).items()
    }
    record["4u"] = {
        "calculator": {"value": "UMARuntimeCalculator", "source": "measurement", "why": WHY_4U}
    }
    return record


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checkpoint_sha256() -> str:
    """Return the sha256 of the checkpoint file the adapter resolves (its path is not recorded)."""
    weights = uma_runtime._resolve(UMA_MODEL, None)[0]
    return _sha256_file(Path(weights))


def calculator_record(calculator: Any) -> dict[str, Any]:
    """Return what the UMA run records about its calculator; no path."""
    return {
        "model_name": calculator.model_name,
        "task_name": calculator.task_name,
        "device": str(calculator.device),
        "checkpoint_sha256": checkpoint_sha256(),
        "inference_settings": uma_runtime._INFERENCE_SETTINGS,
        "fairchem_core_version": importlib.metadata.version("fairchem-core"),
        "torch_version": importlib.metadata.version("torch"),
    }


def read_inputs_4u(run: Any) -> None:
    """Check item 4's inputs; raise ``InputError`` before anything is written."""
    try:
        run.load()
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    if len(run.symbols) != 24:
        raise InputError(f"{len(run.symbols)} atoms, not 24")
    pair = run.meta.get("eta2_atoms") or []
    if sorted(run.symbols[i] for i in pair) != ["H", "Si"]:
        raise InputError("fixture.json eta2_atoms do not name an Si and an H")


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _stages(calculator: StageRecorder) -> dict[str, dict[str, Any]]:
    return calculator.stages(time.perf_counter())


def _run(
    run: Any,
    record: dict[str, Any],
    started: float,
    make: Any,
    body: Any,
    stage_stops: bool,
) -> int:
    """Write ``run.json`` first, run ``body`` once, record every outcome."""
    run.directory.mkdir(parents=True, exist_ok=True)
    measure._write_json(run.directory / "run.json", record, mode="x")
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
        (run.directory / "history.json").write_text(
            f'{{"evaluations": [\n{rows}\n]}}\n', encoding="utf-8"
        )
        measure._write_json(run.directory / "run.json", record)

    try:
        calculator = StageRecorder(make())
        fields, stop, outcome, errored = body(calculator)
    except (CalculatorError, CoordinateError) as exc:
        kind = "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"
        fields, stop, outcome, errored = {"error": str(exc)}, kind, kind, True
    except BaseException as exc:
        # Not a result: the record stays "started" and still counts as the attempt.
        finish({"exit": 1, "stop_reason": f"driver_error:{type(exc).__name__}", "error": str(exc)})
        raise
    assert calculator is not None
    stages = _stages(calculator)
    if stage_stops:
        for part, stage in stages.items():
            stage["stop_reason"] = (fields.get("relax", {}).get(part[-1]) or {}).get("stop_reason")
    code = int(errored)
    finish(
        {
            **fields,
            "stages": stages,
            "status": "finished",
            "exit": code,
            "stop_reason": stop,
            "outcome": outcome,
        }
    )
    print(measure._line(record), flush=True)
    return code


def _header(run: Any, item: str, settings: dict[str, Any], version: str | None) -> dict[str, Any]:
    record = measure._header(run, settings, version)
    return record | {
        "item": item,
        "command": ["python", f"{measure.TOOLS}/measure_r14.py", "--item", item],
        "status": "started",
        "inputs": run.inputs,
    }


def run_rc() -> int:
    """Check the inputs, record, relax both ends once and record again."""
    directory = measure.REPO / RC_DIR
    if (directory / "run.json").exists():
        print(f"MEASURE rc {RC_RXN} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run("rc", RC_RXN, directory)
    try:
        r, p = read_inputs_rc(run)
    except InputError as exc:
        print(measure.scrub(f"MEASURE rc {RC_RXN} INPUT reason={exc}"))
        return 4
    record = _header(run, "rc", measure.settings_record("rc"), measure.xtb_version_line())
    return _run(
        run,
        record,
        started,
        measure.make_calculator,
        lambda calculator: measure_rc(run, calculator, r, p),
        True,
    )


def run_4u() -> int:
    """Check the inputs, build the UMA calculator, record, run item 4 once, record again."""
    directory = measure.REPO / U4_DIR
    if (directory / "run.json").exists():
        print(f"MEASURE 4u {U4_RXN} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(4, U4_RXN, directory)
    try:
        read_inputs_4u(run)
    except InputError as exc:
        print(measure.scrub(f"MEASURE 4u {U4_RXN} INPUT reason={exc}"))
        return 4
    try:
        calculator = UMARuntimeCalculator(
            model_name=UMA_MODEL, task_name=UMA_TASK, device=UMA_DEVICE, checkpoint=None
        )
        described = calculator_record(calculator)
    except Exception as exc:  # an environment failure, not an attempt
        print(measure.scrub(f"MEASURE 4u {U4_RXN} INPUT reason=calculator_unavailable:{exc}"))
        return 4
    record = _header(run, "4u", settings_4u(), None)
    record["calculator"] = described
    return _run(
        run,
        record,
        started,
        lambda: calculator,
        lambda recorder: measure.item4(run, recorder),
        False,
    )


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether both runs are finished."""
    lines = [BEGIN, "```text"]
    done = True
    for item, directory in (("rc", RC_DIR), ("4u", U4_DIR)):
        path = repo / directory / "run.json"
        record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        if record.get("status") == "finished":
            lines.append(measure._line(record))
            for key in sorted(set(record) - measure_report._COMMON):
                lines.extend(f"  {row}" for row in measure_report._fields(key, record[key]))
        else:
            done = False
            lines.append(f"MEASURE {item} missing")
    lines.extend(["```", END])
    return "\n".join(lines), done


def render(text: str, block: str) -> str:
    """Return ``text`` with its generated block replaced by ``block``."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    if not begin or not end:
        raise ValueError("MEASURE_R14.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R14.md``; print the block; exit 0 iff both runs are finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_R14.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run one measurement, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ["--item", "rc"]:
        return run_rc()
    if arguments == ["--item", "4u"]:
        return run_4u()
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r14.py --item rc | --item 4u | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
