"""US-010: a rejected step always shrinks the trust radius, and the radius has a floor."""

from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_MINIMA, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates
from eta_tsopt.opt import FMAX_SURFACE, GeodesicMinimizer, Objective
from eta_tsopt.units import BOHR_ANGSTROM


class NoisyMullerBrown(MullerBrownCalculator):
    """Müller-Brown with deterministic energy noise that the forces know nothing about."""

    def __init__(self):
        """Start with no evaluated points."""
        super().__init__()
        self.points = []

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate and record the point."""
        x, y, _ = state.coords_array()[0]
        self.points.append(state.coords_array().tobytes())
        result = super().evaluate(state, forces=forces, hessian=hessian)
        noise = 1e-6 * np.sin(1e6 * x + 7.3e5 * y + 0.5)
        return result.model_copy(update={"energy_hartree": result.energy_hartree + noise})


class OneBadEnergy:
    """``|x|^2 / 2`` whose second evaluation is 1 Hartree too high."""

    def __init__(self):
        """Start with no evaluated points."""
        self.points = []

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate and record the point."""
        x = state.coords_array().ravel()
        self.points.append(x)
        penalty = 1.0 if len(self.points) == 2 else 0.0
        return SimpleNamespace(
            energy_hartree=0.5 * float(x @ x) + penalty,
            forces_hartree_per_bohr=-x.reshape(1, 3) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=np.eye(3) * BOHR_ANGSTROM**2 if hessian else None,
        )


def minimize(calculator, start, **settings):
    """Minimise a one-particle calculator."""
    objective = Objective(calculator, muller_brown_state(0.0, 0.0))
    minimizer = GeodesicMinimizer(CartesianCoordinates(1, project_rigid=False), **settings)
    return minimizer.minimize(objective, start)


@pytest.mark.parametrize("offset", [(0.10, 0.10), (-0.10, -0.05)])
@pytest.mark.parametrize("minimum", MB_MINIMA)
def test_no_point_is_evaluated_twice(minimum, offset):
    """Every trial after a rejection is a new point."""
    calculator = NoisyMullerBrown()
    start = [minimum[0] + offset[0], minimum[1] + offset[1], 0.0]
    minimize(calculator, start, fmax=FMAX_SURFACE)
    assert len(calculator.points) == len(set(calculator.points))


def test_the_floor_stops_the_run():
    """Below the floor the run stops at the last accepted point."""
    result = minimize(NoisyMullerBrown(), [-0.458224, 1.541726, 0.0], fmax=FMAX_SURFACE)
    assert result.diagnostics["stop_reason"] == "min_trust_radius", result.diagnostics
    assert result.converged is False
    assert result.diagnostics["trust_radius_final"] < 1e-10
    assert result.diagnostics["n_steps"] < 200
    assert "error" not in result.diagnostics
    np.testing.assert_allclose(result.x, [-0.558224, 1.441726, 0.0], rtol=0, atol=1e-3)
    print(
        f"n_steps={result.diagnostics['n_steps']} "
        f"error={np.abs(result.x[:2] - MB_MINIMA[0]).max():.1e}"
    )


def test_a_rejected_step_shrinks_the_radius_below_its_length():
    """A short rejected step is not repeated."""
    calculator = OneBadEnergy()
    result = minimize(
        calculator, [0.05, 0.0, 0.0], fmax=1e-8, trust_radius=0.15, initial_hessian="exact"
    )
    assert not np.array_equal(calculator.points[2], calculator.points[1])
    assert result.diagnostics["n_rejected"] == 1
    assert result.converged, result.diagnostics
    np.testing.assert_allclose(result.x, 0.0, rtol=0, atol=1e-6)
