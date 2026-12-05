"""US-001: both analytical calculators satisfy the protocol."""

import pytest

from eta_tsopt.calculators import CalculatorProtocol, LEPSCalculator, MullerBrownCalculator
from eta_tsopt.calculators.analytical import leps_state, muller_brown_state

CASES = [
    (MullerBrownCalculator(), muller_brown_state(0.1, 0.4, 0.02)),
    (LEPSCalculator(), leps_state([[-0.8, 0, 0], [0, 0, 0], [0.9, 0.5, 0]])),
]


@pytest.mark.parametrize(("calculator", "state"), CASES)
def test_is_a_calculator(calculator, state):
    """Is a calculator."""
    assert isinstance(calculator, CalculatorProtocol)


@pytest.mark.parametrize(("calculator", "state"), CASES)
def test_hessian_implies_forces(calculator, state):
    """Hessian implies forces."""
    result = calculator.evaluate(state, forces=False, hessian=True)
    assert result.forces_hartree_per_bohr.shape == (state.n_atoms, 3)
    assert result.hessian_hartree_per_bohr2.shape == (3 * state.n_atoms, 3 * state.n_atoms)
    assert result.hessian_method == "analytic"


@pytest.mark.parametrize(("calculator", "state"), CASES)
def test_only_what_was_asked_for(calculator, state):
    """Only what was asked for."""
    energy_only = calculator.evaluate(state, forces=False)
    assert energy_only.forces_hartree_per_bohr is None
    assert energy_only.hessian_hartree_per_bohr2 is None
    default = calculator.evaluate(state)
    assert default.forces_hartree_per_bohr is not None
    assert default.hessian_hartree_per_bohr2 is None
    assert default.energy_hartree == energy_only.energy_hartree


@pytest.mark.parametrize(("calculator", "state"), CASES)
def test_calculators_carry_no_counters(calculator, state):
    """Calculators carry no counters."""
    calculator.evaluate(state, hessian=True)
    assert not [name for name in dir(calculator) if name.startswith("n_")]
