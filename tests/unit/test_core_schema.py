"""Core template, core record and core table refusals (slice 01-core-projection, items 2-4)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import (
    CORES_SCHEMA,
    IMAG_FREQ_TOL,
    CoreTable,
    CoreTemplate3D,
    parse_core_record,
)

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

SYNTHETIC = {"scheme": "synthetic", "note": "test"}
APPROVED = {"scheme": "approved", "by": "TJ", "commit": "0" * 40, "row": "qitem-test"}
COMPUTED: dict[str, Any] = {
    "scheme": "computed",
    "template_id": "t_v1",
    "command": ["python", "-m", "eta_tsopt", "--out", "research/cores/t_v1"],
    "env": {"OMP_NUM_THREADS": "1"},
    "calculator": "xtb",
    "method": "GFN2-xTB",
    "xtb_version": "test",
    "eta_tsopt_version": "test",
    "inputs": {
        "guess": {"path": "research/cores/t_v1/guess.xyz", "sha256": "0" * 64},
        "reactant": {"path": "research/cores/t_v1/reactant.xyz", "sha256": "0" * 64},
        "product": {"path": "research/cores/t_v1/product.xyz", "sha256": "0" * 64},
    },
    "priors_sha256": "0" * 64,
    "artifact_dir": "research/cores/t_v1",
    "ts_sha256": "0" * 64,
    "result_sha256": "0" * 64,
    "atom_map": [0, 1],
    "frame": "centroid",
    "tier_used": "1.5",
    "irc_verified": True,
    "irc_reaction_match": True,
    "n_imaginary": 1,
    "imag_freq_cm1": -1.0,
    "charge": 0,
    "multiplicity": 1,
    "date": "2026-01-01",
}
LIT: dict[str, Any] = {
    "scheme": "lit",
    "url": "https://example.invalid/si",
    "locator": "test",
    "licence": "MIT",
    "artifact_sha256": "0" * 64,
    "atom_map": [0, 1],
    "frame": "centroid",
}


def record(base: dict[str, Any], **changes: Any) -> str:
    """Return a record string."""
    return json.dumps({**base, **changes}, sort_keys=True)


def bond(i: int, j: int) -> dict[str, Any]:
    """Return a bond primitive mapping."""
    return {"kind": "bond", "atoms": [i, j], "weight": 1.0}


def fields(**changes: Any) -> dict[str, Any]:
    """Return the fields of a valid template."""
    base: dict[str, Any] = {
        "template_id": "t_v1",
        "reaction_class": "test",
        "core_smarts": "[#6:1]~[#8:2]",
        "core_symbols": ["C", "O"],
        "core_coords": [[-0.6, 0.0, 0.0], [0.6, 0.0, 0.0]],
        "active_primitives": [bond(0, 1)],
        "expected_imag_freq_range": None,
        "approved": False,
        "provenance": [record(COMPUTED)],
    }
    return {**base, **changes}


def template(**changes: Any) -> CoreTemplate3D:
    """Return a validated template."""
    return CoreTemplate3D.model_validate(fields(**changes))


def test_constants() -> None:
    """The stated rules have the values the spec gives."""
    assert IMAG_FREQ_TOL == 0.25
    assert CORES_SCHEMA == "eta_tsopt.conserved_cores/1"


def test_valid_template_and_records() -> None:
    """Valid templates of each record kind construct."""
    assert template().approved is False
    assert template(expected_imag_freq_range=(-500.0, -300.0))
    assert template(approved=True, provenance=[record(COMPUTED), record(APPROVED)]).approved
    assert template(provenance=[record(LIT)])


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"template_id": "T-1"}, "template_id"),
        ({"reaction_class": ""}, "reaction_class"),
        ({"core_smarts": "[#6:1]~~["}, "cannot be parsed"),
        ({"core_smarts": "[#6:1]-[#8:2]"}, "must be '~'"),
        ({"core_smarts": "[#6:1]~[#8]"}, "map number"),
        ({"core_smarts": "[#6:1]~[#8:3]"}, "map number"),
        ({"core_smarts": "[#6,#7:1]~[#8:2]"}, "exactly one element"),
        ({"core_symbols": ["O", "C"]}, "core_symbols"),
        ({"core_coords": [[0.0, 0.0, 0.0]]}, "core_coords"),
        ({"core_coords": [[0.0, 0.0], [1.0, 0.0]]}, "core_coords"),
        ({"core_coords": [[0.0, 0.0, float("nan")], [1.0, 0.0, 0.0]]}, "core_coords"),
        (
            {"active_primitives": [{"kind": "angle", "atoms": [0, 1, 2], "weight": 1.0}]},
            "must be a bond",
        ),
        ({"active_primitives": [bond(0, 2)]}, "outside"),
        ({"active_primitives": [bond(0, 1), bond(1, 0)]}, "duplicate active"),
        ({"active_primitives": []}, "must not be empty"),
        ({"expected_imag_freq_range": (-100.0, -200.0)}, "expected_imag_freq_range"),
        ({"expected_imag_freq_range": (-100.0, 5.0)}, "expected_imag_freq_range"),
        ({"approved": True}, "'approved' record"),
        ({"provenance": [record(COMPUTED, atom_map=[0])]}, "atom_map"),
        ({"provenance": [record(LIT, atom_map=[0, 1, 2])]}, "atom_map"),
    ],
)
def test_template_refusals(changes: dict[str, Any], rule: str) -> None:
    """Each rule refuses with its name."""
    with pytest.raises(ValueError, match=rule):
        template(**changes)


def test_extra_field_refused_and_frozen() -> None:
    """The model is closed and immutable."""
    with pytest.raises(ValueError, match="extra"):
        template(surprise=1)
    with pytest.raises(ValueError, match="frozen"):
        template().approved = True  # type: ignore[misc]


@pytest.mark.parametrize(
    ("text", "rule"),
    [
        ('{"scheme": "guess"}', "unknown core record scheme"),
        ("[1]", "JSON object"),
        (json.dumps({k: v for k, v in COMPUTED.items() if k != "ts_sha256"}), "missing"),
        (json.dumps({k: v for k, v in LIT.items() if k != "locator"}), "missing"),
        (record(COMPUTED, command=["/usr/bin/python"]), "home path"),
        (record(COMPUTED, command=["~me/x"]), "home path"),
        (record(COMPUTED, command=["C:\\x"]), "home path"),
        (record(COMPUTED, command=["--out=$HOME/x"]), "home path"),
        (record(COMPUTED, command=["a/Users" + "/x"]), "home path"),
        (record(COMPUTED, artifact_dir="x/root/y"), "home path"),
        (record(COMPUTED, irc_verified=False), "irc_verified"),
        (record(COMPUTED, irc_reaction_match="true"), "irc_reaction_match"),
        (record(COMPUTED, frame="lab"), "centroid"),
        (record(LIT, licence="CC-BY-NC-4.0"), "licence"),
        ('{"scheme": "synthetic"}', "missing"),
        ('{"scheme": "approved"}', "missing"),
        (record(APPROVED, by="someone"), "'by'"),
        (record(APPROVED, commit="abc"), "'commit'"),
        (record(APPROVED, row="row-1"), "'row'"),
    ],
)
def test_record_refusals(text: str, rule: str) -> None:
    """Each record rule refuses."""
    with pytest.raises(ValueError, match=rule):
        parse_core_record(text)


def synthetic_template() -> CoreTemplate3D:
    """Return a template cited only as synthetic."""
    return template(provenance=[record(SYNTHETIC)])


GAP = {"template_id": "other_v1", "reason": "test"}


def test_table_refusals() -> None:
    """The table refusals."""
    with pytest.raises(ValueError, match="uncited"):
        CoreTable([template(provenance=[record(APPROVED)])])
    with pytest.raises(ValueError, match="uncited"):
        CoreTable([template(provenance=[])], allow_synthetic=True)
    with pytest.raises(ValueError, match="synthetic"):
        CoreTable([template(provenance=[record(COMPUTED), record(SYNTHETIC)])])
    with pytest.raises(ValueError, match="duplicate"):
        CoreTable([template(), template()])
    with pytest.raises(ValueError, match="gap id"):
        CoreTable([template()], [{"template_id": "t_v1", "reason": "test"}])


def test_table_other_schema_refused(tmp_path: Path) -> None:
    """Another schema string is refused."""
    path = tmp_path / "cores.json"
    path.write_text('{"schema": "other/1", "templates": [], "gaps": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="schema"):
        CoreTable.load(path)


def test_round_trip_is_byte_identical(tmp_path: Path) -> None:
    """dump, load, dump gives the same bytes."""
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    coords = [[-0.12345678, 0.0, 0.0], [0.6, 0.0, 0.0]]
    CoreTable([template(core_coords=coords)], [GAP]).dump(first)
    loaded = CoreTable.load(first)
    loaded.dump(second)
    assert first.read_bytes() == second.read_bytes()
    assert first.read_bytes().endswith(b"}\n")
    assert loaded.templates[0].core_coords[0][0] == -0.123457
    assert loaded.schema == CORES_SCHEMA and loaded.gaps == [GAP]


def test_synthetic_loads_only_when_allowed(tmp_path: Path) -> None:
    """A synthetic template needs allow_synthetic."""
    path = tmp_path / "s.json"
    CoreTable([synthetic_template()], allow_synthetic=True).dump(path)
    assert len(CoreTable.load(path, allow_synthetic=True).templates) == 1
    with pytest.raises(ValueError, match="synthetic"):
        CoreTable.load(path)


def test_shipped_table_cores_and_gaps() -> None:
    """The package file: the two v0.7.0 gaps, and each v0.6.0 core as a template or a gap."""
    table = CoreTable.load_shipped()
    gaps = {g["template_id"]: g["reason"] for g in table.gaps}
    templates = {t.template_id: t for t in table.templates}
    later = ("pd0_biarylphosphine_arbr_oa_v1", "rh1_phosphine_5plus2_cycloaddition_v1")
    for name in later:
        assert gaps[name] == "v0.7.0 (TJ Q2-A)"
    cores = {"diels_alder_c6_4plus2_v1", "pd0_pph3x2_arcl_oa_v1"}
    assert not set(templates) & set(gaps)
    named = cores | set(later)
    assert named <= set(templates) | set(gaps)  # each of the four named ids: a template or a gap
    # Every other id is a template_id of slice 12's table (mission 5.10), read from the tool's
    # ``TYPES`` and never typed here.
    path = Path(__file__).resolve().parents[2] / "research/cores/v0.7.0/tools/make_core_template.py"
    scope: dict[str, Any] = {"__file__": str(path), "__name__": "make_core_template"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), scope)  # no bytecode
    types = {row[2] for row in scope["TYPES"]}
    assert (set(templates) | set(gaps)) - named <= types
    for template in templates.values():
        assert any(r["scheme"] == "computed" for r in template.records())
    for name in cores & set(gaps):
        assert isinstance(gaps[name], str) and gaps[name]
    assert CoreTable.empty().templates == () and CoreTable.empty().gaps == []
