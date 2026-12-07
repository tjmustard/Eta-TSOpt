"""Hygiene of the shipped motif-prior table (release-0.5.0, slice 06, R5-G).

The guard reads only the shipped file in the repository: no ``~/.hacf`` path, no network. The
R5-P predicate is written here on purpose and is not imported from ``tools/merge_priors.py``: the
guard checks the tool, it does not share its code. Home paths in test inputs are built at runtime
from parts, so no test file holds a literal absolute home path.
"""

import json
import re
from pathlib import Path

import pytest

from eta_tsopt.library.schema import MotifTable

pytestmark = pytest.mark.usefixtures("no_network")

SHIPPED = Path(__file__).resolve().parents[2] / "src/eta_tsopt/library/data/motif_priors.json"
HOME_SEGMENT = "/" + "home" + "/"
FORBIDDEN_TEXT = (HOME_SEGMENT, "/" + "Users" + "/", "/" + "root" + "/", "~/")
_URL = re.compile(r"^https?://")
_DOI = re.compile(r"^10\.\d{4,9}/")
_LEADING = re.compile(r"^(?:[/~]|[A-Za-z]:[\\/])")
_MARKERS = (HOME_SEGMENT, "/" + "Users" + "/", "/" + "root" + "/", "~/", "$" + "HOME")
MINED_BY = "eta_tsopt 0.5.0"  # the release that mined the shipped table (v0.5.0 R5-V)


def _local(text: str) -> bool:
    """R5-P: a string is local if it is an absolute, home or drive path (URLs, DOIs are not)."""
    if _URL.match(text) or _DOI.match(text):
        return False
    return _LEADING.match(text) is not None or any(m in text for m in _MARKERS)


def _strings(value: object) -> list[str]:
    """Every string in a JSON value, and the value after the first ``=`` of an option string."""
    if isinstance(value, str):
        return [value, value.split("=", 1)[1]] if "=" in value else [value]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _strings(item)]
    return []


def test_shipped_table_hygiene() -> None:
    """No shipped provenance holds a local path, and every mined record names MINED_BY."""
    text = SHIPPED.read_text(encoding="utf-8")
    for needle in FORBIDDEN_TEXT:
        if needle in text:
            pytest.fail(f"the shipped table holds {needle!r}")
    table = MotifTable.load(SHIPPED, allow_synthetic=False)
    mined = 0
    for entry in table.entries:
        for raw in entry.provenance:
            record = json.loads(raw)
            local = [s for s in _strings(record) if _local(s)]
            assert not local, f"{entry.motif_key}: local string {local[0]!r}"
            if record["scheme"] == "mined":
                mined += 1
                assert record["miner"] == MINED_BY, entry.motif_key
    assert mined >= 1, "no mined record: the hygiene check would be vacuous"


def test_hygiene_rule_rejects_local_strings() -> None:
    """The guard's own R5-P predicate flags local strings and passes relative ones."""
    flagged = [
        "/abs/x",
        "~/x",
        "--out=" + "/" + "home" + "/u/x.json",
        "C:\\x",
        "data" + "/" + "home" + "/x",
    ]
    passed = [
        "data/t1x.h5",
        "mined/v0.5.0/motif_priors_t1x.json",
        "https://doi.org/10.1038/x",
        "10.6084/m9.figshare.19614657.v4",
    ]
    assert all(any(_local(s) for s in _strings(item)) for item in flagged)
    assert not any(any(_local(s) for s in _strings(item)) for item in passed)
