"""Build the Ru gate item's ends with C7 as an alkyl for olefin insertion (slice 30, item 1).

Reads ``tests/data/metal/ru_22_form/H/`` (never edited) and writes three items' ``r_run``,
``r_key``, ``p_run``, ``p_key`` and ``fixture.json`` under
``research/cores/v0.7.0/measure-r21/ru-<ch3|et|bn>/fixture/`` (or under ``--out DIR``). C7 carries
TJ's added hydrogen (Hn, the last atom) as H+, so every end is the cation at charge 1 and
multiplicity 1. The step is the 1,2-migratory insertion of the eta-2 ethylene into Ru6-C7: C0-C7
forms, Ru6-C0 and Ru6-C7 break. Atoms 0 to 47 keep their indices. No calculator; deterministic.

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

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import covalent_graph, diff_reactant_product

REPO: Final = Path(__file__).resolve().parents[4]
TOOLS: Final = Path(__file__).resolve().parent
SOURCE: Final = "tests/data/metal/ru_22_form/H"
DEFAULT_OUT: Final = "research/cores/v0.7.0/measure-r21"
INPUTS: Final = ("r_run.xyz", "r_key.xyz", "p_run.xyz", "fixture.json")
OUTPUTS: Final = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz")
GENERATOR: Final = "uv run python research/cores/v0.7.0/tools/build_ru_alkyl.py"
C0, C1, H2, H3, RU, C7, A8, H9 = 0, 1, 2, 3, 6, 7, 8, 9
TETRAHEDRAL_POLAR_DEG: Final = 70.53
ANGLE_TOL_DEG: Final = 1e-6
CHARGE: Final = 1
MULTIPLICITY: Final = 1
CHARGE_REASON: Final = (
    "TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)"
)
MULTIPLICITY_REASON: Final = "Ru(II) alkyl cation, d6, even electron count"
STEP: Final = "1,2-migratory insertion"
BONDS: Final = {"forming": [[0, 7]], "breaking": [[0, 6], [6, 7]]}
FRAME: Final = {
    "r": {"dihedral": [0, 6, 7, 8], "deg": 180.0},
    "p": {"chain": [6, 1, 0, 7], "r_anti": [1, 0, 7, 8], "deg": 180.0},
}
# The resolver's goldens (SPEC item 1), held as literals; the same for all three items.
RUN_GOLDEN: Final = (
    "C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru",
    "C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru",
    "C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru",
)
KEY_GOLDEN: Final = (
    "C_sp2_cn3--C_sp3_cn4--Ru_sd_cn3@Ru",
    "C_sp2_cn3--Ru_sd_cn3--C_sp3_cn4@Ru",
    "C_sp2_cn3--forming:ring4--C_sp3_cn4@Ru",
    "C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru",
    "C_sp3_cn4--breaking:ring4--Ru_sd_cn3@Ru",
)
RUN_BONDS: Final = {((0, 7), "forming"), ((0, 6), "breaking"), ((6, 7), "breaking")}
KEY_BONDS: Final = {((0, 7), "forming"), ((1, 6), "forming"), ((6, 7), "breaking")}
# Item -> (rxn, c7 label, directory, atom 8's element, appended atoms, Hn's index).
ITEMS: Final = {
    "me": ("ru_ins_ch3", "CH3", "ru-ch3", "H", 0, 48),
    "et": ("ru_ins_c2h5", "CH2CH3", "ru-et", "C", 3, 51),
    "bn": ("ru_ins_bn", "CH2Ph", "ru-bn", "C", 10, 58),
}


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


c7me: Final = _load("build_ru_c7me")
chph: Final = _load("build_ru_chph")
mmf: Final = _load("make_metal_fixtures")


def site(x: np.ndarray, c: int, b: int, d: int, theta_deg: float) -> np.ndarray:
    """Return the frame rule's unit site vector at ``theta_deg`` (centre c, axis b, anti d)."""
    a = mmf.unit(x[c] - x[b])
    e1 = -mmf.normal_part(x[d] - x[c], a)
    e2 = np.cross(a, e1)
    polar, theta = np.radians(TETRAHEDRAL_POLAR_DEG), np.radians(theta_deg)
    return np.asarray(np.cos(polar) * a + np.sin(polar) * (np.cos(theta) * e1 + np.sin(theta) * e2))


def place_c7_substituents(x: np.ndarray, hn: np.ndarray, b: int, d: int, rho: float) -> np.ndarray:
    """Place atom 8 (site 0), H9 (site 120) and return Hn (site 240) about C7; ``x`` in place."""
    ch = mmf.radius_sum("C", "H")
    x[A8] = x[C7] + rho * site(x, C7, b, d, 0.0)
    x[H9] = x[C7] + ch * site(x, C7, b, d, 120.0)
    hn[:] = x[C7] + ch * site(x, C7, b, d, 240.0)
    return hn


def skeleton(x: np.ndarray, end: str, rho: float) -> np.ndarray:
    """Return the 49-atom end (atoms 0-47 then Hn) with atoms 2, 3, 7, 8 and 9 placed."""
    y = np.vstack([x, np.zeros((1, 3))])
    hn = np.zeros(3)
    if end == "p":
        # Open the ring to the anti chain: C0 tetrahedral, C7 anti to Ru6 about C1-C0.
        cc, ch = mmf.radius_sum("C", "C"), mmf.radius_sum("C", "H")
        y[C7] = y[C0] + cc * site(y, C0, C1, RU, 0.0)
        y[H2] = y[C0] + ch * site(y, C0, C1, RU, 120.0)
        y[H3] = y[C0] + ch * site(y, C0, C1, RU, 240.0)
        place_c7_substituents(y, hn, C0, C1, rho)
    else:
        place_c7_substituents(y, hn, RU, C0, rho)
    y[48] = hn
    return y


def ring_frame(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return u = unit(x8 - x7) and slice 29's e1 and e2 about it."""
    u = mmf.unit(x[A8] - x[C7])
    reference = np.array([1.0, 0.0, 0.0]) if abs(u[2]) >= 0.9 else np.array([0.0, 0.0, 1.0])
    e1 = mmf.unit(np.cross(u, reference))
    return u, e1, np.cross(u, e1)


def r_group(
    item: str, symbols: list[str], y: np.ndarray
) -> tuple[list[str], np.ndarray, int | None]:
    """Return the final end (0-47, appended atoms, Hn last) and the ring turn (``bn`` only)."""
    sym = [*symbols, "H"]
    if item == "me":
        return sym, y, None
    sym[A8] = "C"
    if item == "et":
        methyl = c7me.methyl_hydrogens(sym, y, A8)
        return [*sym[:48], "H", "H", "H", "H"], np.vstack([y[:48], methyl, y[48:]]), None
    u, e1, e2 = ring_frame(y)
    others = [i for i in range(len(sym)) if i != A8]
    host = mmf.Atoms([sym[i] for i in others], y[others], set())
    best: tuple[float, int, np.ndarray] | None = None
    for phi in range(180):
        e = np.cos(np.radians(phi)) * e1 + np.sin(np.radians(phi)) * e2
        ring = chph.place_phenyl(y, u, e)
        score = mmf.clearance(["C"] * 5 + ["H"] * 5, ring, host, set())
        if best is None or score > best[0] + 1e-9:
            best = (score, phi, ring)
    assert best is not None
    out = [*sym[:48], *(["C"] * 5), *(["H"] * 5), "H"]
    return out, np.vstack([y[:48], best[2], y[48:]]), best[1]


def r_edges(item: str) -> set[tuple[int, int]]:
    """Return the R group's edges beyond C7-atom 8."""
    if item == "et":
        return {(A8, 48), (A8, 49), (A8, 50)}
    if item == "bn":
        return set(chph.phenyl_edges())
    return set()


def built_atoms(item: str, end: str) -> list[int]:
    """Return the atoms the builder placed in one end."""
    _, _, _, _, appended, hn = ITEMS[item]
    atoms = [A8, H9, *range(48, 48 + appended), hn]
    return sorted(atoms + ([H2, H3, C7] if end == "p" else []))


def clearances(sym: list[str], x: np.ndarray, atoms: list[int]) -> float:
    """Return the smallest clearance of ``atoms`` against every atom not bonded to each."""
    graph = covalent_graph(sym, x)
    worst = np.inf
    for i in atoms:
        others = [j for j in range(len(sym)) if j != i and (min(i, j), max(i, j)) not in graph]
        host = mmf.Atoms([sym[j] for j in others], x[others], set())
        worst = min(worst, mmf.clearance([sym[i]], x[[i]], host, set()))
    return float(worst)


def _bonds(diff: Any) -> set[tuple[tuple[int, ...], str]]:
    return {(tuple(sorted(b.primitive.atoms)), b.action) for b in diff.bonds}


def _keys(diff: Any) -> list[str]:
    return sorted(q.key for q in diff.bonds + diff.angles + diff.dihedrals)


def build_item(
    item: str,
    symbols: list[str],
    sources: dict[str, np.ndarray],
    meta: dict[str, Any],
    inputs: dict[str, str],
) -> dict[str, str]:
    """Return one item's five output texts by name; raise ``AssertionError`` if a check fails."""
    rxn, c7, _, element, _, hn = ITEMS[item]
    rho = mmf.radius_sum("C", element)
    comment = f"rxn={rxn} sub=H c7={c7} step=insertion charge={CHARGE} multiplicity={MULTIPLICITY}"
    ends: dict[str, tuple[list[str], np.ndarray]] = {}
    turns: dict[str, int] = {}
    for name in ("r_run", "r_key", "p_run"):
        y = skeleton(sources[name], name[0], rho)
        sym, x, turn = r_group(item, symbols, y)
        if turn is not None:
            turns[name] = turn
        ends[name] = (sym, x)
    ends["p_key"] = ends["p_run"]

    for name in ("r_run", "r_key", "p_run"):
        sym, x = ends[name]
        if len(sym) != hn + 1 or sym[hn] != "H" or sym[A8] != element:
            raise AssertionError(f"{item} {name}: the atom layout is wrong")
        expected = covalent_graph(symbols, sources[name])
        if name == "p_run":
            expected = expected - {(RU, C7)}
        expected = expected | {(C7, hn)} | r_edges(item)
        got = covalent_graph(sym, x)
        if got != expected:
            raise AssertionError(
                f"{item} {name}: graph differs; extra {sorted(got - expected)}, "
                f"missing {sorted(expected - got)}"
            )
        wanted = ((C0, RU, C7, A8),) if name[0] == "r" else ((RU, C1, C0, C7), (C1, C0, C7, A8))
        for atoms in wanted:
            got_deg = abs(chph.dihedral(x, *atoms))
            if abs(got_deg - 180.0) > ANGLE_TOL_DEG:
                raise AssertionError(f"{item} {name}: dihedral {atoms} is {got_deg}")
        low = clearances(sym, x, built_atoms(item, name[0]))
        if low < 1.0:
            raise AssertionError(f"{item} {name}: a built atom's clearance is {low}")

    sym = ends["r_run"][0]
    run = diff_reactant_product(sym, ends["r_run"][1], ends["p_run"][1])
    if _bonds(run) != RUN_BONDS or len(run.bonds) != 3 or _keys(run) != sorted(RUN_GOLDEN):
        raise AssertionError(f"{item}: the run diff is {sorted(_bonds(run))} {_keys(run)}")
    key = diff_reactant_product(sym, ends["r_key"][1], ends["p_key"][1])
    if _bonds(key) != KEY_BONDS or len(key.bonds) != 3 or _keys(key) != sorted(KEY_GOLDEN):
        raise AssertionError(f"{item}: the key diff is {sorted(_bonds(key))} {_keys(key)}")
    electrons = sum(ATOMIC_NUMBERS[s] for s in sym) - CHARGE
    if electrons % 2:
        raise AssertionError(f"{item}: {electrons} electrons at charge {CHARGE}")

    outputs: dict[str, str] = {}
    for name in OUTPUTS:
        s, x = ends[name.removesuffix(".xyz")]
        outputs[name] = mmf.xyz_text(mmf.Atoms(s, x, set()), comment)
    if outputs["p_key.xyz"] != outputs["p_run.xyz"]:
        raise AssertionError("p_key is not a copy of p_run")
    record: dict[str, Any] = {
        "rxn": rxn,
        "sub": "H",
        "c7": c7,
        "step": STEP,
        "bonds": BONDS,
        "charge": CHARGE,
        "multiplicity": MULTIPLICITY,
        "charge_reason": CHARGE_REASON,
        "multiplicity_reason": MULTIPLICITY_REASON,
        "electrons": electrons,
        "hn": hn,
        "eta2_atoms": meta["eta2_atoms"],
        "active_atoms": meta["active_atoms"],
        "frame": FRAME,
        "command": GENERATOR,
        "inputs": inputs,
        "outputs": {n: hashlib.sha256(t.encode()).hexdigest() for n, t in outputs.items()},
    }
    if item == "bn":
        record["ring_turn_deg"] = turns
    outputs["fixture.json"] = json.dumps(record, indent=1, sort_keys=True) + "\n"
    return outputs


def build() -> dict[str, dict[str, str]]:
    """Return every item's output texts by item; raise ``AssertionError`` if a check fails."""
    texts = {n: (REPO / SOURCE / n).read_bytes() for n in INPUTS}
    inputs = {f"{SOURCE}/{n}": hashlib.sha256(texts[n]).hexdigest() for n in INPUTS}
    symbols, r_run = c7me.read_xyz(texts["r_run.xyz"].decode())
    symbols_k, r_key = c7me.read_xyz(texts["r_key.xyz"].decode())
    symbols_p, p_run = c7me.read_xyz(texts["p_run.xyz"].decode())
    meta = json.loads(texts["fixture.json"])
    if not symbols == symbols_k == symbols_p or len(symbols) != 48:
        raise AssertionError("the inputs are not one 48-atom order")
    named = (C0, C1, H2, H3, RU, C7, A8, H9, 29, 40)
    if [symbols[i] for i in named] != ["C", "C", "H", "H", "Ru", "C", "H", "H", "N", "H"]:
        raise AssertionError("atoms 0-3, 6-9, 29 and 40 are not C, C, H, H, Ru, C, H, H, N, H")
    sources = {"r_run": r_run, "r_key": r_key, "p_run": p_run}
    return {item: build_item(item, symbols, sources, meta, inputs) for item in ITEMS}


def main(argv: Sequence[str] | None = None) -> int:
    """Write the three items' ends."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--out", type=Path, default=REPO / DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        items = build()
    except AssertionError as exc:
        print(f"BUILD FAILED: {exc}", file=sys.stderr)
        return 1
    for item, outputs in items.items():
        directory = args.out / ITEMS[item][2] / "fixture"
        directory.mkdir(parents=True, exist_ok=True)
        for name, text in outputs.items():
            (directory / name).write_text(text, encoding="utf-8")
        record = json.loads(outputs["fixture.json"])
        print(
            f"WROTE {record['rxn']} c7={record['c7']} hn={record['hn']} "
            f"electrons={record['electrons']} ring_turn_deg={record.get('ring_turn_deg')}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
