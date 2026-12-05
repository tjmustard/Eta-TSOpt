"""The EvalResult contract."""

from typing import Any

import numpy as np
import pytest
from pydantic import ValidationError

from eta_tsopt import EvalResult


def full(**changes: Any) -> dict[str, Any]:
    """A valid two-atom payload with a Hessian, with ``changes`` applied."""
    return {
        "energy_hartree": -1.0,
        "forces_hartree_per_bohr": np.zeros((2, 3)),
        "hessian_hartree_per_bohr2": np.eye(6),
        "hessian_method": "analytic",
        "hessian_max_asymmetry": 0.0,
        **changes,
    }


def with_entry(array: np.ndarray, index: tuple[int, ...], value: float) -> np.ndarray:
    """Return a copy of ``array`` with one entry replaced."""
    result = array.copy()
    result[index] = value
    return result


def test_energy_only() -> None:
    """Everything but the energy is optional."""
    result = EvalResult(energy_hartree=0.5)
    assert result.forces_hartree_per_bohr is None
    assert result.hessian_hartree_per_bohr2 is None
    assert result.fd_gradient_runs == 0


@pytest.mark.parametrize("as_list", [True, False])
def test_arrays_are_read_only_copies(as_list: bool) -> None:
    """Lists and arrays are copied to read-only float64; the caller's data is untouched."""
    forces = np.arange(6, dtype=np.float64).reshape(2, 3)
    hessian = np.eye(6)
    data = full(
        forces_hartree_per_bohr=forces.tolist() if as_list else forces,
        hessian_hartree_per_bohr2=hessian.tolist() if as_list else hessian,
    )
    result = EvalResult(**data)
    for stored, source in (
        (result.forces_hartree_per_bohr, forces),
        (result.hessian_hartree_per_bohr2, hessian),
    ):
        assert stored is not None
        assert stored.dtype == np.float64
        assert not stored.flags.writeable
        assert not np.shares_memory(stored, source)
        assert source.flags.writeable
        np.testing.assert_array_equal(stored, source)
        with pytest.raises(ValueError, match="read-only"):
            stored[0, 0] = 5.0
    np.testing.assert_array_equal(forces, np.arange(6).reshape(2, 3))


@pytest.mark.parametrize(
    "changes",
    [
        {"energy_hartree": float("nan")},
        {"energy_hartree": float("inf")},
        {"forces_hartree_per_bohr": with_entry(np.zeros((2, 3)), (0, 0), np.nan)},
        {"hessian_hartree_per_bohr2": with_entry(np.eye(6), (0, 0), np.inf)},
        {"forces_hartree_per_bohr": np.zeros((2, 2))},
        {"forces_hartree_per_bohr": np.zeros((0, 3))},
        {"forces_hartree_per_bohr": [[0.0, 0.0, 0.0], [0.0]]},
        {"hessian_hartree_per_bohr2": np.zeros((6, 5))},
        {"forces_hartree_per_bohr": np.zeros((3, 3))},
        {"hessian_hartree_per_bohr2": with_entry(np.eye(6), (0, 1), 1e-12)},
        {"hessian_method": None},
        {"hessian_max_asymmetry": None},
        {"hessian_max_asymmetry": -1.0},
        {"hessian_max_asymmetry": float("inf")},
        {"hessian_method": "numeric"},
        {"hessian_hartree_per_bohr2": None, "hessian_max_asymmetry": None},
        {"hessian_hartree_per_bohr2": None, "hessian_method": None},
        {"fd_gradient_runs": -1},
    ],
)
def test_invalid(changes: dict[str, Any]) -> None:
    """Every violation is a ValidationError."""
    with pytest.raises(ValidationError):
        EvalResult(**full(**changes))


def test_frozen() -> None:
    """Fields cannot be reassigned."""
    with pytest.raises(ValidationError):
        EvalResult(**full()).energy_hartree = 0.0
