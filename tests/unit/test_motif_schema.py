"""Motif schema: entries, key grammar, provenance records and the MotifTable load and dump."""

import json
import math
import socket
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from eta_tsopt.library import (
    LOOKUP_LEVELS,
    MIN_SHIPPED_MINED_SAMPLES,
    PROVENANCE_SCHEMES,
    TABLE_SCHEMA,
    MotifEntry,
    MotifTable,
    parse_key,
    parse_provenance,
)

pytestmark = pytest.mark.usefixtures("no_network")

SHA = "a" * 64
COMMIT = "b" * 40

GOLDEN_KEYS = [
    "C_sp3_cn4--forming:acyclic--Cl_none_cn0",
    "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
    "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1",
    "C_sp2_cn3--forming:ring6--C_sp2_cn3",
    "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3",
    "Cl_term_cn1--forming:ring3--Pd_sd_cn2",
    "C_sp2_cn3--forming:ring3--Pd_sd_cn2",
    "C_sp2_cn3--breaking:ring3--Cl_term_cn1",
]


def rec(**fields: Any) -> str:
    """Serialise a provenance record the way the schema documents."""
    return json.dumps(fields, sort_keys=True)


def lit(quote: str = "2.351", unit: str = "angstrom", **over: Any) -> str:
    """Lit."""
    fields: dict[str, Any] = {
        "scheme": "lit",
        "doi": "10.1021/acs.jpca.6b12240",
        "url": "https://example.org/paper",
        "locator": "Table 1",
        "read_from": "table_text",
        "quote": quote,
        "unit": unit,
        "theory": "test-theory",
        "licence": "CC-BY",
        "capture": "file.xml",
        "sha256": SHA,
        "retrieved": "2026-12-06",
    }
    fields.update(over)
    return json.dumps({k: v for k, v in fields.items() if v is not None}, sort_keys=True)


def mined(n: int = 12, **over: Any) -> str:
    """Mined."""
    fields: dict[str, Any] = {
        "scheme": "mined",
        "dataset_doi": "10.6084/m9.figshare.1",
        "paper_doi": "10.1038/s41597-022-01870-w",
        "licence": "MIT",
        "sha256": SHA,
        "miner": "motif_miner",
        "command": ["python3", "miner.py"],
        "n": n,
        "ts_kind": "dft",
        "theory": "wb97x",
        "bounds": "p5-p95",
        "slope": "theil_sen",
    }
    fields.update(over)
    return json.dumps(fields, sort_keys=True)


APPROVED = rec(scheme="approved", by="TJ", commit=COMMIT, row="qitem-1")
SYNTH = rec(scheme="synthetic", note="test only, never shipped")


def entry(key: str = GOLDEN_KEYS[0], **over: Any) -> MotifEntry:
    """Entry."""
    fields: dict[str, Any] = {
        "motif_key": key,
        "primitive_kind": "bond",
        "median_val": 2.351,
        "iqr_val": 0.0,
        "sample_count": 1,
        "provenance": [lit()],
    }
    fields.update(over)
    return MotifEntry(**fields)


# ----------------------------------------------------------------- MotifEntry


def test_entry_defaults_and_json_round_trip() -> None:
    """Entry defaults and json round trip."""
    e = entry()
    assert e.min_bound is None and e.max_bound is None and e.empirical_k_eff is None
    assert e.hammond_slope == 0.0 and e.approved is False
    assert MotifEntry.model_validate_json(e.model_dump_json()) == e


@pytest.mark.parametrize(
    "over",
    [
        {"median_val": math.nan},
        {"median_val": math.inf},
        {"hammond_slope": math.nan},
        {"empirical_k_eff": math.inf},
        {"iqr_val": -0.1},
        {"sample_count": 0},
        {"provenance": []},
        {"min_bound": 3.0},
        {"max_bound": 2.0},
        {"primitive_kind": "angle"},
        {"provenance": ["not json"]},
        {"unknown_field": 1},
    ],
)
def test_entry_rejections(over: dict[str, Any]) -> None:
    """Entry rejections."""
    with pytest.raises(ValidationError):
        entry(**over)


def test_entry_bounds_ok_when_ordered() -> None:
    """Entry bounds ok when ordered."""
    e = entry(min_bound=2.0, max_bound=2.351)
    assert e.min_bound == 2.0 and e.max_bound == 2.351


def test_entry_is_frozen() -> None:
    """Entry is frozen."""
    with pytest.raises(ValidationError):
        entry().median_val = 1.0  # type: ignore[misc]


# ----------------------------------------------------------------- keys


@pytest.mark.parametrize("key", GOLDEN_KEYS)
def test_parse_key_accepts_golden_keys(key: str) -> None:
    """Parse key accepts golden keys."""
    assert parse_key(key).kind in ("bond", "angle", "dihedral")


def test_parse_key_fields() -> None:
    """Parse key fields."""
    b = parse_key("C_sp3_cn4--breaking:acyclic--Cl_term_cn1")
    assert b.kind == "bond" and b.action == "breaking" and b.ring == "acyclic"
    assert b.descriptors == (("C", "sp3", 4), ("Cl", "term", 1))
    assert b.without_ring() == "C_sp3_cn4--breaking:*--Cl_term_cn1"
    assert b.element_cn() == "C_cn4--breaking--Cl_cn1"
    a = parse_key("Cl_none_cn0--C_sp3_cn4--Cl_term_cn1")
    assert a.kind == "angle" and a.action is None and a.ring is None
    assert a.element_cn() == "Cl_cn0--C_cn4--Cl_cn1"
    d = parse_key(GOLDEN_KEYS[4])
    assert d.kind == "dihedral" and len(d.descriptors) == 4


def test_parse_key_rejects_non_canonical_bond() -> None:
    """Parse key rejects non canonical bond."""
    with pytest.raises(ValueError, match="canonical"):
        parse_key("Cl_term_cn1--breaking:acyclic--C_sp3_cn4")


@pytest.mark.parametrize(
    "key",
    [
        "",
        "C_sp3_cn4",
        "C_sp3_cn4--Cl_term_cn1",
        "C_sp3_cn4--C_sp3_cn4--C_sp3_cn4--C_sp3_cn4--C_sp3_cn4",
        "C_sp3_cn4--sliding:acyclic--Cl_term_cn1",
        "C_sp3_cn4--forming:ring2--Cl_term_cn1",
        "C_sp3_cn4--forming--Cl_term_cn1:acyclic",
        "C_sp3_cn4--forming:acyclic",
        "c_sp3_cn4--forming:acyclic--Cl_term_cn1",
        "C_sp4_cn4--forming:acyclic--Cl_term_cn1",
        "C_sp3_cnX--forming:acyclic--Cl_term_cn1",
        "C_sp3_cn4--C_sp3_cn4:x--C_sp3_cn4",
    ],
)
def test_parse_key_rejects_malformed(key: str) -> None:
    """Parse key rejects malformed."""
    with pytest.raises(ValueError):
        parse_key(key)


def test_concerted_is_accepted_by_the_grammar() -> None:
    """Concerted is accepted by the grammar."""
    assert parse_key("C_sp3_cn4--concerted:ring5--C_sp3_cn4").action == "concerted"


def test_without_ring_is_for_bonds_only() -> None:
    """Without ring is for bonds only."""
    with pytest.raises(ValueError):
        parse_key(GOLDEN_KEYS[2]).without_ring()


# ----------------------------------------------------------------- provenance


def test_constants() -> None:
    """Constants."""
    assert PROVENANCE_SCHEMES == (
        "lit",
        "mined",
        "approved",
        "synthetic",
        "source",
        "computed_ts",
        "computed",
    )
    assert LOOKUP_LEVELS == (1, 2, 3)
    assert TABLE_SCHEMA == "eta_tsopt.motif_priors/1"
    assert MIN_SHIPPED_MINED_SAMPLES == 10


@pytest.mark.parametrize("record", [lit(), lit(note="symmetric"), mined(), APPROVED, SYNTH])
def test_parse_provenance_accepts(record: str) -> None:
    """Parse provenance accepts."""
    assert parse_provenance(record)["scheme"] in PROVENANCE_SCHEMES


@pytest.mark.parametrize(
    ("record", "field"),
    [
        ("not json", "JSON"),
        ("[1]", "object"),
        (rec(scheme="other"), "scheme"),
        (rec(), "scheme"),
        (lit(doi=None), "doi"),
        (lit(doi="11.1/x"), "doi"),
        (lit(url="http://x"), "url"),
        (lit(read_from="eyeball"), "read_from"),
        (lit(unit="bohr"), "unit"),
        (lit(sha256="A" * 64), "sha256"),
        (lit(sha256="a" * 63), "sha256"),
        (lit(retrieved="2026-13-40"), "retrieved"),
        (lit(retrieved="06/12/2026"), "retrieved"),
        (lit(quote=2.351), "quote"),
        (lit(bogus="x"), "bogus"),
        (mined(n=0), "'n'"),
        (mined(n=True), "'n'"),
        (mined(n="12"), "'n'"),
        (mined(command="python3"), "command"),
        (mined(command=[1]), "command"),
        (mined(slope="ols"), "slope"),
        (mined(sha256="x"), "sha256"),
        (mined(theory=None), "theory"),
        (rec(scheme="approved", by="tj", commit=COMMIT, row="qitem-1"), "'by'"),
        (rec(scheme="approved", by="TJ", commit="b" * 39, row="qitem-1"), "commit"),
        (rec(scheme="approved", by="TJ", commit=COMMIT, row="row-1"), "row"),
        (rec(scheme="approved", by="TJ", commit=COMMIT), "row"),
        (rec(scheme="synthetic"), "note"),
        (rec(scheme="synthetic", note=3), "note"),
        (rec(scheme="synthetic", note="x", extra=1), "extra"),
    ],
)
def test_parse_provenance_rejects_and_names_the_field(record: str, field: str) -> None:
    """Parse provenance rejects and names the field."""
    with pytest.raises(ValueError, match=field):
        parse_provenance(record)


# ----------------------------------------------------------------- table


def _table() -> MotifTable:
    """Table."""
    return MotifTable(
        [
            entry(GOLDEN_KEYS[1], provenance=[lit(quote="2.351")]),
            entry(GOLDEN_KEYS[0]),
            entry(
                GOLDEN_KEYS[2],
                primitive_kind="angle",
                median_val=math.radians(170.0),
                provenance=[lit(quote="170.0", unit="degree")],
            ),
        ],
        gaps=[
            {"key": "z", "kind": "bond", "reason": "b"},
            {"key": "a", "kind": "bond", "reason": "z"},
            {"key": "a", "kind": "bond", "reason": "a"},
        ],
    )


def test_table_sorts_entries_and_gaps() -> None:
    """Table sorts entries and gaps."""
    t = _table()
    assert [e.motif_key for e in t.entries] == sorted(e.motif_key for e in t.entries)
    assert [(g["key"], g["reason"]) for g in t.gaps] == [("a", "a"), ("a", "z"), ("z", "b")]
    assert t.get(GOLDEN_KEYS[0]) is not None and t.get("nope") is None


def test_table_round_trips_byte_for_byte(tmp_path: Path) -> None:
    """Table round trips byte for byte."""
    t = _table()
    p1, p2 = tmp_path / "a.json", tmp_path / "b.json"
    t.dump(p1)
    loaded = MotifTable.load(p1)
    assert loaded == t
    loaded.dump(p2)
    assert p1.read_bytes() == p2.read_bytes()
    text = p1.read_bytes().decode("utf-8")
    assert text.endswith("}\n") and "\r" not in text
    assert text == json.dumps(json.loads(text), sort_keys=True, indent=1) + "\n"


def test_dump_order_is_independent_of_input_order(tmp_path: Path) -> None:
    """Dump order is independent of input order."""
    entries = list(_table().entries)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    MotifTable(entries).dump(a)
    MotifTable(list(reversed(entries))).dump(b)
    assert a.read_bytes() == b.read_bytes()
    keys = [e["motif_key"] for e in json.loads(a.read_text())["entries"]]
    assert keys == sorted(keys)


def test_load_rejects_a_different_schema(tmp_path: Path) -> None:
    """Load rejects a different schema."""
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"schema": "other/2", "entries": [], "gaps": []}))
    with pytest.raises(ValueError, match="schema"):
        MotifTable.load(p)


def test_load_rejects_missing_or_extra_top_level_keys(tmp_path: Path) -> None:
    """Load rejects missing or extra top level keys."""
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"schema": TABLE_SCHEMA, "entries": []}))
    with pytest.raises(ValueError):
        MotifTable.load(p)


def test_gap_must_have_exactly_three_string_fields() -> None:
    """Gap must have exactly three string fields."""
    with pytest.raises(ValueError, match="gap"):
        MotifTable([], gaps=[{"key": "a", "kind": "bond"}])
    with pytest.raises(ValueError, match="gap"):
        MotifTable([], gaps=[{"key": "a", "kind": "bond", "reason": "r", "x": "y"}])


# ----------------------------------------------------------------- shipped vs synthetic loads


def test_duplicate_key_is_rejected_in_both_modes() -> None:
    """Duplicate key is rejected in both modes."""
    for allow in (False, True):
        with pytest.raises(ValueError, match="duplicate"):
            MotifTable([entry(), entry()], allow_synthetic=allow)


def test_synthetic_record_only_loads_synthetically(tmp_path: Path) -> None:
    """Synthetic record only loads synthetically."""
    e = entry(provenance=[SYNTH])
    with pytest.raises(ValueError, match="synthetic"):
        MotifTable([e])
    t = MotifTable([e], allow_synthetic=True)
    p = tmp_path / "s.json"
    t.dump(p)
    with pytest.raises(ValueError, match="synthetic"):
        MotifTable.load(p)
    assert MotifTable.load(p, allow_synthetic=True) == t


def test_approved_needs_an_approved_record() -> None:
    """Approved needs an approved record."""
    with pytest.raises(ValueError, match="approved"):
        MotifTable([entry(approved=True)])
    with pytest.raises(ValueError, match="approved"):
        MotifTable([entry(approved=True, provenance=[SYNTH])], allow_synthetic=True)
    ok = MotifTable([entry(approved=True, provenance=[lit(), APPROVED])])
    assert ok.entries[0].approved is True


def test_mined_n_must_equal_sample_count() -> None:
    """Mined n must equal sample count."""
    e = entry(
        primitive_kind="bond", median_val=2.0, iqr_val=0.1, sample_count=12, provenance=[mined(11)]
    )
    for allow in (False, True):
        with pytest.raises(ValueError, match="sample_count"):
            MotifTable([e], allow_synthetic=allow)


def test_mined_shipping_floor() -> None:
    """Mined shipping floor."""
    low = entry(median_val=2.0, iqr_val=0.1, sample_count=9, provenance=[mined(9)])
    with pytest.raises(ValueError, match="MIN_SHIPPED_MINED_SAMPLES"):
        MotifTable([low])
    assert MotifTable([low], allow_synthetic=True).entries[0].sample_count == 9
    edge = entry(median_val=2.0, iqr_val=0.1, sample_count=10, provenance=[mined(10)])
    assert len(MotifTable([edge])) == 1


@pytest.mark.parametrize("allow", [False, True])
def test_lit_median_must_match_the_quote(allow: bool) -> None:
    """Lit median must match the quote."""
    with pytest.raises(ValueError, match="quote"):
        MotifTable([entry(median_val=2.352)], allow_synthetic=allow)
    with pytest.raises(ValueError, match="quote"):
        MotifTable([entry(median_val=2.351 + 2e-9)], allow_synthetic=allow)
    assert len(MotifTable([entry(median_val=2.351 + 5e-10)], allow_synthetic=allow)) == 1


def test_lit_degree_quote_is_converted_to_radians() -> None:
    """Lit degree quote is converted to radians."""
    angle = {"primitive_kind": "angle"}
    key = GOLDEN_KEYS[2]
    good = entry(key, median_val=math.radians(180.0), provenance=[lit("180", "degree")], **angle)
    assert len(MotifTable([good])) == 1
    with pytest.raises(ValueError, match="quote"):
        MotifTable([entry(key, median_val=180.0, provenance=[lit("180", "degree")], **angle)])


@pytest.mark.parametrize("over", [{"sample_count": 2}, {"iqr_val": 0.01}])
def test_lit_entry_is_a_single_exact_value(over: dict[str, Any]) -> None:
    """Lit entry is a single exact value."""
    with pytest.raises(ValueError, match="lit entry"):
        MotifTable([entry(**over)])


@pytest.mark.parametrize("over", [{"min_bound": 2.0}, {"max_bound": 2.5}])
def test_lit_entry_has_no_bounds(over: dict[str, Any]) -> None:
    """Lit entry has no bounds."""
    with pytest.raises(ValueError, match="bounds"):
        MotifTable([entry(**over)])


def test_no_network_fixture_blocks_connections() -> None:
    """No network fixture blocks connections."""
    with pytest.raises(RuntimeError, match="network disabled in unit tests"):
        socket.create_connection(("127.0.0.1", 9))
    with pytest.raises(RuntimeError, match="network disabled in unit tests"):
        socket.socket().connect(("127.0.0.1", 9))


# ----------------------------------------------------------------- metal context


CONTEXT_KEYS = [
    ("Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd", "bond", "Pd"),
    ("C_sp2_cn3--Pd_sd_cn2--Cl_term_cn1@Pd", "angle", "Pd"),
    ("C_sp2_cn3--C_sp2_cn3--Ir_sd_cn4--Pt_sd_cn4@Ir+Pt", "dihedral", "Ir+Pt"),
]


def test_context_keys() -> None:
    """Context keys of all three kinds parse; reversal and every lookup form keep the context."""
    for key, kind, context in CONTEXT_KEYS:
        parsed = parse_key(key)
        assert (parsed.kind, parsed.context) == (kind, context)
        assert parsed.element_cn().endswith(f"@{context}")
        if kind == "bond":
            assert parsed.without_ring().endswith(f"@{context}")
        else:
            base = key.split("@")[0]
            reversed_base = "--".join(base.split("--")[::-1])
            with pytest.raises(ValueError, match="not canonical"):
                parse_key(f"{reversed_base}@{context}")
    assert parse_key(GOLDEN_KEYS[0]).context is None
    base = CONTEXT_KEYS[0][0].split("@")[0]
    for bad in ("", "pd", "C", "Pt+Ir", "Pd+Pd", "Pd+", "Xx", "Pd\n", "Pd@Pd"):
        with pytest.raises(ValueError):
            parse_key(f"{base}@{bad}")


def test_lookup_never_crosses_a_context() -> None:
    """An organic row misses a context query at levels 1 to 3, and the reverse."""
    organic = "C_sp2_cn3--forming:ring3--C_sp2_cn3"
    metal = f"{organic}@Pd"
    for held, asked in ((organic, metal), (metal, organic), (metal, f"{organic}@Ni")):
        table = MotifTable([entry(held, provenance=[SYNTH])], allow_synthetic=True)
        for level in LOOKUP_LEVELS:
            assert table.lookup(asked, max_level=level).entry is None
        assert table.lookup(held).level == 1
