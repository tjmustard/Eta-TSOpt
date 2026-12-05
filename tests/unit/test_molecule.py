"""The Molecule contract."""

from typing import Any

import numpy as np
import pytest
from pydantic import ValidationError

from eta_tsopt import Molecule

WATER: dict[str, Any] = {
    "symbols": ["O", "H", "H"],
    "coordinates": [[0.0, 0.0, 0.12], [0.0, 0.76, -0.47], [0.0, -0.76, -0.47]],
    "charge": 0,
    "spin_multiplicity": 1,
}


@pytest.fixture
def water() -> Molecule:
    """A valid water molecule."""
    return Molecule(**WATER)


def test_water_validates(water: Molecule) -> None:
    """Water is a valid closed-shell molecule."""
    assert water.n_atoms == 3
    assert water.active_atom_indices == []
    assert water.metadata == {}


@pytest.mark.parametrize("field", ["charge", "spin_multiplicity"])
def test_state_is_never_defaulted(field: str) -> None:
    """Charge and multiplicity are required."""
    with pytest.raises(ValidationError):
        Molecule.model_validate({k: v for k, v in WATER.items() if k != field})


@pytest.mark.parametrize("charge", [True, "0", 0.0])
def test_charge_is_strict(charge: object) -> None:
    """Charge is never coerced."""
    with pytest.raises(ValidationError):
        Molecule.model_validate({**WATER, "charge": charge})


@pytest.mark.parametrize("bad", [float("nan"), float("inf")])
def test_non_finite_coordinates_rejected(bad: float) -> None:
    """NaN and infinite coordinates are rejected."""
    coordinates = [[bad, 0.0, 0.0], [0.0, 0.76, -0.47], [0.0, -0.76, -0.47]]
    with pytest.raises(ValidationError):
        Molecule.model_validate({**WATER, "coordinates": coordinates})


def test_wrong_coordinate_shape_rejected() -> None:
    """Two coordinate rows cannot describe three atoms."""
    with pytest.raises(ValidationError):
        Molecule.model_validate({**WATER, "coordinates": [[0.0, 0.0, 0.0], [0.0, 0.0, 1.0]]})


def test_coords_array_is_a_copy(water: Molecule) -> None:
    """Mutating the returned array leaves the model unchanged."""
    array = water.coords_array()
    assert array.shape == (3, 3)
    assert array.dtype == np.float64
    array[:] = 9.0
    assert water.coordinates == WATER["coordinates"]


@pytest.mark.parametrize("shape", [(3, 3), (9,)])
def test_with_coordinates(shape: tuple[int, ...]) -> None:
    """Both layouts give a new molecule and leave the inputs alone."""
    source = Molecule(**WATER, active_atom_indices=[1], metadata={"tag": "a"})
    before = source.model_dump()
    x = np.arange(9, dtype=np.float64).reshape(shape)
    moved = source.with_coordinates(x)
    assert moved is not source
    assert moved.coordinates == x.reshape(3, 3).tolist()
    assert {**moved.model_dump(), "coordinates": None} == {**before, "coordinates": None}
    assert source.model_dump() == before
    assert moved.metadata is not source.metadata
    np.testing.assert_array_equal(x, np.arange(9, dtype=np.float64).reshape(shape))
    x += 1.0
    assert moved.coordinates[0] == [0.0, 1.0, 2.0]


@pytest.mark.parametrize("shape", [(2, 3), (8,), (3, 3, 1)])
def test_with_coordinates_rejects_wrong_shape(water: Molecule, shape: tuple[int, ...]) -> None:
    """A wrong shape is an error."""
    with pytest.raises(ValueError, match="shape"):
        water.with_coordinates(np.zeros(shape))


def test_with_coordinates_rejects_non_finite(water: Molecule) -> None:
    """The new molecule is validated."""
    with pytest.raises(ValidationError):
        water.with_coordinates(np.full((3, 3), np.nan))


def test_frozen(water: Molecule) -> None:
    """Fields cannot be reassigned."""
    with pytest.raises(ValidationError):
        water.charge = 1
