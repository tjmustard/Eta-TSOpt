"""Analytical reference surfaces with exact gradients and Hessians.

Müller-Brown (one particle, plus a harmonic z mode) and a Sato LEPS surface for H3.
"""

import math
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.types import EvalResult, Molecule
from eta_tsopt.units import BOHR_ANGSTROM, HARTREE_EV

MB_SADDLES: Final = ((-0.82200, 0.62431), (0.21249, 0.29299))
"""Müller-Brown saddle points ``(x, y)``."""

MB_MINIMA: Final = ((-0.558224, 1.441726), (0.623499, 0.028038), (-0.050011, 0.466694))
"""Müller-Brown minima ``(x, y)``."""

LEPS_SADDLE_R_ANG: Final = 0.915613
"""Both bond lengths (Angstrom) at the collinear saddle of the default LEPS surface."""

LEPS_SADDLE_E_EV: Final = -4.516965
"""Energy (eV) of the default LEPS saddle."""

_MB_A = np.array([-200.0, -100.0, -170.0, 15.0])
_MB_a = np.array([-1.0, -1.0, -6.5, 0.7])
_MB_b = np.array([0.0, 0.0, 11.0, 0.6])
_MB_c = np.array([-10.0, -10.0, -6.5, 0.7])
_MB_x0 = np.array([1.0, 0.0, -0.5, -1.0])
_MB_y0 = np.array([0.0, 0.5, 1.5, 1.0])

_LEPS_PAIRS: Final = ((0, 1), (1, 2), (0, 2))


def muller_brown_state(x: float, y: float, z: float = 0.0) -> Molecule:
    """Return the one-particle state of the Müller-Brown surface at ``(x, y, z)``."""
    return Molecule(symbols=["H"], coordinates=[[x, y, z]], charge=0, spin_multiplicity=2)


def leps_state(coords: ArrayLike) -> Molecule:
    """Return the H3 state of the LEPS surface.

    Args:
        coords: Coordinates of atoms A, B, C in Angstrom, shape ``(3, 3)`` or ``(9,)``.
    """
    rows = np.array(coords, dtype=np.float64).reshape(3, 3)
    return Molecule(
        symbols=["H", "H", "H"], coordinates=rows.tolist(), charge=0, spin_multiplicity=2
    )


def _result(
    energy_hartree: float,
    gradient_ang: NDArray[np.float64],
    hessian_ang2: NDArray[np.float64],
    *,
    forces: bool,
    hessian: bool,
) -> EvalResult:
    """Build an ``EvalResult`` from Hartree-and-Angstrom derivatives of a flat ``(3N,)`` state."""
    force_rows = None
    if forces or hessian:
        force_rows = -gradient_ang.reshape(-1, 3) * BOHR_ANGSTROM
    if not hessian:
        return EvalResult(energy_hartree=energy_hartree, forces_hartree_per_bohr=force_rows)
    matrix = hessian_ang2 * BOHR_ANGSTROM**2
    return EvalResult(
        energy_hartree=energy_hartree,
        forces_hartree_per_bohr=force_rows,
        hessian_hartree_per_bohr2=0.5 * (matrix + matrix.T),
        hessian_method="analytic",
        hessian_max_asymmetry=float(np.max(np.abs(matrix - matrix.T))),
    )


class MullerBrownCalculator:
    """The Müller-Brown surface for one particle, harmonic in z.

    One Müller-Brown length unit is 1 Angstrom and one energy unit is 1 Hartree, so a gradient
    converted back to Hartree/Angstrom is the Müller-Brown gradient.
    """

    def __init__(self, k_z: float = 1000.0) -> None:
        """Set the curvature of the z mode.

        Args:
            k_z: Force constant of the ``k_z * z**2 / 2`` term.
        """
        self.k_z = k_z

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> EvalResult:
        """Evaluate the surface; see ``CalculatorProtocol.evaluate``.

        Raises:
            ValueError: If the state does not have exactly 1 atom, or the result overflows.
        """
        if state.n_atoms != 1:
            raise ValueError(f"MullerBrownCalculator takes exactly 1 atom, got {state.n_atoms}")
        x, y, z = state.coords_array()[0]
        dx, dy = x - _MB_x0, y - _MB_y0
        terms = _MB_A * np.exp(_MB_a * dx**2 + _MB_b * dx * dy + _MB_c * dy**2)
        # Derivatives of each exponent with respect to x and y.
        ex = 2.0 * _MB_a * dx + _MB_b * dy
        ey = _MB_b * dx + 2.0 * _MB_c * dy

        energy = float(terms.sum() + 0.5 * self.k_z * z**2)
        gradient = np.array([terms @ ex, terms @ ey, self.k_z * z])
        hxy = terms @ (ex * ey + _MB_b)
        matrix = np.array(
            [
                [terms @ (ex**2 + 2.0 * _MB_a), hxy, 0.0],
                [hxy, terms @ (ey**2 + 2.0 * _MB_c), 0.0],
                [0.0, 0.0, self.k_z],
            ]
        )
        return _result(energy, gradient, matrix, forces=forces, hessian=hessian)


class LEPSCalculator:
    """Sato LEPS surface for three atoms A, B, C; zero energy at three separated atoms."""

    def __init__(
        self, D: float = 4.746, alpha: float = 1.942, r0: float = 0.742, S: float = 0.18
    ) -> None:
        """Set the surface parameters, shared by all three pairs.

        Args:
            D: Dissociation energy in eV.
            alpha: Morse exponent in 1/Angstrom.
            r0: Equilibrium distance in Angstrom.
            S: Sato parameter.
        """
        self.D = D
        self.alpha = alpha
        self.r0 = r0
        self.S = S

    def _pair_terms(
        self, r: NDArray[np.float64], two: float, one: float
    ) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
        """Return ``(D/4) (two e^2 - one e)`` and its first two derivatives in ``r``."""
        decay = np.exp(-self.alpha * (r - self.r0))
        square, linear = two * decay**2, one * decay
        scale = self.D / 4.0
        return (
            scale * (square - linear),
            scale * self.alpha * (linear - 2.0 * square),
            scale * self.alpha**2 * (4.0 * square - linear),
        )

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> EvalResult:
        """Evaluate the surface; see ``CalculatorProtocol.evaluate``.

        Raises:
            ValueError: If the state does not have exactly 3 atoms.
            CalculatorRunError: If derivatives are asked for where they do not exist: two atoms
                coincide, or the three exchange integrals are equal (equilateral triangle).
        """
        if state.n_atoms != 3:
            raise ValueError(f"LEPSCalculator takes exactly 3 atoms, got {state.n_atoms}")
        x = state.coords_array()
        bonds = [x[b] - x[a] for a, b in _LEPS_PAIRS]
        r = np.array([np.linalg.norm(bond) for bond in bonds])
        q, dq, d2q = self._pair_terms(r, 3.0 + self.S, 2.0 + 6.0 * self.S)
        j, dj, d2j = self._pair_terms(r, 1.0 + 3.0 * self.S, 6.0 + 2.0 * self.S)

        # root = sqrt(sum J_i^2 - sum J_i J_k), written as a sum of squares so that rounding
        # cannot make the argument negative.
        root = math.hypot(j[0] - j[1], j[1] - j[2], j[0] - j[2]) / math.sqrt(2.0)
        norm = (1.0 + self.S) * HARTREE_EV  # also converts eV to Hartree
        energy = float((q.sum() - root) / norm)
        if not (forces or hessian):
            return EvalResult(energy_hartree=energy)
        if root == 0.0 or not r.all():
            raise CalculatorRunError(f"LEPS derivatives are undefined at pair distances {r}")

        # Derivatives of the root with respect to J, then of V with respect to the distances.
        metric = 1.5 * np.eye(3) - 0.5
        droot = (metric @ j) / root
        d2root = (metric - np.outer(droot, droot)) / root
        dv = (dq - droot * dj) / norm
        d2v = (np.diag(d2q - droot * d2j) - np.outer(dj, dj) * d2root) / norm

        # Chain rule through r(x): dr/dx is the unit bond vector, d2r/dx2 is (I - uu^T) / r.
        dr = np.zeros((3, 9))
        curvature = np.zeros((9, 9))
        for i, ((a, b), bond) in enumerate(zip(_LEPS_PAIRS, bonds, strict=True)):
            unit = bond / r[i]
            sa, sb = slice(3 * a, 3 * a + 3), slice(3 * b, 3 * b + 3)
            dr[i, sa], dr[i, sb] = -unit, unit
            block = dv[i] * (np.eye(3) - np.outer(unit, unit)) / r[i]
            curvature[sa, sa] += block
            curvature[sb, sb] += block
            curvature[sa, sb] -= block
            curvature[sb, sa] -= block
        return _result(
            energy,
            dr.T @ dv,
            dr.T @ d2v @ dr + curvature,
            forces=forces,
            hessian=hessian,
        )
