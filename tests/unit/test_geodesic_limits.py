"""Slice 08: linear chains, planar centres and separated fragments build.

``assert_builds`` is the definition of "builds" (US-005 (a)-(e)). Run with ``-s`` to see the
projected rank, sigma_k and back-transform iterations of every geometry.
"""

import numpy as np
import pytest
from test_geodesic_bmatrix import assert_b_matches
from test_geodesic_primitives import GEOMETRIES, flat, of_kind, rdkit_geometry

from eta_tsopt import CoordinateRankError
from eta_tsopt.coords import GeodesicInternals, check_completeness, constants
from eta_tsopt.coords.base import expected_internal_dof, rigid_modes, wrap_angle


def two_h2(separation):
    """Return two H2 molecules whose joining pair (0, 2) is ``separation`` long."""
    return ["H"] * 4, flat(
        [0.0, 0.0, 0.0],
        [0.74, 0.0, 0.0],
        [0.0, separation, 0.0],
        [0.3, separation + 0.5, 0.45],
    )


def assert_builds(label, symbols, x):
    """Build ``x``, assert US-005 (a)-(e) and return the system."""
    system = GeodesicInternals(symbols)
    system.build(x)  # (a)

    expected = expected_internal_dof(x)
    modes = rigid_modes(x)
    projector = np.eye(x.size) - modes @ modes.T
    singular = np.linalg.svd(system.b_matrix(x) @ projector, compute_uv=False)
    rank = int(np.sum(singular > 1e-6))
    assert rank == expected  # (b)
    sigma_k = singular[expected - 1]
    assert sigma_k >= 1e-2  # (c)

    assert_b_matches(system, x)  # (d): step 1e-6 A, tolerance 1e-6, raw rows

    delta = np.random.default_rng(20261205).normal(size=x.size)
    delta *= 0.01 / np.linalg.norm(delta)
    dq = system.values(x + delta) - system.values(x)
    periodic = np.array([p.kind == "dihedral" for p in system.primitives])
    dq[periodic] = wrap_angle(dq[periodic])
    result = system.step_cartesian(x, dq)
    print(
        f"\n{label}: DOF={expected} rank={rank} sigma_k={sigma_k:.4g} "
        f"iterations={result.iterations} residual={result.residual:.1e}"
    )
    assert result.converged  # (e)
    assert result.iterations <= 25
    assert result.residual < 1e-6
    return system


def dihedrals(system):
    """Return the atoms of every dihedral, in order."""
    return [p.atoms for p in of_kind(system, "dihedral")]


def across(left, first, last, right):
    """Return the chain dihedrals i-first-last-m in their stated order."""
    return [(i, first, last, m) for i in left for m in right]


# SMILES, rule-5 dihedral count, the new dihedrals that follow them.
NEW_DIHEDRALS = {
    "allene": ("C=C=C", 0, across((3, 4), 0, 2, (5, 6))),
    "2-butyne": ("CC#CC", 0, across((4, 5, 6), 0, 3, (7, 8, 9))),
    "ketene": ("C=C=O", 0, [(1, 3, 0, 4)]),
    "butatriene": ("C=C=C=C", 0, across((4, 5), 0, 3, (6, 7))),
    "2,4-hexadiyne": ("CC#CC#CC", 0, across((6, 7, 8), 0, 5, (9, 10, 11))),
    "1,3-dimethylallene": ("CC=C=CC", 12, [(0, 1, 3, 4), (0, 1, 3, 9), (8, 1, 3, 4), (8, 1, 3, 9)]),
    "formaldehyde": ("C=O", 0, [(1, 2, 0, 3)]),
}


@pytest.mark.parametrize("name", NEW_DIHEDRALS)
def test_new_dihedrals(name):
    """US-006 and US-007: the geometry builds with exactly these new dihedrals."""
    smiles, proper, new = NEW_DIHEDRALS[name]
    system = assert_builds(name, *rdkit_geometry(smiles))
    found = dihedrals(system)
    assert len(found) == proper + len(new)
    assert found[proper:] == new


# Geometry, dihedral count of slice 05.
UNCHANGED = {
    "propyne": ("CC#C", 0),
    "acetylene": ("C#C", 0),
    "acetonitrile": ("CC#N", 0),
    "ethylene": ("C=C", 4),
    "ethane": ("CC", 9),
    "cyclohexene": ("C1=CCCCC1", 43),
    "water": (None, 0),
    "co2": (None, 0),
    "linear_h3": (None, 0),
    "bent_h3": (None, 0),
}


@pytest.mark.parametrize("name", UNCHANGED)
def test_no_new_primitive(name):
    """US-007: what already built keeps its dihedral count."""
    smiles, count = UNCHANGED[name]
    symbols, x = GEOMETRIES[name] if smiles is None else rdkit_geometry(smiles)
    system = assert_builds(name, symbols, x)
    assert len(dihedrals(system)) == count


@pytest.mark.parametrize("separation", [6.0, 8.0, 10.0])
def test_separated_h2(separation):
    """US-006: far fragments build, and the joining distance can be stepped."""
    symbols, x = two_h2(separation)
    system = assert_builds(f"two H2 at {separation} A", symbols, x)
    row = [p.atoms for p in system.primitives].index((0, 2))
    assert system.primitives[row].kind == "bond"
    assert system.primitives[row].weight == constants.JOIN_WEIGHT_FLOOR
    assert dihedrals(system) == [(1, 0, 2, 3)]

    for change in (-0.5, 0.5):
        dq = np.zeros(len(system.primitives))
        dq[row] = change
        result = system.step_cartesian(x, dq)
        r = result.x.reshape(-1, 3)
        distance = float(np.linalg.norm(r[2] - r[0]))
        print(f"joining step {change:+.1f} A: r02={distance:.12f} iterations={result.iterations}")
        assert result.converged
        assert distance - separation == pytest.approx(change, abs=1e-6)


def test_floor_does_not_raise_a_heavier_joining_pair():
    """US-001: a joining pair whose Morse weight exceeds the floor keeps it."""
    symbols = ["H"] * 4
    x = flat([0.0, 0.0, 0.0], [0.74, 0.0, 0.0], [0.0, 1.2, 0.0], [0.3, 1.7, 0.45])
    system = assert_builds("two H2 close", symbols, x)
    weights = {p.atoms: p.weight for p in of_kind(system, "bond")}
    assert weights[0, 2] == pytest.approx(0.225937, abs=1e-6)


@pytest.mark.parametrize(
    ("smiles", "ends"),
    [("C=C=C", (0, 2)), ("CC#CC", (0, 3)), ("C=C=C=C", (0, 3)), ("CC#CC#CC", (0, 5))],
)
def test_chains_are_found_once_between_their_ends(smiles, ends):
    """US-002: every chain dihedral spans the same non-linear ends, with no repeat."""
    symbols, x = rdkit_geometry(smiles)
    system = GeodesicInternals(symbols)
    system.build(x)
    found = dihedrals(system)
    assert {atoms[1:3] for atoms in found} == {ends}
    assert len(set(found)) == len(found)


@pytest.mark.parametrize("smiles", ["C=O", "C=C=O"])
def test_one_out_of_plane_dihedral(smiles):
    """US-003: the CH2 carbon, atom 0, is third in exactly one dihedral."""
    symbols, x = rdkit_geometry(smiles)
    system = GeodesicInternals(symbols)
    system.build(x)
    assert [atoms[2] for atoms in dihedrals(system)] == [0]


def test_rotational_leakage_does_not_count_towards_the_rank():
    """US-004: a raw rank reached only through a rigid rotation is rank deficient."""
    symbols, x = GEOMETRIES["water"]
    system = GeodesicInternals(symbols)
    system.build(x)
    r = x.reshape(-1, 3)
    rotation = np.cross([0.0, 0.0, 1.0], r - r.mean(axis=0)).ravel()
    matrix = np.vstack([system.b_matrix(x)[:2], rotation])
    assert np.sum(np.linalg.svd(matrix, compute_uv=False) > 1e-6) == expected_internal_dof(x)
    with pytest.raises(CoordinateRankError, match="expected 3, got 2"):
        check_completeness(matrix, x)
