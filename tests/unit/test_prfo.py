"""US-001 to US-005 and US-011: the Bofill update, P-RFO, refreshes, the index guard and stops."""

from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt import CalculatorRunError, CoordinateRankError
from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_SADDLES, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates
from eta_tsopt.opt import FMAX_SURFACE, GeodesicPRFOOptimizer, Objective
from eta_tsopt.opt.minimize import STOP_REASONS
from eta_tsopt.opt.prfo import bofill_update
from eta_tsopt.units import BOHR_ANGSTROM

DIAGNOSTIC_KEYS = {
    "stop_reason",
    "n_steps",
    "n_rejected",
    "fmax",
    "max_steps",
    "trust_radius_initial",
    "trust_radius_final",
    "n_hessian_refreshes",
    "n_fd_gradient_runs",
    "hessian_method",
    "coordinate_system",
    "calculator",
    "backtransform_fallbacks",
    "initial_hessian",
    "frozen_max_deviation",
    "ts_version",
    "mode_overlap",
    "followed_eigenvalue",
    "n_negative_eigenvalues",
    "min_singular_value",
}

MB_START = np.array([MB_SADDLES[0][0] + 0.15, MB_SADDLES[0][1], 0.0])


class OneAtom:
    """A test surface of one particle, given in Hartree and Angstrom."""

    def __init__(self, surface):
        """Set ``surface(x) -> (energy, gradient, hessian)``."""
        self.surface = surface
        self.calls = []

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, recording the point and whether a Hessian was asked for."""
        x = state.coords_array().ravel()
        self.calls.append((x, hessian))
        energy, gradient, matrix = self.surface(x)
        return SimpleNamespace(
            energy_hartree=energy,
            forces_hartree_per_bohr=-np.reshape(gradient, (1, 3)) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=matrix * BOHR_ANGSTROM**2 if hessian else None,
        )


def quadratic(*curvatures):
    """Return a calculator for ``sum(k x^2) / 2``."""
    k = np.array(curvatures, dtype=np.float64)
    return OneAtom(lambda x: (0.5 * float(k @ x**2), k * x, np.diag(k)))


def ridge(x):
    """A narrow Gaussian barrier in x, harmonic in y and z."""
    height, width = 0.01, 0.05
    bump = height * np.exp(-(x[0] ** 2) / (2.0 * width**2))
    energy = bump + 0.5 * (x[1] ** 2 + x[2] ** 2)
    gradient = np.array([-bump * x[0] / width**2, x[1], x[2]])
    curvature = bump * (x[0] ** 2 / width**2 - 1.0) / width**2
    return float(energy), gradient, np.diag([curvature, 1.0, 1.0])


class FailingMullerBrown(MullerBrownCalculator):
    """Müller-Brown that raises from its third call on."""

    calls = 0

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, or raise."""
        self.calls += 1
        if self.calls >= 3:
            raise CalculatorRunError("boom")
        return super().evaluate(state, forces=forces, hessian=hessian)


class FailingCoordinates(CartesianCoordinates):
    """Cartesian coordinates whose ``build`` raises."""

    def __init__(self, error):
        """Set the error to raise."""
        super().__init__(1, project_rigid=False)
        self.error = error

    def build(self, x):
        """Raise."""
        raise self.error


def cartesian():
    """One free particle."""
    return CartesianCoordinates(1, project_rigid=False)


def search(calculator, x0, *, coords=None, **settings):
    """Run a search on a one-particle calculator."""
    objective = Objective(calculator, muller_brown_state(0.0, 0.0))
    optimizer = GeodesicPRFOOptimizer(coords or cartesian(), **settings)
    return optimizer.optimize(objective, x0)


def position(result):
    """Return the final flat coordinates."""
    return result.ts_molecule.coords_array().ravel()


def test_bofill_secant_and_symmetry():
    """US-003: the updated matrix maps d to y and stays exactly symmetric."""
    rng = np.random.default_rng(20261205)
    h = rng.standard_normal((6, 6))
    h = h + h.T
    d, y = rng.standard_normal(6), rng.standard_normal(6)
    original = h.copy()
    new = bofill_update(h, d, y)
    np.testing.assert_allclose(new @ d, y, rtol=0, atol=1e-10)
    np.testing.assert_array_equal(new, new.T)
    np.testing.assert_array_equal(h, original)


def test_bofill_skips_a_vanishing_update():
    """US-003: nothing changes when |xi| |d| < 1e-12."""
    h = np.diag([1.0, -2.0, 3.0])
    d = np.array([0.1, 0.2, 0.3])
    np.testing.assert_array_equal(bofill_update(h, d, h @ d + 1e-13), h)


def test_quadratic_saddle():
    """A quadratic saddle is found."""
    result = search(quadratic(-1.0, 2.0, 3.0), [0.1, 0.1, 0.1], fmax=1e-8)
    assert result.converged, result.diagnostics
    assert result.diagnostics["n_steps"] <= 10
    np.testing.assert_allclose(position(result), 0.0, rtol=0, atol=1e-6)
    assert result.method_used == "prfo"
    assert result.tier_used == "none"
    assert result.irc_verified is False
    assert result.imaginary_freq_cm1 is None


@pytest.mark.parametrize("initial_mode, followed", [(None, -2.0), ((0.0, 1.0, 0.0), -1.0)])
def test_mode_following(initial_mode, followed):
    """US-001: the first followed mode is the lowest, or the one nearest ``initial_mode``."""
    result = search(
        quadratic(-2.0, -1.0, 3.0), [0.05, 0.05, 0.05], initial_mode=initial_mode, max_steps=1
    )
    assert result.diagnostics["followed_eigenvalue"][0] == pytest.approx(followed)
    assert len(result.diagnostics["mode_overlap"]) == (0 if initial_mode is None else 1)


def test_no_refresh_left():
    """US-002: with no refresh allowed, the third wrong count stops the run."""
    result = search(quadratic(1.0, 2.0, 3.0), [0.1, 0.1, 0.1], max_hessian_refreshes=0)
    assert result.diagnostics["stop_reason"] == "max_hessian_refreshes"
    assert result.converged is False
    assert result.diagnostics["n_steps"] == 2
    assert result.n_hess_calls == 1


def test_refreshes_are_bounded():
    """US-002: three refreshes, then stop."""
    result = search(quadratic(1.0, 2.0, 3.0), [0.1, 0.1, 0.1])
    assert result.diagnostics["stop_reason"] == "max_hessian_refreshes"
    assert result.diagnostics["n_hessian_refreshes"] == 3
    assert result.n_hess_calls == 4


def test_index_guard():
    """US-011: a step off the ridge is taken back and an exact Hessian is used there."""
    calculator = OneAtom(ridge)
    result = search(calculator, [0.049, 0.0, 0.0], fmax=1e-8)
    assert result.converged, result.diagnostics
    np.testing.assert_allclose(position(result), 0.0, rtol=0, atol=1e-6)
    assert result.diagnostics["n_rejected"] == 1
    assert result.n_hess_calls == 2
    assert result.diagnostics["n_negative_eigenvalues"][:3] == [1, 1, 0]
    second, _ = calculator.calls[1]
    fourth, fourth_is_hessian = calculator.calls[3]
    assert fourth_is_hessian
    np.testing.assert_array_equal(fourth, second)


def test_index_guard_with_no_refresh_left():
    """US-011: the run stops at the point the rejected step left."""
    calculator = OneAtom(ridge)
    result = search(calculator, [0.049, 0.0, 0.0], fmax=1e-8, max_hessian_refreshes=0)
    assert result.diagnostics["stop_reason"] == "max_hessian_refreshes"
    assert result.diagnostics["n_steps"] == 2
    assert result.diagnostics["n_rejected"] == 1
    assert result.n_hess_calls == 1
    second, _ = calculator.calls[1]
    np.testing.assert_array_equal(position(result), second)
    assert result.energy_ha == pytest.approx(ridge(second)[0])


@pytest.mark.parametrize(
    "stop_reason, calculator, coords, settings",
    [
        ("converged", MullerBrownCalculator, None, {}),
        ("calculator_error", FailingMullerBrown, None, {}),
        (
            "coordinate_error",
            MullerBrownCalculator,
            FailingCoordinates(CoordinateRankError(3, 2)),
            {},
        ),
        ("max_steps", MullerBrownCalculator, None, {"max_steps": 1}),
        ("max_hessian_refreshes", lambda: quadratic(1.0, 2.0, 3.0), None, {}),
    ],
)
def test_stop_reasons_and_diagnostics(stop_reason, calculator, coords, settings):
    """US-004 and US-005: each stop is reported with every key, and none raises."""
    result = search(calculator(), MB_START, coords=coords, fmax=FMAX_SURFACE, **settings)
    assert stop_reason in STOP_REASONS
    assert result.diagnostics["stop_reason"] == stop_reason
    assert result.converged is (stop_reason == "converged")
    errored = stop_reason.endswith("_error")
    assert set(result.diagnostics) == DIAGNOSTIC_KEYS | ({"error"} if errored else set())
    assert result.diagnostics["initial_hessian"] == "exact"
    assert result.diagnostics["frozen_max_deviation"] == []
    assert np.isfinite(position(result)).all()
    assert bool(np.isnan(result.energy_ha)) is (stop_reason == "coordinate_error")


def test_other_exceptions_propagate():
    """US-005: only calculator and coordinate errors are caught."""
    with pytest.raises(TypeError, match="bug"):
        search(MullerBrownCalculator(), MB_START, coords=FailingCoordinates(TypeError("bug")))


@pytest.mark.parametrize(
    "settings",
    [
        {"trust_radius": 0.0},
        {"trust_radius": 0.16},
        {"initial_mode": (0.0, 0.0, 0.0)},
        {"initial_mode": np.eye(3)},
        {"initial_mode": (1.0, 0.0)},
    ],
)
def test_argument_validation(settings):
    """US-001: bad arguments raise."""
    with pytest.raises(ValueError):
        search(MullerBrownCalculator(), MB_START, **settings)


def test_counters_are_deltas_and_x0_is_kept():
    """US-001: a reused ``Objective`` does not inflate the counts."""
    objective = Objective(MullerBrownCalculator(), muller_brown_state(0.0, 0.0))
    optimizer = GeodesicPRFOOptimizer(cartesian(), fmax=FMAX_SURFACE)
    x0 = MB_START.copy()
    first = optimizer.optimize(objective, x0)
    second = optimizer.optimize(objective, x0)
    assert (second.n_grad_calls, second.n_hess_calls) == (first.n_grad_calls, first.n_hess_calls)
    assert objective.n_grad_calls == 2 * first.n_grad_calls
    np.testing.assert_array_equal(x0, MB_START)
