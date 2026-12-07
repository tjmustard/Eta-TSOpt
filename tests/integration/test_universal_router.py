"""The router's input shapes and AC2 through the public import (OPR.0.6.0.2); light.

Test surfaces and synthetic tables only. The helpers and guards are the unit tests', which are not
an importable package, so their folder is put on ``sys.path``.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

_UNIT = Path(__file__).resolve().parents[1] / "unit"
sys.path.append(str(_UNIT))
_spec = importlib.util.spec_from_file_location("eta_tsopt_unit_guards", _UNIT / "conftest.py")
assert _spec is not None and _spec.loader is not None
_guards = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_guards)
no_network = _guards.no_network

import core_surrogate as surrogate  # noqa: E402
from test_router import (  # noqa: E402
    SIDES,
    compact_product,
    irc_product,
    route_surrogate,
    surrogate_cores,
    surrogate_priors,
)
from v060_guards import guard_home  # noqa: E402, F401

from eta_tsopt.calculators import LEPSCalculator  # noqa: E402
from eta_tsopt.calculators.analytical import LEPS_SADDLE_R_ANG, leps_state  # noqa: E402
from eta_tsopt.library import CoreTable  # noqa: E402
from eta_tsopt.router import UniversalTSRouter  # noqa: E402

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")


def test_ac2_hindered_escalates() -> None:
    """The hindered surrogate escalates from Tier 1 to Tier 2 and finds the caller's TS."""
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=irc_product(True)
    )
    diagnostics = result.diagnostics
    assert diagnostics["projection"]["gate_norm"] > 0.08
    assert diagnostics["escalations"][0]["reason"] == "tier1_gate"
    assert "2:projected" in diagnostics["stages"]
    assert result.tier_used == "2" and result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True


def test_route_tier1_template() -> None:
    """A guess that matches a template, alone, takes Tier 1."""
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues")
    result = route_surrogate(router)
    assert result.tier_used == "1" and result.converged and result.irc_verified
    assert result.diagnostics["irc"]["irc_reaction_match"] == "unchecked"


def test_route_tier15_reactant_product() -> None:
    """Reactant and product with no template take Tier 1.5."""
    router = UniversalTSRouter(
        cores=CoreTable.empty(), priors=surrogate_priors(), irc_mode="eigenvalues"
    )
    result = route_surrogate(router, reactant=surrogate.reactant(), product=compact_product())
    assert result.diagnostics["stages"] == ["1.5"]
    assert result.tier_used == "1.5" and result.method_used == "tier15_subspace_2n"
    assert result.converged and result.irc_verified
    assert result.diagnostics["irc"]["irc_reaction_match"] is True
    assert result.diagnostics["seed"]["stop_reason"] == "seeded"


def test_route_tier2_active_primitives() -> None:
    """Active primitives alone take Tier 2."""
    router = UniversalTSRouter(cores=CoreTable.empty(), irc_mode="eigenvalues")
    result = route_surrogate(router, start=surrogate.saddle_start(), active_primitives=SIDES)
    assert result.diagnostics["stages"] == ["2:direct"]
    assert result.tier_used == "2" and result.converged and result.irc_verified


def test_route_tier3_guess_only() -> None:
    """A bare guess near the H3 saddle takes Tier 3."""
    r = LEPS_SADDLE_R_ANG
    x = np.array([-r - 0.05, 0, 0, 0, 0, 0, r - 0.03, 0, 0], float)
    result = UniversalTSRouter().route(leps_state(x), LEPSCalculator())
    assert result.diagnostics["stages"] == ["3"]
    assert result.tier_used == "3" and result.method_used == "lanczos_rfo"
    assert result.converged and result.irc_verified
