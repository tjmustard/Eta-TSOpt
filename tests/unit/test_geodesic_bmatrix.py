"""US-006: the analytic B matrix against central finite differences."""

import numpy as np
import pytest
from test_geodesic_primitives import built

from eta_tsopt import InternalPrimitive
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.coords.base import wrap_angle

STEP = 1e-6


def finite_difference_b(system, x):
    """Return the central-difference derivative of the raw values, shape ``(M, 3N)``."""
    periodic = np.array([p.kind == "dihedral" for p in system.primitives])
    columns = []
    for shift in STEP * np.eye(x.size):
        difference = system.values(x + shift) - system.values(x - shift)
        difference[periodic] = wrap_angle(difference[periodic])
        columns.append(difference / (2 * STEP))
    return np.stack(columns, axis=1)


def assert_b_matches(system, x):
    """Compare the raw rows of B with finite differences."""
    analytic = system.b_matrix(x) / system.weights[:, None]
    assert np.max(np.abs(analytic - finite_difference_b(system, x))) < 1e-6


@pytest.mark.parametrize("name", ["ethane", "cyclohexene", "bent_h3", "linear_h3", "co2"])
def test_analytic_b(name):
    """Every row of every kind matches, at the build geometry."""
    system, x = built(name)
    assert_b_matches(system, x)


@pytest.mark.parametrize("name", ["cyclohexene", "linear_h3", "co2"])
def test_analytic_b_away_from_the_build_geometry(name):
    """With weights and axes held, B stays exact after the atoms move."""
    system, x = built(name)
    assert_b_matches(system, x + np.random.default_rng(4).normal(scale=0.05, size=x.size))


def test_dihedral_across_the_branch_cut():
    """A trans dihedral, where the value jumps between pi and -pi, differentiates cleanly."""
    x = np.array([0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.4, 0.0, 0.0, 1.4, -1.0, 0.0])
    trans = InternalPrimitive(kind="dihedral", atoms=(0, 1, 2, 3), weight=1.0)
    system = GeodesicInternals(["C"] * 4, [trans])
    system.build(x)
    assert abs(system.values(x)[0]) == pytest.approx(np.pi)
    assert_b_matches(system, x)


@pytest.mark.parametrize("name", ["linear_h3", "bent_h3"])
def test_conditioning(name):
    """F1: H3 stays well conditioned, bent or linear."""
    system, x = built(name)
    assert system.min_singular_value(x) > 1e-3
