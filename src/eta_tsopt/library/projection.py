"""Tier 1: put a conserved 3D core onto a substrate, relax the rest, and gate the result.

``match_core`` finds a template's core on a geometry's connectivity graph and fits each fragment
rigidly onto the core coordinates. ``project_conserved_core`` then sets the matched atoms to the
core, carries every other atom with its nearest matched atom, relaxes with every core pair frozen,
and applies the Tier 1 gate to the force the environment puts on the template's active bonds
(mission release-0.6.0, sections 5.4 and 5.5).

Units: Angstrom, Hartree, Hartree/Angstrom.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any, Final

import numpy as np
import scipy.linalg  # type: ignore[import-untyped]
from numpy.typing import ArrayLike, NDArray
from rdkit import Chem

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library.cores import CoreTemplate3D
from eta_tsopt.library.matcher import covalent_graph
from eta_tsopt.opt.irc import kabsch_rmsd
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.objective import Objective, ObjectiveValue
from eta_tsopt.types import InternalPrimitive

TIER1_GATE_EH_PER_ANG: Final = 0.08
"""A stated rule, not a cited value (the handoff's number): the Tier 1 gate, Hartree/Angstrom."""

CORE_FIT_RMSD_MAX_ANG: Final = 0.5
"""A stated rule, not a cited value: the largest fit RMSD at which a template is eligible."""

CORE_MAX_MATCHES: int = 10000
"""A stated rule, not a cited value: the cap on substructure matches."""

CLASH_MIN_ANG: Final = 0.5
"""A stated rule, not a cited value: the closest a non-bonded pair may be after the snap."""

PROJECTION_STOP_REASONS: Final = ("projected", "no_match", "coordinate_error", "relax_failed")
"""Every value ``CoreProjection.stop_reason`` can take."""

_COLLINEAR_TOL_ANG: Final = 1e-3

Vector = NDArray[np.float64]


def _readonly(values: ArrayLike) -> Vector:
    array = np.array(values, dtype=np.float64).reshape(-1)
    array.flags.writeable = False
    return array


@dataclass(frozen=True)
class CoreMatch:
    """The outcome of ``match_core``.

    Attributes:
        matched: Whether the SMARTS matched at all.
        n_matches: Matches found, up to ``CORE_MAX_MATCHES``.
        truncated: Whether the match list reached that cap.
        atom_map: The picked match: target atom indices in map order; empty without a match.
        fit_rmsd: RMSD of the matched atoms from the core after the fits; NaN without a match.
        x_fit: The fitted geometry, ``(3N,)``, read-only; the input without a match.
    """

    matched: bool
    n_matches: int
    truncated: bool
    atom_map: tuple[int, ...]
    fit_rmsd: float
    x_fit: Vector


@dataclass(frozen=True)
class CoreProjection:
    """The outcome of ``project_conserved_core``.

    Attributes:
        matched: Whether the SMARTS matched.
        stop_reason: One of ``PROJECTION_STOP_REASONS``.
        x: Geometry ``(3N,)``, read-only: relaxed when ``projected``, the minimiser's last good
            point on ``relax_failed``, the snapped geometry on a clash, the input on ``no_match``.
        atom_map: Target atom indices in map order.
        n_matches: Matches found.
        truncated: Whether the match list reached the cap.
        fit_rmsd: RMSD of the matched atoms after the per-fragment fits.
        core_rmsd: Kabsch-aligned RMSD of the core atoms of ``x`` from the core coordinates.
        relax_converged: Whether the frozen-core relaxation converged.
        active: The template's active bonds in target indices, weight 1.0.
        gate_norm: Norm of the multipliers on the active bonds, Hartree/Angstrom; NaN when the
            gate did not run.
        gate_passed: ``gate_norm < tier1_gate``; False when the gate did not run.
        core_cart_grad_norm: Norm of the Cartesian gradient on the core atoms (diagnostic).
        n_grad_calls: Gradient evaluations spent by this call.
        n_hess_calls: Hessian evaluations spent by this call.
        diagnostics: ``template_id``, and the minimiser's stop reason and steps when it ran.
    """

    matched: bool
    stop_reason: str
    x: Vector
    atom_map: tuple[int, ...]
    n_matches: int
    truncated: bool
    fit_rmsd: float
    core_rmsd: float
    relax_converged: bool
    active: tuple[InternalPrimitive, ...]
    gate_norm: float
    gate_passed: bool
    core_cart_grad_norm: float
    n_grad_calls: int
    n_hess_calls: int
    diagnostics: dict[str, Any] = field(default_factory=dict)


def _neighbours(n: int, edges: frozenset[tuple[int, int]]) -> list[list[int]]:
    adjacency: list[list[int]] = [[] for _ in range(n)]
    for i, j in sorted(edges):
        adjacency[i].append(j)
        adjacency[j].append(i)
    return [sorted(a) for a in adjacency]


def _components(adjacency: Sequence[Sequence[int]]) -> list[list[int]]:
    seen: set[int] = set()
    found: list[list[int]] = []
    for start in range(len(adjacency)):
        if start in seen:
            continue
        seen.add(start)
        members, stack = [start], [start]
        while stack:
            for v in adjacency[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    members.append(v)
                    stack.append(v)
        found.append(sorted(members))
    return found


def _connectivity_mol(symbols: Sequence[str], edges: frozenset[tuple[int, int]]) -> Chem.Mol:
    editable = Chem.RWMol()
    for symbol in symbols:
        atom = Chem.Atom(symbol)
        atom.SetNoImplicit(True)
        editable.AddAtom(atom)
    for i, j in sorted(edges):
        editable.AddBond(i, j, Chem.BondType.UNSPECIFIED)
    mol = editable.GetMol()
    mol.UpdatePropertyCache(strict=False)
    return mol


def _fit(
    positions: Vector,
    components: Sequence[Sequence[int]],
    atom_map: Sequence[int],
    core: Vector,
) -> tuple[Vector, float]:
    """Move each fragment holding matched atoms rigidly onto the core; return the RMSD too."""
    moved = positions.copy()
    for members in components:
        inside = set(members)
        rows = [k for k, atom in enumerate(atom_map) if atom in inside]
        if not rows:
            continue
        p = positions[[atom_map[k] for k in rows]]
        q = core[rows]
        pc, qc = p.mean(axis=0), q.mean(axis=0)
        rotation = np.eye(3)
        if len(rows) >= 3 and np.linalg.svd(p - pc, compute_uv=False)[1] > _COLLINEAR_TOL_ANG:
            # Kabsch with a proper rotation, as in opt.neb_idpp.kabsch_align.
            u, _, vt = np.linalg.svd((p - pc).T @ (q - qc))
            u[:, -1] *= np.sign(np.linalg.det(u @ vt))
            rotation = u @ vt
        indices = list(members)
        moved[indices] = (positions[indices] - pc) @ rotation + qc
    difference = moved[list(atom_map)] - core
    return moved, float(np.sqrt(np.sum(difference**2) / len(atom_map)))


def match_core(
    symbols: Sequence[str],
    x: ArrayLike,
    template: CoreTemplate3D,
    *,
    required_bonds: Collection[tuple[int, ...]] | None = None,
) -> CoreMatch:
    """Match a template's core on the connectivity graph of ``x`` and fit it; no calculator.

    Args:
        symbols: Element symbols, one per atom.
        x: Coordinates in Angstrom, shape ``(3N,)`` or ``(N, 3)``; never modified.
        template: The core template.
        required_bonds: Sorted atom pairs the mapped active bonds should equal, or ``None``.

    Returns:
        The match with the lowest ``fit_rmsd``; ties go to the smallest map-ordered atom tuple.
        With ``required_bonds``, the choice is among the matches whose mapped active bonds equal
        that set, if there is one. ``n_matches`` and ``truncated`` count every match.

    Raises:
        ValueError: If an element is unknown, the shape is wrong or a value is not finite.
    """
    flat = np.array(x, dtype=np.float64)
    edges = covalent_graph(symbols, flat)
    positions = flat.reshape(-1, 3)
    pattern = Chem.MolFromSmarts(template.core_smarts)
    order = [atom.GetAtomMapNum() - 1 for atom in pattern.GetAtoms()]
    found = _connectivity_mol(symbols, edges).GetSubstructMatches(
        pattern, uniquify=False, useChirality=False, maxMatches=CORE_MAX_MATCHES
    )
    if not found:
        return CoreMatch(False, 0, False, (), math.nan, _readonly(positions))
    components = _components(_neighbours(len(symbols), edges))
    core = np.array(template.core_coords, dtype=np.float64)
    required = None if required_bonds is None else set(required_bonds)
    best: tuple[float, tuple[int, ...], Vector] | None = None
    best_required: tuple[float, tuple[int, ...], Vector] | None = None
    for match in found:
        in_map_order = [0] * len(order)
        for query_index, target in enumerate(match):
            in_map_order[order[query_index]] = target
        atom_map = tuple(in_map_order)
        moved, rmsd = _fit(positions, components, atom_map, core)
        if best is None or (rmsd, atom_map) < best[:2]:
            best = (rmsd, atom_map, moved)
        if required is not None and required == {
            tuple(sorted(atom_map[a] for a in p.atoms)) for p in template.active_primitives
        }:
            if best_required is None or (rmsd, atom_map) < best_required[:2]:
                best_required = (rmsd, atom_map, moved)
    best = best_required or best
    assert best is not None
    return CoreMatch(
        True,
        len(found),
        len(found) >= CORE_MAX_MATCHES,
        best[1],
        best[0],
        _readonly(best[2]),
    )


def _snap(
    x_fit: Vector, adjacency: Sequence[Sequence[int]], atom_map: Sequence[int], core: Vector
) -> Vector:
    """Set the matched atoms to the core and carry every other atom with its anchor."""
    snapped = x_fit.copy()
    anchor = {atom: atom for atom in atom_map}
    queue = deque(sorted(atom_map))
    while queue:
        u = queue.popleft()
        for v in adjacency[u]:
            if v not in anchor:
                anchor[v] = anchor[u]
                queue.append(v)
    shift = {atom: core[k] - x_fit[atom] for k, atom in enumerate(atom_map)}
    for atom, owner in anchor.items():
        snapped[atom] = x_fit[atom] + shift[owner]
    snapped[list(atom_map)] = core
    return snapped


def _clashes(positions: Vector, edges: frozenset[tuple[int, int]]) -> bool:
    return any(
        (i, j) not in edges and np.linalg.norm(positions[i] - positions[j]) < CLASH_MIN_ANG
        for i, j in combinations(range(len(positions)), 2)
    )


class _KeepsError:
    """An objective that remembers the calculator error the minimiser would turn into a result."""

    def __init__(self, objective: Objective) -> None:
        self._objective = objective
        self.error: CalculatorError | None = None

    def at(self, x_ang: ArrayLike, hessian: bool = False) -> ObjectiveValue:
        try:
            return self._objective.at(x_ang, hessian=hessian)
        except CalculatorError as exc:
            self.error = exc
            raise

    def __getattr__(self, name: str) -> Any:
        return getattr(self._objective, name)


def project_conserved_core(
    objective: Objective,
    x: ArrayLike,
    template: CoreTemplate3D,
    *,
    fmax: float = FMAX_PHYSICAL,
    max_steps: int = 200,
    tier1_gate: float = TIER1_GATE_EH_PER_ANG,
    required_bonds: Collection[tuple[int, ...]] | None = None,
) -> CoreProjection:
    """Project a conserved core onto ``x``, relax the rest and apply the Tier 1 gate.

    A failure of the chemistry or the coordinates is a result, not an exception. A calculator
    failure is not converted: any ``CalculatorError``, during the relaxation or at the gate's
    gradient call, propagates unchanged (the caller counts the calls spent).

    Args:
        objective: The calculator bound to its molecule.
        x: Coordinates in Angstrom, shape ``(3N,)``; never modified.
        template: The core template; never modified.
        fmax: Convergence threshold of the frozen-core relaxation, Hartree/Angstrom.
        max_steps: Step cap of the relaxation, ``>= 1``.
        tier1_gate: The gate on ``gate_norm``, Hartree/Angstrom, ``> 0``.
        required_bonds: Passed to ``match_core``.

    Returns:
        The projection.

    Raises:
        ValueError: On a shape mismatch, a non-finite ``x``, ``tier1_gate <= 0`` or
            ``max_steps < 1``.
        CalculatorError: If the calculator fails.
    """
    symbols = objective.template.symbols
    start = np.array(x, dtype=np.float64)
    if start.shape != (3 * len(symbols),) or not np.isfinite(start).all():
        raise ValueError(f"x must be {3 * len(symbols)} finite values, got shape {start.shape}")
    if not tier1_gate > 0:
        raise ValueError(f"tier1_gate must be > 0, got {tier1_gate}")
    if max_steps < 1:
        raise ValueError(f"max_steps must be >= 1, got {max_steps}")
    counts = (objective.n_grad_calls, objective.n_hess_calls)
    match = match_core(symbols, start, template, required_bonds=required_bonds)
    atom_map = match.atom_map
    core = np.array(template.core_coords, dtype=np.float64)
    active = tuple(
        InternalPrimitive(kind="bond", atoms=(atom_map[a], atom_map[b]), weight=1.0)
        for a, b in (p.atoms for p in template.active_primitives)
        if match.matched
    )
    diagnostics: dict[str, Any] = {"template_id": template.template_id}

    def result(
        stop_reason: str,
        geometry: ArrayLike,
        *,
        relax_converged: bool = False,
        gate_norm: float = math.nan,
        cart_norm: float = math.nan,
    ) -> CoreProjection:
        final = _readonly(geometry)
        core_rmsd = (
            kabsch_rmsd(final.reshape(-1, 3)[list(atom_map)], core) if match.matched else math.nan
        )
        return CoreProjection(
            matched=match.matched,
            stop_reason=stop_reason,
            x=final,
            atom_map=atom_map,
            n_matches=match.n_matches,
            truncated=match.truncated,
            fit_rmsd=match.fit_rmsd,
            core_rmsd=core_rmsd,
            relax_converged=relax_converged,
            active=active,
            gate_norm=gate_norm,
            gate_passed=bool(gate_norm < tier1_gate),
            core_cart_grad_norm=cart_norm,
            n_grad_calls=objective.n_grad_calls - counts[0],
            n_hess_calls=objective.n_hess_calls - counts[1],
            diagnostics=diagnostics,
        )

    if not match.matched:
        return result("no_match", start)

    edges = covalent_graph(symbols, start)
    snapped = _snap(match.x_fit.reshape(-1, 3), _neighbours(len(symbols), edges), atom_map, core)
    if _clashes(snapped, edges):
        return result("coordinate_error", snapped)

    # Every core pair, in ascending core-index order.
    frozen = [
        InternalPrimitive(kind="bond", atoms=(atom_map[a], atom_map[b]), weight=1.0)
        for a, b in combinations(range(len(atom_map)), 2)
    ]
    geometry = snapped.reshape(-1)
    watched = _KeepsError(objective)
    converged = False
    try:
        coords = GeodesicInternals(symbols, active_primitives=frozen)
        minimizer = GeodesicMinimizer(
            coords, fmax=fmax, max_steps=max_steps, frozen_primitive_indices=range(len(frozen))
        )
        relaxed = minimizer.minimize(watched, geometry)  # type: ignore[arg-type]
        if watched.error is not None:
            raise watched.error
        diagnostics["minimizer_stop_reason"] = relaxed.diagnostics["stop_reason"]
        diagnostics["minimizer_steps"] = relaxed.diagnostics["n_steps"]
        geometry = relaxed.x
        if relaxed.diagnostics["stop_reason"] == "coordinate_error":
            return result("coordinate_error", geometry)
        if not relaxed.converged:
            return result("relax_failed", geometry)
        converged = True

        gradient = objective.at(geometry).gradient_eh_per_ang
        coords.build(geometry)
        b_frozen = coords.b_matrix(geometry)[: len(frozen)]
    except CoordinateError as exc:
        diagnostics["error"] = str(exc)
        return result("coordinate_error", geometry, relax_converged=converged)

    multipliers = scipy.linalg.lstsq(b_frozen.T, gradient)[0]
    rows = {frozenset(p.atoms): i for i, p in enumerate(frozen)}
    gate_norm = float(np.linalg.norm([multipliers[rows[frozenset(p.atoms)]] for p in active]))
    cart = gradient.reshape(-1, 3)[list(atom_map)]
    return result(
        "projected",
        geometry,
        relax_converged=True,
        gate_norm=gate_norm,
        cart_norm=float(np.linalg.norm(cart)),
    )
