"""AC3 (OPR.0.4.0.3): B1 finds the collinear LEPS saddle blind and verifies it by IRC.

The two minima are relaxed from collinear starts; nothing starts from a bent geometry.
"""

import numpy as np
import pytest

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import LEPS_SADDLE_R_ANG, leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.opt import FMAX_PHYSICAL, GeodesicMinimizer, IRCVerifier, Objective, find_ts_b1


def _internals() -> GeodesicInternals:
    return GeodesicInternals(["H"] * 3)


def _bonds(x: object) -> tuple[float, float, float]:
    """Return r_AB, r_BC (Angstrom) and the A-B-C angle (degrees)."""
    a, b, c = np.asarray(x).reshape(3, 3)
    u, v = a - b, c - b
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(u, v)), u @ v))
    return float(np.linalg.norm(u)), float(np.linalg.norm(v)), float(angle)


def _relaxed(r1: float, r2: float) -> np.ndarray:
    x0 = np.array([0, 0, 0, r1, 0, 0, r1 + r2, 0, 0], dtype=np.float64)
    result = GeodesicMinimizer(_internals(), fmax=FMAX_PHYSICAL).minimize(
        Objective(LEPSCalculator(), leps_state(x0)), x0
    )
    assert result.converged
    return np.array(result.x, dtype=np.float64)


def test_ac3_b1_finds_leps_saddle_and_irc() -> None:
    """AC3: B1 finds the collinear LEPS saddle blind, and the IRC joins H2 + H on both sides."""
    x_r, x_p = _relaxed(0.742, 2.0), _relaxed(2.0, 0.742)
    result = find_ts_b1(LEPSCalculator(), leps_state(x_r), x_r, x_p, coords_factory=_internals)
    idpp, neb = result.diagnostics["idpp"], result.diagnostics["neb"]

    assert idpp["method"] == "band"
    assert idpp["band_converged"]
    assert neb["converged"], neb
    ci = _bonds(neb["climbing_coords"])
    ci_dev = max(abs(ci[0] - LEPS_SADDLE_R_ANG), abs(ci[1] - LEPS_SADDLE_R_ANG))
    assert ci_dev <= 0.02

    assert result.converged, result.diagnostics
    r_ab, r_bc, angle = _bonds(result.ts_molecule.coords_array().ravel())
    ts_dev = max(abs(r_ab - LEPS_SADDLE_R_ANG), abs(r_bc - LEPS_SADDLE_R_ANG))
    assert r_ab == pytest.approx(0.915613, abs=5e-3)
    assert r_bc == pytest.approx(0.915613, abs=5e-3)
    assert angle > 178.0
    assert result.irc_verified
    assert result.n_hess_calls >= 1

    irc = result.diagnostics["irc"]
    assert irc["irc_verified"]
    assert -1700.0 <= result.imaginary_freq_cm1 <= -1450.0  # type: ignore[operator]

    # The IRC ends are not in the scalar diagnostics, so verify the saddle once more for them.
    report = IRCVerifier(
        lambda: GeodesicMinimizer(_internals(), fmax=FMAX_PHYSICAL), mode="frequencies"
    ).verify(
        Objective(LEPSCalculator(), leps_state(x_r)),
        result.ts_molecule.coords_array().ravel(),
    )
    ends = sorted(_bonds(side.x)[:2] for side in (report.forward, report.backward))  # type: ignore[union-attr]
    (kept_ab, lost_c), (lost_a, kept_bc) = ends
    assert kept_ab == pytest.approx(0.742, abs=5e-3)
    assert lost_c > 1.5
    assert kept_bc == pytest.approx(0.742, abs=5e-3)
    assert lost_a > 1.5

    print(
        f"AC3 idpp={idpp['method']} neb=converged ci_dev={ci_dev:.2e} ts_dev={ts_dev:.2e} "
        f"angle={angle:.2f} irc=True freq={result.imaginary_freq_cm1:.1f} "
        f"n_grad={result.n_grad_calls} n_hess={result.n_hess_calls}"
    )
