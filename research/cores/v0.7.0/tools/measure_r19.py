"""Two one-attempt R19 relax checks (release-0.7.0 slice 29); neither is a gate attempt.

``--item ph`` relaxes both ends of the Ru gate item with C7 as CHPh in the [2+2] orientation at
GFN2 through slice 24's ``measure_r14.measure_rc`` and judges ``measure_r14.verdict_rc``, both
unchanged. ``--item pa`` relaxes both Pt(dhpe) + benzene C-H oxidative addition ends the same way
and judges the advisor's rule (``verdict_pa``). ``--report`` writes ``MEASURE_R19.md``. Settings
are slice 24's ``measure.settings_record("rc")``, unchanged.

Exit 0: the run finished and was recorded, whatever it found. Exit 1: it stopped on a calculator
or coordinate error (recorded). Exit 2: refused, or a bad argument. Exit 4: the input check failed;
nothing is written.
"""

import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

from eta_tsopt.library import covalent_graph, diff_reactant_product

TOOLS_DIR: Final = Path(__file__).resolve().parent


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS_DIR / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


# Loading measure_r14 registers measure.SETTINGS["rc"]; its measure module is the one used here.
measure_r14: Final = _load("measure_r14")
measure: Final = measure_r14.measure
measure_report: Final = measure_r14.measure_report

OUT: Final = "research/cores/v0.7.0/measure-r19"
PH_FIXTURE: Final = f"{OUT}/ru-chph/fixture"
PH_DIR: Final = f"{OUT}/ru-chph/relax"
PA_FIXTURE: Final = f"{OUT}/pt-arh/fixture"
PA_DIR: Final = f"{OUT}/pt-arh/relax"
ITEMS: Final = {
    "ph": ("ru_22_form_chph", PH_FIXTURE, PH_DIR),
    "pa": ("pt_oa_arh", PA_FIXTURE, PA_DIR),
}
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r19 -->"
END: Final = "<!-- END GENERATED: measure-r19 -->"
TITLE: Final = (
    "# R19 checks: Ru CHPh in the [2+2] orientation and Pt(dhpe) + benzene (not gate attempts)"
)

# Item ph: the 58-atom Ru ends, 0-based.
PH_ATOMS: Final = 58
PH_ELEMENTS: Final = {0: "C", 6: "Ru", 7: "C", 8: "C", 29: "N", 40: "H"}
N29, H40 = 29, 40
PHENYL: Final = (8, *range(48, 58))

# Item pa: the 25-atom Pt ends, 0-based.
PA_ATOMS: Final = 25
PA_ELEMENTS: Final = {0: "C", 1: "C", 6: "H", 12: "Pt", 13: "P", 16: "P"}
C0, C1, H6, PT = 0, 1, 6, 12
PA_DISTANCES: Final = {
    "pt12_c0": (12, 0),
    "pt12_c1": (12, 1),
    "c0_h6": (0, 6),
    "pt12_h6": (12, 6),
    "c0_c1": (0, 1),
    "pt12_p13": (12, 13),
    "pt12_p16": (12, 16),
}
PA_REQUIRED: Final = {
    "r_run": ({(0, 12), (1, 12), (0, 6)}, {(6, 12)}),
    "p_run": ({(0, 12), (6, 12)}, {(0, 6), (1, 12)}),
}
PA_RUN_BONDS: Final = {((0, 6), "breaking"), ((6, 12), "forming"), ((1, 12), "breaking")}

# The two items run at slice 24 item 2's settings: the same dict object as "rc".
measure.SETTINGS["ph"] = measure.SETTINGS["rc"]
measure.SETTINGS["pa"] = measure.SETTINGS["rc"]


class InputError(ValueError):
    """The inputs are not what the item names."""


def _distance(x: np.ndarray, i: int, j: int) -> float:
    positions = x.reshape(-1, 3)
    return float(np.linalg.norm(positions[i] - positions[j]))


def _read_ends(run: Any, base: str) -> tuple[dict[str, Any], np.ndarray, np.ndarray]:
    """Read the fixture record and the two starting ends; ``InputError`` on a read failure."""
    try:
        fixture = json.loads(run.text(f"{base}/fixture.json"))
        symbols, r = run.xyz(f"{base}/r_run.xyz")
        run.symbols = symbols
        _, p = run.xyz(f"{base}/p_run.xyz")
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    return fixture, r, p


def _check_atoms(run: Any, atoms: int, elements: dict[int, str]) -> None:
    symbols = run.symbols
    if len(symbols) != atoms:
        raise InputError(f"{len(symbols)} atoms, not {atoms}")
    for atom, element in elements.items():
        if symbols[atom] != element:
            raise InputError(f"atom {atom} is not {element}")


def _check_sha(run: Any, base: str, fixture: dict[str, Any], name: str) -> None:
    if run.inputs[f"{base}/{name}.xyz"] != fixture["outputs"].get(f"{name}.xyz"):
        raise InputError(f"{name}.xyz differs from fixture.json's sha256")


# ---------------------------------------------------------------------------------------------
# Item ph: the Ru CHPh relax check.
# ---------------------------------------------------------------------------------------------


def read_inputs_ph(run: Any) -> tuple[np.ndarray, np.ndarray]:
    """Read and check the two CHPh starting ends; return their coordinates."""
    fixture, r, p = _read_ends(run, PH_FIXTURE)
    _check_atoms(run, PH_ATOMS, PH_ELEMENTS)
    for name, x in (("r_run", r), ("p_run", p)):
        if (N29, H40) not in covalent_graph(run.symbols, x):
            raise InputError(f"N29-H40 is not bonded in {name}")
        _check_sha(run, PH_FIXTURE, fixture, name)
    run.meta = {"charge": fixture["charge"], "multiplicity": fixture["multiplicity"]}
    run.orientation = fixture["orientation"]
    return r, p


def phenyl_h40_min(x: np.ndarray) -> float:
    """Return the smallest distance from H40 to atoms 8 and 48-57."""
    return min(_distance(x, H40, i) for i in PHENYL)


def measure_ph(
    run: Any, calculator: Any, r: np.ndarray, p: np.ndarray
) -> tuple[dict[str, Any], str, str, bool]:
    """Run ``measure_r14.measure_rc`` unchanged; add the orientation and the phenyl-H40 contacts."""
    fields, stop, outcome, errored = measure_r14.measure_rc(run, calculator, r, p)
    contacts: dict[str, dict[str, float | None]] = {}
    for name, start in (("r", r), ("p", p)):
        path = run.directory / f"{name}_relaxed.xyz"
        relaxed = measure.read_xyz(path)[1] if path.is_file() else None
        contacts[name] = {
            "start": phenyl_h40_min(start),
            "relaxed": None if relaxed is None else phenyl_h40_min(relaxed),
        }
    fields["orientation"] = run.orientation
    fields["phenyl_h40_min_ang"] = contacts
    return fields, stop, outcome, errored


# ---------------------------------------------------------------------------------------------
# Item pa: the Pt(dhpe) + benzene relax check.
# ---------------------------------------------------------------------------------------------


def read_inputs_pa(run: Any) -> tuple[np.ndarray, np.ndarray]:
    """Read and check the two Pt starting ends; return their coordinates."""
    fixture, r, p = _read_ends(run, PA_FIXTURE)
    _check_atoms(run, PA_ATOMS, PA_ELEMENTS)
    for name, x in (("r_run", r), ("p_run", p)):
        graph = covalent_graph(run.symbols, x)
        bonded, unbonded = PA_REQUIRED[name]
        for i, j in sorted(bonded):
            if (i, j) not in graph:
                raise InputError(f"{run.symbols[i]}{i}-{run.symbols[j]}{j} is not bonded in {name}")
        for i, j in sorted(unbonded):
            if (i, j) in graph:
                raise InputError(f"{run.symbols[i]}{i}-{run.symbols[j]}{j} is bonded in {name}")
        _check_sha(run, PA_FIXTURE, fixture, name)
    run.meta = {"charge": fixture["charge"], "multiplicity": fixture["multiplicity"]}
    run.reaction_source = fixture["reaction_source"]
    return r, p


def _geometry_pa(symbols: Sequence[str], x: np.ndarray) -> dict[str, Any]:
    """Return the named distances and the nearest heavy atom of H6."""
    heavy = [(_distance(x, H6, i), i) for i, s in enumerate(symbols) if s != "H"]
    nearest, atom = min(heavy)
    return {
        **{name: _distance(x, i, j) for name, (i, j) in PA_DISTANCES.items()},
        "h6_nearest_heavy": {"atom": atom, "element": symbols[atom], "ang": nearest},
    }


def verdict_pa(
    symbols: Sequence[str],
    r0: np.ndarray,
    p0: np.ndarray,
    r: np.ndarray,
    p: np.ndarray,
    r_stop: str,
) -> tuple[dict[str, Any], str]:
    """Return the checks and the verdict of the advisor's rule on the relaxed Pt ends.

    (a) R stops on ``converged`` and keeps ``r_run``'s graph; (b) P keeps ``p_run``'s graph;
    (c) the relaxed diff's bonds are exactly the C-H oxidative addition.
    """
    bonds = {
        (tuple(sorted(b.primitive.atoms)), b.action)
        for b in diff_reactant_product(symbols, r, p).bonds
    }
    checks = {
        "r_converged": r_stop == "converged",
        "r_graph_kept": covalent_graph(symbols, r) == covalent_graph(symbols, r0),
        "p_graph_kept": covalent_graph(symbols, p) == covalent_graph(symbols, p0),
        "diff_exact": bonds == PA_RUN_BONDS,
    }
    names = (
        ("r_not_converged", "r_converged"),
        ("r_graph", "r_graph_kept"),
        ("p_graph", "p_graph_kept"),
        ("diff", "diff_exact"),
    )
    failing = [label for label, check in names if not checks[check]]
    return checks, "PASS" if not failing else "FAIL:" + "+".join(failing)


def measure_pa(
    run: Any, calculator: Any, r: np.ndarray, p: np.ndarray
) -> tuple[dict[str, Any], str, str, bool]:
    """Relax both ends as ``measure_r14.measure_rc`` does and judge ``verdict_pa``."""
    symbols = run.symbols
    starts = {"r": r, "p": p}
    relaxed: dict[str, np.ndarray] = {}
    records: dict[str, Any] = {}
    stops: list[str] = []
    fields: dict[str, Any] = {"relax": records, "reaction_source": run.reaction_source}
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
            "start": _geometry_pa(symbols, start),
            "relaxed": _geometry_pa(symbols, x),
            "graph_changes": run.graph_changes(x, start),
        }
        if record["stop_reason"] in measure._ERRORS:
            stop = f"{stops[0]}/{stops[1]}" if len(stops) == 2 else f"{stops[0]}/not_run"
            return fields, stop, record["stop_reason"], True
    fields["relaxed_diff"] = measure_r14._diff_record(symbols, relaxed["r"], relaxed["p"])
    fields["checks"], verdict = verdict_pa(symbols, r, p, relaxed["r"], relaxed["p"], stops[0])
    fields["verdict"] = verdict
    return fields, "/".join(stops), verdict, False


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------

READERS: Final = {"ph": read_inputs_ph, "pa": read_inputs_pa}
BODIES: Final = {"ph": measure_ph, "pa": measure_pa}


def run_item(item: str) -> int:
    """Refuse an existing run, check the inputs, record, relax both ends once, record again."""
    rxn, _, rel = ITEMS[item]
    directory = measure.REPO / rel
    if (directory / "run.json").exists():
        print(f"MEASURE {item} {rxn} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(item, rxn, directory)
    try:
        r, p = READERS[item](run)
    except InputError as exc:
        print(measure.scrub(f"MEASURE {item} {rxn} INPUT reason={exc}"))
        return 4
    record = measure._header(run, measure.settings_record("rc"), measure.xtb_version_line()) | {
        "item": item,
        "command": ["python", f"{measure.TOOLS}/measure_r19.py", "--item", item],
        "status": "started",
        "inputs": run.inputs,
    }
    body = BODIES[item]
    return int(
        measure_r14._run(
            run,
            record,
            started,
            measure.make_calculator,
            lambda calculator: body(run, calculator, r, p),
            True,
        )
    )


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether both runs are finished."""
    lines = [BEGIN, "```text"]
    done = True
    for item, (_, _, rel) in ITEMS.items():
        path = repo / rel / "run.json"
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
        raise ValueError("MEASURE_R19.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R19.md``; print the block; exit 0 iff both runs are finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_R19.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run one measurement, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments in (["--item", "ph"], ["--item", "pa"]):
        return run_item(arguments[1])
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r19.py --item ph | --item pa | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
