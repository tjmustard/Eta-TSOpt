"""Proof tests for the source ledger, the ``source`` records and the commercial filter.

Release-0.7.0 slice 25 (R15): ``library/sources.py``, ``tools/backfill_sources.py``,
``drop_nc``, ``library validate --commercial`` and ``library sources``. Tests write only to
``tmp_path``; none runs a calculator.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
from importlib import resources
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from snapshot_local import SNAPSHOT_ROOT, require_bytes
from v060_guards import guard_home  # noqa: F401

from eta_tsopt import cli
from eta_tsopt.library import CoreTable, MotifTable, drop_nc, parse_provenance, validate_library
from eta_tsopt.library.cores import CORE_RECORD_SCHEMES, CORES_SCHEMA, parse_core_record
from eta_tsopt.library.schema import INGESTION_TRACKS, MotifEntry
from eta_tsopt.library.snapshots import ENV
from eta_tsopt.library.sources import (
    COMMERCIAL_SAFE_LICENCES,
    SOURCES_SCHEMA,
    Ledger,
    SourceRow,
    cap_faults,
    derive_source_records,
    read_ledger_raw,
    render_sources_md,
    restricted,
    source_counts,
    source_record,
    steering_dois,
)
from eta_tsopt.library.tools import commercial_findings, commercial_report

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

ROOT = Path(__file__).resolve().parents[2]
KUBELKA = "10.1021/acs.jpca.6b12240"
BLACK = "10.1073/pnas.1209316109"
T1X = "10.6084/m9.figshare.19614657.v4"
VERMEEREN = "10.1038/s41598-018-28998-3"
DA_CORE = "diels_alder_c6_4plus2_v1"
SHIPPED_DROPS = (
    "C_sp2_cn3--forming:ring6--C_sp2_cn3",
    "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
    "C_sp3_cn4--forming:acyclic--Cl_none_cn0",
    DA_CORE,
)
ROW_FIELDS = (
    "doi",
    "paper_doi",
    "citation",
    "licence",
    "licence_read",
    "role",
    "nc",
    "nd",
    "sa",
    "cap",
    "taken",
    "total",
    "total_note",
)


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "backfill_sources", ROOT / "tools" / "backfill_sources.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


backfill = _load_tool()


def _shipped(name: str) -> Path:
    return Path(str(resources.files("eta_tsopt.library") / "data" / name))


def _shipped_json(name: str) -> dict[str, Any]:
    return json.loads(_shipped(name).read_text(encoding="utf-8"))


def _dump(obj: dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, indent=1) + "\n"


def _row(
    doi: str,
    licence: str = "MIT",
    *,
    nc: bool = False,
    nd: bool = False,
    sa: bool = False,
    taken: int = 0,
    cap: dict[str, Any] | None = None,
    role: str = "library",
) -> SourceRow:
    return SourceRow.model_validate(
        {
            "doi": doi,
            "paper_doi": None,
            "citation": f"Test, A. A test source {doi}. Journal 2020.",
            "licence": licence,
            "licence_read": {
                "where": "capture test.xml, license element",
                "date": "2026-12-01",
                "capture_sha256": "0" * 64,
                "row": "qitem-20261201000000-00000000",
            },
            "role": role,
            "nc": nc,
            "nd": nd,
            "sa": sa,
            "cap": cap,
            "taken": taken,
            "total": None,
            "total_note": "a test source",
        }
    )


def _entry(doi: str, el: str, *, sources: list[str] | None = None, track: str = "A_stats") -> Any:
    """A mined motif entry citing ``doi``, with the given ``source`` records appended."""
    mined = {
        "scheme": "mined",
        "dataset_doi": doi,
        "paper_doi": doi,
        "licence": "CC0-1.0",
        "sha256": "0" * 64,
        "miner": "test",
        "command": ["test"],
        "n": 10,
        "ts_kind": "test",
        "theory": "testlevel",
        "bounds": "test",
        "slope": "insufficient",
    }
    return MotifEntry.model_validate(
        {
            "motif_key": f"{el}_term_cn1--breaking:acyclic--Zn_term_cn1",
            "primitive_kind": "bond",
            "median_val": 2.0,
            "iqr_val": 0.1,
            "min_bound": 1.9,
            "max_bound": 2.1,
            "sample_count": 10,
            "provenance": [json.dumps(mined, sort_keys=True), *(sources or [])],
        }
    )


def _write_tables(
    tmp_path: Path, entries: list[Any], templates: list[Any] | None = None
) -> tuple[Path, Path]:
    motifs = tmp_path / "motifs.json"
    cores = tmp_path / "cores.json"
    motifs.write_text(MotifTable(entries, (), allow_synthetic=True).to_json(), encoding="utf-8")
    cores.write_text(
        CoreTable(templates or (), (), allow_synthetic=True).to_json(), encoding="utf-8"
    )
    return motifs, cores


def _write_ledger(tmp_path: Path, rows: list[SourceRow], name: str = "sources.json") -> Path:
    path = tmp_path / name
    Ledger(rows).dump(path)
    return path


def _strip_source(obj: dict[str, Any], rows_key: str) -> dict[str, Any]:
    out = copy.deepcopy(obj)
    for item in out[rows_key]:
        item["provenance"] = [r for r in item["provenance"] if json.loads(r)["scheme"] != "source"]
    return out


def _copy_stripped(tmp_path: Path) -> tuple[Path, Path, Path]:
    """The shipped tables without ``source`` records and the ledger with every ``taken`` at 0."""
    motifs = tmp_path / "motif_priors.json"
    cores = tmp_path / "conserved_cores.json"
    sources = tmp_path / "sources.json"
    motifs.write_text(_dump(_strip_source(_shipped_json("motif_priors.json"), "entries")), "utf-8")
    cores.write_text(
        _dump(_strip_source(_shipped_json("conserved_cores.json"), "templates")), "utf-8"
    )
    sources.write_text(Ledger.load().with_taken({}).to_json(), encoding="utf-8")
    return motifs, cores, sources


def _backfill(motifs: Path, cores: Path, sources: Path, *extra: str) -> int:
    return int(
        backfill.main(
            ["--motifs", str(motifs), "--cores", str(cores), "--sources", str(sources), *extra]
        )
    )


# ----------------------------------------------------------------- the ledger


def test_ledger_shape() -> None:
    """The shipped ledger has the tag, the fields, sorted rows and a byte round-trip."""
    path = _shipped("sources.json")
    raw = read_ledger_raw(None)
    assert raw["schema"] == SOURCES_SCHEMA == "eta_tsopt.sources/1"
    dois = [r["doi"] for r in raw["sources"]]
    assert dois == sorted(dois) and len(dois) == len(set(dois)) == 5
    for row in raw["sources"]:
        assert set(row) == set(ROW_FIELDS)
        assert row["role"] in ("library", "heldout_local")
        if row["total"] is None:
            assert row["total_note"]
    assert path.read_bytes().decode("utf-8") == Ledger.load(path).to_json()
    by_doi = {r["doi"]: r for r in raw["sources"]}
    assert by_doi[KUBELKA]["cap"]["n"] == 2 and by_doi[KUBELKA]["cap"]["row"].startswith("qitem-")
    assert [r["doi"] for r in raw["sources"] if r["role"] == "heldout_local"] == [
        "10.1021/acs.jpca.1c09336"
    ]
    bad = _row(T1X).model_dump(mode="json") | {"total_note": None}
    with pytest.raises(ValueError, match="total_note"):
        SourceRow.model_validate(bad)
    with pytest.raises(ValueError, match="duplicate"):
        Ledger([_row(T1X), _row(T1X)])


def test_restricted_reasons() -> None:
    """Each flag and each licence outside the safe list is named; the safe ones are not."""
    assert restricted(_row("10.1000/a", nc=True)) == ("nc",)
    assert restricted(_row("10.1000/a", nd=True)) == ("nd",)
    assert restricted(_row("10.1000/a", sa=True)) == ("sa",)
    assert restricted(_row("10.1000/a", "none-stated")) == ("licence:none-stated",)
    assert restricted(_row("10.1000/a", "LicenseRef-X-NC")) == ("licence:LicenseRef-X-NC",)
    assert restricted(_row("10.1000/a", "GPL-3.0-only")) == ("licence:GPL-3.0-only",)
    assert restricted(_row("10.1000/a", "CC-BY-4.0", nc=True, nd=True)) == ("nc", "nd")
    for licence in COMMERCIAL_SAFE_LICENCES:
        assert restricted(_row("10.1000/a", licence)) == ()
    assert COMMERCIAL_SAFE_LICENCES == ("CC-BY-4.0", "CC0-1.0", "MIT")
    ledger = Ledger.load()
    row = ledger.get(KUBELKA)
    assert row is not None and restricted(row)[:2] == ("nc", "nd")


# ----------------------------------------------------------------- the source record


def _source(**changes: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "scheme": "source",
        "source_doi": T1X,
        "source_license": "MIT",
        "ingestion_track": "A_stats",
        "derived_from_nc": False,
        "nd": False,
        "sa": False,
    }
    record.update(changes)
    return record


def test_source_record_rules() -> None:
    """Field rules hold for both tables, and a ``source`` record is never a citation."""
    assert "source" in CORE_RECORD_SCHEMES
    assert INGESTION_TRACKS == ("A_direct", "A_stats", "B_facts")
    for track in INGESTION_TRACKS:
        good = json.dumps(_source(ingestion_track=track), sort_keys=True)
        assert parse_provenance(good)["ingestion_track"] == track
        assert parse_core_record(good)["ingestion_track"] == track
    bad = (
        _source(source_doi="not-a-doi"),
        _source(ingestion_track="C_other"),
        _source(derived_from_nc="no"),
        _source(nd=1),
        _source(sa=None),
        _source(source_license=3),
        _source(extra="x"),
    )
    for record in bad:
        with pytest.raises(ValueError):
            parse_provenance(json.dumps(record))
        with pytest.raises(ValueError):
            parse_core_record(json.dumps(record))
    for field in ("source_doi", "source_license", "ingestion_track", "derived_from_nc", "nd", "sa"):
        record = _source()
        del record[field]
        with pytest.raises(ValueError, match=field):
            parse_provenance(json.dumps(record))
        with pytest.raises(ValueError, match=field):
            parse_core_record(json.dumps(record))
    # never cited: a source record alone does not make an entry or a core
    only = _entry(T1X, "Br").model_dump()
    only["provenance"] = [json.dumps(_source(), sort_keys=True)]
    with pytest.raises(ValueError, match="needs a lit or mined record"):
        MotifTable([MotifEntry.model_validate(only)])
    core = _shipped_json("conserved_cores.json")["templates"][0]
    core["provenance"] = [json.dumps(_source(ingestion_track="B_facts"), sort_keys=True)]
    uncited = {"schema": CORES_SCHEMA, "templates": [core], "gaps": []}
    with pytest.raises(ValueError, match="uncited"):
        CoreTable._parse(json.dumps(uncited), allow_synthetic=False)


def test_old_tables_load() -> None:
    """A snapshot and a table with no ``source`` record load, with their tags unchanged."""
    file = require_bytes()  # the local-only pre-v0.7.0 snapshot; skips when absent
    snapshot = MotifTable.load(file)
    assert len(snapshot) == 273
    assert not any(r["scheme"] == "source" for e in snapshot.entries for r in e.records())
    assert json.loads(file.read_text(encoding="utf-8"))["schema"] == "eta_tsopt.motif_priors/1"
    shipped = MotifTable.load(_shipped("motif_priors.json"))
    computed = {
        e.motif_key for e in shipped.entries if any(r["scheme"] == "computed" for r in e.records())
    }
    # a Pd lit entry moves to ``comparisons`` (F28) while its computed one is added
    new = computed - {e.motif_key for e in snapshot.entries}
    assert len(shipped) + len(shipped.comparisons) == len(snapshot) + len(new)
    stripped = _strip_source(_shipped_json("motif_priors.json"), "entries")
    assert stripped["schema"] == "eta_tsopt.motif_priors/1"
    cores = _strip_source(_shipped_json("conserved_cores.json"), "templates")
    assert cores["schema"] == CORES_SCHEMA == "eta_tsopt.conserved_cores/1"
    kept = len(CoreTable._parse(json.dumps(cores), allow_synthetic=False).templates)
    assert kept == len(CoreTable.load_shipped().templates)


# ----------------------------------------------------------------- derivation and backfill


def test_shipped_sources_derived(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--check`` passes on the shipped files, and write mode re-derives them byte for byte."""
    require_bytes()  # steering reads the local-only snapshot; guard_home moved HOME, so say where
    monkeypatch.setenv(ENV, str(SNAPSHOT_ROOT))
    here = [str(_shipped(n)) for n in ("motif_priors.json", "conserved_cores.json", "sources.json")]
    assert _backfill(*(Path(p) for p in here), "--check") == 0
    out = capsys.readouterr().out
    motif_table, core_table = MotifTable.load(here[0]), CoreTable.load(here[1])
    items = [*motif_table.entries, *motif_table.comparisons, *core_table.templates]  # R37
    assert f"SOURCES items={len(items)} failures=0" in out
    assert "FAIL" not in out
    ledger = Ledger.load()
    counts = source_counts(items)
    assert counts == {
        KUBELKA: 2,
        VERMEEREN: 3,
        BLACK: 2,
        T1X: 267,
    }
    assert {r.doi: r.taken for r in ledger.rows} == counts | {"10.1021/acs.jpca.1c09336": 0}
    record = json.loads(CoreTable.load(here[1]).templates[0].provenance[0])
    assert steering_dois(record, ROOT) == [BLACK]
    # the stripped copy is rebuilt identically, and a second run changes no byte
    motifs, cores, sources = _copy_stripped(tmp_path)
    assert _backfill(motifs, cores, sources, "--check") == 1
    capsys.readouterr()
    assert _backfill(motifs, cores, sources) == 0
    for new, old in zip((motifs, cores, sources), here, strict=True):
        assert new.read_bytes() == Path(old).read_bytes()
    assert _backfill(motifs, cores, sources) == 0
    for new, old in zip((motifs, cores, sources), here, strict=True):
        assert new.read_bytes() == Path(old).read_bytes()
    with pytest.raises(ValueError, match="no ledger row for source DOI '10.9999/missing'"):
        derive_source_records(_entry("10.9999/missing", "Br"), ledger, repo_root=ROOT)


def test_backfill_refuses_other_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Any change beyond ``source`` records and ``taken`` is a refusal that writes nothing."""
    require_bytes()  # the shipped Pd cores steer on the local-only snapshot (OPR.0.7.0.46)
    monkeypatch.setenv(ENV, str(SNAPSHOT_ROOT))
    motifs, cores, sources = _copy_stripped(tmp_path)
    before = [p.read_bytes() for p in (motifs, cores, sources)]
    # a table the loader would write back differently (another indent)
    motifs.write_text(json.dumps(json.loads(motifs.read_text("utf-8")), indent=2), "utf-8")
    changed = motifs.read_bytes()
    assert _backfill(motifs, cores, sources) == 1
    assert "refused" in capsys.readouterr().out
    assert motifs.read_bytes() == changed
    assert [cores.read_bytes(), sources.read_bytes()] == before[1:]
    # a ledger written back differently
    motifs.write_bytes(before[0])
    sources.write_text(json.dumps(json.loads(sources.read_text("utf-8")), indent=2), "utf-8")
    ledger_text = sources.read_bytes()
    assert _backfill(motifs, cores, sources) == 1
    assert "refused" in capsys.readouterr().out
    assert sources.read_bytes() == ledger_text and motifs.read_bytes() == before[0]
    # a DOI with no ledger row is an error and writes nothing
    rows = [r for r in Ledger.load().rows if r.doi != T1X]
    sources.write_text(Ledger(rows).to_json(), "utf-8")
    assert _backfill(motifs, cores, sources) == 1
    assert "no ledger row" in capsys.readouterr().err
    assert motifs.read_bytes() == before[0] and cores.read_bytes() == before[1]


def test_backfill_argument_errors() -> None:
    """A missing argument is exit 2."""
    assert backfill.main(["--motifs", "x"]) == 2


# ----------------------------------------------------------------- validate


def test_validate_ledger_findings(tmp_path: Path) -> None:
    """Each ``provenance`` and ``ledger`` case of validate, and the raise list."""
    mit, nc = _row(T1X, "MIT", taken=1), _row("10.1000/nc", "CC-BY-NC-4.0", nc=True, taken=1)
    rec = source_record
    good = _entry(T1X, "Br", sources=[rec(mit, "A_stats")])
    motifs, cores = _write_tables(tmp_path, [good])
    ledger = _write_ledger(tmp_path, [mit])
    report = validate_library(motifs, cores, sources_path=ledger)
    assert report.ok and not report.findings

    def kinds(entries: list[Any], rows: list[SourceRow]) -> list[tuple[str, str]]:
        m, c = _write_tables(tmp_path, entries)
        found = validate_library(m, c, sources_path=_write_ledger(tmp_path, rows))
        return sorted((f.table, f.kind) for f in found.findings)

    # a citing record and no source record (full mode, since sources_path is given)
    assert kinds([_entry(T1X, "Br")], [_row(T1X)]) == [("motifs", "provenance")]
    # a source record that differs from what the citing records derive
    wrong = _entry(T1X, "Br", sources=[rec(mit, "A_direct")])
    assert kinds([wrong], [mit]) == [("motifs", "provenance")]
    # flags or licence that differ from the ledger row
    flipped = json.dumps(_source(derived_from_nc=True), sort_keys=True)
    assert kinds([_entry(T1X, "Br", sources=[flipped])], [mit]) == [("motifs", "provenance")]
    licence = json.dumps(_source(source_license="CC0-1.0"), sort_keys=True)
    assert kinds([_entry(T1X, "Br", sources=[licence])], [mit]) == [("motifs", "provenance")]
    # a source DOI with no ledger row
    assert ("motifs", "ledger") in kinds([good], [_row("10.1000/other")])
    # taken differs from the number of items carrying a source record
    assert kinds([good], [_row(T1X, taken=2)]) == [("sources", "ledger")]
    # taken above the cap, and an nc row with taken and no cap
    cap = {"n": 1, "row": "qitem-20261201000000-00000000", "basis": "test"}
    kept = _entry("10.1000/nc", "Cl", sources=[rec(nc, "A_stats")])
    both = [_entry("10.1000/nc", "Cl", sources=[rec(nc, "A_stats")]), _entry("10.1000/nc", "Br")]
    over = _row("10.1000/nc", "CC-BY-NC-4.0", nc=True, taken=2, cap=cap)
    assert kinds([kept], [nc]) == [("sources", "ledger")]
    assert kinds([kept], [_row("10.1000/nc", "CC-BY-NC-4.0", nc=True, taken=1, cap=cap)]) == []
    assert cap_faults(over) == ["taken 2 exceeds cap.n 1"]
    assert ("sources", "ledger") in kinds(both, [over])
    # a malformed row
    motifs, cores = _write_tables(tmp_path, [good])
    path = _write_ledger(tmp_path, [mit])
    raw = json.loads(path.read_text("utf-8"))
    raw["sources"][0]["total_note"] = None
    path.write_text(_dump(raw), "utf-8")
    found = validate_library(motifs, cores, sources_path=path)
    assert [f.kind for f in found.findings] == ["ledger", "ledger"]
    raw["sources"] = [{"doi": T1X}]
    path.write_text(_dump(raw), "utf-8")
    assert any(
        "missing field" in f.detail
        for f in validate_library(motifs, cores, sources_path=path).findings
    )
    # counts keep their keys and figures
    assert set(report.counts) == {
        "organic",
        "organometallic",
        "organometallic_bonds",
        "cores",
        "families",
    }


def test_validate_partial_and_raises(tmp_path: Path) -> None:
    """Synthetic tables validate as before; the ledger adds only its own raises."""
    plain = _entry(T1X, "Br")
    motifs, cores = _write_tables(tmp_path, [plain])
    absent = tmp_path / "no-such.json"
    assert validate_library(motifs, cores).ok  # no source record: the ledger is not even read
    carrying = _entry(
        KUBELKA, "Br", sources=[json.dumps(_source(source_doi=KUBELKA), sort_keys=True)]
    )
    m2, c2 = _write_tables(tmp_path, [carrying])
    found = validate_library(m2, c2)  # the shipped ledger, only for an item with a record
    assert [(f.table, f.kind) for f in found.findings] == [("motifs", "provenance")]
    unknown = _entry(
        "10.1000/zz", "Br", sources=[json.dumps(_source(source_doi="10.1000/zz"), sort_keys=True)]
    )
    m3, c3 = _write_tables(tmp_path, [unknown])
    assert ("motifs", "ledger") in {(f.table, f.kind) for f in validate_library(m3, c3).findings}
    with pytest.raises(OSError):
        validate_library(motifs, cores, sources_path=absent)
    notjson = tmp_path / "notjson.json"
    notjson.write_text("{", "utf-8")
    foreign = tmp_path / "foreign.json"
    foreign.write_text(json.dumps({"schema": "x/1", "sources": []}), "utf-8")
    shape = tmp_path / "shape.json"
    shape.write_text(json.dumps({"schema": SOURCES_SCHEMA, "sources": {}}), "utf-8")
    for bad in (notjson, foreign, shape):
        with pytest.raises(ValueError):
            validate_library(motifs, cores, sources_path=bad)


# ----------------------------------------------------------------- the commercial filter


def test_commercial_filter(tmp_path: Path) -> None:
    """One item per reason is dropped, the safe ones stay, and nothing restricted remains."""
    rows = [
        _row("10.1000/nc", "CC-BY-NC-4.0", nc=True),
        _row("10.1000/nd", "CC-BY-ND-4.0", nd=True),
        _row("10.1000/sa", "CC-BY-SA-4.0", sa=True),
        _row("10.1000/none", "none-stated"),
        _row("10.1000/ref", "LicenseRef-Custom"),
        _row("10.1000/mit", "MIT"),
        _row("10.1000/by", "CC-BY-4.0"),
        _row("10.1000/cc0", "CC0-1.0"),
    ]
    ledger = Ledger(rows)
    elements = ["Br", "Cl", "F", "I", "N", "O", "P", "S"]
    entries = [
        _entry(r.doi, el, sources=[source_record(r, "A_stats")])
        for r, el in zip(rows, elements, strict=True)
    ]
    core = CoreTable.load(_shipped("conserved_cores.json")).templates[0]
    spec = core.model_dump()
    non_source = [p for p in core.provenance if json.loads(p)["scheme"] != "source"]
    nc_core = type(core).model_validate(
        {
            **spec,
            "template_id": "restricted_core_v1",
            "provenance": [*non_source, source_record(rows[0], "B_facts")],
        }
    )
    safe_core = type(core).model_validate(
        {
            **spec,
            "template_id": "safe_core_v1",
            "provenance": [*non_source, source_record(rows[5], "B_facts")],
        }
    )
    motifs = MotifTable(
        entries, [{"key": "k", "kind": "bond", "reason": "r"}], allow_synthetic=True
    )
    cores = CoreTable(
        [nc_core, safe_core], [{"template_id": "g", "reason": "r"}], allow_synthetic=True
    )
    kept_motifs, kept_cores, dropped = drop_nc(motifs, cores, ledger)
    assert {d.item for d in dropped} == {entries[i].motif_key for i in range(5)} | {
        "restricted_core_v1"
    }
    assert {e.motif_key for e in kept_motifs.entries} == {entries[i].motif_key for i in (5, 6, 7)}
    assert [t.template_id for t in kept_cores.templates] == ["safe_core_v1"]
    assert kept_motifs.gaps == motifs.gaps and kept_cores.gaps == cores.gaps
    reasons = {d.item: d.reasons for d in dropped}
    assert reasons[entries[0].motif_key] == ("nc", "licence:CC-BY-NC-4.0")
    assert reasons[entries[3].motif_key] == ("licence:none-stated",)
    assert commercial_findings(kept_motifs, kept_cores, ledger) == ()
    # a source DOI with no ledger row is dropped, never passed
    stray = _entry("10.1000/stray", "Br", sources=[json.dumps(_source(source_doi="10.1000/stray"))])
    _, _, gone = drop_nc(MotifTable([stray], (), allow_synthetic=True), CoreTable(), ledger)
    assert gone[0].reasons == ("ledger:no-row",)
    # it never passes by omission: a citing item with no source record is a finding
    bare = MotifTable([_entry(T1X, "Br")], (), allow_synthetic=True)
    kept, _, none = drop_nc(bare, CoreTable(), ledger)
    assert none == () and len(kept) == 1
    found = commercial_findings(kept, CoreTable(), ledger)
    assert [(f.kind, f.item) for f in found] == [("commercial", kept.entries[0].motif_key)]


def test_commercial_filter_shipped() -> None:
    """On the shipped tables the filter drops the two Kubelka entries, DA C-C and the DA core."""
    lines, ok = commercial_report()
    assert ok
    drops = [line for line in lines if line.startswith("COMMERCIAL drop ")]
    assert sorted(line.split()[2] for line in drops) == sorted(SHIPPED_DROPS)
    by_item = {line.split()[2]: line for line in drops}
    assert f"doi={BLACK} reasons=licence:none-stated" in by_item[DA_CORE]
    assert f"doi={KUBELKA}" in by_item["C_sp3_cn4--breaking:acyclic--Cl_term_cn1"]
    motifs = MotifTable.load(_shipped("motif_priors.json"))
    cores = CoreTable.load_shipped()
    kept_motifs, kept_cores, _ = drop_nc(motifs, cores, Ledger.load())
    n_cores = len(cores.templates) - 1  # the DA core is the one core dropped
    assert len(kept_motifs) == len(motifs) - 3 and len(kept_cores.templates) == n_cores
    assert (
        f"COMMERCIAL dropped entries=3 cores=1 kept entries={len(kept_motifs)} cores={n_cores}"
        in lines
    )
    assert len(kept_motifs.gaps) == 3 and len(kept_cores.gaps) == 3
    assert commercial_findings(kept_motifs, kept_cores, Ledger.load()) == ()


# ----------------------------------------------------------------- SOURCES.md


def test_sources_md_current(capsys: pytest.CaptureFixture[str]) -> None:
    """``library sources`` prints exactly the committed ``SOURCES.md``."""
    assert cli.main(["library", "sources"]) == 0
    printed = capsys.readouterr().out
    assert printed == (ROOT / "SOURCES.md").read_bytes().decode("utf-8")
    text = render_sources_md(
        Ledger.load(), MotifTable.load(_shipped("motif_priors.json")), CoreTable.load_shipped()
    )
    assert text == printed
    for sentence in (
        "Eta-TSOpt ships no third-party coordinates or structures.",
        "Listing a source gives credit; it does not mean its authors or publishers endorse "
        "Eta-TSOpt.",
        "Numbers from sources with restricted licences are not reproduced here.",
        "library validate --commercial",
        "[docs/LICENSING.md](docs/LICENSING.md)",
    ):
        assert sentence in printed
    assert printed.index("## 10.1021/acs.jpca.6b12240") < printed.index(
        "## 10.1021/acs.jpca.1c09336"
    )
    assert "never shipped" in printed.split("## 10.1021/acs.jpca.1c09336")[1]


def test_sources_md_no_values() -> None:
    """No value of a restricted source and no home path appears in the credits."""
    text = (ROOT / "SOURCES.md").read_text(encoding="utf-8")
    ledger = Ledger.load()
    motifs = MotifTable.load(_shipped("motif_priors.json"))
    checked = 0
    for entry in motifs.entries:
        rows = [
            ledger.get(str(r["source_doi"])) for r in entry.records() if r["scheme"] == "source"
        ]
        if any(row is not None and restricted(row) for row in rows):
            for number in (str(entry.median_val), f"{entry.median_val:.2f}"):
                assert number not in text
            checked += 1
    assert checked == 3
    assert not re.search(r"/home/|/Users/|\$HOME|~/", text)
    for core in CoreTable.load_shipped().templates:
        for row in core.core_coords:
            assert not any(f"{v:.3f}" in text for v in row)


# ----------------------------------------------------------------- CLI


def test_cli_commercial_and_sources_exits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exits 0, 1 and 2 of ``validate --sources/--commercial`` and ``sources``."""
    assert cli.main(["library", "validate", "--commercial"]) == 0
    out = capsys.readouterr().out
    assert out.count("COMMERCIAL drop ") == 4
    assert cli.main(["library", "validate", "--categories", "--list-approved"]) == 0
    counts = validate_library().counts
    assert (
        f"VALIDATE counts organic={counts['organic']} organometallic={counts['organometallic']} "
        f"organometallic_bonds={counts['organometallic_bonds']}"
    ) in capsys.readouterr().out
    # a finding is exit 1: a ledger whose taken figures disagree
    wrong = _write_ledger(tmp_path, [r for r in Ledger.load().with_taken({}).rows])
    assert cli.main(["library", "validate", "--sources", str(wrong)]) == 1
    assert "VALIDATE finding sources" in capsys.readouterr().out
    # a citing item with no source record: validate --commercial fails
    motifs = tmp_path / "motifs.json"
    motifs.write_text(_dump(_strip_source(_shipped_json("motif_priors.json"), "entries")), "utf-8")
    assert cli.main(["library", "validate", "--commercial", "--motifs", str(motifs)]) == 1
    assert "commercial" in capsys.readouterr().out
    # exit 2: a missing, foreign or unreadable file; one line on stderr, nothing on stdout
    missing = str(tmp_path / "missing.json")
    foreign = tmp_path / "foreign.json"
    foreign.write_text(json.dumps({"schema": "x/1", "sources": []}), "utf-8")
    for argv, action in (
        (["validate", "--sources", missing], "validate"),
        (["validate", "--commercial", "--sources", missing], "validate"),
        (["validate", "--sources", str(foreign)], "validate"),
        (["sources", "--sources", missing], "sources"),
        (["sources", "--sources", str(foreign)], "sources"),
        (["sources", "--motifs", missing], "sources"),
    ):
        assert cli.main(["library", *argv]) == 2
        captured = capsys.readouterr()
        assert not captured.out
        assert captured.err.startswith(f"library {action}: ") and captured.err.count("\n") == 1
    assert cli.main(["library", "sources", "--unknown"]) == 2
    capsys.readouterr()
    assert cli.main(["library", "sources", "--motifs", str(motifs)]) == 0
    assert "Nothing from this source is shipped at present." in capsys.readouterr().out
