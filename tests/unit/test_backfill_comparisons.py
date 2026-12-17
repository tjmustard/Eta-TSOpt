"""``tools/backfill_sources.py`` treats a comparison as an item, like an entry (OPR.0.7.0.48, R37).

TJ's Option A lets ``commercial_findings`` pass a computed-only item, comparisons included, on
the strength of ``backfill_sources.py --check``. So the check must list every comparison, and
write mode must keep and rewrite its ``source`` records. Every table here is synthetic
(``allow_synthetic=True``), every file sits under ``tmp_path`` and the steering snapshot sits in
a tmp ``ETA_TSOPT_HELDOUT_DIR``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_commercial_unsteered import ROOT, _core, backfill
from test_computed_priors import (
    BOND,
    NC_DOI,
    SNAPSHOT,
    _row,
    _steering_snapshot,
    build_panel,
    derive,
    lit_entry,
    panel,
)
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import CoreTable, MotifTable, validate_library
from eta_tsopt.library.schema import MotifEntry
from eta_tsopt.library.snapshots import ENV, snapshot_file
from eta_tsopt.library.sources import Ledger, SourceRow, derive_source_records, source_counts
from eta_tsopt.library.tools import commercial_findings

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

LIT_DOI = "10.0000/test"  # the DOI test_computed_priors's ``lit`` records cite


@pytest.fixture(autouse=True)
def _heldout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV, str(tmp_path / "repo" / "heldout"))


def _rows(*dois: str) -> list[SourceRow]:
    return [_row(d) for d in dois]


def _strip(item: MotifEntry) -> MotifEntry:
    """The item without its ``source`` records."""
    kept = [p for p in item.provenance if json.loads(p)["scheme"] != "source"]
    return MotifEntry.model_validate({**item.model_dump(), "provenance": kept})


def _files(
    tmp_path: Path,
    entries: list[MotifEntry],
    comparisons: list[MotifEntry],
    rows: list[SourceRow],
    *,
    sourced: str,
    root: Path = ROOT,
) -> tuple[Path, Path, Path]:
    """Write the three files; ``sourced`` is ``all``, ``entries`` or ``none`` carrying records."""
    ledger = Ledger(rows)
    if sourced != "none":
        entries = [
            backfill._with_source(e, derive_source_records(e, ledger, repo_root=root))
            for e in entries
        ]
    if sourced == "all":
        comparisons = [
            backfill._with_source(c, derive_source_records(c, ledger, repo_root=root))
            for c in comparisons
        ]
    if sourced != "none":
        ledger = ledger.with_taken(source_counts([*entries, *comparisons]))
    motifs, cores, sources = (tmp_path / n for n in ("motifs.json", "cores.json", "sources.json"))
    table = MotifTable(entries, (), comparisons=comparisons, allow_synthetic=True)
    motifs.write_text(table.to_json(), "utf-8")
    cores.write_text(CoreTable([], (), allow_synthetic=True).to_json(), "utf-8")
    sources.write_text(ledger.to_json(), "utf-8")
    return motifs, cores, sources


def _run(files: tuple[Path, Path, Path], *flags: str, root: Path = ROOT) -> int:
    motifs, cores, sources = files
    argv = ["--motifs", str(motifs), "--cores", str(cores), "--sources", str(sources)]
    return int(backfill.main([*argv, "--root", str(root), *flags]))


def test_check_lists_comparisons(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Each comparison is a ``comparison:<key>`` line, judged as an entry is."""
    entry, comparison = lit_entry(BOND, 2.0), lit_entry(BOND, 2.2)
    core = _core("a_core_v1", priors_sha256=SNAPSHOT)
    snapshot = snapshot_file(SNAPSHOT, tmp_path / "repo" / "heldout")
    snapshot.parent.mkdir(parents=True)
    MotifTable([]).dump(snapshot)
    rows = _rows(LIT_DOI)
    files = _files(tmp_path, [entry], [comparison], rows, sourced="all")
    core_file = files[1]
    core_file.write_text(CoreTable([core], (), allow_synthetic=True).to_json(), "utf-8")
    capsys.readouterr()
    assert _run(files, "--check") == 0
    out = capsys.readouterr().out
    assert f"SOURCES item=comparison:{BOND} ok" in out
    assert f"SOURCES item={BOND} ok" in out
    assert "SOURCES item=a_core_v1 ok" in out
    assert "SOURCES items=3 failures=0" in out
    # the comparison without its ``source`` record fails; the entry still passes
    bare = _files(tmp_path, [entry], [comparison], rows, sourced="all")
    obj = json.loads(bare[0].read_text("utf-8"))
    obj["comparisons"][0]["provenance"] = [
        p for p in obj["comparisons"][0]["provenance"] if json.loads(p)["scheme"] != "source"
    ]
    bare[0].write_text(json.dumps(obj, indent=2, sort_keys=True), "utf-8")
    bare[0].write_text(MotifTable.load(bare[0]).to_json(), "utf-8")
    capsys.readouterr()
    assert _run(bare, "--check") == 1
    out = capsys.readouterr().out
    assert f"SOURCES item=comparison:{BOND} FAIL:" in out
    assert f"SOURCES item={BOND} ok" in out


def test_steered_computed_comparison_without_source_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Option A passes a steered computed comparison with no source record; the check fails it."""
    repo = tmp_path / "repo"
    build_panel(repo, panel(3))
    _steering_snapshot(repo)
    cand = tmp_path / "cand.json"
    assert derive(repo, cand) == 0
    computed = next(e for e in MotifTable.load(cand).entries if e.motif_key == BOND)
    comparison = _strip(computed)
    assert {r["scheme"] for r in comparison.records()} == {"computed"}
    entry = lit_entry(BOND, 2.0)
    held = _row(NC_DOI, nc=True, licence="CC-BY-NC-4.0")
    rows = [*_rows(LIT_DOI), held]
    files = _files(tmp_path, [entry], [comparison], rows, sourced="entries", root=repo)
    assert (
        commercial_findings(MotifTable.load(files[0]), CoreTable.load(files[1]), Ledger(rows)) == ()
    ), "Option A: a computed-only comparison is not a commercial finding"
    capsys.readouterr()
    assert _run(files, "--check", root=repo) == 1
    out = capsys.readouterr().out
    assert f"SOURCES item=comparison:{BOND} FAIL:" in out
    assert "differ from the 1 derived" in out


def test_write_keeps_comparisons(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Write mode restores a comparison's records, keeps it, and counts ``taken`` over all."""
    entry, comparison = lit_entry(BOND, 2.0), lit_entry(BOND, 2.2)
    rows = _rows(LIT_DOI)
    files = _files(tmp_path, [entry], [comparison], rows, sourced="none")
    capsys.readouterr()
    assert _run(files) == 0
    assert "SOURCES written files=3" in capsys.readouterr().out
    table = MotifTable.load(files[0], allow_synthetic=True)
    assert len(table.entries) == 1 and len(table.comparisons) == 1
    for item in (*table.entries, *table.comparisons):
        sources = [r for r in item.records() if r["scheme"] == "source"]
        assert [s["source_doi"] for s in sources] == [LIT_DOI]
        assert item.records()[-1]["scheme"] == "source"
    assert Ledger.load(files[2]).rows[0].taken == 2
    first = [p.read_bytes() for p in files]
    assert _run(files) == 0
    assert [p.read_bytes() for p in files] == first
    assert _run(files, "--check") == 0
    report = validate_library(files[0], files[1], allow_synthetic=True, sources_path=files[2])
    assert [f for f in report.findings if f.kind == "ledger"] == []


def test_write_refuses_comparison_change(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A comparison that would change beyond its ``source`` records is refused, as entries are.

    Two comparisons on one key sort by provenance. The second carries a second ``lit`` record
    that sorts before a ``source`` record, so giving the first its ``source`` record would
    swap them.
    """
    first = lit_entry(BOND, 2.2)
    extra = json.loads(first.provenance[0])
    extra["locator"] = "another place"
    second = lit_entry(BOND, 2.2, (json.dumps(extra, sort_keys=True),))
    files = _files(
        tmp_path, [lit_entry(BOND, 2.0)], [first, second], _rows(LIT_DOI), sourced="none"
    )
    before = [p.read_bytes() for p in files]
    capsys.readouterr()
    assert _run(files) == 1
    assert "SOURCES refused: the motif table would change beyond its source records" in (
        capsys.readouterr().out
    )
    assert [p.read_bytes() for p in files] == before
