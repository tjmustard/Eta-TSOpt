"""Unit constants and conversions."""

from collections.abc import Callable

import numpy as np
import pytest
from numpy.typing import ArrayLike, NDArray

from eta_tsopt import units

Conversion = Callable[[ArrayLike], NDArray[np.float64]]


def test_constants() -> None:
    """The constants are eta's CODATA 2018 values."""
    assert units.BOHR_ANGSTROM == 0.529177210903
    assert units.HARTREE_EV == 27.211386245988
    assert units.HARTREE_KCAL_MOL == 627.5094740631


def test_forces_to_gradient() -> None:
    """Forces in Eh/Bohr become a negated gradient in Eh/Angstrom."""
    result = units.forces_bohr_to_gradient_ang([[1, 0, 0]])
    np.testing.assert_array_equal(result, [[-1 / 0.529177210903, 0, 0]])


@pytest.mark.parametrize(
    ("forward", "inverse"),
    [
        (units.forces_bohr_to_gradient_ang, units.gradient_ang_to_forces_bohr),
        (units.hessian_bohr2_to_ang2, units.hessian_ang2_to_bohr2),
    ],
)
def test_inverse_pairs_round_trip(forward: Conversion, inverse: Conversion) -> None:
    """Each pair round-trips both ways and leaves its input unchanged."""
    original = np.random.default_rng(0).normal(size=(6, 6))
    values = original.copy()
    for first, second in ((forward, inverse), (inverse, forward)):
        np.testing.assert_allclose(second(first(values)), original, rtol=1e-15, atol=0)
    np.testing.assert_array_equal(values, original)
    assert not np.shares_memory(forward(values), values)
