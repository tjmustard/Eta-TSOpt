"""Build Pt(dhpe) + benzene C-H oxidative addition ends (release-0.7.0 slice 29, item 2).

eta-2-C6H6 complex of Pt(dhpe) -> cis-Pt(H)(C6H5)(dhpe), dhpe = H2PCH2CH2PH2. Writes ``r_run``,
``r_key``, ``p_run``, ``p_key`` and ``fixture.json`` under
``research/cores/v0.7.0/measure-r19/pt-arh/fixture/`` (or ``--out DIR``). Everything is built from
SMILES by TS's own rules (slice 08's helpers); only the reaction's identity comes from Reinhold,
McGrady & Perutz, JACS 2004 (doi:10.1021/ja0396908; TJ's ruling (i)): no number, structure or SI.

Atom order in every end: benzene 0-11 (C 0-5, H 6-11), Pt 12, dhpe 13-24 (P13, C14, C15, P16,
H17-H24). No calculator; deterministic.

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
from rdkit import Chem
from rdkit.Chem import AllChem

from eta_tsopt.library import covalent_graph, diff_reactant_product

REPO: Final = Path(__file__).resolve().parents[4]
TOOLS: Final = Path(__file__).resolve().parent
DEFAULT_OUT: Final = "research/cores/v0.7.0/measure-r19/pt-arh/fixture"
OUTPUTS: Final = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz")
RXN: Final = "pt_oa_arh"
COMMENT: Final = f"rxn={RXN} sub=H charge=0 multiplicity=1"
GENERATOR: Final = "uv run python research/cores/v0.7.0/tools/build_pt_arh.py"
C0, C1, H6, PT, P13, P16 = 0, 1, 6, 12, 13, 16
N_ATOMS: Final = 25
REACTION_SOURCE: Final = {
    "doi": "10.1021/ja0396908",
    "taken": "reaction identity only; no number, structure or SI",
    "ruling": "TJ (i), advisor row qitem-20261209223858-7c25fc87",
}
# Measured by the resolver (slice 29 item 2); asserted as sets.
PT_RUN_GOLDEN: Final = frozenset(
    {
        "H_s_cn1--forming:ring3--Pt_sd_cn4@Pt",
        "C_sp3_cn4--breaking:ring3--H_s_cn1@Pt",
        "C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt",
    }
)
PT_KEY_GOLDEN: Final = frozenset(
    {
        "C_sp2_cn3--forming:ring3--Pt_sd_cn2@Pt",
        "H_s_cn1--forming:ring3--Pt_sd_cn2@Pt",
        "C_sp2_cn3--breaking:ring3--H_s_cn1@Pt",
    }
)


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


mmf: Final = _load("make_metal_fixtures")


def dhpe_conformers() -> list[Any]:
    """Return the dhpe conformers (ETKDGv3 at the seed, then MMFF94, as ``protonated()``)."""
    mol = Chem.AddHs(Chem.MolFromSmiles("PCCP"))
    params = AllChem.ETKDGv3()
    params.randomSeed = mmf.FIXTURE_SEED
    ids = list(AllChem.EmbedMultipleConfs(mol, mmf.LIGAND_CONFORMERS, params))
    if not ids:
        raise AssertionError("dhpe: embedding failed")
    AllChem.MMFFOptimizeMoleculeConfs(mol)
    return [mmf._atoms(mol, conf) for conf in ids]


def _bite(x: np.ndarray, metal: int, a: int, b: int) -> float:
    to_a, to_b = mmf.unit(x[a] - x[metal]), mmf.unit(x[b] - x[metal])
    return float(np.degrees(np.arccos(np.clip(to_a @ to_b, -1.0, 1.0))))


def chelate(host: Any, metal: int, away: np.ndarray, across: np.ndarray) -> dict[str, Any]:
    """Attach dhpe to ``host``'s ``metal`` by the slice's rule; return the choice.

    For each conformer and each order (P_a, P_b) with d = |P_b - P_a| below twice the Pt-P radius
    sum r, the site is M + sqrt(r^2 - (d/2)^2) w (M the P-P midpoint, w the unit component normal
    to P_b - P_a of the two lone-pair directions' sum). The conformer moves rigidly: the site onto
    the metal, unit(M - site) onto ``away``, P_b - P_a onto ``across``'s component normal to it.
    The largest clearance against the host wins (Pt-P pairs skipped); ties go to the earlier
    conformer, then the earlier order, with a 1e-9 margin.
    """
    r = mmf.radius_sum(host.sym[metal], "P")
    t1 = mmf.unit(away)
    t2 = mmf.normal_part(across, t1)
    target = np.vstack([t1, t2, np.cross(t1, t2)])
    best: tuple[float, int, tuple[int, int], Any] | None = None
    for k, ligand in enumerate(dhpe_conformers()):
        phosphorus = [i for i, s in enumerate(ligand.sym) if s == "P"]
        lone = {
            i: mmf.unit(ligand.x[i] - ligand.x[ligand.nbrs(i)].mean(axis=0)) for i in phosphorus
        }
        for pa, pb in (tuple(phosphorus), tuple(reversed(phosphorus))):
            axis = ligand.x[pb] - ligand.x[pa]
            d = float(np.linalg.norm(axis))
            if d >= 2 * r:
                continue
            mid = (ligand.x[pa] + ligand.x[pb]) / 2
            w = mmf.normal_part(lone[pa] + lone[pb], mmf.unit(axis))
            site = mid + np.sqrt(r**2 - (d / 2) ** 2) * w
            f1 = mmf.unit(mid - site)
            f2 = mmf.unit(axis)
            source = np.vstack([f1, f2, np.cross(f1, f2)])
            y = host.x[metal] + (ligand.x - site) @ (target.T @ source).T
            score = mmf.clearance(ligand.sym, y, host, {(pa, metal), (pb, metal)})
            if best is None or score > best[0] + 1e-9:
                best = (score, k, (pa, pb), mmf.Atoms(list(ligand.sym), y, set(ligand.bonds)))
    if best is None:
        raise AssertionError("dhpe: no conformer can chelate")
    score, k, (pa, pb), placed = best
    offset = host.add(placed)
    host.bond(metal, offset + pa)
    host.bond(metal, offset + pb)
    return {"conformer": k, "order": [offset + pa, offset + pb], "clearance": score}


def build_ends() -> tuple[Any, Any, Any, dict[str, Any]]:
    """Return (r_run, r_key, p_run) and the dhpe choices."""
    benzene = mmf.organic("c1ccccc1")
    a, b = mmf.eta2_atoms(benzene, 0, 1)
    if (a, b) != (C0, C1):
        raise AssertionError(f"the eta-2 pair is {(a, b)}, not (0, 1)")
    h6 = next(j for j in benzene.nbrs(C0) if benzene.sym[j] == "H")
    if h6 != H6:
        raise AssertionError(f"C0's hydrogen is {h6}, not 6")

    # The reactant: Pt over C0=C1, dhpe away from the contacts.
    where, n = mmf.eta2_place("Pt", benzene, a, b, sigma=False)
    r_run, m, contacts = mmf.complexed(benzene, "Pt", a, b, n, where)
    if m != PT:
        raise AssertionError(f"Pt is atom {m}, not 12")
    to_a, to_b = mmf.unit(r_run.x[a] - r_run.x[m]), mmf.unit(r_run.x[b] - r_run.x[m])
    chosen_r = chelate(r_run, m, -mmf.unit(to_a + to_b), r_run.x[b] - r_run.x[a])
    r_key = mmf.separated(r_run, m, n, contacts)

    # The product, as build_oa_arcl builds its product: Pt at the origin, C0 on +x, the ring
    # normal along +y, H6 on +y, P toward -x and -y.
    ring = list(Chem.MolFromSmiles("c1ccccc1").GetRingInfo().AtomRings()[0])
    e1 = mmf.unit(benzene.x[ring].mean(axis=0) - benzene.x[C0])
    other = next(i for i in benzene.nbrs(C0) if i != H6)
    e2 = mmf.unit(np.cross(e1, benzene.x[other] - benzene.x[C0]))
    frame = np.vstack([e1, e2, np.cross(e1, e2)])
    moved = (benzene.x - benzene.x[C0]) @ frame.T
    moved[:, 0] += mmf.radius_sum("Pt", "C")
    moved[H6] = [0.0, mmf.radius_sum("Pt", "H"), 0.0]
    p = mmf.Atoms(list(benzene.sym), moved, {e for e in benzene.bonds if e != (C0, H6)})
    mp = p.add(mmf.Atoms(["Pt"], np.zeros((1, 3)), set()))
    p.bond(mp, C0)
    p.bond(mp, H6)
    chosen_p = chelate(p, mp, np.array([-1.0, -1.0, 0.0]), np.array([1.0, -1.0, 0.0]))
    # The record names one conformer and one order, so the two ends must agree on them.
    if (chosen_r["conformer"], chosen_r["order"]) != (chosen_p["conformer"], chosen_p["order"]):
        raise AssertionError(f"the ends chose different dhpe placements: {chosen_r}, {chosen_p}")
    dhpe = {
        "conformer": chosen_r["conformer"],
        "order": chosen_r["order"],
        "bite_deg": {
            "r_run": round(_bite(r_run.x, PT, *chosen_r["order"]), 6),
            "p_run": round(_bite(p.x, PT, *chosen_p["order"]), 6),
        },
    }
    return r_run, r_key, p, dhpe


def _bonds(diff: Any) -> set[tuple[tuple[int, ...], str]]:
    return {(tuple(sorted(b.primitive.atoms)), b.action) for b in diff.bonds}


def _keys(diff: Any) -> set[str]:
    return {q.key for q in diff.bonds + diff.angles + diff.dihedrals}


def build() -> tuple[dict[str, str], dict[str, Any]]:
    """Return the output texts by name and the ``fixture.json`` record; raise if a check fails."""
    r_run, r_key, p, dhpe = build_ends()
    for label, atoms in (("r_run", r_run), ("r_key", r_key), ("p_run", p)):
        try:
            atoms.check(f"{RXN}/{label}")
        except RuntimeError as exc:
            raise AssertionError(str(exc)) from exc
    if not r_run.sym == r_key.sym == p.sym or len(p.sym) != N_ATOMS:
        raise AssertionError("the ends do not share one 25-atom order")
    expected = ["C"] * 6 + ["H"] * 6 + ["Pt", "P", "C", "C", "P"] + ["H"] * 8
    if p.sym != expected:
        raise AssertionError(f"the atom order is {p.sym}")

    run = diff_reactant_product(r_run.sym, r_run.x, p.x)
    want_run = {((C0, H6), "breaking"), ((H6, PT), "forming"), ((C1, PT), "breaking")}
    if _bonds(run) != want_run or len(run.bonds) != 3:
        raise AssertionError(f"the run diff bonds are {sorted(_bonds(run))}")
    # "bonds ... with keys": the run diff's bond keys. Its one angle key (H6-Pt12-C1) follows
    # from the three bonds by the diff's own rule, so no set of bond keys alone could equal it.
    if {q.key for q in run.bonds} != PT_RUN_GOLDEN:
        raise AssertionError(f"the run bond keys are {sorted(q.key for q in run.bonds)}")
    key = diff_reactant_product(r_key.sym, r_key.x, p.x)
    want_key = {((C0, PT), "forming"), ((H6, PT), "forming"), ((C0, H6), "breaking")}
    if _bonds(key) != want_key or len(key.bonds) != 3:
        raise AssertionError(f"the key diff bonds are {sorted(_bonds(key))}")
    if _keys(key) != PT_KEY_GOLDEN or key.angles or key.dihedrals:
        raise AssertionError(f"the key keys are {sorted(_keys(key))}")

    outputs: dict[str, str] = {}
    for name, atoms in (("r_key", r_key), ("p_key", p), ("r_run", r_run), ("p_run", p)):
        outputs[f"{name}.xyz"] = mmf.xyz_text(atoms, COMMENT)
    changed = covalent_graph(r_key.sym, r_key.x) ^ covalent_graph(p.sym, p.x)
    record = {
        "rxn": RXN,
        "sub": "H",
        "charge": 0,
        "multiplicity": 1,
        "multiplicity_reason": "Pt(0) to Pt(II), closed shell",
        "eta2_atoms": [C0, C1],
        "active_atoms": sorted({i for edge in changed for i in edge}),
        "command": GENERATOR,
        "outputs": {n: hashlib.sha256(outputs[n].encode()).hexdigest() for n in OUTPUTS},
        "dhpe": dhpe,
        "reaction_source": REACTION_SOURCE,
    }
    outputs["fixture.json"] = json.dumps(record, indent=1, sort_keys=True) + "\n"
    return outputs, record


def main(argv: Sequence[str] | None = None) -> int:
    """Write the Pt(dhpe) + benzene ends."""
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
    print(f"WROTE {RXN} dhpe={json.dumps(record['dhpe'], sort_keys=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
