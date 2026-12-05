"""The TSResult contract."""

from typing import Any

import pytest
from pydantic import ValidationError

from eta_tsopt import Molecule, TSResult


def payload(**changes: Any) -> dict[str, Any]:
    """A valid result payload with ``changes`` applied."""
    return {
        "converged": True,
        "method_used": "prfo",
        "tier_used": "none",
        "ts_molecule": Molecule(
            symbols=["H"], coordinates=[[0.0, 0.0, 0.0]], charge=0, spin_multiplicity=2
        ),
        "energy_ha": -0.5,
        "imaginary_freq_cm1": None,
        "irc_verified": False,
        "n_grad_calls": 3,
        "n_hess_calls": 1,
        "wall_time_sec": 0.1,
        "diagnostics": {},
        **changes,
    }


def test_field_set() -> None:
    """The result has exactly the eleven contract fields."""
    assert set(TSResult.model_fields) == {
        "converged",
        "method_used",
        "tier_used",
        "ts_molecule",
        "energy_ha",
        "imaginary_freq_cm1",
        "irc_verified",
        "n_grad_calls",
        "n_hess_calls",
        "wall_time_sec",
        "diagnostics",
    }
    assert TSResult(**payload()).converged


@pytest.mark.parametrize(
    "changes",
    [{"extra": 1}, {"n_grad_calls": -1}, {"n_hess_calls": -1}, {"wall_time_sec": -0.1}],
)
def test_invalid(changes: dict[str, Any]) -> None:
    """Unknown keys and negative counters are rejected."""
    with pytest.raises(ValidationError):
        TSResult(**payload(**changes))
