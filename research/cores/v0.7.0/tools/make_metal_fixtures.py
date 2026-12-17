"""Write the metal fixtures and own-GFN2 held-outs (release-0.7.0 slice 08).

``--rxn <rxn> [--sub <sub>...] --out DIR`` writes ``DIR/<rxn>/<sub>/{r_key,p_key,r_run,p_run}.xyz``
and ``fixture.json``. Without ``--sub`` the five panel substituents are written. ``--sub heldout``
writes the type's held-out into ``DIR/<family>/``. Angstrom; deterministic; no GFN2.

Every length is a construction rule, not a chemical value:

- organic pieces: RDKit ETKDGv3 (``FIXTURE_SEED``) and MMFF94; metal and forming contacts at the
  covalent radius sums; the eta-2 placement of the slice SPEC, item 1;
- ``r_key``: ``r_run`` with the metal fragment moved ``SEPARATION_ANG`` along the eta-2 normal;
- ancillary ligands: donor at the radius sum along a stated direction, turned about that bond in
  whole degrees to the largest smallest distance / bond-limit ratio. The NHC and the thione ligand
  also choose among ``LIGAND_CONFORMERS`` seeded conformers by that ratio; their vacant site is the
  donor proton of the protonated ligand (RDKit has no metal);
- ``rh_52_re``: the metallacycle is embedded with an SiH2 surrogate, which Rh replaces;
- ``ru_22_form`` product: a planar ruthenacyclobutane whose two diagonals sit at the same multiple
  of their bond limits (the SPEC item 5 rule), tetrahedral substituents.

The tool asserts that every geometry's covalent graph is exactly the intended one.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import numpy as np
from numpy.typing import NDArray
from rdkit import Chem
from rdkit.Chem import AllChem

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.library.matcher import covalent_graph

FIXTURE_SEED: Final = 20261207
SEPARATION_ANG: Final = 4.0
LIGAND_CONFORMERS: Final = 40
PANEL: Final = ("H", "Me", "OMe", "F", "CF3")
GENERATOR: Final = "research/cores/v0.7.0/tools/make_metal_fixtures.py"
HELDOUT: Final = "heldout"
NO_HELDOUT: Final = frozenset({"pd_oa_arbr", "pd_oa_ari", "pd_re_arar", "pd_re_arn"})

# Para substituent on an aryl, as the SMILES of the para carbon.
_PARA: Final = {"H": "c", "Me": "c(C)", "OMe": "c(OC)", "F": "c(F)", "CF3": "c(C(F)(F)F)"}
# ru_22_form's olefin CH2=CH-R: Cbeta is atom 0, Calpha (it bonds Ru) atom 1.
_OLEFIN: Final = {"H": "C=C", "Me": "C=CC", "OMe": "C=CCOC", "F": "C=CCF", "CF3": "C=CCC(F)(F)F"}
# The protonated forms of TS_trans's ligands (N-aryl -> methyl on the NHC); the mapped H marks the
# site Ru takes.
_NHC: Final = "CN1CC[N+](C)=C1"
_S_LIGAND: Final = "[SH]c1[nH]cc[n+]1Cn1cc[nH]c1=S"

RXNS: Final = {
    "pd_oa_arcl": ("pd", "Pd", 0, 1, "Pd(0) to Pd(II), closed shell"),
    "pd_oa_arbr": ("pd", "Pd", 0, 1, "Pd(0) to Pd(II), closed shell"),
    "pd_oa_ari": ("pd", "Pd", 0, 1, "Pd(0) to Pd(II), closed shell"),
    "pd_re_arar": ("pd", "Pd", 0, 1, "Pd(II) to Pd(0), closed shell"),
    "pd_re_arn": ("pd", "Pd", 0, 1, "Pd(II) to Pd(0), closed shell"),
    "ni_oa_arcl": ("ni", "Ni", 0, 1, "closed shell; spin_check.py applies the Ni spin rule"),
    "pt_oa_sih": ("ptir", "Pt", 0, 1, "Pt(0) to Pt(II), closed shell"),
    "rh_52_re": ("rh", "Rh", 0, 1, "neutral Rh(III) to Rh(I), closed shell"),
    "ru_22_form": ("ru", "Ru", 0, 1, "eta case.yaml: neutral singlet"),
}

Coords = NDArray[np.float64]
Edge = tuple[int, int]


def unit(v: Coords) -> Coords:
    """Return ``v`` over its norm."""
    return np.asarray(v / np.linalg.norm(v), dtype=np.float64)


def normal_part(v: Coords, axis: Coords) -> Coords:
    """Return the unit component of ``v`` normal to the unit vector ``axis``."""
    return unit(v - (v @ axis) * axis)


def radius_sum(a: str, b: str) -> float:
    """Return the covalent radius sum of two elements."""
    return COVALENT_RADII_ANG[a] + COVALENT_RADII_ANG[b]


def rotation(axis: Coords, angle: float) -> Coords:
    """Return the matrix of a right-handed rotation by ``angle`` (radians) about ``axis``."""
    x, y, z = unit(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]], dtype=np.float64)
    return np.asarray(np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k))


def rotation_onto(v: Coords, target: Coords) -> Coords:
    """Return the minimal rotation taking the direction of ``v`` onto that of ``target``."""
    a, b = unit(v), unit(target)
    c = np.cross(a, b)
    s = float(np.linalg.norm(c))
    if s < 1e-9:
        if a @ b > 0:
            return np.eye(3)
        helper = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
        return rotation(normal_part(helper, a), np.pi)
    return rotation(c / s, float(np.arctan2(s, a @ b)))


class Atoms:
    """Symbols, positions and intended bonds of a set of atoms."""

    def __init__(self, symbols: list[str], x: Coords, bonds: set[Edge]) -> None:
        """Hold ``x`` as an (N, 3) array."""
        self.sym = symbols
        self.x = np.asarray(x, dtype=np.float64).reshape(len(symbols), 3)
        self.bonds = bonds

    def copy(self) -> "Atoms":
        """Return an independent copy."""
        return Atoms(list(self.sym), self.x.copy(), set(self.bonds))

    def nbrs(self, a: int) -> list[int]:
        """Return the bonded neighbours of atom ``a``, sorted."""
        return sorted(j if i == a else i for i, j in self.bonds if a in (i, j))

    def bond(self, i: int, j: int) -> None:
        """Add the intended bond (i, j)."""
        self.bonds.add((min(i, j), max(i, j)))

    def add(self, other: "Atoms") -> int:
        """Append ``other`` and return the index of its first atom."""
        n = len(self.sym)
        self.sym += other.sym
        self.x = np.vstack([self.x, other.x])
        self.bonds |= {(i + n, j + n) for i, j in other.bonds}
        return n

    def subset(self, keep: Sequence[int]) -> "Atoms":
        """Return the atoms ``keep`` in that order with the bonds among them."""
        new = {old: k for k, old in enumerate(keep)}
        bonds = {
            (min(new[i], new[j]), max(new[i], new[j]))
            for i, j in self.bonds
            if i in new and j in new
        }
        return Atoms([self.sym[i] for i in keep], self.x[list(keep)], bonds)

    def check(self, what: str) -> None:
        """Raise unless the covalent graph of the positions is the intended one."""
        got = covalent_graph(self.sym, self.x)
        if got != self.bonds:
            name = [f"{s}{i}" for i, s in enumerate(self.sym)]
            extra = [(name[i], name[j]) for i, j in sorted(got - self.bonds)]
            missing = [(name[i], name[j]) for i, j in sorted(self.bonds - got)]
            raise RuntimeError(f"{what}: graph differs; extra {extra}, missing {missing}")


def _atoms(mol: Chem.Mol, conf: int = -1) -> Atoms:
    """Return the atoms, positions and bonds of one conformer."""
    bonds = {
        (min(a, b), max(a, b))
        for a, b in ((b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds())
    }
    symbols = [a.GetSymbol() for a in mol.GetAtoms()]
    return Atoms(symbols, mol.GetConformer(conf).GetPositions(), bonds)


def from_mol(mol: Chem.Mol) -> Atoms:
    """Embed an explicit-H RDKit molecule (ETKDGv3 at the seed, then MMFF94)."""
    params = AllChem.ETKDGv3()
    params.randomSeed = FIXTURE_SEED
    if AllChem.EmbedMolecule(mol, params) != 0:
        raise RuntimeError(f"embedding {Chem.MolToSmiles(mol)} failed")
    AllChem.MMFFOptimizeMolecule(mol)
    return _atoms(mol)


def organic(smiles: str) -> Atoms:
    """Embed the molecule of a SMILES string with explicit hydrogens."""
    return from_mol(Chem.AddHs(Chem.MolFromSmiles(smiles)))


def clearance(sym_a: list[str], x_a: Coords, other: Atoms, skip: set[Edge]) -> float:
    """Return the smallest distance / bond-limit ratio of atoms ``a`` to ``other``'s atoms.

    ``skip`` holds the (index in a, index in other) pairs that are meant to be bonded.
    """
    ra = np.array([COVALENT_RADII_ANG[s] for s in sym_a])
    rb = np.array([COVALENT_RADII_ANG[s] for s in other.sym])
    d = np.linalg.norm(x_a[:, None, :] - other.x[None, :, :], axis=2)
    ratio = d / (COVALENT_FACTOR * (ra[:, None] + rb[None, :]))
    for i, j in skip:
        ratio[i, j] = np.inf
    return float(ratio.min())


def attach(
    host: Atoms, centre: int, groups: Sequence[tuple[Atoms, Coords]], donor: int, where: Coords
) -> None:
    """Bond a group's atom ``donor`` to ``host``'s ``centre`` at ``where``.

    ``groups`` holds conformers, each with the direction, from the donor, of the site the centre
    takes. The conformer and the turn about the new bond (whole degrees) with the largest
    clearance win; ties go to the earlier conformer, then the smaller angle.
    """
    axis = unit(where - host.x[centre])
    turns = [rotation(axis, np.radians(phi)) for phi in range(360)]
    best: tuple[float, Atoms] | None = None
    for group, vacancy in groups:
        x = (group.x - group.x[donor]) @ rotation_onto(vacancy, -axis).T
        for turn in turns if len(group.sym) > 1 else turns[:1]:
            y = where + x @ turn.T
            score = clearance(group.sym, y, host, {(donor, centre)})
            if best is None or score > best[0] + 1e-9:
                best = (score, Atoms(group.sym, y, group.bonds))
    assert best is not None
    offset = host.add(best[1])
    host.bond(centre, offset + donor)


def protonated(kind: str) -> tuple[list[tuple[Atoms, Coords]], int]:
    """Return the conformers of the NHC or the thione-S ligand and the donor's index.

    ``LIGAND_CONFORMERS`` conformers of the protonated ligand are embedded at the seed; the proton
    on the donor marks the site Ru takes and is then removed.
    """
    mol = Chem.AddHs(Chem.MolFromSmiles(_NHC if kind == "NHC" else _S_LIGAND))
    params = AllChem.ETKDGv3()
    params.randomSeed = FIXTURE_SEED
    ids = list(AllChem.EmbedMultipleConfs(mol, LIGAND_CONFORMERS, params))
    if not ids:
        raise RuntimeError(f"{kind}: embedding failed")
    AllChem.MMFFOptimizeMoleculeConfs(mol)
    if kind == "NHC":
        donor = next(
            a.GetIdx()
            for a in mol.GetAtoms()
            if a.GetSymbol() == "C" and sum(n.GetSymbol() == "N" for n in a.GetNeighbors()) == 2
        )
    else:
        donor = next(
            a.GetIdx()
            for a in mol.GetAtoms()
            if a.GetSymbol() == "S" and any(n.GetSymbol() == "H" for n in a.GetNeighbors())
        )
    proton = next(
        n.GetIdx() for n in mol.GetAtomWithIdx(donor).GetNeighbors() if n.GetSymbol() == "H"
    )
    keep = [i for i in range(mol.GetNumAtoms()) if i != proton]
    groups = []
    for conf in ids:
        full = _atoms(mol, conf)
        groups.append((full.subset(keep), full.x[proton] - full.x[donor]))
    return groups, keep.index(donor)


def ligand(host: Atoms, metal: int, kind: str, direction: Coords) -> None:
    """Attach one ancillary ligand to ``metal`` along ``direction``."""
    if kind == "Cl":
        group, donor, vac = Atoms(["Cl"], np.zeros((1, 3)), set()), 0, np.array([1.0, 0, 0])
    elif kind == "CO":
        group, donor = organic("[C-]#[O+]"), 0
        vac = group.x[0] - group.x[1]
    elif kind == "PH3":
        group, donor = organic("P"), 0
        vac = group.x[0] - group.x[1:].mean(axis=0)
    if kind in ("NHC", "S"):
        groups, donor = protonated(kind)
    else:
        groups = [(group, vac)]
    element = groups[0][0].sym[donor]
    where = host.x[metal] + radius_sum(host.sym[metal], element) * unit(direction)
    attach(host, metal, groups, donor, where)


def phosphines(host: Atoms, metal: int, a: int, b: int) -> None:
    """Attach two PH3 at 60 degrees from the bisector away from the contacts to A and B."""
    to_a, to_b = unit(host.x[a] - host.x[metal]), unit(host.x[b] - host.x[metal])
    away = -unit(to_a + to_b)
    across = normal_part(host.x[b] - host.x[a], away)
    for sign in (1.0, -1.0):
        ligand(host, metal, "PH3", 0.5 * away + sign * np.sqrt(0.75) * across)


def eta2_atoms(sub: Atoms, p: int, q: int) -> tuple[int, int]:
    """Order an eta-2 pair as (A, B): A has more heavy neighbours (ties: the lower index)."""
    heavy = {i: sum(sub.sym[j] != "H" for j in sub.nbrs(i)) for i in (p, q)}
    a, b = sorted((p, q), key=lambda i: (-heavy[i], i))
    return a, b


def eta2_place(metal: str, sub: Atoms, a: int, b: int, *, sigma: bool) -> tuple[Coords, Coords]:
    """Return the metal position over the pair (A, B) and the unit normal ``n`` (SPEC item 1)."""
    x = sub.x
    d = float(np.linalg.norm(x[b] - x[a]))
    u = (x[b] - x[a]) / d
    ra, rb = radius_sum(metal, sub.sym[a]), radius_sum(metal, sub.sym[b])
    along = (ra**2 - rb**2 + d**2) / (2 * d)
    height = np.sqrt(ra**2 - along**2)
    others = sub.subset([i for i in range(len(sub.sym)) if i not in (a, b)])
    third = [i for i in sub.nbrs(a) if i != b]
    if sigma:
        if third:
            n0 = normal_part(x[a] - x[third[0]], u)
        else:
            helper = np.array([1.0, 0, 0]) if abs(u[0]) < 0.9 else np.array([0, 1.0, 0])
            n0 = normal_part(helper, u)
        normals = [rotation(u, np.radians(phi)) @ n0 for phi in range(360)]
    else:
        face = unit(np.cross(x[b] - x[a], x[third[0]] - x[a]))
        normals = [face, -face]
    best: tuple[float, Coords, Coords] | None = None
    for n in normals:
        m = x[a] + along * u + height * n
        score = clearance([metal], m[None, :], others, set())
        if best is None or score > best[0] + 1e-12:
            best = (score, m, n)
    assert best is not None
    return best[1], best[2]


def separated(atoms: Atoms, first_metal_atom: int, n: Coords, broken: set[Edge]) -> Atoms:
    """Move the metal fragment ``SEPARATION_ANG`` along ``n`` and drop its substrate contacts."""
    out = atoms.copy()
    out.x[first_metal_atom:] += SEPARATION_ANG * n
    out.bonds -= broken
    return out


def complexed(
    sub: Atoms,
    metal: str,
    a: int,
    b: int,
    n: Coords,
    where: Coords,
    captured: Sequence[int] = (),
) -> tuple[Atoms, int, set[Edge]]:
    """Return substrate plus the bare metal, the metal's index and its substrate contacts."""
    out = sub.copy()
    m = out.add(Atoms([metal], where[None, :], set()))
    contacts = {(min(i, m), max(i, m)) for i in (a, b, *captured)}
    out.bonds |= contacts
    return out, m, contacts


def aryl_smiles(prefix: str, sub: str) -> str:
    """Return ``prefix`` on a para-substituted benzene ring."""
    return f"{prefix}c1cc{_PARA[sub]}cc1"


def build_oa_arcl(
    metal: str, sub: str, halide: str = "Cl"
) -> tuple[Atoms, Atoms, Atoms, list[int]]:
    """M(PH3)2 + ArX -> cis-M(Ar)(X)(PH3)2, X = Cl, Br or I; (r_run, r_key, p, eta2 atoms)."""
    smiles = "Clc1ncccc1" if sub == HELDOUT else aryl_smiles(halide, sub)
    arx = organic(smiles)
    cl = arx.sym.index(halide)
    ipso = arx.nbrs(cl)[0]
    ortho = min(i for i in arx.nbrs(ipso) if arx.sym[i] == "C")
    a, b = eta2_atoms(arx, ipso, ortho)
    where, n = eta2_place(metal, arx, a, b, sigma=False)
    captured = [cl] if metal == "Pd" else []
    r_run, m, contacts = complexed(arx, metal, a, b, n, where, captured)
    phosphines(r_run, m, a, b)
    r_key = separated(r_run, m, n, contacts)

    # Product: M at the origin, C_ipso on +x, the ring normal along +y, Cl on +y, P on -x and -y.
    keep = [i for i in range(len(arx.sym)) if i != cl]
    # Heavy atoms keep their SMILES indices in the explicit-H molecule.
    ring = list(Chem.MolFromSmiles(smiles).GetRingInfo().AtomRings()[0])
    centroid = arx.x[ring].mean(axis=0)
    e1 = unit(centroid - arx.x[ipso])
    other = next(i for i in arx.nbrs(ipso) if i != cl)
    e2 = unit(np.cross(e1, arx.x[other] - arx.x[ipso]))
    frame = np.vstack([e1, e2, np.cross(e1, e2)])
    moved = (arx.x - arx.x[ipso]) @ frame.T
    moved[:, 0] += radius_sum(metal, "C")
    moved[cl] = [0.0, radius_sum(metal, halide), 0.0]
    p = Atoms(list(arx.sym), moved, {e for e in arx.bonds if set(e) <= set(keep)})
    m = p.add(Atoms([metal], np.zeros((1, 3)), set()))
    p.bond(m, ipso)
    p.bond(m, cl)
    for direction in ([-1.0, 0, 0], [0, -1.0, 0]):
        ligand(p, m, "PH3", np.array(direction))
    return r_run, r_key, p, [a, b]


def _fragment(atoms: Atoms, start: int, cut: Edge) -> list[int]:
    """Return the sorted atoms bonded to ``start`` once the bond ``cut`` is removed."""
    seen, stack = {start}, [start]
    while stack:
        i = stack.pop()
        for j in atoms.nbrs(i):
            if j not in seen and {i, j} != set(cut):
                seen.add(j)
                stack.append(j)
    return sorted(seen)


def build_pd_re(prefix: str, a: int, b: int, sub: str) -> tuple[Atoms, Atoms, Atoms, None]:
    """cis-Pd(Ar)(X)(PH3)2 -> Ar-X + Pd(PH3)2; the key reactant is the run reactant.

    ``prefix`` and ``sub`` make the SMILES of Ar-X (X written first), whose ring atom ``a`` is
    Ar's ipso carbon and whose atom ``b`` is X's donor. Ar-X is embedded once; the complex is
    its two fragments (the bond a-b cut) placed on Pd at the radius sums, Ar on +x and X on +y,
    each turned about its Pd bond to the whole degree with the most clearance, then PH3 on -x and
    -y. The product keeps the embedded Ar-X and puts Pd(PH3)2 ``SEPARATION_ANG`` along the ring
    normal at Ar's ipso carbon, from the a-b midpoint. Atom order: Pd, Ar, X, the phosphines.
    """
    arx = organic(aryl_smiles(prefix, sub))
    cut = (min(a, b), max(a, b))
    ar_ids, x_ids = _fragment(arx, a, cut), _fragment(arx, b, cut)
    metal = "Pd"
    r = Atoms([metal], np.zeros((1, 3)), set())
    for ids, donor, other, direction in (
        (ar_ids, a, b, np.array([1.0, 0, 0])),
        (x_ids, b, a, np.array([0, 1.0, 0])),
    ):
        part = arx.subset(ids)
        where = radius_sum(metal, arx.sym[donor]) * direction
        attach(r, 0, [(part, arx.x[other] - arx.x[donor])], ids.index(donor), where)
    for direction in ([-1.0, 0, 0], [0, -1.0, 0]):
        ligand(r, 0, "PH3", np.array(direction))

    ring = [n for n in arx.nbrs(a) if n in ar_ids]
    normal = unit(np.cross(arx.x[ring[0]] - arx.x[a], arx.x[ring[1]] - arx.x[a]))
    mid = (arx.x[a] + arx.x[b]) / 2
    axis = unit(arx.x[b] - arx.x[a])
    p = Atoms([metal], (mid + SEPARATION_ANG * normal)[None, :], set())
    p.add(arx.subset([*ar_ids, *x_ids]))
    for sign in (1.0, -1.0):
        ligand(p, 0, "PH3", sign * normal_part(axis, normal))
    return r, r, p, None


def build_pt_oa_sih(sub: str) -> tuple[Atoms, Atoms, Atoms, list[int]]:
    """Pt(PH3)2 + H-SiR3 -> cis-Pt(H)(SiR3)(PH3)2; returns (r_run, r_key, p, eta2 atoms)."""
    silane = organic("[SiH](Cl)(Cl)Cl" if sub == HELDOUT else aryl_smiles("[SiH3]", sub))
    si = silane.sym.index("Si")
    h = min(i for i in silane.nbrs(si) if silane.sym[i] == "H")
    where, n = eta2_place("Pt", silane, si, h, sigma=True)
    u = unit(silane.x[h] - silane.x[si])
    r_run, m, contacts = complexed(silane, "Pt", si, h, n, where)
    phosphines(r_run, m, si, h)
    r_key = separated(r_run, m, n, contacts)

    # Product: Pt at the origin, Si on +x with its vacancy toward Pt, H on +y, P on -x and -y.
    x = (silane.x - silane.x[si]) @ rotation_onto(u, np.array([-1.0, 0, 0])).T
    third = next(i for i in silane.nbrs(si) if i != h)
    x = x @ rotation(np.array([1.0, 0, 0]), float(np.arctan2(x[third, 1], x[third, 2]))).T
    x[:, 0] += radius_sum("Pt", "Si")
    x[h] = [0.0, radius_sum("Pt", "H"), 0.0]
    p = Atoms(list(silane.sym), x, {e for e in silane.bonds if h not in e})
    m = p.add(Atoms(["Pt"], np.zeros((1, 3)), set()))
    p.bond(m, si)
    p.bond(m, h)
    for direction in ([-1.0, 0, 0], [0, -1.0, 0]):
        ligand(p, m, "PH3", np.array(direction))
    return r_run, r_key, p, [si, h]


def build_rh_52_re(sub: str) -> tuple[Atoms, Atoms, Atoms, None]:
    """RhCl(CO)(C7 chain) -> RhCl(CO) + cycloheptadiene; the key reactant is the run reactant."""
    tail = "C(C)=C1C" if sub == HELDOUT else f"C(c2cc{_PARA[sub]}cc2)=C1"
    mol = Chem.AddHs(Chem.MolFromSmiles(f"[SiH2]1CC=CCC{tail}"))
    cycle = from_mol(Chem.Mol(mol))
    si = cycle.sym.index("Si")
    drop = {si, *(i for i in cycle.nbrs(si) if cycle.sym[i] == "H")}
    keep = [i for i in range(len(cycle.sym)) if i not in drop]
    chain = cycle.subset(keep)
    ends = [keep.index(i) for i in cycle.nbrs(si) if i not in drop]
    ca = next(
        i
        for i in ends
        if len(chain.nbrs(i)) == 3
        and chain.sym[i] == "C"
        and sum(chain.sym[j] == "H" for j in chain.nbrs(i)) == 2
    )
    cb = next(i for i in ends if i != ca)
    mid = (chain.x[ca] + chain.x[cb]) / 2
    half = float(np.linalg.norm(chain.x[ca] - chain.x[cb])) / 2
    height = np.sqrt(radius_sum("Rh", "C") ** 2 - half**2)
    where = mid + height * normal_part(cycle.x[si] - mid, unit(chain.x[cb] - chain.x[ca]))
    r = chain.copy()
    m = r.add(Atoms(["Rh"], where[None, :], set()))
    r.bond(m, ca)
    r.bond(m, cb)
    ligand(r, m, "Cl", where - chain.x[ca])
    ligand(r, m, "CO", where - chain.x[cb])

    edit = Chem.RWMol(mol)
    for i in sorted(drop, reverse=True):
        edit.RemoveAtom(i)
    edit.AddBond(ca, cb, Chem.BondType.SINGLE)
    product = edit.GetMol()
    Chem.SanitizeMol(product)
    p = from_mol(product)
    if p.sym != chain.sym:
        raise RuntimeError("rh_52_re: product atom order differs from the reactant's")
    mid = (p.x[ca] + p.x[cb]) / 2
    ring = list(next(r for r in product.GetRingInfo().AtomRings() if len(r) == 7))
    axis = unit(mid - p.x[ring].mean(axis=0))
    side = normal_part(p.x[ca] - p.x[cb], axis)
    m = p.add(Atoms(["Rh"], (mid + SEPARATION_ANG * axis)[None, :], set()))
    ligand(p, m, "Cl", axis + side)
    ligand(p, m, "CO", axis - side)
    return r, r, p, None


def _tetrahedral(centre: Coords, p: Coords, q: Coords) -> tuple[Coords, Coords]:
    """Return the two substituent directions of an sp3 centre with ring neighbours p and q."""
    u1, u2 = unit(p - centre), unit(q - centre)
    d, w = unit(-(u1 + u2)), unit(np.cross(u1, u2))
    half = np.radians(54.75)
    return np.cos(half) * d + np.sin(half) * w, np.cos(half) * d - np.sin(half) * w


def _equal_margin_ring(side_m: float, side_c: float) -> tuple[float, float, float]:
    """Return (D, a, h) of the planar kite Ru, C1, Cbeta, Calpha with equal diagonal margins."""
    cross_limit = COVALENT_FACTOR * 2 * COVALENT_RADII_ANG["C"]
    across_limit = COVALENT_FACTOR * radius_sum("Ru", "C")
    low, high = 0.0, side_c
    for _ in range(200):
        h = (low + high) / 2
        across = np.sqrt(side_m**2 - h**2) + np.sqrt(side_c**2 - h**2)
        low, high = (h, high) if across / across_limit > 2 * h / cross_limit else (low, h)
    h = (low + high) / 2
    a = float(np.sqrt(side_m**2 - h**2))
    return a + float(np.sqrt(side_c**2 - h**2)), a, h


def build_ru_22_form(sub: str) -> tuple[Atoms, Atoms, Atoms, list[int]]:
    """Ru(=CH2)(NHC)(S) + CH2=CHR -> ruthenacyclobutane with Ru-CHR; (r_run, r_key, p, eta2)."""
    olefin = organic(_OLEFIN[sub])
    beta, alpha = 0, 1
    a, b = eta2_atoms(olefin, beta, alpha)
    where, n = eta2_place("Ru", olefin, a, b, sigma=False)
    r_run, m, contacts = complexed(olefin, "Ru", a, b, n, where)
    toward = normal_part(olefin.x[beta] - olefin.x[alpha], n)
    c1_at = r_run.x[m] + radius_sum("Ru", "C") * toward
    c1 = r_run.add(Atoms(["C"], c1_at[None, :], set()))
    r_run.bond(m, c1)
    for sign in (1.0, -1.0):
        h_at = c1_at + radius_sum("C", "H") * (0.5 * toward + sign * np.sqrt(0.75) * n)
        r_run.bond(c1, r_run.add(Atoms(["H"], h_at[None, :], set())))
    ligand(r_run, m, "NHC", -toward)
    ligand(r_run, m, "S", n)
    r_key = separated(r_run, m, n, contacts)

    d_across, along, half = _equal_margin_ring(radius_sum("Ru", "C"), radius_sum("C", "C"))
    ru_at = np.zeros(3)
    c1_at = np.array([along, half, 0.0])
    beta_at = np.array([d_across, 0.0, 0.0])
    alpha_at = np.array([along, -half, 0.0])
    x = olefin.x.copy()
    x[beta], x[alpha] = beta_at, alpha_at
    s_plus, s_minus = _tetrahedral(beta_at, c1_at, alpha_at)
    for h, direction in zip(
        [i for i in olefin.nbrs(beta) if i != alpha], (s_plus, s_minus), strict=True
    ):
        x[h] = beta_at + np.linalg.norm(olefin.x[h] - olefin.x[beta]) * direction
    first, second = sorted(
        (i for i in olefin.nbrs(alpha) if i != beta), key=lambda i: (olefin.sym[i] == "H", i)
    )
    up, down = _tetrahedral(alpha_at, beta_at, ru_at)
    x[second] = alpha_at + np.linalg.norm(olefin.x[second] - olefin.x[alpha]) * down
    group_ids, stack = {first}, [first]
    while stack:
        for j in olefin.nbrs(stack.pop()):
            if j != alpha and j not in group_ids:
                group_ids.add(j)
                stack.append(j)
    ids = sorted(group_ids)
    group = olefin.subset(ids)
    bond_len = float(np.linalg.norm(olefin.x[first] - olefin.x[alpha]))
    turned = (group.x - olefin.x[first]) @ rotation_onto(olefin.x[alpha] - olefin.x[first], -up).T
    fixed = [i for i in range(len(olefin.sym)) if i not in group_ids]
    host = Atoms([olefin.sym[i] for i in fixed], x[fixed], set())
    host.add(Atoms(["Ru", "C"], np.vstack([ru_at, c1_at]), set()))
    best: tuple[float, Coords] | None = None
    for phi in range(360):
        y = alpha_at + bond_len * up + turned @ rotation(up, np.radians(phi)).T
        score = clearance(group.sym, y, host, {(ids.index(first), fixed.index(alpha))})
        if best is None or score > best[0] + 1e-9:
            best = (score, y)
    assert best is not None
    x[ids] = best[1]
    p = Atoms(list(olefin.sym), x, set(olefin.bonds))
    m = p.add(Atoms(["Ru"], ru_at[None, :], set()))
    c1 = p.add(Atoms(["C"], c1_at[None, :], set()))
    for i, j in ((m, c1), (m, alpha), (c1, beta)):
        p.bond(i, j)
    for direction in _tetrahedral(c1_at, ru_at, beta_at):
        h_at = c1_at + radius_sum("C", "H") * direction
        p.bond(c1, p.add(Atoms(["H"], h_at[None, :], set())))
    ligand(p, m, "NHC", np.array([0.0, 0.0, 1.0]))
    ligand(p, m, "S", np.array([-1.0, 0.0, 0.0]))
    return r_run, r_key, p, [a, b]


BUILDERS: Final = {
    "pd_oa_arcl": lambda sub: build_oa_arcl("Pd", sub),
    "pd_oa_arbr": lambda sub: build_oa_arcl("Pd", sub, "Br"),
    "pd_oa_ari": lambda sub: build_oa_arcl("Pd", sub, "I"),
    "pd_re_arar": lambda sub: build_pd_re("c1ccccc1-", 6, 5, sub),
    "pd_re_arn": lambda sub: build_pd_re("c2cccn2", 5, 4, sub),
    "ni_oa_arcl": lambda sub: build_oa_arcl("Ni", sub),
    "pt_oa_sih": build_pt_oa_sih,
    "rh_52_re": build_rh_52_re,
    "ru_22_form": build_ru_22_form,
}


def xyz_text(atoms: Atoms, comment: str) -> str:
    """Return the XYZ file text of ``atoms``."""
    rows = [
        f"{s} {x:.8f} {y:.8f} {z:.8f}"
        for s, (x, y, z) in zip(atoms.sym, atoms.x + 0.0, strict=True)
    ]
    return "\n".join([str(len(atoms.sym)), comment, *rows]) + "\n"


def write(rxn: str, sub: str, out: Path) -> Path:
    """Build one fixture, check its graphs and write its five files; return the directory."""
    family, metal, charge, multiplicity, reason = RXNS[rxn]
    r_run, r_key, p, eta2 = BUILDERS[rxn](sub)
    for label, atoms in (("r_run", r_run), ("r_key", r_key), ("p_key", p)):
        atoms.check(f"{rxn}/{sub}/{label}")
    if not r_run.sym == r_key.sym == p.sym:
        raise RuntimeError(f"{rxn}/{sub}: atom order differs between the files")
    heldout = sub == HELDOUT
    directory = out / family if heldout else out / rxn / sub
    directory.mkdir(parents=True, exist_ok=True)
    comment = f"rxn={rxn} sub={sub} charge={charge} multiplicity={multiplicity}"
    for name, atoms in (("r_key", r_key), ("p_key", p), ("r_run", r_run), ("p_run", p)):
        (directory / f"{name}.xyz").write_text(xyz_text(atoms, comment))
    changed = covalent_graph(r_key.sym, r_key.x) ^ covalent_graph(p.sym, p.x)
    root = "tests/data/heldout" if heldout else "tests/data/metal"
    record = {
        "rxn": rxn,
        "sub": sub,
        "charge": charge,
        "multiplicity": multiplicity,
        "multiplicity_reason": reason,
        "eta2_atoms": eta2,
        "active_atoms": sorted({i for edge in changed for i in edge}),
        "command": f"uv run python {GENERATOR} --rxn {rxn} --sub {sub} --out {root}",
    }
    (directory / "fixture.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
    return directory


def main(argv: Sequence[str] | None = None) -> int:
    """Write the requested fixtures."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rxn", required=True, choices=sorted(RXNS))
    parser.add_argument("--sub", nargs="+", choices=[*PANEL, HELDOUT], default=list(PANEL))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.rxn == "ru_22_form" and HELDOUT in args.sub:
        parser.error("the Ru held-out is eta's TSs: build_ru_heldout.py")
    if args.rxn in NO_HELDOUT and HELDOUT in args.sub:
        parser.error("the Pd held-out is pd_oa_arcl's (2-chloropyridine)")
    for sub in args.sub:
        write(args.rxn, sub, args.out)
        print(f"WROTE {args.rxn} {sub}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
