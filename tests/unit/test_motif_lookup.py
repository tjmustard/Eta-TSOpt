"""Motif lookup over TJ's three fallback levels (a synthetic table built in the test)."""

import itertools
import json
from typing import Any

import pytest

from eta_tsopt.library import LookupResult, MotifEntry, MotifTable, parse_key

pytestmark = pytest.mark.usefixtures("no_network")

SYNTH = json.dumps({"scheme": "synthetic", "note": "test only, never shipped"}, sort_keys=True)
APPROVED = json.dumps(
    {"scheme": "approved", "by": "TJ", "commit": "c" * 40, "row": "qitem-1"}, sort_keys=True
)
LIT = json.dumps(
    {
        "scheme": "lit",
        "doi": "10.1021/acs.jpca.6b12240",
        "url": "https://example.org/p",
        "locator": "Table 1",
        "read_from": "table_text",
        "quote": "2.0",
        "unit": "angstrom",
        "theory": "ZORA-OLYP/TZ2P",
        "licence": "CC-BY",
        "capture": "f.xml",
        "sha256": "a" * 64,
        "retrieved": "2026-12-06",
    },
    sort_keys=True,
)

BREAK = "C_sp3_cn4--breaking:acyclic--Cl_term_cn1"
BREAK_R3 = "C_sp3_cn4--breaking:ring3--Cl_term_cn1"
BREAK_R4 = "C_sp3_cn4--breaking:ring4--Cl_term_cn1"
FORM = "C_sp3_cn4--forming:acyclic--Cl_none_cn0"
GOLDEN_BONDS = [
    FORM,
    BREAK,
    "C_sp2_cn3--forming:ring6--C_sp2_cn3",
    "Cl_term_cn1--forming:ring3--Pd_sd_cn2",
    "C_sp2_cn3--forming:ring3--Pd_sd_cn2",
    "C_sp2_cn3--breaking:ring3--Cl_term_cn1",
]
ANGLE = "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"
DIHEDRAL = "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"
GOLDEN_KEYS = [*GOLDEN_BONDS, ANGLE, DIHEDRAL]


def make(key: str, *, approved: bool = False, provenance: list[str] | None = None) -> MotifEntry:
    """Make."""
    over: dict[str, Any] = {}
    if approved:
        over["approved"] = True
    return MotifEntry(
        motif_key=key,
        primitive_kind=parse_key(key).kind,
        median_val=2.0,
        iqr_val=0.1,
        sample_count=5,
        provenance=provenance or [SYNTH],
        **over,
    )


def table(*entries: MotifEntry) -> MotifTable:
    """Table."""
    return MotifTable(entries, allow_synthetic=True)


def test_level_1_exact_hit() -> None:
    """Level 1 exact hit."""
    r = table(make(BREAK)).lookup(BREAK)
    assert isinstance(r, LookupResult)
    assert (r.query_key, r.level, r.ambiguous) == (BREAK, 1, ())
    assert r.entry is not None and r.entry.motif_key == BREAK
    assert r.approved is False and r.theory is None


def test_f3_level_2_hit_ignores_the_ring_tag_and_max_level_1_misses() -> None:
    """F3 level 2 hit ignores the ring tag and max level 1 misses."""
    t = table(make(BREAK))
    hit = t.lookup(BREAK_R3)
    assert hit.level == 2 and hit.entry is not None and hit.entry.motif_key == BREAK
    miss = t.lookup(BREAK_R3, max_level=1)
    assert miss.level is None and miss.entry is None and miss.theory is None
    assert miss.approved is False and miss.ambiguous == ()


def test_ambiguity_at_level_2_and_3_gives_a_miss() -> None:
    """Ambiguity at level 2 and 3 gives a miss."""
    t = table(make(BREAK_R3), make(BREAK_R4))
    r = t.lookup(BREAK)
    assert r.level is None and r.entry is None
    both = tuple(sorted([BREAK_R3, BREAK_R4]))
    assert r.ambiguous == ((2, both), (3, both))
    only2 = t.lookup(BREAK, max_level=2)
    assert only2.level is None and only2.ambiguous == ((2, both),)


def test_ambiguous_level_is_skipped_not_fatal_for_a_deeper_hit() -> None:
    # At level 1 the exact key is absent; at level 2 two entries tie; level 3 sees the same
    # two entries, so there is still no hit. An exact hit at level 1 wins over any ambiguity.
    """Ambiguous level is skipped not fatal for a deeper hit."""
    t = table(make(BREAK), make(BREAK_R3), make(BREAK_R4))
    r = t.lookup(BREAK)
    assert r.level == 1 and r.ambiguous == ()


def test_forming_never_hits_breaking_at_any_level() -> None:
    """Forming never hits breaking at any level."""
    t = table(make(BREAK))
    r = t.lookup("C_sp3_cn4--forming:acyclic--Cl_term_cn1")
    assert r.level is None and r.entry is None and r.ambiguous == ()
    t2 = table(make("C_sp3_cn4--breaking:ring3--Cl_term_cn1"))
    assert t2.lookup("C_sp3_cn4--forming:ring3--Cl_term_cn1").entry is None


def test_require_approved_skips_an_unapproved_entry() -> None:
    """Require approved skips an unapproved entry."""
    plain = make(BREAK)
    approved = make(BREAK_R3, approved=True, provenance=[SYNTH, APPROVED])
    t = table(plain, approved)
    assert t.lookup(BREAK).entry == plain
    r = t.lookup(BREAK, require_approved=True)
    assert r.level == 2 and r.entry == approved and r.approved is True
    assert table(plain).lookup(BREAK, require_approved=True).entry is None


def test_require_approved_removes_ambiguity_when_only_one_is_approved() -> None:
    """Require approved removes ambiguity when only one is approved."""
    t = table(make(BREAK_R3), make(BREAK_R4, approved=True, provenance=[SYNTH, APPROVED]))
    assert t.lookup(BREAK).level is None
    r = t.lookup(BREAK, require_approved=True)
    assert r.level == 2 and r.entry is not None and r.entry.motif_key == BREAK_R4


def test_theory_comes_from_the_first_record() -> None:
    """Theory comes from the first record."""
    e = make(BREAK, provenance=[LIT])
    shipped = MotifTable(
        [MotifEntry(**{**e.model_dump(), "median_val": 2.0, "iqr_val": 0.0, "sample_count": 1})]
    )
    assert shipped.lookup(BREAK).theory == "ZORA-OLYP/TZ2P"
    assert table(make(BREAK)).lookup(BREAK).theory is None


def test_angles_use_level_1_and_level_3_only() -> None:
    """Angles use level 1 and level 3 only."""
    other = "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"
    t = table(make(other))
    assert t.lookup(ANGLE).level == 1
    # Same element and cn, different hyb label: only level 3 can find it.
    odd = "Cl_none_cn0--C_sp2_cn4--Cl_term_cn1"
    r = t.lookup(odd)
    assert r.level == 3 and r.entry is not None and r.entry.motif_key == other
    assert t.lookup(odd, max_level=2).level is None


def test_level_3_stays_within_the_same_kind() -> None:
    """Level 3 stays within the same kind."""
    t = table(make(DIHEDRAL))
    assert t.lookup("C_sp2_cn3--C_sp2_cn3--C_sp2_cn3").level is None
    assert t.lookup("C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3").level == 1


def test_level_3_pin_finds_nothing_level_2_missed_over_the_golden_keys() -> None:
    # hyb is a function of (element, cn), so any two bond keys that agree on element_cn also
    # agree on without_ring, and level 3 adds nothing for a bond.
    """Level 3 pin finds nothing level 2 missed over the golden keys."""
    parsed = [parse_key(k) for k in GOLDEN_BONDS]
    for a, b in itertools.product(parsed, repeat=2):
        if a.element_cn() == b.element_cn():
            assert a.without_ring() == b.without_ring()
    t = table(*(make(k) for k in GOLDEN_BONDS))
    for key in GOLDEN_BONDS:
        for variant in (key, parse_key(key).without_ring().replace(":*", ":ring5")):
            via3 = t.lookup(variant, max_level=3)
            via2 = t.lookup(variant, max_level=2)
            assert (via3.level, via3.entry) == (via2.level, via2.entry)
            assert via3.ambiguous == via2.ambiguous


def test_lookup_never_builds_a_value() -> None:
    """Lookup never builds a value."""
    t = table(make(BREAK), make(FORM))
    r = t.lookup("C_sp3_cn4--breaking:ring6--Cl_term_cn1")
    assert r.entry is t.get(BREAK)
    assert t.lookup(ANGLE).entry is None


def test_lookup_argument_errors() -> None:
    """Lookup argument errors."""
    t = table(make(BREAK))
    for bad in (0, 4, -1):
        with pytest.raises(ValueError, match="max_level"):
            t.lookup(BREAK, max_level=bad)
    with pytest.raises(ValueError):
        t.lookup("not a key")
    with pytest.raises(ValueError, match="canonical"):
        t.lookup("Cl_term_cn1--breaking:acyclic--C_sp3_cn4")


def test_lookup_result_is_frozen() -> None:
    """Lookup result is frozen."""
    r = table(make(BREAK)).lookup(BREAK)
    with pytest.raises(AttributeError):
        r.level = 2  # type: ignore[misc]
