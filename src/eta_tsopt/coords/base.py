"""The coordinate-system interface and the linear algebra both implementations share.

Every ``x`` is a flat ``(3N,)`` float64 array in Angstrom. ``values``, ``dq`` and constraint targets
are raw (Angstrom, radians, or dimensionless for linear bends). The B matrix, and so the internal
gradient and Hessian, are in the weighted internals ``W q``.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.constants import LINEAR_INERTIA_RATIO, SVD_CUTOFF
from eta_tsopt.errors import CoordinateError, CoordinateRankError
from eta_tsopt.types import InternalPrimitive

_ZERO_SINGULAR_VALUE = 1e-12


@dataclass(frozen=True)
class BackTransformResult:
    """Outcome of applying an internal step to Cartesian coordinates.

    Attributes:
        x: Resulting coordinates in Angstrom, shape ``(3N,)``.
        converged: Whether the iteration met its tolerance.
        iterations: Cartesian updates computed.
        dx_norm: Norm of the last Cartesian update in Angstrom.
        residual: Largest ``|wrap(q_goal - q(x))|`` over the masked rows.
    """

    x: NDArray[np.float64]
    converged: bool
    iterations: int
    dx_norm: float
    residual: float


class CoordinateSystem(Protocol):
    """A set of coordinates an optimizer can step in. No method modifies its inputs."""

    @property
    def primitives(self) -> tuple[InternalPrimitive, ...]:
        """The primitive internal coordinates."""
        ...

    @property
    def weights(self) -> NDArray[np.float64]:
        """One weight per coordinate, shape ``(M,)``."""
        ...

    def build(self, x: ArrayLike) -> None:
        """Derive primitives, weights and axes at ``x``."""
        ...

    def values(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the raw coordinate values, shape ``(M,)``."""
        ...

    def b_matrix(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the weighted B matrix, shape ``(M, 3N)``: row m is ``w_m dq_m/dx``."""
        ...

    def b_pinv(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return the SVD pseudo-inverse of the weighted B matrix, shape ``(3N, M)``."""
        ...

    def min_singular_value(self, x: ArrayLike) -> float:
        """Return the smallest non-zero singular value of the weighted B matrix."""
        ...

    def gradient_to_internal(self, x: ArrayLike, g_x: ArrayLike) -> NDArray[np.float64]:
        """Return ``(B+)^T g_x``."""
        ...

    def hessian_to_internal(
        self, x: ArrayLike, H_x: ArrayLike, g_x: ArrayLike
    ) -> NDArray[np.float64]:
        """Return ``(B+)^T (H_x - K) B+``, with K the curvature term."""
        ...

    def step_cartesian(
        self, x: ArrayLike, dq: ArrayLike, mask: Sequence[int] | None = None
    ) -> BackTransformResult:
        """Apply the raw internal step ``dq`` on the masked coordinates."""
        ...

    def enforce(
        self, x: ArrayLike, indices: Sequence[int], targets: ArrayLike
    ) -> NDArray[np.float64]:
        """Return coordinates at which the selected primitives take the target values."""
        ...

    def n_internal_dof(self, x: ArrayLike) -> int:
        """Return the number of degrees of freedom the coordinates describe."""
        ...


def as_vector(values: ArrayLike, size: int, name: str) -> NDArray[np.float64]:
    """Return a new finite float64 array of shape ``(size,)``.

    Raises:
        CoordinateError: If the shape differs or a value is not finite.
    """
    array = np.array(values, dtype=np.float64)
    if array.shape != (size,):
        raise CoordinateError(f"{name} must have shape ({size},), got {array.shape}")
    if not np.isfinite(array).all():
        raise CoordinateError(f"{name} holds non-finite values")
    return array


def as_indices(indices: Sequence[int] | None, size: int) -> NDArray[np.intp]:
    """Return coordinate indices as an array; ``None`` selects all ``size`` of them.

    Raises:
        CoordinateError: If an index is out of range.
    """
    if indices is None:
        return np.arange(size)
    array = np.array(list(indices), dtype=np.intp)
    if array.size and (array.min() < 0 or array.max() >= size):
        raise CoordinateError(f"indices {list(indices)} out of range for {size} coordinates")
    return array


def svd_pinv(matrix: NDArray[np.float64]) -> NDArray[np.float64]:
    """Return the pseudo-inverse with singular values below ``SVD_CUTOFF`` dropped."""
    u, s, vt = np.linalg.svd(matrix, full_matrices=False)
    keep = s >= SVD_CUTOFF
    return np.asarray((vt[keep].T / s[keep]) @ u[:, keep].T, dtype=np.float64)


def smallest_singular_value(matrix: NDArray[np.float64]) -> float:
    """Return the smallest singular value above 1e-12, or 0.0 if there is none."""
    s = np.linalg.svd(matrix, compute_uv=False)
    nonzero = s[s > _ZERO_SINGULAR_VALUE]
    return float(nonzero.min()) if nonzero.size else 0.0


def wrap_angle(delta: NDArray[np.float64]) -> NDArray[np.float64]:
    """Return angle differences in radians mapped into ``[-pi, pi]``."""
    return np.asarray(delta - 2.0 * np.pi * np.round(delta / (2.0 * np.pi)), dtype=np.float64)


def is_linear(x: NDArray[np.float64]) -> bool:
    """Whether the unit-mass inertia tensor of ``x`` has one vanishing principal moment.

    A single atom is not called linear: it has no moments at all.
    """
    r = x.reshape(-1, 3)
    if len(r) < 2:
        return False
    r = r - r.mean(axis=0)
    inertia = np.sum(r**2) * np.eye(3) - r.T @ r
    moments = np.linalg.eigvalsh(inertia)
    return bool(moments[0] < LINEAR_INERTIA_RATIO * moments[-1])


def n_rotations(x: NDArray[np.float64]) -> int:
    """Return the number of rigid rotations of ``x``: 0 for one atom, 2 if linear, else 3."""
    if x.size == 3:
        return 0
    return 2 if is_linear(x) else 3


def expected_internal_dof(x: NDArray[np.float64]) -> int:
    """Return 0 for one atom, 1 for two, otherwise 3N - 5 if linear, else 3N - 6."""
    n_atoms = x.size // 3
    if n_atoms < 3:
        return n_atoms - 1
    return int(x.size - 3 - n_rotations(x))


def rigid_modes(x: NDArray[np.float64]) -> NDArray[np.float64]:
    """Return an orthonormal basis of the unit-mass rigid-body modes at ``x``, one per column."""
    r = x.reshape(-1, 3)
    r = r - r.mean(axis=0)
    n_atoms = len(r)
    translations = np.tile(np.eye(3), (n_atoms, 1)) / np.sqrt(n_atoms)
    n_rot = n_rotations(x)
    if n_rot == 0:
        return np.asarray(translations, dtype=np.float64)
    # Rotations about the centroid are orthogonal to the translations.
    rotations = np.stack([np.cross(axis, r).ravel() for axis in np.eye(3)], axis=1)
    u = np.linalg.svd(rotations, full_matrices=False)[0]
    return np.hstack([translations, u[:, :n_rot]])


def check_completeness(b_weighted: ArrayLike, x: ArrayLike) -> None:
    """Check that a weighted B matrix spans every internal degree of freedom of ``x``.

    The rank is counted after projecting the rigid-body modes out of the Cartesian space, so rows
    that leak into rigid rotations (linear bends) cannot stand in for a missing internal coordinate.

    Args:
        b_weighted: Weighted B matrix, shape ``(M, 3N)``.
        x: Coordinates in Angstrom, shape ``(3N,)``.

    Raises:
        CoordinateRankError: If the projected rank (singular values above 1e-6) is below the
            expected one.
    """
    matrix = np.array(b_weighted, dtype=np.float64)
    flat = np.array(x, dtype=np.float64).ravel()
    expected = expected_internal_dof(flat)
    modes = rigid_modes(flat)
    internal = matrix - (matrix @ modes) @ modes.T
    actual = int(np.sum(np.linalg.svd(internal, compute_uv=False) > SVD_CUTOFF))
    if actual < expected:
        raise CoordinateRankError(expected, actual)
