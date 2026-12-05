"""Molecule against the committed eta-contract fixture."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from eta_tsopt import Molecule

FIXTURE = Path(__file__).resolve().parents[1] / "data" / "eta_contract"


def load(name: str) -> list[dict[str, Any]]:
    """Read one fixture list."""
    cases: list[dict[str, Any]] = json.loads((FIXTURE / name).read_text(encoding="utf-8"))
    return cases


def provenance_fields() -> list[str]:
    """Parse eta's field list out of PROVENANCE.md."""
    text = (FIXTURE / "PROVENANCE.md").read_text(encoding="utf-8")
    section = text.split("## MolecularState fields", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"^\d+\. `(\w+)`$", section, flags=re.MULTILINE)


VALID = load("molecular_state_valid.json")
INVALID = load("molecular_state_invalid.json")


def test_valid_fixture_covers_the_required_shapes() -> None:
    """The forward fixture has a closed shell, a radical and a fully annotated molecule."""
    assert len(VALID) >= 3
    assert any(d["spin_multiplicity"] == 1 for d in VALID)
    assert any(d["spin_multiplicity"] == 2 for d in VALID)
    assert any(
        d["active_atom_indices"]
        and {type(v) for v in d["metadata"].values()} == {str, int, float, bool}
        for d in VALID
    )


@pytest.mark.parametrize("data", VALID)
def test_forward_round_trip(data: dict[str, Any]) -> None:
    """An eta dump validates and round-trips unchanged, scalar types included."""
    dumped = Molecule.model_validate(data).model_dump(mode="json")
    assert dumped == data
    assert [type(v) for v in dumped["metadata"].values()] == [
        type(v) for v in data["metadata"].values()
    ]


def test_invalid_fixture_is_complete() -> None:
    """All six required failure cases are present."""
    assert {case["name"] for case in INVALID} >= {
        "missing_charge",
        "missing_spin_multiplicity",
        "parity_violation",
        "unknown_key",
        "non_scalar_metadata",
        "duplicate_active_index",
    }


@pytest.mark.parametrize("case", INVALID, ids=[case["name"] for case in INVALID])
def test_invalid(case: dict[str, Any]) -> None:
    """Each invalid case fails first at the recorded location with the recorded message."""
    with pytest.raises(ValidationError) as caught:
        Molecule.model_validate(case["data"])
    first = caught.value.errors()[0]
    assert list(first["loc"]) == case["expect_loc"]
    assert case["expect_msg_fragment"] in first["msg"]


def test_drift() -> None:
    """The recorded eta field list equals Molecule's fields, in order."""
    assert provenance_fields() == list(Molecule.model_fields)


def test_reverse_round_trip() -> None:
    """A TS dump has exactly eta's keys and validates again."""
    molecule = Molecule(
        symbols=["H", "H"],
        coordinates=[[0.0, 0.0, 0.0], [0.0, 0.0, 0.74]],
        charge=0,
        spin_multiplicity=1,
    )
    dumped = molecule.model_dump(mode="json")
    assert set(dumped) == set(provenance_fields())
    assert Molecule.model_validate(dumped) == molecule
