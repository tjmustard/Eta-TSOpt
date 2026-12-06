"""Generate the Pd fixture: Pd(PH3)2 + PhCl -> cis-Pd(PH3)2(Ph)Cl, one atom order (release-0.5.0).

Run as ``uv run python tests/data/pd_phcl/generate.py``. It writes ``reactant.xyz``,
``product.xyz`` and ``meta.json`` next to itself, deterministically (RDKit seed 20261206), and
prints the margins of every pair from its 1.30 covalent threshold. Tests never run it.

Atoms (21): Cl0, C1 (ipso), C2-C6, H7-H11 in RDKit order of
``Chem.AddHs(MolFromSmiles("Clc1ccccc1"))``, then Pd12, P13, H14-H16, P17, H18-H20. Charge 0,
multiplicity 1.

The recipe is a stated rule, not a literature geometry. PhCl and PH3 are embedded (ETKDG) and
MMFF-optimised. The Pd-P, Pd-C and Pd-Cl lengths are the sums of the covalent radii in
``COVALENT_RADII_ANG``. A PH3 is placed at Pd along a unit direction u with its P at Pd + d(Pd-P)*u
and its three P->H vectors averaging along +u (the hydrogens point away from Pd).

Reactant: PhCl with C1 at the origin and C1->Cl0 along +y, rotated about y so the ring normal is
along +z (the minimal rotation); Pd at (0, 0, 4.0) Angstrom, P13 along +x, P17 along -x.
Product: Pd at the origin; the ring rotated so C1->C4 (ipso to para) is along +x and its normal
along +y (the minimal rotation about x), so the ring lies in the xz plane; translated so C1 is at
(d(Pd-C), 0, 0); Cl0 at (0, d(Pd-Cl), 0); P13 along -x and P17 along -y.
Imports RDKit and NumPy and the covalent constants only. Angstrom.
"""

import itertools
import json
from pathlib import Path

import numpy as np
import rdkit
from numpy.typing import NDArray
from rdkit import Chem
from rdkit.Chem import AllChem

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG

SEED = 20261206
HERE = Path(__file__).resolve().parent
GENERATOR = "tests/data/pd_phcl/generate.py"
CHARGE = 0
MULTIPLICITY = 1
PD_HEIGHT = 4.0  # Pd position on the z axis in the reactant, Angstrom
BOND_MAX = 0.90
NONBOND_MIN = 1.10

Coords = NDArray[np.float64]


def _rotation_onto(v: Coords, target: Coords) -> Coords:
    """Return the minimal rotation matrix taking the direction of ``v`` onto that of ``target``."""
    a = v / np.linalg.norm(v)
    b = target / np.linalg.norm(target)
    c = np.cross(a, b)
    s = float(np.linalg.norm(c))
    d = float(a @ b)
    if s < 1e-12:
        if d > 0:
            return np.eye(3, dtype=np.float64)
        raise ValueError("antiparallel vectors have no unique minimal rotation")
    k = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]], dtype=np.float64) / s
    return np.asarray(np.eye(3) + s * k + (1 - d) * (k @ k), dtype=np.float64)


def _embed(smiles: str) -> tuple[list[str], Coords]:
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    if AllChem.EmbedMolecule(mol, randomSeed=SEED) != 0:
        raise RuntimeError(f"embedding {smiles} failed")
    AllChem.MMFFOptimizeMolecule(mol)
    symbols = [a.GetSymbol() for a in mol.GetAtoms()]
    return symbols, np.asarray(mol.GetConformer().GetPositions(), dtype=np.float64)


def _ring_normal(x: Coords) -> Coords:
    """Return the best-fit normal of the six ring carbons C1-C6: the third right-singular vector."""
    ring = x[1:7]
    return np.asarray(np.linalg.svd(ring - ring.mean(axis=0))[2][2], dtype=np.float64)


def _phenyl_chloride() -> tuple[list[str], Coords]:
    symbols, x = _embed("Clc1ccccc1")  # Cl0 C1 (ipso) C2-C6 H7-H11
    return symbols, x - x[1]


def _rotate_y(x: Coords, angle: float) -> Coords:
    c, s = np.cos(angle), np.sin(angle)
    return np.asarray(x @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T, dtype=np.float64)


def _rotate_x(x: Coords, angle: float) -> Coords:
    c, s = np.cos(angle), np.sin(angle)
    return np.asarray(x @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T, dtype=np.float64)


def _place_ph3(ph3: Coords, pd: Coords, direction: Coords, d_pdp: float) -> Coords:
    """Return the four PH3 positions (P, then 3 H) with P at ``pd + d_pdp * u`` and H away."""
    u = direction / np.linalg.norm(direction)
    umbrella = ph3[1:].mean(axis=0) - ph3[0]
    rot = _rotation_onto(umbrella, u)
    return np.asarray(pd + d_pdp * u + (ph3 - ph3[0]) @ rot.T, dtype=np.float64)


def _write_xyz(path: Path, symbols: list[str], xyz: Coords, state: str) -> None:
    comment = (
        f"rdkit={rdkit.__version__} seed={SEED} state={state} charge={CHARGE} "
        f"multiplicity={MULTIPLICITY} generator={GENERATOR}"
    )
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
    d_pdp = COVALENT_RADII_ANG["Pd"] + COVALENT_RADII_ANG["P"]
    d_pdc = COVALENT_RADII_ANG["Pd"] + COVALENT_RADII_ANG["C"]
    d_pdcl = COVALENT_RADII_ANG["Pd"] + COVALENT_RADII_ANG["Cl"]
    ph_symbols, ph = _phenyl_chloride()
    ph3_symbols, ph3 = _embed("P")  # P0 H1-H3
    symbols = [*ph_symbols, "Pd", *ph3_symbols, *ph3_symbols]

    # Reactant: C1 at the origin, C1->Cl0 along +y, ring normal onto the z axis.
    x = ph @ _rotation_onto(ph[0], np.array([0.0, 1.0, 0.0])).T
    n = _ring_normal(x)
    x = _rotate_y(x, float(np.arctan2(-n[0], n[2])))
    pd_r = np.array([0.0, 0.0, PD_HEIGHT])
    x_r = np.vstack(
        [
            x,
            pd_r,
            _place_ph3(ph3, pd_r, np.array([1.0, 0.0, 0.0]), d_pdp),
            _place_ph3(ph3, pd_r, np.array([-1.0, 0.0, 0.0]), d_pdp),
        ]
    )

    # Product: ipso->para along +x, ring normal onto +y (ring in the xz plane), C1 at d(Pd-C).
    y = ph @ _rotation_onto(ph[4] - ph[1], np.array([1.0, 0.0, 0.0])).T
    n = _ring_normal(y)
    y = _rotate_x(y, float(np.arctan2(-n[2], n[1])))
    y = y - y[1] + np.array([d_pdc, 0.0, 0.0])
    y[0] = [0.0, d_pdcl, 0.0]
    pd_p = np.zeros(3)
    x_p = np.vstack(
        [
            y,
            pd_p,
            _place_ph3(ph3, pd_p, np.array([-1.0, 0.0, 0.0]), d_pdp),
            _place_ph3(ph3, pd_p, np.array([0.0, -1.0, 0.0]), d_pdp),
        ]
    )

    _write_xyz(HERE / "reactant.xyz", symbols, x_r, "reactant")
    _write_xyz(HERE / "product.xyz", symbols, x_p, "product")
    meta = {
        "charge": CHARGE,
        "multiplicity": MULTIPLICITY,
        "atoms": len(symbols),
        "recipe": (
            "PhCl and PH3 ETKDG+MMFF; Pd-P, Pd-C, Pd-Cl from covalent radii; R: Pd at (0,0,4.0), "
            "P13 +x, P17 -x; P: Pd at origin, C1 on +x, Cl0 on +y, P13 -x, P17 -y"
        ),
    }
    (HERE / "meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")

    print(f"rdkit={rdkit.__version__} seed={SEED}")
    for label, geom in (("reactant", x_r), ("product", x_p)):
        bonded, nonbonded = _margins(symbols, geom)
        ok = bonded <= BOND_MAX and nonbonded >= NONBOND_MIN
        print(f"{label}: bonded_max={bonded:.3f} nonbonded_min={nonbonded:.3f} margin_ok={ok}")


if __name__ == "__main__":
    main()
