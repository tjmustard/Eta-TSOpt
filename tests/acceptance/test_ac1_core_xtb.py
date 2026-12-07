"""AC1 on GFN2-xTB: the shipped Diels-Alder core on isoprene + ethylene, the v0.6.0 hard gate.

The router, with the shipped core table, must take this substituted substrate through Tier 1 with
no escalation to a converged, IRC-verified, reaction-matched TS (TJ's F10-A: never downgraded, and
nothing is tuned to make it pass).

The test needs a real xtb binary: with ``ETA_TSOPT_REQUIRE_XTB=1`` a missing xtb is a failure,
otherwise the test skips. A skipped run is not AC1 evidence. It lives outside ``tests/unit``, so
``pytest tests/unit`` never collects it.
"""

import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt.calculators.xtb_cli import XTBCliCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.library import CoreTable
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.router.universal import UniversalTSRouter
from eta_tsopt.types import Molecule, TSResult

DATA = Path(__file__).resolve().parents[1] / "data" / "isoprene_ethylene"
DA_ID = "diels_alder_c6_4plus2_v1"


def _read_xyz(path: Path) -> tuple[list[str], NDArray[np.float64]]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _xtb_version(calculator: XTBCliCalculator) -> str:
    completed = subprocess.run(
        [str(calculator.binary), "--version"], capture_output=True, text=True, timeout=60
    )
    for line in completed.stdout.splitlines():
        if "xtb version" in line:
            return line.split("xtb version")[1].split()[0]
    return "unknown"


@pytest.mark.acceptance_xtb
def test_ac1_core_gfn2(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC1: Tier 1, no escalation, converged, IRC-verified, the caller's reaction."""
    try:
        calculator = XTBCliCalculator()
    except CalculatorUnavailableError as error:
        if os.environ.get("ETA_TSOPT_REQUIRE_XTB") == "1":
            pytest.fail("AC1 requires xtb (ETA_TSOPT_REQUIRE_XTB=1): " + str(error))
        pytest.skip(str(error))
    assert DA_ID in [t.template_id for t in CoreTable.load_shipped().templates], (
        "no shipped DA core"
    )

    # The P-RFO call count is not in the router's result, so read it off the optimiser.
    prfo: list[TSResult] = []
    optimize = GeodesicPRFOOptimizer.optimize

    def _spy(self: GeodesicPRFOOptimizer, *args: Any, **kwargs: Any) -> TSResult:
        prfo.append(optimize(self, *args, **kwargs))
        return prfo[-1]

    monkeypatch.setattr(GeodesicPRFOOptimizer, "optimize", _spy)

    symbols, x_r = _read_xyz(DATA / "reactant.xyz")
    _, x_p = _read_xyz(DATA / "product.xyz")
    molecule = Molecule(symbols=symbols, coordinates=x_r.tolist(), charge=0, spin_multiplicity=1)
    result = UniversalTSRouter().route(molecule, calculator, reactant=x_r, product=x_p)

    diagnostics = result.diagnostics
    projection = diagnostics.get("projection", {})
    print(
        f"AC1gfn2 template={projection.get('template_id')} "
        f"fit_rmsd={projection.get('fit_rmsd')} core_rmsd={projection.get('core_rmsd')} "
        f"relax={projection.get('relax_converged')} gate_norm={projection.get('gate_norm')} "
        f"prfo_grad={prfo[0].n_grad_calls if prfo else None} "
        f"core_rmsd_after_prfo={projection.get('core_rmsd_after_prfo')} "
        f"irc={result.irc_verified} match={diagnostics['irc']['irc_reaction_match']} "
        f"grad={result.n_grad_calls} hess={result.n_hess_calls} xtb={_xtb_version(calculator)}"
    )
    print(f"AC1gfn2-escalations {diagnostics['escalations']} tier={result.tier_used}")

    assert result.tier_used == "1"
    assert diagnostics["escalations"] == []
    assert result.converged and result.irc_verified
    assert diagnostics["irc"]["irc_reaction_match"] is True
    assert projection["relax_converged"] and projection["core_rmsd"] < 0.01
    assert projection["template_id"] == DA_ID
