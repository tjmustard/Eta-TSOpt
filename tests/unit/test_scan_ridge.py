"""The ridge state machine on scripted energy profiles (slice OPR.0.2.0.2, US-006, US-007)."""

import math
from collections.abc import Callable
from typing import Any

import pytest

from eta_tsopt.scan import RidgeScan, Stop, Trial

VC = "valley_climb"
PB = "peak_bracket"
THIRD = 1.0 / 3.0


def make(**overrides: Any) -> RidgeScan:
    """A RidgeScan with the US-006 arguments, overridden as given."""
    arguments: dict[str, Any] = {
        "initial_step": 0.1,
        "contraction": 0.5,
        "step_cutoff": 0.01,
        "max_total_disp": 0.85,
        "max_points": 60,
        "uphill_tolerance": 1e-6,
    }
    arguments.update(overrides)
    return RidgeScan(**arguments)


def drive(
    scan: RidgeScan, energy: Callable[[float], float]
) -> tuple[list[tuple[Trial, str]], Stop]:
    """Run a scan on a scripted profile; return each trial with its outcome, and the stop."""
    scan.start(energy(0.0))
    seen: list[tuple[Trial, str]] = []
    # Bounded so that a machine that never stops fails instead of hanging.
    for _ in range(200):
        proposal = scan.propose()
        if isinstance(proposal, Stop):
            return seen, proposal
        seen.append((proposal, scan.observe_point(energy(proposal.displacement))))
    raise AssertionError("the scan did not stop")


def trial(scan: RidgeScan) -> Trial:
    """Propose and require a trial."""
    proposal = scan.propose()
    assert isinstance(proposal, Trial)
    return proposal


def check(
    seen: list[tuple[Trial, str]], displacements: list[float], outcomes: str, phases: list[str]
) -> None:
    """Compare displacements, u/d outcomes and phases with the scripted sequence."""
    assert [t.displacement for t, _ in seen] == pytest.approx(displacements, abs=1e-12)
    assert "".join(outcome[0] for _, outcome in seen) == outcomes
    assert [t.phase for t, _ in seen] == phases


def parabola(peak: float) -> Callable[[float], float]:
    """E = -(s - peak)^2."""
    return lambda s: -((s - peak) ** 2)


def prereactive(s: float) -> float:
    """A shallow valley before a barrier (US-006 case D)."""
    return -0.03 * math.exp(-(((s - 0.40) / 0.20) ** 2)) + 0.05 * math.exp(
        -(((s - 0.65) / 0.08) ** 2)
    )


A_TRIALS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.45, 0.375, 0.35, 0.3625]


def test_case_a_converges_with_half_contraction() -> None:
    """US-006 A."""
    scan = make()
    seen, stop = drive(scan, parabola(0.37))
    check(seen, A_TRIALS, "uuuuddudd", [VC] + [PB] * 8)
    assert stop == Stop("converged")
    assert scan.best_index == 7
    assert scan.anchor_displacement == pytest.approx(0.375, abs=1e-12)
    assert scan.anchor_energy == parabola(0.37)(scan.anchor_displacement)
    assert scan.step == pytest.approx(0.00625, abs=1e-12)
    assert scan.n_records == 10
    assert not scan.restarted
    assert scan.stopped == stop
    assert scan.propose() == stop


def test_case_b_converges_with_third_contraction() -> None:
    """US-006 B."""
    scan = make(contraction=THIRD)
    seen, stop = drive(scan, parabola(0.37))
    expected = [0.1, 0.2, 0.3, 0.4, 0.5] + [
        0.4 + 0.1 / 3,
        0.4 - 0.1 / 9,
        0.4 - 0.2 / 9,
        0.4 - 0.1 / 3,
        0.4 - 0.4 / 9,
    ]
    check(seen, expected, "uuuudduuud", [VC] + [PB] * 9)
    assert stop == Stop("converged")
    assert scan.anchor_displacement == pytest.approx(0.4 - 0.1 / 3, abs=1e-12)
    assert scan.step == pytest.approx(0.1 / 27, abs=1e-12)
    assert scan.n_records == 11


def test_case_c_restarts_backwards_when_the_barrier_is_behind() -> None:
    """US-006 C."""
    scan = make()
    seen, stop = drive(scan, parabola(-0.23))
    forward = [0.1 * k for k in range(1, 9)]
    backward = [-0.1, -0.2, -0.3, -0.25, -0.3, -0.275, -0.2375, -0.225, -0.2125]
    check(seen, forward + backward, "d" * 8 + "uududduud", [VC] * 9 + [PB] * 8)
    assert [t.direction for t, _ in seen[:9]] == [1] * 8 + [-1]
    assert stop == Stop("converged")
    assert scan.anchor_displacement == pytest.approx(-0.225, abs=1e-12)
    assert scan.restarted
    assert scan.n_records == 18


def test_case_d_climbs_through_a_prereactive_valley() -> None:
    """US-006 D."""
    scan = make()
    seen, stop = drive(scan, prereactive)
    expected = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.75, 0.675, 0.65, 0.625, 0.6375]
    check(seen, expected, "dddduuudduudd", [VC] * 5 + [PB] * 8)
    assert [t.direction for t, _ in seen[:5]] == [1] * 5
    assert [t.step_size for t, _ in seen[:5]] == [0.1] * 5
    assert stop == Stop("converged")
    assert scan.anchor_displacement == pytest.approx(0.65, abs=1e-12)
    assert scan.step == pytest.approx(0.00625, abs=1e-12)
    assert scan.n_records == 14


@pytest.mark.parametrize(
    ("energy", "tolerance", "outcome"),
    [
        (5e-7, 1e-6, "downhill"),
        (1e-6, 1e-6, "downhill"),
        (2e-6, 1e-6, "uphill"),
        (math.nan, 1e-6, "downhill"),
        (1e-12, 0.0, "uphill"),
        (0.0, 0.0, "downhill"),
    ],
)
def test_case_e_uphill_margin(energy: float, tolerance: float, outcome: str) -> None:
    """US-006 E."""
    scan = make(uphill_tolerance=tolerance)
    scan.start(0.0)
    trial(scan)
    assert scan.observe_point(energy) == outcome


def test_case_f_finds_no_barrier() -> None:
    """US-006 F."""
    scan = make()
    seen, stop = drive(scan, lambda s: -abs(s))
    expected = [0.1 * k for k in range(1, 9)] + [-0.1 * k for k in range(1, 9)]
    check(seen, expected, "d" * 16, [VC] * 16)
    assert [t.direction for t, _ in seen] == [1] * 8 + [-1] * 8
    assert stop == Stop("no_barrier_found")
    assert scan.anchor_displacement == pytest.approx(-0.8, abs=1e-12)
    assert scan.restarted
    assert scan.n_records == 17


def test_case_g_stops_at_the_displacement_limit_while_bracketing() -> None:
    """US-006 G."""
    scan = make()
    seen, stop = drive(scan, lambda s: s)
    check(seen, [0.1 * k for k in range(1, 9)], "u" * 8, [VC] + [PB] * 7)
    assert stop == Stop("displacement_limit")
    assert scan.anchor_displacement == pytest.approx(0.8, abs=1e-12)
    assert scan.step == 0.1
    assert scan.n_records == 9
    assert not scan.restarted


def test_case_h_stops_at_max_points() -> None:
    """US-006 H."""
    scan = make(max_points=5)
    seen, stop = drive(scan, parabola(0.37))
    check(seen, A_TRIALS[:4], "uuuu", [VC] + [PB] * 3)
    assert stop == Stop("max_points")
    assert scan.anchor_displacement == pytest.approx(0.4, abs=1e-12)
    assert scan.n_records == 5


def test_wall_in_peak_bracket_counts_as_downhill() -> None:
    """US-007: walls turn the bracket around."""
    scan = make()
    scan.start(0.0)
    trial(scan)
    assert scan.observe_point(1.0) == "uphill"
    assert scan.phase == PB

    assert trial(scan).displacement == pytest.approx(0.2, abs=1e-12)
    scan.observe_wall()
    assert (scan.step, scan.direction, scan.anchor_index) == (0.05, 1, 1)
    assert scan.best_index == 1

    assert trial(scan).displacement == pytest.approx(0.15, abs=1e-12)
    scan.observe_wall()
    assert (scan.step, scan.direction, scan.anchor_index) == (0.025, -1, 1)
    assert scan.best_index == 1
    assert scan.anchor_energy == 1.0
    assert scan.n_records == 4


def test_wall_in_valley_climb_shrinks_inward() -> None:
    """US-007: a wall in the climb shrinks the step."""
    scan = make()
    scan.start(0.0)
    assert trial(scan).displacement == pytest.approx(0.1, abs=1e-12)
    scan.observe_wall()
    assert (scan.anchor_index, scan.best_index) == (0, 0)
    assert (scan.step, scan.direction, scan.phase) == (0.05, 1, VC)
    assert trial(scan).displacement == pytest.approx(0.05, abs=1e-12)


def test_walls_in_valley_climb_run_out_of_room_and_restart() -> None:
    """US-007: walls can exhaust the climb."""
    scan = make(step_cutoff=0.04)
    scan.start(0.0)
    trial(scan)
    scan.observe_wall()
    assert trial(scan).displacement == pytest.approx(0.05, abs=1e-12)
    scan.observe_wall()
    assert scan.restarted
    assert (scan.anchor_index, scan.best_index, scan.anchor_energy) == (0, 0, 0.0)
    assert trial(scan) == Trial(-0.1, 0.1, -1, VC)


@pytest.mark.parametrize(
    "overrides",
    [
        {"step_cutoff": 0.0},
        {"step_cutoff": -0.01},
        {"step_cutoff": math.nan},
        {"step_cutoff": math.inf},
        {"initial_step": 0.01},
        {"initial_step": 0.005},
        {"initial_step": math.nan},
        {"initial_step": math.inf},
        {"contraction": 0.3},
        {"contraction": 0.51},
        {"contraction": math.nan},
        {"max_total_disp": 0.0},
        {"max_total_disp": math.inf},
        {"max_total_disp": math.nan},
        {"max_points": 1},
        {"uphill_tolerance": -1e-9},
        {"uphill_tolerance": math.inf},
        {"uphill_tolerance": math.nan},
    ],
)
def test_bad_arguments_are_refused(overrides: dict[str, Any]) -> None:
    """US-002."""
    with pytest.raises(ValueError):
        make(**overrides)


@pytest.mark.parametrize(
    "overrides",
    [{"contraction": THIRD}, {"contraction": 0.5}, {"max_points": 2}, {"uphill_tolerance": 0.0}],
)
def test_boundary_arguments_are_accepted(overrides: dict[str, Any]) -> None:
    """US-002: the edges of each range."""
    make(**overrides)


def test_calls_out_of_order_raise() -> None:
    """US-003."""
    scan = make()
    with pytest.raises(RuntimeError):
        scan.propose()
    with pytest.raises(RuntimeError):
        scan.observe_point(0.0)
    with pytest.raises(RuntimeError):
        scan.observe_wall()
    scan.start(0.0)
    with pytest.raises(RuntimeError):
        scan.start(0.0)
    with pytest.raises(RuntimeError):
        scan.observe_point(0.0)
    with pytest.raises(RuntimeError):
        scan.observe_wall()
    trial(scan)
    scan.observe_point(1.0)
    # Each trial is observed once.
    with pytest.raises(RuntimeError):
        scan.observe_point(1.0)
