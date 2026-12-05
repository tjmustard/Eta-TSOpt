"""Covalent radii and the named thresholds of the coordinate systems.

The radii are the single-bond covalent radii of P. Pyykkö and M. Atsumi, "Molecular Single-Bond
Covalent Radii for Elements 1-118", Chem. Eur. J. 2009, 15, 186-197, in Angstrom.
"""

import math
from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from eta_tsopt.elements import ELEMENT_SYMBOLS

# Picometres, index Z - 1.
_RADII_PM: Final = (
    32, 46,
    133, 102, 85, 75, 71, 63, 64, 67,
    155, 139, 126, 116, 111, 103, 99, 96,
    196, 171, 148, 136, 134, 122, 119, 116, 111, 110, 112, 118,
    124, 121, 121, 116, 114, 117,
    210, 185, 163, 154, 147, 138, 128, 125, 125, 120, 128, 136,
    142, 140, 140, 136, 133, 131,
    232, 196, 180, 163, 176, 174, 173, 172, 168, 169, 168, 167,
    166, 165, 164, 170, 162, 152, 146, 137, 131, 129, 122, 123,
    124, 133, 144, 144, 151, 145, 147, 142,
    223, 201, 186, 175, 169, 170, 171, 172, 166, 166, 168, 168,
    165, 167, 173, 176, 161, 157, 149, 143, 141, 134, 129, 128,
    121, 122, 136, 143, 162, 175, 165, 157,
)  # fmt: skip

COVALENT_RADII_ANG: Final[Mapping[str, float]] = MappingProxyType(
    {symbol: pm / 100 for symbol, pm in zip(ELEMENT_SYMBOLS, _RADII_PM, strict=True)}
)
"""Read-only map from element symbol to single-bond covalent radius in Angstrom, Z = 1-118."""

DISTANCE_CUTOFF_FACTOR: Final = 2.4
"""A pair within this multiple of the radius sum gets a distance primitive."""

COVALENT_FACTOR: Final = 1.30
"""A pair within this multiple of the radius sum is an edge of the covalent graph."""

MORSE_ALPHA: Final = 1.7
"""Decay of the Morse weight of a distance primitive."""

JOIN_WEIGHT_FLOOR: Final = math.exp(-MORSE_ALPHA * (DISTANCE_CUTOFF_FACTOR - 1.0))
"""Smallest weight of a fragment-joining distance: the Morse weight at the distance cut-off."""

LINEAR_ANGLE_DEG: Final = 175.0
"""An angle above this is replaced by two linear bends."""

ANGLE_WEIGHT: Final = 0.5
LINEAR_BEND_WEIGHT: Final = 0.5
DIHEDRAL_WEIGHT: Final = 0.25

SVD_CUTOFF: Final = 1e-6
"""Singular values below this are dropped from pseudo-inverses and ranks."""

BT_TOL: Final = 1e-6
"""The back-transform converges when the Cartesian update norm (Angstrom) is below this."""

BT_MAX_ITER: Final = 25
BT_DIVERGE_FACTOR: Final = 10.0
"""The back-transform gives up when an update exceeds this multiple of the first one."""

ENFORCE_TOL: Final = 1e-8
ENFORCE_MAX_ITER: Final = 25

K_FD_STEP: Final = 1e-5
"""Central-difference step (Angstrom) of dB/dx in the curvature term."""

LINEAR_INERTIA_RATIO: Final = 1e-4
"""A geometry is linear when its smallest principal moment is below this times the largest."""
