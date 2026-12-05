"""US-001 to US-008: the minimiser's parts, settings, failure semantics and diagnostics."""

import dataclasses

import numpy as np
import pytest

import eta_tsopt
from eta_tsopt import CalculatorRunError, CoordinateRankError, InternalPrimitive
from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_MINIMA, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates, GeodesicInternals
from eta_tsopt.opt import (
    FMAX_PHYSICAL,
    FMAX_SURFACE,
    GeodesicMinimizer,
    Objective,
    minimize,
)
from eta_tsopt.units import HARTREE_EV

START = np.array([MB_MINIMA[0][0] + 0.10, MB_MINIMA[0][1] + 0.10, 0.0])

WATER = np.array([0.0, 0.0, 0.117, 0.0, 0.757, -0.469, 0.0, -0.757, -0.469])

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
}


class FailingCalculator(MullerBrownCalculator):
    """Müller-Brown that raises from a chosen call on."""

    def __init__(self, error, fail_at=3):
        """Set the error and the 1-based call that first raises it."""
        super().__init__()
        self.error, self.fail_at, self.calls = error, fail_at, 0

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, or raise."""
        self.calls += 1
        if self.calls >= self.fail_at:
            raise self.error
        return super().evaluate(state, forces=forces, hessian=hessian)


class FailingCoordinates(CartesianCoordinates):
    """Cartesian coordinates whose ``build`` raises from a chosen call on."""

    def __init__(self, error, fail_at=1):
        """Set the error and the 1-based build that first raises it."""
        super().__init__(1, project_rigid=False)
        self.error, self.fail_at, self.builds = error, fail_at, 0

    def build(self, x):
        """Build, or raise."""
        self.builds += 1
        if self.builds >= self.fail_at:
            raise self.error
        super().build(x)


def run(calculator=None, coords=None, objective=None, **settings):
    """Minimise Müller-Brown from the shared start."""
    objective = objective or Objective(
        calculator or MullerBrownCalculator(), muller_brown_state(0.0, 0.0)
    )
    settings.setdefault("fmax", FMAX_SURFACE)
    minimizer = GeodesicMinimizer(coords or CartesianCoordinates(1, False), **settings)
    return minimizer.minimize(objective, START)


def check_diagnostics(result, stop_reason):
    """Every run reports every key; ``error`` only on the error stops."""
    keys = set(result.diagnostics)
    failed = stop_reason in ("calculator_error", "coordinate_error")
    assert keys == DIAGNOSTIC_KEYS | ({"error"} if failed else set())
    assert result.diagnostics["stop_reason"] == stop_reason
    assert result.diagnostics["stop_reason"] in minimize.STOP_REASONS
    assert result.converged is (stop_reason == "converged")


def test_objective_exposes_what_it_binds():
    """US-001: the properties return the bound objects."""
    calculator, template = MullerBrownCalculator(), muller_brown_state(0.0, 0.0)
    objective = Objective(calculator, template)
    assert objective.calculator is calculator
    assert objective.template is template
    with pytest.raises(AttributeError):
        objective.template = template


def test_constants():
    """US-002: the constant values."""
    assert FMAX_PHYSICAL == 0.02 / HARTREE_EV
    assert FMAX_SURFACE == 1e-4
    assert minimize.TRUST_RADIUS_MAX == 0.15
    assert minimize.STOP_REASONS == (
        "converged",
        "max_steps",
        "max_hessian_refreshes",
        "min_trust_radius",
        "calculator_error",
        "coordinate_error",
    )
    assert minimize.TRUST_RADIUS_MIN == 1e-10


def test_result_is_frozen_and_x_is_read_only():
    """US-002: the result and its coordinates cannot be changed; ``x0`` is left alone."""
    start = START.copy()
    result = run()
    np.testing.assert_array_equal(START, start)
    with pytest.raises(ValueError):
        result.x[0] = 0.0
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.converged = False
    np.testing.assert_array_equal(result.molecule.coords_array().ravel(), result.x)


def test_reduced_basis_on_water():
    """US-003: rank 3, B B+ B = B and an orthonormal U_r."""
    coords = GeodesicInternals(["O", "H", "H"])
    coords.build(WATER)
    basis = minimize.reduced_basis(coords, WATER)
    assert basis.rank == 3
    assert basis.u_r.shape == (len(coords.primitives), 3)
    np.testing.assert_allclose(basis.b @ basis.b_pinv @ basis.b, basis.b, rtol=0, atol=1e-10)
    np.testing.assert_allclose(basis.u_r.T @ basis.u_r, np.eye(3), rtol=0, atol=1e-12)


def test_frozen_projector_spans_the_null_space():
    """US-004: frozen rows do not move; nothing frozen gives the identity."""
    coords = GeodesicInternals(["O", "H", "H"])
    coords.build(WATER)
    u_r = minimize.reduced_basis(coords, WATER).u_r
    free = minimize.frozen_projector(u_r, (0,))
    assert free.shape == (3, 2)
    np.testing.assert_allclose(u_r[0] @ free, 0.0, atol=1e-12)
    np.testing.assert_array_equal(minimize.frozen_projector(u_r, ()), np.eye(3))


def test_rfo_step_goes_downhill_on_indefinite_curvature():
    """The step lowers a mode of either curvature, also without a component on the lowest."""
    h = np.diag([-1.0, 2.0])
    step = minimize.rfo_min_step(h, np.array([0.1, 0.1]))
    assert (step < 0.0).all()
    step = minimize.rfo_min_step(h, np.array([0.0, 0.1]))
    assert np.isfinite(step).all()
    assert step[0] == 0.0 and step[1] < 0.0


def test_bfgs_meets_the_secant_condition():
    """H_new d = y, exactly symmetric."""
    rng = np.random.default_rng(20261205)
    a = rng.standard_normal((6, 6))
    h = 0.5 * (a + a.T) + 6.0 * np.eye(6)
    d = rng.standard_normal(6)
    y = d + 0.1 * rng.standard_normal(6)
    assert y @ d > 0
    new = minimize.bfgs_update(h, d, y)
    np.testing.assert_allclose(new @ d, y, rtol=0, atol=1e-10)
    np.testing.assert_array_equal(new, new.T)


def test_bfgs_skips_without_positive_curvature():
    """H is returned unchanged when y.d <= 1e-12."""
    h = np.diag([2.0, 3.0])
    before = h.copy()
    d = np.array([1.0, 0.0])
    for y in (-d, np.array([0.0, 1.0])):
        np.testing.assert_array_equal(minimize.bfgs_update(h, d, y), before)


@pytest.mark.parametrize("index", [-1, 4])
def test_frozen_index_out_of_range(index):
    """US-004: an index outside water's four primitives is a ValueError."""
    coords = GeodesicInternals(["O", "H", "H"])
    objective = Objective(MullerBrownCalculator(), eta_tsopt.Molecule(**water_state()))
    minimizer = GeodesicMinimizer(coords, fmax=1e-4, frozen_primitive_indices=(index,))
    with pytest.raises(ValueError, match="out of range"):
        minimizer.minimize(objective, WATER)


def water_state():
    """The fields of a neutral singlet water molecule."""
    return {
        "symbols": ["O", "H", "H"],
        "coordinates": WATER.reshape(3, 3).tolist(),
        "charge": 0,
        "spin_multiplicity": 1,
    }


class Slope:
    """A surface linear in the y coordinate of the first hydrogen."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and forces of the slope."""
        gradient = np.zeros((3, 3))
        gradient[1, 1] = -0.01
        return eta_tsopt.EvalResult(
            energy_hartree=-0.01 * state.coordinates[1][1],
            forces_hartree_per_bohr=-gradient,
        )


class ShufflingCoordinates(GeodesicInternals):
    """Water internals whose primitives change order from the third build on."""

    builds = 0

    def build(self, x):
        """Build and count."""
        self.builds += 1
        super().build(x)

    @property
    def primitives(self):
        """The primitives, reversed after the second build."""
        primitives = super().primitives
        return primitives[::-1] if self.builds > 2 else primitives


def test_a_frozen_primitive_that_changes_stops_the_run():
    """US-004: the rebuild check gives ``coordinate_error``."""
    coords = ShufflingCoordinates(
        ["O", "H", "H"], active_primitives=(InternalPrimitive(kind="bond", atoms=(0, 2), weight=1),)
    )
    objective = Objective(Slope(), eta_tsopt.Molecule(**water_state()))
    minimizer = GeodesicMinimizer(coords, fmax=1e-6, frozen_primitive_indices=(0,))
    result = minimizer.minimize(objective, WATER)
    check_diagnostics(result, "coordinate_error")
    assert result.diagnostics["error"] == "frozen primitive 0 changed on rebuild"


def test_exact_initial_hessian_costs_one_call():
    """US-006: one Hessian call, which also supplies E and g."""
    result = run(initial_hessian="exact")
    check_diagnostics(result, "converged")
    assert result.n_hess_calls == 1
    assert result.n_grad_calls == result.diagnostics["n_steps"]
    assert result.diagnostics["initial_hessian"] == "exact"
    assert result.diagnostics["hessian_method"] == "analytic"


@pytest.mark.parametrize(
    "settings",
    [{"initial_hessian": "unit"}, {"trust_radius": 0.0}, {"trust_radius": 0.16}],
)
def test_bad_settings_raise(settings):
    """US-005 and US-006: disallowed values are ValueErrors."""
    with pytest.raises(ValueError):
        GeodesicMinimizer(CartesianCoordinates(1, False), fmax=FMAX_SURFACE, **settings)


def test_converged_run_reports_every_key():
    """US-008: the keys and values of a converged run."""
    result = run()
    check_diagnostics(result, "converged")
    d = result.diagnostics
    assert result.gradient_max <= FMAX_SURFACE
    assert result.n_grad_calls == d["n_steps"] + 1
    assert result.n_hess_calls == 0
    assert d["initial_hessian"] == "identity"
    assert d["coordinate_system"] == "CartesianCoordinates"
    assert d["calculator"] == "MullerBrownCalculator"
    assert d["ts_version"] == eta_tsopt.__version__
    assert d["frozen_max_deviation"] == []
    assert d["n_hessian_refreshes"] == 0
    assert d["trust_radius_initial"] == 0.15
    assert 0.0 < d["trust_radius_final"] <= 0.15


@pytest.mark.parametrize(
    "error", [CalculatorRunError("boom"), RuntimeError("boom")], ids=["calculator", "wrapped"]
)
def test_calculator_failure_keeps_the_last_good_point(error):
    """US-007: the third call fails; the result holds an earlier evaluated point."""
    result = run(calculator=FailingCalculator(error))
    check_diagnostics(result, "calculator_error")
    assert "boom" in result.diagnostics["error"]
    assert result.n_grad_calls == 3
    assert result.diagnostics["n_steps"] == 1
    value = Objective(MullerBrownCalculator(), muller_brown_state(0.0, 0.0)).at(result.x)
    assert result.energy_eh == value.energy_eh
    assert result.gradient_max == np.abs(value.gradient_eh_per_ang).max()


def test_failure_on_the_first_evaluation():
    """US-007: nothing evaluated gives x0 and ``nan``."""
    result = run(calculator=FailingCalculator(CalculatorRunError("boom"), fail_at=1))
    check_diagnostics(result, "calculator_error")
    np.testing.assert_array_equal(result.x, START)
    assert np.isnan(result.energy_eh) and np.isnan(result.gradient_max)


def test_coordinate_failure():
    """US-007: a rank error from ``build`` stops the run."""
    result = run(coords=FailingCoordinates(CoordinateRankError(3, 2)))
    check_diagnostics(result, "coordinate_error")
    assert "rank deficient" in result.diagnostics["error"]
    np.testing.assert_array_equal(result.x, START)


def test_coordinate_failure_after_a_step():
    """US-007: x, energy and gradient stay those of one point."""
    result = run(coords=FailingCoordinates(CoordinateRankError(3, 2), fail_at=3))
    check_diagnostics(result, "coordinate_error")
    value = Objective(MullerBrownCalculator(), muller_brown_state(0.0, 0.0)).at(result.x)
    assert result.energy_eh == value.energy_eh
    assert result.gradient_max == np.abs(value.gradient_eh_per_ang).max()


def test_other_exceptions_propagate():
    """US-007: a TypeError is a bug, not a stop reason."""
    with pytest.raises(TypeError, match="bug"):
        run(coords=FailingCoordinates(TypeError("bug")))


def test_max_steps():
    """US-007: the cap stops the run."""
    result = run(max_steps=2)
    check_diagnostics(result, "max_steps")
    assert result.diagnostics["n_steps"] == 2
    assert result.n_grad_calls == 3


def test_counts_are_deltas_on_a_reused_objective():
    """US-007: earlier calls do not inflate the counts."""
    objective = Objective(MullerBrownCalculator(), muller_brown_state(0.0, 0.0))
    first = run(objective=objective, initial_hessian="exact")
    second = run(objective=objective, initial_hessian="exact")
    assert (second.n_grad_calls, second.n_hess_calls) == (first.n_grad_calls, 1)
    assert objective.n_hess_calls == 2
    assert second.diagnostics["n_fd_gradient_runs"] == 0
