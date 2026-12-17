"""Singlet and triplet single points of a run's geometries (release-0.7.0 §5.8, the Ni spin rule).

``--run-dir DIR [--calc <name>]``: at the run's own charge, evaluates ``band/r_relaxed.xyz``,
``band/p_relaxed.xyz`` and ``route/ts.xyz`` (when present) at multiplicity 1 and 3, prints one
``SPIN <file> e1=<Eh> e3=<Eh> lower=<1|3>`` line each and writes ``DIR/spin.json``. ``lower`` is 1
only when the singlet is strictly lower. Exit 2 unless ``DIR/run.json`` states
``spin_points: [1, 3]``.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.cli import CALCULATORS
from eta_tsopt.types import Molecule

SPIN_POINTS = [1, 3]
FILES = ("band/r_relaxed.xyz", "band/p_relaxed.xyz", "route/ts.xyz")


def run_spin(run_dir: Path, calculator: CalculatorProtocol) -> int:
    """Evaluate the run's geometries and write ``spin.json``; return the exit code."""
    try:
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        run = {}
    if run.get("spin_points") != SPIN_POINTS:
        print("spin_check: run.json does not state spin_points [1, 3]", file=sys.stderr)
        return 2
    points = []
    for name in FILES:
        path = run_dir / name
        if name == "route/ts.xyz" and not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
        energies = []
        for multiplicity in SPIN_POINTS:
            molecule = Molecule(
                symbols=[r[0] for r in rows],
                coordinates=[[float(v) for v in r[1:4]] for r in rows],
                charge=run["charge"],
                spin_multiplicity=multiplicity,
            )
            energies.append(float(calculator.evaluate(molecule, forces=False).energy_hartree))
        e1, e3 = energies
        lower = 1 if e1 < e3 else 3
        print(f"SPIN {name} e1={e1:.8f} e3={e3:.8f} lower={lower}")
        points.append({"file": name, "e1_eh": e1, "e3_eh": e3, "lower": lower})
    document = {"charge": run["charge"], "points": points}
    text = json.dumps(document, sort_keys=True, indent=1, allow_nan=False) + "\n"
    (run_dir / "spin.json").write_text(text, encoding="utf-8")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the single points for the command line and return its exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--calc", default="xtb", choices=sorted(CALCULATORS))
    args = parser.parse_args(argv)
    return run_spin(args.run_dir, CALCULATORS[args.calc].factory())


if __name__ == "__main__":
    sys.exit(main())
