"""US-002: Cartesian coordinates behind the coordinate-system interface."""

import numpy as np
import pytest

from eta_tsopt import CoordinateError
from eta_tsopt.coords import CartesianCoordinates

WATER = np.array([0.0, 0.0, 0.117, 0.0, 0.757, -0.469, 0.0, -0.757, -0.469])
LINEAR_H3 = np.array([-0.915613, 0.0, 0.0, 0.0, 0.0, 0.0, 0.915613, 0.0, 0.0])
ATOM = np.array([0.3, -0.2, 0.1])

GEOMETRIES = [(WATER, 3), (LINEAR_H3, 4), (ATOM, 0)]


@pytest.mark.parametrize("x", [WATER, LINEAR_H3, ATOM])
def test_unprojected(x):
    """B is the identity and the coordinates are the values."""
    coords = CartesianCoordinates(x.size // 3, project_rigid=False)
    coords.build(x)
    assert coords.primitives == ()
    assert np.array_equal(coords.weights, np.ones(x.size))
    values = coords.values(x)
    assert np.array_equal(values, x)
    assert values is not x
    assert np.array_equal(coords.b_matrix(x), np.eye(x.size))
    assert np.allclose(coords.b_pinv(x), np.eye(x.size), rtol=0, atol=1e-14)
    assert coords.min_singular_value(x) == pytest.approx(1.0)
    assert coords.n_internal_dof(x) == x.size


@pytest.mark.parametrize(("x", "rank"), GEOMETRIES)
def test_projector(x, rank):
    """P is symmetric, idempotent, removes the rigid modes and has the internal rank."""
    coords = CartesianCoordinates(x.size // 3, project_rigid=True)
    p = coords.b_matrix(x)
    assert np.allclose(p, p.T, rtol=0, atol=1e-14)
    assert np.allclose(p @ p, p, rtol=0, atol=1e-14)
    assert np.linalg.matrix_rank(p, tol=1e-6) == rank
    assert coords.n_internal_dof(x) == rank
    r = x.reshape(-1, 3)
    for axis in np.eye(3):
        translation = np.tile(axis, len(r))
        rotation = np.cross(axis, r - r.mean(axis=0)).ravel()
        assert np.allclose(p @ translation, 0.0, rtol=0, atol=1e-12)
        assert np.allclose(p @ rotation, 0.0, rtol=0, atol=1e-12)


@pytest.mark.parametrize("project_rigid", [False, True])
def test_step_is_exact_in_one_iteration(project_rigid):
    """The step returns x + dq, or x + P dq, in one iteration and leaves its inputs alone."""
    coords = CartesianCoordinates(3, project_rigid)
    x = WATER.copy()
    dq = np.random.default_rng(1).normal(scale=0.1, size=9)
    before = dq.copy()
    result = coords.step_cartesian(x, dq)
    expected = x + (coords.b_matrix(x) @ dq if project_rigid else dq)
    assert np.allclose(result.x, expected, rtol=0, atol=1e-15)
    assert (result.converged, result.iterations) == (True, 1)
    assert result.dx_norm == pytest.approx(np.linalg.norm(expected - x))
    assert np.array_equal(x, WATER)
    assert np.array_equal(dq, before)


def test_step_mask():
    """Only the masked entries of dq are applied."""
    coords = CartesianCoordinates(3, project_rigid=False)
    result = coords.step_cartesian(WATER, np.ones(9), mask=[2, 4])
    moved = np.zeros(9)
    moved[[2, 4]] = 1.0
    assert np.array_equal(result.x, WATER + moved)
    assert result.residual == 0.0


@pytest.mark.parametrize("project_rigid", [False, True])
def test_no_curvature(project_rigid):
    """K = 0: the internal Hessian is the pure projection, whatever the gradient."""
    coords = CartesianCoordinates(3, project_rigid)
    rng = np.random.default_rng(2)
    hessian = rng.normal(size=(9, 9))
    gradient = rng.normal(size=9)
    pinv = coords.b_pinv(WATER)
    assert np.array_equal(
        coords.hessian_to_internal(WATER, hessian, gradient), pinv.T @ hessian @ pinv
    )
    assert np.array_equal(coords.gradient_to_internal(WATER, gradient), pinv.T @ gradient)


def test_enforce():
    """There is nothing to enforce: any index raises."""
    coords = CartesianCoordinates(3, project_rigid=False)
    with pytest.raises(CoordinateError):
        coords.enforce(WATER, [0], [1.0])
    held = coords.enforce(WATER, [], [])
    assert np.array_equal(held, WATER)
    assert held is not WATER


def test_bad_input():
    """Wrong sizes are coordinate errors."""
    coords = CartesianCoordinates(3, project_rigid=False)
    with pytest.raises(CoordinateError):
        coords.values(np.zeros(6))
    with pytest.raises(CoordinateError):
        coords.step_cartesian(WATER, np.zeros(9), mask=[9])
    with pytest.raises(CoordinateError):
        CartesianCoordinates(0, project_rigid=False)
