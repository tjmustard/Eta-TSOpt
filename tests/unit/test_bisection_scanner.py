"""Slice 04: the A2 and A1 scanners on test-local surfaces (mission 5.8) and fakes."""

import dataclasses
import inspect
import math

import numpy as np
import pytest

import eta_tsopt
from eta_tsopt import CalculatorRunError, InternalPrimitive, Molecule
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.opt import FMAX_PHYSICAL, GeodesicMinimizer, GeodesicPRFOOptimizer, Objective
from eta_tsopt.scan import (
    FMAX_SCAN,
    MAX_RELAX_STEPS,
    BracketedBisectionScanner,
    CartesianSingleCoordScanner,
    RidgeScan,
    read_trajectory,
)
from eta_tsopt.types import EvalResult
from eta_tsopt.units import gradient_ang_to_forces_bohr

BOND = InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0)

DIAGNOSTIC_KEYS = {
    "stop_reason",
    "scanner",
    "n_points",
    "n_walls",
    "restarted",
    "peak_below_start",
    "initial_step",
    "contraction",
    "max_total_disp",
    "max_points",
    "uphill_tolerance",
    "fmax",
    "max_relax_steps",
    "masses_source",
    "provisional_angle_rule",
    "ts_version",
}


def morse(r):
    """The AC3 Morse and its derivative."""
    decay = math.exp(-2.0 * (r - 1.54))
    return 0.13 * (1.0 - decay) ** 2, 0.52 * (1.0 - decay) * decay


def spectator_length(r01):
    """The spectator's relaxed length in A."""
    return 1.09


def moving_spectator_length(r01):
    """A spectator that lengthens once r01 passes 2.0 A."""
    return 1.60 if r01 > 2.0 else 1.09


def stretch(x, i, j):
    """Return r_ij and its gradient."""
    atoms = x.reshape(-1, 3)
    delta = atoms[i] - atoms[j]
    r = float(np.linalg.norm(delta))
    gradient = np.zeros_like(atoms)
    gradient[i], gradient[j] = delta / r, -delta / r
    return r, gradient.ravel()


def surface_value(x, spectator=spectator_length):
    """E = f(r01) + 0.25 (r12 - r_eq)^2 and its gradient, Eh and Eh/A."""
    r01, d01 = stretch(x, 0, 1)
    r12, d12 = stretch(x, 1, 2)
    energy, slope = morse(r01)
    offset = r12 - spectator(r01)
    return energy + 0.25 * offset**2, slope * d01 + 0.5 * offset * d12


def water_value(x):
    """Harmonic O-H bonds and no bend."""
    energy, gradient = 0.0, np.zeros_like(x)
    for hydrogen in (1, 2):
        r, d = stretch(x, 0, hydrogen)
        energy += 0.25 * (r - 0.96) ** 2
        gradient += 0.5 * (r - 0.96) * d
    return energy, gradient


class Surface:
    """A calculator over an analytic function that can fail from a chosen call on."""

    def __init__(self, function=surface_value, fail_at=None):
        """Set the function and the 1-based call that first raises."""
        self.function, self.fail_at, self.calls = function, fail_at, 0

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, or raise."""
        self.calls += 1
        if self.fail_at is not None and self.calls >= self.fail_at:
            raise CalculatorRunError("boom")
        energy, gradient = self.function(state.coords_array().ravel())
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=gradient_ang_to_forces_bohr(gradient).reshape(-1, 3),
        )


def cch(r0=1.70, spectator=1.15, angle_deg=70.0):
    """C0, C1 at distance r0, and H2 off C1."""
    phi = math.radians(angle_deg)
    h = [r0 + spectator * math.cos(phi), spectator * math.sin(phi), 0.0]
    return Molecule(
        symbols=["C", "C", "H"],
        coordinates=[[0.0, 0.0, 0.0], [r0, 0.0, 0.0], h],
        charge=0,
        spin_multiplicity=2,
    )


def problem(function=surface_value, fail_at=None, **geometry):
    """Return an objective on a test surface and its starting coordinates."""
    molecule = cch(**geometry)
    return Objective(Surface(function, fail_at), molecule), molecule.coords_array().ravel()


def run(kind, objective, x0, *, settings=None, **arguments):
    """Scan the C-C bond with the A1 or the A2 scanner."""
    settings = settings or {}
    if kind == "A1":
        return CartesianSingleCoordScanner(**settings).scan(objective, x0, (0, 1), **arguments)
    return BracketedBisectionScanner(**settings).scan(objective, x0, [BOND], [1.0], **arguments)


def assert_same_records(left, right):
    """Compare two record tuples field by field, NaN equal to NaN."""
    assert len(left) == len(right)
    for a, b in zip(left, right, strict=True):
        for field in dataclasses.fields(a):
            np.testing.assert_array_equal(getattr(a, field.name), getattr(b, field.name))


def test_fmax_scan_is_a_tenth_of_the_physical_threshold():
    """Fmax scan is a tenth of the physical threshold."""
    assert FMAX_SCAN == FMAX_PHYSICAL / 10


@pytest.mark.parametrize("scanner", [BracketedBisectionScanner, CartesianSingleCoordScanner])
@pytest.mark.parametrize(
    "settings",
    [
        {"contraction": 0.3},
        {"contraction": 0.6},
        {"max_total_disp": 0.0},
        {"max_points": 1},
        {"uphill_tolerance": -1e-9},
        {"fmax": 0.0},
        {"max_relax_steps": 0},
        {"initial_step": 0.0},
        {"initial_step": math.inf},
    ],
)
def test_constructor_rejects_bad_settings(scanner, settings):
    """Constructor rejects bad settings."""
    with pytest.raises(ValueError):
        scanner(**settings)


def _primitive(kind, *atoms, axis=None):
    return InternalPrimitive(kind=kind, atoms=atoms, weight=1.0, axis=axis)


@pytest.mark.parametrize(
    "change",
    [
        {"x0": np.zeros(6)},
        {"x0": np.full(9, np.nan)},
        {"active_primitives": [], "direction": []},
        {"active_primitives": [_primitive("linear_bend", 0, 1, 2, axis=0)]},
        {"active_primitives": [BOND, _primitive("bond", 1, 0)], "direction": [1.0, 1.0]},
        {"active_primitives": [_primitive("bond", 0, 3)]},
        {"direction": [1.0, 1.0]},
        {"direction": [math.nan]},
        {"direction": [0.0]},
        {
            "x0": cch(angle_deg=2.0).coords_array().ravel(),
            "active_primitives": [_primitive("angle", 0, 1, 2)],
        },
        {"masses": (12.0, 12.0)},
        {"masses": (12.0, 12.0, 0.0)},
        {"masses": (12.0, 12.0, math.inf)},
        {"motif_max_bound": {(1, 2): 2.0}},
        {"motif_max_bound": {(1, 0): 2.0}},
        {"motif_max_bound": {(0, 1): 0.0}},
        {"motif_max_bound": {(0, 1): math.nan}},
        {"bystander_exempt": ((1, 1),)},
        {"bystander_exempt": ((1, 3),)},
    ],
)
def test_a2_argument_errors_come_before_any_evaluation(change):
    """A2 argument errors come before any evaluation."""
    objective, x0 = problem()
    arguments = {"x0": x0, "active_primitives": [BOND], "direction": [1.0], **change}
    with pytest.raises(ValueError):
        BracketedBisectionScanner().scan(objective, **arguments)
    assert objective.calculator.calls == 0
    assert objective.n_grad_calls == 0


@pytest.mark.parametrize(
    "change",
    [
        {"bond": (0, 0)},
        {"bond": (0, 3)},
        {"x0": np.zeros(6)},
        {"masses": (12.0,)},
        {"motif_max_bound": {(1, 2): 2.0}},
        {"bystander_exempt": ((0, 5),)},
    ],
)
def test_a1_argument_errors_come_before_any_evaluation(change):
    """A1 argument errors come before any evaluation."""
    objective, x0 = problem()
    with pytest.raises(ValueError):
        CartesianSingleCoordScanner().scan(objective, **{"x0": x0, "bond": (0, 1), **change})
    assert objective.calculator.calls == 0


@pytest.mark.parametrize("kind", ["A1", "A2"])
@pytest.mark.parametrize("initial_step", [0.1, 0.0999])
def test_initial_step_at_or_below_the_cutoff_is_rejected(kind, initial_step):
    """Initial step at or below the cutoff is rejected."""
    objective, x0 = problem()
    with pytest.raises(ValueError, match="step cutoff"):
        run(kind, objective, x0, settings={"initial_step": initial_step})
    assert objective.calculator.calls == 0


@pytest.mark.parametrize(("masses", "expected"), [(None, 0.2), ((1.0, 1.0, 1.0), 0.24)])
def test_default_initial_step(masses, expected):
    """Default initial step."""
    objective, x0 = problem()
    result = run("A2", objective, x0, masses=masses)
    assert result.diagnostics["initial_step"] == pytest.approx(expected, abs=1e-12)
    assert result.records[1].step_size == result.diagnostics["initial_step"]


def test_a_wall_is_recorded_without_any_evaluation(monkeypatch):
    """A wall is recorded without any evaluation."""
    objective, x0 = problem()
    calls = []
    for name in ("observe_point", "observe_wall"):
        original = getattr(RidgeScan, name)

        def spy(self, *args, _original=original, _name=name):
            calls.append((_name, objective.calculator.calls))
            return _original(self, *args)

        monkeypatch.setattr(RidgeScan, name, spy)
    result = run("A2", objective, x0)
    index = next(i for i, r in enumerate(result.records) if r.outcome == "wall")
    wall = result.records[index]
    anchor = result.records[index - 1]
    assert wall.displacement == pytest.approx(0.8)
    assert math.isnan(wall.energy_eh)
    assert wall.relax_converged is False
    assert anchor.outcome == "uphill"
    np.testing.assert_array_equal(wall.coords, anchor.coords)
    assert wall.active_values == pytest.approx((2.5,))
    # Records 1 to index - 1 are points; the wall is the next call to the state machine.
    assert calls[index - 1][0] == "observe_wall"
    assert calls[index - 1][1] == calls[index - 2][1]


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_the_wall_scan_converges_on_the_last_point_below_the_threshold(kind):
    """The wall scan converges on the last point below the threshold."""
    objective, x0 = problem()
    result = run(kind, objective, x0)
    assert result.converged
    assert result.stop_reason == "converged"
    assert [r.outcome for r in result.records[:5]] == [
        "start",
        "uphill",
        "uphill",
        "uphill",
        "wall",
    ]
    assert result.records[0].phase == "pre_relax"
    assert result.best_displacement == pytest.approx(0.6)
    assert result.bracket == pytest.approx((0.4, 0.8))
    assert result.final_step <= result.step_cutoff
    assert result.best_energy_eh == pytest.approx(morse(2.3)[0], abs=1e-6)
    np.testing.assert_array_equal(result.best_coords, result.records[result.best_index].coords)
    np.testing.assert_array_equal(result.best_molecule.coords_array().ravel(), result.best_coords)
    assert result.q0_active_values == pytest.approx((1.70,))
    assert result.direction == (1.0,)
    assert result.active_primitives == (BOND,)
    assert result.symbols == ("C", "C", "H")
    assert result.diagnostics["scanner"] == kind
    assert result.diagnostics["n_points"] == len(result.records)
    assert result.diagnostics["n_walls"] >= 1
    assert result.diagnostics["peak_below_start"] is False
    assert result.diagnostics["provisional_angle_rule"] is False
    assert result.diagnostics["masses_source"] == "rdkit-most-common-isotope"
    assert result.diagnostics["ts_version"] == eta_tsopt.__version__
    for record in result.records:
        if record.relax_converged:
            assert stretch(record.coords, 1, 2)[0] == pytest.approx(1.09, abs=2e-4)


def test_a_start_past_the_threshold_is_not_a_wall():
    """A start past the threshold is not a wall."""
    objective, x0 = problem(r0=2.40)
    result = run("A2", objective, x0)
    first = result.records[1]
    assert first.active_values == pytest.approx((2.60,))
    assert first.outcome == "uphill"
    assert first.relax_converged


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_motif_max_bound_moves_the_wall(kind):
    """Motif max bound moves the wall."""
    objective, x0 = problem()
    result = run(kind, objective, x0, motif_max_bound={(0, 1): 2.0})
    wall = result.records[2]
    assert wall.outcome == "wall"
    assert wall.active_values == pytest.approx((2.1,))


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_a_cleaved_bystander_stops_the_scan_unless_exempt(kind):
    """A cleaved bystander stops the scan unless exempt."""

    def function(x):
        return surface_value(x, moving_spectator_length)

    objective, x0 = problem(function)
    result = run(kind, objective, x0)
    assert result.stop_reason == "bystander_bond_cleaved"
    assert not result.converged
    assert result.diagnostics["bystander_pair"] == (1, 2)
    assert [r.outcome for r in result.records] == ["start", "uphill", "stopped"]
    assert result.records[-1].active_values == pytest.approx((2.1,))
    assert result.best_index == 1
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()

    objective, x0 = problem(function)
    exempt = run(kind, objective, x0, bystander_exempt=((2, 1),))
    assert exempt.stop_reason != "bystander_bond_cleaved"
    assert "bystander_pair" not in exempt.diagnostics


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_a_calculator_failure_returns_with_the_records(kind):
    """A calculator failure returns with the records."""
    objective, x0 = problem(fail_at=5, spectator=1.09)
    result = run(kind, objective, x0)
    assert result.stop_reason == "calculator_error"
    assert not result.converged
    assert len(result.records) >= 2
    assert result.records[0].outcome == "start"
    assert result.records[-1].outcome == "stopped"
    assert not result.records[-1].relax_converged
    assert "boom" in result.diagnostics["error"]
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()


def test_a_failure_of_the_first_evaluation_returns_x0():
    """A failure of the first evaluation returns x0."""
    objective, x0 = problem(fail_at=1)
    result = run("A2", objective, x0)
    assert result.stop_reason == "calculator_error"
    assert [r.outcome for r in result.records] == ["stopped"]
    assert math.isnan(result.best_energy_eh)
    assert result.best_displacement == 0.0
    assert result.best_index == 0
    assert result.bracket == (None, None)
    np.testing.assert_array_equal(result.best_coords, x0)
    assert result.diagnostics["peak_below_start"] is False
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_an_unconverged_relaxation_stops_the_scan(kind):
    """An unconverged relaxation stops the scan."""
    objective, x0 = problem(spectator=1.35)
    result = run(kind, objective, x0, settings={"max_relax_steps": 1})
    assert result.stop_reason == "relaxation_failed"
    assert not result.converged
    assert [r.outcome for r in result.records] == ["stopped"]
    np.testing.assert_array_equal(result.best_coords, x0)
    assert result.best_energy_eh == result.records[0].energy_eh
    assert math.isfinite(result.best_energy_eh)
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()
    assert result.diagnostics["relax_stop_reason"] == "max_steps"


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_a_trust_radius_collapse_is_recorded_as_the_relax_stop_reason(kind, monkeypatch):
    """A relaxation that stops on min_trust_radius stops the scan with that reason recorded."""
    original = GeodesicMinimizer.minimize

    def collapsed(self, *args):
        result = original(self, *args)
        diagnostics = {**result.diagnostics, "stop_reason": "min_trust_radius"}
        return dataclasses.replace(result, converged=False, diagnostics=diagnostics)

    monkeypatch.setattr(GeodesicMinimizer, "minimize", collapsed)
    objective, x0 = problem(spectator=1.35)
    result = run(kind, objective, x0)
    assert result.stop_reason == "relaxation_failed"
    assert result.diagnostics["relax_stop_reason"] == "min_trust_radius"
    assert "error" not in result.diagnostics


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_a_converged_scan_records_no_relax_stop_reason(kind):
    """A converged scan carries the relax_stop_reason key, as None."""
    objective, x0 = problem()
    result = run(kind, objective, x0)
    assert result.converged
    assert "relax_stop_reason" in result.diagnostics
    assert result.diagnostics["relax_stop_reason"] is None


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_a_relaxation_calculator_error_records_its_relax_stop_reason(kind):
    """A calculator error inside a relaxation is recorded; stop_reason and error are unchanged."""
    objective, x0 = problem(fail_at=5, spectator=1.09)
    result = run(kind, objective, x0)
    assert result.stop_reason == "calculator_error"
    assert "boom" in result.diagnostics["error"]
    assert result.diagnostics["relax_stop_reason"] == "calculator_error"


def test_an_angle_stepped_past_the_limit_stops_before_relaxing(monkeypatch):
    """An angle stepped past the limit stops before relaxing."""
    theta = math.radians(170.0)
    molecule = Molecule(
        symbols=["O", "H", "H"],
        coordinates=[
            [0.0, 0.0, 0.0],
            [0.96, 0.0, 0.0],
            [0.96 * math.cos(theta), 0.96 * math.sin(theta), 0.0],
        ],
        charge=0,
        spin_multiplicity=1,
    )
    objective = Objective(Surface(water_value), molecule)
    runs = []
    original = GeodesicMinimizer.minimize

    def spy(self, *args):
        runs.append(1)
        return original(self, *args)

    monkeypatch.setattr(GeodesicMinimizer, "minimize", spy)
    result = BracketedBisectionScanner(initial_step=0.2).scan(
        objective, molecule.coords_array().ravel(), [_primitive("angle", 1, 0, 2)], [1.0]
    )
    assert result.stop_reason == "coordinate_error"
    assert not result.converged
    assert "angle (1, 0, 2)" in result.diagnostics["error"]
    assert [r.outcome for r in result.records] == ["start", "stopped"]
    assert math.isnan(result.records[-1].energy_eh)
    assert len(runs) == 1
    assert result.diagnostics["provisional_angle_rule"] is True
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()


@pytest.mark.parametrize(("bad_call", "outcomes"), [(2, ["start", "stopped"]), (1, ["stopped"])])
def test_a_non_finite_relaxed_energy_stops_before_the_state_machine(
    monkeypatch, bad_call, outcomes
):
    """A non finite relaxed energy stops before the state machine."""
    objective, x0 = problem()
    original = GeodesicMinimizer.minimize
    runs, observed = [], []

    def patched(self, *args):
        runs.append(1)
        result = original(self, *args)
        if len(runs) == bad_call:
            return dataclasses.replace(result, energy_eh=float("nan"), converged=True)
        return result

    original_observe = RidgeScan.observe_point

    def observe(self, energy_eh):
        observed.append(energy_eh)
        return original_observe(self, energy_eh)

    monkeypatch.setattr(GeodesicMinimizer, "minimize", patched)
    monkeypatch.setattr(RidgeScan, "observe_point", observe)
    result = run("A2", objective, x0)
    assert result.stop_reason == "calculator_error"
    assert not result.converged
    assert "non-finite" in result.diagnostics["error"]
    assert [r.outcome for r in result.records] == outcomes
    assert observed == []
    assert len(runs) == bad_call
    assert DIAGNOSTIC_KEYS <= result.diagnostics.keys()


def test_a1_builds_no_geodesic_internals(monkeypatch):
    """A1 builds no geodesic internals."""

    def forbidden(self, *args, **kwargs):
        raise AssertionError("A1 built GeodesicInternals")

    monkeypatch.setattr(GeodesicInternals, "__init__", forbidden)
    objective, x0 = problem()
    assert run("A1", objective, x0).stop_reason == "converged"


@pytest.mark.parametrize("kind", ["A1", "A2"])
def test_the_scanner_calls_no_prfo(monkeypatch, kind):
    """The scanner calls no prfo."""

    def forbidden(self, *args, **kwargs):
        raise AssertionError("the scanner called P-RFO")

    monkeypatch.setattr(GeodesicPRFOOptimizer, "optimize", forbidden)
    objective, x0 = problem()
    assert run(kind, objective, x0).stop_reason == "converged"


def test_the_trajectory_reads_back(tmp_path):
    """The trajectory reads back."""
    objective, x0 = problem()
    path = tmp_path / "s.xyz"
    result = run("A2", objective, x0, trajectory_path=path)
    assert any(r.outcome == "wall" for r in result.records)
    run_fields, records = read_trajectory(path)
    assert run_fields["scanner"] == "A2"
    assert_same_records(records, result.records)
    assert "trajectory_error" not in result.diagnostics


def test_a_failed_scan_still_writes_its_trajectory(tmp_path):
    """A failed scan still writes its trajectory."""
    objective, x0 = problem(fail_at=1)
    path = tmp_path / "s.xyz"
    result = run("A1", objective, x0, trajectory_path=path)
    assert_same_records(read_trajectory(path)[1], result.records)


def test_an_unwritable_trajectory_path_is_reported(tmp_path):
    """An unwritable trajectory path is reported."""
    objective, x0 = problem()
    result = run("A2", objective, x0, trajectory_path=tmp_path / "missing" / "s.xyz")
    assert result.stop_reason == "converged"
    assert "missing" in result.diagnostics["trajectory_error"]


def test_no_path_writes_no_file(tmp_path, monkeypatch):
    """No path writes no file."""
    monkeypatch.chdir(tmp_path)
    objective, x0 = problem()
    run("A2", objective, x0)
    assert list(tmp_path.iterdir()) == []


def test_call_counts_are_deltas_on_a_reused_objective():
    """Call counts are deltas on a reused objective."""
    objective, x0 = problem()
    first = run("A2", objective, x0)
    second = run("A2", objective, x0)
    assert first.n_grad_calls > 0
    assert second.n_grad_calls == first.n_grad_calls
    assert objective.n_grad_calls == first.n_grad_calls + second.n_grad_calls
    assert first.n_hess_calls == second.n_hess_calls == 0
    assert DIAGNOSTIC_KEYS <= first.diagnostics.keys()
    assert "error" not in first.diagnostics


def test_default_relaxation_step_cap_is_the_named_constant():
    """Slice 45 (ADR-0074): one constant, 500, is the default of both scanners and is recorded."""
    assert MAX_RELAX_STEPS == 500
    for scanner in (BracketedBisectionScanner, CartesianSingleCoordScanner):
        default = inspect.signature(scanner.__init__).parameters["max_relax_steps"].default
        assert default == MAX_RELAX_STEPS
    objective, x0 = problem()
    result = run("A2", objective, x0)
    assert result.diagnostics["max_relax_steps"] == 500
