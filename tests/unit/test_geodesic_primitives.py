"""US-004 and US-005: primitive generation, fixed weights and the completeness invariant."""

import numpy as np
import pytest
from rdkit import Chem
from rdkit.Chem import AllChem

from eta_tsopt import CoordinateError, CoordinateRankError, InternalPrimitive
from eta_tsopt.coords import GeodesicInternals, check_completeness, constants


def rdkit_geometry(smiles):
    """Return symbols and flat coordinates of an embedded, MMFF-optimised molecule."""
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    AllChem.EmbedMolecule(mol, randomSeed=61453)
    AllChem.MMFFOptimizeMolecule(mol)
    symbols = [atom.GetSymbol() for atom in mol.GetAtoms()]
    return symbols, mol.GetConformer().GetPositions().ravel()


def flat(*rows):
    """Return rows of coordinates as a flat array."""
    return np.array(rows, dtype=np.float64).ravel()


def bent_h3(r_ab=0.80, r_bc=1.10, angle=150.0):
    """Return A-B-C with B at the origin."""
    theta = np.radians(angle)
    return flat(
        [-r_ab, 0.0, 0.0], [0.0, 0.0, 0.0], [-r_bc * np.cos(theta), r_bc * np.sin(theta), 0.0]
    )


R_SADDLE = 0.915613

GEOMETRIES = {
    "atom": (["H"], flat([0.0, 0.0, 0.0])),
    "h2": (["H", "H"], flat([0.0, 0.0, 0.0], [0.74, 0.0, 0.0])),
    "water": (
        ["O", "H", "H"],
        flat([0.0, 0.0, 0.117], [0.0, 0.757, -0.469], [0.0, -0.757, -0.469]),
    ),
    "ethane": rdkit_geometry("CC"),
    "cyclohexene": rdkit_geometry("C1=CCCCC1"),
    "co2": (["O", "C", "O"], flat([-1.16, 0.0, 0.0], [0.0, 0.0, 0.0], [1.16, 0.0, 0.0])),
    "linear_h3": (
        ["H"] * 3,
        flat([-R_SADDLE, 0.0, 0.0], [0.0, 0.0, 0.0], [R_SADDLE, 0.0, 0.0]),
    ),
    "bent_h3": (["H"] * 3, bent_h3()),
    "two_h2": (
        ["H"] * 4,
        flat([0.0, 0.0, 0.0], [0.74, 0.0, 0.0], [0.0, 5.0, 0.0], [0.3, 5.5, 0.45]),
    ),
}


def built(name, active=()):
    """Return a built system and its geometry."""
    symbols, x = GEOMETRIES[name]
    system = GeodesicInternals(symbols, active)
    system.build(x)
    return system, x


def listing(system):
    """Return ``(kind, atoms, axis)`` of every primitive."""
    return [(p.kind, p.atoms, p.axis) for p in system.primitives]


def of_kind(system, kind):
    """Return the primitives of one kind."""
    return [p for p in system.primitives if p.kind == kind]


@pytest.mark.parametrize("name", GEOMETRIES)
def test_every_geometry_builds(name):
    """US-005: the invariant holds, and the DOF count is the expected one."""
    system, x = built(name)
    expected = {"atom": 0, "h2": 1, "co2": 4, "linear_h3": 4}.get(name, x.size - 6)
    assert system.n_internal_dof(x) == expected
    singular = np.linalg.svd(system.b_matrix(x), compute_uv=False)
    assert np.sum(singular > 1e-6) >= expected
    assert system.b_matrix(x).shape == (len(system.primitives), x.size)
    assert system.b_pinv(x).shape == (x.size, len(system.primitives))


def test_linear_h3():
    """Two linear bends replace the A-B-C angle; both bonds are joining pairs."""
    system, _ = built("linear_h3")
    assert listing(system) == [
        ("bond", (0, 1), None),
        ("bond", (1, 2), None),
        ("linear_bend", (0, 1, 2), 0),
        ("linear_bend", (0, 1, 2), 1),
    ]
    assert [p.weight for p in of_kind(system, "linear_bend")] == [0.5, 0.5]


def test_bent_h3():
    """Below the threshold the A-B-C angle is kept."""
    system, _ = built("bent_h3")
    assert listing(system) == [
        ("bond", (0, 1), None),
        ("bond", (1, 2), None),
        ("angle", (0, 1, 2), None),
    ]


def test_separated_fragments_get_one_joining_distance():
    """Two H2 molecules are connected by the shortest inter-fragment pair only."""
    system, _ = built("two_h2")
    bonds = [p.atoms for p in of_kind(system, "bond")]
    assert bonds == [(0, 1), (0, 2), (2, 3)]
    assert len(of_kind(system, "angle")) == 2
    assert [p.atoms for p in of_kind(system, "dihedral")] == [(1, 0, 2, 3)]
    r_cov = 0.64
    assert of_kind(system, "bond")[1].weight == pytest.approx(
        max(np.exp(-1.7 * (5.0 - r_cov) / r_cov), constants.JOIN_WEIGHT_FLOOR)
    )


def test_distance_rule_and_weights():
    """Rule 2 takes every pair within 2.4 r_cov with its Morse weight; the rest are fixed."""
    symbols, _ = GEOMETRIES["cyclohexene"]
    system, x = built("cyclohexene")
    r = x.reshape(-1, 3)
    expected = {}
    for i in range(len(symbols)):
        for j in range(i + 1, len(symbols)):
            r_cov = (
                constants.COVALENT_RADII_ANG[symbols[i]] + constants.COVALENT_RADII_ANG[symbols[j]]
            )
            distance = np.linalg.norm(r[j] - r[i])
            if distance <= 2.4 * r_cov:
                expected[i, j] = np.exp(-1.7 * max(0.0, distance - r_cov) / r_cov)
    bonds = of_kind(system, "bond")
    assert [p.atoms for p in bonds] == sorted(expected)
    assert [p.weight for p in bonds] == pytest.approx([expected[p.atoms] for p in bonds])
    assert {p.weight for p in of_kind(system, "angle")} == {0.5}
    assert {p.weight for p in of_kind(system, "dihedral")} == {0.25}
    assert np.array_equal(system.weights, [p.weight for p in system.primitives])


def test_angles_and_dihedrals_follow_the_connected_graph():
    """Ethane: 12 angles and 9 dihedrals, in the stated order."""
    system, _ = built("ethane")
    angles = [p.atoms for p in of_kind(system, "angle")]
    assert len(angles) == 12
    assert angles == sorted(angles, key=lambda a: (a[1], a[0], a[2]))
    dihedrals = [p.atoms for p in of_kind(system, "dihedral")]
    assert len(dihedrals) == 9
    assert all((d[1], d[2]) == (0, 1) for d in dihedrals)
    assert dihedrals == sorted(dihedrals, key=lambda d: (d[1], d[2], d[0], d[3]))
    kinds = [p.kind for p in system.primitives]
    assert kinds == sorted(kinds, key=["bond", "angle", "dihedral"].index)


def test_dihedrals_over_a_linear_angle_are_dropped():
    """A bent end on a linear chain gives no dihedral through the straight angle."""
    symbols = ["H"] * 4
    x = flat([-0.5, 0.5, 0.0], [0.0, 0.0, 0.0], [0.7, 0.0, 0.0], [1.4, 0.0, 0.0])
    system = GeodesicInternals(symbols)
    system.build(x)
    assert of_kind(system, "linear_bend")
    assert of_kind(system, "dihedral") == []


def test_active_primitives_come_first_and_are_not_duplicated():
    """Indices 0 to k - 1 are stable across a rebuild, whatever order the atoms were given in."""
    symbols, x = GEOMETRIES["cyclohexene"]
    active = [
        InternalPrimitive(kind="bond", atoms=(4, 3), weight=0.1),
        InternalPrimitive(kind="angle", atoms=(2, 1, 0), weight=3.0),
    ]
    system = GeodesicInternals(symbols, active)
    moved = x + np.random.default_rng(3).normal(scale=0.03, size=x.size)
    for geometry in (x, moved):
        system.build(geometry)
        first = system.primitives[:2]
        assert [(p.kind, p.atoms, p.weight) for p in first] == [
            ("bond", (4, 3), 1.0),
            ("angle", (2, 1, 0), 1.0),
        ]
        keys = [(p.kind, p.atoms) for p in system.primitives]
        assert ("bond", (3, 4)) not in keys
        assert ("angle", (0, 1, 2)) not in keys
        assert len(set(keys)) == len(keys)


def test_active_atoms_must_exist():
    """An active primitive naming a missing atom is refused."""
    with pytest.raises(CoordinateError):
        GeodesicInternals(["H", "H"], [InternalPrimitive(kind="bond", atoms=(0, 2), weight=1.0)])


def test_deterministic_order():
    """Two builds give identical tuples."""
    symbols, x = GEOMETRIES["cyclohexene"]
    first, second = GeodesicInternals(symbols), GeodesicInternals(symbols)
    first.build(x)
    second.build(x)
    assert first.primitives == second.primitives
    tuple_before = first.primitives
    first.build(x)
    assert first.primitives == tuple_before


def test_weights_and_axes_are_fixed_between_builds():
    """Moving the atoms changes the values, not the weights or the linear-bend axes."""
    system, x = built("linear_h3")
    primitives, weights = system.primitives, system.weights
    # Tilt the molecule far enough that a rebuild would pick other axes.
    tilted = flat(*(x.reshape(-1, 3)[:, [1, 0, 2]]))
    tilted[3:6] += [0.0, 0.0, 0.1]
    values = system.values(tilted)
    system.b_matrix(tilted)
    assert system.primitives == primitives
    assert np.array_equal(system.weights, weights)
    # Axis 0 is still Cartesian y (first smallest component of an x-directed bond), axis 1 is z.
    r = tilted.reshape(-1, 3)
    bend = sum((r[i] - r[1]) / np.linalg.norm(r[i] - r[1]) for i in (0, 2))
    assert values[2:] == pytest.approx([bend[1], bend[2]])


def test_weights_are_a_copy():
    """Changing the returned weights changes nothing."""
    system, _ = built("water")
    weights = system.weights
    weights[:] = 0.0
    assert system.weights.min() > 0.0


def test_before_build():
    """Nothing is available before the first build."""
    system = GeodesicInternals(["H", "H"])
    with pytest.raises(CoordinateError):
        _ = system.primitives
    with pytest.raises(CoordinateError):
        system.values(np.zeros(6))


def test_check_completeness_reports_expected_and_actual():
    """A rank-deficient matrix raises, naming both ranks."""
    system, x = built("water")
    matrix = system.b_matrix(x)
    check_completeness(matrix, x)
    with pytest.raises(CoordinateRankError, match="expected 3, got 2") as error:
        check_completeness(matrix[:2], x)
    assert (error.value.expected, error.value.actual) == (3, 2)


def test_a_failed_build_keeps_the_previous_one(monkeypatch):
    """Fragments too far apart are rank deficient, and the old primitives survive."""
    system, x = built("two_h2")
    primitives = system.primitives
    apart = x.copy()
    apart[7::3] += 20.0
    monkeypatch.setattr(constants, "JOIN_WEIGHT_FLOOR", 0.0)
    with pytest.raises(CoordinateRankError):
        system.build(apart)
    assert system.primitives == primitives
