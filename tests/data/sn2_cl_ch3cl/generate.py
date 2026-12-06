"""Generate the SN2 fixture: Cl- + CH3Cl -> ClCH3 + Cl-, one atom order (mission release-0.5.0).

Run as ``uv run python tests/data/sn2_cl_ch3cl/generate.py``. It writes ``reactant.xyz``,
``product.xyz`` and ``meta.json`` next to itself, deterministically (RDKit seed 20261206), and
prints the margins of every pair from its 1.30 covalent threshold. Tests never run it.

Atoms: C0, Cl1 (leaving), H2-H4, Cl5 (nucleophile). Charge -1, multiplicity 1.

The recipe is a stated rule, not a literature geometry. CH3Cl is embedded (ETKDG) and
MMFF-optimised; C is moved to the origin and C->Cl1 rotated onto +z (the minimal rotation). The
reactant adds Cl5 at (0, 0, -3.5) Angstrom. The product applies sigma = diag(1, 1, -1) to every
reactant position and then exchanges the positions of atoms 1 and 5, so the product has Cl5
bonded and Cl1 free, with the methyl inverted. Imports RDKit and NumPy and the covalent
constants only. Angstrom.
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
GENERATOR = "tests/data/sn2_cl_ch3cl/generate.py"
CHARGE = -1
MULTIPLICITY = 1
NUCLEOPHILE_Z = -3.5  # Cl5 position on the z axis, Angstrom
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


def _ch3cl() -> tuple[list[str], Coords]:
    mol = Chem.AddHs(Chem.MolFromSmiles("CCl"))  # C0 Cl1 H2 H3 H4
    if AllChem.EmbedMolecule(mol, randomSeed=SEED) != 0:
        raise RuntimeError("embedding failed")
    AllChem.MMFFOptimizeMolecule(mol)
    symbols = [a.GetSymbol() for a in mol.GetAtoms()]
    x = np.asarray(mol.GetConformer().GetPositions(), dtype=np.float64)
    x = x - x[0]
    x = x @ _rotation_onto(x[1], np.array([0.0, 0.0, 1.0])).T
    return symbols, x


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
    symbols, x = _ch3cl()
    symbols = [*symbols, "Cl"]
    x_r = np.vstack([x, [0.0, 0.0, NUCLEOPHILE_Z]])
    x_p = x_r @ np.diag([1.0, 1.0, -1.0]).T
    x_p[[1, 5]] = x_p[[5, 1]]

    _write_xyz(HERE / "reactant.xyz", symbols, x_r, "reactant")
    _write_xyz(HERE / "product.xyz", symbols, x_p, "product")
    meta = {
        "charge": CHARGE,
        "multiplicity": MULTIPLICITY,
        "atoms": len(symbols),
        "recipe": (
            "CH3Cl ETKDG+MMFF, C at origin, C->Cl1 along +z; R adds Cl5 at (0,0,-3.5); "
            "P = sigma_z(R) with atoms 1 and 5 exchanged"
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
