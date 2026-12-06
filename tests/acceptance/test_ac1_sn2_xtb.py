"""AC1 (TJ Q2 B): Cl- + CH3Cl on GFN2-xTB, the v0.3.0 release gate.

A relaxed 2N probe over the two C-Cl bonds from a pinned symmetric start must put ``v_min`` within
5 degrees of (1, -1)/sqrt(2), the asymmetric stretch. The test needs a real xtb binary: with
``ETA_TSOPT_REQUIRE_XTB=1`` a missing xtb is a failure, otherwise the test skips. A skipped run is
not AC1 evidence. It lives outside ``tests/unit``, so ``pytest tests/unit`` never collects it.
"""

import math
import os
import subprocess

import numpy as np
import pytest

from eta_tsopt.calculators.xtb_cli import XTBCliCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.opt.objective import Objective
from eta_tsopt.probe.subspace_2n import Subspace2NProber
from eta_tsopt.types import InternalPrimitive, Molecule

ANGLE_LIMIT_DEG = 5.0

# GFN2 constrained relaxation at r(C-Cl) = 2.19 A, pinned from resolve's prototype (Angstrom).
START = [
    [0.0, 0.0, 0.0],
    [0.0, 0.0, -2.19],
    [0.0, 0.0, 2.19],
    [1.068604, 0.0, 0.0],
    [-0.534302, 0.925438, 0.0],
    [-0.534302, -0.925438, 0.0],
]


def _xtb_version(calculator: XTBCliCalculator) -> str:
    """First ``--version`` line of the binary that mentions a version, stripped."""
    completed = subprocess.run(
        [str(calculator.binary), "--version"], capture_output=True, text=True, timeout=60
    )
    for line in completed.stdout.splitlines():
        if "version" in line:
            return line.strip()
    return "unknown"


@pytest.mark.acceptance_xtb
def test_ac1_sn2_gfn2():
    """AC1: the relaxed probe finds the asymmetric stretch at the symmetric Cl-CH3-Cl start."""
    try:
        calculator = XTBCliCalculator()
    except CalculatorUnavailableError as error:
        if os.environ.get("ETA_TSOPT_REQUIRE_XTB") == "1":
            pytest.fail("AC1 requires xtb (ETA_TSOPT_REQUIRE_XTB=1): " + str(error))
        pytest.skip(str(error))
    molecule = Molecule(
        symbols=["C", "Cl", "Cl", "H", "H", "H"],
        coordinates=START,
        charge=-1,
        spin_multiplicity=1,
    )
    active = [
        InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0),
        InternalPrimitive(kind="bond", atoms=(0, 2), weight=1.0),
    ]
    x0 = np.array(START, dtype=np.float64).reshape(-1)
    result = Subspace2NProber(mode="relaxed").probe(Objective(calculator, molecule), x0, active)

    assert result.v_min is not None
    assert result.eigenvalues is not None
    target = np.array([1.0, -1.0]) / math.sqrt(2.0)
    overlap = min(1.0, abs(float(np.dot(result.v_min, target))))
    angle = math.degrees(math.acos(overlap))
    print(
        f"AC1 xtb={_xtb_version(calculator)} angle_deg={angle:.4f} "
        f"eigenvalues={result.eigenvalues[0]:.6f},{result.eigenvalues[1]:.6f} "
        f"decision={result.decision} n_grad_calls={result.n_grad_calls} "
        f"margin={result.diagnostics['decision_margin']:.3g}"
    )

    assert result.converged
    assert result.decision == "prfo_jump"
    assert angle <= ANGLE_LIMIT_DEG
    assert result.diagnostics["slip_alignment"] == "no_heavy_spectators"
