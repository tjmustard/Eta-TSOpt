"""CODATA 2018 unit constants and conversions used by every engine (mission §5 Units).

from Eta-RxnCat src/eta_rxncat/engines/units.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT)
"""  # noqa: E501

from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

BOHR_ANGSTROM: Final = 0.529177210903
"""One Bohr in Angstrom (CODATA 2018)."""

HARTREE_EV: Final = 27.211386245988
"""One Hartree in eV (CODATA 2018)."""

HARTREE_KCAL_MOL: Final = 627.5094740631
"""One Hartree in kcal/mol (CODATA 2018, via the thermochemical calorie)."""


def angstrom_to_bohr(value: float) -> float:
    """Convert a length from Angstrom to Bohr."""
    return value / BOHR_ANGSTROM


def bohr_to_angstrom(value: float) -> float:
    """Convert a length from Bohr to Angstrom."""
    return value * BOHR_ANGSTROM


def ev_to_hartree(value: float) -> float:
    """Convert an energy from eV to Hartree."""
    return value / HARTREE_EV


def kcal_mol_to_hartree(value: float) -> float:
    """Convert an energy from kcal/mol to Hartree."""
    return value / HARTREE_KCAL_MOL


def ev_per_angstrom_to_hartree_per_bohr(value: float) -> float:
    """Convert a force or gradient component from eV/Angstrom to Hartree/Bohr."""
    return value * BOHR_ANGSTROM / HARTREE_EV


def kcal_mol_per_angstrom_to_hartree_per_bohr(value: float) -> float:
    """Convert a force or gradient component from kcal/(mol Angstrom) to Hartree/Bohr."""
    return value * BOHR_ANGSTROM / HARTREE_KCAL_MOL


# --- TS additions (not part of the eta copy): numpy array conversions. ---


def forces_bohr_to_gradient_ang(forces: ArrayLike) -> NDArray[np.float64]:
    """Convert forces in Hartree/Bohr to a gradient in Hartree/Angstrom, as a new array."""
    return -np.asarray(forces, dtype=np.float64) / BOHR_ANGSTROM


def gradient_ang_to_forces_bohr(gradient: ArrayLike) -> NDArray[np.float64]:
    """Convert a gradient in Hartree/Angstrom to forces in Hartree/Bohr, as a new array."""
    return -np.asarray(gradient, dtype=np.float64) * BOHR_ANGSTROM


def hessian_bohr2_to_ang2(hessian: ArrayLike) -> NDArray[np.float64]:
    """Convert a Hessian from Hartree/Bohr^2 to Hartree/Angstrom^2, as a new array."""
    return np.asarray(hessian, dtype=np.float64) / BOHR_ANGSTROM**2


def hessian_ang2_to_bohr2(hessian: ArrayLike) -> NDArray[np.float64]:
    """Convert a Hessian from Hartree/Angstrom^2 to Hartree/Bohr^2, as a new array."""
    return np.asarray(hessian, dtype=np.float64) * BOHR_ANGSTROM**2
