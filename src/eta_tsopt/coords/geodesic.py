"""Morse-weighted geodesic internal coordinates (mission 5.3 and 5.4).

Distances, valence angles, linear bends and dihedrals over a connected molecular graph. Besides the
proper dihedrals, there are dihedrals across each linear chain (alkynes, cumulenes) and one
out-of-plane dihedral at a three-neighbour atom that no other dihedral passes through. A distance
that joins two fragments keeps at least ``JOIN_WEIGHT_FLOOR``, so far fragments stay in rank.
Primitives, weights and linear-bend axes are fixed by ``build`` and held until the next one, so the
weighted B matrix is exactly ``W B_raw``.
"""

import sys
from collections.abc import Sequence
from itertools import combinations

import networkx as nx  # type: ignore[import-untyped]
import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords import constants
from eta_tsopt.coords.base import (
    BackTransformResult,
    as_indices,
    as_vector,
    check_completeness,
    expected_internal_dof,
    smallest_singular_value,
    svd_pinv,
    wrap_angle,
)
from eta_tsopt.errors import CoordinateError
from eta_tsopt.types import InternalPrimitive

Vector = NDArray[np.float64]

# Guards against division by zero for geometries a trial iteration may wander into.
_TINY = 1e-12
_MIN_SINE = 1e-8
_COINCIDENT_ANG = 1e-8


def _norm(v: Vector) -> float:
    return float(np.linalg.norm(v))


def _unit(v: Vector) -> Vector:
    return v / max(_norm(v), _TINY)


def _angle(r: Vector, i: int, j: int, k: int) -> float:
    """Return the angle i-j-k in radians."""
    u, v = r[i] - r[j], r[k] - r[j]
    return float(np.arctan2(_norm(np.cross(u, v)), u @ v))


def _value(r: Vector, primitive: InternalPrimitive, axis: Vector | None) -> float:
    """Return one raw coordinate at the atom rows ``r``."""
    atoms = primitive.atoms
    if primitive.kind == "bond":
        return _norm(r[atoms[1]] - r[atoms[0]])
    if primitive.kind == "angle":
        return _angle(r, *atoms)
    if primitive.kind == "linear_bend":
        assert axis is not None
        i, j, k = atoms
        return float((_unit(r[i] - r[j]) + _unit(r[k] - r[j])) @ axis)
    # Dihedral, in the Blondel-Karplus convention.
    i, j, k, m = atoms
    f, g, h = r[i] - r[j], r[j] - r[k], r[m] - r[k]
    a, b = np.cross(f, g), np.cross(h, g)
    return float(np.arctan2(np.cross(b, a) @ _unit(g), a @ b))


def _gradient(r: Vector, primitive: InternalPrimitive, axis: Vector | None) -> Vector:
    """Return the analytic derivative of one raw coordinate, shape ``(N, 3)``."""
    atoms = primitive.atoms
    out = np.zeros_like(r)
    if primitive.kind == "bond":
        i, j = atoms
        e = _unit(r[j] - r[i])
        out[i], out[j] = -e, e
        return out
    if primitive.kind == "dihedral":
        # Blondel and Karplus, J. Comput. Chem. 1996, 17, 1132.
        i, j, k, m = atoms
        f, g, h = r[i] - r[j], r[j] - r[k], r[m] - r[k]
        a, b = np.cross(f, g), np.cross(h, g)
        a2, b2 = max(float(a @ a), _TINY), max(float(b @ b), _TINY)
        length = max(_norm(g), _TINY)
        middle = (f @ g) / (a2 * length) * a - (h @ g) / (b2 * length) * b
        out[i] = -length / a2 * a
        out[m] = length / b2 * b
        out[j] = -out[i] + middle
        out[k] = -out[m] - middle
        return out
    i, j, k = atoms
    u, v = r[i] - r[j], r[k] - r[j]
    a_len, b_len = max(_norm(u), _TINY), max(_norm(v), _TINY)
    eu, ev = u / a_len, v / b_len
    if primitive.kind == "angle":
        cosine = float(eu @ ev)
        sine = max(_norm(np.cross(eu, ev)), _MIN_SINE)
        out[i] = (cosine * eu - ev) / (a_len * sine)
        out[k] = (cosine * ev - eu) / (b_len * sine)
    else:
        assert axis is not None
        out[i] = (axis - (eu @ axis) * eu) / a_len
        out[k] = (axis - (ev @ axis) * ev) / b_len
    out[j] = -out[i] - out[k]
    return out


def _bend_axes(r: Vector, i: int, k: int) -> tuple[Vector, Vector]:
    """Return the two linear-bend axes perpendicular to the i-k direction."""
    e = _unit(r[k] - r[i])
    seed = np.eye(3)[int(np.argmin(np.abs(e)))]
    u = _unit(seed - (seed @ e) * e)
    return u, np.cross(e, u)


def _canonical(primitive: InternalPrimitive) -> tuple[str, tuple[int, ...], int | None]:
    """Return a key equal for the same coordinate written in either atom order."""
    atoms = primitive.atoms
    if atoms[0] > atoms[-1]:
        atoms = atoms[::-1]
    return primitive.kind, atoms, primitive.axis


def _covalent_sum(symbols: Sequence[str], i: int, j: int) -> float:
    radii = constants.COVALENT_RADII_ANG
    return radii[symbols[i]] + radii[symbols[j]]


def _distance_weight(r_ij: float, r_cov: float) -> float:
    weight = float(np.exp(-constants.MORSE_ALPHA * max(0.0, r_ij - r_cov) / r_cov))
    # An underflow to zero is left for the completeness check to report.
    return max(weight, sys.float_info.min)


def _dihedral(atoms: tuple[int, int, int, int]) -> InternalPrimitive:
    return InternalPrimitive(kind="dihedral", atoms=atoms, weight=constants.DIHEDRAL_WEIGHT)


def _linear_chains(r: Vector, neighbours: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return the maximal paths of three or more atoms whose interior angles are all linear.

    Each chain appears once, oriented from its lower-index end.
    """
    linear = np.radians(constants.LINEAR_ANGLE_DEG)
    chains: dict[tuple[int, int], list[int]] = {}
    for start in range(len(r)):
        for second in neighbours[start]:
            # A chain does not start at an atom it merely passes through.
            if any(_angle(r, i, start, second) > linear for i in neighbours[start] if i != second):
                continue
            path = [start, second]
            while True:
                follow = [
                    d
                    for d in neighbours[path[-1]]
                    if d not in path and _angle(r, path[-2], path[-1], d) > linear
                ]
                if not follow:
                    break
                path.append(follow[0])
            if len(path) < 3:
                continue
            if path[0] > path[-1]:
                path.reverse()
            chains.setdefault((path[0], path[-1]), path)
    return list(chains.values())


def _chain_dihedrals(r: Vector, neighbours: Sequence[Sequence[int]]) -> list[tuple[int, ...]]:
    """Return the dihedrals i-a-b-m across each linear chain a...b, sorted by (a, b, i, m)."""
    linear = np.radians(constants.LINEAR_ANGLE_DEG)
    found = [
        (i, chain[0], chain[-1], m)
        for chain in _linear_chains(r, neighbours)
        for i in neighbours[chain[0]]
        for m in neighbours[chain[-1]]
        if i not in chain
        and m not in chain
        and i != m
        and _angle(r, i, chain[0], chain[-1]) <= linear
        and _angle(r, chain[0], chain[-1], m) <= linear
    ]
    return sorted(found, key=lambda d: (d[1], d[2], d[0], d[3]))


class GeodesicInternals:
    """Redundant, Morse-weighted internal coordinates over a connected molecular graph."""

    def __init__(
        self, symbols: Sequence[str], active_primitives: Sequence[InternalPrimitive] = ()
    ) -> None:
        """Set the elements and the primitives that are always present.

        Args:
            symbols: Element symbols, one per atom.
            active_primitives: Reacting coordinates. They keep indices 0 to k - 1 and weight 1.0.

        Raises:
            CoordinateError: If a symbol is unknown or an atom index is out of range.
        """
        self._symbols = tuple(symbols)
        unknown = [s for s in self._symbols if s not in constants.COVALENT_RADII_ANG]
        if unknown or not self._symbols:
            raise CoordinateError(f"unknown or missing element symbols: {unknown}")
        for primitive in active_primitives:
            if max(primitive.atoms) >= len(self._symbols):
                raise CoordinateError(f"atoms {primitive.atoms} out of range")
        self._active = tuple(
            InternalPrimitive(kind=p.kind, atoms=p.atoms, weight=1.0, axis=p.axis)
            for p in active_primitives
        )
        self._size = 3 * len(self._symbols)
        self._primitives: tuple[InternalPrimitive, ...] | None = None
        self._axes: tuple[Vector | None, ...] = ()
        self._weights: Vector = np.empty(0)

    @property
    def primitives(self) -> tuple[InternalPrimitive, ...]:
        """The primitives of the last ``build``.

        Raises:
            CoordinateError: If nothing has been built.
        """
        if self._primitives is None:
            raise CoordinateError("build() has not been called")
        return self._primitives

    @property
    def weights(self) -> Vector:
        """A copy of the weights fixed by the last ``build``."""
        _ = self.primitives
        return self._weights.copy()

    def build(self, x: ArrayLike) -> None:
        """Derive primitives, weights and linear-bend axes at ``x``.

        A failed build leaves the previous one in place.

        Raises:
            CoordinateError: If two atoms coincide.
            CoordinateRankError: If the primitives do not span every internal degree of freedom.
        """
        flat = self._x(x)
        r = flat.reshape(-1, 3)
        previous = self._primitives, self._axes, self._weights
        primitives = self._generate(r)
        self._primitives = tuple(primitives)
        self._weights = np.array([p.weight for p in primitives], dtype=np.float64)
        self._axes = tuple(
            _bend_axes(r, p.atoms[0], p.atoms[2])[p.axis] if p.axis is not None else None
            for p in primitives
        )
        try:
            check_completeness(self.b_matrix(flat), flat)
        except CoordinateError:
            self._primitives, self._axes, self._weights = previous
            raise

    def _generate(self, r: Vector) -> list[InternalPrimitive]:
        """Return the primitives at the atom rows ``r``, in their deterministic order."""
        n_atoms = len(r)
        pairs = list(combinations(range(n_atoms), 2))
        distance = {(i, j): _norm(r[j] - r[i]) for i, j in pairs}
        if any(d < _COINCIDENT_ANG for d in distance.values()):
            raise CoordinateError("two atoms coincide")
        r_cov = {(i, j): _covalent_sum(self._symbols, i, j) for i, j in pairs}

        graph = nx.Graph()
        graph.add_nodes_from(range(n_atoms))
        graph.add_edges_from(
            p for p in pairs if distance[p] <= constants.COVALENT_FACTOR * r_cov[p]
        )
        joining: list[tuple[int, int]] = []
        components = nx.utils.UnionFind(range(n_atoms))
        for i, j in graph.edges:
            components.union(i, j)
        # Kruskal: shortest pairs first, kept when they join two components.
        for i, j in sorted(pairs, key=lambda p: (distance[p], p)):
            if components[i] != components[j]:
                components.union(i, j)
                graph.add_edge(i, j)
                joining.append((i, j))

        bonds = {p for p in pairs if distance[p] <= constants.DISTANCE_CUTOFF_FACTOR * r_cov[p]}
        generated = []
        for p in sorted(bonds.union(joining)):
            weight = _distance_weight(distance[p], r_cov[p])
            if p in joining:
                weight = max(weight, constants.JOIN_WEIGHT_FLOOR)
            generated.append(InternalPrimitive(kind="bond", atoms=p, weight=weight))

        linear = np.radians(constants.LINEAR_ANGLE_DEG)
        neighbours = [sorted(graph.neighbors(i)) for i in range(n_atoms)]
        for j in range(n_atoms):
            for i, k in combinations(neighbours[j], 2):
                if _angle(r, i, j, k) <= linear:
                    generated.append(
                        InternalPrimitive(
                            kind="angle", atoms=(i, j, k), weight=constants.ANGLE_WEIGHT
                        )
                    )
                    continue
                generated.extend(
                    InternalPrimitive(
                        kind="linear_bend",
                        atoms=(i, j, k),
                        weight=constants.LINEAR_BEND_WEIGHT,
                        axis=axis,
                    )
                    for axis in (0, 1)
                )

        for j, k in sorted((min(e), max(e)) for e in graph.edges):
            for i in neighbours[j]:
                for m in neighbours[k]:
                    if i == k or m == j or m == i:
                        continue
                    if _angle(r, i, j, k) > linear or _angle(r, j, k, m) > linear:
                        continue
                    generated.append(_dihedral((i, j, k, m)))

        # Dihedrals across linear chains, which the rule above cannot reach.
        present = {_canonical(p) for p in (*self._active, *generated)}
        for i, a, b, m in _chain_dihedrals(r, neighbours):
            primitive = _dihedral((i, a, b, m))
            if _canonical(primitive) not in present:
                present.add(_canonical(primitive))
                generated.append(primitive)

        # One out-of-plane dihedral where no dihedral passes through a three-neighbour atom.
        inner = {
            atom
            for p in (*self._active, *generated)
            if p.kind == "dihedral"
            for atom in p.atoms[1:3]
        }
        for j in range(n_atoms):
            if len(neighbours[j]) != 3 or j in inner:
                continue
            n1, n2, n3 = neighbours[j]
            for a, b, c in ((n1, n2, n3), (n2, n3, n1), (n3, n1, n2)):
                if _angle(r, a, b, j) <= linear and _angle(r, b, j, c) <= linear:
                    generated.append(_dihedral((a, b, j, c)))
                    break

        held = {_canonical(p) for p in self._active}
        return list(self._active) + [p for p in generated if _canonical(p) not in held]

    def values(self, x: ArrayLike) -> Vector:
        """Return the raw values: Angstrom, radians, or dimensionless linear bends."""
        r = self._x(x).reshape(-1, 3)
        return np.array(
            [_value(r, p, a) for p, a in zip(self.primitives, self._axes, strict=True)],
            dtype=np.float64,
        )

    def b_matrix(self, x: ArrayLike) -> Vector:
        """Return the analytic weighted B matrix, shape ``(M, 3N)``."""
        r = self._x(x).reshape(-1, 3)
        matrix = np.zeros((len(self.primitives), self._size))
        for row, (primitive, axis) in enumerate(zip(self.primitives, self._axes, strict=True)):
            matrix[row] = self._weights[row] * _gradient(r, primitive, axis).ravel()
        return matrix

    def b_pinv(self, x: ArrayLike) -> Vector:
        """Return the SVD pseudo-inverse of the weighted B matrix, shape ``(3N, M)``."""
        return svd_pinv(self.b_matrix(x))

    def min_singular_value(self, x: ArrayLike) -> float:
        """Return the smallest singular value of weighted B above 1e-12, or 0.0 if none."""
        return smallest_singular_value(self.b_matrix(x))

    def gradient_to_internal(self, x: ArrayLike, g_x: ArrayLike) -> Vector:
        """Return ``(B+)^T g_x``."""
        gradient = as_vector(g_x, self._size, "g_x")
        return np.asarray(self.b_pinv(x).T @ gradient, dtype=np.float64)

    def hessian_to_internal(self, x: ArrayLike, H_x: ArrayLike, g_x: ArrayLike) -> Vector:
        """Return ``(B+)^T (H_x - K) B+``.

        ``K = sum_m g_q,m dB_w,m/dx``, with ``dB/dx`` from central differences of ``b_matrix``
        at held weights and axes, symmetrised.
        """
        flat = self._x(x)
        pinv = self.b_pinv(flat)
        curvature = self._curvature(flat, g_x)
        hessian = np.array(H_x, dtype=np.float64) - curvature
        return np.asarray(pinv.T @ hessian @ pinv, dtype=np.float64)

    def _curvature(self, x: ArrayLike, g_x: ArrayLike) -> Vector:
        """Return the symmetrised curvature term ``K``, shape ``(3N, 3N)``."""
        flat = self._x(x)
        g_q = self.gradient_to_internal(flat, g_x)
        curvature = np.zeros((self._size, self._size))
        h = constants.K_FD_STEP
        for column, shift in enumerate(h * np.eye(self._size)):
            difference = self.b_matrix(flat + shift) - self.b_matrix(flat - shift)
            curvature[:, column] = g_q @ difference / (2.0 * h)
        return np.asarray(0.5 * (curvature + curvature.T), dtype=np.float64)

    def step_cartesian(
        self, x: ArrayLike, dq: ArrayLike, mask: Sequence[int] | None = None
    ) -> BackTransformResult:
        """Move so the masked coordinates change by ``dq`` (Gauss-Newton back-transform).

        Args:
            x: Starting coordinates in Angstrom; not modified.
            dq: Raw internal step, one entry per primitive. Unmasked entries are ignored.
            mask: Primitive indices that enter the residual, or ``None`` for all.

        Returns:
            The result. If the iteration does not converge, or an update grows past
            ``BT_DIVERGE_FACTOR`` times the first, ``x`` is the first-order point and
            ``converged`` is False; non-convergence never raises.
        """
        start = self._x(x)
        n_primitives = len(self.primitives)
        rows = as_indices(mask, n_primitives)
        step = as_vector(dq, n_primitives, "dq")[rows]
        weights = self._weights[rows]
        goal = self.values(start)[rows] + step

        current = start
        first_norm = dx_norm = 0.0
        iterations = 0
        converged = False
        while iterations < constants.BT_MAX_ITER:
            iterations += 1
            pinv = svd_pinv(self.b_matrix(current)[rows])
            dx = pinv @ (weights * self._difference(current, rows, goal))
            dx_norm = _norm(dx)
            if iterations == 1:
                first_norm = dx_norm
            # The negated form also catches a NaN norm.
            if not dx_norm <= constants.BT_DIVERGE_FACTOR * first_norm:
                break
            current = current + dx
            if dx_norm < constants.BT_TOL:
                converged = True
                break

        if not converged:
            current = start + svd_pinv(self.b_matrix(start)[rows]) @ (weights * step)
        residual = np.abs(self._difference(current, rows, goal))
        return BackTransformResult(
            x=current,
            converged=converged,
            iterations=iterations,
            dx_norm=dx_norm,
            residual=float(residual.max(initial=0.0)),
        )

    def enforce(self, x: ArrayLike, indices: Sequence[int], targets: ArrayLike) -> Vector:
        """Return coordinates at which the selected primitives equal ``targets`` (Newton).

        Raises:
            CoordinateError: If an index or shape is wrong, or the tolerance is not met within
                ``ENFORCE_MAX_ITER`` updates.
        """
        current = self._x(x)
        rows = as_indices(indices, len(self.primitives))
        goal = as_vector(targets, len(rows), "targets")
        weights = self._weights[rows]
        for iteration in range(constants.ENFORCE_MAX_ITER + 1):
            error = self._difference(current, rows, goal)
            if np.abs(error).max(initial=0.0) < constants.ENFORCE_TOL:
                return current
            if iteration == constants.ENFORCE_MAX_ITER:
                break
            current = current + svd_pinv(self.b_matrix(current)[rows]) @ (weights * error)
            if not np.isfinite(current).all():
                break
        raise CoordinateError(f"enforce did not reach {constants.ENFORCE_TOL} on {list(indices)}")

    def n_internal_dof(self, x: ArrayLike) -> int:
        """Return 0, 1, 3N - 5 (linear) or 3N - 6."""
        return expected_internal_dof(self._x(x))

    def _difference(self, x: Vector, rows: NDArray[np.intp], goal: Vector) -> Vector:
        """Return ``goal - q(x)`` on ``rows``, wrapped for the dihedrals only."""
        difference = goal - self.values(x)[rows]
        periodic = np.array([self.primitives[m].kind == "dihedral" for m in rows], dtype=bool)
        difference[periodic] = wrap_angle(difference[periodic])
        return difference

    def _x(self, x: ArrayLike) -> Vector:
        return as_vector(x, self._size, "x")
