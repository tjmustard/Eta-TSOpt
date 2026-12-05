"""US-008 and US-009: the back-transform and the constraint polish."""

import numpy as np
import pytest
from test_geodesic_primitives import built

from eta_tsopt import CoordinateError
from eta_tsopt.coords import constants


def kinds(system):
    """Return the kind of every primitive."""
    return [p.kind for p in system.primitives]


def single(system, index, value):
    """Return a step that is ``value`` on one primitive and 0 elsewhere."""
    dq = np.zeros(len(system.primitives))
    dq[index] = value
    return dq


def test_small_step_converges():
    """A small consistent step on water is reached, and the inputs are left alone."""
    system, x = built("water")
    target = x + np.random.default_rng(9).normal(scale=0.02, size=x.size)
    dq = system.values(target) - system.values(x)
    before_x, before_dq = x.copy(), dq.copy()
    result = system.step_cartesian(x, dq)
    assert result.converged
    assert 1 <= result.iterations <= 25
    assert result.dx_norm < 1e-6
    assert result.residual < 1e-6
    assert np.allclose(system.values(result.x), system.values(target), rtol=0, atol=1e-6)
    assert np.array_equal(x, before_x)
    assert np.array_equal(dq, before_dq)


def test_mask_restricts_the_residual():
    """Unmasked entries of dq are ignored, and only masked rows count."""
    system, x = built("water")
    angle = kinds(system).index("angle")
    dq = np.full(len(system.primitives), 0.5)
    dq[angle] = 0.1
    result = system.step_cartesian(x, dq, mask=[angle])
    assert result.converged
    assert result.residual < 1e-8
    assert system.values(result.x)[angle] == pytest.approx(system.values(x)[angle] + 0.1)


def first_order_point(system, x, dq):
    """Return x + B+ W dq over every primitive."""
    return x + system.b_pinv(x) @ (system.weights * dq)


def test_iteration_cap_returns_the_first_order_point(monkeypatch):
    """At the cap the result is the first-order point, flagged unconverged."""
    monkeypatch.setattr(constants, "BT_MAX_ITER", 1)
    system, x = built("water")
    dq = single(system, kinds(system).index("angle"), 0.8)
    result = system.step_cartesian(x, dq)
    assert (result.converged, result.iterations) == (False, 1)
    assert np.allclose(result.x, first_order_point(system, x, dq), rtol=0, atol=1e-14)
    assert result.dx_norm > 1e-6
    assert result.residual > 1e-6


def test_divergence_stops_early():
    """An angle far beyond 180 degrees blows up; the first-order point comes back."""
    system, x = built("bent_h3")
    dq = single(system, kinds(system).index("angle"), 2.0)
    result = system.step_cartesian(x, dq)
    assert not result.converged
    assert result.iterations < constants.BT_MAX_ITER
    assert np.allclose(result.x, first_order_point(system, x, dq), rtol=0, atol=1e-14)
    assert np.isfinite([result.dx_norm, result.residual]).all()


def test_unreachable_step_does_not_raise():
    """A negative bond length is never reached, and never raises."""
    system, x = built("bent_h3")
    result = system.step_cartesian(x, single(system, 0, -2.0))
    assert not result.converged
    assert result.iterations <= constants.BT_MAX_ITER


def test_dihedral_target_is_wrapped():
    """A dihedral step through the branch cut takes the short way."""
    system, x = built("ethane")
    dihedral = kinds(system).index("dihedral")
    value = system.values(x)[dihedral]
    dq = single(system, dihedral, 2 * np.pi + 0.05)
    result = system.step_cartesian(x, dq, mask=[dihedral])
    assert result.converged
    moved = system.values(result.x)[dihedral] - value
    assert np.angle(np.exp(1j * moved)) == pytest.approx(0.05, abs=1e-6)


def test_bad_step_input():
    """A wrong length or index is a coordinate error."""
    system, x = built("water")
    with pytest.raises(CoordinateError):
        system.step_cartesian(x, np.zeros(99))
    with pytest.raises(CoordinateError):
        system.step_cartesian(x, np.zeros(len(system.primitives)), mask=[99])


def test_enforce_holds_an_angle():
    """US-009: the H-O-H angle held 5 degrees open is met to 1e-8."""
    system, x = built("water")
    angle = kinds(system).index("angle")
    target = system.values(x)[angle] + np.radians(5.0)
    before = x.copy()
    held = system.enforce(x, [angle], [target])
    assert abs(system.values(held)[angle] - target) < 1e-8
    assert np.array_equal(x, before)


def test_enforce_failure():
    """An unreachable target raises, and so does a mismatched target list."""
    system, x = built("water")
    angle = kinds(system).index("angle")
    with pytest.raises(CoordinateError):
        system.enforce(x, [angle], [4.0])
    with pytest.raises(CoordinateError):
        system.enforce(x, [angle], [1.0, 2.0])
