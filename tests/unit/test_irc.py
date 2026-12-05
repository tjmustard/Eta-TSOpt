"""US-006 and US-007: rigid modes, alignment, the mode check, the report and ``attach``."""

from types import SimpleNamespace

import numpy as np
import pytest
from rdkit import Chem

from eta_tsopt import CalculatorRunError
from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_SADDLES, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates
from eta_tsopt.opt import (
    FMAX_SURFACE,
    GeodesicMinimizer,
    GeodesicPRFOOptimizer,
    IRCVerifier,
    Objective,
)
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, kabsch_rmsd, rigid_mode_basis
from eta_tsopt.units import BOHR_ANGSTROM

WATER = np.array([0.0, 0.0, 0.117, 0.0, 0.757, -0.469, 0.0, -0.757, -0.469])
CO2 = np.array([-1.16, 0.0, 0.0, 0.0, 0.0, 0.0, 1.16, 0.0, 0.0])
SADDLE = np.array([*MB_SADDLES[0], 0.0])


class Quadratic:
    """One particle on ``sum(k x^2) / 2`` (Hartree, Angstrom)."""

    def __init__(self, *curvatures):
        """Set the three curvatures."""
        self.k = np.array(curvatures, dtype=np.float64)

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate the surface."""
        x = state.coords_array().ravel()
        return SimpleNamespace(
            energy_hartree=0.5 * float(self.k @ x**2),
            forces_hartree_per_bohr=-(self.k * x).reshape(1, 3) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=np.diag(self.k) * BOHR_ANGSTROM**2 if hessian else None,
        )


class Broken(MullerBrownCalculator):
    """A calculator that always fails."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Raise."""
        raise CalculatorRunError("boom")


def minimizer():
    """A short relaxation on one particle."""
    coords = CartesianCoordinates(1, project_rigid=False)
    return GeodesicMinimizer(coords, fmax=FMAX_SURFACE, max_steps=50)


def objective_of(calculator):
    """Bind a one-particle calculator."""
    return Objective(calculator, muller_brown_state(0.0, 0.0))


def verifier(mode="eigenvalues", **settings):
    """A verifier for one particle with nothing projected."""
    return IRCVerifier(minimizer, mode=mode, rigid_modes="none", **settings)


def test_wavenumber_constant():
    """US-006: the conversion from CODATA 2018."""
    assert CM1_PER_SQRT_EH_ANG2_AMU == pytest.approx(2720.23, abs=0.01)


@pytest.mark.parametrize(
    "x, masses, rigid_modes, k",
    [
        (np.zeros(3), [1.0], "auto", 3),
        (CO2, [16.0, 12.0, 16.0], "auto", 5),
        (WATER, [16.0, 1.0, 1.0], "auto", 6),
        (WATER, [16.0, 1.0, 1.0], "none", 0),
    ],
)
def test_rigid_mode_basis(x, masses, rigid_modes, k):
    """US-006: the number of rigid modes, orthonormal."""
    basis = rigid_mode_basis(x, masses, rigid_modes)
    assert basis.shape == (x.size, k)
    np.testing.assert_allclose(basis.T @ basis, np.eye(k), rtol=0, atol=1e-12)


def test_kabsch_rmsd():
    """A rotated, translated copy matches; a mirror image does not."""
    a = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.5, 0.0], [0.0, 0.0, 2.0]])
    c, s = np.cos(0.7), np.sin(0.7)
    rotation = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    assert kabsch_rmsd(a, a @ rotation.T + [1.0, -2.0, 3.0]) < 1e-12
    assert kabsch_rmsd(a, a * [1.0, 1.0, -1.0]) > 0.1


def test_default_masses_are_most_common_isotopes():
    """US-006: the RDKit H mass sets the frequency."""
    mass = Chem.GetPeriodicTable().GetMostCommonIsotopeMass("H")
    assert mass == pytest.approx(1.007825, abs=1e-6)
    report = verifier("frequencies").verify(objective_of(Quadratic(-1.0, 2.0, 3.0)), np.zeros(3))
    assert report.masses_source == "rdkit-most-common-isotope"
    assert report.imaginary_freq_cm1 == pytest.approx(-CM1_PER_SQRT_EH_ANG2_AMU / np.sqrt(mass))


def test_explicit_masses():
    """US-006: given masses are used, and recorded as given."""
    objective = objective_of(Quadratic(-1.0, 2.0, 3.0))
    report = verifier("frequencies", masses=[4.0]).verify(objective, np.zeros(3))
    assert report.masses_source == "argument"
    assert report.imaginary_freq_cm1 == pytest.approx(-CM1_PER_SQRT_EH_ANG2_AMU / 2.0)
    assert report.eigenvalues is None
    assert len(report.frequencies_cm1) == 3


def test_wrong_length_masses():
    """US-006: one mass per atom."""
    with pytest.raises(ValueError, match="masses"):
        verifier(masses=[1.0, 1.0]).verify(objective_of(Quadratic(-1.0, 2.0, 3.0)), np.zeros(3))


@pytest.mark.parametrize(
    "settings",
    [{"mode": "other"}, {"rigid_modes": "some"}, {"masses": [0.0]}, {"masses": [-1.0]}],
)
def test_argument_validation(settings):
    """US-006: anything else raises."""
    with pytest.raises(ValueError):
        IRCVerifier(minimizer, **{"mode": "eigenvalues", **settings})


def test_two_negative_modes_fail_the_mode_check():
    """US-006: no relaxation is run."""
    report = verifier().verify(objective_of(Quadratic(-1.0, -2.0, 3.0)), np.zeros(3))
    assert report.mode_check is False
    assert report.n_below_cutoff == 2
    assert report.forward is None and report.backward is None
    assert report.distinct is False and report.rmsd_endpoints is None
    assert report.irc_verified is False
    assert (report.n_grad_calls, report.n_hess_calls) == (0, 1)


def test_one_negative_mode_passes_the_mode_check():
    """US-006: both sides are relaxed; on an unbounded surface they do not converge."""
    report = verifier().verify(objective_of(Quadratic(-1.0, 2.0, 3.0)), np.zeros(3))
    assert report.mode_check is True
    assert report.eigenvalues == pytest.approx((-1.0, 2.0, 3.0))
    assert report.imaginary_freq_cm1 is None and report.frequencies_cm1 is None
    assert report.forward is not None and report.backward is not None
    assert report.irc_verified is False


def test_calculator_error_is_reported():
    """US-006: ``verify`` does not raise."""
    report = verifier().verify(objective_of(Broken()), np.zeros(3))
    assert report.irc_verified is False
    assert "boom" in report.error
    assert report.energy_ts_eh is None
    assert report.forward is None


def test_attach():
    """US-007: the verdict lands in a copy; the input is unchanged."""
    objective = objective_of(MullerBrownCalculator())
    optimizer = GeodesicPRFOOptimizer(CartesianCoordinates(1, False), fmax=FMAX_SURFACE)
    result = optimizer.optimize(objective, SADDLE + [0.15, 0.0, 0.0])
    before = result.model_dump()
    x = result.ts_molecule.coords_array().ravel()
    report = verifier().verify(objective, x)
    attached = IRCVerifier.attach(result, report)

    assert attached.irc_verified is True
    assert attached.imaginary_freq_cm1 is None
    assert attached.diagnostics["masses_source"] == "rdkit-most-common-isotope"
    assert attached.diagnostics["irc"]["irc_verified"] is True
    assert attached.diagnostics["irc"]["n_hess_calls"] == 1
    assert "forward" not in attached.diagnostics["irc"]
    assert attached.diagnostics["stop_reason"] == "converged"
    assert result.model_dump() == before

    frequencies = verifier("frequencies").verify(objective, x)
    assert IRCVerifier.attach(result, frequencies).imaginary_freq_cm1 < 0.0
    assert result.model_dump() == before
