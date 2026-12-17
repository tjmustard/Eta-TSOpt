"""Dry-run the relax-graph guard over recorded relaxed ends, with no calculator (slice 44).

``--runs ROOT --fixtures tests/data/metal`` reads every ``ROOT/<rxn>/<sub>/band/{r,p}_relaxed.xyz``
and compares it with ``FIXTURES/<rxn>/<sub>/{r,p}_run.xyz`` under ``band_guess.relax_graph_guard``
(the C8 scope). One line per run end, ``GUARD <rxn>/<sub> end=<r|p> ok`` or
``GUARD <rxn>/<sub> end=<r|p> changed formed=<i-j:N-P,...> broken=<...>``, then
``GUARD total runs=<n> stopped=<k>`` (a run is stopped when either end changed). ``--unscoped``
compares whole covalent graphs instead, to reproduce the red team's count.
"""

import argparse
import importlib.util
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from eta_tsopt.library import covalent_graph

_HERE = Path(__file__).resolve().parent


def _band_guess() -> Any:
    spec = importlib.util.spec_from_file_location("band_guess", _HERE / "band_guess.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("band_guess", module)
    spec.loader.exec_module(module)
    return module


def _unscoped(symbols: Sequence[str], before: Any, after: Any) -> dict[str, Any] | None:
    a, b = covalent_graph(symbols, before), covalent_graph(symbols, after)
    if a == b:
        return None
    formed, broken = sorted(b - a), sorted(a - b)

    def names(pairs: list[tuple[int, int]]) -> list[str]:
        return ["-".join(sorted((symbols[i], symbols[j]))) for i, j in pairs]

    return {
        "formed": [list(e) for e in formed],
        "broken": [list(e) for e in broken],
        "formed_names": names(formed),
        "broken_names": names(broken),
    }


def _bonds(pairs: list[list[int]], names: list[str]) -> str:
    return ",".join(f"{i}-{j}:{n}" for (i, j), n in zip(pairs, names, strict=True)) or "-"


def main(argv: Sequence[str] | None = None) -> int:
    """Print the guard lines and the total; return 0."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--unscoped", action="store_true")
    args = parser.parse_args(argv)
    tool = _band_guess()
    check = _unscoped if args.unscoped else tool.relax_graph_guard
    runs = sorted({p.parents[1] for p in args.runs.glob("*/*/band/r_relaxed.xyz")})
    stopped = 0
    for run in runs:
        label = f"{run.parent.name}/{run.name}"
        hit = False
        for end in ("r", "p"):
            symbols, fixture = tool.read_xyz(args.fixtures / label / f"{end}_run.xyz")
            _, relaxed = tool.read_xyz(run / "band" / f"{end}_relaxed.xyz")
            found = check(symbols, np.array(fixture), np.array(relaxed))
            if found is None:
                print(f"GUARD {label} end={end} ok")
                continue
            hit = True
            formed = _bonds(found["formed"], found["formed_names"])
            broken = _bonds(found["broken"], found["broken_names"])
            print(f"GUARD {label} end={end} changed formed={formed} broken={broken}")
        stopped += hit
    print(f"GUARD total runs={len(runs)} stopped={stopped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
