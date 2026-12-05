"""The 3N Cartesians plus one bond distance at row 0 (mission 5.2, scanner A1).

The distance is there to be frozen: ``GeodesicMinimizer`` then relaxes every Cartesian direction
that keeps it. The B matrix is ``[grad r; I]``, which always has full column rank. Everything is in
Angstrom.
"""

from collections.abc import Sequence
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.base import (
    BackTransformResult,
    as_vector,
    smallest_singular_value,
    svd_pinv,
)
from eta_tsopt.errors import CoordinateError
from eta_tsopt.types import InternalPrimitive

_COINCIDENT: Final = 1e-8
"""Distance below which the bond direction is undefined, Angstrom."""


class CartesianDistanceCoordinates:
    """``[r_ij, x_0, ..., x_3N-1]``: one bond distance followed by the Cartesian coordinates."""

    def __init__(self, n_atoms: int, i: int, j: int) -> None:
        """Set the size and the two atoms of the distance.

        Args:
            n_atoms: Number of atoms, at least 2.
            i: First atom of the distance.
            j: Second atom of the distance.

        Raises:
            CoordinateError: If ``n_atoms`` is below 2, ``i == j``, or an index is outside
                ``[0, n_atoms)``.
        """
        if n_atoms < 2:
            raise CoordinateError(f"n_atoms must be at least 2, got {n_atoms}")
        if i == j or not (0 <= i < n_atoms and 0 <= j < n_atoms):
            raise CoordinateError(f"atoms ({i}, {j}) must be two different indices below {n_atoms}")
        self._size = 3 * n_atoms
        self._i = i
        self._j = j
        self._primitives = (InternalPrimitive(kind="bond", atoms=(i, j), weight=1.0),)

    @property
    def primitives(self) -> tuple[InternalPrimitive, ...]:
        """The one bond, at index 0."""
        return self._primitives

    @property
    def weights(self) -> NDArray[np.float64]:
        """Ones, shape ``(3N + 1,)``."""
        return np.ones(self._size + 1)

    def build(self, x: ArrayLike) -> None:
        """Validate ``x``; there is nothing to derive.

        Raises:
            CoordinateError: If atoms ``i`` and ``j`` coincide.
        """
        self._bond(self._x(x))

    def values(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return ``[r_ij, x]``, shape ``(3N + 1,)``."""
        array = self._x(x)
        return np.concatenate([[self._distance(array)], array])

    def b_matrix(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return ``[dr/dx; I]``, shape ``(3N + 1, 3N)``."""
        _, u = self._bond(self._x(x))
        gradient = np.zeros((self._size // 3, 3))
        gradient[self._i] = u
        gradient[self._j] = -u
        return np.vstack([gradient.ravel(), np.eye(self._size)])

    def b_pinv(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the pseudo-inverse of B."""
        return svd_pinv(self.b_matrix(x))

    def min_singular_value(self, x: ArrayLike) -> float:
        """Return the smallest singular value of B."""
        return smallest_singular_value(self.b_matrix(x))

    def gradient_to_internal(self, x: ArrayLike, g_x: ArrayLike) -> NDArray[np.float64]:
        """Return ``(B+)^T g_x``."""
        gradient = as_vector(g_x, self._size, "g_x")
        return np.asarray(self.b_pinv(x).T @ gradient, dtype=np.float64)

    def hessian_to_internal(
        self, x: ArrayLike, H_x: ArrayLike, g_x: ArrayLike
    ) -> NDArray[np.float64]:
        """Return ``(B+)^T (H_x - g_r D2) B+``, with D2 the second derivative of the distance."""
        array = self._x(x)
        pinv = self.b_pinv(array)
        g_r = float((pinv.T @ as_vector(g_x, self._size, "g_x"))[0])
        r, u = self._bond(array)
        block = (np.eye(3) - np.outer(u, u)) / r
        d2 = np.zeros((self._size, self._size))
        a, b = (slice(3 * atom, 3 * atom + 3) for atom in (self._i, self._j))
        d2[a, a] = d2[b, b] = block
        d2[a, b] = d2[b, a] = -block
        hessian = np.array(H_x, dtype=np.float64)
        return np.asarray(pinv.T @ (hessian - g_r * d2) @ pinv, dtype=np.float64)

    def step_cartesian(
        self, x: ArrayLike, dq: ArrayLike, mask: Sequence[int] | None = None
    ) -> BackTransformResult:
        """Return ``x + dq[1:]``, exact in one iteration.

        The Cartesian rows are applied as they are, so ``mask`` is accepted and ignored.
        ``residual`` is how far the new distance is from ``r(x) + dq[0]``.
        """
        start = self._x(x)
        step = as_vector(dq, self._size + 1, "dq")
        dx = step[1:]
        new = start + dx
        residual = abs(self._distance(new) - (self._distance(start) + step[0]))
        return BackTransformResult(
            x=new,
            converged=True,
            iterations=1,
            dx_norm=float(np.linalg.norm(dx)),
            residual=float(residual),
        )

    def enforce(
        self, x: ArrayLike, indices: Sequence[int], targets: ArrayLike
    ) -> NDArray[np.float64]:
        """Return coordinates with the distance at its target, or a copy of ``x`` for no index.

        Atoms ``i`` and ``j`` move equally and oppositely along their bond, so their midpoint and
        every other atom stay where they are.

        Raises:
            CoordinateError: If ``indices`` is neither empty nor ``[0]``, the targets do not match
                it, the target is not positive, or the atoms coincide.
        """
        array = self._x(x)
        rows = list(indices)
        if rows not in ([], [0]):
            raise CoordinateError(f"only index 0 can be enforced, got {rows}")
        goal = as_vector(targets, len(rows), "targets")
        if not rows:
            return array
        if goal[0] <= 0.0:
            raise CoordinateError(f"a distance target must be positive, got {goal[0]}")
        r, u = self._bond(array)
        shift = 0.5 * (goal[0] - r) * u
        atoms = array.reshape(-1, 3)
        atoms[self._i] += shift
        atoms[self._j] -= shift
        return array

    def n_internal_dof(self, x: ArrayLike) -> int:
        """Return 3N: nothing is projected out."""
        self._x(x)
        return self._size

    def _x(self, x: ArrayLike) -> NDArray[np.float64]:
        return as_vector(x, self._size, "x")

    def _distance(self, x: NDArray[np.float64]) -> float:
        atoms = x.reshape(-1, 3)
        return float(np.linalg.norm(atoms[self._i] - atoms[self._j]))

    def _bond(self, x: NDArray[np.float64]) -> tuple[float, NDArray[np.float64]]:
        """Return ``r_ij`` and the unit vector from atom ``j`` to atom ``i``."""
        r = self._distance(x)
        if r < _COINCIDENT:
            raise CoordinateError(f"atoms {self._i} and {self._j} coincide")
        atoms = x.reshape(-1, 3)
        return r, np.asarray((atoms[self._i] - atoms[self._j]) / r, dtype=np.float64)
