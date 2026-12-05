"""Cartesian coordinates behind the coordinate-system interface."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.base import (
    BackTransformResult,
    as_indices,
    as_vector,
    rigid_modes,
    smallest_singular_value,
    svd_pinv,
)
from eta_tsopt.errors import CoordinateError
from eta_tsopt.types import InternalPrimitive


class CartesianCoordinates:
    """The 3N Cartesian coordinates, optionally projected out of the rigid-body modes."""

    def __init__(self, n_atoms: int, project_rigid: bool) -> None:
        """Set the size and whether rigid translations and rotations are removed.

        Args:
            n_atoms: Number of atoms, at least 1.
            project_rigid: Whether B is the projector off the unit-mass rigid modes.

        Raises:
            CoordinateError: If ``n_atoms`` is below 1.
        """
        if n_atoms < 1:
            raise CoordinateError(f"n_atoms must be at least 1, got {n_atoms}")
        self._size = 3 * n_atoms
        self._project_rigid = project_rigid

    @property
    def primitives(self) -> tuple[InternalPrimitive, ...]:
        """Always empty."""
        return ()

    @property
    def weights(self) -> NDArray[np.float64]:
        """Ones, shape ``(3N,)``."""
        return np.ones(self._size)

    def build(self, x: ArrayLike) -> None:
        """Validate ``x``; there is nothing to derive."""
        self._x(x)

    def values(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return a copy of ``x``."""
        return self._x(x)

    def b_matrix(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the identity, or the projector off the rigid modes at ``x``."""
        array = self._x(x)
        identity = np.eye(self._size)
        if not self._project_rigid:
            return identity
        modes = rigid_modes(array)
        return np.asarray(identity - modes @ modes.T, dtype=np.float64)

    def b_pinv(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the pseudo-inverse of B."""
        return svd_pinv(self.b_matrix(x))

    def min_singular_value(self, x: ArrayLike) -> float:
        """Return the smallest non-zero singular value of B, or 0.0 if B vanishes."""
        return smallest_singular_value(self.b_matrix(x))

    def gradient_to_internal(self, x: ArrayLike, g_x: ArrayLike) -> NDArray[np.float64]:
        """Return ``(B+)^T g_x``."""
        gradient = as_vector(g_x, self._size, "g_x")
        return np.asarray(self.b_pinv(x).T @ gradient, dtype=np.float64)

    def hessian_to_internal(
        self, x: ArrayLike, H_x: ArrayLike, g_x: ArrayLike
    ) -> NDArray[np.float64]:
        """Return ``(B+)^T H_x B+``; the curvature term of Cartesian coordinates is zero."""
        as_vector(g_x, self._size, "g_x")
        pinv = self.b_pinv(x)
        return np.asarray(pinv.T @ np.array(H_x, dtype=np.float64) @ pinv, dtype=np.float64)

    def step_cartesian(
        self, x: ArrayLike, dq: ArrayLike, mask: Sequence[int] | None = None
    ) -> BackTransformResult:
        """Return ``x + B dq`` over the masked entries of ``dq``, exact in one iteration."""
        start = self._x(x)
        step = as_vector(dq, self._size, "dq")
        rows = as_indices(mask, self._size)
        masked = np.zeros(self._size)
        masked[rows] = step[rows]
        dx = self.b_matrix(start) @ masked if self._project_rigid else masked
        new = start + dx
        # Nonzero only for a part of dq that the rigid-mode projection removed.
        residual = np.abs(start[rows] + step[rows] - new[rows])
        return BackTransformResult(
            x=new,
            converged=True,
            iterations=1,
            dx_norm=float(np.linalg.norm(dx)),
            residual=float(residual.max(initial=0.0)),
        )

    def enforce(
        self, x: ArrayLike, indices: Sequence[int], targets: ArrayLike
    ) -> NDArray[np.float64]:
        """Return a copy of ``x`` when ``indices`` is empty.

        Raises:
            CoordinateError: If any index is given: there are no primitives to hold.
        """
        if len(indices):
            raise CoordinateError("Cartesian coordinates have no primitives to enforce")
        return self._x(x)

    def n_internal_dof(self, x: ArrayLike) -> int:
        """Return 3N, less the number of rigid modes when they are projected out."""
        array = self._x(x)
        if not self._project_rigid:
            return self._size
        return int(self._size - rigid_modes(array).shape[1])

    def _x(self, x: ArrayLike) -> NDArray[np.float64]:
        return as_vector(x, self._size, "x")
