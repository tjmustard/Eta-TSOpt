"""Computed-record hardening and the truthful ``relax_converged`` (OPR.0.6.0.6, items 1-6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import pytest
from test_core_projection import SURROGATE_TEMPLATE, surrogate_objective
from test_core_schema import COMPUTED, record, template
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CoordinateError
from eta_tsopt.library import CoreTable, parse_core_record, project_conserved_core
from eta_tsopt.opt.minimize import GeodesicMinimizer

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

SHA = "a" * 64
ENTRY = {"path": "research/cores/t_v1/x.xyz", "sha256": SHA}
INPUTS = {role: ENTRY for role in ("guess", "reactant", "product")}
VALID: dict[str, Any] = {**COMPUTED, "inputs": INPUTS}


def reactant(**changes: Any) -> dict[str, Any]:
    """Return ``inputs`` with the reactant entry changed."""
    return {"inputs": {**INPUTS, "reactant": {**ENTRY, **changes}}}


BAD: dict[str, tuple[dict[str, Any], str]] = {
    "absolute": (reactant(path="/abs/r.xyz"), "path is absolute or a home path"),
    "tilde": (reactant(path="~/r.xyz"), "path is absolute or a home path"),
    "home_var": (reactant(path="$HOME/r.xyz"), "path is absolute or a home path"),
    "braced_home": (reactant(path="${HOME}/r.xyz"), "path is absolute or a home path"),
    "drive": (reactant(path="C:/r.xyz"), "path is absolute or a home path"),
    "parent": (reactant(path="../r.xyz"), "segment"),
    "empty": (reactant(path=""), "non-empty"),
    "missing_role": ({"inputs": {"guess": ENTRY, "reactant": ENTRY}}, "with keys"),
    "extra_role": ({"inputs": {**INPUTS, "ts": ENTRY}}, "with keys"),
    "extra_key": (reactant(size=1), "exactly 'path' and 'sha256'"),
    "short_sha": (reactant(sha256="a" * 63), "sha256"),
    "upper_sha": (reactant(sha256="A" * 64), "sha256"),
    "non_string_sha": (reactant(sha256=1), "sha256"),
    "inputs_list": ({"inputs": [ENTRY]}, "with keys"),
    "env_home": ({"env": {"ETA_TSOPT_XTB": "$HOME/xtb"}}, "env"),
}


def test_valid_computed_record_loads(tmp_path: Path) -> None:
    """(a): the valid record parses and its table loads."""
    assert parse_core_record(record(VALID))["inputs"] == INPUTS
    path = tmp_path / "cores.json"
    CoreTable([template(provenance=[record(VALID)])]).dump(path)
    assert len(CoreTable.load(path, allow_synthetic=True).templates) == 1


@pytest.mark.parametrize("case", sorted(BAD))
def test_bad_computed_record_refused(tmp_path: Path, case: str) -> None:
    """(a): refused by the parser and by ``CoreTable.load``."""
    changes, rule = BAD[case]
    text = record(VALID, **changes)
    with pytest.raises(ValueError, match=rule):
        parse_core_record(text)
    path = tmp_path / "cores.json"
    CoreTable([template(provenance=[record(VALID)])]).dump(path)
    document = json.loads(path.read_text(encoding="utf-8"))
    document["templates"][0]["provenance"] = [text]
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match=rule):
        CoreTable.load(path, allow_synthetic=True)


def test_template_id_trailing_newline_refused() -> None:
    """(b): the id is matched in full."""
    with pytest.raises(ValueError, match="template_id"):
        template(template_id="abc_v1\n", provenance=[record(VALID)])


def broken_build(*args: Any, **kwargs: Any) -> Any:
    """Stand in for ``GeodesicInternals.build``."""
    raise CoordinateError("patched")


def test_gate_build_failure_reports_relax_converged(monkeypatch: pytest.MonkeyPatch) -> None:
    """(c): the first build after ``minimize`` returns is the gate's."""
    original = GeodesicMinimizer.minimize

    def minimize(self: GeodesicMinimizer, objective: Any, x0: Any) -> Any:
        relaxed = original(self, objective, x0)
        assert relaxed.converged
        monkeypatch.setattr(GeodesicInternals, "build", broken_build)
        return relaxed

    monkeypatch.setattr(GeodesicMinimizer, "minimize", minimize)
    result = project_conserved_core(surrogate_objective(), surrogate.reactant(), SURROGATE_TEMPLATE)
    assert result.stop_reason == "coordinate_error"
    assert result.relax_converged is True
    assert result.diagnostics["error"] == "patched"


def test_first_build_failure_reports_not_converged(monkeypatch: pytest.MonkeyPatch) -> None:
    """(c): a failure before the relaxation converges stays ``False``."""
    monkeypatch.setattr(GeodesicInternals, "build", broken_build)
    result = project_conserved_core(surrogate_objective(), surrogate.reactant(), SURROGATE_TEMPLATE)
    assert result.stop_reason == "coordinate_error"
    assert result.relax_converged is False
