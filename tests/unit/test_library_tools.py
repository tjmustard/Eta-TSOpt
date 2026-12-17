"""Proof tests for ``library/tools.py`` (release-0.7.0 slice 01)."""

from __future__ import annotations

import builtins
import copy
import io
import json
import math
import os
import subprocess
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from snapshot_local import require_bytes
from v060_guards import guard_home  # noqa: F401

import eta_tsopt
from eta_tsopt.library import (
    HANDOFF_TARGETS,
    REVIEWERS,
    SCHEME_FLOORS,
    CoreTable,
    MotifTable,
    approve_motif,
    approve_template,
    inspect_reaction_priors,
    parse_key,
    validate_library,
)
from eta_tsopt.library.schema import MotifEntry

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

DA = Path(__file__).resolve().parents[1] / "data" / "diels_alder"
R, P = DA / "reactant.xyz", DA / "product_nearest.xyz"
MINED_BY = "eta_tsopt 0.5.0"
CC = "C_sp2_cn3--forming:ring6--C_sp2_cn3"


def _shipped(name: str) -> dict[str, Any]:
    source = resources.files("eta_tsopt.library") / "data" / name
    return json.loads(source.read_text(encoding="utf-8"))


def _mined(n: int, slope: str = "theil_sen") -> str:
    record = {
        "scheme": "mined",
        "dataset_doi": "10.0000/test",
        "paper_doi": "10.0000/test",
        "licence": "CC0-1.0",
        "sha256": "0" * 64,
        "miner": "test",
        "command": ["test"],
        "n": n,
        "ts_kind": "test",
        "theory": "testlevel",
        "bounds": "test",
        "slope": slope,
    }
    return json.dumps(record, sort_keys=True)


def _lit(value: float) -> str:
    record = {
        "scheme": "lit",
        "doi": "10.0000/test",
        "url": "https://example.invalid",
        "locator": "test",
        "read_from": "table_text",
        "quote": str(value),
        "unit": "angstrom",
        "theory": "testlevel",
        "licence": "CC0-1.0",
        "capture": "test",
        "sha256": "0" * 64,
        "retrieved": "2026-12-07",
    }
    return json.dumps(record, sort_keys=True)


APPROVED = json.dumps(
    {"scheme": "approved", "by": "TJ", "commit": "0" * 40, "row": "qitem-test"}, sort_keys=True
)


def _entry(key: str = CC, n: int = 12, **over: Any) -> dict[str, Any]:
    """A synthetic entry; the numbers are test values, not chemistry."""
    entry = {
        "motif_key": key,
        "primitive_kind": "bond",
        "median_val": 2.0,
        "iqr_val": 0.1,
        "min_bound": 1.5,
        "max_bound": 2.5,
        "sample_count": n,
        "approved": False,
        "provenance": [_mined(n)],
    }
    entry.update(over)
    return entry


def _core(**over: Any) -> dict[str, Any]:
    core = copy.deepcopy(_shipped("conserved_cores.json")["templates"][0])
    core.update(over)
    return core


def _motifs(
    tmp_path: Path, entries: list[Any], gaps: list[Any] | None = None, **extra: Any
) -> Path:
    obj = {"schema": "eta_tsopt.motif_priors/1", "entries": entries, "gaps": gaps or [], **extra}
    path = tmp_path / "motifs.json"
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path


def _cores(tmp_path: Path, templates: list[Any], gaps: list[Any] | None = None) -> Path:
    obj = {"schema": "eta_tsopt.conserved_cores/1", "templates": templates, "gaps": gaps or []}
    path = tmp_path / "cores.json"
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- validate


def test_validate_shipped_clean() -> None:
    """The shipped tables are clean; counts match figures derived from the files by class."""
    report = validate_library()
    print("\n".join(report.lines(categories=True)))
    assert report.ok and report.findings == ()

    entries = _shipped("motif_priors.json")["entries"]
    organic = organometallic = bonds = 0
    for entry in entries:
        records = [json.loads(r) for r in entry["provenance"]]
        parsed = parse_key(entry["motif_key"])
        if any(r.get("miner") == MINED_BY for r in records):
            organic += 1
        context = getattr(parsed, "context", None)
        if context is not None or {d[0] for d in parsed.descriptors} - {"C", "H", "N", "O"}:
            scheme = next(r["scheme"] for r in records if r["scheme"] in SCHEME_FLOORS)
            if entry["sample_count"] >= SCHEME_FLOORS[scheme]:
                organometallic += 1
                bonds += entry["primitive_kind"] == "bond"

    metals = {"Pd": "Pd", "Ni": "Ni", "Rh": "Rh", "Pt": "Pt/Ir", "Ir": "Pt/Ir", "Ru": "Ru"}
    families = [
        {metals[s] for s in t["core_symbols"] if s in metals}
        for t in _shipped("conserved_cores.json")["templates"]
    ]
    assert report.counts == {
        "organic": organic,
        "organometallic": organometallic,
        "organometallic_bonds": bonds,
        "cores": sum(1 for f in families if f),
        "families": len(set().union(*families)),
    }
    assert report.targets == HANDOFF_TARGETS
    assert report.counts["organic"] >= 150 and report.targets_met["organic"]
    assert "organic=met" in report.lines()[-1]
    assert sum(report.categories.values()) == report.counts["organic"]


def test_validate_count_rules(tmp_path: Path) -> None:
    """F26: a lit Pd key counts, a CHNO mine below 10 does not, gaps and comparisons add nothing."""
    lit_pd = _entry(
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2",
        n=1,
        iqr_val=0.0,
        min_bound=None,
        max_bound=None,
        provenance=[_lit(2.0)],
    )
    few = _entry(n=9)
    gap = {"key": "Cl_term_cn1--forming:ring3--Pd_sd_cn2", "kind": "bond", "reason": "test"}
    metal_core = _core(
        template_id="pt_test_v1",
        core_smarts="[Pt:1]~[Ir:2]",
        core_symbols=["Pt", "Ir"],
        core_coords=[[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]],
        active_primitives=[{"kind": "bond", "atoms": [0, 1], "weight": 1.0}],
        provenance=[json.dumps({"scheme": "synthetic", "note": "test"})],
    )
    cores = _cores(tmp_path, [_core(), metal_core])
    for comparisons in ([], [lit_pd]):
        motifs = _motifs(tmp_path, [lit_pd, few], [gap], comparisons=comparisons)
        report = validate_library(motifs, cores)
        assert report.ok, report.lines()
        assert report.counts == {
            "organic": 0,
            "organometallic": 1,
            "organometallic_bonds": 1,
            "cores": 1,
            "families": 1,
        }
        assert not any(report.targets_met.values())


def test_validate_counts_context(tmp_path: Path) -> None:
    """F26: a CHNO key with a metal context is organometallic; the re-key moves no count."""
    key = f"{CC}@Pd"
    report = validate_library(_motifs(tmp_path, [_entry(key)]), _cores(tmp_path, []))
    assert report.ok, report.lines()
    assert report.counts["organic"] == 0 and report.counts["organometallic"] == 1

    # The committed priors snapshot is the shipped table as it was before the re-key.
    before = require_bytes()  # the local-only snapshot; skips when absent
    after = validate_library()
    assert after.ok and after.findings == ()
    old = validate_library(before)
    # The entries the Pd panel added (OPR.0.7.0.46) are all organometallic; derived, not typed.
    shipped = MotifTable.load(
        str(resources.files("eta_tsopt.library") / "data" / "motif_priors.json")
    )
    added = len(shipped) - len(MotifTable.load(before))
    assert after.counts["organic"] == old.counts["organic"]
    assert after.counts["organometallic"] == old.counts["organometallic"] + added


_BAD_KEY = "nonsense"
_BAD_SMARTS = "[C:1]~["


@pytest.mark.parametrize(
    ("kind", "table", "rows", "gaps", "item"),
    [
        ("not_object", "motifs", [7], [], "entries[0]"),
        ("schema", "motifs", [_entry(iqr_val=-1.0)], [], CC),
        ("key", "motifs", [_entry(_BAD_KEY)], [], _BAD_KEY),
        ("kind_mismatch", "motifs", [_entry(primitive_kind="angle")], [], CC),
        ("bounds", "motifs", [_entry(min_bound=2.0)], [], CC),
        ("bounds", "motifs", [_entry(min_bound=2.2)], [], CC),
        ("provenance", "motifs", [_entry(provenance=[_mined(12), "{}"])], [], CC),
        ("uncited", "motifs", [_entry(provenance=[APPROVED], approved=True)], [], CC),
        ("uncited", "motifs", [_entry(provenance=[])], [], CC),
        ("approved_without_record", "motifs", [_entry(approved=True)], [], CC),
        ("record_without_approved", "motifs", [_entry(provenance=[_mined(12), APPROVED])], [], CC),
        ("smarts", "cores", [_core(core_smarts=_BAD_SMARTS)], [], "diels_alder_c6_4plus2_v1"),
        ("smarts", "cores", [_core(core_smarts="")], [], "diels_alder_c6_4plus2_v1"),
        (
            "atom_overlap",
            "cores",
            [
                _core(
                    core_coords=[[0, 0, 0], [0.1, 0, 0], [2, 0, 0], [4, 0, 0], [6, 0, 0], [8, 0, 0]]
                )
            ],
            [],
            "diels_alder_c6_4plus2_v1",
        ),
        (
            "approved_without_record",
            "cores",
            [_core(approved=True)],
            [],
            "diels_alder_c6_4plus2_v1",
        ),
        ("duplicate", "motifs", [_entry(), _entry()], [], CC),
        ("duplicate", "cores", [_core(), _core()], [], "diels_alder_c6_4plus2_v1"),
        ("gap_collision", "motifs", [_entry()], [{"key": CC, "kind": "bond", "reason": "t"}], CC),
        (
            "gap_collision",
            "cores",
            [_core()],
            [{"template_id": "diels_alder_c6_4plus2_v1", "reason": "t"}],
            "diels_alder_c6_4plus2_v1",
        ),
    ],
)
def test_validate_finding_kinds(
    tmp_path: Path, kind: str, table: str, rows: list[Any], gaps: list[Any], item: str
) -> None:
    """Each fault gives exactly its kind on its item, without a raise."""
    motifs = _motifs(tmp_path, rows, gaps) if table == "motifs" else _motifs(tmp_path, [])
    cores = _cores(tmp_path, rows, gaps) if table == "cores" else _cores(tmp_path, [])
    report = validate_library(motifs, cores)
    assert [(f.table, f.item, f.kind) for f in report.findings] == [(table, item, kind)]
    assert not report.ok
    assert report.lines()[0].startswith(f"VALIDATE finding {table} {item} {kind} ")


def test_validate_finding_kinds_synthetic_citation(tmp_path: Path) -> None:
    """A synthetic record cites only with ``allow_synthetic``."""
    record = json.dumps({"scheme": "synthetic", "note": "test"})
    motifs = _motifs(tmp_path, [_entry(provenance=[record])])
    cores = _cores(tmp_path, [])
    assert [f.kind for f in validate_library(motifs, cores).findings] == ["uncited"]
    assert validate_library(motifs, cores, allow_synthetic=True).ok


def test_validate_raises_list(tmp_path: Path) -> None:
    """Each file-level fault of the raise list raises; faults inside the lists do not."""
    path = tmp_path / "bad.json"
    for text in (
        "{",
        "[]",
        '{"schema": "other/1", "entries": [], "gaps": []}',
        '{"schema": "eta_tsopt.motif_priors/1", "gaps": []}',
        '{"schema": "eta_tsopt.motif_priors/1", "entries": {}, "gaps": []}',
        '{"schema": "eta_tsopt.motif_priors/1", "entries": []}',
        '{"schema": "eta_tsopt.motif_priors/1", "entries": [], "gaps": 1}',
        '{"schema": "eta_tsopt.motif_priors/1", "entries": [], "gaps": [], "comparisons": {}}',
    ):
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError):
            validate_library(path, _cores(tmp_path, []))
    motifs = _motifs(tmp_path, [])
    for text in (
        '{"schema": "eta_tsopt.motif_priors/1", "templates": [], "gaps": []}',
        '{"schema": "eta_tsopt.conserved_cores/1", "gaps": []}',
        '{"schema": "eta_tsopt.conserved_cores/1", "templates": []}',
    ):
        path = tmp_path / "bad_cores.json"
        path.write_text(text, encoding="utf-8")
        with pytest.raises(ValueError):
            validate_library(motifs, path)
    with pytest.raises(FileNotFoundError):
        validate_library(tmp_path / "absent.json")
    with pytest.raises(OSError):
        validate_library(motifs, tmp_path)
    # Faults inside the lists are findings, never exceptions.
    bad = _motifs(
        tmp_path,
        [None, _entry(), _entry(), _entry(provenance=["not json"]), _entry(provenance=[3]), {}],
        [None, {}],
    )
    report = validate_library(bad, _cores(tmp_path, [None, {}, _core(core_coords=1)], [None]))
    assert {"not_object", "duplicate", "provenance", "schema"} <= {f.kind for f in report.findings}


# --------------------------------------------------------------------------- inspect


def test_inspect_levels_and_misses(tmp_path: Path) -> None:
    """Level 1 seeds by default; a level-2 form is a miss unless asked for."""
    report = inspect_reaction_priors(R, P)
    forming = [r for r in report.priors if r.kind == "bond" and r.key == CC]
    assert len(forming) == 2
    assert all(r.level == 1 and r.seeding for r in forming)
    shipped_ids = [t.template_id for t in CoreTable.load_shipped().templates]
    assert [c.template_id for c in report.cores] == shipped_ids
    assert any(line.startswith("CORE diels_alder_c6_4plus2_v1 ") for line in report.lines())
    assert report.cores[0].eligible and report.cores[0].reason is None

    other_ring = CC.replace("ring6", "ring5")
    motifs = _motifs(tmp_path, [_entry(other_ring)])
    default = inspect_reaction_priors(R, P, motif_path=motifs)
    deep = inspect_reaction_priors(R, P, motif_path=motifs, max_level=2)
    hit = next(r for r in default.priors if r.key == CC)
    assert hit.level is None and not hit.seeding
    assert next(r for r in deep.priors if r.key == CC).level == 2
    assert not next(r for r in deep.priors if r.key == CC).seeding
    assert any(f" {CC} level=miss seeding=False " in line for line in default.lines())
    assert any(f" {CC} level=2 seeding=False " in line for line in deep.lines())
    values = (
        "median_val",
        "iqr_val",
        "min_bound",
        "max_bound",
        "sample_count",
        "slope",
        "shifted",
        "scheme",
        "theory",
    )
    assert all(getattr(hit, name) is None for name in values)


def test_inspect_arguments(tmp_path: Path) -> None:
    """A bad level, reaction energy or atom list is ``ValueError``."""
    with pytest.raises(ValueError, match="max_level"):
        inspect_reaction_priors(R, P, max_level=4)
    with pytest.raises(ValueError, match="finite"):
        inspect_reaction_priors(R, P, delta_e_rxn_eh=math.nan)
    short = tmp_path / "short.xyz"
    short.write_text("1\n\nH 0 0 0\n", encoding="utf-8")
    with pytest.raises(ValueError, match="element sequence"):
        inspect_reaction_priors(R, short)


def test_inspect_slope_insufficient(tmp_path: Path) -> None:
    """An insufficient slope prints as such; a numeric one shifts and clips."""
    entry = _entry(hammond_slope=0.0, provenance=[_mined(12, "insufficient")])
    report = inspect_reaction_priors(
        R, P, motif_path=_motifs(tmp_path, [entry]), delta_e_rxn_eh=-0.05
    )
    row = next(r for r in report.priors if r.key == CC)
    assert row.slope == "insufficient" and row.shifted == row.median_val == 2.0
    assert row.scheme == "mined" and row.theory == "testlevel"
    assert any("slope=insufficient" in line for line in report.lines())

    sloped = _motifs(tmp_path, [_entry(hammond_slope=-20.0)])
    shifted = inspect_reaction_priors(R, P, motif_path=sloped, delta_e_rxn_eh=-0.05)
    assert next(r for r in shifted.priors if r.key == CC).shifted == 2.5  # clipped
    plain = inspect_reaction_priors(R, P, motif_path=sloped)
    assert next(r for r in plain.priors if r.key == CC).shifted is None


def test_inspect_writes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither tool opens a file for writing."""
    real_open, real_path_open = io.open, Path.open

    def _mode(mode: str) -> None:
        if set(mode) & set("wax+"):
            raise AssertionError(f"a write was attempted (mode {mode!r})")

    def _open(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        _mode(mode)
        return real_open(file, mode, *args, **kwargs)

    def _path_open(self: Path, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        _mode(mode)
        return real_path_open(self, mode, *args, **kwargs)

    def _refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("a write was attempted")

    monkeypatch.setattr(builtins, "open", _open)
    monkeypatch.setattr(io, "open", _open)
    monkeypatch.setattr(Path, "open", _path_open)
    monkeypatch.setattr(Path, "write_text", _refuse)
    monkeypatch.setattr(Path, "write_bytes", _refuse)
    assert inspect_reaction_priors(R, P, delta_e_rxn_eh=-0.05).priors
    assert validate_library().ok


# --------------------------------------------------------------------------- sign-off
# Every call below writes at most a tmp_path copy.

ROW, SHA = "qitem-20261208000000-0123abcd", "1" * 40
SYNTHETIC = json.dumps({"scheme": "synthetic", "note": "test"}, sort_keys=True)


def _canonical(path: Path, document: dict[str, Any]) -> Path:
    path.write_text(json.dumps(document, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return path


def _motif_table(path: Path, *entries: dict[str, Any]) -> Path:
    document = {"schema": "eta_tsopt.motif_priors/1", "entries": list(entries), "gaps": []}
    return _canonical(path, document)


def _core_table(path: Path, *templates: dict[str, Any]) -> Path:
    document = {"schema": "eta_tsopt.conserved_cores/1", "templates": list(templates), "gaps": []}
    return _canonical(path, document)


def test_signoff_refusals(tmp_path: Path) -> None:
    """Each refusal reason; the table's bytes are unchanged after each."""
    key = "C_sp2_cn3--forming:ring6--C_sp2_cn3"
    good, base = {"row": ROW, "commit": SHA}, _core()
    cases: list[tuple[dict[str, Any], str, dict[str, str], str]] = [
        (_entry(), "no_such_key", good, "missing_key"),
        (_entry(approved=True, provenance=[_mined(12), APPROVED]), key, good, "already_approved"),
        (_entry(provenance=[SYNTHETIC]), key, good, "synthetic"),
        (_entry(provenance=[APPROVED]), key, good, "uncited"),
        (_entry(), key, {**good, "row": "qitem-test"}, "bad_row"),
        (_entry(), key, {**good, "row": ROW + "\n"}, "bad_row"),
        (_entry(), key, {**good, "commit": "A" * 40}, "bad_commit"),
        (_entry(), key, {**good, "reviewer": "TJ"}, "bad_reviewer"),
    ]
    for entry, name, arguments, reason in cases:
        path = _motif_table(tmp_path / "motifs.json", entry)
        before = path.read_bytes()
        outcome = approve_motif(path, name, **arguments)  # type: ignore[arg-type]
        assert outcome.status == f"refused:{reason}", reason
        assert path.read_bytes() == before, reason

    tid = base["template_id"]
    core_cases = [
        (base, "no_such_v1", "missing_key"),
        (_core(approved=True, provenance=[*base["provenance"], APPROVED]), tid, "already_approved"),
        (_core(provenance=[SYNTHETIC]), tid, "synthetic"),
        (_core(provenance=[APPROVED]), tid, "uncited"),
    ]
    for template, name, reason in core_cases:
        path = _core_table(tmp_path / "cores.json", template)
        before = path.read_bytes()
        assert approve_template(path, name, **good).status == f"refused:{reason}", reason
        assert path.read_bytes() == before, reason


def test_signoff_reviewer_mapping(tmp_path: Path) -> None:
    """The default reviewer writes ``by`` TJ; others are refused; row and commit are required."""
    assert dict(REVIEWERS) == {"tjmustard": "TJ"}
    path = _motif_table(tmp_path / "motifs.json", _entry())
    before = path.read_bytes()
    refused = approve_motif(path, CC, reviewer="someone", row=ROW, commit=SHA)
    assert refused.status == "refused:bad_reviewer"
    untyped: Any
    for untyped in (approve_motif, approve_template):
        with pytest.raises(TypeError):
            untyped(path, CC, row=ROW)
        with pytest.raises(TypeError):
            untyped(path, CC, commit=SHA)
    assert path.read_bytes() == before

    outcome = approve_motif(path, CC, row=ROW, commit=SHA)
    assert (outcome.status, outcome.key) == ("approved", CC)
    entry = MotifTable.load(path, allow_synthetic=True).entries[0]
    assert entry.approved
    assert entry.records()[-1] == {"scheme": "approved", "by": "TJ", "commit": SHA, "row": ROW}


def test_signoff_package_path_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A symlink or hard link to a package table raises before anything is read or written."""
    package = Path(eta_tsopt.__file__).parent / "library" / "data" / "motif_priors.json"
    before = (package.read_bytes(), package.stat().st_mtime_ns)
    symlink = tmp_path / "soft.json"
    symlink.symlink_to(package)
    for tool in (approve_motif, approve_template):
        # A bad row: were the path rule broken, this still could not write the real file.
        with pytest.raises(ValueError, match="package table"):
            tool(symlink, CC, row="unwritable", commit=SHA)
    assert (package.read_bytes(), package.stat().st_mtime_ns) == before

    # Hard links cannot cross filesystems, and tmp_path may be on another one than the package:
    # both link kinds again, with valid arguments, against a stand-in package in tmp_path.
    data = tmp_path / "pkg" / "library" / "data"
    data.mkdir(parents=True)
    stand_in = _motif_table(data / "motif_priors.json", _entry())
    monkeypatch.setattr(eta_tsopt, "__file__", str(tmp_path / "pkg" / "__init__.py"))
    soft, hard = tmp_path / "soft2.json", tmp_path / "hard.json"
    soft.symlink_to(stand_in)
    os.link(stand_in, hard)
    original = (stand_in.read_bytes(), stand_in.stat().st_mtime_ns)
    for path in (stand_in, soft, hard):
        with pytest.raises(ValueError, match="package table"):
            approve_motif(path, CC, row=ROW, commit=SHA)
    assert (stand_in.read_bytes(), stand_in.stat().st_mtime_ns) == original


def test_signoff_checkout_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A checkout's package table needs the checkout mode; outside a work tree it stays refused."""
    for root, is_repository in ((tmp_path / "repo", True), (tmp_path / "plain", False)):
        data = root / "src" / "eta_tsopt" / "library" / "data"
        data.mkdir(parents=True)
        table = data / "motif_priors.json"
        table.write_bytes(json.dumps(_shipped("motif_priors.json"), indent=1).encode())
        if is_repository:
            subprocess.run(["git", "init", "-q", str(root)], check=True)
        monkeypatch.setattr(eta_tsopt, "__file__", str(root / "src" / "eta_tsopt" / "__init__.py"))
        monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
        key = _shipped("motif_priors.json")["entries"][0]["motif_key"]
        before = table.read_bytes()
        with pytest.raises(ValueError, match="package table"):
            approve_motif(table, key, row=ROW, commit=SHA)
        assert table.read_bytes() == before
        if is_repository:
            outcome = approve_motif(table, key, row=ROW, commit=SHA, in_checkout=True)
            assert outcome.status == "approved"
            assert table.read_bytes() != before
        else:
            with pytest.raises(ValueError, match="package table"):
                approve_motif(table, key, row=ROW, commit=SHA, in_checkout=True)
            assert table.read_bytes() == before


@pytest.mark.parametrize(
    ("name", "rows_key", "id_key"),
    [
        ("motif_priors.json", "entries", "motif_key"),
        ("conserved_cores.json", "templates", "template_id"),
    ],
)
def test_signoff_bytes_untouched(tmp_path: Path, name: str, rows_key: str, id_key: str) -> None:
    """Only the signed entry's ``approved`` and ``provenance`` change, byte for byte."""
    path = tmp_path / name
    original = (resources.files("eta_tsopt.library") / "data" / name).read_bytes()
    path.write_bytes(original)
    document = json.loads(original)
    picked = document[rows_key][len(document[rows_key]) // 2]
    tool = approve_motif if rows_key == "entries" else approve_template
    assert tool(path, picked[id_key], row=ROW, commit=SHA).status == "approved"

    record = {"scheme": "approved", "by": "TJ", "commit": SHA, "row": ROW}
    picked["approved"] = True
    picked["provenance"].append(json.dumps(record, sort_keys=True))
    expected = json.dumps(document, sort_keys=True, indent=1) + "\n"
    assert path.read_bytes() == expected.encode("utf-8")
    loader = MotifTable if rows_key == "entries" else CoreTable
    assert loader.load(path).to_json() == expected


# --------------------------------------------------------------------------- comparisons


def _computed(key: str = CC, n: int = 3, iqr: float = 0.1) -> dict[str, Any]:
    """A ``computed`` entry (made-up numbers) with ``n`` observations."""
    record = {
        "scheme": "computed",
        "theory": "GFN2-xTB",
        "calculator": "xtb",
        "xtb_version": "xtb 6.8.0",
        "eta_tsopt_version": "0.7.0",
        "deriver": "tools/derive_panel_priors.py",
        "charge": 0,
        "multiplicity": 1,
        "n": n,
        "stats_rule": "eta_tsopt.library.miner._statistics",
        "bounds_rule": "rule:min-iqr,max+iqr",
        "slope": "insufficient",
        "snapshot": "c" * 64,
        "observations": [
            {
                "run_dir": f"runs/r{i}",
                "ts_sha256": "a" * 64,
                "result_sha256": "b" * 64,
                "atoms": [0, 1],
                "kind": "bond",
            }
            for i in range(n)
        ],
    }
    bounds = {} if iqr == 0.0 else {"min_bound": 1.5, "max_bound": 2.5}
    return _entry(
        key,
        n=n,
        iqr_val=iqr,
        **{"min_bound": None, "max_bound": None, **bounds},
        provenance=[json.dumps(record, sort_keys=True)],
    )


def _comparison(key: str = CC, value: float = 2.4) -> dict[str, Any]:
    return _entry(
        key,
        n=1,
        median_val=value,
        iqr_val=0.0,
        min_bound=None,
        max_bound=None,
        provenance=[_lit(value)],
    )


def test_validate_comparison_findings(tmp_path: Path) -> None:
    """A bad comparison is a ``comparison`` finding; a computed entry with IQR 0, ``degenerate``."""
    cores = _cores(tmp_path, [])
    gap = {"key": "Cl_term_cn1--forming:ring3--Pd_sd_cn2", "kind": "bond", "reason": "test"}
    good = _motifs(tmp_path, [_computed()], [], comparisons=[_comparison()])
    assert validate_library(good, cores).ok
    cases: list[tuple[list[Any], list[Any], str]] = [
        ([_comparison("N_sp2_cn3--forming:ring6--N_sp2_cn3")], [], "no entry on this key"),
        ([_comparison(gap["key"])], [gap], "on a gap key"),
        (["x"], [], "not an object"),
        ([{**_comparison(), "median_val": "x"}], [], "median_val"),
    ]
    for comparisons, gaps, detail in cases:
        motifs = _motifs(
            tmp_path, [_computed(), _entry(gap["key"], n=12)], gaps, comparisons=comparisons
        )
        report = validate_library(motifs, cores)
        found = [f for f in report.findings if f.kind == "comparison"]
        assert found and detail in found[0].detail, (detail, report.lines())
        assert report.counts["organometallic"] == 0 or "organometallic" in report.counts
    flat = _motifs(tmp_path, [_computed(iqr=0.0)])
    report = validate_library(flat, cores)
    assert [f.kind for f in report.findings] == ["degenerate"]
    # a comparison is never counted: the same table with and without one counts alike
    one = _motifs(tmp_path, [_computed(f"{CC}@Pd")], comparisons=[_comparison(f"{CC}@Pd")])
    none = _motifs(tmp_path, [_computed(f"{CC}@Pd")])
    assert validate_library(one, cores).counts == validate_library(none, cores).counts


def test_inspect_compare_lines(tmp_path: Path) -> None:
    """Each comparison on a primitive's key is a ``COMPARE`` line; seeding is unchanged."""
    motifs = _motifs(
        tmp_path, [_entry(CC)], comparisons=[_comparison(CC, 2.4), _comparison(CC, 2.6)]
    )
    (tmp_path / "plain").mkdir()
    plain = _motifs(tmp_path / "plain", [_entry(CC)])
    report = inspect_reaction_priors(R, P, motif_path=motifs)
    lines = report.lines()
    compare = [line for line in lines if line.startswith("COMPARE ")]
    assert len(compare) == 4, "two comparisons under each of the two forming bonds"
    assert f"COMPARE {CC} scheme=lit theory=testlevel median=2.400000 n=1" in compare
    assert f"COMPARE {CC} scheme=lit theory=testlevel median=2.600000 n=1" in compare
    first = next(i for i, line in enumerate(lines) if f" {CC} level=1 " in line)
    assert lines[first + 1].startswith("COMPARE ")
    seeding = [line for line in lines if line.startswith("PRIOR") and f" {CC} " in line]
    baseline = inspect_reaction_priors(R, P, motif_path=plain).lines()
    assert seeding == [line for line in baseline if line.startswith("PRIOR") and f" {CC} " in line]
    assert not any(line.startswith("COMPARE") for line in baseline)


def test_approve_keeps_comparisons(tmp_path: Path) -> None:
    """Approving a key leaves the table's comparisons byte-identical (``approve_motif``)."""
    entry, comparison = (
        MotifEntry.model_validate(_entry()),
        MotifEntry.model_validate(_comparison()),
    )
    path = tmp_path / "motifs.json"
    MotifTable([entry], comparisons=[comparison], allow_synthetic=True).dump(path)
    before = json.loads(path.read_text(encoding="utf-8"))["comparisons"]
    assert before
    outcome = approve_motif(path, CC, row=ROW, commit=SHA)
    assert outcome.status == "approved"
    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["comparisons"] == before
    assert json.dumps(after["comparisons"], sort_keys=True) == json.dumps(before, sort_keys=True)
    loaded = MotifTable.load(path, allow_synthetic=True)
    assert loaded.comparisons == (comparison,) and loaded.entries[0].approved
