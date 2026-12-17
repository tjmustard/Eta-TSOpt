"""Build the Ru gate item's ends with C7 as CHPh in the [2+2] orientation (slice 29, item 1).

Reads ``tests/data/metal/ru_22_form/H/`` (never edited) and writes ``r_run``, ``r_key``,
``p_run``, ``p_key`` and ``fixture.json`` under
``research/cores/v0.7.0/measure-r19/ru-chph/fixture/`` (or ``--out DIR``). Atom 8 becomes the
phenyl's ipso carbon; the other five ring carbons are appended as atoms 48 to 52 and their
hydrogens as 53 to 57 (carbon 48 + k carries hydrogen 53 + k). Atoms 0 to 47 keep their indices.

In the reactant ends the carbene's substituent plane is turned perpendicular to the Ru6-C7-C0
plane (the [2+2] orientation: C0-Ru6-C7-C8 at +-90 degrees, the sign the product's signed volume
picks), with the ring in the carbene plane. In the product the phenyl is anti to the NHC (slice
24's rule) and the ring is turned to its largest clearance. No calculator; deterministic.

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
DEFAULT_OUT: Final = "research/cores/v0.7.0/measure-r19/ru-chph/fixture"
INPUTS: Final = ("r_run.xyz", "r_key.xyz", "p_run.xyz", "fixture.json")
OUTPUTS: Final = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz")
COMMENT: Final = "rxn=ru_22_form sub=H c7=CHPh c7_orient=2+2 charge=0 multiplicity=1"
GENERATOR: Final = "uv run python research/cores/v0.7.0/tools/build_ru_chph.py"
C0, RU, C7, C8, H9 = 0, 6, 7, 8, 9
RING: Final = (48, 49, 50, 51, 52)
RING_H: Final = (53, 54, 55, 56, 57)
PHENYL: Final = (C8, *RING, *RING_H)
TARGETS: Final = (90.0, -90.0)
ANGLE_TOL_DEG: Final = 1e-6


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


c7me: Final = _load("build_ru_c7me")
mmf: Final = _load("make_metal_fixtures")


def dihedral(x: np.ndarray, a: int, b: int, c: int, d: int) -> float:
    """Return the dihedral a-b-c-d in degrees, in (-180, 180]."""
    b0, b1, b2 = x[a] - x[b], x[c] - x[b], x[d] - x[c]
    n1 = b1 / np.linalg.norm(b1)
    v = b0 - (b0 @ n1) * n1
    w = b2 - (b2 @ n1) * n1
    return float(np.degrees(np.arctan2(np.cross(n1, v) @ w, v @ w)))


def phenyl_template() -> tuple[np.ndarray, dict[int, int]]:
    """Return benzene's positions and each ring carbon's hydrogen (ring atom 0 is the ipso)."""
    benzene = mmf.organic("c1ccccc1")
    hydrogen = {k: next(j for j in benzene.nbrs(k) if benzene.sym[j] == "H") for k in range(6)}
    if benzene.sym[:6] != ["C"] * 6 or [k for k in benzene.nbrs(0) if k < 6] != [1, 5]:
        raise AssertionError("benzene's ring atoms are not 0-5 in ring order")
    return benzene.x, hydrogen


def place_phenyl(x: np.ndarray, u: np.ndarray, e: np.ndarray) -> np.ndarray:
    """Return atoms 48-57: the phenyl placed rigidly with its ipso at C8.

    The ipso -> para axis lies along ``u`` and the in-plane direction ipso -> ring atom 1 (its
    component normal to the axis) along ``e``.
    """
    ring, hydrogen = phenyl_template()
    a = mmf.unit(ring[3] - ring[0])
    b = mmf.normal_part(ring[1] - ring[0], a)
    source = np.vstack([a, b, np.cross(a, b)])
    target = np.vstack([u, e, np.cross(u, e)])
    turn = target.T @ source
    order = [1, 2, 3, 4, 5] + [hydrogen[k] for k in (1, 2, 3, 4, 5)]
    return np.asarray(x[C8] + (ring[order] - ring[0]) @ turn.T)


def substitute(x: np.ndarray, symbols: list[str], e: np.ndarray) -> tuple[list[str], np.ndarray]:
    """Return the 58-atom end with C8 already placed in ``x``: the phenyl appended."""
    u = mmf.unit(x[C8] - x[C7])
    out = list(symbols)
    out[C8] = "C"
    return out + ["C"] * 5 + ["H"] * 5, np.vstack([x, place_phenyl(x, u, e)])


def turn_carbene(x: np.ndarray, target: float) -> np.ndarray:
    """Return ``x`` with {H8, H9} turned rigidly about Ru6-C7 so C0-Ru6-C7-H8 is ``target``."""
    out = x.copy()
    angle = np.radians(target - dihedral(x, C0, RU, C7, C8))
    turn = mmf.rotation(x[C7] - x[RU], angle)
    out[[C8, H9]] = x[C7] + (x[[C8, H9]] - x[C7]) @ turn.T
    return out


def reactant(x: np.ndarray, symbols: list[str], target: float) -> tuple[list[str], np.ndarray]:
    """Return a reactant end in the [2+2] orientation at ``target`` (ring in the carbene plane)."""
    y = turn_carbene(x, target)
    y[C8] = y[C7] + mmf.radius_sum("C", "C") * mmf.unit(y[C8] - y[C7])
    u = mmf.unit(y[C8] - y[C7])
    return substitute(y, symbols, mmf.normal_part(y[RU] - y[C7], u))


def product(
    x: np.ndarray, symbols: list[str], anti: int, syn: int
) -> tuple[list[str], np.ndarray, int]:
    """Return the product end (phenyl at the anti site, H9 at the syn site) and the ring turn."""
    y = x.copy()
    y[C8] = y[C7] + mmf.radius_sum("C", "C") * mmf.unit(x[anti] - x[C7])
    y[H9] = x[syn]
    u = mmf.unit(y[C8] - y[C7])
    reference = np.array([1.0, 0.0, 0.0]) if abs(u[2]) >= 0.9 else np.array([0.0, 0.0, 1.0])
    e1 = mmf.unit(np.cross(u, reference))
    e2 = np.cross(u, e1)
    others = [i for i in range(len(symbols)) if i != C8]
    host = mmf.Atoms([symbols[i] for i in others], y[others], set())
    best: tuple[float, int, tuple[list[str], np.ndarray]] | None = None
    for phi in range(180):
        e = np.cos(np.radians(phi)) * e1 + np.sin(np.radians(phi)) * e2
        sym, z = substitute(y, symbols, e)
        score = mmf.clearance(sym[48:], z[48:], host, set())
        if best is None or score > best[0] + 1e-9:
            best = (score, phi, (sym, z))
    assert best is not None
    return best[2][0], best[2][1], best[1]


def phenyl_clearance(symbols: list[str], x: np.ndarray) -> float:
    """Return the clearance of {8, 48-57} against every other atom except C7."""
    others = [i for i in range(len(symbols)) if i not in PHENYL and i != C7]
    host = mmf.Atoms([symbols[i] for i in others], x[others], set())
    return float(mmf.clearance([symbols[i] for i in PHENYL], x[list(PHENYL)], host, set()))


def phenyl_edges() -> set[tuple[int, int]]:
    """Return the 11 phenyl edges: the ring 8-48-49-50-51-52-8 and each C-H."""
    ring = [C8, *RING, C8]
    edges = {(min(a, b), max(a, b)) for a, b in zip(ring, ring[1:], strict=False)}
    return edges | set(zip(RING, RING_H, strict=True))


def build() -> tuple[dict[str, str], dict[str, Any]]:
    """Return the output texts by name and the ``fixture.json`` record; raise if a check fails."""
    texts = {n: (REPO / SOURCE / n).read_bytes() for n in INPUTS}
    inputs = {f"{SOURCE}/{n}": hashlib.sha256(texts[n]).hexdigest() for n in INPUTS}
    symbols, r_run = c7me.read_xyz(texts["r_run.xyz"].decode())
    symbols_k, r_key = c7me.read_xyz(texts["r_key.xyz"].decode())
    symbols_p, p_run = c7me.read_xyz(texts["p_run.xyz"].decode())
    meta = json.loads(texts["fixture.json"])
    if not symbols == symbols_k == symbols_p or len(symbols) != 48:
        raise AssertionError("the inputs are not one 48-atom order")
    if [symbols[i] for i in (C0, RU, C7, C8, H9)] != ["C", "Ru", "C", "H", "H"]:
        raise AssertionError("atoms 0, 6, 7, 8 and 9 are not C, Ru, C, H and H")

    # The stereo: slice 24's rule, re-derived (the anti site is the H farther from C16).
    c16 = c7me.carbene(symbols, p_run)
    distance = {h: float(np.linalg.norm(p_run[h] - p_run[c16])) for h in (C8, H9)}
    anti, syn = (H9, C8) if distance[H9] > distance[C8] else (C8, H9)
    if (anti, syn) != (9, 8):
        raise AssertionError(f"the anti site is H{anti}, not H9")

    ends: dict[str, tuple[list[str], np.ndarray]] = {}
    sym_p, x_p, ring_turn = product(p_run, symbols, anti, syn)
    ends["p_run"] = ends["p_key"] = (sym_p, x_p)
    p_volume = c7me.volume(x_p, C7, RU, C8)

    # The target: the one of +-90 whose reactant signed volume has the product's sign.
    signs = {t: c7me.volume(reactant(r_run, symbols, t)[1], C7, RU, C8) for t in TARGETS}
    matching = [t for t, v in signs.items() if v * p_volume > 0]
    if len(matching) != 1:
        raise AssertionError(f"signed volumes {signs} against the product's {p_volume}")
    target = matching[0]
    start_deg = {}
    for name, x in (("r_run", r_run), ("r_key", r_key)):
        start_deg[name] = dihedral(x, C0, RU, C7, C8)
        ends[name] = reactant(x, symbols, target)

    volumes = {n: c7me.volume(ends[n][1], C7, RU, C8) for n in ("r_run", "r_key", "p_run")}
    if any(v * p_volume <= 0 for v in volumes.values()):
        raise AssertionError(f"the signed volumes {volumes} do not share the product's sign")
    for name in ("r_run", "r_key"):
        x = ends[name][1]
        checks = (
            (dihedral(x, C0, RU, C7, C8), target),
            (dihedral(x, C0, RU, C7, H9), -target),
            (dihedral(x, RU, C7, C8, RING[0]), 0.0),
        )
        for got, want in checks:
            if abs((got - want + 180.0) % 360.0 - 180.0) > ANGLE_TOL_DEG:
                raise AssertionError(f"{name}: a dihedral is {got}, not {want}")

    sources = {"r_run": r_run, "r_key": r_key, "p_run": p_run, "p_key": p_run}
    for name, (sym, x) in ends.items():
        expected = covalent_graph(symbols, sources[name]) | phenyl_edges()
        if covalent_graph(sym, x) != expected:
            raise AssertionError(f"{name}: the covalent graph is not <H>'s plus the phenyl")
        if phenyl_clearance(sym, x) < 1.0:
            raise AssertionError(f"{name}: the phenyl's clearance is below 1.0")

    def keys(diff: Any) -> list[str]:
        return sorted(p.key for p in diff.bonds + diff.angles + diff.dihedrals)

    run = diff_reactant_product(ends["r_run"][0], ends["r_run"][1], ends["p_run"][1])
    bonds = {(tuple(sorted(b.primitive.atoms)), b.action) for b in run.bonds}
    if bonds != {((C0, C7), "forming"), ((C0, RU), "breaking")} or len(run.bonds) != 2:
        raise AssertionError(f"the run diff bonds are {sorted(bonds)}")
    if keys(run) != sorted(c7me.RUN_GOLDEN):
        raise AssertionError(f"the run keys are {keys(run)}")
    key = diff_reactant_product(ends["r_key"][0], ends["r_key"][1], ends["p_key"][1])
    if keys(key) != sorted(c7me.KEY_GOLDEN):
        raise AssertionError(f"the key keys are {keys(key)}")

    outputs: dict[str, str] = {}
    for name in OUTPUTS:
        sym, x = ends[name.removesuffix(".xyz")]
        outputs[name] = mmf.xyz_text(mmf.Atoms(sym, x, set()), COMMENT)
    if outputs["p_key.xyz"] != outputs["p_run.xyz"]:
        raise AssertionError("p_key is not a copy of p_run")
    record = {
        "rxn": "ru_22_form",
        "sub": "H",
        "c7": "CHPh",
        "c7_orient": "2+2",
        "charge": meta["charge"],
        "multiplicity": meta["multiplicity"],
        "multiplicity_reason": meta["multiplicity_reason"],
        "eta2_atoms": meta["eta2_atoms"],
        "active_atoms": meta["active_atoms"],
        "command": GENERATOR,
        "inputs": inputs,
        "outputs": {n: hashlib.sha256(t.encode()).hexdigest() for n, t in outputs.items()},
        "stereo": {
            "rule": "phenyl anti to the NHC in the product",
            "carbene": c16,
            "anti_from_h": anti,
            "syn_from_h": syn,
        },
        "orientation": {
            "rotated": [C8, H9],
            "axis": [RU, C7],
            "dihedral": [C0, RU, C7, C8],
            "target_deg": target,
            "start_deg": {n: round(v, 6) for n, v in start_deg.items()},
            "signed_volume": {n: round(v, 6) for n, v in volumes.items()},
            "ring_plane": "carbene plane (Ru6, C7, C8)",
        },
        "ring_turn_deg": ring_turn,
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
    orientation = record["orientation"]
    print(
        f"WROTE ru_22_form c7=CHPh target_deg={orientation['target_deg']} "
        f"ring_turn_deg={record['ring_turn_deg']} stereo={json.dumps(record['stereo'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
