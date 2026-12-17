"""The ``computed`` prior scheme, ``comparisons`` and the panel deriver (OPR.0.7.0.11).

Every run directory here is synthetic: it is built under ``tmp_path`` from the committed
Diels-Alder files, with the transition state shifted a little per run so the statistics have a
spread. No calculator runs, nothing reads the network or the real home directory.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import statistics
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import CoreTable, MotifTable, drop_nc, parse_provenance
from eta_tsopt.library.schema import MIN_SHIPPED_COMPUTED_SAMPLES, MotifEntry
from eta_tsopt.library.snapshots import ENV, snapshot_file
from eta_tsopt.library.sources import Ledger, SourceRow, source_record
from eta_tsopt.library.tools import commercial_report, measure_bonds, validate_library

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")


@pytest.fixture(autouse=True)
def _local_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The synthetic snapshot sits in a tmp local-only root beside the synthetic repository."""
    monkeypatch.setenv(ENV, str(tmp_path / "repo" / "heldout"))


COMPUTED_BY = "0.6.0"  # the eta_tsopt_version the v0.7.0 Pd runs recorded; never __version__
REAL_LOCAL_ROOT = os.environ.get(ENV)
REPO = Path(__file__).resolve().parents[2]
DA = REPO / "tests" / "data" / "diels_alder"
DA_TS = REPO / "research" / "cores" / "v0.6.0" / "diels_alder_c6_4plus2_v1" / "ts.xyz"
BOND = "C_sp2_cn3--forming:ring6--C_sp2_cn3"
DIHEDRAL = "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"
BOND_ATOMS = [[0, 5], [3, 4]]
SNAPSHOT = hashlib.sha256(b"snapshot").hexdigest()
NC_DOI = "10.9999/nc-test"


def _load_tool(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


derive_panel_priors = _load_tool("derive_panel_priors")
merge_priors = _load_tool("merge_priors")
check_priors = _load_tool("check_priors")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _shifted_ts(shift: int) -> str:
    """The Diels-Alder TS with every atom moved a little, more with ``shift``."""
    lines = DA_TS.read_text(encoding="utf-8").splitlines()
    out = lines[:2]
    for index, line in enumerate(lines[2 : 2 + int(lines[0])]):
        symbol, x, y, z = line.split()[:4]
        move = 0.011 * shift * ((index * 7) % 5 - 2)
        out.append(f"{symbol} {float(x) + move:.8f} {float(y) - 0.7 * move:.8f} {float(z):.8f}")
    return "\n".join(out) + "\n"


SN2 = REPO / "tests" / "data" / "sn2_cl_ch3cl"
SN2_TS = REPO / "research" / "priors" / "own" / "sn2_cl_ch3cl" / "ts.xyz"


def build_panel(
    root: Path, runs: dict[str, dict[str, Any]], *, xtb: str = "xtb 6.8.0", sn2: bool = False
) -> dict[str, Path]:
    """Build run directories under ``root/runs``; ``runs`` maps a name to its settings.

    A setting holds ``shift`` (how far the TS moves), ``verdict`` (a ``verdict.json`` object, or
    ``None`` for none) and optionally ``xtb``.
    """
    fixture = root / "fx"
    fixture.mkdir(parents=True, exist_ok=True)
    reactant, product = (
        (SN2 / "reactant.xyz", SN2 / "product.xyz")
        if sn2
        else (
            DA / "reactant.xyz",
            DA / "product_nearest.xyz",
        )
    )
    for name in ("r_run", "r_key"):
        shutil.copy(reactant, fixture / f"{name}.xyz")
    for name in ("p_run", "p_key"):
        shutil.copy(product, fixture / f"{name}.xyz")
    snapshot = snapshot_file(SNAPSHOT, root / "heldout")
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    if not snapshot.exists():
        MotifTable([], ()).dump(snapshot)
    made: dict[str, Path] = {}
    for name, setting in runs.items():
        run = root / "runs" / name
        (run / "route").mkdir(parents=True)
        (run / "band").mkdir()
        shutil.copy(reactant, run / "band" / "r_relaxed.xyz")
        shutil.copy(product, run / "band" / "p_relaxed.xyz")
        if sn2:
            shutil.copy(SN2_TS, run / "route" / "ts.xyz")
        else:
            (run / "route" / "ts.xyz").write_text(_shifted_ts(setting.get("shift", 0)), "utf-8")
        (run / "route" / "result.json").write_text(json.dumps({"run": name}), "utf-8")
        route = [
            "python",
            "-m",
            "eta_tsopt",
            "route",
            "--reactant",
            f"runs/{name}/band/r_relaxed.xyz",
            "--product",
            f"runs/{name}/band/p_relaxed.xyz",
            "--out",
            f"runs/{name}/route",
        ]
        run_json = {
            "rxn": "da",
            "fixture": {
                "metadata": "fx/fixture.json",
                "reactant": "fx/r_run.xyz",
                "product": "fx/p_run.xyz",
            },
            "charge": 0,
            "multiplicity": 1,
            "snapshot": f"research/priors/snapshots/{SNAPSHOT}.json",
            "route_command": route,
            "eta_tsopt_version": "0.7.0",
            "xtb_version": setting.get("xtb", xtb),
        }
        (run / "run.json").write_text(json.dumps(run_json), "utf-8")
        verdict = setting.get("verdict", {"verdict": "PASS", "reason": "ok"})
        if verdict is not None:
            (run / "verdict.json").write_text(json.dumps(verdict), "utf-8")
        made[name] = run
    return made


def panel(n: int) -> dict[str, dict[str, Any]]:
    """``n`` passing runs with different shifts."""
    return {f"r{i}": {"shift": i} for i in range(1, n + 1)}


def derive(root: Path, out: Path, pattern: str = "runs/*/run.json") -> int:
    """Run the deriver on a synthetic root."""
    return int(
        derive_panel_priors.main(
            ["--runs", str(root / pattern), "--out", str(out), "--root", str(root)]
        )
    )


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


def lit_entry(key: str, value: float = 2.0, extra: tuple[str, ...] = ()) -> MotifEntry:
    """A literature entry (n=1) on ``key``."""
    return MotifEntry.model_validate(
        {
            "motif_key": key,
            "primitive_kind": "dihedral" if key.count("--") == 3 else "bond",
            "median_val": value,
            "iqr_val": 0.0,
            "sample_count": 1,
            "provenance": [_lit(value), *extra],
        }
    )


def computed_entry(key: str = BOND, n: int = 3, median: float = 2.1, **over: Any) -> MotifEntry:
    """A ``computed`` entry with ``n`` made-up observations."""
    kind = "dihedral" if key.count("--") == 3 else "bond"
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
        "snapshot": SNAPSHOT,
        "observations": [
            {
                "run_dir": f"runs/r{i}",
                "ts_sha256": "a" * 64,
                "result_sha256": "b" * 64,
                "atoms": [1, 0, 5, 4] if kind == "dihedral" else [0, 5],
                "kind": kind,
            }
            for i in range(n)
        ],
    }
    fields: dict[str, Any] = {
        "motif_key": key,
        "primitive_kind": kind,
        "median_val": median,
        "iqr_val": 0.1,
        "min_bound": median - 0.2,
        "max_bound": median + 0.2,
        "sample_count": n,
        "provenance": [json.dumps(record, sort_keys=True)],
    }
    fields.update(over)
    return MotifEntry.model_validate(fields)


def _write(path: Path, table: MotifTable) -> Path:
    table.dump(path)
    return path


def _ledger(path: Path, *rows: SourceRow) -> Path:
    path.write_text(Ledger(rows).to_json(), "utf-8")
    return path


def _row(doi: str, *, nc: bool = False, licence: str = "MIT") -> SourceRow:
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
            "taken": 0,
            "total": None,
            "total_note": "a test source",
        }
    )


def merge(tmp_path: Path, table: MotifTable, cand: Path, root: Path, *rows: SourceRow) -> int:
    """Run ``merge_priors --computed`` and return its exit code; the output is ``tmp_path/out``."""
    return int(
        merge_priors.main(
            [
                "--table",
                str(_write(tmp_path / "table.json", table)),
                "--computed",
                str(cand),
                "--out",
                str(tmp_path / "out.json"),
                "--sources",
                str(_ledger(tmp_path / "ledger.json", *rows)),
                "--root",
                str(root),
            ]
        )
    )


def candidates(tmp_path: Path, n: int = 3) -> tuple[Path, Path]:
    """Derive a candidate file from ``n`` runs; return it and the root."""
    root = tmp_path / "repo"
    build_panel(root, panel(n))
    out = tmp_path / "cand.json"
    assert derive(root, out) == 0
    return out, root


# --------------------------------------------------------------------------- derive and check


def test_computed_rederive(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A derived table re-derives from its runs; each way a run can drift is its own failure."""
    cand, root = candidates(tmp_path)
    table = MotifTable.load(cand)
    assert [e.motif_key for e in table.entries] == sorted([BOND, DIHEDRAL])
    bond = table.get(BOND)
    assert bond is not None and bond.sample_count == 6 and not bond.approved
    values = [
        v
        for i in (1, 2, 3)
        for v in measure_bonds(root / "runs" / f"r{i}" / "route" / "ts.xyz", BOND_ATOMS)
    ]
    assert bond.median_val == round(statistics.median(values), 6)
    assert bond.hammond_slope == 0.0 and bond.empirical_k_eff is None
    (rec,) = bond.records()
    assert rec["slope"] == "insufficient" and rec["n"] == 6 and rec["snapshot"] == SNAPSHOT
    assert rec["charge"] == 0 and rec["multiplicity"] == 1
    capsys.readouterr()
    args = ["--table", str(cand), "--sources", str(tmp_path), "--root", str(root)]
    assert check_priors.main(args) == 0
    assert capsys.readouterr().out.count("check=pass") == 2

    def broken(change: Any) -> str:
        shutil.copytree(root, tmp_path / "bad", dirs_exist_ok=False)
        change(tmp_path / "bad")
        code = check_priors.main(
            ["--table", str(cand), "--sources", str(tmp_path), "--root", str(tmp_path / "bad")]
        )
        shutil.rmtree(tmp_path / "bad")
        out = capsys.readouterr().out
        assert code == 1
        return out

    def edit_ts(bad: Path) -> None:
        (bad / "runs" / "r2" / "route" / "ts.xyz").write_text(_shifted_ts(9), "utf-8")

    def edit_result(bad: Path) -> None:
        (bad / "runs" / "r2" / "route" / "result.json").write_text("{}", "utf-8")

    def fail_verdict(bad: Path) -> None:
        (bad / "runs" / "r2" / "verdict.json").write_text('{"verdict": "FAIL"}', "utf-8")

    def drop_run(bad: Path) -> None:
        shutil.rmtree(bad / "runs" / "r2")

    assert "FAIL:ts_sha" in broken(edit_ts)
    assert "FAIL:result_sha" in broken(edit_result)
    assert "FAIL:not_verified" in broken(fail_verdict)
    assert "FAIL:missing_run" in broken(drop_run)

    moved = json.loads(cand.read_text("utf-8"))
    for item in moved["entries"]:
        if item["motif_key"] == BOND:
            item["median_val"] = round(item["median_val"] + 0.01, 6)
            item["min_bound"], item["max_bound"] = item["median_val"] - 1, item["median_val"] + 1
    (tmp_path / "moved.json").write_text(json.dumps(moved), "utf-8")
    assert (
        check_priors.main(
            [
                "--table",
                str(tmp_path / "moved.json"),
                "--sources",
                str(tmp_path),
                "--root",
                str(root),
            ]
        )
        == 1
    )
    assert "FAIL:values" in capsys.readouterr().out


def test_computed_floor_and_gaps(tmp_path: Path) -> None:
    """Two samples are ``below_floor``, an IQR of 0 ``degenerate_panel``; shipping needs 3."""
    assert MIN_SHIPPED_COMPUTED_SAMPLES == 3
    root = tmp_path / "repo"
    build_panel(root, {"r1": {"shift": 1}})
    out = tmp_path / "few.json"
    assert derive(root, out) == 0
    few = MotifTable.load(out)
    assert few.entries == ()
    assert {g["reason"] for g in few.gaps} == {"below_floor: n=2"}
    assert {g["key"] for g in few.gaps} == {BOND, DIHEDRAL}

    # three identical runs of a one-bond-each reaction: n = 3 for each key and no spread
    same = tmp_path / "same"
    build_panel(same, {f"r{i}": {} for i in (1, 2, 3)}, sn2=True)
    out = tmp_path / "same.json"
    assert derive(same, out) == 0
    flat = MotifTable.load(out)
    assert flat.entries == ()
    assert flat.gaps and {g["reason"] for g in flat.gaps} == {"degenerate_panel: n=3 iqr=0"}

    with pytest.raises(ValueError, match="MIN_SHIPPED_COMPUTED_SAMPLES"):
        MotifTable([computed_entry(n=2)])
    assert len(MotifTable([computed_entry(n=2)], allow_synthetic=True)) == 1
    with pytest.raises(ValueError, match="sample_count"):
        MotifTable([computed_entry(n=3, sample_count=4)])
    bad = json.loads(computed_entry().provenance[0])
    bad["observations"] = bad["observations"][:2]
    with pytest.raises(ValueError, match="observations"):
        parse_provenance(json.dumps(bad))
    for field, value in (("charge", 0.5), ("multiplicity", 0), ("deriver", "other.py")):
        bad = json.loads(computed_entry().provenance[0])
        bad[field] = value
        with pytest.raises(ValueError, match=field):
            parse_provenance(json.dumps(bad))
    for atoms in ([0, 5, 1], [0, -1]):
        bad = json.loads(computed_entry().provenance[0])
        bad["observations"][0]["atoms"] = atoms
        with pytest.raises(ValueError, match="atoms"):
            parse_provenance(json.dumps(bad))


def test_derive_skips_failed_runs(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Only a ``PASS`` run counts; the rest print ``SKIP`` with the reason."""
    root = tmp_path / "repo"
    runs = panel(3)
    runs["bad"] = {"shift": 4, "verdict": {"verdict": "FAIL", "reason": "irc_not_verified"}}
    runs["none"] = {"shift": 5, "verdict": None}
    build_panel(root, runs)
    out = tmp_path / "cand.json"
    assert derive(root, out) == 0
    text = capsys.readouterr().out
    assert "SKIP runs/bad reason=irc_not_verified" in text
    assert "SKIP runs/none reason=no_verdict" in text
    assert "DERIVE runs=3 skipped=2" in text
    entry = MotifTable.load(out).get(BOND)
    assert entry is not None and entry.sample_count == 6
    assert all("runs/bad" not in o["run_dir"] for o in entry.records()[0]["observations"])  # type: ignore[attr-defined]
    first = out.read_bytes()
    assert derive(root, out) == 0
    assert out.read_bytes() == first, "the output is byte-deterministic"
    assert "/home/" not in first.decode("utf-8")


def test_derive_refusals(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Runs that disagree on a recorded field, or a home path in the output, are refused."""
    root = tmp_path / "repo"
    build_panel(root, {"r1": {"shift": 1}, "r2": {"shift": 2, "xtb": "xtb 6.9.0"}})
    out = tmp_path / "cand.json"
    assert derive(root, out) == 1
    assert "xtb_version differs across runs" in capsys.readouterr().out
    assert not out.exists()
    home = tmp_path / "home_run"
    build_panel(home, {f"r{i}": {"shift": i, "xtb": "xtb at /" + "home/x"} for i in (1, 2, 3)})
    assert derive(home, out) == 1
    assert "REFUSED" in capsys.readouterr().out and not out.exists()
    assert derive_panel_priors.main(["--runs", "x"]) == 2


# --------------------------------------------------------------------------- comparisons


def test_comparisons_round_trip(tmp_path: Path) -> None:
    """Load, ``to_json``, load is equal; a table without comparisons is byte-identical."""
    entry, lit = computed_entry(), lit_entry(BOND)
    table = MotifTable([entry], comparisons=[lit])
    assert table.comparisons == (lit,)
    path = _write(tmp_path / "t.json", table)
    again = MotifTable.load(path)
    assert again == table and again.comparisons == (lit,)
    assert again.to_json() == table.to_json()
    assert json.loads(path.read_text("utf-8")).keys() == {
        "schema",
        "entries",
        "gaps",
        "comparisons",
    }
    plain = MotifTable([entry])
    assert "comparisons" not in json.loads(plain.to_json())
    assert plain != table
    shipped = REPO / "src" / "eta_tsopt" / "library" / "data" / "motif_priors.json"
    assert MotifTable.load(shipped).to_json() == shipped.read_text("utf-8")
    # slice 12 moved the Pd lit values out of ``entries`` into ``comparisons`` (F28); derived
    loaded = MotifTable.load(shipped)
    keys = {e.motif_key for e in loaded.entries}
    assert loaded.comparisons and {c.motif_key for c in loaded.comparisons} <= keys
    gap = {"key": DIHEDRAL, "kind": "dihedral", "reason": "x"}
    with pytest.raises(ValueError, match="no entry"):
        MotifTable([entry], comparisons=[lit_entry(DIHEDRAL)])
    with pytest.raises(ValueError, match="gap key"):
        MotifTable([entry, computed_entry(DIHEDRAL)], [gap], comparisons=[lit_entry(DIHEDRAL)])
    obj = json.loads(path.read_text("utf-8"))
    obj["comparisons"] = {}
    path.write_text(json.dumps(obj), "utf-8")
    with pytest.raises(ValueError, match="comparisons"):
        MotifTable.load(path)
    obj["comparisons"] = []
    obj["extra"] = 1
    path.write_text(json.dumps(obj), "utf-8")
    with pytest.raises(ValueError, match="needs"):
        MotifTable.load(path)


def test_comparisons_never_seeded() -> None:
    """``lookup`` returns the entry, never a comparison, at every level."""
    entry = computed_entry(median=2.1)
    table = MotifTable([entry], comparisons=[lit_entry(BOND, 3.3)])
    for level in (1, 2, 3):
        hit = table.lookup(BOND, max_level=level)
        assert hit.entry == entry and hit.entry.median_val == 2.1
    assert table.lookup(BOND, require_approved=True).entry is None
    assert len(table) == 1, "a comparison is never counted"


# --------------------------------------------------------------------------- merge


def test_merge_never_averages(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A value from two sources, or a lit entry with no precedence rule, is refused."""
    cand, root = candidates(tmp_path)
    capsys.readouterr()
    # a candidate that cites lit as well as computed would be one value from two sources
    both = computed_entry()
    both = MotifEntry.model_validate(
        {
            **both.model_dump(),
            "provenance": [*both.provenance, _lit(2.1)],
            "iqr_val": 0.0,
            "sample_count": 3,
            "min_bound": None,
            "max_bound": None,
        }
    )
    obj = json.loads(cand.read_text("utf-8"))
    obj["entries"][0] = json.loads(json.dumps(both.model_dump(mode="json")))
    (tmp_path / "mixed.json").write_text(json.dumps(obj), "utf-8")
    assert merge(tmp_path, MotifTable([]), tmp_path / "mixed.json", root) == 1
    assert "REFUSED input=" in capsys.readouterr().out, "one value cannot cite lit and computed"
    assert not (tmp_path / "out.json").exists()
    # a lit entry on a key with no metal context has no precedence rule: refused, never pooled
    assert merge(tmp_path, MotifTable([lit_entry(BOND)]), cand, root) == 1
    text = capsys.readouterr().out
    assert f"REFUSED key={BOND} averaged" in text
    assert "refused=1" in text and not (tmp_path / "out.json").exists()
    # so is a second computed value on a key
    assert merge(tmp_path, MotifTable([computed_entry()]), cand, root) == 1
    assert f"REFUSED key={BOND} averaged" in capsys.readouterr().out


def test_merge_precedence(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """F28: computed seeds a metal key, lit moves to comparisons; mined and gap keys refuse."""
    cand, root = candidates(tmp_path)
    obj = json.loads(cand.read_text("utf-8"))
    metal = f"{BOND}@Pd"
    for item in obj["entries"]:
        if item["motif_key"] == BOND:
            item["motif_key"] = metal
    cand_metal = tmp_path / "cand_metal.json"
    cand_metal.write_text(json.dumps(obj), "utf-8")
    lit = lit_entry(metal)
    kept = lit_entry(f"{BOND.replace('C_sp2', 'N_sp2')}", 1.5)
    capsys.readouterr()
    assert merge(tmp_path, MotifTable([lit, kept], comparisons=[kept]), cand_metal, root) == 0
    text = capsys.readouterr().out
    assert f"MOVED key={metal} lit->comparisons" in text
    assert f"ADDED key={DIHEDRAL} n=6" in text
    assert "MERGE added=1 moved=1 gaps=0 refused=0" in text
    merged = MotifTable.load(tmp_path / "out.json")
    seeding = merged.lookup(metal, max_level=1)
    candidate = MotifTable.load(cand_metal).get(metal)
    assert candidate is not None and seeding.entry is not None
    assert seeding.entry.median_val == candidate.median_val
    assert {r["scheme"] for r in seeding.entry.records()} == {"computed"}
    assert [c for c in merged.comparisons if c.motif_key == metal] == [lit]
    assert kept in merged.comparisons, "comparisons already in --table are kept"
    assert (tmp_path / "out.json").read_text("utf-8") == merged.to_json()
    # a mined key and a gap key are refused, and nothing is written
    (tmp_path / "out.json").unlink()
    mined = MotifEntry.model_validate(
        {
            "motif_key": DIHEDRAL,
            "primitive_kind": "dihedral",
            "median_val": 0.5,
            "iqr_val": 0.1,
            "min_bound": 0.2,
            "max_bound": 0.9,
            "sample_count": 10,
            "provenance": [
                json.dumps(
                    {
                        "scheme": "mined",
                        "dataset_doi": "10.0000/t",
                        "paper_doi": "10.0000/t",
                        "licence": "CC0-1.0",
                        "sha256": "0" * 64,
                        "miner": "test",
                        "command": ["test"],
                        "n": 10,
                        "ts_kind": "test",
                        "theory": "t",
                        "bounds": "t",
                        "slope": "insufficient",
                    },
                    sort_keys=True,
                )
            ],
        }
    )
    assert merge(tmp_path, MotifTable([mined]), cand, root) == 1
    assert f"REFUSED key={DIHEDRAL} on=mined" in capsys.readouterr().out
    gap = {"key": DIHEDRAL, "kind": "dihedral", "reason": "test"}
    assert merge(tmp_path, MotifTable([], [gap]), cand, root) == 1
    assert f"REFUSED key={DIHEDRAL} on=gap" in capsys.readouterr().out
    assert not (tmp_path / "out.json").exists()
    # no lit entry: the computed entries are added
    assert merge(tmp_path, MotifTable([]), cand, root) == 0
    assert "MERGE added=2 moved=0 gaps=0 refused=0" in capsys.readouterr().out


def test_merge_requires_one_source(tmp_path: Path) -> None:
    """Exactly one of ``--mined`` and ``--computed``."""
    for extra in ([], ["--mined", "a", "--computed", "b"]):
        with pytest.raises(SystemExit) as stop:
            merge_priors.main(["--table", "t", "--out", "o", *extra])
        assert stop.value.code == 2


# --------------------------------------------------------------------------- sources


def _steering_snapshot(root: Path) -> None:
    """A snapshot whose bond entry cites a non-commercial DOI, so a run on it was steered by it."""
    nc = {
        "scheme": "lit",
        "doi": NC_DOI,
        "url": "https://example.invalid",
        "locator": "test",
        "read_from": "table_text",
        "quote": "2.0",
        "unit": "angstrom",
        "theory": "testlevel",
        "licence": "CC-BY-NC-4.0",
        "capture": "test",
        "sha256": "0" * 64,
        "retrieved": "2026-12-07",
    }
    entry = MotifEntry.model_validate(
        {
            "motif_key": BOND,
            "primitive_kind": "bond",
            "median_val": 2.0,
            "iqr_val": 0.0,
            "sample_count": 1,
            "provenance": [json.dumps(nc, sort_keys=True)],
        }
    )
    MotifTable([entry]).dump(snapshot_file(SNAPSHOT, root / "heldout"))


def test_computed_source_records(tmp_path: Path) -> None:
    """A panel steered by an NC row carries ``B_facts`` records with ``derived_from_nc``."""
    root = tmp_path / "repo"
    build_panel(root, panel(3))
    _steering_snapshot(root)
    cand = tmp_path / "cand.json"
    assert derive(root, cand) == 0
    row = _row(NC_DOI, nc=True, licence="CC-BY-NC-4.0")
    assert merge(tmp_path, MotifTable([]), cand, root, row) == 0
    merged = MotifTable.load(tmp_path / "out.json")
    for key in (BOND, DIHEDRAL):
        entry = merged.get(key)
        assert entry is not None
        sources = [r for r in entry.records() if r["scheme"] == "source"]
        if key == DIHEDRAL:
            assert sources == [] or all(s["source_doi"] == NC_DOI for s in sources)
            continue
        assert len(sources) == 1
        assert sources[0]["source_doi"] == NC_DOI
        assert sources[0]["ingestion_track"] == "B_facts"
        assert sources[0]["derived_from_nc"] is True
    # a DOI with no ledger row is refused, naming the key
    assert merge(tmp_path, MotifTable([]), cand, root) == 1
    # a moved lit entry keeps its own source records byte for byte
    metal = f"{BOND}@Pd"
    obj = json.loads(cand.read_text("utf-8"))
    for item in obj["entries"]:
        if item["motif_key"] == BOND:
            item["motif_key"] = metal
    cand_metal = tmp_path / "cand_metal.json"
    cand_metal.write_text(json.dumps(obj), "utf-8")
    lit = lit_entry(metal, 2.0, (source_record(row, "A_direct"),))
    (tmp_path / "out.json").unlink(missing_ok=True)
    assert merge(tmp_path, MotifTable([lit]), cand_metal, root, row) == 0
    moved = MotifTable.load(tmp_path / "out.json")
    assert [c.provenance for c in moved.comparisons] == [lit.provenance]


def test_commercial_drops_comparisons(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """``--commercial`` drops a comparison with a restricted source; it never counts."""
    safe, nc = _row("10.9999/safe"), _row(NC_DOI, nc=True, licence="CC-BY-NC-4.0")
    entry = computed_entry(
        provenance=[computed_entry().provenance[0], source_record(safe, "B_facts")]
    )
    comparison = lit_entry(BOND, 2.0, (source_record(nc, "A_direct"),))
    table = MotifTable([entry], comparisons=[comparison])
    ledger = Ledger([safe, nc])
    kept, _, dropped = drop_nc(table, CoreTable((), (), allow_synthetic=True), ledger)
    assert [d.item for d in dropped] == [f"comparison:{BOND}"]
    assert kept.comparisons == () and len(kept) == 1
    motifs = _write(tmp_path / "motifs.json", table)
    cores = tmp_path / "cores.json"
    cores.write_text(CoreTable((), (), allow_synthetic=True).to_json(), "utf-8")
    sources = _ledger(tmp_path / "sources.json", safe, nc)
    lines, ok = commercial_report(motifs, cores, sources)
    text = "\n".join(lines)
    assert f"COMMERCIAL drop comparison:{BOND} doi={NC_DOI}" in text
    assert "dropped entries=0 cores=0 comparisons=1 kept entries=1" in text
    report = validate_library(motifs, cores, sources_path=sources)
    assert report.counts["organometallic"] == 0 and report.counts["organic"] == 0
    assert ok, lines


def test_shipped_computed_entries() -> None:
    """Every shipped computed entry and comparison matches the runs it names (OPR.0.7.0.46)."""
    table = MotifTable.load(REPO / "src" / "eta_tsopt" / "library" / "data" / "motif_priors.json")
    seen = 0
    for entry in (*table.entries, *table.comparisons):
        for record in entry.records():
            if record["scheme"] != "computed":
                continue
            seen += 1
            assert record["eta_tsopt_version"] == COMPUTED_BY, entry.motif_key
            assert record["theory"] == "GFN2-xTB", entry.motif_key
            assert record["n"] >= 3 and entry.sample_count == record["n"], entry.motif_key
            assert entry.approved is False, entry.motif_key
            for obs in record["observations"]:
                run = json.loads((REPO / obs["run_dir"] / "run.json").read_text("utf-8"))
                assert run["charge"] == record["charge"], obs["run_dir"]
                assert run["multiplicity"] == record["multiplicity"], obs["run_dir"]
                assert run["eta_tsopt_version"] == record["eta_tsopt_version"], obs["run_dir"]
            if REAL_LOCAL_ROOT is None:
                continue  # the snapshot is local-only; the re-derivation needs it
            os.environ[ENV] = REAL_LOCAL_ROOT
            try:
                verdict = check_priors.check_entry(entry, REPO / "no_sources", None, REPO)
            finally:
                os.environ.pop(ENV, None)
            assert verdict.startswith("pass"), (entry.motif_key, verdict)
    assert seen >= 1
