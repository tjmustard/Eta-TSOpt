"""The shipped motif-prior table, its fixtures and the citation check (release-0.5.0, slice 05).

``test_shipped_table_provenance`` is the qa proof of the shipped file: every entry is cited, none
is approved, every literature entry carries no bound and every mined entry clears the shipping
floor. The check tool is exercised on synthetic captures under ``tmp_path``; no test reads a
``~/.hacf`` path or the network.
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import math
import shutil
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from eta_tsopt.library import diff_reactant_product
from eta_tsopt.library.schema import (
    MIN_SHIPPED_MINED_SAMPLES,
    TABLE_SCHEMA,
    MotifEntry,
    MotifTable,
    parse_key,
)

pytestmark = pytest.mark.usefixtures("no_network")

REPO = Path(__file__).resolve().parents[2]
SHIPPED = REPO / "src" / "eta_tsopt" / "library" / "data" / "motif_priors.json"
DATA = REPO / "tests" / "data"
FIXTURES = {
    "kubelka2017": ("sn2_cl_ch3cl", "reactant.xyz", "product.xyz"),
    "black2012": ("diels_alder", "reactant.xyz", "product_nearest.xyz"),
    "vermeeren2018": ("pd_phcl", "reactant.xyz", "product.xyz"),
}
REQUIRED_GAPS = {
    "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1",
    "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3",
    "C_sp3_cn4--breaking:ring3--Cl_term_cn1@Pd",
}


def load_tool() -> ModuleType:
    """Import ``tools/check_priors.py`` by path."""
    spec = importlib.util.spec_from_file_location(
        "check_priors", REPO / "tools" / "check_priors.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    """Read a standard XYZ file."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


# ----------------------------------------------------------------- the shipped file


def test_shipped_table_provenance() -> None:
    """The shipped table is cited, unapproved, bound-free where literature, and well formed."""
    table = MotifTable.load(SHIPPED)
    assert len(table) > 0
    for entry in table.entries:
        records = entry.records()
        schemes = {r["scheme"] for r in records}
        assert schemes & {"lit", "mined", "computed_ts", "computed"}, entry.motif_key
        assert "synthetic" not in schemes, entry.motif_key
        assert "approved" not in schemes, entry.motif_key
        assert entry.approved is False, entry.motif_key  # Q4-A: TJ approves later
        assert parse_key(entry.motif_key).kind == entry.primitive_kind
        if "lit" in schemes:
            assert entry.sample_count == 1, entry.motif_key
            assert entry.min_bound is None and entry.max_bound is None, entry.motif_key
        if "mined" in schemes:
            assert entry.sample_count >= MIN_SHIPPED_MINED_SAMPLES, entry.motif_key
            if entry.primitive_kind == "dihedral":
                assert entry.min_bound is not None and entry.max_bound is not None
                assert -math.pi <= entry.min_bound <= entry.max_bound <= math.pi, entry.motif_key
    gap_keys = {g["key"] for g in table.gaps}
    assert gap_keys.isdisjoint(e.motif_key for e in table.entries)
    mined_keys = {e.motif_key for e in table.entries if "mined" in e.provenance[0]}
    for key in REQUIRED_GAPS:  # R4: a mined entry may fill a gap
        assert key in gap_keys or key in mined_keys, key
    for gap in table.gaps:
        parse_key(gap["key"])
        assert gap["reason"].strip()
    text = SHIPPED.read_bytes()
    assert table.to_json().encode("utf-8") == text
    assert MotifTable.load(SHIPPED).to_json().encode("utf-8") == text


def test_shipped_keys_match_fixtures() -> None:
    """Each literature key is emitted by the matcher on its fixture."""
    table = MotifTable.load(SHIPPED)
    emitted: dict[str, set[str]] = {}
    for name, (directory, reactant, product) in FIXTURES.items():
        symbols, x_r = read_xyz(DATA / directory / reactant)
        _, x_p = read_xyz(DATA / directory / product)
        diff = diff_reactant_product(symbols, x_r, x_p)
        emitted[name] = {a.key for a in (*diff.bonds, *diff.angles, *diff.dihedrals)}
    lit_entries = 0
    for entry in (*table.entries, *table.comparisons):  # F28: a Pd lit value may sit in either
        for rec in entry.records():
            if rec["scheme"] != "lit":
                continue
            lit_entries += 1
            source = str(rec["capture"]).split("_")[0]
            assert entry.motif_key in emitted[source], (entry.motif_key, source)
    assert lit_entries == 3  # the three Vermeeren values (R15 replaced the other three)


# ----------------------------------------------------------------- the check tool

XML = (
    "<article><body><table-wrap id='tbl1'><label>Table 1</label><table><thead><tr><th></th>"
    "<th>CH<sub>3</sub>Cl</th></tr></thead><tbody><tr><td>A–Cl (TS)</td><td>2.351</td></tr>"
    "</tbody></table></table-wrap></body></article>"
)
KEY = "C_sp3_cn4--breaking:acyclic--Cl_term_cn1"
LOCATOR = "Table 1, row A–Cl (TS), column CH3Cl"


def sha(path: Path) -> str:
    """Return a file's sha256."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lit_record(capture: Path, *, read_from: str = "table_text", quote: str = "2.351") -> str:
    """Return a ``lit`` provenance string for a capture file."""
    return json.dumps(
        {
            "scheme": "lit",
            "doi": "10.0000/test.paper",
            "url": "https://doi.org/10.0000/test.paper",
            "locator": LOCATOR,
            "read_from": read_from,
            "quote": quote,
            "unit": "angstrom",
            "theory": "test-theory",
            "licence": "CC-BY-4.0",
            "capture": capture.name,
            "sha256": sha(capture),
            "retrieved": "2026-12-07",
        },
        sort_keys=True,
    )


def entry_for(provenance: list[str], *, median: float = 2.351, **extra: object) -> MotifEntry:
    """Return a lit-shaped entry carrying ``provenance``."""
    fields: dict[str, object] = {
        "motif_key": KEY,
        "primitive_kind": "bond",
        "median_val": median,
        "iqr_val": 0.0,
        "sample_count": 1,
        "provenance": provenance,
    }
    fields.update(extra)
    return MotifEntry.model_validate(fields)


def write_table(path: Path, entries: list[MotifEntry]) -> Path:
    """Write a table file holding ``entries`` and no gaps."""
    MotifTable(entries, []).dump(path)
    return path


def run_tool(table: Path, sources: Path, mined: Path | None = None) -> tuple[int, str]:
    """Run the tool's ``main`` and return the exit code and what it printed."""
    tool = load_tool()
    argv = ["--table", str(table), "--sources", str(sources)]
    if mined is not None:
        argv += ["--mined", str(mined)]
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
        code = int(tool.main(argv))
    return code, buffer.getvalue()


def test_check_priors_tool(tmp_path: Path) -> None:
    """The tool passes a good table, fails a changed quote or byte, and reads by eye otherwise."""
    sources = tmp_path / "sources"
    sources.mkdir()
    xml = sources / "cap.xml"
    xml.write_text(XML, encoding="utf-8")

    table = write_table(tmp_path / "t.json", [entry_for([lit_record(xml)])])
    code, out = run_tool(table, sources)
    assert code == 0, out
    assert f"PRIOR key={KEY} scheme=lit check=pass" in out
    assert "PRIORS entries=1 lit=1 mined=0 by_eye=0 gaps=0 failures=0" in out

    # A changed quote (and median, which the load ties to it) no longer matches the cell.
    bad = write_table(
        tmp_path / "quote.json", [entry_for([lit_record(xml, quote="2.352")], median=2.352)]
    )
    code, out = run_tool(bad, sources)
    assert code == 1 and "check=FAIL:cell" in out

    # A changed byte in the capture fails the sha256.
    changed = tmp_path / "changed"
    shutil.copytree(sources, changed)
    (changed / "cap.xml").write_text(XML.replace("2.351", "2.350"), encoding="utf-8")
    code, out = run_tool(table, changed)
    assert code == 1 and "check=FAIL:sha256" in out

    # A figure_image record is read by eye; the sha256 still applies.
    png = sources / "fig.png"
    png.write_bytes(b"\x89PNG not really")
    eye = write_table(
        tmp_path / "eye.json", [entry_for([lit_record(png, read_from="figure_image")])]
    )
    code, out = run_tool(eye, sources)
    assert code == 0, out
    assert f"CHECK-BY-EYE fig.png {LOCATOR} 2.351" in out
    assert f"PRIOR key={KEY} scheme=lit check=by-eye" in out
    assert "by_eye=1" in out

    # R3: a table_text record on a non-XML capture (a PDF) is read by eye; a changed byte fails.
    pdf = sources / "x.pdf"
    pdf.write_bytes(b"%PDF-1.4 a few bytes")
    pdf_table = write_table(tmp_path / "pdf.json", [entry_for([lit_record(pdf)])])
    code, out = run_tool(pdf_table, sources)
    assert code == 0, out
    assert "CHECK-BY-EYE x.pdf" in out and "check=by-eye" in out
    pdf.write_bytes(b"%PDF-1.4 a few bytez")
    code, out = run_tool(pdf_table, sources)
    assert code == 1 and "check=FAIL:sha256" in out

    # A mined record without --mined fails; with the run directory it passes; altered, it fails.
    mined_entry = entry_for(
        [
            json.dumps(
                {
                    "scheme": "mined",
                    "dataset_doi": "10.0000/test.dataset",
                    "paper_doi": "10.0000/test.paper",
                    "licence": "MIT",
                    "sha256": "0" * 64,
                    "miner": "eta_tsopt test",
                    "command": ["python", "-m", "eta_tsopt.library.miner"],
                    "n": 12,
                    "ts_kind": "synthetic",
                    "theory": "test-theory",
                    "bounds": "rule:min-iqr,max+iqr",
                    "slope": "insufficient",
                },
                sort_keys=True,
            )
        ],
        median=2.4,
        sample_count=12,
        iqr_val=0.1,
        min_bound=2.2,
        max_bound=2.6,
    )
    mined_table = write_table(tmp_path / "mined.json", [mined_entry])
    code, out = run_tool(mined_table, sources)
    assert code == 1 and "FAIL:mined record but no --mined" in out
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    output = run_dir / "motif_priors_t1x.json"
    MotifTable([mined_entry], [], allow_synthetic=True).dump(output)
    (run_dir / "RUN.md").write_text(f"output_sha256: {sha(output)}\n", encoding="utf-8")
    code, out = run_tool(mined_table, sources, run_dir)
    assert code == 0, out
    assert "PRIORS entries=1 lit=0 mined=1 by_eye=0 gaps=0 failures=0" in out
    (run_dir / "RUN.md").write_text(f"output_sha256: {'1' * 64}\n", encoding="utf-8")
    code, out = run_tool(mined_table, sources, run_dir)
    assert code == 1 and "FAIL:sha256 of motif_priors_t1x.json" in out

    # Replan R1: an entry with only an approved record is uncited; the load refuses its table.
    approved = json.dumps(
        {"scheme": "approved", "by": "TJ", "commit": "a" * 40, "row": "qitem-20261207000000-test"},
        sort_keys=True,
    )
    only = entry_for([approved], approved=True)
    assert load_tool().check_entry(only, sources, None) == "FAIL:uncited"
    path = tmp_path / "approved_only.json"
    obj = {"schema": TABLE_SCHEMA, "entries": [only.model_dump(mode="json")], "gaps": []}
    path.write_text(json.dumps(obj, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    code, out = run_tool(path, sources)
    assert code == 1 and "needs a lit or mined record" in out
