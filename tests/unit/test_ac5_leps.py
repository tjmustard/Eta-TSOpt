"""US-009 (AC5): the bent H3 start reaches the collinear LEPS saddle in geodesic internals."""

import numpy as np
import pytest

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.opt import (
    FMAX_PHYSICAL,
    GeodesicMinimizer,
    GeodesicPRFOOptimizer,
    IRCVerifier,
    Objective,
)

THETA = np.radians(150.0)
START = np.array([-0.80, 0.0, 0.0, 0.0, 0.0, 0.0, -1.10 * np.cos(THETA), 1.10 * np.sin(THETA), 0.0])


def internals():
    """Fresh geodesic internals for H3."""
    return GeodesicInternals(["H", "H", "H"])


def geometry(x):
    """Return r_AB, r_BC (Angstrom) and the A-B-C angle (degrees)."""
    a, b, c = np.asarray(x).reshape(3, 3)
    u, v = a - b, c - b
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(u, v)), u @ v))
    return float(np.linalg.norm(u)), float(np.linalg.norm(v)), float(angle)


def test_leps_saddle_and_irc():
    """AC5: the saddle is found well-conditioned, and it joins H2 + H on opposite sides."""
    objective = Objective(LEPSCalculator(), leps_state(START))
    optimizer = GeodesicPRFOOptimizer(internals(), fmax=FMAX_PHYSICAL, max_steps=100)
    result = optimizer.optimize(objective, START)
    x = result.ts_molecule.coords_array().ravel()
    r_ab, r_bc, angle = geometry(x)

    assert result.converged, result.diagnostics
    assert r_ab == pytest.approx(0.915613, abs=5e-3)
    assert r_bc == pytest.approx(0.915613, abs=5e-3)
    assert angle > 178.0
    assert min(result.diagnostics["min_singular_value"]) >= 1e-3

    verifier = IRCVerifier(
        lambda: GeodesicMinimizer(internals(), fmax=FMAX_PHYSICAL), mode="frequencies"
    )
    report = verifier.verify(objective, x)
    assert report.irc_verified, report
    assert report.masses_source == "rdkit-most-common-isotope"
    assert sum(nu < -50.0 for nu in report.frequencies_cm1) == 1
    assert -1700.0 <= report.imaginary_freq_cm1 <= -1450.0

    # (r_AB, r_BC) of each end; sorting puts the end that kept the A-B molecule first.
    ends = sorted(geometry(side.x)[:2] for side in (report.forward, report.backward))
    (kept_ab, lost_c), (lost_a, kept_bc) = ends
    assert kept_ab == pytest.approx(0.742, abs=5e-3)
    assert lost_c > 1.5
    assert kept_bc == pytest.approx(0.742, abs=5e-3)
    assert lost_a > 1.5
    print(
        f"steps={result.diagnostics['n_steps']} n_grad_calls={result.n_grad_calls} "
        f"n_hess_calls={result.n_hess_calls} n_rejected={result.diagnostics['n_rejected']} "
        f"r_AB={r_ab:.4f} r_BC={r_bc:.4f} angle={angle:.2f} "
        f"min_singular_value={min(result.diagnostics['min_singular_value']):.4f} "
        f"frequency={report.imaginary_freq_cm1:.1f} ends={ends}"
    )
