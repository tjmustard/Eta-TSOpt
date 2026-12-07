"""The conserved-core test surface (mission release-0.6.0, F19). Test code, never shipped.

Atoms: core A, B, C, D (all labelled C), then one spectator H on A and one on C. The reaction is
the exchange A-B + C-D -> A-C + B-D. Every parameter is a test constant, not chemistry.

Energy, Hartree with distances in Angstrom:

* each of the four "sides" AB, CD, AC, BD: ``D (m^2 - 2 m)``, ``m = exp(-alpha (r - r0))``;
* the coupling ``C m m'`` over the two sides meeting at each core atom (one bond per atom);
* the diagonals AD and BC: ``A_d exp(-r / rho_d)``;
* each spectator: ``k/2 (r - r_h)^2`` to its anchor, and ``A_s exp(-r / rho_s)`` to the two core
  atoms of the other reactant fragment. ``hindered`` raises ``A_s``.

The gradient is analytic; the Hessian is central differences of it, step 1e-4 Angstrom.

Checked once (asserted by ``test_core_surrogate_saddle``), un-hindered: P-RFO at ``fmax=1e-6``
from ``saddle_start()`` finds the saddle at energy SADDLE_ENERGY_EH with lowest Hessian eigenvalue
SADDLE_LOWEST_EIGENVALUE (Eh/Angstrom^2). ``IRCVerifier(mode="eigenvalues")`` verifies it, and its
ends have the covalent graphs of R (AB, CD) and P (AC, BD) plus the two spectator bonds. At R the
graph is exactly the R bonds; at the saddle it is all four sides plus the spectator bonds.

The core alone (spectator terms off) has one first-order saddle among compact geometries, the
square of side 1.87: found once by a bounded random search (1500 root-finding starts, pairs within
0.8-6 Angstrom), not proven.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.types import EvalResult, Molecule
from eta_tsopt.units import BOHR_ANGSTROM

SYMBOLS = ["C", "C", "C", "C", "H", "H"]
SIDES = ((0, 1), (2, 3), (0, 2), (1, 3))
SPECTATOR_BONDS = ((0, 4), (2, 5))
R_BONDS = frozenset({(0, 1), (2, 3), *SPECTATOR_BONDS})
P_BONDS = frozenset({(0, 2), (1, 3), *SPECTATOR_BONDS})
SADDLE_BONDS = frozenset({*SIDES, *SPECTATOR_BONDS})

SADDLE_ENERGY_EH = -0.228314
SADDLE_LOWEST_EIGENVALUE = -0.19733

_D, _ALPHA, _R0, _C = 0.15, 2.0, 1.4, 0.225
_A_DIAG, _RHO_DIAG = 1.0, 0.5
_K_H, _R_H = 0.3, 1.09
_A_SPEC, _A_SPEC_HINDERED, _RHO_SPEC = 1.0, 60.0, 0.4
_FD_STEP = 1e-4

Coords = NDArray[np.float64]


def reactant() -> Coords:
    """Return an R-basin geometry, ``(3N,)``: A-B and C-D at 1.4, the fragments 2.8 apart."""
    return np.array(
        [
            [-0.7, -1.4, 0.0],
            [0.7, -1.4, 0.0],
            [-0.7, 1.4, 0.0],
            [0.7, 1.4, 0.0],
            [-1.1, -2.41, 0.0],
            [-1.1, 2.41, 0.0],
        ]
    ).reshape(-1)


def saddle_start() -> Coords:
    """Return the stated start of the saddle search: a square of side 1.88."""
    h = 0.94
    return np.array(
        [
            [-h, -h, 0.0],
            [h, -h, 0.0],
            [-h, h, 0.0],
            [h, h, 0.0],
            [-h - 0.16, -h - 1.08, 0.0],
            [-h - 0.16, h + 1.08, 0.0],
        ]
    ).reshape(-1)


def molecule(x: ArrayLike) -> Molecule:
    """Return the surrogate molecule at ``x``."""
    rows = np.asarray(x, dtype=np.float64).reshape(-1, 3).tolist()
    return Molecule(symbols=SYMBOLS, coordinates=rows, charge=0, spin_multiplicity=1)


class CoreSurrogate:
    """The analytic calculator, in eta's call shape."""

    def __init__(self, *, hindered: bool = False) -> None:
        """Choose the spectator repulsion."""
        self.a_spec = _A_SPEC_HINDERED if hindered else _A_SPEC

    def energy_gradient(self, positions: Coords) -> tuple[float, Coords]:
        """Return the energy (Eh) and the gradient ``(N, 3)`` (Eh/Angstrom)."""
        gradient = np.zeros_like(positions)
        energy = 0.0

        def add(i: int, j: int, value: float, slope: float) -> None:
            nonlocal energy
            delta = positions[i] - positions[j]
            unit = delta / np.linalg.norm(delta)
            energy += value
            gradient[i] += slope * unit
            gradient[j] -= slope * unit

        def distance(i: int, j: int) -> float:
            return float(np.linalg.norm(positions[i] - positions[j]))

        order = {s: float(np.exp(-_ALPHA * (distance(*s) - _R0))) for s in SIDES}
        # dE/dm of each side: the Morse term and the coupling with its two neighbours per atom.
        for side in SIDES:
            partners = sum(order[o] for o in SIDES if o != side and set(o) & set(side))
            m = order[side]
            slope = (_D * (2 * m - 2) + _C * partners) * (-_ALPHA * m)
            coupling = 0.5 * _C * m * partners
            add(*side, _D * (m * m - 2 * m) + coupling, slope)
        for i, j in ((0, 3), (1, 2)):
            value = _A_DIAG * float(np.exp(-distance(i, j) / _RHO_DIAG))
            add(i, j, value, -value / _RHO_DIAG)
        for (anchor, spectator), others in zip(SPECTATOR_BONDS, ((2, 3), (0, 1)), strict=True):
            stretch = distance(anchor, spectator) - _R_H
            add(anchor, spectator, 0.5 * _K_H * stretch**2, _K_H * stretch)
            for core in others:
                value = self.a_spec * float(np.exp(-distance(spectator, core) / _RHO_SPEC))
                add(spectator, core, value, -value / _RHO_SPEC)
        return energy, gradient

    def hessian(self, positions: Coords) -> Coords:
        """Return the central-difference Hessian, Eh/Angstrom^2, symmetrised."""
        flat = positions.reshape(-1)
        columns = []
        for shift in _FD_STEP * np.eye(flat.size):
            plus = self.energy_gradient((flat + shift).reshape(-1, 3))[1]
            minus = self.energy_gradient((flat - shift).reshape(-1, 3))[1]
            columns.append((plus - minus).reshape(-1) / (2 * _FD_STEP))
        matrix = np.array(columns)
        return np.asarray(0.5 * (matrix + matrix.T), dtype=np.float64)

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Return the energy, forces and, on request, the Hessian in eta's units."""
        positions = np.asarray(state.coords_array(), dtype=np.float64)
        energy, gradient = self.energy_gradient(positions)
        extra: dict[str, Any] = {}
        if hessian:
            extra = {
                "hessian_hartree_per_bohr2": self.hessian(positions) * BOHR_ANGSTROM**2,
                "hessian_method": "finite_difference",
                "hessian_max_asymmetry": 0.0,
            }
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM if forces else None,
            **extra,
        )
