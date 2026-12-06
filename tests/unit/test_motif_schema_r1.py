"""Replan R1 of slice 01: canonical orientation of angle and dihedral keys, and the citation rule.

Slice 01's test files are not edited; these tests cover the two rules R1 added to ``schema.py``.
The numbers in the entries are placeholders for the rule under test, never chemical values.
"""

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from pydantic import ValidationError

from eta_tsopt.library import (
    TABLE_SCHEMA,
    MotifEntry,
    MotifTable,
    canonical_order,
    diff_reactant_product,
    parse_key,
)

pytestmark = pytest.mark.usefixtures("no_network")

DATA = Path(__file__).resolve().parents[1] / "data"
SHA = "a" * 64
COMMIT = "b" * 40

GOLDEN_ANGLE = "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"
REVERSED_ANGLE = "Cl_term_cn1--C_sp3_cn4--Cl_none_cn0"
GOLDEN_DIHEDRAL = "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"
FORWARD_DIHEDRAL = "C_sp2_cn3--C_sp3_cn4--C_sp3_cn4--H_s_cn1"
REVERSED_DIHEDRAL = "H_s_cn1--C_sp3_cn4--C_sp3_cn4--C_sp2_cn3"


def _record(**fields: Any) -> str:
    return json.dumps(fields, sort_keys=True)


def _lit_angle() -> str:
    return _record(
        scheme="lit",
        doi="10.1021/acs.jpca.6b12240",
        url="https://example.org/paper",
        locator="Table 1",
        read_from="table_text",
        quote="100.0",
        unit="degree",
        theory="test-theory",
        licence="CC-BY",
        capture="file.xml",
        sha256=SHA,
        retrieved="2026-12-06",
    )


APPROVED = _record(scheme="approved", by="TJ", commit=COMMIT, row="qitem-1")
SYNTHETIC = _record(scheme="synthetic", note="test only, never shipped")


def _angle_entry(key: str = GOLDEN_ANGLE, **over: Any) -> MotifEntry:
    fields: dict[str, Any] = {
        "motif_key": key,
        "primitive_kind": "angle",
        "median_val": math.radians(100.0),
        "iqr_val": 0.0,
        "sample_count": 1,
        "provenance": [_lit_angle()],
    }
    fields.update(over)
    return MotifEntry(**fields)


def _read_xyz(path: Path) -> tuple[list[str], NDArray[np.float64]]:
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def test_parse_key_refuses_a_reversed_angle_and_dihedral() -> None:
    """A key in the non-canonical orientation is refused, its reverse accepted."""
    with pytest.raises(ValueError, match=r"angle.*not canonical \(reversal\)"):
        parse_key(REVERSED_ANGLE)
    assert parse_key(GOLDEN_ANGLE).kind == "angle"
    with pytest.raises(ValueError, match=r"dihedral.*not canonical \(reversal\)"):
        parse_key(REVERSED_DIHEDRAL)
    assert parse_key(FORWARD_DIHEDRAL).kind == "dihedral"
    assert parse_key(GOLDEN_DIHEDRAL).kind == "dihedral"


def test_canonical_order_is_string_order() -> None:
    """The orientation is the smaller tuple of descriptor strings, not a chemical order."""
    t = ("Pd_sd_cn9", "C_sp3_cn4", "Pd_sd_cn10")
    assert canonical_order(t) == t[::-1]
    assert canonical_order(("C_sp_cn2", "C_sp3_cn4")) == ("C_sp3_cn4", "C_sp_cn2")
    assert canonical_order(("C_sp3_cn4", "C_sp_cn2")) == ("C_sp3_cn4", "C_sp_cn2")
    palindrome = ("C_sp2_cn3", "Pd_sd_cn2", "C_sp2_cn3")
    assert canonical_order(palindrome) == palindrome


def test_table_refuses_a_reversed_key_and_both_orientations(tmp_path: Path) -> None:
    """A reversed angle can neither be built nor loaded, so two orientations never coexist."""
    with pytest.raises(ValidationError, match="not canonical"):
        _angle_entry(REVERSED_ANGLE)
    good = _angle_entry().model_dump(mode="json")
    bad = dict(good, motif_key=REVERSED_ANGLE)
    path = tmp_path / "table.json"
    path.write_text(json.dumps({"schema": TABLE_SCHEMA, "entries": [good, bad], "gaps": []}))
    with pytest.raises(ValueError, match="not canonical"):
        MotifTable.load(path)
    assert len(MotifTable([_angle_entry()])) == 1


@pytest.mark.parametrize("approved", [False, True])
@pytest.mark.parametrize("allow_synthetic", [False, True])
def test_approved_only_entry_is_refused(
    tmp_path: Path, approved: bool, allow_synthetic: bool
) -> None:
    """An entry whose only record is ``approved`` is refused by both loads."""
    entry = _angle_entry(provenance=[APPROVED], approved=approved)
    with pytest.raises(ValueError, match="needs a lit or mined record"):
        MotifTable([entry], allow_synthetic=allow_synthetic)
    path = tmp_path / "table.json"
    obj = {"schema": TABLE_SCHEMA, "entries": [entry.model_dump(mode="json")], "gaps": []}
    path.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="needs a lit or mined record"):
        MotifTable.load(path, allow_synthetic=allow_synthetic)


def test_synthetic_record_counts_only_in_the_synthetic_load() -> None:
    """A ``synthetic`` record is the citation of a test table, never of a shipped one."""
    entry = _angle_entry(provenance=[SYNTHETIC])
    assert len(MotifTable([entry], allow_synthetic=True)) == 1
    with pytest.raises(ValueError, match="synthetic"):
        MotifTable([entry])


@pytest.mark.parametrize(
    ("directory", "product"),
    [
        ("sn2_cl_ch3cl", "product.xyz"),
        ("diels_alder", "product_nearest.xyz"),
        ("pd_phcl", "product.xyz"),
    ],
)
def test_emitted_keys_are_canonical(directory: str, product: str) -> None:
    """Every angle and dihedral key the diff emits is in ``canonical_order``."""
    symbols, x_r = _read_xyz(DATA / directory / "reactant.xyz")
    _, x_p = _read_xyz(DATA / directory / product)
    diff = diff_reactant_product(symbols, x_r, x_p)
    for item in (*diff.angles, *diff.dihedrals):
        assert item.key == "--".join(canonical_order(item.key.split("--")))
