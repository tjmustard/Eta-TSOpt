"""US-001: the finite-difference Hessian helper."""

import numpy as np
import pytest

from eta_tsopt.calculators._fd import fd_hessian

_RNG = np.random.default_rng(7)
_SEED = _RNG.normal(size=(6, 6))
MATRIX = 0.5 * (_SEED + _SEED.T)
ORIGIN = _RNG.normal(size=6)
COORDS = [[0.1, -0.2, 0.3], [1.1, 0.4, -0.5]]


def quadratic_forces(coords):
    """Forces of E = (x - x0)^T A (x - x0) / 2."""
    return (-MATRIX @ (np.ravel(coords) - ORIGIN)).reshape(-1, 3).tolist()


def test_quadratic_field_gives_the_exact_matrix():
    """The FD Hessian of a quadratic is its matrix, from 6N force calls."""
    calls = []

    def counted(coords):
        calls.append(coords)
        return quadratic_forces(coords)

    coords = [row[:] for row in COORDS]
    hessian, max_asym = fd_hessian(counted, coords, 0.005)
    np.testing.assert_allclose(hessian, MATRIX, rtol=0, atol=1e-8)
    assert np.array_equal(hessian, np.transpose(hessian))
    assert 0.0 <= max_asym < 1e-8
    assert len(calls) == 6 * 2
    assert coords == COORDS


def test_asymmetry_is_reported_and_removed():
    """A non-conservative field is symmetrised and its asymmetry returned."""
    skew = np.zeros((3, 3))
    skew[0, 1] = 1.0

    def forces(coords):
        return (-skew @ np.ravel(coords)).reshape(1, 3).tolist()

    hessian, max_asym = fd_hessian(forces, [[0.0, 0.0, 0.0]], 0.005)
    assert max_asym == pytest.approx(1.0)
    assert hessian[0][1] == hessian[1][0] == pytest.approx(0.5)


@pytest.mark.parametrize("step", [0.0, -0.005, float("nan"), float("inf")])
def test_bad_step(step):
    """A step that is not finite and positive is refused."""
    with pytest.raises(ValueError, match="step_bohr"):
        fd_hessian(quadratic_forces, COORDS, step)


@pytest.mark.parametrize("shape", [(1, 3), (2, 2), (3, 3)])
def test_wrongly_shaped_force(shape):
    """Forces that are not N x 3 are refused."""
    with pytest.raises(ValueError, match="not shaped"):
        fd_hessian(lambda coords: np.zeros(shape).tolist(), COORDS, 0.005)


@pytest.mark.parametrize("coords", [[], [[0.0, 0.0]]])
def test_wrongly_shaped_coordinates(coords):
    """Coordinates that are not N x 3 are refused."""
    with pytest.raises(ValueError, match="N x 3"):
        fd_hessian(quadratic_forces, coords, 0.005)
