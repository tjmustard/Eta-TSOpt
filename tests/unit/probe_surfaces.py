"""Test-local surfaces and geometries of the probe tests. Never part of the package."""

from types import SimpleNamespace

import numpy as np

from eta_tsopt import InternalPrimitive, Molecule
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.units import BOHR_ANGSTROM


def bond(i, j):
    """Return the bond primitive i-j."""
    return InternalPrimitive(kind="bond", atoms=(i, j), weight=1.0)


def angle(i, j, k):
    """Return the angle primitive i-j-k."""
    return InternalPrimitive(kind="angle", atoms=(i, j, k), weight=1.0)


def dihedral(i, j, k, m):
    """Return the dihedral primitive i-j-k-m."""
    return InternalPrimitive(kind="dihedral", atoms=(i, j, k, m), weight=1.0)


def X(r1, r2):
    """Return collinear H3 coordinates with bond lengths ``r1`` (A-B) and ``r2`` (B-C)."""
    return np.array([0.0, 0.0, 0.0, r1, 0.0, 0.0, r1 + r2, 0.0, 0.0])


CHAIN_SYMBOLS = ["C"] * 5
CHAIN_PRIMITIVES = (
    bond(0, 1),
    bond(1, 2),
    bond(2, 3),
    bond(3, 4),
    angle(0, 1, 2),
    angle(1, 2, 3),
    angle(2, 3, 4),
    dihedral(0, 1, 2, 3),
    dihedral(1, 2, 3, 4),
)
CHAIN_Q_STAR = np.array([1.5, 1.5, 1.5, 1.5, *np.radians([109.5, 109.5, 109.5]), 1.0, -1.0])
# Rows of CHAIN_PRIMITIVES that are dihedrals.
_PERIODIC = slice(7, 9)


def chain_force_constants():
    """Return the 9 x 9 force-constant matrix of the chain."""
    k = np.diag([0.30, 0.25, 0.30, 0.30, 0.10, 0.10, 0.10, 0.02, 0.02])
    for i, j, value in (
        (0, 1, 0.12),
        (1, 5, 0.04),
        (0, 4, 0.03),
        (1, 2, 0.06),
        (1, 7, 0.01),
        (0, 8, 0.004),
    ):
        k[i, j] = k[j, i] = value
    return k


def chain_internals(x):
    """Return the nine chain coordinates at ``x`` and their B rows."""
    coords = GeodesicInternals(CHAIN_SYMBOLS, active_primitives=CHAIN_PRIMITIVES)
    coords.build(x)
    return coords.values(x)[:9], coords.b_matrix(x)[:9]


class ChainCalculator:
    """``E = 1/2 d^T K d`` in the nine chain coordinates, ``d = q - q*``."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and analytic forces."""
        q, b = chain_internals(state.coords_array().ravel())
        d = q - CHAIN_Q_STAR
        d[_PERIODIC] = np.pi - np.mod(np.pi - d[_PERIODIC], 2.0 * np.pi)
        kd = chain_force_constants() @ d
        gradient = b.T @ kd
        return SimpleNamespace(
            energy_hartree=float(0.5 * d @ kd),
            forces_hartree_per_bohr=-gradient.reshape(5, 3) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


def chain_molecule(x):
    """Return the neutral singlet C5 chain at ``x``."""
    return Molecule(
        symbols=CHAIN_SYMBOLS,
        coordinates=np.reshape(x, (5, 3)).tolist(),
        charge=0,
        spin_multiplicity=1,
    )


def _place(a, b, c, r, theta, phi):
    """Return the atom at distance ``r`` from c, angle ``theta`` to b, dihedral ``phi`` to a."""
    along = (c - b) / np.linalg.norm(c - b)
    normal = np.cross(b - a, along)
    normal /= np.linalg.norm(normal)
    inward = np.cross(normal, along)
    return c + r * (
        -np.cos(theta) * along
        + np.sin(theta) * np.cos(phi) * inward
        + np.sin(theta) * np.sin(phi) * normal
    )


def chain_zmatrix(q):
    """Return Cartesian chain coordinates, shape ``(15,)``, from the nine internals."""
    r01, r12, r23, r34, t012, t123, t234, p0123, p1234 = q
    atoms = np.zeros((5, 3))
    atoms[1] = (r01, 0.0, 0.0)
    atoms[2] = atoms[1] + r12 * np.array([-np.cos(t012), np.sin(t012), 0.0])
    atoms[3] = _place(atoms[0], atoms[1], atoms[2], r23, t123, p0123)
    atoms[4] = _place(atoms[1], atoms[2], atoms[3], r34, t234, p1234)
    return atoms.ravel()


TILTED_MID_RAD = -0.5
"""Barrier top of the tilted chain's double well in phi1234; its wells are at -1.0 and 0.0."""

TILTED_HALF_WIDTH_RAD = 0.5
TILTED_BARRIER_EH = 2e-4
TILTED_TILT_EH_PER_ANG = 0.014


def tilted_force_constants():
    """Return the chain's force constants without phi1234, which the double well replaces."""
    k = chain_force_constants()
    k[8, :] = k[:, 8] = 0.0
    return k


class TiltedChainSurface:
    """The chain with phi1234 in a double well that the length r12 tilts.

    ``E = 1/2 d^T K' d + V0 (u^2 - 1)^2 + c (r12 - 1.5) u`` with ``u = (phi1234 - m) / w``.
    """

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and analytic forces."""
        q, b = chain_internals(state.coords_array().ravel())
        d = q - CHAIN_Q_STAR
        d[_PERIODIC] = np.pi - np.mod(np.pi - d[_PERIODIC], 2.0 * np.pi)
        gradient_q = tilted_force_constants() @ d
        energy = 0.5 * d @ gradient_q
        v0, c, w = TILTED_BARRIER_EH, TILTED_TILT_EH_PER_ANG, TILTED_HALF_WIDTH_RAD
        u = (q[8] - TILTED_MID_RAD) / w
        energy += v0 * (u * u - 1.0) ** 2 + c * d[1] * u
        gradient_q[8] += v0 * 4.0 * u * (u * u - 1.0) / w + c * d[1] / w
        gradient_q[1] += c * u
        return SimpleNamespace(
            energy_hartree=float(energy),
            forces_hartree_per_bohr=-(b.T @ gradient_q).reshape(5, 3) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )
