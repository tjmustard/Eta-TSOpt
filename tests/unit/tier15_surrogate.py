"""Test-local calculators of the Tier 1.5 seeding tests. Never part of the package.

The IDPP surrogate proves the seeding mechanics, not chemistry: it has no bonds and no chemistry,
only a smooth energy whose minimum is the IDPP midpoint of a reactant and a product, and the
inverse-fourth-power weight is built to push atoms apart, so the seeds avoid collisions by
construction. A collision claim on a real surface rests on the GFN2 acceptance test.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.errors import CalculatorError
from eta_tsopt.opt.neb_idpp import kabsch_align
from eta_tsopt.types import EvalResult
from eta_tsopt.units import BOHR_ANGSTROM


class IDPPSurrogateCalculator:
    """The IDPP objective S(x) = sum_{i<j} d^-4 (r_ij - d)^2 of one reactant and product.

    The target of each pair is ``r_ij = 1/2 d_ij(x_r) + 1/2 d_ij(kabsch_align(x_p, x_r))``. The
    energy is S in "Eh" with distances in Angstrom; the forces are ``-grad S`` in Eh/Bohr. It has
    no Hessian: ``hessian=True`` raises ``CalculatorError``.

    It proves mechanics, not chemistry: its energy is built to avoid collisions (the ``d^-4``
    weight pushes atoms apart), so a collision claim on a real surface needs GFN2.
    """

    def __init__(self, x_r: ArrayLike, x_p: ArrayLike) -> None:
        """Fix the pair targets from the reactant and the product, each ``(3N,)`` or ``(N, 3)``."""
        reactant = np.asarray(x_r, dtype=np.float64).reshape(-1)
        product = kabsch_align(np.asarray(x_p, dtype=np.float64), reactant)
        n_atoms = reactant.size // 3
        self._ii, self._jj = np.triu_indices(n_atoms, k=1)
        self._target = 0.5 * self._distances(reactant) + 0.5 * self._distances(product)

    def _distances(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        pos = x.reshape(-1, 3)
        return np.asarray(np.linalg.norm(pos[self._ii] - pos[self._jj], axis=1), dtype=np.float64)

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Return the energy and the forces at ``state``'s coordinates."""
        if hessian:
            raise CalculatorError("the IDPP surrogate has no Hessian")
        pos = np.asarray(state.coords_array(), dtype=np.float64)
        diff = pos[self._ii] - pos[self._jj]
        dist = np.linalg.norm(diff, axis=1)
        gap = self._target - dist
        energy = float(np.sum(dist**-4 * gap**2))
        d_s = -2.0 * dist**-4 * gap - 4.0 * dist**-5 * gap**2
        pair = (d_s / dist)[:, None] * diff
        gradient = np.zeros_like(pos)
        np.add.at(gradient, self._ii, pair)
        np.add.at(gradient, self._jj, -pair)
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM if forces else None,
        )


class RaisingCalculator:
    """A calculator that raises ``CalculatorError`` on every call."""

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Raise ``CalculatorError``."""
        raise CalculatorError("RaisingCalculator never evaluates")
