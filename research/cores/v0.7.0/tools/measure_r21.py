"""Three one-attempt R21 relax checks (release-0.7.0 slice 30); none is a gate attempt.

``--item me``, ``--item et`` or ``--item bn`` relaxes both ends of the Ru gate item with C7 as
CH3, CH2CH3 or CH2Ph (TJ's added H as H+, charge 1, multiplicity 1) at GFN2 through slice 24's
``measure_r14.measure_rc``, unchanged, and judges this slice's insertion rule (``verdict_ins``);
``verdict_rc``'s result is kept under ``rc_rule``. ``--report`` writes ``MEASURE_R21.md``.
Settings are slice 24's ``measure.settings_record("rc")``, unchanged.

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

OUT: Final = "research/cores/v0.7.0/measure-r21"
# Item -> (rxn, directory, atom count, atom 8's element, Hn's index).
ITEMS: Final = {
    "me": ("ru_ins_ch3", "ru-ch3", 49, "H", 48),
    "et": ("ru_ins_c2h5", "ru-et", 52, "C", 51),
    "bn": ("ru_ins_bn", "ru-bn", 59, "C", 58),
}
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r21 -->"
END: Final = "<!-- END GENERATED: measure-r21 -->"
TITLE: Final = "# R21 checks: Ru alkyl at C7, olefin insertion at charge +1 (not gate attempts)"
CHARGE: Final = 1
MULTIPLICITY: Final = 1
C0, C1, RU, C7, A8, N29, H40 = 0, 1, 6, 7, 8, 29, 40
ELEMENTS: Final = {C0: "C", C1: "C", RU: "Ru", C7: "C", N29: "N", H40: "H"}
RUN_BONDS: Final = {((0, 7), "forming"), ((0, 6), "breaking"), ((6, 7), "breaking")}
# Ru6 contacts, recorded and judging nothing: an H within 2.30 A, a C within 2.60 A.
CLOSE_ANG: Final = {"H": 2.30, "C": 2.60}
RC_RULE: Final = "slice 24's metathesis rule (measure_r14.verdict_rc); not this slice's verdict"

# The three items run at slice 24 item 2's settings: the same dict object as "rc".
for _item in ITEMS:
    measure.SETTINGS[_item] = measure.SETTINGS["rc"]


class InputError(ValueError):
    """The inputs are not what the item names."""


def fixture_dir(item: str) -> str:
    """Return the item's fixture directory, relative to the repository."""
    return f"{OUT}/{ITEMS[item][1]}/fixture"


def relax_dir(item: str) -> str:
    """Return the item's run directory, relative to the repository."""
    return f"{OUT}/{ITEMS[item][1]}/relax"


def _distance(x: np.ndarray, i: int, j: int) -> float:
    positions = x.reshape(-1, 3)
    return float(np.linalg.norm(positions[i] - positions[j]))


def read_inputs(run: Any, item: str) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Read and check the item's two starting ends; ``InputError`` before anything is written."""
    base = fixture_dir(item)
    try:
        fixture = json.loads(run.text(f"{base}/fixture.json"))
        symbols, r = run.xyz(f"{base}/r_run.xyz")
        run.symbols = symbols
        _, p = run.xyz(f"{base}/p_run.xyz")
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    _, _, atoms, element, hn = ITEMS[item]
    if len(symbols) != atoms:
        raise InputError(f"{len(symbols)} atoms, not {atoms}")
    for atom, want in {**ELEMENTS, A8: element, hn: "H"}.items():
        if symbols[atom] != want:
            raise InputError(f"atom {atom} is not {want}")
    if fixture.get("charge") != CHARGE:
        raise InputError("charge")
    if fixture.get("multiplicity") != MULTIPLICITY:
        raise InputError("multiplicity")
    for name, x in (("r_run", r), ("p_run", p)):
        graph = covalent_graph(symbols, x)
        if (N29, H40) not in graph:
            raise InputError(f"N29-H40 is not bonded in {name}")
        if (C7, hn) not in graph:
            raise InputError(f"C7-H{hn} is not bonded in {name}")
        if ((RU, C7) in graph) != (name == "r_run"):
            state = "not bonded" if name == "r_run" else "bonded"
            raise InputError(f"Ru6-C7 is {state} in {name}")
        if run.inputs[f"{base}/{name}.xyz"] != fixture["outputs"].get(f"{name}.xyz"):
            raise InputError(f"{name}.xyz differs from fixture.json's sha256")
    run.meta = {"charge": CHARGE, "multiplicity": MULTIPLICITY}
    return r, p, fixture


def verdict_ins(symbols: Sequence[str], r: np.ndarray, p: np.ndarray) -> tuple[dict[str, Any], str]:
    """Return the checks and the verdict of the insertion rule on the relaxed ends.

    (a) N29-H40 is bonded in each relaxed end; (b) the relaxed diff's bonds are exactly
    {C0-C7 forming, Ru6-C0 breaking, Ru6-C7 breaking}.
    """
    n29_r = (N29, H40) in covalent_graph(symbols, r)
    n29_p = (N29, H40) in covalent_graph(symbols, p)
    bonds = {
        (tuple(sorted(b.primitive.atoms)), b.action)
        for b in diff_reactant_product(symbols, r, p).bonds
    }
    exact = bonds == RUN_BONDS
    failing = [
        name
        for name, ok in (("proton_moved_r", n29_r), ("proton_moved_p", n29_p), ("diff", exact))
        if not ok
    ]
    checks = {"n29_h40_r": n29_r, "n29_h40_p": n29_p, "diff_exact": exact}
    return checks, "PASS" if not failing else "FAIL:" + "+".join(failing)


def contacts_at(symbols: Sequence[str], x: np.ndarray, hn: int) -> dict[str, Any]:
    """Return Ru6-C7, Ru6-Hn and every H within 2.30 A or C within 2.60 A of Ru6."""
    close = [
        [i, s, _distance(x, RU, i)]
        for i, s in enumerate(symbols)
        if i != RU and s in CLOSE_ANG and _distance(x, RU, i) <= CLOSE_ANG[s]
    ]
    return {"ru6_c7": _distance(x, RU, C7), "ru6_hn": _distance(x, RU, hn), "ru6_close": close}


def measure_ins(
    run: Any, calculator: Any, r: np.ndarray, p: np.ndarray
) -> tuple[dict[str, Any], str, str, bool]:
    """Run ``measure_r14.measure_rc`` unchanged; judge ``verdict_ins``; record the contacts."""
    fields, stop, outcome, errored = measure_r14.measure_rc(run, calculator, r, p)
    symbols, hn = run.symbols, ITEMS[run.item][4]
    relaxed: dict[str, np.ndarray | None] = {}
    contacts: dict[str, dict[str, Any]] = {}
    for name, start in (("r", r), ("p", p)):
        path = run.directory / f"{name}_relaxed.xyz"
        relaxed[name] = measure.read_xyz(path)[1] if path.is_file() else None
        x = relaxed[name]
        contacts[name] = {
            "start": contacts_at(symbols, start, hn),
            "relaxed": None if x is None else contacts_at(symbols, x, hn),
        }
    if not errored:
        fields["rc_rule"] = {
            "rule": RC_RULE,
            "checks": fields.pop("checks"),
            "verdict": fields.pop("verdict"),
        }
        r_x, p_x = relaxed["r"], relaxed["p"]
        assert r_x is not None and p_x is not None
        fields["checks"], outcome = verdict_ins(symbols, r_x, p_x)
        fields["verdict"] = outcome
    fields["contacts"] = contacts
    fields["reaction"] = run.reaction
    return fields, stop, outcome, errored


def run_item(item: str) -> int:
    """Refuse an existing run, check the inputs, record, relax both ends once, record again."""
    rxn = ITEMS[item][0]
    directory = measure.REPO / relax_dir(item)
    if (directory / "run.json").exists():
        print(f"MEASURE {item} {rxn} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(item, rxn, directory)
    try:
        r, p, fixture = read_inputs(run, item)
    except InputError as exc:
        print(measure.scrub(f"MEASURE {item} {rxn} INPUT reason={exc}"))
        return 4
    run.reaction = {"step": fixture["step"], "bonds": fixture["bonds"]}
    record = measure._header(run, measure.settings_record("rc"), measure.xtb_version_line()) | {
        "item": item,
        "command": ["python", f"{measure.TOOLS}/measure_r21.py", "--item", item],
        "status": "started",
        "inputs": run.inputs,
        "electronic_state": {
            "charge": CHARGE,
            "multiplicity": MULTIPLICITY,
            "reason": fixture["charge_reason"],
        },
    }
    return int(
        measure_r14._run(
            run,
            record,
            started,
            measure.make_calculator,
            lambda calculator: measure_ins(run, calculator, r, p),
            True,
        )
    )


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether all three runs are finished."""
    lines = [BEGIN, "```text"]
    done = True
    for item in ITEMS:
        path = repo / relax_dir(item) / "run.json"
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
        raise ValueError("MEASURE_R21.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R21.md``; print the block; exit 0 iff all three runs are finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_R21.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run one measurement, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) == 2 and arguments[0] == "--item" and arguments[1] in ITEMS:
        return run_item(arguments[1])
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r21.py --item me | --item et | --item bn | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
