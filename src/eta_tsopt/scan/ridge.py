"""The two-phase state machine that brackets a ridge along a scan (mission 5.1).

:class:`RidgeScan` works on displacements and energies alone. ``valley_climb`` pushes forward until
the energy first rises; ``peak_bracket`` closes in on the highest point with TJ's alternating
turnaround (Q3 option A). It calls no calculator, coordinate system or minimiser.
"""

import math
from dataclasses import dataclass
from typing import Final

_VALLEY_CLIMB: Final = "valley_climb"
_PEAK_BRACKET: Final = "peak_bracket"

# TJ Q3: "ratio 0.5 and then tunable from 1/3 to 1/2".
_CONTRACTION_MIN: Final = 1.0 / 3.0 - 1e-12
_CONTRACTION_MAX: Final = 0.5


@dataclass(frozen=True)
class Trial:
    """A point the scan wants evaluated.

    Attributes:
        displacement: Position along the scan direction, Å (1 rad ≙ 1 Å, provisional).
        step_size: Step taken from the anchor to reach it.
        direction: +1 or -1.
        phase: ``"valley_climb"`` or ``"peak_bracket"``.
    """

    displacement: float
    step_size: float
    direction: int
    phase: str


@dataclass(frozen=True)
class Stop:
    """The scan is over.

    Attributes:
        reason: ``"converged"``, ``"no_barrier_found"``, ``"displacement_limit"`` or
            ``"max_points"``.
    """

    reason: str


class RidgeScan:
    """Decide where to evaluate next, from the energies seen so far.

    Call :meth:`start` once, then alternate :meth:`propose` with :meth:`observe_point` or
    :meth:`observe_wall` until ``propose`` returns a :class:`Stop`. Every observed point, the
    start and the walls included, is one record, counted from 0. The best point is the anchor
    (red-team F8).

    Args:
        initial_step: First step, and the step after the restart; must exceed ``step_cutoff``.
        contraction: Factor applied to the step on a turnaround, within [1/3, 1/2].
        step_cutoff: The scan converges once the step is no larger than this.
        max_total_disp: Largest ``|displacement|`` that is ever proposed.
        max_points: Largest number of records.
        uphill_tolerance: A point is uphill only above the anchor energy plus this, Eh (TJ Q4).

    Raises:
        ValueError: If an argument is outside the range above or not finite.
    """

    def __init__(
        self,
        *,
        initial_step: float,
        contraction: float,
        step_cutoff: float,
        max_total_disp: float,
        max_points: int,
        uphill_tolerance: float,
    ) -> None:
        """Check the arguments and set up a scan that has not started."""
        if not (math.isfinite(step_cutoff) and step_cutoff > 0.0):
            raise ValueError(f"step_cutoff must be finite and positive, got {step_cutoff}")
        if not (math.isfinite(initial_step) and initial_step > step_cutoff):
            raise ValueError(
                f"initial_step must be finite and larger than step_cutoff, got {initial_step}"
            )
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
        self._initial_step = initial_step
        self._contraction = contraction
        self._step_cutoff = step_cutoff
        self._max_total_disp = max_total_disp
        self._max_points = max_points
        self._uphill_tolerance = uphill_tolerance

        self._n_records = 0
        self._start_energy = math.nan
        self._anchor_index = 0
        self._anchor_displacement = 0.0
        self._anchor_energy = math.nan
        self._step = initial_step
        self._direction = 1
        self._phase = _VALLEY_CLIMB
        self._downhill_count = 0
        self._restarted = False
        self._trial: Trial | None = None
        self._stopped: Stop | None = None

    def start(self, energy_eh: float) -> None:
        """Record the starting point as record 0, the first anchor.

        Args:
            energy_eh: Energy at displacement 0, Eh.

        Raises:
            RuntimeError: If the scan was already started.
        """
        if self._n_records:
            raise RuntimeError("the scan was already started")
        self._start_energy = energy_eh
        self._anchor_energy = energy_eh
        self._n_records = 1

    def propose(self) -> Trial | Stop:
        """Return the next point to evaluate, or why the scan stopped.

        Raises:
            RuntimeError: If :meth:`start` has not been called.
        """
        if not self._n_records:
            raise RuntimeError("propose() called before start()")
        while self._stopped is None:
            if self._n_records >= self._max_points:
                self._stop("max_points")
                continue
            displacement = self._anchor_displacement + self._direction * self._step
            if abs(displacement) <= self._max_total_disp:
                self._trial = Trial(displacement, self._step, self._direction, self._phase)
                return self._trial
            if self._phase == _PEAK_BRACKET:
                self._stop("displacement_limit")
            else:
                self._run_out_of_room()
        return self._stopped

    def observe_point(self, energy_eh: float) -> str:
        """Record the energy of the proposed trial.

        Args:
            energy_eh: Energy at the trial, Eh. A NaN counts as downhill.

        Returns:
            ``"uphill"`` if the energy exceeds the anchor's by more than the tolerance, else
            ``"downhill"``.

        Raises:
            RuntimeError: If no proposed trial is outstanding.
        """
        trial, index = self._take_trial()
        uphill = energy_eh > self._anchor_energy + self._uphill_tolerance
        # A valley_climb moves on even downhill: no reversal, no contraction.
        if uphill or self._phase == _VALLEY_CLIMB:
            self._anchor_index = index
            self._anchor_displacement = trial.displacement
            self._anchor_energy = energy_eh
            if uphill:
                self._phase = _PEAK_BRACKET
                self._downhill_count = 0
        else:
            self._turn_around()
        return "uphill" if uphill else "downhill"

    def observe_wall(self) -> None:
        """Record the proposed trial as a wall (TJ Q6): the step shrinks back inward.

        A wall never becomes the anchor and never starts a bracket.

        Raises:
            RuntimeError: If no proposed trial is outstanding.
        """
        self._take_trial()
        if self._phase == _PEAK_BRACKET:
            self._turn_around()
            return
        self._step *= self._contraction
        if self._step <= self._step_cutoff:
            self._run_out_of_room()

    @property
    def stopped(self) -> Stop | None:
        """Why the scan stopped, or ``None`` while it runs."""
        return self._stopped

    @property
    def anchor_index(self) -> int:
        """Record index of the anchor."""
        return self._anchor_index

    @property
    def anchor_displacement(self) -> float:
        """Displacement of the anchor."""
        return self._anchor_displacement

    @property
    def anchor_energy(self) -> float:
        """Energy of the anchor, Eh (``nan`` before :meth:`start`)."""
        return self._anchor_energy

    @property
    def best_index(self) -> int:
        """Record index of the best point: the anchor (red-team F8)."""
        return self._anchor_index

    @property
    def step(self) -> float:
        """The current step; after a stop, the final step."""
        return self._step

    @property
    def direction(self) -> int:
        """+1 or -1."""
        return self._direction

    @property
    def phase(self) -> str:
        """``"valley_climb"`` or ``"peak_bracket"``."""
        return self._phase

    @property
    def restarted(self) -> bool:
        """Whether the scan restarted from record 0 in the other direction."""
        return self._restarted

    @property
    def n_records(self) -> int:
        """Number of records so far."""
        return self._n_records

    def _take_trial(self) -> tuple[Trial, int]:
        """Consume the outstanding trial and return it with its record index."""
        if self._trial is None:
            raise RuntimeError("no proposed trial is outstanding; call propose() first")
        trial, self._trial = self._trial, None
        self._n_records += 1
        return trial, self._n_records - 1

    def _turn_around(self) -> None:
        """Shrink the step after a failed ``peak_bracket`` trial (TJ Q3 option A).

        The first failure at an anchor keeps the direction; every later one also reverses it.
        """
        self._step *= self._contraction
        self._downhill_count += 1
        if self._downhill_count >= 2:
            self._direction = -self._direction
        if self._step <= self._step_cutoff:
            self._stop("converged")

    def _run_out_of_room(self) -> None:
        """Restart once from record 0 going backwards; the second time, give up."""
        if self._restarted:
            self._stop("no_barrier_found")
            return
        self._anchor_index = 0
        self._anchor_displacement = 0.0
        self._anchor_energy = self._start_energy
        self._direction = -1
        self._step = self._initial_step
        self._downhill_count = 0
        self._phase = _VALLEY_CLIMB
        self._restarted = True

    def _stop(self, reason: str) -> None:
        self._stopped = Stop(reason)
        self._trial = None
