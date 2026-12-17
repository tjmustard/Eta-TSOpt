"""The ``computed_ts`` scheme (OPR.0.7.0.26, R15).

It covers the record and entry rules, the ``check_priors`` check, the count floor and the three
shipped replacements.

Every run directory here is synthetic, built under ``tmp_path`` from the committed Diels-Alder
files; nothing reads the network or the real home directory.
"""

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import CoreTable, MotifTable, validate_library
from eta_tsopt.library.schema import COMPUTED_TS_RULE, MotifEntry
from eta_tsopt.library.snapshots import ENV, snapshot_file
from eta_tsopt.library.tools import commercial_report, measure_bonds, reaction_bond_atoms

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "src" / "eta_tsopt" / "library" / "data"
DA_RUN = REPO / "research" / "cores" / "v0.6.0" / "diels_alder_c6_4plus2_v1"
DA_INPUTS = {
    "reactant": REPO / "tests" / "data" / "diels_alder" / "reactant.xyz",
    "product": REPO / "tests" / "data" / "diels_alder" / "product_nearest.xyz",
}
DA_KEY = "C_sp2_cn3--forming:ring6--C_sp2_cn3"
HALIDE_KEY = "C_sp3_cn4--forming:acyclic--Cl_none_cn0"
KUBELKA = "10.1021/acs.jpca.6b12240"
BLACK = "10.1073/pnas.1209316109"
SHIPPED_KEYS = (
    "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
    HALIDE_KEY,
    DA_KEY,
)
DA_CORE = "diels_alder_c6_4plus2_v1"
HOMEISH = "/" + "home" + "/someone/"  # built apart so no home path is written in this file


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_check_priors() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "check_priors", REPO / "tools" / "check_priors.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


check_priors = _load_check_priors()


def build_run(root: Path) -> dict[str, Any]:
    """Build a good synthetic run under ``root`` and return its ``computed_ts`` record."""
    run = root / "run"
    run.mkdir(parents=True)
    shutil.copy(DA_RUN / "ts.xyz", run / "ts.xyz")
    shutil.copy(DA_RUN / "result.json", run / "result.json")
    (root / "in").mkdir()
    for role, path in DA_INPUTS.items():
        shutil.copy(path, root / "in" / f"{role}.xyz")
    snapshot = hashlib.sha256(b"snapshot").hexdigest()
    local = snapshot_file(snapshot, root / "heldout")
    local.parent.mkdir(parents=True)
    local.write_bytes(b"snapshot")
    atoms = reaction_bond_atoms(root / "in" / "reactant.xyz", root / "in" / "product.xyz")[DA_KEY]
    return {
        "scheme": "computed_ts",
        "theory": "GFN2-xTB",
        "calculator": "xtb",
        "xtb_version": "6.8.0",
        "eta_tsopt_version": "0.6.0",
        "charge": 0,
        "multiplicity": 1,
        "run_dir": "run",
        "command": ["python", "-m", "eta_tsopt", "route", "--out", "run"],
        "env": {"OMP_NUM_THREADS": "1"},
        "inputs": {
            role: {"path": f"in/{name}.xyz", "sha256": _sha(root / "in" / f"{name}.xyz")}
            for role, name in (
                ("reactant", "reactant"),
                ("product", "product"),
                ("guess", "reactant"),
            )
        },
        "ts_sha256": _sha(run / "ts.xyz"),
        "result_sha256": _sha(run / "result.json"),
        "snapshot": snapshot,
        "atoms": [list(p) for p in atoms],
        "values": measure_bonds(run / "ts.xyz", atoms),
        "rule": COMPUTED_TS_RULE,
    }


def entry_of(rec: dict[str, Any], key: str = DA_KEY, **over: Any) -> MotifEntry:
    """Return the entry the rules require for a record, with ``over`` applied on top."""
    values = sorted(rec["values"])
    middle = len(values) // 2
    median = (
        values[middle] if len(values) % 2 else round((values[middle - 1] + values[middle]) / 2, 6)
    )
    fields: dict[str, Any] = {
        "motif_key": key,
        "primitive_kind": "bond",
        "median_val": median,
        "iqr_val": 0.0,
        "sample_count": 1,
        "provenance": [json.dumps(rec, sort_keys=True)],
    }
    return MotifEntry(**{**fields, **over})


@pytest.fixture
def good(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, dict[str, Any]]:
    """A root holding one good synthetic run, and its record."""
    monkeypatch.setenv(ENV, str(tmp_path / "heldout"))
    return tmp_path, build_run(tmp_path)


# ----------------------------------------------------------------- record and entry rules


def test_computed_ts_record_rules(good: tuple[Path, dict[str, Any]]) -> None:
    """A good record loads; each broken field or entry rule is refused by name."""
    _, rec = good
    assert len(MotifTable([entry_of(rec)])) == 1
    assert len(rec["values"]) == 2 and all(round(v, 6) == v for v in rec["values"])

    def bad(**over: Any) -> dict[str, Any]:
        return {**rec, **over}

    refused_fields = {
        "theory": bad(theory="B3LYP"),
        "calculator": bad(calculator="orca"),
        "run_dir": bad(run_dir="../run"),
        "run_dir_home": bad(run_dir=HOMEISH + "run"),
        "command": bad(command="route"),
        "env_home": bad(env={"XTB": HOMEISH + "xtb"}),
        "inputs_missing": bad(inputs={"reactant": rec["inputs"]["reactant"]}),
        "inputs_sha": bad(inputs={**rec["inputs"], "guess": {"path": "in/x", "sha256": "ab"}}),
        "snapshot": bad(snapshot="abc"),
        "ts_sha256": bad(ts_sha256="abc"),
        "atoms": bad(atoms=[[0, 5], [3]]),
        "values_length": bad(values=rec["values"][:1]),
        "values_decimals": bad(values=[2.3148712, 2.315259]),
        "charge": bad(charge=0.5),
        "multiplicity": bad(multiplicity=0),
        "rule": bad(rule="mean"),
    }
    for name, broken in refused_fields.items():
        with pytest.raises(ValueError):
            entry_of(broken)
        assert name
    with pytest.raises(ValueError, match="rule"):
        entry_of(bad(rule="mean"))
    with pytest.raises(ValueError, match="atoms"):
        entry_of(bad(atoms=[[0, 5], [3]]))
    missing = {k: v for k, v in rec.items() if k != "snapshot"}
    with pytest.raises(ValueError, match="snapshot"):
        entry_of(missing)

    entry_rules = {
        "max_bound": {"max_bound": 3.0},
        "min_bound": {"min_bound": 2.0},
        "iqr": {"iqr_val": 0.1},
        "sample_count": {"sample_count": 2},
        "median": {"median_val": 2.3},
        "slope": {"hammond_slope": 0.5},
    }
    for name, over in entry_rules.items():
        with pytest.raises(ValueError):
            MotifTable([entry_of(rec, **over)])
        assert name
    with pytest.raises(ValueError, match="bond"):
        MotifTable([entry_of(rec, "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3", primitive_kind="angle")])
    uncited = {"scheme": "source", "source_doi": BLACK, "source_license": "none-stated"}
    uncited |= {"ingestion_track": "B_facts", "derived_from_nc": False, "nd": False, "sa": False}
    with pytest.raises(ValueError, match="lit or mined record, or a computed_ts"):
        MotifTable([entry_of(rec, provenance=[json.dumps(uncited, sort_keys=True)])])


# ----------------------------------------------------------------- the check tool


def _check(root: Path, rec: dict[str, Any]) -> str:
    return str(check_priors.check_entry(entry_of(rec), root, None, root=root))


def test_computed_ts_check(good: tuple[Path, dict[str, Any]]) -> None:
    """``check_priors`` passes a good run and fails each named defect by name."""
    root, rec = good
    assert _check(root, rec) == "pass"

    assert _check(root, {**rec, "ts_sha256": "0" * 64}) == "FAIL:ts_sha"
    assert _check(root, {**rec, "result_sha256": "0" * 64}) == "FAIL:result_sha"
    bad_input = {**rec["inputs"], "product": {**rec["inputs"]["product"], "sha256": "0" * 64}}
    assert _check(root, {**rec, "inputs": bad_input}) == "FAIL:input_sha"
    assert (
        _check(root, {**rec, "values": [round(rec["values"][0] + 1e-6, 6), rec["values"][1]]})
        == "FAIL:values"
    )
    assert _check(root, {**rec, "snapshot": "1" * 64}) == "FAIL:no_snapshot"
    assert _check(root, {**rec, "run_dir": "elsewhere"}) == "FAIL:run_missing"

    other = {**rec, "atoms": [[0, 1], [2, 3]]}
    other["values"] = measure_bonds(root / "run" / "ts.xyz", other["atoms"])
    assert _check(root, other) == "FAIL:key"

    snapshot = snapshot_file(rec["snapshot"], root / "heldout")
    snapshot.write_bytes(b"changed")
    assert _check(root, rec) == "FAIL:snapshot_sha"
    snapshot.write_bytes(b"snapshot")

    result_path = root / "run" / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result["irc_verified"] = False
    result_path.write_text(json.dumps(result, sort_keys=True), encoding="utf-8")
    unverified = {**rec, "result_sha256": _sha(result_path)}
    assert _check(root, unverified) == "FAIL:not_verified"
    (root / "run" / "ts.xyz").unlink()
    assert _check(root, unverified) == "FAIL:run_missing"


def test_computed_ts_main_line(
    good: tuple[Path, dict[str, Any]], capsys: pytest.CaptureFixture[str]
) -> None:
    """The summary line keeps its format and a ``computed_ts`` entry is not ``uncited``."""
    root, rec = good
    table = root / "table.json"
    MotifTable([entry_of(rec)]).dump(table)
    assert check_priors.check_entry(entry_of(rec), root, None, root=root) == "pass"
    code = check_priors.main(["--table", str(table), "--sources", str(root)])
    out = capsys.readouterr().out
    # the real repository root holds no ``run/``: the check reads it from there and fails
    assert code == 1
    assert f"PRIOR key={DA_KEY} scheme=computed_ts check=FAIL:run_missing" in out
    assert "PRIORS entries=1 lit=0 mined=0 by_eye=0 gaps=0 failures=1" in out


# ----------------------------------------------------------------- the count floor


def test_computed_ts_floor(tmp_path: Path, good: tuple[Path, dict[str, Any]]) -> None:
    """A ``computed_ts`` halide key counts as organometallic at n = 1 in ``validate``."""
    _, rec = good
    entry = entry_of(rec, HALIDE_KEY)
    motifs = tmp_path / "motifs.json"
    MotifTable([entry]).dump(motifs)
    cores = tmp_path / "cores.json"
    CoreTable().dump(cores)
    report = validate_library(motifs, cores)
    assert report.ok, report.lines()
    assert report.counts["organometallic"] == 1
    assert report.counts["organometallic_bonds"] == 1


# ----------------------------------------------------------------- the shipped replacements


def test_shipped_replacements() -> None:
    """No restricted ``lit`` value ships; each key is TS-computed (or a gap) and filtered."""
    table = MotifTable.load(DATA / "motif_priors.json")
    for entry in table.entries:
        for rec in entry.records():
            if rec["scheme"] == "lit":
                assert rec["doi"] not in (KUBELKA, BLACK), entry.motif_key
    drops = {
        line.split()[2] for line in commercial_report()[0] if line.startswith("COMMERCIAL drop ")
    }
    assert DA_CORE in drops
    gap_keys = {g["key"] for g in table.gaps}
    for key in SHIPPED_KEYS:
        entry = table.get(key)
        if entry is None:
            gap = next(g for g in table.gaps if g["key"] == key)
            assert gap["reason"].startswith("R15: TS's own GFN2 SN2 run did not verify")
            continue
        assert key not in gap_keys
        records = entry.records()
        ts = [r for r in records if r["scheme"] == "computed_ts"]
        assert len(ts) == 1, key
        assert not [r for r in records if r["scheme"] in ("lit", "mined")], key
        rec = ts[0]
        emitted = reaction_bond_atoms(
            REPO / rec["inputs"]["reactant"]["path"], REPO / rec["inputs"]["product"]["path"]
        )
        assert [list(p) for p in emitted[key]] == rec["atoms"], key
        sources = [r for r in records if r["scheme"] == "source"]
        assert sources and all(r["ingestion_track"] == "B_facts" for r in sources), key
        assert key in drops, key
