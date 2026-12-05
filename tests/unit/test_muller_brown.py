"""US-003, US-005 and US-006 for the Müller-Brown surface."""

import numpy as np
import pytest
from scipy.optimize import root

from eta_tsopt import Molecule
from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_MINIMA, MB_SADDLES, muller_brown_state
from eta_tsopt.opt import Objective

SADDLE_ENERGIES = (-40.665, -72.249)
MINIMUM_ENERGIES = (-146.70, -108.17, -80.77)
REFERENCES = list(zip(MB_SADDLES + MB_MINIMA, SADDLE_ENERGIES + MINIMUM_ENERGIES, strict=True))


def evaluate(point, hessian=True, calculator=None):
    """Return energy, gradient and Hessian in Müller-Brown units."""
    objective = Objective(calculator or MullerBrownCalculator(), muller_brown_state(0.0, 0.0))
    return objective.at(np.array(point, dtype=float), hessian=hessian)


def test_reference_points_are_the_pinned_ones():
    """Reference points are the pinned ones."""
    assert MB_SADDLES == ((-0.82200, 0.62431), (0.21249, 0.29299))
    assert MB_MINIMA == ((-0.558224, 1.441726), (0.623499, 0.028038), (-0.050011, 0.466694))


def test_formula_and_units():
    """Formula and units."""
    A, a = (-200, -100, -170, 15), (-1, -1, -6.5, 0.7)
    b, c = (0, 0, 11, 0.6), (-10, -10, -6.5, 0.7)
    x0, y0 = (1, 0, -0.5, -1), (0, 0.5, 1.5, 1)
    x, y, z = 0.1, 0.4, 0.03
    expected = 0.5 * 1000.0 * z**2 + sum(
        A[k]
        * np.exp(
            a[k] * (x - x0[k]) ** 2 + b[k] * (x - x0[k]) * (y - y0[k]) + c[k] * (y - y0[k]) ** 2
        )
        for k in range(4)
    )
    result = MullerBrownCalculator().evaluate(muller_brown_state(x, y, z), hessian=True)
    assert result.energy_hartree == pytest.approx(expected, rel=1e-13)
    assert result.hessian_max_asymmetry == 0.0


@pytest.mark.parametrize(("point", "energy"), REFERENCES)
def test_reference_points_are_stationary(point, energy):
    """Reference points are stationary."""
    assert np.linalg.norm(evaluate((*point, 0.0)).gradient_eh_per_ang) < 1e-2


@pytest.mark.parametrize(("point", "energy"), REFERENCES)
def test_root_finding_confirms_reference_points(point, energy):
    """Root finding confirms reference points."""

    def gradient(xy):
        """Return the (x, y) gradient."""
        return evaluate((*xy, 0.0), hessian=False).gradient_eh_per_ang[:2]

    found = root(gradient, point, tol=1e-12)
    assert found.success
    assert np.linalg.norm(found.x - point) < 1e-3
    assert evaluate((*found.x, 0.0)).energy_eh == pytest.approx(energy, abs=1e-2)


@pytest.mark.parametrize("point", MB_SADDLES)
def test_saddles_have_one_negative_curvature(point):
    """Saddles have one negative curvature."""
    low, high = np.linalg.eigvalsh(evaluate((*point, 0.0)).hessian_eh_per_ang2[:2, :2])
    assert low < 0 < high


@pytest.mark.parametrize("point", MB_MINIMA)
def test_minima_have_positive_curvatures(point):
    """Minima have positive curvatures."""
    assert (np.linalg.eigvalsh(evaluate((*point, 0.0)).hessian_eh_per_ang2[:2, :2]) > 0).all()


@pytest.mark.parametrize("k_z", [1000.0, 250.0])
def test_z_curvature_is_k_z(k_z):
    """Z curvature is k z."""
    result = MullerBrownCalculator(k_z=k_z).evaluate(muller_brown_state(0.1, 0.4), hessian=True)
    hessian = evaluate((0.1, 0.4, 0.0), calculator=MullerBrownCalculator(k_z=k_z))
    assert hessian.hessian_eh_per_ang2[2, 2] == pytest.approx(k_z, rel=1e-15)
    assert (result.hessian_hartree_per_bohr2[2, :2] == 0).all()


def test_default_k_z():
    """Default k z."""
    assert MullerBrownCalculator().k_z == 1000.0


def test_two_atoms_are_rejected():
    """Two atoms are rejected."""
    state = Molecule(
        symbols=["H", "H"], coordinates=[[0, 0, 0], [1, 0, 0]], charge=0, spin_multiplicity=1
    )
    with pytest.raises(ValueError, match="exactly 1 atom"):
        MullerBrownCalculator().evaluate(state)


def test_derivatives_match_finite_differences():
    """Derivatives match finite differences."""
    rng = np.random.default_rng(20261205)
    h = 1e-5
    for _ in range(8):
        x = rng.uniform([-1.2, 0.0, -0.2], [0.8, 1.7, 0.2])
        value = evaluate(x)
        plus = [evaluate(x + step) for step in h * np.eye(3)]
        minus = [evaluate(x - step) for step in h * np.eye(3)]
        fd_gradient = [(p.energy_eh - m.energy_eh) / (2 * h) for p, m in zip(plus, minus)]
        fd_hessian = [
            (p.gradient_eh_per_ang - m.gradient_eh_per_ang) / (2 * h) for p, m in zip(plus, minus)
        ]
        np.testing.assert_allclose(value.gradient_eh_per_ang, fd_gradient, rtol=1e-6, atol=1e-8)
        np.testing.assert_allclose(value.hessian_eh_per_ang2, fd_hessian, rtol=1e-6, atol=1e-8)
