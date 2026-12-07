"""Generate the isoprene + ethylene fixture: -> 1-methylcyclohexene, one atom order.

Run as ``uv run python tests/data/isoprene_ethylene/generate.py``. It writes ``reactant.xyz``,
``product.xyz`` and ``bonds.json`` next to itself, deterministically (RDKit ETKDG seed 20261207,
then MMFF94), and prints the margins of every pair from its 1.30 covalent threshold. Tests never
run it.

Atoms: diene C0=C1-C2=C3 (the methyl C6 on C1), ethylene C4=C5, then the hydrogens in RDKit order.
The new bonds are C0-C5 and C3-C4, as in the Diels-Alder fixture, so the shipped core's SMARTS
matches with the methyl as a spectator on the diene. The [4+2] product of 2-methyl-1,3-butadiene
and ethylene is 1-methylcyclohexene (the methyl stays on the new double bond). Each set of
hydrogens on one carbon of the product takes the order closest to the reactant's.

The placement is the Diels-Alder fixture's rule (ADR-0034): the ethylene over the s-cis diene with
both new-bond distances at 2.8 Angstrom. One difference: the force field keeps the interactions
between the two fragments. RDKit drops them by default, and then the two distance constraints
leave the ethylene free to swing into this diene.

Imports RDKit, NumPy and the covalent constants. Angstrom.
"""

import itertools
import json
from pathlib import Path

import numpy as np
import rdkit
from numpy.typing import NDArray
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem import rdForceFieldHelpers as ff_helpers

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG

SEED = 20261207
HERE = Path(__file__).resolve().parent
GENERATOR = "tests/data/isoprene_ethylene/generate.py"
PLACE_DISTANCE = 2.8  # new-bond C...C distance in the placed reactant, Angstrom
FAR_DISTANCE = 8.0  # first-pass separation of the two fragments, Angstrom
FORCE = 1e4
# SMILES and the new order of its heavy atoms: diene C0-C3, ethylene C4-C5, methyl C6.
REACTANT = ("C=C(C)C=C.C=C", [0, 1, 3, 4, 5, 6, 2])
PRODUCT = ("CC1=CCCCC1", [6, 1, 2, 3, 4, 5, 0])

Coords = NDArray[np.float64]


def _build(smiles: str, order: list[int]) -> Chem.Mol:
    return Chem.AddHs(Chem.RenumberAtoms(Chem.MolFromSmiles(smiles), order))


def _minimise(
    mol: Chem.Mol,
    distances: tuple[tuple[int, int, float], ...] = (),
    torsions: tuple[tuple[int, int, int, int, float], ...] = (),
) -> Coords:
    """MMFF94-minimise ``mol`` in place under optional constraints; return its positions."""
    props = ff_helpers.MMFFGetMoleculeProperties(mol)
    # Keep the inter-fragment terms: without them nothing stops the ethylene swinging into the
    # diene under the two distance constraints (bonded margin 0.910, spurious breaking bonds).
    field = ff_helpers.MMFFGetMoleculeForceField(mol, props, ignoreInterfragInteractions=False)
    for i, j, value in distances:
        field.MMFFAddDistanceConstraint(i, j, False, value, value, FORCE)
    for i, j, k, m, value in torsions:
        field.MMFFAddTorsionConstraint(i, j, k, m, False, value, value, FORCE)
    field.Minimize(maxIts=10000)
    return np.asarray(mol.GetConformer().GetPositions(), dtype=np.float64)


def _unit(v: Coords) -> Coords:
    return np.asarray(v / np.linalg.norm(v), dtype=np.float64)


def _hydrogens_by_parent(mol: Chem.Mol) -> dict[int, list[int]]:
    groups: dict[int, list[int]] = {}
    for atom in mol.GetAtoms():
        if atom.GetSymbol() == "H":
            groups.setdefault(atom.GetNeighbors()[0].GetIdx(), []).append(atom.GetIdx())
    return groups


def _bond_list(mol: Chem.Mol) -> list[list[int]]:
    pairs = {tuple(sorted((b.GetBeginAtomIdx(), b.GetEndAtomIdx()))) for b in mol.GetBonds()}
    return [[i, j] for i, j in sorted(pairs)]


def _build_reactant(r: Chem.Mol) -> Coords:
    """Embed, relax the fragments apart, place the ethylene over the diene, relax again."""
    AllChem.EmbedMolecule(r, randomSeed=SEED)
    s_cis = ((0, 1, 2, 3, 0.0),)
    x = _minimise(r, distances=((0, 4, FAR_DISTANCE), (3, 5, FAR_DISTANCE)), torsions=s_cis)
    groups = _hydrogens_by_parent(r)
    ethylene = [4, 5, *groups[4], *groups[5]]
    ax = _unit(x[0] - x[3])
    nrm = _unit(np.cross(x[1] - x[0], x[2] - x[0]))
    diene_frame = np.array([ax, np.cross(nrm, ax), nrm])
    ex = _unit(x[5] - x[4])
    en = _unit(np.cross(ex, x[groups[4][0]] - x[4]))
    ethylene_frame = np.array([ex, np.cross(en, ex), en])
    d03 = float(np.linalg.norm(x[0] - x[3]))
    d45 = float(np.linalg.norm(x[5] - x[4]))
    height = float(np.sqrt(PLACE_DISTANCE**2 - (d03 / 2.0 - d45 / 2.0) ** 2))
    centre = x[[0, 1, 2, 3]].mean(axis=0) + height * nrm
    placed = x.copy()
    placed[ethylene] = (x[ethylene] - x[[4, 5]].mean(axis=0)) @ ethylene_frame.T @ diene_frame
    placed[ethylene] += centre
    conf = r.GetConformer()
    for i, row in enumerate(placed):
        conf.SetAtomPosition(i, row.tolist())
    return _minimise(r, distances=((0, 5, PLACE_DISTANCE), (3, 4, PLACE_DISTANCE)), torsions=s_cis)


def _write_xyz(path: Path, symbols: list[str], xyz: Coords, state: str) -> None:
    comment = f"rdkit={rdkit.__version__} seed={SEED} state={state} generator={GENERATOR}"
    lines = [str(len(symbols)), comment]
    lines += [f"{s} {x:.10f} {y:.10f} {z:.10f}" for s, (x, y, z) in zip(symbols, xyz, strict=True)]
    path.write_text("\n".join(lines) + "\n")


def _margins(symbols: list[str], x: Coords) -> tuple[float, float]:
    """Return the largest bonded and the smallest non-bonded distance as a fraction of threshold."""
    bonded_max, nonbonded_min = 0.0, float("inf")
    for i, j in itertools.combinations(range(len(symbols)), 2):
        limit = COVALENT_FACTOR * (COVALENT_RADII_ANG[symbols[i]] + COVALENT_RADII_ANG[symbols[j]])
        ratio = float(np.linalg.norm(x[i] - x[j])) / limit
        if ratio <= 1.0:
            bonded_max = max(bonded_max, ratio)
        else:
            nonbonded_min = min(nonbonded_min, ratio)
    return bonded_max, nonbonded_min


def main() -> None:
    """Write the fixture and print its margins."""
    r, p = _build(*REACTANT), _build(*PRODUCT)
    symbols = [a.GetSymbol() for a in r.GetAtoms()]
    assert symbols == [a.GetSymbol() for a in p.GetAtoms()]
    groups = _hydrogens_by_parent(r)
    assert groups == _hydrogens_by_parent(p), "hydrogens must share parent carbons"

    x_r = _build_reactant(r)
    AllChem.EmbedMolecule(p, randomSeed=SEED)
    x_p = _minimise(p)
    heavy = list(range(7))
    pc, qc = x_p[heavy].mean(axis=0), x_r[heavy].mean(axis=0)
    u, _, vt = np.linalg.svd((x_p[heavy] - pc).T @ (x_r[heavy] - qc))
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    x_p = (x_p - pc) @ (u @ vt) + qc

    nearest = list(range(len(symbols)))
    for hydrogens in groups.values():
        best = min(
            itertools.permutations(hydrogens),
            key=lambda perm: sum(
                float(np.linalg.norm(x_p[b] - x_r[a])) for a, b in zip(hydrogens, perm, strict=True)
            ),
        )
        for a, b in zip(hydrogens, best, strict=True):
            nearest[a] = b
    x_p = x_p[nearest]

    _write_xyz(HERE / "reactant.xyz", symbols, x_r, "reactant")
    _write_xyz(HERE / "product.xyz", symbols, x_p, "product")
    bonds = {"reactant": _bond_list(r), "product": _bond_list(p)}
    (HERE / "bonds.json").write_text(json.dumps(bonds, indent=1) + "\n")

    print(f"rdkit={rdkit.__version__} seed={SEED}")
    for label, geom in (("reactant", x_r), ("product", x_p)):
        bonded, nonbonded = _margins(symbols, geom)
        print(f"{label}: bonded_max={bonded:.3f} nonbonded_min={nonbonded:.3f}")


if __name__ == "__main__":
    main()
