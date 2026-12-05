"""CartesianDistanceCoordinates: the 3N Cartesians plus one bond distance (mission 5.2, A1)."""

from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt import Molecule
from eta_tsopt.coords import CartesianDistanceCoordinates
from eta_tsopt.errors import CoordinateError
from eta_tsopt.opt import GeodesicMinimizer, Objective
from eta_tsopt.units import BOHR_ANGSTROM


@pytest.fixture
def coords():
    """The distance between atoms 0 and 1 of three atoms."""
    return CartesianDistanceCoordinates(3, 0, 1)


@pytest.fixture
def x():
    """A seeded random 3-atom geometry."""
    return np.random.default_rng(20261205).uniform(-2.0, 2.0, 9)


def distance(x, i=0, j=1):
    """Return the distance between atoms i and j of a flat geometry."""
    r = x.reshape(-1, 3)
    return float(np.linalg.norm(r[i] - r[j]))


def central_difference(function, x, h=1e-6):
    """Return the derivative of ``function`` at ``x``, the Cartesian index last."""
    columns = [(function(x + h * e) - function(x - h * e)) / (2.0 * h) for e in np.eye(x.size)]
    return np.stack(columns, axis=-1)


@pytest.mark.parametrize(
    ("n_atoms", "i", "j"), [(1, 0, 1), (3, 1, 1), (3, 0, 3), (3, 3, 0), (3, -1, 0)]
)
def test_construction_errors(n_atoms, i, j):
    """Too few atoms, equal indices and out-of-range indices are refused."""
    with pytest.raises(CoordinateError):
        CartesianDistanceCoordinates(n_atoms, i, j)


def test_values_and_b_matrix(coords, x):
    """Row 0 is the distance and its gradient, rows 1 to 9 the Cartesians."""
    coords.build(x)
    values = coords.values(x)
    assert values.shape == (10,)
    assert values[0] == pytest.approx(distance(x), abs=1e-14)
    np.testing.assert_array_equal(values[1:], x)
    assert [(p.kind, p.atoms) for p in coords.primitives] == [("bond", (0, 1))]
    np.testing.assert_array_equal(coords.weights, np.ones(10))
    assert coords.n_internal_dof(x) == 9

    b = coords.b_matrix(x)
    assert b.shape == (10, 9)
    np.testing.assert_allclose(b[0], central_difference(distance, x), rtol=0, atol=1e-8)
    np.testing.assert_array_equal(b[1:], np.eye(9))
    np.testing.assert_allclose(b @ coords.b_pinv(x) @ b, b, rtol=0, atol=1e-10)
    assert coords.min_singular_value(x) == pytest.approx(1.0, abs=1e-10)


def test_gradient_and_hessian_to_internal(coords, x):
    """Both transforms use B+, and the curvature term is the second derivative of the distance."""
    rng = np.random.default_rng(1)
    g = rng.normal(size=9)
    h = rng.normal(size=(9, 9))
    h = h + h.T
    pinv = coords.b_pinv(x)
    g_q = coords.gradient_to_internal(x, g)
    np.testing.assert_allclose(g_q, pinv.T @ g, rtol=0, atol=1e-14)

    d2 = central_difference(lambda y: coords.b_matrix(y)[0], x)
    expected = pinv.T @ (h - g_q[0] * d2) @ pinv
    np.testing.assert_allclose(coords.hessian_to_internal(x, h, g), expected, rtol=0, atol=1e-6)

    # D2 itself, recovered from the transform: B^T (B+)^T M B+ B = M.
    b = coords.b_matrix(x)
    recovered = (h - b.T @ coords.hessian_to_internal(x, h, g) @ b) / g_q[0]
    np.testing.assert_allclose(recovered, d2, rtol=0, atol=1e-6)


def test_step_cartesian(coords, x):
    """The step is exactly the Cartesian rows; a mask changes nothing."""
    dq = np.random.default_rng(2).normal(scale=0.1, size=10)
    before = x.copy()
    for mask in (None, [0]):
        moved = coords.step_cartesian(x, dq, mask)
        np.testing.assert_array_equal(moved.x, x + dq[1:])
        assert moved.converged and moved.iterations == 1
        assert moved.dx_norm == pytest.approx(np.linalg.norm(dq[1:]), abs=1e-14)
        assert moved.residual == pytest.approx(
            abs(distance(x + dq[1:]) - (distance(x) + dq[0])), abs=1e-14
        )
    np.testing.assert_array_equal(x, before)
    with pytest.raises(CoordinateError):
        coords.step_cartesian(x, dq[1:])


def test_enforce(coords, x):
    """The distance takes its target about a fixed midpoint; no other atom moves."""
    before = x.copy()
    new = coords.enforce(x, [0], [1.7])
    assert distance(new) == pytest.approx(1.7, abs=1e-12)
    np.testing.assert_allclose(new[:3] + new[3:6], x[:3] + x[3:6], rtol=0, atol=1e-14)
    np.testing.assert_array_equal(new[6:], x[6:])
    np.testing.assert_array_equal(x, before)

    copy = coords.enforce(x, [], [])
    assert copy is not x
    np.testing.assert_array_equal(copy, x)


@pytest.mark.parametrize(
    ("indices", "targets"),
    [([1], [1.7]), ([0], [0.0]), ([0], [-1.0]), ([0], [np.inf]), ([], [1.7]), ([0, 0], [1.7, 1.7])],
)
def test_enforce_errors(coords, x, indices, targets):
    """Only index 0 with one finite positive target is enforced."""
    with pytest.raises(CoordinateError):
        coords.enforce(x, indices, targets)


def test_coincident_atoms_and_bad_input(coords, x):
    """Coincident atoms have no bond direction; a wrong shape or a NaN is refused."""
    same = x.copy()
    same[3:6] = same[:3]
    with pytest.raises(CoordinateError):
        coords.build(same)
    with pytest.raises(CoordinateError):
        coords.enforce(same, [0], [1.0])
    for bad in (x[:6], np.full(9, np.nan)):
        with pytest.raises(CoordinateError):
            coords.values(bad)


class StretchedCCH:
    """Morse C-C (0.13 Eh, 2.0 /A, 1.54 A) and harmonic C-H (0.25 Eh/A^2, 1.09 A)."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and analytic forces."""
        r = state.coords_array()
        u, v = r[0] - r[1], r[2] - r[1]
        a, b = np.linalg.norm(u), np.linalg.norm(v)
        decay = np.exp(-2.0 * (a - 1.54))
        energy = 0.13 * (1.0 - decay) ** 2 + 0.25 * (b - 1.09) ** 2
        g0 = 0.52 * (1.0 - decay) * decay * u / a
        g2 = 0.5 * (b - 1.09) * v / b
        gradient = np.array([g0, -g0 - g2, g2])
        return SimpleNamespace(
            energy_hartree=float(energy),
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


def test_minimizer_holds_the_distance():
    """The unchanged minimiser relaxes C-H while the frozen C-C distance stays at 1.70 A."""
    theta = np.radians(70.0)
    h2 = [1.70 + 1.15 * np.cos(theta), 1.15 * np.sin(theta), 0.0]
    x0 = np.array([0.0, 0.0, 0.0, 1.70, 0.0, 0.0, *h2])
    template = Molecule(
        symbols=["C", "C", "H"],
        coordinates=x0.reshape(3, 3).tolist(),
        charge=0,
        spin_multiplicity=2,
    )
    minimizer = GeodesicMinimizer(
        CartesianDistanceCoordinates(3, 0, 1), fmax=1e-6, frozen_primitive_indices=(0,)
    )
    result = minimizer.minimize(Objective(StretchedCCH(), template), x0)
    assert result.converged, result.diagnostics
    assert distance(result.x) == pytest.approx(1.70, abs=1e-8)
    assert distance(result.x, 1, 2) == pytest.approx(1.09, abs=1e-4)
    assert result.diagnostics["coordinate_system"] == "CartesianDistanceCoordinates"
