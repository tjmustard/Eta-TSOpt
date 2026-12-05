"""US-002 and US-007: the Objective converts units, counts calls and validates results."""

import dataclasses
from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt import CalculatorRunError, CalculatorUnavailableError
from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import muller_brown_state
from eta_tsopt.opt import Objective, ObjectiveValue

X = np.array([0.1, 0.4, 0.02])


def make(calculator=None):
    """Return an Objective on a one-atom template."""
    return Objective(calculator or MullerBrownCalculator(), muller_brown_state(0.0, 0.0))


def analytic_gradient(x):
    """The Müller-Brown gradient, written out independently of the module."""
    A = np.array([-200, -100, -170, 15.0])
    a, b = np.array([-1, -1, -6.5, 0.7]), np.array([0, 0, 11, 0.6])
    c = np.array([-10, -10, -6.5, 0.7])
    dx, dy = x[0] - np.array([1, 0, -0.5, -1.0]), x[1] - np.array([0, 0.5, 1.5, 1.0])
    terms = A * np.exp(a * dx**2 + b * dx * dy + c * dy**2)
    return np.array(
        [
            np.sum(terms * (2 * a * dx + b * dy)),
            np.sum(terms * (b * dx + 2 * c * dy)),
            1000.0 * x[2],
        ]
    )


class FakeEngine:
    """Returns whatever fields it was given; or raises."""

    def __init__(self, error=None, **fields):
        """Set the error to raise or the result fields."""
        self.error = error
        self.fields = {
            "energy_hartree": -1.0,
            "forces_hartree_per_bohr": [[0.0, 0.0, 0.0]],
            "hessian_hartree_per_bohr2": np.eye(3).tolist(),
            **fields,
        }

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the fake result or raise."""
        if self.error is not None:
            raise self.error
        return SimpleNamespace(**self.fields)


def test_gradient_is_converted_exactly():
    """Gradient is converted exactly."""
    value = make().at(X)
    np.testing.assert_allclose(value.gradient_eh_per_ang, analytic_gradient(X), rtol=0, atol=1e-12)
    assert value.gradient_eh_per_ang.shape == (3,)
    assert value.hessian_eh_per_ang2 is None


def test_value_is_frozen():
    """Value is frozen."""
    value = make().at(X)
    assert isinstance(value, ObjectiveValue)
    with pytest.raises(dataclasses.FrozenInstanceError):
        value.energy_eh = 0.0


def test_calls_are_counted_by_kind():
    """Calls are counted by kind."""
    objective = make()
    for _ in range(3):
        objective.at(X)
    assert objective.last_hessian_method is None
    for _ in range(2):
        objective.at(X, hessian=True)
    assert (objective.n_grad_calls, objective.n_hess_calls) == (3, 2)
    assert objective.n_fd_gradient_runs == 0
    assert objective.last_hessian_method == "analytic"
    with pytest.raises(AttributeError):
        objective.n_grad_calls = 0


def test_fd_gradient_runs_accumulate():
    """Fd gradient runs accumulate."""
    objective = make(FakeEngine(fd_gradient_runs=12, hessian_method="finite_difference"))
    objective.at(X, hessian=True)
    objective.at(X, hessian=True)
    assert objective.n_fd_gradient_runs == 24
    assert objective.last_hessian_method == "finite_difference"


def test_foreign_exception_is_chained():
    """Foreign exception is chained."""
    original = RuntimeError("boom")
    objective = make(FakeEngine(error=original))
    with pytest.raises(CalculatorRunError) as caught:
        objective.at(X)
    assert caught.value.__cause__ is original
    with pytest.raises(CalculatorRunError):
        objective.at(X, hessian=True)
    assert (objective.n_grad_calls, objective.n_hess_calls) == (1, 1)


def test_calculator_error_propagates_unchanged():
    """Calculator error propagates unchanged."""
    original = CalculatorUnavailableError("no binary")
    with pytest.raises(CalculatorUnavailableError) as caught:
        make(FakeEngine(error=original)).at(X)
    assert caught.value is original


@pytest.mark.parametrize(
    ("fields", "hessian"),
    [
        ({"energy_hartree": float("nan")}, False),
        ({"energy_hartree": None}, False),
        ({"forces_hartree_per_bohr": None}, False),
        ({"forces_hartree_per_bohr": [0.0, 0.0, 0.0]}, False),
        ({"forces_hartree_per_bohr": [[0.0, float("inf"), 0.0]]}, False),
        ({"forces_hartree_per_bohr": [[0.0, 0.0], [0.0]]}, False),
        ({"hessian_hartree_per_bohr2": None}, True),
        ({"hessian_hartree_per_bohr2": np.eye(6)}, True),
        ({"hessian_hartree_per_bohr2": np.full((3, 3), np.nan)}, True),
    ],
)
def test_unusable_results_are_run_errors(fields, hessian):
    """Unusable results are run errors."""
    objective = make(FakeEngine(**fields))
    with pytest.raises(CalculatorRunError):
        objective.at(X, hessian=hessian)
    assert objective.n_grad_calls + objective.n_hess_calls == 1


def test_eta_shaped_list_engine():
    """Eta shaped list engine."""

    class EtaEngine:
        """An eta-shaped engine: plain object, list fields, no ``fd_gradient_runs``."""

        def evaluate(self, state, *, forces=True, hessian=False):
            """Return the surface's result as lists."""
            result = MullerBrownCalculator().evaluate(state, forces=forces, hessian=hessian)
            matrix = result.hessian_hartree_per_bohr2
            return SimpleNamespace(
                energy_hartree=result.energy_hartree,
                forces_hartree_per_bohr=result.forces_hartree_per_bohr.tolist(),
                hessian_hartree_per_bohr2=None if matrix is None else matrix.tolist(),
                hessian_method=result.hessian_method,
            )

    eta, reference = make(EtaEngine()), make()
    for hessian in (False, True):
        got, expected = eta.at(X, hessian=hessian), reference.at(X, hessian=hessian)
        assert got.energy_eh == expected.energy_eh
        assert np.array_equal(got.gradient_eh_per_ang, expected.gradient_eh_per_ang)
        if hessian:
            assert np.array_equal(got.hessian_eh_per_ang2, expected.hessian_eh_per_ang2)
        else:
            assert got.hessian_eh_per_ang2 is None
    assert eta.n_fd_gradient_runs == 0
    assert eta.last_hessian_method == "analytic"


def test_inputs_are_not_mutated():
    """Inputs are not mutated."""
    template = muller_brown_state(0.0, 0.0)
    before = template.model_dump()
    objective = Objective(MullerBrownCalculator(), template)
    x = X.copy()
    objective.at(x)
    objective.at(x, hessian=True)
    assert template.model_dump() == before
    assert np.array_equal(x, X)
