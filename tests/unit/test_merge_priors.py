"""The committed merge tool ``tools/merge_priors.py`` (release-0.5.0, slice 06, R5-M).

Every table is hand-written under ``tmp_path`` from ``mined`` and ``lit`` records, never
``synthetic``. No test reads a ``~/.hacf`` path or the network, and no home path is a literal:
each one is built at runtime from parts.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from eta_tsopt import __version__
from eta_tsopt.library.schema import TABLE_SCHEMA, MotifTable

pytestmark = pytest.mark.usefixtures("no_network")

REPO = Path(__file__).resolve().parents[2]
SHA = "6a20f8a3f49c50d462270d10d4c44ca102e788072e2096a91d70b5a0f598b629"
HOME_DIR = "/" + "home" + "/u"
DATA_ARG = "data/t1x.h5"
OUT_ARG = "mined/v0.5.0/motif_priors_t1x.json"

LIT_KEY = "C_sp3_cn4--forming:acyclic--Cl_term_cn1"
GAP_KEY = "C_sp3_cn4--breaking:acyclic--Cl_term_cn1"
OLD_KEY = "C_sp2_cn3--forming:acyclic--C_sp2_cn3"
NEW_KEY = "C_sp2_cn3--breaking:acyclic--C_sp2_cn3"
LOW_KEY = "C_sp3_cn4--concerted:acyclic--C_sp3_cn4"


def load_tool() -> ModuleType:
    """Import ``tools/merge_priors.py`` by path."""
    spec = importlib.util.spec_from_file_location(
        "merge_priors", REPO / "tools" / "merge_priors.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def lit_entry(key: str, value: float = 2.0) -> dict[str, object]:
    """A literature entry for a bond key."""
    record = {
        "scheme": "lit",
        "doi": "10.1038/s41598-018-28998-3",
        "url": "https://doi.org/10.1038/s41598-018-28998-3",
        "locator": "Fig. 4, row X, column Y",
        "read_from": "figure_image",
        "quote": str(value),
        "unit": "angstrom",
        "theory": "ZORA-BLYP/TZ2P",
        "licence": "CC-BY-4.0",
        "capture": "cap.png",
        "sha256": SHA,
        "retrieved": "2026-12-06",
    }
    return {
        "motif_key": key,
        "primitive_kind": "bond",
        "median_val": value,
        "iqr_val": 0.0,
        "min_bound": None,
        "max_bound": None,
        "empirical_k_eff": None,
        "hammond_slope": 0.0,
        "sample_count": 1,
        "approved": False,
        "provenance": [json.dumps(record, sort_keys=True)],
    }


def mined_entry(
    key: str,
    n: int,
    *,
    median: float = 1.5,
    miner: str | None = None,
    command: list[str] | None = None,
) -> dict[str, object]:
    """A mined entry for a bond key with ``n`` samples."""
    record = {
        "scheme": "mined",
        "dataset_doi": "10.6084/m9.figshare.19614657.v4",
        "paper_doi": "10.1038/s41597-022-01870-w",
        "licence": "MIT",
        "sha256": SHA,
        "miner": miner if miner is not None else f"eta_tsopt {__version__}",
        "command": command
        if command is not None
        else ["python", "-m", "eta_tsopt.library.miner", "hdf5", DATA_ARG, "--out", OUT_ARG],
        "n": n,
        "ts_kind": "ci_neb_image",
        "theory": "wB97x/6-31G(d)",
        "bounds": "rule:min-iqr,max+iqr",
        "slope": "insufficient",
    }
    return {
        "motif_key": key,
        "primitive_kind": "bond",
        "median_val": median,
        "iqr_val": 0.1,
        "min_bound": median - 0.2,
        "max_bound": median + 0.2,
        "empirical_k_eff": None,
        "hammond_slope": 0.0,
        "sample_count": n,
        "approved": False,
        "provenance": [json.dumps(record, sort_keys=True)],
    }


def write_table(
    path: Path, entries: list[dict[str, object]], gaps: list[dict[str, str]] | None = None
) -> Path:
    """Write a table file with the given entries and gaps."""
    obj = {"schema": TABLE_SCHEMA, "entries": entries, "gaps": gaps or []}
    path.write_text(json.dumps(obj, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return path


def gap(key: str) -> dict[str, str]:
    """A gap record for a key."""
    return {"key": key, "kind": "bond", "reason": "no cited value"}


def run(tmp_path: Path, table: Path, mined: Path, out_name: str = "out.json") -> tuple[int, Path]:
    """Run the tool's ``main`` and return its exit code and the ``--out`` path."""
    out = tmp_path / out_name
    code = load_tool().main(["--table", str(table), "--mined", str(mined), "--out", str(out)])
    assert isinstance(code, int)
    return code, out


def test_merge_rule_7f(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The 7(f) rule: shadowing by sample count, FILLED gaps, the floor, replacement."""
    table = write_table(
        tmp_path / "table.json",
        [lit_entry(LIT_KEY), mined_entry(OLD_KEY, 20, median=1.1)],
        [gap(GAP_KEY)],
    )
    mined = write_table(
        tmp_path / "mined.json",
        [
            mined_entry(LIT_KEY, 12),
            mined_entry(GAP_KEY, 15),
            mined_entry(OLD_KEY, 25, median=1.2),
            mined_entry(LOW_KEY, 9),
        ],
    )
    code, out = run(tmp_path, table, mined)
    text = capsys.readouterr().out
    assert code == 0, text
    # n = 12 on a literature key: the literature entry ships.
    assert f"SHADOWED key={LIT_KEY} shipped=lit dropped=mined mined_n=12" in text
    # a gap key with a mined entry: shipped, the gap removed, FILLED printed.
    assert f"FILLED key={GAP_KEY} mined_n=15" in text
    # n = 9: counted, not copied; the old mined entry is replaced.
    assert (
        "MERGE lit=1 mined=2 replaced=1 gaps=0 shadowed=1 filled=1 below_floor=1"
        in text.splitlines()
    )
    merged = MotifTable.load(out)
    assert merged.get(LIT_KEY) is not None
    assert [r["scheme"] for r in merged.get(LIT_KEY).records()] == ["lit"]  # type: ignore[union-attr]
    assert merged.get(LOW_KEY) is None
    old = merged.get(OLD_KEY)
    assert old is not None and old.median_val == 1.2 and old.sample_count == 25
    assert {e.motif_key for e in merged.entries}.isdisjoint(g["key"] for g in merged.gaps)

    # n = 30 on a literature key: the mined entry ships and the literature one is dropped.
    mined30 = write_table(tmp_path / "mined30.json", [mined_entry(LIT_KEY, 30)])
    code, out30 = run(tmp_path, table, mined30, "out30.json")
    text = capsys.readouterr().out
    assert code == 0, text
    line = next(ln for ln in text.splitlines() if ln.startswith("SHADOWED"))
    assert line.startswith(f"SHADOWED key={LIT_KEY} shipped=mined dropped=lit mined_n=30")
    assert "capture=cap.png" in line and "locator=Fig. 4, row X, column Y" in line
    shipped = MotifTable.load(out30).get(LIT_KEY)
    assert shipped is not None and [r["scheme"] for r in shipped.records()] == ["mined"]
    assert MotifTable.load(out30).gaps == (gap(GAP_KEY),)


def test_merge_is_idempotent(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Merging the same mine into the tool's own output gives the same bytes."""
    table = write_table(tmp_path / "table.json", [lit_entry(LIT_KEY)], [gap(GAP_KEY)])
    mined = write_table(
        tmp_path / "mined.json", [mined_entry(OLD_KEY, 40), mined_entry(NEW_KEY, 11)]
    )
    code, first = run(tmp_path, table, mined, "first.json")
    assert code == 0, capsys.readouterr().out
    code, second = run(tmp_path, first, mined, "second.json")
    assert code == 0, capsys.readouterr().out
    assert first.read_bytes() == second.read_bytes()
    assert MotifTable.load(second, allow_synthetic=False) == MotifTable.load(first)
    # Writing in place leaves the same bytes too.
    before = first.read_bytes()
    code, _ = run(tmp_path, first, mined, "first.json")
    assert code == 0, capsys.readouterr().out
    assert first.read_bytes() == before


LOCAL_COMMANDS = [
    (["python", "/abs/t1x.h5"], "/abs/t1x.h5"),
    (["python", "~/t1x.h5"], "~/t1x.h5"),
    (["python", "--out=" + HOME_DIR + "/x.json"], HOME_DIR + "/x.json"),
    (["python", "C:\\data\\x.h5"], "C:\\data\\x.h5"),
]


def test_merge_refuses_local_paths(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A mined record holding a local path exits 1 with a REFUSED line and writes nothing."""
    table = write_table(tmp_path / "table.json", [lit_entry(LIT_KEY)])
    for i, (command, local) in enumerate(LOCAL_COMMANDS):
        mined = write_table(
            tmp_path / f"mined{i}.json", [mined_entry(OLD_KEY, 20, command=command)]
        )
        code, out = run(tmp_path, table, mined, f"out{i}.json")
        text = capsys.readouterr().out
        assert code == 1, command
        assert f"REFUSED key={OLD_KEY} local={local}" in text
        assert not out.exists()
        assert not out.with_name(out.name + ".merge-tmp").exists()

    clean = ["python", DATA_ARG, "--doi", "https://doi.org/10.1038/x", "--paper", "10.6084/m9.f.v4"]
    mined_ok = write_table(tmp_path / "mined_ok.json", [mined_entry(OLD_KEY, 20, command=clean)])
    code, out = run(tmp_path, table, mined_ok, "ok.json")
    assert code == 0, capsys.readouterr().out
    assert out.exists()


def test_merge_refuses_stale_miner(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A record mined by another version exits 1 with a REFUSED miner line."""
    table = write_table(tmp_path / "table.json", [lit_entry(LIT_KEY)])
    mined = write_table(
        tmp_path / "mined.json", [mined_entry(OLD_KEY, 20, miner="eta_tsopt 0.4.0")]
    )
    code, out = run(tmp_path, table, mined)
    text = capsys.readouterr().out
    assert code == 1
    assert f"REFUSED key={OLD_KEY} miner=eta_tsopt 0.4.0" in text
    assert not out.exists()
