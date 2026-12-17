"""The A2 and A1 bracketed scanners (mission 5.1, 5.2, 5.4 and 5.6).

Both drive :class:`~eta_tsopt.scan.ridge.RidgeScan` with frozen-primitive relaxations, apply the
active-bond wall and the bystander watchdog, and return a :class:`ScanResult` on every outcome.
They differ only in the coordinate system a point is made in: :class:`BracketedBisectionScanner`
(A2) uses geodesic internals, :class:`CartesianSingleCoordScanner` (A1) uses the Cartesians plus
one bond distance. Everything is in Angstrom, radians and Hartree.

Neither scanner optimises a saddle point: it only brackets one and hands back its best point.
"""

import math
import os
import time
from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt import __version__
from eta_tsopt.coords.base import CoordinateSystem, wrap_angle
from eta_tsopt.coords.cartesian_distance import CartesianDistanceCoordinates
from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG, LINEAR_ANGLE_DEG
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CoordinateError
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.objective import Objective
from eta_tsopt.scan.cutoff import (
    K_INIT_ANG_DA,
    MASSES_SOURCE_ARGUMENT,
    MASSES_SOURCE_RDKIT,
    compute_step_cutoff,
    default_masses,
    initial_step_mass,
    mass_atoms,
)
from eta_tsopt.scan.records import ScanRecord, ScanResult, bracket_of
from eta_tsopt.scan.ridge import RidgeScan, Stop, Trial
from eta_tsopt.traj import TrajectoryRecorder, scoped
from eta_tsopt.types import InternalPrimitive

Vector = NDArray[np.float64]
Pair = tuple[int, int]

FMAX_SCAN: Final = FMAX_PHYSICAL / 10
"""Default ``fmax`` of a scan point, Hartree/Angstrom: relaxation noise stays under TJ's margin."""

MAX_RELAX_STEPS: Final = 500
"""Step cap of each constrained relaxation in the scan and the probe.

ADR-0074; DIAGNOSIS3: 200 stopped all six replayed Pd relaxations, which converge in 209-283.
"""

_WALL_FACTOR: Final = 1.55
"""An active bond lengthened past this multiple of the radius sum is a wall (TJ Q6)."""

_CLEAVE_FACTOR: Final = 1.38
"""A bystander bond longer than this multiple of the radius sum has cleaved."""

_DEFAULT_INITIAL_STEP: Final = 0.1
_CONTRACTION_MIN: Final = 1.0 / 3.0 - 1e-12
_CONTRACTION_MAX: Final = 0.5


@dataclass(frozen=True)
class _Setup:
    """What one scan derives from its arguments before the first evaluation."""

    objective: Objective
    x0: Vector
    active: tuple[InternalPrimitive, ...]
    direction: Vector
    q0: Vector
    step_cutoff: float
    initial_step: float
    m_w: float | None
    k_init: float | None
    masses_source: str
    walls: tuple[tuple[int, float], ...]
    bystanders: tuple[Pair, ...]


@dataclass(frozen=True)
class _Point:
    """One relaxed (or failed) point.

    ``stop_reason`` is ``None`` for a point the state machine may see.
    """

    energy_eh: float
    coords: Vector
    active_values: tuple[float, ...]
    relax_converged: bool
    stop_reason: str | None = None
    error: str | None = None
    bystander_pair: Pair | None = None
    relax_stop_reason: str | None = None


class _BracketedScanner(ABC):
    """Settings, setup, the point procedure, the loop and the result of both scanners."""

    _NAME: str

    def __init__(
        self,
        *,
        initial_step: float | None = None,
        contraction: float = 0.5,
        max_total_disp: float = 0.85,
        max_points: int = 60,
        uphill_tolerance: float = 1e-6,
        fmax: float = FMAX_SCAN,
        max_relax_steps: int = MAX_RELAX_STEPS,
        recorder: TrajectoryRecorder | None = None,
    ) -> None:
        """Set the settings that do not depend on a molecule.

        Args:
            initial_step: First step; ``None`` takes ``max(0.1, 2 * step_cutoff)``, and
                for a bond-only direction the smaller of that and ``K_INIT / m_w`` (ADR-0072).
            contraction: Factor on the step at a turnaround, within [1/3, 1/2].
            max_total_disp: Largest ``|displacement|`` evaluated.
            max_points: Largest number of records.
            uphill_tolerance: A point is uphill only above the anchor energy plus this, Eh.
            fmax: Relaxation threshold of every point, Hartree/Angstrom.
            max_relax_steps: Step cap of each relaxation; default ``MAX_RELAX_STEPS`` (500).
            recorder: Where the scan's points go (the ADR-0020 file, stream ``scan.points``, unless
                a ``trajectory_path`` is given) and where its failed relaxations go (stream
                ``scan.relax``); ``None`` (the default) records nothing. It never changes a result.

        Raises:
            ValueError: If a setting is outside its range.
        """
        if not _CONTRACTION_MIN <= contraction <= _CONTRACTION_MAX:
            raise ValueError(f"contraction must be within [1/3, 1/2], got {contraction}")
        if not (math.isfinite(max_total_disp) and max_total_disp > 0.0):
            raise ValueError(f"max_total_disp must be finite and positive, got {max_total_disp}")
        if max_points < 2:
            raise ValueError(f"max_points must be at least 2, got {max_points}")
        if not (math.isfinite(uphill_tolerance) and uphill_tolerance >= 0.0):
            raise ValueError(
                f"uphill_tolerance must be finite and non-negative, got {uphill_tolerance}"
            )
        if not fmax > 0.0:
            raise ValueError(f"fmax must be positive, got {fmax}")
        if max_relax_steps < 1:
            raise ValueError(f"max_relax_steps must be at least 1, got {max_relax_steps}")
        if initial_step is not None and not (math.isfinite(initial_step) and initial_step > 0.0):
            raise ValueError(f"initial_step must be finite and positive, got {initial_step}")
        self._initial_step = initial_step
        self._contraction = contraction
        self._max_total_disp = max_total_disp
        self._max_points = max_points
        self._uphill_tolerance = uphill_tolerance
        self._fmax = fmax
        self._max_relax_steps = max_relax_steps
        self._recorder = recorder

    @abstractmethod
    def _coordinates(
        self, symbols: Sequence[str], active: tuple[InternalPrimitive, ...]
    ) -> CoordinateSystem:
        """Return a fresh coordinate system with the active coordinates at indices 0 to k - 1."""

    def _run(
        self,
        objective: Objective,
        x0: ArrayLike,
        active: tuple[InternalPrimitive, ...],
        direction: Sequence[float],
        *,
        masses: Sequence[float] | None,
        k_eff: float | None,
        motif_max_bound: Mapping[Pair, float] | None,
        bystander_exempt: Sequence[Pair],
        trajectory_path: str | os.PathLike[str] | None,
    ) -> ScanResult:
        """Check the arguments, scan, and write the trajectory when asked."""
        started = time.perf_counter()
        counts = (objective.n_grad_calls, objective.n_hess_calls)
        if trajectory_path is None and self._recorder is not None:
            trajectory_path = self._recorder.path("scan.points")
        setup = self._setup(
            objective,
            x0,
            active,
            direction,
            masses=masses,
            k_eff=k_eff,
            motif_max_bound=motif_max_bound,
            bystander_exempt=bystander_exempt,
        )
        ridge = RidgeScan(
            initial_step=setup.initial_step,
            contraction=self._contraction,
            step_cutoff=setup.step_cutoff,
            max_total_disp=self._max_total_disp,
            max_points=self._max_points,
            uphill_tolerance=self._uphill_tolerance,
        )
        records: list[ScanRecord] = []
        failure = self._pre_relax(setup, ridge, records)
        # The first proposal needs a started scan, so a failed pre-relax never reaches the loop.
        while failure is None:
            proposal = ridge.propose()
            if isinstance(proposal, Stop):
                break
            failure = self._trial_point(setup, ridge, records, proposal)

        if failure is None:
            stop = ridge.stopped
            assert stop is not None  # the loop ends on a Stop or a failure
            stop_reason = stop.reason
        else:
            assert failure.stop_reason is not None
            stop_reason = failure.stop_reason
        result = self._result(setup, ridge, records, stop_reason, failure, counts, started)

        if trajectory_path is not None:
            try:
                result.write_trajectory(trajectory_path)
            except OSError as exc:
                result.diagnostics["trajectory_error"] = str(exc)
        return result

    def _setup(
        self,
        objective: Objective,
        x0: ArrayLike,
        active: tuple[InternalPrimitive, ...],
        direction: Sequence[float],
        *,
        masses: Sequence[float] | None,
        k_eff: float | None,
        motif_max_bound: Mapping[Pair, float] | None,
        bystander_exempt: Sequence[Pair],
    ) -> _Setup:
        """Validate the arguments and derive the scan's fixed data; evaluates nothing."""
        symbols = tuple(objective.template.symbols)
        n_atoms = len(symbols)
        start = np.array(x0, dtype=np.float64)
        if start.shape != (3 * n_atoms,) or not np.isfinite(start).all():
            raise ValueError(f"x0 must be {3 * n_atoms} finite values, got shape {start.shape}")
        _check_active(active, n_atoms)

        unit = np.array(direction, dtype=np.float64)
        if unit.shape != (len(active),) or not np.isfinite(unit).all():
            raise ValueError(f"direction must have {len(active)} finite entries")
        norm = float(np.linalg.norm(unit))
        if norm == 0.0:
            raise ValueError("direction has zero norm")
        unit = unit / norm

        positions = start.reshape(-1, 3)
        for primitive in active:
            if primitive.kind == "angle":
                degrees = _angle_degrees(positions, primitive.atoms)
                if degrees > LINEAR_ANGLE_DEG:
                    raise ValueError(
                        f"active angle {primitive.atoms} is {degrees:.2f} deg at x0, above "
                        f"{LINEAR_ANGLE_DEG} deg"
                    )

        if masses is None:
            values = default_masses(symbols)
            masses_source = MASSES_SOURCE_RDKIT
        else:
            values = tuple(float(m) for m in masses)
            masses_source = MASSES_SOURCE_ARGUMENT
            if len(values) != n_atoms or not all(math.isfinite(m) and m > 0.0 for m in values):
                raise ValueError(f"masses must be {n_atoms} finite positive values")

        bounds = dict(motif_max_bound or {})
        bonds = {_pair(*p.atoms): index for index, p in enumerate(active) if p.kind == "bond"}
        for key, bound in bounds.items():
            if key not in bonds:
                raise ValueError(f"motif_max_bound key {key} is not an active bond (min, max)")
            if not (math.isfinite(bound) and bound > 0.0):
                raise ValueError(f"motif_max_bound[{key}] must be finite and positive")

        exempt: set[Pair] = set()
        for pair in bystander_exempt:
            if len(pair) != 2 or pair[0] == pair[1] or not all(0 <= i < n_atoms for i in pair):
                raise ValueError(f"bystander_exempt pair {pair} is not two distinct atoms")
            exempt.add(_pair(*pair))

        sums = [values[a] + values[b] for a, b in map(mass_atoms, active)]
        step_cutoff = compute_step_cutoff(sums, k_eff)
        m_w: float | None = None
        k_init: float | None = None
        if self._initial_step is None:
            initial_step = max(_DEFAULT_INITIAL_STEP, 2.0 * step_cutoff)
            # ADR-0072: heavier pairs start smaller. Bonds only: K_INIT / m_w would mix A and rad.
            if all(p.kind == "bond" for p in active):
                m_w = initial_step_mass(sums, unit.tolist())
            if m_w is not None:
                k_init = K_INIT_ANG_DA
                initial_step = min(initial_step, K_INIT_ANG_DA / m_w)
            if initial_step <= step_cutoff or math.isclose(
                initial_step, step_cutoff, rel_tol=1e-12, abs_tol=0.0
            ):
                raise ValueError(
                    f"initial_step {initial_step} must be larger than the step cutoff {step_cutoff}"
                )
        else:
            initial_step = self._initial_step
            # Equal within rounding counts as equal: C-C is 2.4 / 24.0, one ulp under 0.1 (R2).
            if initial_step <= step_cutoff or math.isclose(
                initial_step, step_cutoff, rel_tol=1e-12, abs_tol=0.0
            ):
                raise ValueError(
                    f"initial_step {initial_step} must be larger than the step cutoff {step_cutoff}"
                )

        radii = [COVALENT_RADII_ANG[symbol] for symbol in symbols]
        walls = tuple(
            (index, bounds.get(pair, _WALL_FACTOR * (radii[pair[0]] + radii[pair[1]])))
            for pair, index in bonds.items()
        )
        bystanders = tuple(
            (i, j)
            for i in range(n_atoms)
            for j in range(i + 1, n_atoms)
            if (i, j) not in bonds
            and (i, j) not in exempt
            and _distance(positions, i, j) <= COVALENT_FACTOR * (radii[i] + radii[j])
        )

        try:
            coords = self._coordinates(symbols, active)
            coords.build(start)
            q0 = coords.values(start)[: len(active)]
        except CoordinateError:
            # The pre-relax makes the same build, fails the same way and reports it.
            q0 = np.full(len(active), np.nan)
        return _Setup(
            objective=objective,
            x0=start,
            active=active,
            direction=unit,
            q0=q0,
            step_cutoff=step_cutoff,
            initial_step=initial_step,
            m_w=m_w,
            k_init=k_init,
            masses_source=masses_source,
            walls=walls,
            bystanders=bystanders,
        )

    def _pre_relax(
        self, setup: _Setup, ridge: RidgeScan, records: list[ScanRecord]
    ) -> _Point | None:
        """Relax x0 at q0's values and start the scan; return the point if it failed."""
        point = self._make_point(setup, setup.x0, setup.q0)
        failed = point.stop_reason is not None
        records.append(
            ScanRecord(
                step_idx=0,
                displacement=0.0,
                step_size=0.0,
                energy_eh=point.energy_eh,
                direction=1,
                phase="pre_relax",
                active_values=point.active_values,
                outcome="stopped" if failed else "start",
                relax_converged=point.relax_converged,
                coords=point.coords,
            )
        )
        if failed:
            return point
        ridge.start(point.energy_eh)
        return None

    def _trial_point(
        self, setup: _Setup, ridge: RidgeScan, records: list[ScanRecord], trial: Trial
    ) -> _Point | None:
        """Make, record and report one proposed trial; return the point if it stops the scan."""
        anchor = records[ridge.anchor_index]
        targets = setup.q0 + trial.displacement * setup.direction
        for index, primitive in enumerate(setup.active):
            if primitive.kind == "dihedral":
                targets[index] = _wrap_dihedral(targets[index])

        def record(
            energy_eh: float,
            coords: Vector,
            active_values: tuple[float, ...],
            outcome: str,
            relax_converged: bool,
        ) -> None:
            records.append(
                ScanRecord(
                    step_idx=len(records),
                    displacement=trial.displacement,
                    step_size=trial.step_size,
                    energy_eh=energy_eh,
                    direction=trial.direction,
                    phase=trial.phase,
                    active_values=active_values,
                    outcome=outcome,
                    relax_converged=relax_converged,
                    coords=coords,
                )
            )

        # A wall is a crossing: the target is past the threshold and the anchor is not (F5).
        if any(
            targets[index] > threshold and anchor.active_values[index] <= threshold
            for index, threshold in setup.walls
        ):
            record(math.nan, anchor.coords, _floats(targets), "wall", False)
            ridge.observe_wall()
            return None

        point = self._angle_limit(setup, anchor.coords, targets) or self._make_point(
            setup, anchor.coords, targets
        )
        if point.stop_reason is not None:
            record(
                point.energy_eh,
                point.coords,
                point.active_values,
                "stopped",
                point.relax_converged,
            )
            return point
        outcome = ridge.observe_point(point.energy_eh)
        record(point.energy_eh, point.coords, point.active_values, outcome, True)
        return None

    def _angle_limit(self, setup: _Setup, x_anchor: Vector, targets: Vector) -> _Point | None:
        """Return a failed point if an active-angle target leaves (0, ``LINEAR_ANGLE_DEG``]."""
        limit = math.radians(LINEAR_ANGLE_DEG)
        for primitive, target in zip(setup.active, targets, strict=True):
            if primitive.kind == "angle" and not 0.0 < target <= limit:
                return _Point(
                    energy_eh=math.nan,
                    coords=x_anchor,
                    active_values=_floats(targets),
                    relax_converged=False,
                    stop_reason="coordinate_error",
                    error=(
                        f"angle {primitive.atoms} target {math.degrees(target):.2f} deg is outside "
                        f"(0, {LINEAR_ANGLE_DEG}] deg"
                    ),
                )
        return None

    def _make_point(self, setup: _Setup, x_anchor: Vector, targets: Vector) -> _Point:
        """Set the active coordinates, relax the rest and check the bystanders (mission 5.1)."""
        k = len(setup.active)
        held = tuple(range(k))
        symbols = setup.objective.template.symbols
        try:
            coords = self._coordinates(symbols, setup.active)
            coords.build(x_anchor)
            x_target = coords.enforce(x_anchor, held, targets)
        except CoordinateError as exc:
            return _Point(
                energy_eh=math.nan,
                coords=x_anchor,
                active_values=_floats(targets),
                relax_converged=False,
                stop_reason="coordinate_error",
                error=str(exc),
            )
        relaxed = GeodesicMinimizer(
            coords,
            fmax=self._fmax,
            max_steps=self._max_relax_steps,
            frozen_primitive_indices=held,
            recorder=scoped(self._recorder, "scan"),
        ).minimize(setup.objective, x_target)

        stop_reason: str | None = None
        error: str | None = None
        cleaved: Pair | None = None
        relax_stop_reason: str | None = None
        usable = relaxed.converged and math.isfinite(relaxed.energy_eh)
        if not relaxed.converged:
            reason = relaxed.diagnostics["stop_reason"]
            # Kept so a relaxation_failed says which minimiser limit it hit (R28, Pt).
            relax_stop_reason = reason
            if reason in ("calculator_error", "coordinate_error"):
                stop_reason, error = reason, relaxed.diagnostics.get("error")
            else:
                stop_reason = "relaxation_failed"
        elif not usable:
            # The state machine counts a NaN as downhill, so it must never see one (replan R1).
            stop_reason = "calculator_error"
            error = f"non-finite relaxed energy: {relaxed.energy_eh}"
        else:
            cleaved = self._cleaved(setup, relaxed.x)
            if cleaved is not None:
                stop_reason = "bystander_bond_cleaved"
        return _Point(
            energy_eh=relaxed.energy_eh,
            coords=relaxed.x,
            active_values=_floats(coords.values(relaxed.x)[:k]),
            relax_converged=usable,
            stop_reason=stop_reason,
            error=error,
            bystander_pair=cleaved,
            relax_stop_reason=relax_stop_reason,
        )

    def _cleaved(self, setup: _Setup, x: Vector) -> Pair | None:
        """Return the first bystander bond that is too long at ``x``, if any."""
        positions = x.reshape(-1, 3)
        symbols = setup.objective.template.symbols
        for i, j in setup.bystanders:
            limit = _CLEAVE_FACTOR * (
                COVALENT_RADII_ANG[symbols[i]] + COVALENT_RADII_ANG[symbols[j]]
            )
            if _distance(positions, i, j) > limit:
                return i, j
        return None

    def _result(
        self,
        setup: _Setup,
        ridge: RidgeScan,
        records: list[ScanRecord],
        stop_reason: str,
        failure: _Point | None,
        counts: tuple[int, int],
        started: float,
    ) -> ScanResult:
        """Assemble the result and its diagnostics."""
        template = setup.objective.template
        # A failed pre-relax leaves the scan unstarted: its best point is x0 (mission 5.6).
        pre_relax_failed = records[0].outcome == "stopped"
        best_index = ridge.best_index
        best = records[best_index]
        best_coords = setup.x0 if pre_relax_failed else best.coords
        start_energy = records[0].energy_eh

        diagnostics: dict[str, Any] = {
            "stop_reason": stop_reason,
            "scanner": self._NAME,
            "n_points": len(records),
            "n_walls": sum(r.outcome == "wall" for r in records),
            "restarted": ridge.restarted,
            "peak_below_start": bool(math.isfinite(start_energy) and best.energy_eh < start_energy),
            "initial_step": setup.initial_step,
            "m_w_da": setup.m_w,
            "k_init_ang_da": setup.k_init,
            "contraction": self._contraction,
            "max_total_disp": self._max_total_disp,
            "max_points": self._max_points,
            "uphill_tolerance": self._uphill_tolerance,
            "fmax": self._fmax,
            "max_relax_steps": self._max_relax_steps,
            "masses_source": setup.masses_source,
            "provisional_angle_rule": any(p.kind in ("angle", "dihedral") for p in setup.active),
            "ts_version": __version__,
            "relax_stop_reason": None if failure is None else failure.relax_stop_reason,
        }
        if failure is not None:
            if failure.error is not None:
                diagnostics["error"] = failure.error
            if failure.bystander_pair is not None:
                diagnostics["bystander_pair"] = failure.bystander_pair

        return ScanResult(
            converged=stop_reason == "converged",
            stop_reason=stop_reason,
            best_coords=best_coords,
            best_molecule=template.with_coordinates(best_coords),
            best_energy_eh=best.energy_eh,
            best_displacement=best.displacement,
            best_index=best_index,
            bracket=bracket_of(records, best.displacement),
            step_cutoff=setup.step_cutoff,
            final_step=ridge.step,
            direction=_floats(setup.direction),
            active_primitives=setup.active,
            q0_active_values=_floats(setup.q0),
            symbols=tuple(template.symbols),
            records=tuple(records),
            n_grad_calls=setup.objective.n_grad_calls - counts[0],
            n_hess_calls=setup.objective.n_hess_calls - counts[1],
            wall_time_sec=time.perf_counter() - started,
            diagnostics=diagnostics,
        )


class BracketedBisectionScanner(_BracketedScanner):
    """A2: bracket a ridge along a direction over 1 to N geodesic primitives.

    The constructor arguments are those of every bracketed scanner: ``initial_step``,
    ``contraction``, ``max_total_disp``, ``max_points``, ``uphill_tolerance``, ``fmax`` and
    ``max_relax_steps``, all keyword-only.
    """

    _NAME = "A2"

    def _coordinates(
        self, symbols: Sequence[str], active: tuple[InternalPrimitive, ...]
    ) -> CoordinateSystem:
        return GeodesicInternals(symbols, active_primitives=active)

    def scan(
        self,
        objective: Objective,
        x0: ArrayLike,
        active_primitives: Sequence[InternalPrimitive],
        direction: Sequence[float],
        *,
        masses: Sequence[float] | None = None,
        k_eff: float | None = None,
        motif_max_bound: Mapping[Pair, float] | None = None,
        bystander_exempt: Sequence[Pair] = (),
        trajectory_path: str | os.PathLike[str] | None = None,
    ) -> ScanResult:
        """Scan from ``x0`` along ``direction`` in the space of the active primitives.

        Args:
            objective: The calculator bound to its molecule.
            x0: Starting coordinates in Angstrom, shape ``(3N,)``; never modified.
            active_primitives: Bonds, angles or dihedrals that are driven.
            direction: One component per primitive; normalised, 1 rad counting as 1 Å.
            masses: Atomic masses in Da; ``None`` takes the most common isotopes.
            k_eff: Effective curvature that may tighten the step cutoff.
            motif_max_bound: Wall length in Å per active bond, keyed ``(min, max)``.
            bystander_exempt: Atom pairs left out of the bystander watch.
            trajectory_path: Where to write the multi-frame XYZ; ``None`` writes nothing.

        Returns:
            The result, also when the scan stopped on a calculator, coordinate or relaxation
            failure.

        Raises:
            ValueError: If an argument is invalid; raised before any evaluation.
        """
        return self._run(
            objective,
            x0,
            tuple(active_primitives),
            direction,
            masses=masses,
            k_eff=k_eff,
            motif_max_bound=motif_max_bound,
            bystander_exempt=bystander_exempt,
            trajectory_path=trajectory_path,
        )


class CartesianSingleCoordScanner(_BracketedScanner):
    """A1: bracket a ridge along one bond, relaxing in pure Cartesian coordinates.

    The constructor arguments are those of :class:`BracketedBisectionScanner`.
    """

    _NAME = "A1"

    def _coordinates(
        self, symbols: Sequence[str], active: tuple[InternalPrimitive, ...]
    ) -> CoordinateSystem:
        i, j = active[0].atoms
        return CartesianDistanceCoordinates(len(symbols), i, j)

    def scan(
        self,
        objective: Objective,
        x0: ArrayLike,
        bond: Pair,
        *,
        masses: Sequence[float] | None = None,
        k_eff: float | None = None,
        motif_max_bound: Mapping[Pair, float] | None = None,
        bystander_exempt: Sequence[Pair] = (),
        trajectory_path: str | os.PathLike[str] | None = None,
    ) -> ScanResult:
        """Scan from ``x0`` by lengthening ``bond`` (and shortening it after a turnaround).

        Args:
            objective: The calculator bound to its molecule.
            x0: Starting coordinates in Angstrom, shape ``(3N,)``; never modified.
            bond: The two atoms of the driven distance.
            masses: Atomic masses in Da; ``None`` takes the most common isotopes.
            k_eff: Effective curvature that may tighten the step cutoff.
            motif_max_bound: Wall length in Å of the bond, keyed ``(min, max)``.
            bystander_exempt: Atom pairs left out of the bystander watch.
            trajectory_path: Where to write the multi-frame XYZ; ``None`` writes nothing.

        Returns:
            The result, also when the scan stopped on a calculator, coordinate or relaxation
            failure.

        Raises:
            ValueError: If an argument is invalid; raised before any evaluation.
        """
        active = (InternalPrimitive(kind="bond", atoms=bond, weight=1.0),)
        return self._run(
            objective,
            x0,
            active,
            (1.0,),
            masses=masses,
            k_eff=k_eff,
            motif_max_bound=motif_max_bound,
            bystander_exempt=bystander_exempt,
            trajectory_path=trajectory_path,
        )


def _check_active(active: tuple[InternalPrimitive, ...], n_atoms: int) -> None:
    """Check the active primitives against the molecule."""
    if not active:
        raise ValueError("active_primitives is empty")
    seen: set[tuple[str, tuple[int, ...]]] = set()
    for primitive in active:
        if primitive.kind == "linear_bend":
            raise ValueError("a linear_bend cannot be an active coordinate")
        if max(primitive.atoms) >= n_atoms:
            raise ValueError(f"atoms {primitive.atoms} out of range for {n_atoms} atoms")
        # A bond, angle or dihedral read backwards is the same coordinate.
        identity = (primitive.kind, min(primitive.atoms, primitive.atoms[::-1]))
        if identity in seen:
            raise ValueError(f"duplicate active {primitive.kind} {primitive.atoms}")
        seen.add(identity)


def _pair(i: int, j: int) -> Pair:
    return min(i, j), max(i, j)


def _floats(values: Vector) -> tuple[float, ...]:
    return tuple(float(v) for v in values)


def _distance(positions: Vector, i: int, j: int) -> float:
    return float(np.linalg.norm(positions[i] - positions[j]))


def _angle_degrees(positions: Vector, atoms: tuple[int, ...]) -> float:
    """Return the angle at the middle atom; ``nan`` if two atoms coincide."""
    i, j, k = atoms
    u, v = positions[i] - positions[j], positions[k] - positions[j]
    if not (np.any(u) and np.any(v)):
        return math.nan
    return math.degrees(math.atan2(float(np.linalg.norm(np.cross(u, v))), float(u @ v)))


def _wrap_dihedral(value: float) -> float:
    """Return ``value`` in ``(-pi, pi]``."""
    wrapped = float(wrap_angle(np.array(value)))
    return wrapped + 2.0 * math.pi if wrapped <= -math.pi else wrapped
