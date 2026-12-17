"""The commercial filter accepts an unsteered computed item (OPR.0.7.0.37, TJ: "Option A").

``library validate --commercial`` no longer flags an item whose only records are Eta-TSOpt's own
computed kinds. The exemption is safe only because ``tools/backfill_sources.py --check``
re-derives each item's steering sources from its runs and snapshot, so the tests below pin both
halves. Every table here is synthetic (``allow_synthetic=True``) and every file is written under
``tmp_path``; the snapshots sit in a tmp ``ETA_TSOPT_HELDOUT_DIR``.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from test_computed_priors import (
    BOND,
    NC_DOI,
    SNAPSHOT,
    _steering_snapshot,
    computed_entry,
    lit_entry,
)
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import CoreTable, MotifTable
from eta_tsopt.library.cores import CoreTemplate3D
from eta_tsopt.library.snapshots import ENV
from eta_tsopt.library.sources import Ledger, SourceRow, derive_source_records
from eta_tsopt.library.tools import commercial_findings, commercial_report

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src" / "eta_tsopt" / "library" / "data"
CITED = "10.9999/cited-test"


def _load_backfill() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "backfill_sources_unsteered", ROOT / "tools" / "backfill_sources.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


backfill = _load_backfill()


def _row(doi: str, *, nc: bool = False, licence: str = "MIT", taken: int = 0) -> SourceRow:
    return SourceRow.model_validate(
        {
            "doi": doi,
            "paper_doi": None,
            "citation": f"Test, A. A test source {doi}. Journal 2020.",
            "licence": licence,
            "licence_read": {
                "where": "capture test.xml",
                "date": "2026-12-01",
                "capture_sha256": "0" * 64,
                "row": "qitem-20261201000000-00000000",
            },
            "role": "library",
            "nc": nc,
            "nd": False,
            "sa": False,
            "cap": None,
            "taken": taken,
            "total": None,
            "total_note": "a test source",
        }
    )


def _core(template_id: str, **record: Any) -> CoreTemplate3D:
    """The shipped Diels-Alder core without its ``source`` records, under another id.

    ``record`` overrides fields of its ``computed`` record.
    """
    shipped = json.loads((DATA / "conserved_cores.json").read_text("utf-8"))["templates"][0]
    kept = [p for p in shipped["provenance"] if json.loads(p)["scheme"] != "source"]
    computed = {**json.loads(kept[0]), **record}
    return CoreTemplate3D.model_validate(
        {
            **shipped,
            "template_id": template_id,
            "provenance": [json.dumps(computed, sort_keys=True)],
        }
    )


def _tables(
    tmp_path: Path, entries: list[Any], templates: list[Any], rows: list[SourceRow]
) -> tuple[Path, Path, Path]:
    motifs, cores, sources = (tmp_path / n for n in ("motifs.json", "cores.json", "sources.json"))
    motifs.write_text(MotifTable(entries, (), allow_synthetic=True).to_json(), "utf-8")
    cores.write_text(CoreTable(templates, (), allow_synthetic=True).to_json(), "utf-8")
    sources.write_text(Ledger(rows).to_json(), "utf-8")
    return motifs, cores, sources


def _check(motifs: Path, cores: Path, sources: Path) -> int:
    return int(
        backfill.main(
            [
                "--motifs",
                str(motifs),
                "--cores",
                str(cores),
                "--sources",
                str(sources),
                "--root",
                str(ROOT),
                "--check",
            ]
        )
    )


def test_unsteered_computed_passes(tmp_path: Path) -> None:
    """A computed motif and a computed core, with no citing and no ``source`` record, pass."""
    entry = computed_entry()
    core = _core("unsteered_core_v1")
    assert {r["scheme"] for r in entry.records()} == {"computed"}
    assert {r["scheme"] for r in core.records()} == {"computed"}
    ledger = Ledger([_row(CITED)])
    found = commercial_findings(
        MotifTable([entry], (), allow_synthetic=True),
        CoreTable([core], (), allow_synthetic=True),
        ledger,
    )
    assert found == ()
    lines, ok = commercial_report(*_tables(tmp_path, [entry], [core], [_row(CITED)]))
    text = "\n".join(lines)
    assert ok, lines
    assert not [line for line in lines if line.startswith("COMMERCIAL drop ")]
    assert "COMMERCIAL dropped entries=0 cores=0 kept entries=1 cores=1" in text


def test_citing_without_source_still_fails() -> None:
    """An item with a ``lit`` record and no ``source`` record is still the finding."""
    cited = lit_entry(BOND)
    lit_core = json.dumps(
        {
            "scheme": "lit",
            "url": "https://example.invalid/si",
            "locator": "test",
            "licence": "MIT",
            "artifact_sha256": "0" * 64,
            "atom_map": [0, 1, 2, 3, 4, 5],
            "frame": "centroid",
        },
        sort_keys=True,
    )
    base = _core("cited_and_computed_v1")
    both = CoreTemplate3D.model_validate(
        {**base.model_dump(), "provenance": [*base.provenance, lit_core]}
    )
    assert {r["scheme"] for r in both.records()} == {"computed", "lit"}
    found = commercial_findings(
        MotifTable([cited], (), allow_synthetic=True),
        CoreTable([both], (), allow_synthetic=True),
        Ledger([_row(CITED)]),
    )
    detail = "cites a source but has no source record"
    assert {(f.table, f.item, f.kind, f.detail) for f in found} == {
        ("motifs", cited.motif_key, "commercial", detail),
        ("cores", both.template_id, "commercial", detail),
    }


def test_steered_computed_without_source_fails_the_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The filter passes a steered computed core with no ``source`` record; the check fails it."""
    repo = tmp_path / "repo"
    monkeypatch.setenv(ENV, str(repo / "heldout"))
    (repo / "heldout" / "priors").mkdir(parents=True)
    _steering_snapshot(repo)
    core = _core("steered_core_v1", priors_sha256=SNAPSHOT)
    row = _row(NC_DOI)
    motifs, cores, sources = _tables(tmp_path, [], [core], [row])
    assert commercial_findings(MotifTable.load(motifs), CoreTable.load(cores), Ledger([row])) == ()
    capsys.readouterr()
    assert _check(motifs, cores, sources) == 1
    out = capsys.readouterr().out
    assert "SOURCES item=steered_core_v1 FAIL:" in out
    assert "differ from the 1 derived" in out
    # with its derived ``source`` record the same core passes the check
    derived = derive_source_records(core, Ledger([row]), repo_root=ROOT)
    assert len(derived) == 1
    fixed = CoreTemplate3D.model_validate(
        {**core.model_dump(), "provenance": [*core.provenance, *derived]}
    )
    motifs, cores, sources = _tables(tmp_path, [], [fixed], [_row(NC_DOI, taken=1)])
    assert _check(motifs, cores, sources) == 0


def test_check_fails_closed_without_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With the snapshot absent, ``--check`` fails the computed item rather than passing it."""
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv(ENV, str(empty))
    core = _core("unsteered_core_v1", priors_sha256=SNAPSHOT)
    motifs, cores, sources = _tables(tmp_path, [], [core], [_row(CITED)])
    capsys.readouterr()
    assert _check(motifs, cores, sources) == 1
    out = capsys.readouterr().out
    assert "SOURCES item=unsteered_core_v1 FAIL:" in out
    assert "Errno 2" in out
    assert "SOURCES items=1 failures=1" in out
