"""US-001..US-005: the handoff's acceptance criteria AC1 to AC3, as bracket properties."""

from collections.abc import Callable
from functools import cache
from types import SimpleNamespace

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt import InternalPrimitive, Molecule
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import LEPS_SADDLE_R_ANG, leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.opt import FMAX_PHYSICAL, GeodesicPRFOOptimizer, Objective
from eta_tsopt.scan import BracketedBisectionScanner, CartesianSingleCoordScanner, ScanResult
from eta_tsopt.units import BOHR_ANGSTROM

Vector = NDArray[np.float64]
Profile = tuple[Callable[[float], float], Callable[[float], float]]


def bond(i: int, j: int) -> InternalPrimitive:
    """Return the active bond primitive of atoms i and j."""
    return InternalPrimitive(kind="bond", atoms=(i, j), weight=1.0)


def summary(label: str, result: ScanResult) -> None:
    """Print one line per scan for the audit to quote."""
    print(
        f"{label}: stop={result.stop_reason} best={result.best_displacement:.6f} "
        f"bracket={result.bracket} cutoff={result.step_cutoff:.9f} "
        f"final_step={result.final_step:.9f} n_records={len(result.records)} "
        f"n_grad_calls={result.n_grad_calls}"
    )


def assert_brackets(result: ScanResult, s_star: float) -> None:
    """Assert a converged scan whose bracket strictly contains the peak."""
    assert result.converged, result.diagnostics
    lower, upper = result.bracket
    assert lower is not None and upper is not None
    assert lower < s_star < upper
    assert result.final_step <= result.step_cutoff


# AC1: LEPS H3, light and Pt-Cl masses, A2, then P-RFO.

AC1_MASSES = {"light": (1.0, 1.0, 1.0), "heavy": (195.0, 35.45, 195.0)}
AC1_S_STAR = (LEPS_SADDLE_R_ANG - 0.80) * np.sqrt(2.0)


def ac1_start() -> Vector:
    """Return the bent H3 start with r_AB + r_BC twice the saddle bond length."""
    theta = np.radians(150.0)
    r_bc = 1.031226
    return np.array(
        [-0.80, 0.0, 0.0, 0.0, 0.0, 0.0, -r_bc * np.cos(theta), r_bc * np.sin(theta), 0.0]
    )


@cache
def ac1_scan(label: str) -> ScanResult:
    """Run the AC1 scan once per mass set."""
    x0 = ac1_start()
    result = BracketedBisectionScanner().scan(
        Objective(LEPSCalculator(), leps_state(x0)),
        x0,
        [bond(0, 1), bond(1, 2)],
        (1.0, -1.0),
        masses=AC1_MASSES[label],
    )
    summary(f"AC1 {label} A2", result)
    return result


def test_ac1_cutoff_shrinks_with_mass() -> None:
    """AC1(a): the light cutoff is more than three times the Pt-Cl one."""
    assert ac1_scan("light").step_cutoff / ac1_scan("heavy").step_cutoff > 3.0


@pytest.mark.parametrize("label", list(AC1_MASSES))
def test_ac1_bracket_then_prfo(label: str) -> None:
    """AC1(b, c): the scan brackets the saddle and P-RFO finishes within 0.02 A of it."""
    result = ac1_scan(label)
    assert_brackets(result, AC1_S_STAR)
    assert all(r.relax_converged for r in result.records if r.outcome != "wall")

    x_best = result.best_coords
    ts = GeodesicPRFOOptimizer(
        GeodesicInternals(["H", "H", "H"]), fmax=FMAX_PHYSICAL, max_steps=100
    ).optimize(Objective(LEPSCalculator(), leps_state(x_best)), x_best)
    assert ts.converged, ts.diagnostics
    a, b, c = ts.ts_molecule.coords_array().reshape(3, 3)
    r_ab, r_bc = float(np.linalg.norm(a - b)), float(np.linalg.norm(c - b))
    print(f"AC1 {label} P-RFO: r_AB={r_ab:.6f} r_BC={r_bc:.6f}")
    assert r_ab == pytest.approx(0.915613, abs=0.02)
    assert r_bc == pytest.approx(0.915613, abs=0.02)


# AC2 and AC3: a C, C, H surface whose relaxed profile along r01 is exactly f.


def valley_f(r: float) -> float:
    """AC2 profile: a pre-reactive well below a narrow barrier."""
    return float(
        -0.03 * np.exp(-(((r - 1.90) / 0.20) ** 2)) + 0.05 * np.exp(-(((r - 2.15) / 0.08) ** 2))
    )


def valley_df(r: float) -> float:
    """Derivative of the AC2 profile."""
    well = -0.03 * np.exp(-(((r - 1.90) / 0.20) ** 2)) * (-2.0 * (r - 1.90) / 0.20**2)
    peak = 0.05 * np.exp(-(((r - 2.15) / 0.08) ** 2)) * (-2.0 * (r - 2.15) / 0.08**2)
    return float(well + peak)


def morse_f(r: float) -> float:
    """AC3 profile: a Morse curve that rises through the wall threshold."""
    return float(0.13 * (1.0 - np.exp(-2.0 * (r - 1.54))) ** 2)


def morse_df(r: float) -> float:
    """Derivative of the AC3 profile."""
    decay = np.exp(-2.0 * (r - 1.54))
    return float(0.13 * 2.0 * (1.0 - decay) * 2.0 * decay)


VALLEY: Profile = (valley_f, valley_df)
MORSE: Profile = (morse_f, morse_df)


class ProfileCCH:
    """E = f(r01) + 0.25 (r12 - 1.09)^2 Eh with analytic forces."""

    def __init__(self, profile: Profile) -> None:
        """Keep the profile and its derivative."""
        self.f, self.df = profile

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> SimpleNamespace:
        """Return the energy and analytic forces."""
        r = state.coords_array()
        u, v = r[1] - r[0], r[2] - r[1]
        a, b = float(np.linalg.norm(u)), float(np.linalg.norm(v))
        g_a = self.df(a) * u / a
        g_b = 0.5 * (b - 1.09) * v / b
        gradient = np.array([-g_a, g_a - g_b, g_b])
        return SimpleNamespace(
            energy_hartree=self.f(a) + 0.25 * (b - 1.09) ** 2,
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


def scan_cch(scanner: str, profile: Profile, r0: float) -> ScanResult:
    """Scan the C0-C1 bond of the test surface from r0 with A1 or A2."""
    theta = np.radians(70.0)
    x0 = np.array(
        [0.0, 0.0, 0.0, r0, 0.0, 0.0, r0 + 1.15 * np.cos(theta), 1.15 * np.sin(theta), 0.0]
    )
    template = Molecule(
        symbols=["C", "C", "H"],
        coordinates=x0.reshape(3, 3).tolist(),
        charge=0,
        spin_multiplicity=2,
    )
    objective = Objective(ProfileCCH(profile), template)
    if scanner == "A1":
        return CartesianSingleCoordScanner().scan(objective, x0, (0, 1))
    return BracketedBisectionScanner().scan(objective, x0, [bond(0, 1)], (1.0,))


def valley_peak() -> float:
    """Return r*, the root of the AC2 derivative in [2.05, 2.25], by bisection."""
    low, high = 2.05, 2.25
    assert valley_df(low) > 0.0 > valley_df(high)
    while high - low > 1e-12:
        mid = 0.5 * (low + high)
        if valley_df(mid) > 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


@pytest.mark.parametrize("scanner", ["A1", "A2"])
def test_ac2_pre_reactive_valley(scanner: str) -> None:
    """AC2: the scan walks down the valley without turning and brackets the barrier."""
    r_star = valley_peak()
    assert r_star == pytest.approx(2.1548418, abs=1e-6)
    result = scan_cch(scanner, VALLEY, 1.50)
    summary(f"AC2 {scanner}", result)

    for record in result.records[1:3]:
        assert (record.outcome, record.phase, record.direction) == ("downhill", "valley_climb", 1)
    first_uphill = next(i for i, r in enumerate(result.records) if r.outcome == "uphill")
    # Record 0 is the start, not a step: its step_size is 0.0 by definition.
    for record in result.records[1:first_uphill]:
        assert record.direction == 1
        assert record.step_size >= result.diagnostics["initial_step"]
    assert_brackets(result, r_star - 1.50)


@pytest.mark.parametrize("scanner", ["A1", "A2"])
def test_ac3_dissociation_wall(scanner: str) -> None:
    """AC3: the wall stops the stretch and bounds the bracket from above."""
    result = scan_cch(scanner, MORSE, 1.70)
    summary(f"AC3 {scanner}", result)

    walls = [r for r in result.records if r.outcome == "wall"]
    assert walls
    assert all(r.active_values[0] > 2.325 for r in walls)
    assert all(r.active_values[0] <= 2.325 for r in result.records if r.outcome != "wall")
    best = result.records[result.best_index]
    assert best.outcome != "wall"
    assert best.active_values[0] <= 2.325

    assert result.converged, result.diagnostics
    assert result.bracket[1] in {r.displacement for r in walls}
    assert result.final_step <= result.step_cutoff


def test_displacement_limit() -> None:
    """US-004: from further back the same Morse hits max_total_disp before the wall."""
    result = scan_cch("A2", MORSE, 1.50)
    summary("US-004 A2", result)
    assert result.stop_reason == "displacement_limit", result.diagnostics
    assert not result.converged
    assert result.best_displacement <= 0.85
