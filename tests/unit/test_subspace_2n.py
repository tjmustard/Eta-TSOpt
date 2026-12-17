"""The 2N active-subspace probe (mission release-0.3.0, slice 01-probe-core)."""

import inspect
import pickle
from types import SimpleNamespace

import numpy as np
import pytest
from probe_surfaces import (
    CHAIN_Q_STAR,
    ChainCalculator,
    X,
    angle,
    bond,
    chain_force_constants,
    chain_internals,
    chain_molecule,
    chain_zmatrix,
    dihedral,
)

import eta_tsopt
from eta_tsopt import CalculatorRunError, InternalPrimitive, Molecule, probe
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.opt import Objective
from eta_tsopt.probe import (
    PROBE_STOP_REASONS,
    ProbeResult,
    ProbeRun,
    ProbeTask,
    Subspace2NProber,
)
from eta_tsopt.probe.subspace_2n import _decide, _fix_sign
from eta_tsopt.scan import FMAX_SCAN, MAX_RELAX_STEPS
from eta_tsopt.units import BOHR_ANGSTROM

LEPS_ACTIVE = (bond(0, 1), bond(1, 2))
CHAIN_ACTIVE = (bond(0, 1), bond(1, 2))
STENCIL = [(0, 1), (0, -1), (1, 1), (1, -1)]


class Counting:
    """Wrap a calculator, count its calls and optionally raise on one of them."""

    def __init__(self, inner, fail_on=None, error=CalculatorRunError):
        """Wrap ``inner``; call number ``fail_on`` raises ``error``."""
        self.inner = inner
        self.fail_on = fail_on
        self.error = error
        self.calls = 0

    def evaluate(self, state, *, forces=True, hessian=False):
        """Count, then fail or delegate."""
        self.calls += 1
        if self.calls == self.fail_on:
            raise self.error("injected failure")
        return self.inner.evaluate(state, forces=forces, hessian=hessian)


def leps_probe(r1=0.90, r2=0.93, calculator=None, active=LEPS_ACTIVE, **settings):
    """Probe collinear H3 on LEPS."""
    x0 = X(r1, r2)
    objective = Objective(calculator or LEPSCalculator(), leps_state(x0))
    return Subspace2NProber(**settings).probe(objective, x0, active)


def chain_start():
    """Return the perturbed chain geometry of the value test."""
    q = CHAIN_Q_STAR.copy()
    q[2] += 0.05
    q[5] += 0.1
    q[7] += 0.3
    return chain_zmatrix(q)


def chain_probe(calculator=None, active=CHAIN_ACTIVE, x0=None, **settings):
    """Probe the C5 chain."""
    x0 = chain_start() if x0 is None else x0
    objective = Objective(calculator or ChainCalculator(), chain_molecule(x0))
    return Subspace2NProber(**settings).probe(objective, x0, active)


def assemble(result, field):
    """Rebuild the symmetrised Hessian from the tasks' ``field``."""
    last = {(t.index, t.sign): t for t in sorted(result.tasks, key=lambda t: t.round)}
    h = np.array(
        [
            (getattr(last[i, 1], field) - getattr(last[i, -1], field)) / (2.0 * result.deltas[i])
            for i in range(len(result.deltas))
        ]
    )
    return 0.5 * (h + h.T)


# --- Constants, exports and the constructor ----------------------------------------------------


def test_constants():
    """The exported constants have their specified values."""
    assert probe.DELTA_BOND_ANG == 0.03
    assert probe.DELTA_ANGULAR_RAD == 0.05
    assert probe.SLIP_RMSD_ANG == 0.25
    assert probe.MAX_SLIP_HALVINGS == 3
    assert probe.NEGATIVE_CURVATURE_THRESHOLD == 1e-3
    assert probe.ORIENTATION_TOL == 1e-4
    assert probe.MIN_K_EFF == 1e-3
    assert probe.FMAX_PROBE == FMAX_SCAN / 10
    assert probe.JUMP_TRUST_RADIUS_ANG == 0.15
    assert probe.MAX_JUMP_RESCALES == 5
    assert probe.V_MIN_TIE_TOL == 1e-8
    assert probe.PROBE_MODES == ("rigid", "relaxed")
    assert probe.PROBE_EXECUTORS == ("serial", "thread", "process")
    assert probe.PROBE_DECISIONS == ("prfo_jump", "scan", "higher_order")
    assert "rotamer_slip_unresolved" in PROBE_STOP_REASONS
    assert probe.RUN_OUTCOMES == (
        "ts_search_ran",
        "jump_failed",
        "scan_not_converged",
        "higher_order",
        "probe_not_converged",
    )
    assert ProbeRun.__dataclass_params__.frozen


@pytest.mark.parametrize(
    "settings",
    [
        {"mode": "loose"},
        {"executor": "gpu"},
        {"executor": "thread"},
        {"executor": "process"},
        {"max_workers": 0},
        {"max_workers": 1.5},
        {"deltas": [0.03, 0.0]},
        {"deltas": [np.inf]},
        {"deltas": [[0.03]]},
        {"pre_relax": 1},
        {"fmax": 0.0},
        {"fmax": np.nan},
        {"max_relax_steps": 0},
        {"slip_rmsd": 0.0},
        {"max_slip_halvings": -1},
        {"max_slip_halvings": 1.5},
        {"negative_curvature_threshold": 0.0},
        {"negative_curvature_threshold": np.inf},
    ],
)
def test_constructor_rejects(settings):
    """A bad setting raises at construction."""
    with pytest.raises(ValueError):
        Subspace2NProber(**settings)


# --- US-001: the stencil -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "active",
    [
        (),
        (InternalPrimitive(kind="linear_bend", atoms=(0, 1, 2), weight=1.0, axis=0),),
        (bond(0, 3),),
        (bond(0, 1), bond(0, 1)),
        (bond(0, 1), bond(1, 0)),
        (angle(0, 1, 2), angle(2, 1, 0)),
    ],
)
def test_bad_active_primitives_raise_before_any_evaluation(active):
    """No primitive, a bad kind or atom, or a duplicate raises with no calculator call."""
    calculator = Counting(LEPSCalculator())
    with pytest.raises(ValueError):
        leps_probe(calculator=calculator, active=active)
    assert calculator.calls == 0


@pytest.mark.parametrize(
    "x0",
    [np.zeros(8), np.full(9, np.nan), np.zeros((3, 3))],
)
def test_bad_x0_raises(x0):
    """``x0`` must be 3M finite values, flat."""
    objective = Objective(LEPSCalculator(), leps_state(X(0.9, 0.9)))
    with pytest.raises(ValueError, match="x0"):
        Subspace2NProber().probe(objective, x0, LEPS_ACTIVE)


@pytest.mark.parametrize("product", [[1.0], [1.0, np.nan]])
def test_bad_product_values_and_delta_length_raise(product):
    """Product values and deltas must match N."""
    x0 = X(0.9, 0.93)
    calculator = Counting(LEPSCalculator())
    objective = Objective(calculator, leps_state(x0))
    with pytest.raises(ValueError, match="product_active_values"):
        Subspace2NProber().probe(objective, x0, LEPS_ACTIVE, product_active_values=product)
    with pytest.raises(ValueError, match="deltas"):
        Subspace2NProber(deltas=[0.03]).probe(objective, x0, LEPS_ACTIVE)
    assert calculator.calls == 0


def bent_water(degrees):
    """Return flat H-O-H coordinates (H, O, H) with the given angle."""
    theta = np.radians(degrees)
    return np.array(
        [0.96, 0.0, 0.0, 0.0, 0.0, 0.0, 0.96 * np.cos(theta), 0.96 * np.sin(theta), 0.0]
    )


@pytest.mark.parametrize("degrees", [176.0, 173.0, 2.0])
def test_angle_out_of_range_raises_before_any_evaluation(degrees):
    """An angle above 175 degrees, or displaced outside (0, 175], raises."""
    x0 = bent_water(degrees)
    template = Molecule(
        symbols=["H", "O", "H"],
        coordinates=x0.reshape(3, 3).tolist(),
        charge=0,
        spin_multiplicity=1,
    )
    calculator = Counting(LEPSCalculator())
    with pytest.raises(ValueError, match="angle"):
        Subspace2NProber().probe(Objective(calculator, template), x0, (angle(0, 1, 2),))
    assert calculator.calls == 0


def test_stencil_order_deltas_targets_and_dihedral_wrap():
    """Tasks run i then +/-, with default deltas by kind and dihedral targets in (-pi, pi]."""
    q = CHAIN_Q_STAR.copy()
    q[7] = np.pi - 0.02
    x0 = chain_zmatrix(q)
    active = (bond(0, 1), angle(0, 1, 2), dihedral(0, 1, 2, 3))
    result = chain_probe(x0=x0, active=active, mode="rigid")
    assert result.converged, result.diagnostics
    assert [(t.index, t.sign, t.round) for t in result.tasks] == [
        (i, s, 0) for i in range(3) for s in (1, -1)
    ]
    assert result.deltas == (0.03, 0.05, 0.05)
    assert result.q0_active_values == pytest.approx((q[0], q[4], q[7]), abs=1e-12)
    for task in result.tasks:
        expected = np.array(result.q0_active_values)
        expected[task.index] += task.sign * task.delta
        if task.index == 2 and task.sign == 1:
            expected[2] -= 2.0 * np.pi
        assert task.target_active_values == pytest.approx(expected, abs=1e-12)
        coords = GeodesicInternals(["C"] * 5, active_primitives=active)
        coords.build(task.coords)
        reached = coords.values(task.coords)[:3]
        assert reached == pytest.approx(expected, abs=1e-7)
    assert result.diagnostics["provisional_angle_rule"] is True


def test_unreachable_seed_is_a_coordinate_error():
    """A seed that ``enforce`` cannot reach stops the probe, not the program."""
    result = leps_probe(mode="rigid", deltas=[1.5, 0.03])
    assert not result.converged
    assert result.stop_reason == "coordinate_error"
    assert result.diagnostics["failed_task"] == (0, -1, 0)
    assert [(t.index, t.sign) for t in result.tasks] == [(0, 1)]


# --- US-002 and US-003: the two modes ------------------------------------------------------------


def test_rigid_counts_and_projection():
    """Rigid: 2N + 1 gradients, no Hessian, no relaxation, the full-pinv projection."""
    calculator = Counting(LEPSCalculator())
    result = leps_probe(calculator=calculator, mode="rigid")
    assert result.converged, result.diagnostics
    assert result.n_grad_calls == 5 == calculator.calls
    assert result.n_hess_calls == 0
    assert result.diagnostics["x0_grad_calls"] == 1
    assert result.diagnostics["pre_relaxed"] is False
    np.testing.assert_array_equal(result.x0_coords, X(0.90, 0.93))
    np.testing.assert_array_equal(result.g0, result.diagnostics["g0_full_pinv"])
    for task in result.tasks:
        assert (task.fmax, task.relax_converged, task.relax_gradient_max) == (None, None, None)
        assert (task.n_grad_calls, task.n_hess_calls) == (1, 0)
        coords = GeodesicInternals(["H"] * 3, active_primitives=LEPS_ACTIVE)
        coords.build(task.coords)
        expected = (coords.b_pinv(task.coords).T @ task.gradient)[:2]
        np.testing.assert_array_equal(task.g_active, expected)
        np.testing.assert_array_equal(task.g_active, task.g_active_full_pinv)


def test_relaxed_counts_and_projection():
    """Relaxed: every relaxation is followed by one evaluation, booked to its task."""
    calculator = Counting(LEPSCalculator())
    result = leps_probe(calculator=calculator)
    assert result.converged, result.diagnostics
    x0_calls = result.diagnostics["x0_grad_calls"]
    assert result.n_grad_calls == x0_calls + sum(t.n_grad_calls for t in result.tasks)
    assert result.n_grad_calls == 10 == calculator.calls
    assert result.n_hess_calls == 0
    assert result.diagnostics["pre_relaxed"] is True
    np.testing.assert_array_equal(result.g0, result.diagnostics["g0_rows"])
    for task in result.tasks:
        assert task.fmax == probe.FMAX_PROBE
        assert task.relax_converged is True
        assert 0.0 <= task.relax_gradient_max <= task.fmax
        assert task.n_grad_calls == 2
        coords = GeodesicInternals(["H"] * 3, active_primitives=LEPS_ACTIVE)
        coords.build(task.coords)
        expected = np.linalg.lstsq(coords.b_matrix(task.coords)[:2].T, task.gradient, rcond=None)[0]
        np.testing.assert_array_equal(task.g_active, expected)
        np.testing.assert_array_equal(task.g_active, task.g_active_rows)


def test_without_pre_relax():
    """``pre_relax=False`` uses ``x0`` as given and spends one call on it."""
    x0 = chain_start()
    result = chain_probe(pre_relax=False, slip_rmsd=np.inf)
    assert result.converged, result.diagnostics
    np.testing.assert_array_equal(result.x0_coords, x0)
    assert result.diagnostics["pre_relaxed"] is False
    assert result.diagnostics["x0_grad_calls"] == 1


def test_pre_relax_calls_are_booked_to_x0():
    """The pre-relaxation and the evaluation after it are ``x0_grad_calls``."""
    calculator = Counting(ChainCalculator())
    result = chain_probe(calculator=calculator)
    assert result.converged, result.diagnostics
    assert result.diagnostics["x0_grad_calls"] > 2
    assert result.n_grad_calls == calculator.calls
    assert result.n_grad_calls == result.diagnostics["x0_grad_calls"] + sum(
        t.n_grad_calls for t in result.tasks
    )
    q0, _ = chain_internals(chain_start())
    assert result.q0_active_values == pytest.approx(tuple(q0[:2]), abs=1e-12)
    relaxed, _ = chain_internals(result.x0_coords)
    assert relaxed[:2] == pytest.approx(q0[:2], abs=1e-8)


# --- US-004: executors ---------------------------------------------------------------------------


def test_executors_agree_bit_for_bit():
    """``serial``, ``thread`` and ``process`` give the same Hessian and the same call counts."""
    serial = leps_probe()
    for executor in ("thread", "process"):
        other = leps_probe(executor=executor, max_workers=2)
        assert other.converged, other.diagnostics
        assert np.array_equal(other.h_active, serial.h_active)
        assert [t.n_grad_calls for t in other.tasks] == [t.n_grad_calls for t in serial.tasks]
        assert [(t.index, t.sign) for t in other.tasks] == STENCIL
        assert other.n_grad_calls == serial.n_grad_calls
        assert other.diagnostics["executor"] == executor
        assert other.diagnostics["max_workers"] == 2
        assert not other.tasks[0].coords.flags.writeable
        assert not other.tasks[0].g_active.flags.writeable


class Unpicklable(Counting):
    """A calculator that cannot be sent to a child process."""

    def __init__(self):
        """Hold a lambda."""
        super().__init__(LEPSCalculator())
        self.hook = lambda: None


def test_unpicklable_calculator_raises_before_any_evaluation():
    """``process`` checks pickling first."""
    calculator = Unpicklable()
    with pytest.raises(ValueError, match="picklable"):
        leps_probe(calculator=calculator, executor="process", max_workers=2)
    assert calculator.calls == 0


def test_callers_objective_is_not_shared():
    """The probe counts on its own objectives."""
    x0 = X(0.90, 0.93)
    objective = Objective(LEPSCalculator(), leps_state(x0))
    Subspace2NProber().probe(objective, x0, LEPS_ACTIVE)
    assert (objective.n_grad_calls, objective.n_hess_calls) == (0, 0)


# --- US-006: assembly ----------------------------------------------------------------------------


def test_sign_of_v_min_breaks_ties_on_the_lowest_index():
    """At a symmetric 2 x 2 matrix ``v_min`` is (1, -1)/sqrt(2), not its negative."""
    _, vectors = np.linalg.eigh(np.array([[0.1, 0.3], [0.3, 0.1]]))
    for start in (vectors[:, 0], -vectors[:, 0]):
        v = _fix_sign(start)
        np.testing.assert_allclose(v, np.array([1.0, -1.0]) / np.sqrt(2.0), rtol=0, atol=1e-12)
    np.testing.assert_array_equal(_fix_sign(np.array([0.6, -0.8])), [-0.6, 0.8])
    np.testing.assert_array_equal(
        _fix_sign(np.array([-0.5, 0.5 + 5e-9, 0.1])), [0.5, -0.5 - 5e-9, -0.1]
    )


def test_assembly_and_diagnostics():
    """``H_active`` and the noise diagnostics follow their definitions."""
    result = chain_probe()
    d = result.diagnostics
    last = {(t.index, t.sign): t for t in result.tasks}
    h_raw = np.array(
        [(last[i, 1].g_active - last[i, -1].g_active) / (2 * result.deltas[i]) for i in range(2)]
    )
    np.testing.assert_array_equal(result.h_active, 0.5 * (h_raw + h_raw.T))
    values, vectors = np.linalg.eigh(result.h_active)
    np.testing.assert_array_equal(result.eigenvalues, values)
    np.testing.assert_array_equal(result.v_min, result.eigenvectors[:, 0])
    np.testing.assert_allclose(np.abs(result.v_min), np.abs(vectors[:, 0]), rtol=0, atol=1e-15)
    assert d["hessian_asymmetry"] == pytest.approx(
        np.linalg.norm(h_raw - h_raw.T) / np.linalg.norm(h_raw)
    )
    relax = max(
        (last[i, 1].relax_gradient_max + last[i, -1].relax_gradient_max) / (2 * result.deltas[i])
        for i in range(2)
    )
    noise = max(relax, np.abs(h_raw - h_raw.T).max() / 2)
    assert d["noise_estimate"] == pytest.approx(noise)
    assert d["decision_margin"] == pytest.approx(abs(values[0] + 1e-3) / noise)


# --- US-007: the decision ------------------------------------------------------------------------


class BondQuadratic:
    """``E = 1/2 d^T A d`` in the two bond lengths of three atoms, ``d = r - r_start``."""

    def __init__(self, eigenvalues):
        """Give ``A`` the eigenvalues, in a rotated frame."""
        c, s = np.cos(0.3), np.sin(0.3)
        rotation = np.array([[c, -s], [s, c]])
        self.a = rotation @ np.diag(eigenvalues) @ rotation.T

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and analytic forces."""
        r = state.coords_array()
        u, v = r[1] - r[0], r[2] - r[1]
        a, b = np.linalg.norm(u), np.linalg.norm(v)
        d = np.array([a - 1.0, b - 1.0])
        g_r = self.a @ d
        gradient = np.array([-g_r[0] * u / a, g_r[0] * u / a - g_r[1] * v / b, g_r[1] * v / b])
        return SimpleNamespace(
            energy_hartree=float(0.5 * d @ g_r),
            forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


@pytest.mark.parametrize(
    ("eigenvalues", "decision", "within"),
    [
        ((-0.1, 0.5), "prfo_jump", False),
        ((0.01, 0.5), "scan", False),
        ((-0.1, -0.0005), "higher_order", True),
        ((-0.1, -0.05), "higher_order", False),
    ],
)
def test_decision_on_a_quadratic(eigenvalues, decision, within):
    """The spectrum of a known quadratic picks the decision."""
    result = leps_probe(1.0, 1.0, calculator=BondQuadratic(eigenvalues), mode="rigid")
    assert result.converged, result.diagnostics
    np.testing.assert_allclose(result.eigenvalues, eigenvalues, rtol=0, atol=1e-6)
    assert result.decision == decision
    assert result.diagnostics["lambda_2_within_threshold"] is within


def test_decision_boundaries():
    """The threshold itself is not negative curvature, and one coordinate needs no second."""
    assert _decide(np.array([-1e-3, 0.5]), 1e-3) == "scan"
    assert _decide(np.array([np.nextafter(-1e-3, -1.0), 0.5]), 1e-3) == "prfo_jump"
    assert _decide(np.array([-0.1]), 1e-3) == "prfo_jump"
    assert _decide(np.array([-0.1, 0.0]), 1e-3) == "higher_order"


def test_one_active_coordinate():
    """N = 1 gives a 1 x 1 Hessian and no second eigenvalue to flag."""
    result = leps_probe(active=(bond(0, 1),), mode="rigid")
    assert result.h_active.shape == (1, 1)
    assert result.n_grad_calls == 3
    assert result.diagnostics["lambda_2_within_threshold"] is False


# --- US-008: failures return ---------------------------------------------------------------------


def assert_failed(result, stop_reason, failed_task):
    """Check the shape of a failed result."""
    assert not result.converged
    assert result.stop_reason == stop_reason
    assert result.decision is None
    assert result.h_active is None and result.v_min is None
    assert result.eigenvalues is None and result.eigenvectors is None
    assert result.diagnostics["error"]
    assert result.diagnostics["failed_task"] == failed_task
    for key in (
        "hessian_asymmetry",
        "noise_estimate",
        "decision_margin",
        "lambda_2_within_threshold",
    ):
        assert result.diagnostics[key] is None


@pytest.mark.parametrize("mode", ["rigid", "relaxed"])
def test_calculator_error_on_the_third_call(mode):
    """A calculator failure inside the stencil keeps the finished tasks."""
    calculator = Counting(LEPSCalculator(), fail_on=3)
    result = leps_probe(calculator=calculator, mode=mode)
    # Rigid calls: x0, (0,+1), (0,-1). Relaxed calls: pre-relax, x0, the first relaxation.
    failed = (0, -1, 0) if mode == "rigid" else (0, 1, 0)
    assert_failed(result, "calculator_error", failed)
    assert len(result.tasks) == (1 if mode == "rigid" else 0)
    assert result.n_grad_calls == 3 == calculator.calls


def test_calculator_error_at_x0():
    """A failure at the starting point leaves ``g0`` unknown."""
    result = leps_probe(calculator=Counting(LEPSCalculator(), fail_on=1), mode="rigid")
    assert_failed(result, "calculator_error", "x0")
    assert result.tasks == ()
    assert np.isnan(result.g0).all()
    assert result.diagnostics["g0_rows"] is None
    assert result.n_grad_calls == 1


def test_pool_keeps_every_finished_task():
    """A pool finishes what it submitted and reports the first failure in task order."""
    calculator = Counting(LEPSCalculator(), fail_on=3)
    result = leps_probe(calculator=calculator, mode="rigid", executor="thread", max_workers=1)
    assert_failed(result, "calculator_error", (0, -1, 0))
    assert [(t.index, t.sign) for t in result.tasks] == [(0, 1), (1, 1), (1, -1)]
    assert result.n_grad_calls == 5


def test_unconverged_task_relaxation():
    """A task whose relaxation runs out of steps stops the probe."""
    result = chain_probe(pre_relax=False, max_relax_steps=1)
    assert_failed(result, "relaxation_failed", (0, 1, 0))
    assert result.tasks == ()


def test_unconverged_pre_relaxation():
    """So does a pre-relaxation, at x0."""
    result = chain_probe(max_relax_steps=1)
    assert_failed(result, "relaxation_failed", "x0")
    assert result.diagnostics["pre_relaxed"] is False
    assert result.n_grad_calls == result.diagnostics["x0_grad_calls"] > 0


@pytest.mark.filterwarnings("ignore:overflow encountered")
def test_non_finite_gradient_is_a_calculator_error():
    """A force that overflows in the unit conversion does not reach the Hessian."""

    class Huge:
        def evaluate(self, state, *, forces=True, hessian=False):
            return SimpleNamespace(
                energy_hartree=0.0,
                forces_hartree_per_bohr=np.full((3, 3), 1.5e308),
                hessian_hartree_per_bohr2=None,
            )

    assert_failed(leps_probe(calculator=Huge(), mode="rigid"), "calculator_error", "x0")


def test_other_exceptions_propagate(monkeypatch):
    """Only calculator and coordinate failures are turned into results."""

    def broken(*args):
        raise RuntimeError("bug")

    monkeypatch.setattr("eta_tsopt.probe.subspace_2n._projections", broken)
    with pytest.raises(RuntimeError, match="bug"):
        leps_probe(mode="rigid")


# --- US-014: the record --------------------------------------------------------------------------


def test_record_rebuilds_the_hessian_and_is_read_only():
    """H rebuilds from the tasks bit for bit, and every array is read-only."""
    x0 = X(0.90, 0.93)
    result = Subspace2NProber().probe(
        Objective(LEPSCalculator(), leps_state(x0)),
        x0,
        LEPS_ACTIVE,
        product_active_values=[1.5, 0.75],
    )
    assert isinstance(result, ProbeResult)
    assert all(isinstance(t, ProbeTask) for t in result.tasks)
    assert np.array_equal(assemble(result, "g_active"), result.h_active)
    arrays = [result.x0_coords, result.g0, result.h_active, result.eigenvalues]
    arrays += [result.eigenvectors, result.v_min]
    for task in result.tasks:
        arrays += [task.coords, task.gradient, task.g_active]
        arrays += [task.g_active_rows, task.g_active_full_pinv]
    assert not any(a.flags.writeable for a in arrays)
    assert x0.flags.writeable
    assert result.stop_reason == "converged"
    assert result.mode == "relaxed"
    assert result.active_primitives == LEPS_ACTIVE
    assert result.rotamer_slip_detected is False
    assert result.slip_counts == (0, 0)
    assert result.spectator_rmsd == ((0.0,) * 3, (0.0,) * 3)
    assert result.wall_time_sec > 0.0
    d = result.diagnostics
    assert d["mode"] == "relaxed"
    assert d["executor"] == "serial"
    assert d["max_workers"] is None
    assert d["n_tasks"] == 4
    assert d["n_rounds"] == 1
    assert d["slip_alignment"] == "no_heavy_spectators"
    assert d["provisional_angle_rule"] is False
    assert d["fmax"] == probe.FMAX_PROBE
    assert d["ts_version"] == eta_tsopt.__version__
    assert d["product_active_values"] == (1.5, 0.75)
    assert "error" not in d and "failed_task" not in d
    assert pickle.loads(pickle.dumps(result)).h_active.shape == (2, 2)


# --- US-015: value test on LEPS ------------------------------------------------------------------


def leps_gradient(r1, r2):
    """Return the analytic collinear gradient in ``(r_AB, r_BC)``."""
    result = LEPSCalculator().evaluate(leps_state(X(r1, r2)))
    g = -result.forces_hartree_per_bohr.ravel() / BOHR_ANGSTROM
    return np.array([g[3] + g[6], g[6]])


def leps_reference(r1, r2, h=1e-6):
    """Return the collinear r-Hessian from central differences of the gradient."""
    matrix = np.array(
        [
            (leps_gradient(r1 + h, r2) - leps_gradient(r1 - h, r2)) / (2 * h),
            (leps_gradient(r1, r2 + h) - leps_gradient(r1, r2 - h)) / (2 * h),
        ]
    )
    return 0.5 * (matrix + matrix.T)


def test_leps_value():
    """Rigid ``H_active`` matches the reference to O(delta^2), and so does ``v_min``."""
    reference = leps_reference(0.95, 0.85)
    coarse = leps_probe(0.95, 0.85, mode="rigid")
    fine = leps_probe(0.95, 0.85, mode="rigid", deltas=[0.015, 0.015])
    error = np.abs(coarse.h_active - reference).max()
    assert error <= 6e-3
    assert 3.0 <= error / np.abs(fine.h_active - reference).max() <= 5.0
    v_ref = np.linalg.eigh(reference)[1][:, 0]
    cosine = min(1.0, abs(float(coarse.v_min @ v_ref)))
    assert np.degrees(np.arccos(cosine)) <= 0.5


# --- US-016: value test on the chain -------------------------------------------------------------


def test_zmatrix_reproduces_the_internals():
    """The chain's builder puts all nine coordinates where asked."""
    values, _ = chain_internals(chain_zmatrix(CHAIN_Q_STAR))
    np.testing.assert_allclose(values, CHAIN_Q_STAR, rtol=0, atol=1e-12)
    atoms = chain_zmatrix(CHAIN_Q_STAR).reshape(5, 3)
    np.testing.assert_array_equal(atoms[0], 0.0)
    np.testing.assert_array_equal(atoms[1, 1:], 0.0)
    assert atoms[2, 2] == 0.0


def test_chain_value_matches_the_schur_complement():
    """Relaxed ``H_active`` is the Schur complement; the other two projections are not."""
    k = chain_force_constants()
    a, s = [0, 1], list(range(2, 9))
    schur = k[np.ix_(a, a)] - k[np.ix_(a, s)] @ np.linalg.solve(k[np.ix_(s, s)], k[np.ix_(s, a)])
    result = chain_probe()
    assert result.converged, result.diagnostics
    assert np.abs(result.h_active - schur).max() <= 1e-4
    assert np.abs(assemble(result, "g_active_full_pinv") - schur).max() >= 1e-2
    rigid = chain_probe(mode="rigid")
    assert rigid.converged, rigid.diagnostics
    assert np.abs(rigid.h_active - schur).max() >= 1e-2


def test_default_relaxation_step_cap_is_the_named_constant():
    """Slice 45 (ADR-0074): the prober's default is the scan's MAX_RELAX_STEPS, 500."""
    assert MAX_RELAX_STEPS == 500
    default = inspect.signature(Subspace2NProber.__init__).parameters["max_relax_steps"].default
    assert default == MAX_RELAX_STEPS


def test_every_probe_relaxation_gets_the_step_cap(monkeypatch):
    """Slice 45: the x0 pre-relaxation and every displaced task pass the cap to ``_relax``."""
    from eta_tsopt.probe import subspace_2n

    original = subspace_2n._relax
    caps = []

    def spy(*args, **kwargs):
        caps.append(args[5])
        return original(*args, **kwargs)

    monkeypatch.setattr(subspace_2n, "_relax", spy)
    result = leps_probe(mode="relaxed")
    assert result.converged, result.diagnostics
    assert len(caps) == 1 + len(result.tasks)  # the pre-relaxation, then every displaced task
    assert set(caps) == {500}
    caps.clear()
    leps_probe(mode="relaxed", max_relax_steps=7)
    assert caps and set(caps) == {7}
