"""Build the Ru gate item's ends with C7 as CHCH3 (release-0.7.0 slice 24, item 1).

Reads ``tests/data/metal/ru_22_form/H/`` (never edited) and writes ``r_run``, ``r_key``,
``p_run``, ``p_key`` and ``fixture.json`` under
``research/cores/v0.7.0/measure-r14/ru-c7me/fixture/`` (or ``--out DIR``). Atom 8 becomes the
methyl carbon and its hydrogens are appended as atoms 48 to 50; atoms 0 to 47 keep their indices.
The methyl is anti to the NHC in the product. No calculator; deterministic.

Exit 0: written. Exit 1: an assertion failed (nothing is written). Exit 2: a bad argument.
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

from eta_tsopt.library import covalent_graph, diff_reactant_product

REPO: Final = Path(__file__).resolve().parents[4]
TOOLS: Final = Path(__file__).resolve().parent
SOURCE: Final = "tests/data/metal/ru_22_form/H"
DEFAULT_OUT: Final = "research/cores/v0.7.0/measure-r14/ru-c7me/fixture"
INPUTS: Final = ("r_run.xyz", "r_key.xyz", "p_run.xyz", "fixture.json")
OUTPUTS: Final = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz")
COMMENT: Final = "rxn=ru_22_form sub=H c7=CHCH3 charge=0 multiplicity=1"
GENERATOR: Final = "uv run python research/cores/v0.7.0/tools/build_ru_c7me.py"
# Literal copies of tests/unit/test_metal_fixtures.py KEY_GOLDEN / RUN_GOLDEN ["ru_22_form"] at
# 83c772e; not imported.
KEY_GOLDEN: Final = (
    "C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru",
    "C_sp2_cn3--forming:ring4--C_sp2_cn3@Ru",
    "C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3--C_sp2_cn3@Ru",
    "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3@Ru",
)
RUN_GOLDEN: Final = (
    "C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru",
    "C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru",
)
C0, C1, RU, C7, H8, H9 = 0, 1, 6, 7, 8, 9
METHYL_H: Final = (48, 49, 50)
TETRAHEDRAL_DEG: Final = 109.47


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


mmf: Final = _load("make_metal_fixtures")


def read_xyz(text: str) -> tuple[list[str], np.ndarray]:
    """Return the symbols and the (N, 3) positions of an XYZ text."""
    lines = text.splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def volume(x: np.ndarray, centre: int, apex: int, tip: int) -> float:
    """Return the signed volume (Ru - C7) . [(C0 - C7) x (tip - C7)] in cubic Angstrom."""
    return float((x[apex] - x[centre]) @ np.cross(x[C0] - x[centre], x[tip] - x[centre]))


def carbene(symbols: list[str], x: np.ndarray) -> int:
    """Return the carbon bonded to Ru other than C1 and C7 in the covalent graph of ``x``."""
    graph = covalent_graph(symbols, x)
    others = {(set(e) - {RU}).pop() for e in graph if RU in e}
    found = sorted(i for i in others if symbols[i] == "C" and i not in (C1, C7))
    if len(found) != 1:
        raise AssertionError(f"the carbene carbon is not unique: {found}")
    return found[0]


def methyl_hydrogens(symbols: list[str], x: np.ndarray, c8: int) -> np.ndarray:
    """Return the three methyl hydrogens of C8 at the azimuth that maximises their clearance."""
    u = mmf.unit(x[c8] - x[C7])
    reference = np.array([1.0, 0.0, 0.0]) if abs(u[2]) >= 0.9 else np.array([0.0, 0.0, 1.0])
    e1 = mmf.unit(np.cross(u, reference))
    e2 = np.cross(u, e1)
    polar = np.radians(180.0 - TETRAHEDRAL_DEG)
    bond = mmf.radius_sum("C", "H")
    host = mmf.Atoms(list(symbols), x.copy(), set())
    best: tuple[float, np.ndarray] | None = None
    for phi in range(120):
        placed = np.array(
            [
                x[c8]
                + bond
                * (
                    np.cos(polar) * u
                    + np.sin(polar)
                    * (
                        np.cos(np.radians(phi + 120 * k)) * e1
                        + np.sin(np.radians(phi + 120 * k)) * e2
                    )
                )
                for k in range(3)
            ]
        )
        score = mmf.clearance(["H"] * 3, placed, host, {(k, c8) for k in range(3)})
        if best is None or score > best[0] + 1e-9:
            best = (score, placed)
    assert best is not None
    return best[1]


def substitute(
    symbols: list[str], x: np.ndarray, c8_at: np.ndarray, h9_at: np.ndarray | None
) -> tuple[list[str], np.ndarray]:
    """Return the 51-atom ends: atom 8 a carbon at ``c8_at``, H9 moved if asked, 3 H appended."""
    new = x.copy()
    new[H8] = c8_at
    if h9_at is not None:
        new[H9] = h9_at
    out = list(symbols)
    out[H8] = "C"
    hydrogens = methyl_hydrogens(out, new, H8)
    return out + ["H"] * 3, np.vstack([new, hydrogens])


def build() -> tuple[dict[str, str], dict[str, Any]]:
    """Return the output texts by name and the ``fixture.json`` record; raise if a check fails."""
    texts = {n: (REPO / SOURCE / n).read_bytes() for n in INPUTS}
    inputs = {f"{SOURCE}/{n}": hashlib.sha256(texts[n]).hexdigest() for n in INPUTS}
    symbols, r_run = read_xyz(texts["r_run.xyz"].decode())
    symbols_k, r_key = read_xyz(texts["r_key.xyz"].decode())
    symbols_p, p_run = read_xyz(texts["p_run.xyz"].decode())
    meta = json.loads(texts["fixture.json"])
    if not symbols == symbols_k == symbols_p or symbols[C7] != "C":
        raise AssertionError("the inputs do not share the atom order")
    if symbols[H8] != "H" or symbols[H9] != "H" or len(symbols) != 48:
        raise AssertionError("atoms 8 and 9 are not hydrogens of a 48-atom fixture")

    c16 = carbene(symbols, p_run)
    distance = {h: float(np.linalg.norm(p_run[h] - p_run[c16])) for h in (H8, H9)}
    anti_from, syn_from = (H9, H8) if distance[H9] > distance[H8] else (H8, H9)
    bond = mmf.radius_sum("C", "C")

    def c8_toward(x: np.ndarray, at: np.ndarray) -> np.ndarray:
        return np.asarray(x[C7] + bond * mmf.unit(at - x[C7]))

    ends: dict[str, tuple[list[str], np.ndarray]] = {}
    for name, x in (("r_run", r_run), ("r_key", r_key)):
        ends[name] = substitute(symbols, x, c8_toward(x, x[H8]), None)
    ends["p_run"] = substitute(
        symbols, p_run, c8_toward(p_run, p_run[anti_from]), p_run[syn_from].copy()
    )
    ends["p_key"] = ends["p_run"]

    for name, (sym, x) in ends.items():
        source = {"r_run": r_run, "r_key": r_key, "p_run": p_run, "p_key": p_run}[name]
        expected = covalent_graph(symbols, source) | {(H8, h) for h in METHYL_H}
        if covalent_graph(sym, x) != expected:
            raise AssertionError(f"{name}: the covalent graph is not <H>'s plus the methyl")

    def keys(diff: Any) -> list[str]:
        return sorted(p.key for p in diff.bonds + diff.angles + diff.dihedrals)

    run = diff_reactant_product(ends["r_run"][0], ends["r_run"][1], ends["p_run"][1])
    bonds = {(tuple(sorted(b.primitive.atoms)), b.action) for b in run.bonds}
    if bonds != {((C0, C7), "forming"), ((C0, RU), "breaking")} or len(run.bonds) != 2:
        raise AssertionError(f"the run diff bonds are {sorted(bonds)}")
    if keys(run) != sorted(RUN_GOLDEN):
        raise AssertionError(f"the run keys are {keys(run)}")
    key = diff_reactant_product(ends["r_key"][0], ends["r_key"][1], ends["p_key"][1])
    if keys(key) != sorted(KEY_GOLDEN):
        raise AssertionError(f"the key keys are {keys(key)}")
    p_x = ends["p_run"][1]
    if volume(p_x, C7, RU, H8) * volume(p_run, C7, RU, anti_from) <= 0:
        raise AssertionError("the methyl is on the wrong side of C7 in the product")
    if abs(volume(ends["r_run"][1], C7, RU, H8)) >= 1e-6:
        raise AssertionError("the reactant methyl is out of the Ru-C7-C0 plane")

    outputs: dict[str, str] = {}
    for name in OUTPUTS:
        sym, x = ends[name.removesuffix(".xyz")]
        outputs[name] = mmf.xyz_text(mmf.Atoms(sym, x, set()), COMMENT)
    if outputs["p_key.xyz"] != outputs["p_run.xyz"]:
        raise AssertionError("p_key is not a copy of p_run")
    record = {
        "rxn": "ru_22_form",
        "sub": "H",
        "c7": "CHCH3",
        "charge": meta["charge"],
        "multiplicity": meta["multiplicity"],
        "multiplicity_reason": meta["multiplicity_reason"],
        "eta2_atoms": meta["eta2_atoms"],
        "active_atoms": meta["active_atoms"],
        "command": GENERATOR,
        "inputs": inputs,
        "outputs": {n: hashlib.sha256(t.encode()).hexdigest() for n, t in outputs.items()},
        "stereo": {
            "rule": "methyl anti to the NHC in the product",
            "carbene": c16,
            "anti_from_h": anti_from,
            "syn_from_h": syn_from,
        },
    }
    outputs["fixture.json"] = json.dumps(record, indent=1, sort_keys=True) + "\n"
    return outputs, record


def main(argv: Sequence[str] | None = None) -> int:
    """Write the substituted ends."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--out", type=Path, default=REPO / DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        outputs, record = build()
    except AssertionError as exc:
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (args.out / name).write_text(text, encoding="utf-8")
    print(f"WROTE ru_22_form c7=CHCH3 stereo={json.dumps(record['stereo'], sort_keys=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
