"""US-004, US-005 and US-006 for the LEPS H3 surface."""

import numpy as np
import pytest
from scipy.optimize import minimize_scalar

from eta_tsopt import CalculatorRunError, Molecule
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import LEPS_SADDLE_E_EV, LEPS_SADDLE_R_ANG, leps_state
from eta_tsopt.opt import Objective
from eta_tsopt.units import HARTREE_EV

BENT = np.array([[-0.8, 0.0, 0.0], [0.0, 0.0, 0.0], [0.95, 0.55, 0.0]])


def energy_ev(coords, calculator=None):
    """Return the LEPS energy in eV."""
    result = (calculator or LEPSCalculator()).evaluate(leps_state(coords), forces=False)
    return result.energy_hartree * HARTREE_EV


def collinear(r_ab, r_bc):
    """Return a collinear A-B-C geometry along x."""
    return np.array([[-r_ab, 0.0, 0.0], [0.0, 0.0, 0.0], [r_bc, 0.0, 0.0]])


def evaluate(coords):
    """Return energy and derivatives of the LEPS surface in Angstrom units."""
    state = leps_state(coords)
    return Objective(LEPSCalculator(), state).at(np.ravel(coords), hessian=True)


def reference_energy_ev(coords, D, alpha, r0, S):
    """The pinned formula, written out independently of the module."""
    pairs = [(0, 1), (1, 2), (0, 2)]
    decay = [np.exp(-alpha * (np.linalg.norm(coords[a] - coords[b]) - r0)) for a, b in pairs]
    q = [D / 4 * ((3 + S) * e**2 - (2 + 6 * S) * e) for e in decay]
    j = [D / 4 * ((1 + 3 * S) * e**2 - (6 + 2 * S) * e) for e in decay]
    root = np.sqrt(sum(v**2 for v in j) - j[0] * j[1] - j[1] * j[2] - j[0] * j[2])
    return (sum(q) - root) / (1 + S)


def test_defaults_and_formula():
    """Defaults and formula."""
    calculator = LEPSCalculator()
    assert (calculator.D, calculator.alpha, calculator.r0, calculator.S) == (
        4.746,
        1.942,
        0.742,
        0.18,
    )
    assert energy_ev(BENT) == pytest.approx(
        reference_energy_ev(BENT, 4.746, 1.942, 0.742, 0.18), rel=1e-12
    )


def test_parameters_are_constructor_arguments():
    """Parameters are constructor arguments."""
    parameters = {"D": 4.0, "alpha": 1.7, "r0": 0.8, "S": 0.1}
    assert energy_ev(BENT, LEPSCalculator(**parameters)) == pytest.approx(
        reference_energy_ev(BENT, **parameters), rel=1e-12
    )


def test_hessian_is_exactly_symmetric_and_records_asymmetry():
    """Hessian is exactly symmetric and records asymmetry."""
    result = LEPSCalculator().evaluate(leps_state(BENT), hessian=True)
    hessian = result.hessian_hartree_per_bohr2
    assert np.array_equal(hessian, hessian.T)
    assert 0.0 <= result.hessian_max_asymmetry < 1e-12
    assert result.hessian_method == "analytic"


def test_saddle_reference():
    """Saddle reference."""
    assert LEPS_SADDLE_R_ANG == 0.915613
    assert LEPS_SADDLE_E_EV == -4.516965
    found = minimize_scalar(
        lambda r: energy_ev(collinear(r, r)),
        bounds=(0.7, 1.3),
        method="bounded",
        options={"xatol": 1e-9},
    )
    assert found.x == pytest.approx(LEPS_SADDLE_R_ANG, abs=1e-4)
    assert found.fun == pytest.approx(LEPS_SADDLE_E_EV, abs=1e-5)


def test_saddle_has_one_negative_curvature():
    """Saddle has one negative curvature."""
    coords = collinear(LEPS_SADDLE_R_ANG, LEPS_SADDLE_R_ANG)
    hessian = evaluate(coords).hessian_eh_per_ang2
    centred = coords - coords.mean(axis=0)
    # Three translations and the two rotations of a molecule on the x axis.
    rigid = [np.tile(axis, 3) for axis in np.eye(3)]
    rigid += [np.cross(axis, centred).ravel() for axis in np.eye(3)[1:]]
    basis, _ = np.linalg.qr(np.array(rigid).T)
    projector = np.eye(9) - basis @ basis.T
    eigenvalues = np.linalg.eigvalsh(projector @ hessian @ projector)
    assert (eigenvalues < -1e-6).sum() == 1


@pytest.mark.parametrize("r_ac_sign", [1.0, -1.0])
def test_h2_plus_h_asymptote(r_ac_sign):
    """H2 plus h asymptote."""
    coords = collinear(0.742, 50.0)
    coords[0] *= r_ac_sign
    assert energy_ev(coords) == pytest.approx(-4.746, abs=1e-6)


@pytest.mark.parametrize("n_atoms", [2, 4])
def test_wrong_atom_count_is_rejected(n_atoms):
    """Wrong atom count is rejected."""
    state = Molecule(
        symbols=["H"] * n_atoms,
        coordinates=[[float(i), 0.0, 0.0] for i in range(n_atoms)],
        charge=0,
        spin_multiplicity=1,
    )
    with pytest.raises(ValueError, match="exactly 3 atoms"):
        LEPSCalculator().evaluate(state)


@pytest.mark.parametrize(
    "coords",
    [
        [[0, 0, 0], [0, 0, 0], [1, 0, 0]],
        # Three equal distances, exact in floating point: the edges of a cube corner.
        [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    ],
)
def test_undefined_derivatives_raise(coords):
    """Undefined derivatives raise."""
    with pytest.raises(CalculatorRunError, match="undefined"):
        LEPSCalculator().evaluate(leps_state(coords))


def test_energy_is_invariant_to_rigid_motion():
    """Energy is invariant to rigid motion."""
    rng = np.random.default_rng(20261205)
    for _ in range(5):
        rotation, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        rotation *= np.linalg.det(rotation)  # proper rotation
        moved = BENT @ rotation.T + rng.uniform(-3.0, 3.0, size=3)
        assert energy_ev(moved) == pytest.approx(energy_ev(BENT), abs=1e-12, rel=0)


def random_geometries(count):
    """Seeded non-collinear H3 geometries with every distance in [0.6, 3.0] Angstrom."""
    rng = np.random.default_rng(20261205)
    found = []
    while len(found) < count:
        x = rng.uniform(-1.5, 1.5, size=(3, 3))
        r = [np.linalg.norm(x[a] - x[b]) for a, b in ((0, 1), (1, 2), (0, 2))]
        area = np.linalg.norm(np.cross(x[1] - x[0], x[2] - x[0]))
        # Keep away from collinear and from the equilateral conical intersection.
        if 0.6 <= min(r) and max(r) <= 3.0 and area > 0.2 and np.ptp(r) > 0.2:
            found.append(x)
    return found


def test_derivatives_match_finite_differences():
    """Derivatives match finite differences."""
    h = 1e-5
    for coords in random_geometries(8):
        x = coords.ravel()
        value = evaluate(x.reshape(3, 3))
        plus = [evaluate((x + step).reshape(3, 3)) for step in h * np.eye(9)]
        minus = [evaluate((x - step).reshape(3, 3)) for step in h * np.eye(9)]
        fd_gradient = [(p.energy_eh - m.energy_eh) / (2 * h) for p, m in zip(plus, minus)]
        fd_hessian = [
            (p.gradient_eh_per_ang - m.gradient_eh_per_ang) / (2 * h) for p, m in zip(plus, minus)
        ]
        np.testing.assert_allclose(value.gradient_eh_per_ang, fd_gradient, rtol=1e-6, atol=1e-8)
        np.testing.assert_allclose(value.hessian_eh_per_ang2, fd_hessian, rtol=1e-6, atol=1e-8)
