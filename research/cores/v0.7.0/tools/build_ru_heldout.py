"""Write the Ru held-out's key end points from its two TSs (release-0.7.0 slice 08, SPEC item 5).

For each case, F is the ethylene carbon that bonds C1 and K the one that bonds Ru, read from
``SOURCES.md`` (eta ``case.yaml``). ``r_key.xyz`` moves the ethylene unit ``SEPARATION_ANG`` out.
``p_key.xyz`` builds the planar ring Ru-K-F-C1 with C1-F and Ru-K at the radius sums, K-F at its TS
length and the opened Ru-F chosen so both ring diagonals sit at the same multiple of their bond
limits; the ring's turn about Ru-C1 (whole degrees) maximises the smallest non-intended distance /
bond-limit ratio. These are construction lengths for the graphs, never chemical values. Angstrom.

The TSs are local-only: they are read through ``ru_heldout.py`` from the held-out root.
"""

import argparse
import importlib.util
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Final

import numpy as np
from numpy.typing import NDArray

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.library.matcher import covalent_graph, diff_reactant_product

CASES: Final = ("TS_trans", "TS_cis")
SEPARATION_ANG: Final = 4.0
RU, C1 = 0, 1
ETHYLENE: Final = (94, 95)

Coords = NDArray[np.float64]


def _helper() -> ModuleType:
    """Load ``ru_heldout.py`` by file path: ``python -I`` drops the script's directory."""
    file = Path(__file__).resolve().parent / "ru_heldout.py"
    spec = importlib.util.spec_from_file_location("ru_heldout", file)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(file.read_text(), str(file), "exec"), module.__dict__)
    return module


RU_HELDOUT: Final = _helper()


def read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read the symbols and positions of an XYZ file."""
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def pairing(sources: str, case: str) -> tuple[int, int]:
    """Return (F, K) of ``case`` from the forming bond recorded in ``SOURCES.md``."""
    found = re.search(rf"`{case}` forming_bonds `\[\[1, (\d+)\]\]`", sources)
    if found is None or int(found[1]) not in ETHYLENE:
        raise ValueError(f"{case}: no usable forming_bonds line in SOURCES.md")
    f = int(found[1])
    return f, next(c for c in ETHYLENE if c != f)


def _unit(v: Coords) -> Coords:
    return np.asarray(v / np.linalg.norm(v), dtype=np.float64)


def _limit(a: str, b: str) -> float:
    return COVALENT_FACTOR * (COVALENT_RADII_ANG[a] + COVALENT_RADII_ANG[b])


def _edge(i: int, j: int) -> tuple[int, int]:
    return min(i, j), max(i, j)


def _ring(d: float, rho: float, k_f: float) -> tuple[Coords, Coords]:
    """Return F and K in the (e1, e2) plane with Ru at the origin and C1 at (rho, 0)."""
    c_f = 2 * COVALENT_RADII_ANG["C"]
    ru_k = COVALENT_RADII_ANG["Ru"] + COVALENT_RADII_ANG["C"]
    a = (d**2 - c_f**2 + rho**2) / (2 * rho)
    f = np.array([a, np.sqrt(d**2 - a**2)])
    # K: ru_k from Ru and k_f from F, on the far side of the line Ru-F from C1.
    along = (ru_k**2 - k_f**2 + d**2) / (2 * d)
    height = np.sqrt(ru_k**2 - along**2)
    u = f / d
    away = np.array([-u[1], u[0]])
    if away @ np.array([rho, 0.0]) > 0:
        away = -away
    return f, np.asarray(along * u + height * away)


def opened_distance(rho: float, k_f: float) -> float:
    """Return D, the Ru-F at which both ring diagonals sit at the same multiple of their limits."""
    ru_limit, cc_limit = _limit("Ru", "C"), _limit("C", "C")
    low = 0.9 * ru_limit
    high = (
        min(
            rho + 2 * COVALENT_RADII_ANG["C"],
            COVALENT_RADII_ANG["Ru"] + COVALENT_RADII_ANG["C"] + k_f,
        )
        - 1e-9
    )
    for _ in range(200):
        d = (low + high) / 2
        k = _ring(d, rho, k_f)[1]
        c1_k = float(np.linalg.norm(k - np.array([rho, 0.0])))
        low, high = (d, high) if d / ru_limit < c1_k / cc_limit else (low, d)
    return (low + high) / 2


def build(case: str, root: Path | None = None) -> dict[str, object]:
    """Return the symbols, the TS, ``r_key``, ``p_key`` and the measured margins of one case.

    Raises:
        ValueError: If an index, the pairing or an intended graph does not hold.
        RuHeldoutAbsent: If the TS is not under the held-out root.
        RuHeldoutMismatch: If the TS's sha256 differs.
    """
    symbols, x = read_xyz(RU_HELDOUT.path(f"ru/{case}.xyz", root))
    if [symbols[i] for i in (RU, C1, *ETHYLENE)] != ["Ru", "C", "C", "C"]:
        raise ValueError(f"{case}: atoms 0, 1, 94, 95 are not Ru, C, C, C")
    f, k = pairing(RU_HELDOUT.SOURCES.read_text(), case)

    def dist(y: Coords, i: int, j: int) -> float:
        return float(np.linalg.norm(y[i] - y[j]))

    if not (dist(x, C1, f) < dist(x, C1, k) and dist(x, RU, k) < dist(x, RU, f)):
        raise ValueError(f"{case}: the TS distances contradict the pairing F={f}, K={k}")
    graph = covalent_graph(symbols, x)
    h_of = {
        c: sorted(j for a, b in graph if c in (a, b) for j in (a, b) if symbols[j] == "H")
        for c in (f, k)
    }
    moved = [f, k, *h_of[f], *h_of[k]]

    mid = (x[f] + x[k]) / 2
    r_key = x.copy()
    r_key[moved] += SEPARATION_ANG * _unit(mid - x[RU])
    want_r = {e for e in graph if not {f, k}.intersection(e)}
    want_r |= {_edge(f, k)} | {_edge(c, h) for c in (f, k) for h in h_of[c]}

    rho = dist(x, RU, C1)
    k_f = dist(x, k, f)
    d = opened_distance(rho, k_f)
    f2, k2 = _ring(d, rho, k_f)
    e1 = _unit(x[C1] - x[RU])
    v = mid - x[RU]
    e20 = _unit(v - (v @ e1) * e1)
    e3 = np.cross(e1, e20)
    want_p = (set(graph) | {_edge(C1, f), _edge(RU, k)}) - {_edge(RU, f)}
    skip = want_p | {_edge(RU, f), _edge(C1, k)}
    others = [
        (i, j) for i in moved for j in range(len(symbols)) if j != i and _edge(i, j) not in skip
    ]
    i_idx = np.array([i for i, _ in others])
    j_idx = np.array([j for _, j in others])
    limits = np.array([_limit(symbols[i], symbols[j]) for i, j in others])
    best: tuple[float, int, Coords] | None = None
    for phi in range(360):
        angle = np.radians(phi)
        e2 = np.cos(angle) * e20 + np.sin(angle) * e3
        y = x.copy()
        y[f] = x[RU] + f2[0] * e1 + f2[1] * e2
        y[k] = x[RU] + k2[0] * e1 + k2[1] * e2
        for c in (f, k):
            y[h_of[c]] = x[h_of[c]] + (y[c] - x[c])
        score = float((np.linalg.norm(y[i_idx] - y[j_idx], axis=1) / limits).min())
        if best is None or score > best[0] + 1e-12:
            best = (score, phi, y)
    assert best is not None
    _, phi, p_key = best

    for name, y, want in (("r_key", r_key, want_r), ("p_key", p_key, want_p)):
        got = covalent_graph(symbols, y)
        if got != want:
            raise ValueError(
                f"{case} {name}: graph differs; extra {sorted(got - want)}, "
                f"missing {sorted(want - got)}"
            )
    diff = diff_reactant_product(symbols, r_key, p_key)
    if set(diff.forming) != {_edge(RU, k), _edge(C1, f)} or diff.breaking:
        raise ValueError(f"{case}: key diff forms {diff.forming} and breaks {diff.breaking}")

    tightest = min(
        (dist(p_key, i, j) / _limit(symbols[i], symbols[j]), i, j)
        for i in moved
        for j in range(len(symbols))
        if j != i and _edge(i, j) not in want_p
    )
    return {
        "symbols": symbols,
        "ts": x,
        "r_key": r_key,
        "p_key": p_key,
        "f": f,
        "k": k,
        "d": dist(p_key, RU, f),
        "c1_k": dist(p_key, C1, k),
        "phi": phi,
        "tightest": tightest,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Write ``<case>/r_key.xyz`` and ``<case>/p_key.xyz`` for both cases."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=RU_HELDOUT.heldout_root() / "ru")
    args = parser.parse_args(argv)
    states = RU_HELDOUT.status()
    bad = [(case, states[f"ru/{case}.xyz"]) for case in CASES if states[f"ru/{case}.xyz"] != "ok"]
    for case, state in bad:
        print(f"RU {case} {state}")
    if bad:
        return 1
    for case in CASES:
        built = build(case)
        (args.out / case).mkdir(parents=True, exist_ok=True)
        for name in ("r_key", "p_key"):
            rows = [
                f"{s} {x:.9f} {y:.9f} {z:.9f}"
                for s, (x, y, z) in zip(built["symbols"], built[name], strict=True)
            ]
            text = "\n".join([str(len(rows)), f"{case} {name}", *rows]) + "\n"
            (args.out / case / f"{name}.xyz").write_text(text)
        ratio, i, j = built["tightest"]
        print(
            f"RU {case} F={built['f']} K={built['k']} D={built['d']:.3f} "
            f"C1-K={built['c1_k']:.3f} phi={built['phi']} tightest={ratio:.3f}({i},{j})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
