"""Reactant/product graph diff and the canonical motif keys of the changed primitives.

The covalent graph uses the rule the coordinate systems already use: a pair is bonded when its
distance is at most ``COVALENT_FACTOR`` times the sum of the covalent radii.
``diff_reactant_product`` compares the graphs of a reactant and a product that share one atom
order. It returns the forming and breaking bonds, the angles and dihedrals those bonds couple, and
the key of each primitive in the grammar of ``eta_tsopt.library.schema`` (``parse_key``). It reads
no table and returns no value: a key is the address a prior is looked up under.

Units: Angstrom in, no values out. ``concerted`` is never emitted: it needs a timing judgement
that a pair of geometries cannot make (mission release-0.5.0, F17).
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from types import MappingProxyType
from typing import Final

import numpy as np
from numpy.typing import NDArray

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library.schema import TRANSITION_Z, canonical_order, parse_key
from eta_tsopt.types import InternalPrimitive

Edge = tuple[int, int]
"""A bond as ``(i, j)`` with ``i < j``."""

HYB_LABELS: Final[Mapping[int, str]] = MappingProxyType(
    {0: "none", 1: "term", 2: "sp", 3: "sp2", 4: "sp3"}
)
"""The label of a main-group atom by neighbour count; a count above 4 is ``sp3`` too.

Hydrogen is always ``s`` and a transition metal always ``sd`` (see ``hyb_label``).
"""

_TRANSITION_Z: Final = TRANSITION_Z
_MAX_RING: Final = 7


def hyb_label(symbol: str, cn: int) -> str:
    """Return the ``hyb`` part of an atom descriptor.

    Hydrogen is ``s``; a transition metal (Z 21-30, 39-48, 57-80, 89-112) is ``sd``; any other
    element is labelled by its neighbour count: 0 ``none``, 1 ``term``, 2 ``sp``, 3 ``sp2`` and
    4 or more ``sp3``.

    This is a coordination proxy, not chemical hybridisation: water's oxygen reads ``sp``, and the
    label adds no information beyond the element and ``cn``.

    Args:
        symbol: Element symbol.
        cn: Neighbour count in the reactant graph, ``>= 0``.

    Returns:
        The label.

    Raises:
        ValueError: If the element is unknown or ``cn`` is negative.
    """
    if symbol not in ATOMIC_NUMBERS:
        raise ValueError(f"unknown element {symbol!r}")
    if cn < 0:
        raise ValueError(f"cn must be >= 0, got {cn}")
    if symbol == "H":
        return "s"
    if ATOMIC_NUMBERS[symbol] in _TRANSITION_Z:
        return "sd"
    return HYB_LABELS[min(cn, max(HYB_LABELS))]


def _positions(symbols: Sequence[str], x: object, name: str) -> NDArray[np.float64]:
    """Return ``x`` as an ``(N, 3)`` array after checking its shape and that it is finite."""
    n = len(symbols)
    arr = np.asarray(x, dtype=np.float64)
    if arr.shape == (3 * n,):
        arr = arr.reshape(n, 3)
    elif arr.shape != (n, 3):
        raise ValueError(f"{name} has shape {arr.shape}; expected ({3 * n},) or ({n}, 3)")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} is not finite")
    return arr


def _check_symbols(symbols: Sequence[str]) -> None:
    for s in symbols:
        if s not in COVALENT_RADII_ANG or s not in ATOMIC_NUMBERS:
            raise ValueError(f"unknown element {s!r}")


def _graph(symbols: Sequence[str], pos: NDArray[np.float64]) -> frozenset[Edge]:
    n = len(symbols)
    radii = np.array([COVALENT_RADII_ANG[s] for s in symbols], dtype=np.float64)
    i_idx, j_idx = np.triu_indices(n, k=1)
    dist = np.linalg.norm(pos[i_idx] - pos[j_idx], axis=1)
    limit = COVALENT_FACTOR * (radii[i_idx] + radii[j_idx])
    hit = dist <= limit
    return frozenset((int(i), int(j)) for i, j in zip(i_idx[hit], j_idx[hit], strict=True))


def covalent_graph(symbols: Sequence[str], x: object) -> frozenset[Edge]:
    """Return the covalent graph of one geometry.

    A pair ``(i, j)`` with ``i < j`` is an edge iff its distance is at most ``COVALENT_FACTOR``
    times ``COVALENT_RADII_ANG[s_i] + COVALENT_RADII_ANG[s_j]``.

    Args:
        symbols: Element symbols, one per atom.
        x: Cartesian positions in Angstrom, shape ``(3N,)`` or ``(N, 3)``.

    Returns:
        The edges.

    Raises:
        ValueError: If an element is unknown, the shape is wrong or a coordinate is not finite.
    """
    _check_symbols(symbols)
    return _graph(symbols, _positions(symbols, x, "x"))


def _adjacency(n: int, edges: frozenset[Edge]) -> list[set[int]]:
    adj: list[set[int]] = [set() for _ in range(n)]
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def _distances(
    adj: Sequence[set[int]], start: int, *, skip_bond: Edge | None = None, skip: Sequence[int] = ()
) -> dict[int, int]:
    """Return BFS edge counts from ``start``, avoiding one bond and/or some atoms."""
    seen = {start: 0}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for w in sorted(adj[u]):
            if w in seen or w in skip or (skip_bond is not None and {u, w} == set(skip_bond)):
                continue
            seen[w] = seen[u] + 1
            queue.append(w)
    return seen


def _ring_size(adj: Sequence[set[int]], i: int, j: int) -> int | None:
    """Return the size of the smallest cycle through bond (i, j), or ``None`` if there is none."""
    path = _distances(adj, i, skip_bond=(i, j)).get(j)
    return None if path is None else path + 1


def _ring_tag(adj: Sequence[set[int]], i: int, j: int) -> str:
    """Return the tag of the smallest cycle through bond (i, j): a BFS path that avoids the bond."""
    size = _ring_size(adj, i, j)
    if size is None:
        return "acyclic"
    return f"ring{size}" if size < _MAX_RING else "ring7plus"


def _pick_dihedral(
    adj_union: Sequence[set[int]],
    adj_product: Sequence[set[int]],
    desc: Sequence[str],
    i: int,
    j: int,
) -> tuple[tuple[int, ...], str] | None:
    """Pick the dihedral (k, i, j, m) a forming bond (i, j) couples, or ``None``.

    With s the size of the smallest cycle through (i, j) in the union graph, a candidate has k a
    product neighbour of i other than j and m one of j other than i, k != m, and the shortest
    k-m path in the union graph with i and j removed has exactly s - 3 edges: k, i, j and m lie
    on a smallest cycle. Of the candidates the one with the smallest canonical key wins, then the
    smallest atom tuple in the key's orientation. The key therefore does not depend on atom
    numbering. A bond with no cycle, a 3-ring, or no candidate gives ``None``.

    Args:
        adj_union: Adjacency of the reactant-and-product graph.
        adj_product: Adjacency of the product graph.
        desc: The descriptor string of every atom.
        i: First atom of the forming bond.
        j: Second atom of the forming bond.

    Returns:
        ``(atoms in the key's orientation, key)``, or ``None``.
    """
    size = _ring_size(adj_union, i, j)
    if size is None or size < 4:
        return None
    best: tuple[str, tuple[int, ...]] | None = None
    for k in adj_product[i] - {j}:
        reach = _distances(adj_union, k, skip=(i, j))
        for m in adj_product[j] - {i}:
            if k == m or reach.get(m) != size - 3:
                continue
            atoms, key = _oriented((k, i, j, m), (desc[k], desc[i], desc[j], desc[m]))
            if best is None or (key, atoms) < best:
                best = (key, atoms)
    return None if best is None else (best[1], best[0])


@dataclass(frozen=True)
class ActivePrimitive:
    """One primitive of the reaction's active set with its motif key.

    Attributes:
        primitive: The bond, angle or dihedral, atoms in the key's orientation, ``weight=1.0``.
        key: The canonical motif key (it passes ``parse_key``).
        action: ``forming`` or ``breaking`` for a bond, else ``None``.
    """

    primitive: InternalPrimitive
    key: str
    action: str | None


@dataclass(frozen=True)
class ReactionDiff:
    """The graph difference of a reactant and a product, with the keys of the changed primitives.

    ``concerted`` is never emitted: a pair of geometries cannot say whether bonds change together.

    Attributes:
        forming: Bonds in the product only, sorted ``(i, j)`` with ``i < j``.
        breaking: Bonds in the reactant only, sorted.
        bonds: One entry per changed bond, forming first, then breaking, each sorted.
        angles: One entry per angle coupled by two active bonds that share one atom.
        dihedrals: One entry per dihedral across a forming bond that closes a ring.
        reactant_bonds: The reactant graph, sorted.
        product_bonds: The product graph, sorted.
        cn: The reactant neighbour count of every atom.
    """

    forming: tuple[Edge, ...]
    breaking: tuple[Edge, ...]
    bonds: tuple[ActivePrimitive, ...]
    angles: tuple[ActivePrimitive, ...]
    dihedrals: tuple[ActivePrimitive, ...]
    reactant_bonds: tuple[Edge, ...]
    product_bonds: tuple[Edge, ...]
    cn: tuple[int, ...]


def _oriented(atoms: tuple[int, ...], tokens: tuple[str, ...]) -> tuple[tuple[int, ...], str]:
    """Return the atoms in the key's orientation and the key, through ``canonical_order``.

    On a tie (the forward and the reversed descriptor tuples are equal) both orientations give
    the same key, and the smaller atom-index tuple fixes the primitive's atom order.
    """
    ordered = canonical_order(tokens)
    key = "--".join(ordered)
    reverse = atoms[::-1]
    if ordered == tokens and ordered == tokens[::-1]:
        return min(atoms, reverse), key
    return (atoms if ordered == tokens else reverse), key


def _metal_context(symbols: Sequence[str], graph: frozenset[Edge], changed: Sequence[Edge]) -> str:
    """Return the ``@<M>[+<M>...]`` suffix of the diff's keys, or ``""``.

    The metals counted are the transition metals that are an atom of a changed bond or are bonded
    in ``graph`` (reactant or product) to one.
    """
    active = {atom for edge in changed for atom in edge}
    near = active.union(*(edge for edge in graph if active.intersection(edge)))
    metals = sorted({symbols[a] for a in near if ATOMIC_NUMBERS[symbols[a]] in _TRANSITION_Z})
    return f"@{'+'.join(metals)}" if metals else ""


def _active(kind: str, atoms: tuple[int, ...], key: str, action: str | None) -> ActivePrimitive:
    parse_key(key)
    primitive = InternalPrimitive.model_validate({"kind": kind, "atoms": atoms, "weight": 1.0})
    return ActivePrimitive(primitive, key, action)


def diff_reactant_product(symbols: Sequence[str], x_r: object, x_p: object) -> ReactionDiff:
    """Diff the covalent graphs of a reactant and a product that share one atom order.

    The bonds are the forming and the breaking ones. Each pair of active bonds that share exactly
    one atom c, with outer atoms o1 and o2, couples the angle (o1, c, o2) unless (o1, o2) is
    bonded in the union of the two graphs (a closed triangle). Each forming bond whose ring tag is
    ``ring4`` or larger couples at most one dihedral (k, i, j, m) on a smallest cycle through it,
    the one with the smallest canonical key (see ``_pick_dihedral``), so the key does not depend
    on atom numbering. Angle and dihedral keys are in the orientation ``schema.canonical_order``
    gives.

    A descriptor reads ``{elem}_{hyb}_cn{cn}`` with ``cn`` counted in the reactant. A bond key is
    ``{A}--{action}:{ring}--{B}`` with the descriptors sorted as strings and the ring tag taken
    from the union graph. When a transition metal is an atom of a forming or breaking bond, or is
    bonded in either graph to one, every key ends in ``@<M>[+<M>...]`` (sorted, unique).

    Args:
        symbols: Element symbols, one per atom.
        x_r: Reactant positions in Angstrom, shape ``(3N,)`` or ``(N, 3)``.
        x_p: Product positions, same shape and atom order.

    Returns:
        The diff.

    Raises:
        ValueError: If a position is not finite, the shapes differ or are not ``(3N,)`` or
            ``(N, 3)``, an element is unknown, or no bond changes.
    """
    _check_symbols(symbols)
    pos_r = _positions(symbols, x_r, "x_r")
    pos_p = _positions(symbols, x_p, "x_p")
    n = len(symbols)
    graph_r, graph_p = _graph(symbols, pos_r), _graph(symbols, pos_p)
    forming = tuple(sorted(graph_p - graph_r))
    breaking = tuple(sorted(graph_r - graph_p))
    if not forming and not breaking:
        raise ValueError("no bond changes between the reactant and the product")
    adj_r = _adjacency(n, graph_r)
    adj_p = _adjacency(n, graph_p)
    adj_u = _adjacency(n, graph_r | graph_p)
    cn = tuple(len(a) for a in adj_r)
    desc = [f"{s}_{hyb_label(s, c)}_cn{c}" for s, c in zip(symbols, cn, strict=True)]

    context = _metal_context(symbols, graph_r | graph_p, forming + breaking)

    bonds: list[ActivePrimitive] = []
    ring_of: dict[Edge, str] = {}
    for action, edges in (("forming", forming), ("breaking", breaking)):
        for i, j in edges:
            ring = _ring_tag(adj_u, i, j)
            ring_of[(i, j)] = ring
            a, b = sorted((desc[i], desc[j]))
            bonds.append(_active("bond", (i, j), f"{a}--{action}:{ring}--{b}{context}", action))

    active = [b.primitive.atoms for b in bonds]
    angle_atoms: dict[tuple[int, ...], ActivePrimitive] = {}
    for e1, e2 in combinations(active, 2):
        shared = set(e1) & set(e2)
        if len(shared) != 1:
            continue
        c = next(iter(shared))
        o1, o2 = next(iter(set(e1) - {c})), next(iter(set(e2) - {c}))
        if tuple(sorted((o1, o2))) in graph_r | graph_p:
            continue
        atoms, key = _oriented((o1, c, o2), (desc[o1], desc[c], desc[o2]))
        angle_atoms[atoms] = _active("angle", atoms, key + context, None)

    dihedral_atoms: dict[tuple[int, ...], ActivePrimitive] = {}
    for i, j in forming:
        if ring_of[(i, j)] in ("acyclic", "ring3"):
            continue
        pick = _pick_dihedral(adj_u, adj_p, desc, i, j)
        if pick is not None:
            atoms, key = pick
            dihedral_atoms[atoms] = _active("dihedral", atoms, key + context, None)

    return ReactionDiff(
        forming=forming,
        breaking=breaking,
        bonds=tuple(bonds),
        angles=tuple(angle_atoms[a] for a in sorted(angle_atoms)),
        dihedrals=tuple(dihedral_atoms[a] for a in sorted(dihedral_atoms)),
        reactant_bonds=tuple(sorted(graph_r)),
        product_bonds=tuple(sorted(graph_p)),
        cn=cn,
    )


__all__ = [
    "HYB_LABELS",
    "ActivePrimitive",
    "ReactionDiff",
    "covalent_graph",
    "diff_reactant_product",
    "hyb_label",
]
