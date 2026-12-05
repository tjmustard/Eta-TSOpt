"""US-007: the curvature term of the internal Hessian."""

import numpy as np
import pytest
from test_geodesic_primitives import built

from eta_tsopt.coords import CartesianCoordinates

STEP = 1e-4


def second_differences(system, x):
    """Return the central second differences of the values, shape ``(M, 3N, 3N)``."""
    shifts = STEP * np.eye(x.size)
    out = np.zeros((len(system.primitives), x.size, x.size))
    for a, da in enumerate(shifts):
        for b, db in enumerate(shifts):
            out[:, a, b] = (
                system.values(x + da + db)
                - system.values(x + da - db)
                - system.values(x - da + db)
                + system.values(x - da - db)
            ) / (4 * STEP**2)
    return out


def symmetric(size, seed):
    """Return a random symmetric matrix."""
    matrix = np.random.default_rng(seed).normal(size=(size, size))
    return 0.5 * (matrix + matrix.T)


@pytest.mark.parametrize("name", ["bent_h3", "water"])
def test_curvature_against_second_differences(name):
    """K equals sum_m g_q,m w_m d2q_m/dx2, and enters the Hessian as H - K."""
    system, x = built(name)
    gradient = np.random.default_rng(20261205).normal(size=x.size)
    g_q = system.gradient_to_internal(x, gradient)
    reference = np.einsum("m,mab->ab", g_q * system.weights, second_differences(system, x))
    assert np.max(np.abs(reference)) > 0.1  # the term is not trivially zero

    # With H = 0 the transform returns -(B+)^T K B+.
    pinv = system.b_pinv(x)
    transformed = system.hessian_to_internal(x, np.zeros((x.size, x.size)), gradient)
    assert np.allclose(transformed, -pinv.T @ reference @ pinv, rtol=0, atol=1e-4)
    assert np.max(np.abs(system._curvature(x, gradient) - reference)) < 1e-5


def test_curvature_is_symmetric():
    """K is symmetrised."""
    system, x = built("cyclohexene")
    gradient = np.random.default_rng(5).normal(size=x.size)
    curvature = system._curvature(x, gradient)
    assert np.array_equal(curvature, curvature.T)


@pytest.mark.parametrize("name", ["water", "linear_h3", "ethane"])
def test_zero_gradient_gives_the_plain_projection(name):
    """With g_x = 0 the result is exactly (B+)^T H B+."""
    system, x = built(name)
    hessian = symmetric(x.size, 6)
    pinv = system.b_pinv(x)
    result = system.hessian_to_internal(x, hessian, np.zeros(x.size))
    assert np.array_equal(result, pinv.T @ hessian @ pinv)


def test_inputs_are_not_modified():
    """The transform is pure."""
    system, x = built("water")
    hessian, gradient, geometry = symmetric(9, 7), np.ones(9), x.copy()
    before = hessian.copy()
    system.hessian_to_internal(geometry, hessian, gradient)
    assert np.array_equal(hessian, before)
    assert np.array_equal(gradient, np.ones(9))
    assert np.array_equal(geometry, x)


def test_cartesian_has_no_curvature():
    """On Cartesian coordinates K = 0."""
    coords = CartesianCoordinates(3, project_rigid=False)
    x = built("water")[1]
    hessian = symmetric(9, 8)
    result = coords.hessian_to_internal(x, hessian, np.ones(9))
    assert np.allclose(result, hessian, rtol=0, atol=1e-13)
