"""The shipped conserved cores, the isoprene fixture and ``tools/check_cores.py`` (OPR.0.6.0.5)."""

from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from snapshot_local import SNAPSHOT_ROOT, require_bytes
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.library import CoreTable, match_core
from eta_tsopt.library.cores import CoreTemplate3D
from eta_tsopt.library.matcher import diff_reactant_product
from eta_tsopt.library.projection import CORE_FIT_RMSD_MAX_ANG
from eta_tsopt.library.snapshots import ENV, snapshot_file

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

ROOT = Path(__file__).resolve().parents[2]
TABLE = ROOT / "src" / "eta_tsopt" / "library" / "data" / "conserved_cores.json"
ISOPRENE = ROOT / "tests" / "data" / "isoprene_ethylene"
DA_ID = "diels_alder_c6_4plus2_v1"
Coords = NDArray[np.float64]


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_cores", ROOT / "tools" / "check_cores.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_cores = _load_tool()


def _read_xyz(path: Path) -> tuple[list[str], Coords]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _computed(template: CoreTemplate3D) -> dict[str, Any]:
    (record,) = [r for r in template.records() if r["scheme"] == "computed"]
    return record


def _eligibility(
    symbols: list[str], x_r: Coords, x_p: Coords, template: CoreTemplate3D
) -> tuple[Any, str | None]:
    """The router's F1 rule against the reaction of ``x_r`` and ``x_p``."""
    diff = diff_reactant_product(symbols, x_r, x_p)
    required = {tuple(sorted(e)) for e in (*diff.forming, *diff.breaking)}
    match = match_core(symbols, x_r, template, required_bonds=required)
    if not match.matched:
        return match, "no_match"
    if match.truncated:
        return match, "truncated"
    if not match.fit_rmsd <= CORE_FIT_RMSD_MAX_ANG:
        return match, "fit_rmsd"
    mapped = {tuple(sorted(match.atom_map[a] for a in p.atoms)) for p in template.active_primitives}
    return match, None if mapped == required else "active_mismatch"


def _settled(
    symbols: list[str],
    x_r: Coords,
    x_p: Coords,
    template: CoreTemplate3D,
    atom_map: list[int],
    match: Any,
) -> list[int]:
    """Return ``settle`` from the record's map; assert it is the same from the matcher's pick."""
    path = ROOT / "research/cores/v0.7.0/tools/make_core_template.py"
    scope: dict[str, Any] = {"__file__": str(path), "__name__": "make_core_template"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), scope)  # no bytecode
    diff = diff_reactant_product(symbols, x_r, x_p)
    required = {tuple(sorted(e)) for e in (*diff.forming, *diff.breaking)}
    where = {atom: j for j, atom in enumerate(atom_map)}

    def step(order: Any) -> tuple[bool, list[int], float]:
        assert sorted(order) == sorted(atom_map)
        moved = template.model_copy(
            update={
                "core_symbols": [template.core_symbols[where[a]] for a in order],
                "core_coords": [template.core_coords[where[a]] for a in order],
            }
        )
        found = match_core(symbols, x_r, moved, required_bonds=required)
        return bool(found.matched), [int(k) for k in found.atom_map], float(found.fit_rmsd)

    first = scope["settle"](atom_map, step)
    assert scope["settle"]([int(k) for k in match.atom_map], step) == first
    return list(first)


def test_shipped_cores_table(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Every shipped core is computed, unapproved, apart from the gaps, and passes ``check``."""
    table = CoreTable.load_shipped()
    ids = [t.template_id for t in table.templates]
    assert DA_ID in ids
    assert not set(ids) & {g["template_id"] for g in table.gaps}
    for template in table.templates:
        schemes = [r["scheme"] for r in template.records()]
        assert schemes.count("computed") == 1 and "synthetic" not in schemes
        assert template.approved is False
    require_bytes()
    monkeypatch.setenv(ENV, str(SNAPSHOT_ROOT))
    monkeypatch.chdir(ROOT)
    assert check_cores.main(["check", "--table", str(TABLE)]) == 0
    print(capsys.readouterr().out)


def test_shipped_cores_match_own_reactant() -> None:
    """Each core finds its record's atom map on its parent reactant; eligibility is printed."""
    for template in CoreTable.load_shipped().templates:
        record = _computed(template)
        symbols, x_r = _read_xyz(ROOT / record["inputs"]["reactant"]["path"])
        _, x_p = _read_xyz(ROOT / record["inputs"]["product"]["path"])
        match, reason = _eligibility(symbols, x_r, x_p, template)
        print(
            f"CORE {template.template_id} n_matches={match.n_matches} "
            f"fit_rmsd={match.fit_rmsd:.6f} eligible={reason is None} reason={reason}"
        )
        # R45: the record's map is what slice 49's ``settle`` returns, from either start, with the
        # matcher on the shipped template (re-indexed to each order) as the step.
        assert (
            _settled(symbols, x_r, x_p, template, record["atom_map"], match) == record["atom_map"]
        )


@pytest.mark.parametrize("state", ["reactant", "product"])
def test_isoprene_fixture_margins(state: str) -> None:
    """Bonded pairs sit at most 0.90 of their threshold, non-bonded ones at least 1.10."""
    symbols, x = _read_xyz(ISOPRENE / f"{state}.xyz")
    bonds = {tuple(b) for b in json.loads((ISOPRENE / "bonds.json").read_text())[state]}
    for i, j in itertools.combinations(range(len(symbols)), 2):
        limit = COVALENT_FACTOR * (COVALENT_RADII_ANG[symbols[i]] + COVALENT_RADII_ANG[symbols[j]])
        ratio = float(np.linalg.norm(x[i] - x[j])) / limit
        if (i, j) in bonds:
            assert ratio <= 0.90, (i, j, ratio)
        else:
            assert ratio >= 1.10, (i, j, ratio)


def test_isoprene_fixture_diff() -> None:
    """The reaction is exactly the two forming bonds, in one atom order."""
    symbols, x_r = _read_xyz(ISOPRENE / "reactant.xyz")
    product_symbols, x_p = _read_xyz(ISOPRENE / "product.xyz")
    assert symbols == product_symbols
    diff = diff_reactant_product(symbols, x_r, x_p)
    assert diff.forming == ((0, 5), (3, 4))
    assert diff.breaking == ()


def test_isoprene_matches_da_core() -> None:
    """The shipped DA core matches with the methyl as a diene spectator and is eligible."""
    (template,) = [t for t in CoreTable.load_shipped().templates if t.template_id == DA_ID]
    symbols, x_r = _read_xyz(ISOPRENE / "reactant.xyz")
    _, x_p = _read_xyz(ISOPRENE / "product.xyz")
    match, reason = _eligibility(symbols, x_r, x_p, template)
    assert reason is None, (reason, match.fit_rmsd)
    assert sorted(match.atom_map) == [0, 1, 2, 3, 4, 5]
    bonds = json.loads((ISOPRENE / "bonds.json").read_text())["reactant"]
    assert symbols[6] == "C" and [1, 6] in bonds


# --- check_cores on a synthetic run in tmp_path

TS = [[0.0, 0.0, 0.0], [1.4, 0.0, 0.0], [2.1, 1.2, 0.0]]
FREQ = -500.0
ARTIFACTS = Path("research/cores/v0.6.0/toy_v1")


def _dump_table(entry: dict[str, Any]) -> None:
    obj = {"schema": "eta_tsopt.conserved_cores/1", "templates": [entry], "gaps": []}
    Path("table.json").write_text(json.dumps(obj))


@pytest.fixture
def toy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> dict[str, Any]:
    """Make a run directory, derive its entry and write ``table.json`` (relative to the cwd)."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(check_cores, "_xtb_version", lambda: "0.0.0")
    priors = (TABLE.parent / "motif_priors.json").read_bytes()
    sha = hashlib.sha256(priors).hexdigest()
    snapshot = check_cores.snapshot_path(sha)  # the logical name, which the record keeps
    monkeypatch.setenv(ENV, str(tmp_path / "heldout"))
    local = snapshot_file(sha)
    local.parent.mkdir(parents=True)
    local.write_bytes(priors)
    ARTIFACTS.mkdir(parents=True)
    rows = [f"C {x} {y} {z}" for x, y, z in TS]
    (ARTIFACTS / "ts.xyz").write_text("\n".join(["3", "toy", *rows]) + "\n")
    result = {
        "converged": True,
        "irc_verified": True,
        "tier_used": "1.5",
        "ts_molecule": {"charge": 0, "spin_multiplicity": 1},
        "diagnostics": {
            "irc": {"irc_reaction_match": True, "n_below_cutoff": 1, "imaginary_freq_cm1": FREQ}
        },
    }
    (ARTIFACTS / "result.json").write_text(json.dumps(result))
    Path("in.xyz").write_text("x\n")
    spec = {
        "template_id": "toy_v1",
        "reaction_class": "toy",
        "core_smarts": "[#6:1]~[#6:2]~[#6:3]",
        "core_symbols": ["C", "C", "C"],
        "atom_map": [0, 1, 2],
        "active_primitives": [{"kind": "bond", "atoms": [0, 2], "weight": 1.0}],
        "command": [
            "python",
            "-m",
            "eta_tsopt",
            "route",
            "--priors",
            snapshot.as_posix(),
            "--out",
            ARTIFACTS.as_posix(),
        ],
        "inputs": {role: "in.xyz" for role in ("guess", "reactant", "product")},
    }
    (ARTIFACTS / "template.json").write_text(json.dumps(spec))
    argv = ["derive", "--template", str(ARTIFACTS / "template.json"), "--run", str(ARTIFACTS)]
    assert check_cores.main(argv) == 0
    entry: dict[str, Any] = json.loads(capsys.readouterr().out)
    _dump_table(entry)
    return entry


def _check(capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = check_cores.main(["check", "--table", "table.json"])
    return code, capsys.readouterr().out


def test_check_cores_derived_entry_passes(
    toy: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """The derived entry is centred, ranged from the frequency and passes ``check``."""
    assert np.allclose(np.mean(toy["core_coords"], axis=0), 0.0, atol=1e-6)
    assert toy["expected_imag_freq_range"] == [-625.0, -375.0]
    assert toy["approved"] is False
    record = json.loads(toy["provenance"][0])
    assert record["env"] == {"OMP_NUM_THREADS": "1"}
    assert record["inputs"]["guess"]["sha256"] == hashlib.sha256(b"x\n").hexdigest()
    code, out = _check(capsys)
    assert code == 0, out
    assert "CORE toy_v1 ok" in out
    assert "CORES entries=1 computed=1 lit=0 gaps=0 failures=0" in out


def test_check_cores_ts_sha(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """A changed ``ts.xyz`` byte fails."""
    path = ARTIFACTS / "ts.xyz"
    path.write_text(path.read_text().replace("toy", "toz"))
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:ts_sha256" in out


def test_check_cores_coords(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """A 1e-5 Angstrom coordinate edit fails."""
    toy["core_coords"][0][0] += 1e-5
    _dump_table(toy)
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:core_coords" in out


def test_check_cores_verdict(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """A ``result.json`` that no longer says the reaction matched fails."""
    path = ARTIFACTS / "result.json"
    path.write_text(
        path.read_text().replace('"irc_reaction_match": true', '"irc_reaction_match": false')
    )
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:verdict" in out


def test_check_cores_home_path_in_command(
    toy: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """A home path in the recorded command fails."""
    record = json.loads(toy["provenance"][0])
    record["command"].append("~/x")
    toy["provenance"] = [json.dumps(record, sort_keys=True)]
    _dump_table(toy)
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:home_path" in out


def test_check_cores_home_path_in_artifact(
    toy: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """``$HOME`` in an artifact fails."""
    path = ARTIFACTS / "result.json"
    path.write_text(path.read_text()[:-1] + ', "note": "$HOME/x"}')
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:home_path" in out


def test_check_cores_uncited(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """The shipped load refuses a template with no record."""
    toy["provenance"] = []
    _dump_table(toy)
    code, out = _check(capsys)
    assert code == 1 and "FAIL:load" in out and "uncited" in out


def test_check_cores_missing_capture(
    toy: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """A ``lit`` record whose capture is not under ``--sources`` fails."""
    record = {
        "scheme": "lit",
        "url": "https://example.invalid/si",
        "locator": "SI p1",
        "licence": "CC0-1.0",
        "artifact_sha256": "a" * 64,
        "atom_map": [0, 1, 2],
        "frame": "centroid",
    }
    toy["provenance"] = [json.dumps(record, sort_keys=True)]
    _dump_table(toy)
    code, out = _check(capsys)
    assert code == 1 and "CORE toy_v1 FAIL:capture" in out


def test_derive_failure_line(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """An unverified run derives nothing."""
    path = ARTIFACTS / "result.json"
    path.write_text(path.read_text().replace('"irc_verified": true', '"irc_verified": false'))
    argv = ["derive", "--template", str(ARTIFACTS / "template.json"), "--run", str(ARTIFACTS)]
    assert check_cores.main(argv) == 1
    assert capsys.readouterr().out.strip() == "DERIVE toy_v1 FAIL:irc_not_verified"


def test_rerun_stale_priors(toy: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    """A record made with other priors is not re-run."""
    record = json.loads(toy["provenance"][0])
    record["priors_sha256"] = "b" * 64
    toy["provenance"] = [json.dumps(record, sort_keys=True)]
    _dump_table(toy)
    assert check_cores.main(["rerun", "--table", "table.json", "--work", "work"]) == 1
    out = capsys.readouterr().out
    assert "RERUN toy_v1 priors=missing" in out and "FAIL:no_snapshot" in out
    assert not Path("work/toy_v1").exists()
