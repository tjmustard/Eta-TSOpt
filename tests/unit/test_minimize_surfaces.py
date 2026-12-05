"""US-009: minimisations with known answers."""

from itertools import combinations
from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt import InternalPrimitive, Molecule
from eta_tsopt.calculators import LEPSCalculator, MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_MINIMA, leps_state, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates, GeodesicInternals
from eta_tsopt.opt import FMAX_PHYSICAL, FMAX_SURFACE, GeodesicMinimizer, Objective
from eta_tsopt.units import BOHR_ANGSTROM

THETA_0 = np.radians(104.5)


def minimize_mb(calculator, start):
    """Minimise a Müller-Brown calculator from a flat start."""
    objective = Objective(calculator, muller_brown_state(0.0, 0.0))
    minimizer = GeodesicMinimizer(CartesianCoordinates(1, False), fmax=FMAX_SURFACE)
    return minimizer.minimize(objective, start)


@pytest.mark.parametrize("offset", [(0.10, 0.10), (-0.10, -0.05)])
@pytest.mark.parametrize("minimum", MB_MINIMA)
def test_muller_brown_minima(minimum, offset):
    """Each tabulated minimum is recovered from two offsets."""
    start = np.array([minimum[0] + offset[0], minimum[1] + offset[1], 0.0])
    result = minimize_mb(MullerBrownCalculator(), start)
    assert result.converged, result.diagnostics
    assert result.diagnostics["n_steps"] <= 200
    np.testing.assert_allclose(result.x, [*minimum, 0.0], rtol=0, atol=1e-3)


def pair_distances(x):
    """Return the three pair distances, shortest first."""
    r = x.reshape(3, 3)
    return sorted(np.linalg.norm(r[i] - r[j]) for i, j in combinations(range(3), 2))


def test_leps_relaxes_to_h2_plus_h():
    """A bent H3 on LEPS ends as a molecule and a distant atom."""
    theta = np.radians(150.0)
    x0 = np.array(
        [-0.80, 0.0, 0.0, 0.0, 0.0, 0.0, -1.10 * np.cos(theta), 1.10 * np.sin(theta), 0.0]
    )
    objective = Objective(LEPSCalculator(), leps_state(x0))
    start_energy = objective.at(x0).energy_eh
    minimizer = GeodesicMinimizer(GeodesicInternals(["H", "H", "H"]), fmax=FMAX_PHYSICAL)
    result = minimizer.minimize(objective, x0)
    assert result.converged, result.diagnostics
    shortest, middle, longest = pair_distances(result.x)
    assert shortest == pytest.approx(0.742, abs=5e-3)
    assert middle > 1.5 and longest > 1.5
    assert result.energy_eh < start_energy


def bend_angle(r):
    """Return the H-O-H angle of O, H, H rows."""
    u, v = r[1] - r[0], r[2] - r[0]
    return float(np.arctan2(np.linalg.norm(np.cross(u, v)), u @ v))


class SpringWater:
    """Harmonic O-H bonds (0.5 Eh/A^2, 0.96 A) and H-O-H angle (0.2 Eh/rad^2, 104.5 deg)."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and analytic forces."""
        r = state.coords_array()
        u, v = r[1] - r[0], r[2] - r[0]
        a, b = np.linalg.norm(u), np.linalg.norm(v)
        eu, ev = u / a, v / b
        theta = bend_angle(r)
        energy = 0.25 * ((a - 0.96) ** 2 + (b - 0.96) ** 2) + 0.1 * (theta - THETA_0) ** 2
        d_theta_1 = (np.cos(theta) * eu - ev) / (a * np.sin(theta))
        d_theta_2 = (np.cos(theta) * ev - eu) / (b * np.sin(theta))
        g1 = 0.5 * (a - 0.96) * eu + 0.2 * (theta - THETA_0) * d_theta_1
        g2 = 0.5 * (b - 0.96) * ev + 0.2 * (theta - THETA_0) * d_theta_2
        gradient = np.array([-g1 - g2, g1, g2])
        return SimpleNamespace(
            energy_hartree=float(energy),
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


def test_frozen_angle_on_spring_water():
    """The bonds relax to 0.96 A while the frozen angle stays at 95 degrees."""
    theta = np.radians(95.0)
    x0 = np.array([0.0, 0.0, 0.0, 1.00, 0.0, 0.0, 0.93 * np.cos(theta), 0.93 * np.sin(theta), 0.0])
    template = Molecule(
        symbols=["O", "H", "H"],
        coordinates=x0.reshape(3, 3).tolist(),
        charge=0,
        spin_multiplicity=1,
    )
    angle = InternalPrimitive(kind="angle", atoms=(1, 0, 2), weight=1.0)
    minimizer = GeodesicMinimizer(
        GeodesicInternals(["O", "H", "H"], active_primitives=(angle,)),
        fmax=1e-6,
        frozen_primitive_indices=(0,),
    )
    result = minimizer.minimize(Objective(SpringWater(), template), x0)
    assert result.converged, result.diagnostics
    r = result.x.reshape(3, 3)
    for hydrogen in (1, 2):
        assert np.linalg.norm(r[hydrogen] - r[0]) == pytest.approx(0.96, abs=1e-4)
    deviations = result.diagnostics["frozen_max_deviation"]
    assert len(deviations) == result.diagnostics["n_steps"] - result.diagnostics["n_rejected"]
    assert deviations and max(deviations) <= 1e-8
    assert bend_angle(r) == pytest.approx(theta, abs=1e-8)


class ListEngine:
    """An Eta-RxnCat-shaped engine returning lists: Müller-Brown, written out here."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return eta's field names with list values and no Hessian."""
        x, y, z = state.coordinates[0]
        energy, gx, gy = 500.0 * z**2, 0.0, 0.0
        for A, a, b, c, x0, y0 in (
            (-200.0, -1.0, 0.0, -10.0, 1.0, 0.0),
            (-100.0, -1.0, 0.0, -10.0, 0.0, 0.5),
            (-170.0, -6.5, 11.0, -6.5, -0.5, 1.5),
            (15.0, 0.7, 0.6, 0.7, -1.0, 1.0),
        ):
            dx, dy = x - x0, y - y0
            term = A * float(np.exp(a * dx**2 + b * dx * dy + c * dy**2))
            energy += term
            gx += term * (2 * a * dx + b * dy)
            gy += term * (b * dx + 2 * c * dy)
        return SimpleNamespace(
            energy_hartree=energy,
            forces_hartree_per_bohr=[[-g * BOHR_ANGSTROM for g in (gx, gy, 1000.0 * z)]],
            hessian_hartree_per_bohr2=None,
        )


def test_eta_shaped_list_engine_finds_the_same_minimum():
    """Mission US-002: a list-returning engine drives the minimiser unchanged."""
    start = np.array([MB_MINIMA[0][0] + 0.10, MB_MINIMA[0][1] + 0.10, 0.0])
    ours = minimize_mb(MullerBrownCalculator(), start)
    theirs = minimize_mb(ListEngine(), start)
    assert ours.converged and theirs.converged
    np.testing.assert_allclose(theirs.x, ours.x, rtol=0, atol=1e-8)
