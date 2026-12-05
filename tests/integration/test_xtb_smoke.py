"""US-009: GFN2-xTB on water with a real binary; skipped when there is none."""

import math

import numpy as np
import pytest

from eta_tsopt.calculators.xtb_cli import XTBCliCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.types import Molecule


def test_xtb_water():
    """Energy, forces and a finite-difference Hessian."""
    try:
        calculator = XTBCliCalculator()
    except CalculatorUnavailableError as error:
        pytest.skip(str(error))
    water = Molecule(
        symbols=["O", "H", "H"],
        coordinates=[[0.0, 0.0, 0.1173], [0.0, 0.7572, -0.4692], [0.0, -0.7572, -0.4692]],
        charge=0,
        spin_multiplicity=1,
    )
    result = calculator.evaluate(water, hessian=True)
    assert math.isfinite(result.energy_hartree)
    assert result.forces_hartree_per_bohr.shape == (3, 3)
    assert np.isfinite(result.forces_hartree_per_bohr).all()
    hessian = result.hessian_hartree_per_bohr2
    assert hessian.shape == (9, 9)
    assert np.array_equal(hessian, hessian.T)
    assert result.hessian_method == "finite_difference"
