"""US-003: the covalent radii and the named thresholds."""

import math

import pytest

from eta_tsopt.coords import constants
from eta_tsopt.elements import ELEMENT_SYMBOLS

SPOT_RADII = {
    "H": 0.32,
    "He": 0.46,
    "Li": 1.33,
    "C": 0.75,
    "N": 0.71,
    "O": 0.63,
    "F": 0.64,
    "Si": 1.16,
    "P": 1.11,
    "S": 1.03,
    "Cl": 0.99,
    "Br": 1.14,
    "I": 1.33,
}


@pytest.mark.parametrize(("symbol", "radius"), SPOT_RADII.items())
def test_spot_radius(symbol, radius):
    """The 13 spot values are exact."""
    assert constants.COVALENT_RADII_ANG[symbol] == radius


def test_every_element_has_a_radius():
    """118 entries, one per element, all positive."""
    assert tuple(constants.COVALENT_RADII_ANG) == ELEMENT_SYMBOLS
    assert len(constants.COVALENT_RADII_ANG) == 118
    assert all(radius > 0 for radius in constants.COVALENT_RADII_ANG.values())


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DISTANCE_CUTOFF_FACTOR", 2.4),
        ("COVALENT_FACTOR", 1.30),
        ("MORSE_ALPHA", 1.7),
        ("LINEAR_ANGLE_DEG", 175.0),
        ("ANGLE_WEIGHT", 0.5),
        ("LINEAR_BEND_WEIGHT", 0.5),
        ("DIHEDRAL_WEIGHT", 0.25),
        ("SVD_CUTOFF", 1e-6),
        ("BT_TOL", 1e-6),
        ("BT_MAX_ITER", 25),
        ("BT_DIVERGE_FACTOR", 10.0),
        ("ENFORCE_TOL", 1e-8),
        ("ENFORCE_MAX_ITER", 25),
        ("K_FD_STEP", 1e-5),
        ("LINEAR_INERTIA_RATIO", 1e-4),
    ],
)
def test_threshold(name, value):
    """The thresholds of US-003."""
    assert getattr(constants, name) == value


def test_join_weight_floor():
    """The floor is the Morse weight of a distance at its own cut-off."""
    assert constants.JOIN_WEIGHT_FLOOR == pytest.approx(0.0925506, abs=1e-7)
    assert constants.JOIN_WEIGHT_FLOOR == math.exp(
        -constants.MORSE_ALPHA * (constants.DISTANCE_CUTOFF_FACTOR - 1.0)
    )
