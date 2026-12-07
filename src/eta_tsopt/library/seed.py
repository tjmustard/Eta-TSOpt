"""Tier 1.5 seeding: hold the table's bond, angle and dihedral targets, relax the rest.

``seed_tier15`` diffs a reactant and a product, looks the changed bonds (required) and the coupled
angles and dihedrals (optional) up in a ``MotifTable``, and sets each target to the prior (A6a) or
to the prior shifted by the Hammond slope times the reaction energy (A6b, clipped to the entry's
bounds). It puts the IDPP midpoint on those targets, relaxes everything else on the caller's
objective with the targets frozen, checks the result for collisions, and returns a ``Tier15Seed``
that ``Subspace2NProber`` accepts. It invents no value: a bond with no prior is ``no_prior``.

Units: Angstrom, radians, Hartree. The relaxation is coarse (``fmax``, default ``FMAX_PHYSICAL``)
and the prober's default ``pre_relax=True`` tightens it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Final, Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.coords.base import wrap_angle
from eta_tsopt.coords.constants import COVALENT_RADII_ANG, LINEAR_ANGLE_DEG
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library.matcher import ActivePrimitive, diff_reactant_product
from eta_tsopt.library.schema import LOOKUP_LEVELS, LookupResult, MotifTable
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.neb_idpp import IDPPInterpolator
from eta_tsopt.opt.objective import Objective
from eta_tsopt.probe.subspace_2n import DELTA_ANGULAR_RAD
from eta_tsopt.types import InternalPrimitive

MIN_NONBONDED_ANG: Final = 1.2
"""Smallest allowed distance, Angstrom, of a pair bonded in neither the reactant nor the product."""

BONDED_FLOOR_RATIO: Final = 0.6
"""Smallest allowed distance of a bonded pair, as a fraction of its covalent radius sum."""

ACTIVE_TOL: Final = 1e-6
"""Largest allowed deviation of an active primitive from its target (Angstrom, radians)."""

TIER15_STOP_REASONS: Final = (
    "seeded",
    "no_prior",
    "invalid_delta_e",
    "enforce_failed",
    "relax_not_converged",
    "active_drift",
    "collision",
    "calculator_error",
    "coordinate_error",
)
"""Every value ``Tier15Seed.stop_reason`` can take."""

Vector = NDArray[np.float64]
AtomsKey = tuple[tuple[int, ...], str]
ExcludedKey = tuple[tuple[int, ...], str, str]


@dataclass(frozen=True, eq=False)
class Tier15Seed:
    """The outcome of ``seed_tier15``. Every stop returns one; none raises (ADR-0008).

    ``Subspace2NProber().probe(objective, seed.x, seed.active)`` is the handoff. The prober's
    default ``pre_relax=True`` tightens this coarse relaxation to ``FMAX_PROBE``; keep it unless
    ``fmax=FMAX_PROBE`` was passed here.

    ``active``, ``keys``, ``q_target``, ``levels``, ``theories`` and ``approved`` have one entry
    per seeded primitive, in that order: the bonds (forming, then breaking), the kept angles, the
    seeded dihedrals. Before the relaxation has run they are empty on a stop.

    Attributes:
        converged: ``True`` iff ``stop_reason == "seeded"``.
        stop_reason: One of ``TIER15_STOP_REASONS``.
        mode: ``"A6a"`` (the prior) or ``"A6b"`` (the prior shifted by the Hammond slope).
        x: The geometry, shape ``(3N,)``, Angstrom, read-only. ``x_r`` on a stop before the
            relaxation ran; otherwise the relaxed geometry (or the last good point of a failed
            relaxation).
        active: The seeded primitives, weight 1.0, atoms in the key's orientation.
        keys: The motif key of each.
        q_target: The target of each: Angstrom or radians, read-only.
        levels: The fallback level that hit for each (1, 2 or 3).
        theories: The ``theory`` of the entry's first provenance record, or ``None``.
        approved: The entry's ``approved`` flag for each.
        clipped: The keys whose A6b target a bound moved.
        unseeded: ``(atoms, key)`` of each angle or dihedral with no prior.
        excluded: ``(atoms, key, "near_linear")`` of each angle the prober would refuse (F2).
        missing_keys: The bond keys with no prior (sorted, without repeats); set on ``no_prior``.
        delta_e_rxn_eh: The reaction energy used (A6b), else ``None``.
        delta_e_source: ``"caller"`` or ``"single_point"`` (A6b), else ``None``.
        ready_for_probe: Every active angle at ``x`` is inside the prober's window.
        diagnostics: ``idpp_converged``, ``perturbed_images``, ``enforce_max_dev``,
            ``active_max_dev``, ``nonbonded_min``, ``bonded_ratio_min``, ``relax_converged``,
            ``relax_n_grad_calls`` and ``n_grad_calls`` (every gradient call of this seed on the
            objective); a stage that did not run leaves its entries ``None``.
    """

    converged: bool
    stop_reason: str
    mode: str
    x: Vector
    active: tuple[InternalPrimitive, ...]
    keys: tuple[str, ...]
    q_target: Vector
    levels: tuple[int, ...]
    theories: tuple[str | None, ...]
    approved: tuple[bool, ...]
    clipped: tuple[str, ...]
    unseeded: tuple[AtomsKey, ...]
    excluded: tuple[ExcludedKey, ...]
    missing_keys: tuple[str, ...]
    delta_e_rxn_eh: float | None
    delta_e_source: Literal["caller", "single_point"] | None
    ready_for_probe: bool
    diagnostics: dict[str, Any] = field(default_factory=dict)


@dataclass
class _Plan:
    """The look-up result of one reaction, before any geometry work."""

    missing: list[str] = field(default_factory=list)
    seeded: list[tuple[ActivePrimitive, LookupResult]] = field(default_factory=list)
    unseeded: list[AtomsKey] = field(default_factory=list)


def _flat(x: ArrayLike, n_atoms: int, name: str) -> Vector:
    """Return ``x`` as a new finite ``(3N,)`` float64 array."""
    arr = np.array(x, dtype=np.float64)
    if arr.shape == (n_atoms, 3):
        arr = arr.reshape(-1)
    if arr.shape != (3 * n_atoms,):
        raise ValueError(
            f"{name} has shape {arr.shape}; expected ({3 * n_atoms},) or ({n_atoms}, 3)"
        )
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} is not finite")
    return arr


def _check_arguments(
    n_atoms: int,
    hammond_shift: bool,
    delta_e_rxn_eh: float | None,
    max_fallback_level: int,
    fmax: float,
    max_steps: int,
) -> None:
    if max_fallback_level not in LOOKUP_LEVELS:
        raise ValueError(f"max_fallback_level must be one of {LOOKUP_LEVELS}")
    if not (isinstance(fmax, int | float) and math.isfinite(fmax) and fmax > 0.0):
        raise ValueError(f"fmax must be finite and > 0, got {fmax!r}")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError(f"max_steps must be an int >= 1, got {max_steps!r}")
    if delta_e_rxn_eh is not None and not hammond_shift:
        raise ValueError("delta_e_rxn_eh is only used with hammond_shift=True")
    if n_atoms < 1:
        raise ValueError("the template has no atoms")


def _measure(values: Vector, targets: Vector, active: tuple[InternalPrimitive, ...]) -> float:
    """Return ``max |q - target|``, wrapped for the dihedrals."""
    delta = values - targets
    periodic = np.array([p.kind == "dihedral" for p in active], dtype=bool)
    delta[periodic] = wrap_angle(delta[periodic])
    return float(np.abs(delta).max(initial=0.0))


def _collisions(
    symbols: list[str],
    x: Vector,
    bonded: frozenset[tuple[int, int]],
) -> tuple[float | None, float | None]:
    """Return the smallest non-bonded distance and the smallest bonded radius ratio.

    Either is ``None`` when the molecule has no pair of that kind.
    """
    pos = x.reshape(-1, 3)
    nonbonded_min: float | None = None
    ratio_min: float | None = None
    n = len(symbols)
    for i in range(n):
        for j in range(i + 1, n):
            r = float(np.linalg.norm(pos[i] - pos[j]))
            if (i, j) in bonded:
                ratio = r / (COVALENT_RADII_ANG[symbols[i]] + COVALENT_RADII_ANG[symbols[j]])
                ratio_min = ratio if ratio_min is None else min(ratio_min, ratio)
            else:
                nonbonded_min = r if nonbonded_min is None else min(nonbonded_min, r)
    return nonbonded_min, ratio_min


def seed_tier15(
    objective: Objective,
    x_r: ArrayLike,
    x_p: ArrayLike,
    table: MotifTable,
    *,
    hammond_shift: bool = False,
    delta_e_rxn_eh: float | None = None,
    max_fallback_level: int = 1,
    require_approved: bool = False,
    fmax: float = FMAX_PHYSICAL,
    max_steps: int = 200,
    idpp: IDPPInterpolator | None = None,
) -> Tier15Seed:
    """Seed a Tier 1.5 geometry from a motif prior table.

    Each changed bond of the reactant/product diff needs a prior; each coupled angle or dihedral
    is seeded when it has one. The targets are the entries' ``median_val`` (A6a) or, with
    ``hammond_shift``, ``median_val + hammond_slope * delta_e_rxn_eh`` clipped by ``min_bound``
    and ``max_bound`` where set (A6b). An angle whose target is not in ``(DELTA_ANGULAR_RAD,
    radians(LINEAR_ANGLE_DEG) - DELTA_ANGULAR_RAD]`` is left free and listed in ``excluded``,
    because the prober raises on it (F2). The targets are enforced on the IDPP image
    ``path.path[1]`` (the midpoint when ``idpp`` has one interior image, the default), then
    everything else is relaxed on ``objective`` with the targets frozen.

    ``max_fallback_level=1`` (exact keys only) is the default because every lower-level hit in the
    shipped table crosses a mechanism (mission F3). The order of ``MotifTable.lookup`` is TJ's and
    is unchanged.

    The handoff is ``Subspace2NProber().probe(objective, seed.x, seed.active)``. Its default
    ``pre_relax=True`` tightens this coarse relaxation to ``FMAX_PROBE``; keep it unless
    ``fmax=FMAX_PROBE`` was passed here.

    Args:
        objective: The calculator bound to the reaction's template; the relaxation runs on it.
        x_r: Reactant coordinates, Angstrom, shape ``(3N,)`` or ``(N, 3)``.
        x_p: Product coordinates of the same atoms in the same order.
        table: The prior table.
        hammond_shift: Use A6b instead of A6a.
        delta_e_rxn_eh: The reaction energy in Hartree (A6b only). When ``None`` it is the
            single-point energy of ``x_p`` minus that of ``x_r`` on ``objective`` (2 gradient
            calls).
        max_fallback_level: The deepest ``MotifTable.lookup`` level to use, 1, 2 or 3.
        require_approved: Count only entries TJ has approved.
        fmax: Relaxation threshold in Hartree/Angstrom.
        max_steps: Relaxation step cap.
        idpp: The IDPP interpolator; ``None`` gives ``IDPPInterpolator(n_images=1)``.

    Returns:
        The seed. ``stop_reason`` says why it stopped; ``seeded`` is the only success.

    Raises:
        ValueError: On an argument error only: shapes that do not match the template's atoms,
            ``max_fallback_level`` not in ``LOOKUP_LEVELS``, ``fmax`` not finite and positive,
            ``max_steps < 1``, a ``delta_e_rxn_eh`` given without ``hammond_shift``, or a diff
            that cannot be made (no bond changes, an unknown element, identical end points).
    """
    symbols = list(objective.template.symbols)
    n_atoms = len(symbols)
    _check_arguments(n_atoms, hammond_shift, delta_e_rxn_eh, max_fallback_level, fmax, max_steps)
    xr = _flat(x_r, n_atoms, "x_r")
    xp = _flat(x_p, n_atoms, "x_p")
    diff = diff_reactant_product(symbols, xr, xp)
    mode = "A6b" if hammond_shift else "A6a"
    grad0 = objective.n_grad_calls
    diagnostics: dict[str, Any] = {
        "idpp_converged": None,
        "perturbed_images": None,
        "enforce_max_dev": None,
        "active_max_dev": None,
        "nonbonded_min": None,
        "bonded_ratio_min": None,
        "relax_converged": None,
        "relax_n_grad_calls": None,
        "n_grad_calls": 0,
    }

    def stop(
        reason: str,
        x: Vector | None = None,
        *,
        active: tuple[InternalPrimitive, ...] = (),
        keys: tuple[str, ...] = (),
        q_target: Vector | None = None,
        results: tuple[LookupResult, ...] = (),
        clipped: tuple[str, ...] = (),
        unseeded: tuple[AtomsKey, ...] = (),
        excluded: tuple[ExcludedKey, ...] = (),
        missing: tuple[str, ...] = (),
        delta_e: float | None = None,
        delta_e_source: Literal["caller", "single_point"] | None = None,
        ready: bool = False,
    ) -> Tier15Seed:
        out_x = (xr if x is None else x).copy()
        out_x.setflags(write=False)
        targets = np.zeros(0) if q_target is None else q_target.copy()
        targets.setflags(write=False)
        diagnostics["n_grad_calls"] = objective.n_grad_calls - grad0
        return Tier15Seed(
            converged=reason == "seeded",
            stop_reason=reason,
            mode=mode,
            x=out_x,
            active=active,
            keys=keys,
            q_target=targets,
            levels=tuple(r.level for r in results if r.level is not None),
            theories=tuple(r.theory for r in results),
            approved=tuple(r.approved for r in results),
            clipped=clipped,
            unseeded=unseeded,
            excluded=excluded,
            missing_keys=missing,
            delta_e_rxn_eh=delta_e,
            delta_e_source=delta_e_source,
            ready_for_probe=ready,
            diagnostics=diagnostics,
        )

    # --- the look-up: bonds are required, angles and dihedrals are optional (F1)
    plan = _Plan()
    for item in diff.bonds:
        hit = table.lookup(
            item.key, max_level=max_fallback_level, require_approved=require_approved
        )
        if hit.entry is None:
            plan.missing.append(item.key)
        else:
            plan.seeded.append((item, hit))
    if plan.missing:
        return stop("no_prior", missing=tuple(sorted(set(plan.missing))))
    for item in (*diff.angles, *diff.dihedrals):
        hit = table.lookup(
            item.key, max_level=max_fallback_level, require_approved=require_approved
        )
        if hit.entry is None:
            plan.unseeded.append((item.primitive.atoms, item.key))
        else:
            plan.seeded.append((item, hit))
    unseeded = tuple(plan.unseeded)

    # --- the reaction energy (A6b only)
    delta_e: float | None = None
    source: Literal["caller", "single_point"] | None = None
    if hammond_shift:
        try:
            if delta_e_rxn_eh is not None:
                delta_e, source = float(delta_e_rxn_eh), "caller"
            else:
                delta_e = objective.at(xp).energy_eh - objective.at(xr).energy_eh
                source = "single_point"
        except CalculatorError:
            return stop("calculator_error", unseeded=unseeded)
        if not math.isfinite(delta_e):
            return stop(
                "invalid_delta_e", unseeded=unseeded, delta_e=delta_e, delta_e_source=source
            )

    # --- the targets, and the near-linear exclusion (F2)
    limit = math.radians(LINEAR_ANGLE_DEG) - DELTA_ANGULAR_RAD
    kept: list[tuple[ActivePrimitive, LookupResult, float]] = []
    excluded: list[ExcludedKey] = []
    clipped: list[str] = []
    for item, hit in plan.seeded:
        entry = hit.entry
        assert entry is not None
        target = entry.median_val
        if hammond_shift:
            assert delta_e is not None
            target = entry.median_val + entry.hammond_slope * delta_e
            moved = target
            if entry.min_bound is not None:
                moved = max(moved, entry.min_bound)
            if entry.max_bound is not None:
                moved = min(moved, entry.max_bound)
            if moved != target:
                clipped.append(item.key)
            target = moved
        if item.primitive.kind == "angle" and not DELTA_ANGULAR_RAD < target <= limit:
            excluded.append((item.primitive.atoms, item.key, "near_linear"))
            continue
        kept.append((item, hit, target))
    active = tuple(item.primitive for item, _, _ in kept)
    keys = tuple(item.key for item, _, _ in kept)
    results = tuple(hit for _, hit, _ in kept)
    q_target = np.array([t for _, _, t in kept], dtype=np.float64)
    k = len(active)
    common: dict[str, Any] = {
        "active": active,
        "keys": keys,
        "q_target": q_target,
        "results": results,
        "clipped": tuple(clipped),
        "unseeded": unseeded,
        "excluded": tuple(excluded),
        "delta_e": delta_e,
        "delta_e_source": source,
    }

    # --- the geometry: the IDPP midpoint on the targets
    path = (idpp or IDPPInterpolator(n_images=1)).interpolate(xr, xp)
    x_mid = np.array(path.path[1], dtype=np.float64)
    diagnostics["idpp_converged"] = bool(path.converged[0])
    diagnostics["perturbed_images"] = list(path.perturbed_images)
    coords = GeodesicInternals(symbols, active)
    try:
        coords.build(x_mid)
        x_t = coords.enforce(x_mid, range(k), q_target)
        diagnostics["enforce_max_dev"] = _measure(coords.values(x_t)[:k], q_target, active)
    except CoordinateError:
        return stop("enforce_failed", **common)

    # --- the relaxation: everything but the targets, on the caller's objective
    minimizer = GeodesicMinimizer(
        coords, fmax=fmax, max_steps=max_steps, frozen_primitive_indices=range(k)
    )
    try:
        relaxed = minimizer.minimize(objective, x_t)
    except CalculatorError:
        return stop("calculator_error", **common)
    except CoordinateError:
        return stop("coordinate_error", **common)
    x = np.array(relaxed.x, dtype=np.float64)
    diagnostics["relax_converged"] = bool(relaxed.converged)
    diagnostics["relax_n_grad_calls"] = int(relaxed.n_grad_calls)
    if not relaxed.converged:
        reason = relaxed.diagnostics.get("stop_reason")
        if reason in ("calculator_error", "coordinate_error"):
            return stop(str(reason), x, **common)
        return stop("relax_not_converged", x, **common)

    # --- the checks at the result
    try:
        coords.build(x)
        values = coords.values(x)[:k]
    except CoordinateError:
        return stop("coordinate_error", x, **common)
    diagnostics["active_max_dev"] = _measure(values, q_target, active)
    bonded = frozenset((*diff.reactant_bonds, *diff.product_bonds))
    nonbonded_min, ratio_min = _collisions(symbols, x, bonded)
    diagnostics["nonbonded_min"] = nonbonded_min
    diagnostics["bonded_ratio_min"] = ratio_min
    ready = all(
        DELTA_ANGULAR_RAD < float(v) <= limit
        for p, v in zip(active, values, strict=True)
        if p.kind == "angle"
    )
    if diagnostics["active_max_dev"] > ACTIVE_TOL:
        return stop("active_drift", x, ready=ready, **common)
    if (nonbonded_min is not None and nonbonded_min < MIN_NONBONDED_ANG) or (
        ratio_min is not None and ratio_min < BONDED_FLOOR_RATIO
    ):
        return stop("collision", x, ready=ready, **common)
    return stop("seeded", x, ready=ready, **common)


__all__ = [
    "ACTIVE_TOL",
    "BONDED_FLOOR_RATIO",
    "MIN_NONBONDED_ANG",
    "TIER15_STOP_REASONS",
    "Tier15Seed",
    "seed_tier15",
]
