"""AC2: IDPP images on the Diels-Alder fixture are collision-free (OPR.0.4.0.2, TJ's Q2-A).

The fixture is butadiene + ethylene -> cyclohexene in one atom order, under
``tests/data/diels_alder/`` (written once by ``generate.py``; these tests only read it). The swapped
map reverses the two hydrogens of every CH2, so that linear interpolation drags geminal hydrogens
through each other.

**What AC2 claims, and no more.** It proves the IDPP images keep every non-bonded distance above
1.2 Angstrom. It does not prove that the swapped (inverted-CH2) path is chemically sensible, and
it does not prove the path is smooth: the independent-image IDPP path flips a hydrogen between two
neighbouring images. The ratio bounds are regression guards on ``IDPPInterpolator``, not smoothness
claims.
"""

import json
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt.opt.neb_idpp import K_IMAGES, IDPPInterpolator, kabsch_align

DATA = Path(__file__).resolve().parent.parent / "data" / "diels_alder"
FLOOR = 1.2
# 1.1 x the 31-seed maximum of each map (9.53, 7.46), rounded up to 0.5. Regression guards only.
RATIO_GUARD_SWAPPED = 10.5
RATIO_GUARD_NEAREST = 8.5

Coords = NDArray[np.float64]


def _read_xyz(name: str) -> tuple[list[str], Coords, str]:
    lines = (DATA / name).read_text().splitlines()
    n = int(lines[0])
    rows = [ln.split() for ln in lines[2 : 2 + n]]
    symbols = [r[0] for r in rows]
    xyz = np.array([[float(v) for v in r[1:4]] for r in rows], dtype=np.float64)
    return symbols, xyz, lines[1]


def _bonds() -> dict[str, list[list[int]]]:
    data: dict[str, list[list[int]]] = json.loads((DATA / "bonds.json").read_text())
    return data


def _nonbonded() -> tuple[NDArray[np.intp], NDArray[np.intp]]:
    bonds = _bonds()
    bonded = {tuple(b) for b in bonds["reactant"]} | {tuple(b) for b in bonds["product"]}
    n = len(_read_xyz("reactant.xyz")[0])
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if (i, j) not in bonded]
    return (
        np.array([i for i, _ in pairs], dtype=np.intp),
        np.array([j for _, j in pairs], dtype=np.intp),
    )


def _min_nonbonded(x: Coords) -> float:
    ii, jj = _nonbonded()
    pos = x.reshape(-1, 3)
    return float(np.min(np.linalg.norm(pos[ii] - pos[jj], axis=1)))


def _linear_min(x_r: Coords, x_p: Coords) -> float:
    aligned = kabsch_align(x_p, x_r)
    ref = x_r.reshape(-1)
    return min(
        _min_nonbonded((1 - m / (K_IMAGES + 1)) * ref + m / (K_IMAGES + 1) * aligned)
        for m in range(1, K_IMAGES + 1)
    )


def test_ac2_swapped_map_linear_overlaps_idpp_does_not() -> None:
    """Linear interpolation overlaps on the swapped map and IDPP does not (no collision only)."""
    _, x_r, _ = _read_xyz("reactant.xyz")
    _, x_p, _ = _read_xyz("product_swapped.xyz")
    linear_min = _linear_min(x_r, x_p)
    path = IDPPInterpolator().interpolate(x_r, x_p)
    idpp_min = min(_min_nonbonded(path.path[m]) for m in range(1, K_IMAGES + 1))
    print(
        f"AC2 map=swapped linear_min={linear_min:.3f} idpp_min={idpp_min:.3f} "
        f"ratio={path.max_adjacent_rmsd_ratio:.2f}"
    )
    assert linear_min < FLOOR
    assert idpp_min > FLOOR
    assert all(path.converged)
    assert path.max_adjacent_rmsd_ratio <= RATIO_GUARD_SWAPPED


def test_ac2_nearest_map_idpp_collision_free() -> None:
    """IDPP images on the nearest map are collision-free; this does not show smoothness."""
    _, x_r, _ = _read_xyz("reactant.xyz")
    _, x_p, _ = _read_xyz("product_nearest.xyz")
    linear_min = _linear_min(x_r, x_p)
    path = IDPPInterpolator().interpolate(x_r, x_p)
    idpp_min = min(_min_nonbonded(path.path[m]) for m in range(1, K_IMAGES + 1))
    print(
        f"AC2 map=nearest linear_min={linear_min:.3f} idpp_min={idpp_min:.3f} "
        f"ratio={path.max_adjacent_rmsd_ratio:.2f}"
    )
    assert idpp_min > FLOOR
    assert all(path.converged)
    assert path.max_adjacent_rmsd_ratio <= RATIO_GUARD_NEAREST


def test_fixture_provenance() -> None:
    """The files carry their provenance, agree with each other, and match the SMILES graphs."""
    from rdkit import Chem

    names = {
        "reactant.xyz": "reactant",
        "product_nearest.xyz": "nearest",
        "product_swapped.xyz": "swapped",
    }
    symbol_lists = []
    for name, label in names.items():
        symbols, xyz, comment = _read_xyz(name)
        assert "seed=20261206" in comment
        assert "swapped_ch2=C0,C3,C4,C5" in comment
        assert f"map={label} " in comment
        assert len(symbols) == 16
        assert xyz.shape == (16, 3)
        symbol_lists.append(symbols)
    assert symbol_lists[0] == symbol_lists[1] == symbol_lists[2]

    def graph(smiles: str) -> list[list[int]]:
        mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
        pairs = {tuple(sorted((b.GetBeginAtomIdx(), b.GetEndAtomIdx()))) for b in mol.GetBonds()}
        return [[i, j] for i, j in sorted(pairs)]

    bonds = _bonds()
    assert bonds["reactant"] == graph("C=CC=C.C=C")
    assert bonds["product"] == graph("C1C=CCCC1")

    _, x_r, _ = _read_xyz("reactant.xyz")
    for i, j in ((0, 5), (3, 4)):
        assert float(np.linalg.norm(x_r[i] - x_r[j])) == pytest.approx(2.80, abs=0.01)
