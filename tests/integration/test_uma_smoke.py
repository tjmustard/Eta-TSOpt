"""US-009: UMA on water with a user-installed fairchem-core; skipped when there is none."""

import math

import numpy as np
import pytest

from eta_tsopt.calculators.uma_runtime import UMARuntimeCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.types import Molecule


def test_uma_water():
    """Energy and forces."""
    try:
        calculator = UMARuntimeCalculator()
    except CalculatorUnavailableError as error:
        pytest.skip(str(error))
    water = Molecule(
        symbols=["O", "H", "H"],
        coordinates=[[0.0, 0.0, 0.1173], [0.0, 0.7572, -0.4692], [0.0, -0.7572, -0.4692]],
        charge=0,
        spin_multiplicity=1,
    )
    result = calculator.evaluate(water)
    assert math.isfinite(result.energy_hartree)
    assert result.forces_hartree_per_bohr.shape == (3, 3)
    assert np.isfinite(result.forces_hartree_per_bohr).all()
