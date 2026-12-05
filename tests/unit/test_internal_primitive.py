"""The InternalPrimitive contract."""

from typing import Any

import pytest
from pydantic import ValidationError

from eta_tsopt import InternalPrimitive

BOND: dict[str, Any] = {"kind": "bond", "atoms": (0, 1), "weight": 1.0, "axis": None}


@pytest.mark.parametrize(
    ("kind", "atoms", "axis"),
    [
        ("bond", (0, 1), None),
        ("angle", (0, 1, 2), None),
        ("dihedral", (0, 1, 2, 3), None),
        ("linear_bend", (0, 1, 2), 0),
        ("linear_bend", (0, 1, 2), 1),
    ],
)
def test_valid(kind: str, atoms: tuple[int, ...], axis: int | None) -> None:
    """Each kind accepts its own atom count and axis."""
    primitive = InternalPrimitive.model_validate(
        {"kind": kind, "atoms": atoms, "weight": 0.5, "axis": axis}
    )
    assert (primitive.kind, primitive.atoms, primitive.axis) == (kind, atoms, axis)


@pytest.mark.parametrize(
    "change",
    [
        {"atoms": (0, 1, 2)},
        {"kind": "angle"},
        {"kind": "dihedral", "atoms": (0, 1, 2)},
        {"atoms": (1, 1)},
        {"atoms": (-1, 0)},
        {"weight": 0.0},
        {"weight": float("inf")},
        {"weight": float("nan")},
        {"kind": "linear_bend", "atoms": (0, 1, 2), "axis": None},
        {"kind": "linear_bend", "atoms": (0, 1, 2), "axis": 2},
        {"axis": 0},
        {"kind": "torsion"},
    ],
)
def test_invalid(change: dict[str, Any]) -> None:
    """Every violation is a ValidationError."""
    with pytest.raises(ValidationError):
        InternalPrimitive.model_validate({**BOND, **change})


def test_frozen() -> None:
    """Fields cannot be reassigned."""
    with pytest.raises(ValidationError):
        InternalPrimitive(**BOND).weight = 2.0
