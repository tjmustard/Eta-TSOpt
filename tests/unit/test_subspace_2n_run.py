"""``Subspace2NProber.run``: Case A jump, Case B scan, P-RFO, AC2 (release-0.3.0, slice 03)."""

from dataclasses import replace
from functools import cache
from types import SimpleNamespace

import numpy as np
import pytest
from probe_surfaces import X, bond

from eta_tsopt import Molecule
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import LEPS_SADDLE_R_ANG, leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.errors import CoordinateError
from eta_tsopt.opt import FMAX_PHYSICAL, Objective
from eta_tsopt.probe import (
    JUMP_TRUST_RADIUS_ANG,
    MAX_JUMP_RESCALES,
    RUN_OUTCOMES,
    ProbeResult,
    ProbeRun,
    Subspace2NProber,
)
from eta_tsopt.scan import compute_step_cutoff

ACTIVE = (bond(0, 1), bond(1, 2))
PRFO = {"fmax": FMAX_PHYSICAL, "max_steps": 100}
HEAVY = (195.0, 35.45, 195.0)


def case_b_start():
    """Return v0.2.0's AC1 start: a bent H3 with r_AB + r_BC twice the saddle bond length."""
    theta = np.radians(150.0)
    return np.array([-0.80, 0, 0, 0, 0, 0, -1.031226 * np.cos(theta), 1.031226 * np.sin(theta), 0])


def objective_at(x0, calculator=None):
    """Return an objective on LEPS at ``x0``."""
    return Objective(calculator or LEPSCalculator(), leps_state(x0))


class CountingLEPS:
    """LEPS that counts its calls."""

    def __init__(self):
        """Start at zero calls."""
        self.inner = LEPSCalculator()
        self.calls = 0

    def evaluate(self, state: Molecule, *, forces=True, hessian=False):
        """Count, then delegate."""
        self.calls += 1
        return self.inner.evaluate(state, forces=forces, hessian=hessian)


@cache
def case_b_probe() -> ProbeResult:
    """Probe the Case B start once."""
    x0 = case_b_start()
    return Subspace2NProber().probe(objective_at(x0), x0, ACTIVE)


class StubScanner:
    """A scanner that records its call and returns ``result``."""

    def __init__(self, result=None):
        """Keep the result to return."""
        self.result = result if result is not None else SimpleNamespace(converged=False)
        self.calls = []

    def scan(self, objective, x0, active, direction, **kwargs):
        """Record the arguments."""
        self.calls.append((objective, np.asarray(x0), active, np.asarray(direction), kwargs))
        return self.result


def patch_probe(monkeypatch, result):
    """Make ``Subspace2NProber.probe`` return ``result`` without evaluating anything."""
    monkeypatch.setattr(Subspace2NProber, "probe", lambda self, *a, **k: result)


def run_case_b(monkeypatch, probe, scanner=None, **kwargs):
    """Run Case B from a fixed ``probe``."""
    patch_probe(monkeypatch, probe)
    x0 = case_b_start()
    scanner = scanner or StubScanner()
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE, scanner=scanner, **kwargs)
    return run, scanner


# --- AC2 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("start", [(0.90, 0.93), (0.925613, 0.905613)])
def test_ac2_case_a_jump_then_prfo(start):
    """AC2: a negative-curvature start takes the jump and P-RFO ends within 0.02 A of the saddle."""
    x0 = X(*start)
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE, prfo_kwargs=PRFO)
    print(f"AC2 {start}: lambda={run.probe.eigenvalues} margin={run.probe.diagnostics}")
    assert run.probe.decision == "prfo_jump"
    assert run.probe.diagnostics["decision_margin"] >= 10
    assert run.scan is None
    assert run.outcome == "ts_search_ran"
    assert run.jump_coords is not None
    assert np.linalg.norm(run.jump_coords - run.probe.x0_coords) <= 0.15 + 1e-9
    assert run.ts is not None and run.ts.converged
    a, b, c = run.ts.ts_molecule.coords_array().reshape(3, 3)
    deviation = [
        abs(float(np.linalg.norm(a - b)) - LEPS_SADDLE_R_ANG),
        abs(float(np.linalg.norm(c - b)) - LEPS_SADDLE_R_ANG),
    ]
    print(f"AC2 {start}: deviation {deviation}")
    assert max(deviation) < 0.02


# --- Case B mechanics: never assert where the scan lands (Q4 option A) --------------------------


def test_case_b_mechanics():
    """The scan runs along sigma * v_min with the v0.2.0 cutoff for these masses and k_eff."""
    x0 = case_b_start()
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE, masses=HEAVY, prfo_kwargs=PRFO)
    probe = run.probe
    assert probe.decision == "scan"
    assert probe.diagnostics["decision_margin"] >= 10
    assert run.scan is not None
    sigma = np.sign(probe.g0 @ probe.v_min)
    assert np.allclose(run.scan.direction, sigma * probe.v_min, rtol=0, atol=1e-12)
    k_eff = max(abs(probe.eigenvalues[0]), 1e-3)
    expected = compute_step_cutoff([HEAVY[0] + HEAVY[1], HEAVY[1] + HEAVY[2]], k_eff)
    assert run.scan.step_cutoff == expected
    assert run.jump_coords is None
    if run.scan.converged:
        assert run.ts is not None
        assert run.outcome == "ts_search_ran"
    else:
        assert run.ts is None
        assert run.outcome == "scan_not_converged"


# --- The edges -----------------------------------------------------------------------------------


def test_scan_not_converged_runs_no_prfo(monkeypatch):
    """(a) A scan that did not converge gives scan_not_converged and no P-RFO."""
    probe = case_b_probe()
    scanner = StubScanner()
    run, _ = run_case_b(monkeypatch, probe, scanner, masses=HEAVY)
    assert run.outcome == "scan_not_converged"
    assert run.scan is scanner.result and run.ts is None and run.jump_coords is None
    ((objective, x0, active, direction, kwargs),) = scanner.calls
    assert isinstance(objective, Objective)
    assert np.array_equal(x0, probe.x0_coords)
    assert active == ACTIVE
    assert kwargs["masses"] == HEAVY
    assert kwargs["k_eff"] == max(abs(probe.eigenvalues[0]), 1e-3)
    sigma = 1.0 if probe.g0 @ probe.v_min > 0 else -1.0
    assert np.array_equal(direction, sigma * probe.v_min)
    assert run.detail == f"sigma={int(sigma):+d} from gradient"
    assert run.outcome in RUN_OUTCOMES


def test_scanner_defaults_to_bracketed_bisection(monkeypatch):
    """No scanner given: the default ``BracketedBisectionScanner`` runs."""
    seen = []

    def fake_scan(self, *args, **kwargs):
        seen.append(type(self).__name__)
        return SimpleNamespace(converged=False)

    monkeypatch.setattr("eta_tsopt.scan.BracketedBisectionScanner.scan", fake_scan)
    patch_probe(monkeypatch, case_b_probe())
    x0 = case_b_start()
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE)
    assert seen == ["BracketedBisectionScanner"]
    assert run.outcome == "scan_not_converged"


@pytest.mark.parametrize(
    ("shift", "sigma", "source"),
    [(+0.3, +1, "product"), (-0.3, -1, "product"), (0.0, +1, "default")],
)
def test_orientation_follows_product_when_gradient_is_flat(monkeypatch, shift, sigma, source):
    """(b) Under ORIENTATION_TOL the product orients the scan; a zero dot gives +1."""
    base = case_b_probe()
    flat = replace(base, g0=np.zeros(2))
    q0 = np.array(base.q0_active_values)
    product = q0 + shift * base.v_min  # shift 0: the product equals the start, a zero dot
    run, scanner = run_case_b(monkeypatch, flat, product_active_values=product)
    assert np.array_equal(scanner.calls[0][3], sigma * base.v_min)
    assert run.detail == f"sigma={sigma:+d} from {source}"


def test_orientation_without_product_is_positive(monkeypatch):
    """(b) A flat gradient and no product give sigma = +1."""
    flat = replace(case_b_probe(), g0=np.zeros(2))
    run, scanner = run_case_b(monkeypatch, flat)
    assert np.array_equal(scanner.calls[0][3], flat.v_min)
    assert run.detail == "sigma=+1 from default"


def test_orientation_wraps_dihedral_difference(monkeypatch):
    """(b) A dihedral's product difference is wrapped to (-pi, pi] before the dot."""
    dihedral = SimpleNamespace(kind="dihedral")
    probe = SimpleNamespace(
        v_min=np.array([1.0]), g0=np.zeros(1), q0_active_values=(3.0,), eigenvalues=np.array([0.0])
    )
    # 3.0 -> -3.0 is a short step of +0.283 rad across the cut, not a long one of -6.0.
    assert Subspace2NProber._orientation(probe, (dihedral,), [-3.0]) == (1, "product")
    assert Subspace2NProber._orientation(probe, (dihedral,), [2.5]) == (-1, "product")


def test_non_converged_probe_and_higher_order_stop(monkeypatch):
    """(c) Neither a failed probe nor higher_order branches."""
    base = case_b_probe()
    failed = replace(base, converged=False, stop_reason="relaxation_failed", decision=None)
    run, scanner = run_case_b(monkeypatch, failed)
    assert (run.outcome, run.detail) == ("probe_not_converged", "relaxation_failed")
    assert run.scan is None and run.ts is None and run.jump_coords is None and not scanner.calls

    higher = replace(base, decision="higher_order")
    run, scanner = run_case_b(monkeypatch, higher)
    assert run.outcome == "higher_order"
    assert run.scan is None and run.ts is None and run.jump_coords is None and not scanner.calls
    assert isinstance(run, ProbeRun) and run.probe is higher


def test_jump_that_stays_too_long_fails(monkeypatch):
    """(d) A jump 1 A long after the 5 rescales is jump_failed, with no P-RFO."""
    x0 = X(0.90, 0.93)
    probe = Subspace2NProber().probe(objective_at(x0), x0, ACTIVE)
    patch_probe(monkeypatch, probe)
    calls = []

    def far(self, x, dq, mask=None):
        calls.append(np.array(dq))
        point = np.array(x, dtype=float)
        point[0] += 1.0
        return SimpleNamespace(x=point, converged=True)

    monkeypatch.setattr(GeodesicInternals, "step_cartesian", far)
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE)
    assert run.outcome == "jump_failed"
    assert len(calls) == 1 + MAX_JUMP_RESCALES
    assert run.detail == "jump displacement 1 Å above 0.15 Å after 5 rescales"
    assert run.ts is None and run.scan is None and run.jump_coords is None


def test_jump_rescales_to_the_trust_radius(monkeypatch):
    """The rescale scales dq by the trust radius over the displacement."""
    x0 = X(0.90, 0.93)
    probe = Subspace2NProber().probe(objective_at(x0), x0, ACTIVE)
    patch_probe(monkeypatch, probe)
    steps = []

    def step(self, x, dq, mask=None):
        steps.append(np.array(dq)[:2])
        # Displacement proportional to the first entry's size: 0.4 then exactly 0.15.
        scale = 0.4 if len(steps) == 1 else 0.15
        point = np.array(x, dtype=float)
        point[0] += scale
        return SimpleNamespace(x=point, converged=True)

    monkeypatch.setattr(GeodesicInternals, "step_cartesian", step)
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE, prfo_kwargs={"max_steps": 1})
    # Later calls are P-RFO's own steps through the patched method.
    assert np.allclose(steps[1], steps[0] * JUMP_TRUST_RADIUS_ANG / 0.4, rtol=1e-12, atol=0)
    assert run.outcome == "ts_search_ran"
    assert np.linalg.norm(run.jump_coords - run.probe.x0_coords) == pytest.approx(0.15)


def test_coordinate_error_in_the_jump_fails(monkeypatch):
    """(d) A CoordinateError during the jump is jump_failed with its message."""
    x0 = X(0.90, 0.93)
    probe = Subspace2NProber().probe(objective_at(x0), x0, ACTIVE)
    patch_probe(monkeypatch, probe)

    def broken(self, x, dq, mask=None):
        raise CoordinateError("no back-transformation")

    monkeypatch.setattr(GeodesicInternals, "step_cartesian", broken)
    run = Subspace2NProber().run(objective_at(x0), x0, ACTIVE)
    assert (run.outcome, run.detail) == ("jump_failed", "no back-transformation")
    assert run.ts is None


@pytest.mark.parametrize("key", ["initial_mode", "coords"])
def test_prfo_kwargs_cannot_set_what_run_sets(key):
    """(e) initial_mode or coords in prfo_kwargs raises before any evaluation."""
    x0 = X(0.90, 0.93)
    calculator = CountingLEPS()
    with pytest.raises(ValueError, match=key):
        Subspace2NProber().run(
            objective_at(x0, calculator), x0, ACTIVE, prfo_kwargs={key: [0.0] * 9}
        )
    assert calculator.calls == 0
