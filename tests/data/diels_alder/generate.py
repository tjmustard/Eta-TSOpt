"""Generate the Diels-Alder fixture: butadiene + ethylene -> cyclohexene, one atom order.

Run as ``uv run python tests/data/diels_alder/generate.py``. It writes ``reactant.xyz``,
``product_nearest.xyz``, ``product_swapped.xyz`` and ``bonds.json`` next to itself,
deterministically (RDKit seed 20261206), and prints the linear and IDPP minima for both maps.

Atoms: diene C0=C1-C2=C3, ethylene C4=C5, then the hydrogens in RDKit order. The new bonds are
C0-C5 and C3-C4. The "nearest" map gives each CH2 of the product the hydrogen order that is closest
to the reactant's; the "swapped" map is the nearest map with the two hydrogens of every CH2
(C0, C3, C4, C5) exchanged, which makes linear interpolation overlap (mission release-0.4.0,
Q2-A, replan R1; ADR-0034).

Imports RDKit and NumPy only, plus ``eta_tsopt.opt.neb_idpp`` for the report. Angstrom.
"""

import json
from pathlib import Path

import numpy as np
import rdkit
from numpy.typing import NDArray
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem import rdForceFieldHelpers as ff_helpers

from eta_tsopt.opt.neb_idpp import K_IMAGES, IDPPInterpolator, kabsch_align

SEED = 20261206
HERE = Path(__file__).resolve().parent
PLACE_DISTANCE = 2.8  # new-bond C...C distance in the placed reactant, Angstrom
FAR_DISTANCE = 8.0  # first-pass separation of the two fragments, Angstrom
FORCE = 1e4
NONBONDED_FLOOR = 1.2

Coords = NDArray[np.float64]


def _minimise(
    mol: Chem.Mol,
    distances: tuple[tuple[int, int, float], ...] = (),
    torsions: tuple[tuple[int, int, int, int, float], ...] = (),
) -> Coords:
    """MMFF94-minimise ``mol`` in place under optional constraints; return its positions."""
    props = ff_helpers.MMFFGetMoleculeProperties(mol)
    field = ff_helpers.MMFFGetMoleculeForceField(mol, props)
    for i, j, value in distances:
        field.MMFFAddDistanceConstraint(i, j, False, value, value, FORCE)
    for i, j, k, m, value in torsions:
        field.MMFFAddTorsionConstraint(i, j, k, m, False, value, value, FORCE)
    field.Minimize(maxIts=10000)
    return np.asarray(mol.GetConformer().GetPositions(), dtype=np.float64)


def _set_positions(mol: Chem.Mol, xyz: Coords) -> None:
    conf = mol.GetConformer()
    for i, row in enumerate(xyz):
        conf.SetAtomPosition(i, row.tolist())


def _unit(v: Coords) -> Coords:
    return np.asarray(v / np.linalg.norm(v), dtype=np.float64)


def _rotation_onto(
    mobile: Coords, reference: Coords, idx: list[int]
) -> tuple[Coords, Coords, Coords]:
    """Return ``(rotation, mobile_centre, reference_centre)``, the proper Kabsch fit on ``idx``."""
    pc = mobile[idx].mean(axis=0)
    qc = reference[idx].mean(axis=0)
    u, _, vt = np.linalg.svd((mobile[idx] - pc).T @ (reference[idx] - qc))
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    return np.asarray(u @ vt, dtype=np.float64), pc, qc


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
    x = _minimise(
        r,
        distances=((0, 4, FAR_DISTANCE), (3, 5, FAR_DISTANCE)),
        torsions=((0, 1, 2, 3, 0.0),),
    )
    # The ethylene is C4, C5 and the four hydrogens bonded to them.
    ethylene = [4, 5] + [
        a.GetIdx()
        for a in r.GetAtoms()
        if a.GetSymbol() == "H" and a.GetNeighbors()[0].GetIdx() >= 4
    ]
    h_first = next(
        a.GetIdx()
        for a in r.GetAtoms()
        if a.GetSymbol() == "H" and a.GetNeighbors()[0].GetIdx() == 4
    )
    ax = _unit(x[0] - x[3])
    nrm = _unit(np.cross(x[1] - x[0], x[2] - x[0]))
    diene_frame = np.array([ax, np.cross(nrm, ax), nrm])
    ex = _unit(x[5] - x[4])
    en = _unit(np.cross(ex, x[h_first] - x[4]))
    ethylene_frame = np.array([ex, np.cross(en, ex), en])
    d03 = float(np.linalg.norm(x[0] - x[3]))
    d45 = float(np.linalg.norm(x[5] - x[4]))
    height = float(np.sqrt(PLACE_DISTANCE**2 - (d03 / 2.0 - d45 / 2.0) ** 2))
    centre = x[[0, 1, 2, 3]].mean(axis=0) + height * nrm
    e_centre = x[[4, 5]].mean(axis=0)
    placed = x.copy()
    placed[ethylene] = (x[ethylene] - e_centre) @ ethylene_frame.T @ diene_frame + centre
    _set_positions(r, placed)
    return _minimise(
        r,
        distances=((0, 5, PLACE_DISTANCE), (3, 4, PLACE_DISTANCE)),
        torsions=((0, 1, 2, 3, 0.0),),
    )


def _write_xyz(path: Path, symbols: list[str], xyz: Coords, label: str) -> None:
    comment = (
        f"rdkit={rdkit.__version__} seed={SEED} map={label} swapped_ch2=C0,C3,C4,C5 "
        "generator=tests/data/diels_alder/generate.py"
    )
    lines = [str(len(symbols)), comment]
    lines += [f"{s} {x:.10f} {y:.10f} {z:.10f}" for s, (x, y, z) in zip(symbols, xyz, strict=True)]
    path.write_text("\n".join(lines) + "\n")


def _min_nonbonded(x: Coords, nonbonded: list[tuple[int, int]]) -> tuple[float, tuple[int, int]]:
    """Return the smallest non-bonded distance of ``x`` and the pair that has it."""
    pos = x.reshape(-1, 3)
    return min((float(np.linalg.norm(pos[i] - pos[j])), (i, j)) for i, j in nonbonded)


def _path_minimum(
    images: list[Coords], nonbonded: list[tuple[int, int]]
) -> tuple[float, tuple[int, int], int]:
    """Return the smallest non-bonded distance over ``images``, its pair and 1-based image."""
    best = min((*_min_nonbonded(x, nonbonded), m) for m, x in enumerate(images, start=1))
    return best[0], best[1], best[2]


def main() -> None:
    """Write the fixture and print the linear and IDPP minima of both maps."""
    r = Chem.AddHs(Chem.MolFromSmiles("C=CC=C.C=C"))
    p = Chem.AddHs(Chem.MolFromSmiles("C1C=CCCC1"))
    symbols = [a.GetSymbol() for a in r.GetAtoms()]
    assert symbols == [a.GetSymbol() for a in p.GetAtoms()]
    groups = _hydrogens_by_parent(r)
    assert groups == _hydrogens_by_parent(p), "hydrogens must share parent carbons"

    x_r = _build_reactant(r)

    AllChem.EmbedMolecule(p, randomSeed=SEED)
    x_p = _minimise(p)
    rot, pc, qc = _rotation_onto(x_p, x_r, list(range(6)))
    x_p = (x_p - pc) @ rot + qc

    nearest = list(range(len(symbols)))
    for ca in (0, 3, 4, 5):
        a, b = groups[ca]
        straight = np.linalg.norm(x_p[a] - x_r[a]) + np.linalg.norm(x_p[b] - x_r[b])
        crossed = np.linalg.norm(x_p[b] - x_r[a]) + np.linalg.norm(x_p[a] - x_r[b])
        if straight > crossed:
            nearest[a], nearest[b] = b, a
    swapped = list(nearest)
    for ca in (0, 3, 4, 5):
        a, b = groups[ca]
        swapped[a], swapped[b] = nearest[b], nearest[a]
    x_nearest, x_swapped = x_p[nearest], x_p[swapped]

    _write_xyz(HERE / "reactant.xyz", symbols, x_r, "reactant")
    _write_xyz(HERE / "product_nearest.xyz", symbols, x_nearest, "nearest")
    _write_xyz(HERE / "product_swapped.xyz", symbols, x_swapped, "swapped")
    bonds_r, bonds_p = _bond_list(r), _bond_list(p)
    (HERE / "bonds.json").write_text(
        json.dumps({"reactant": bonds_r, "product": bonds_p}, indent=1) + "\n"
    )

    bonded = {tuple(b) for b in bonds_r} | {tuple(b) for b in bonds_p}
    n = len(symbols)
    nonbonded = [(i, j) for i in range(n) for j in range(i + 1, n) if (i, j) not in bonded]
    print(f"rdkit={rdkit.__version__} seed={SEED} K={K_IMAGES}")
    for label, prod in (("swapped", x_swapped), ("nearest", x_nearest)):
        aligned = kabsch_align(prod, x_r)
        linear_images = [
            (1 - m / (K_IMAGES + 1)) * x_r.reshape(-1) + m / (K_IMAGES + 1) * aligned
            for m in range(1, K_IMAGES + 1)
        ]
        res = IDPPInterpolator().interpolate(x_r, prod)
        idpp_images = [res.path[m] for m in range(1, K_IMAGES + 1)]
        lin_d, lin_pair, lin_m = _path_minimum(linear_images, nonbonded)
        idpp_d, idpp_pair, idpp_m = _path_minimum(idpp_images, nonbonded)
        print(
            f"map={label} linear_min={lin_d:.3f} (pair {lin_pair}, image {lin_m}) "
            f"idpp_min={idpp_d:.3f} (pair {idpp_pair}, image {idpp_m}) "
            f"ratio={res.max_adjacent_rmsd_ratio:.2f} converged={all(res.converged)} "
            f"(floor {NONBONDED_FLOOR})"
        )


if __name__ == "__main__":
    main()
