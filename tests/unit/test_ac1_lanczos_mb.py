"""AC1 (TJ's Q1-A): B0 on Müller-Brown from seeded random starts, with a calibration.

Müller-Brown is unitless, so the start radius is 0.4, not 0.4 Å. B0 (``GeodesicLanczosRFO``) must
make no Hessian call, never report convergence away from a tabulated saddle, and reach a saddle in
at least 75 % of the runs. Both saddles must be reached. The own-saddle rate is printed, not
asserted. A measured rate below the threshold goes back to TJ; the seeds, counts and thresholds
here are not tuned.
"""

import numpy as np

from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_SADDLES, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates
from eta_tsopt.opt import FMAX_SURFACE, LANCZOS_STOP_REASONS, GeodesicLanczosRFO, Objective

RADIUS = 0.4
SADDLE_TOLERANCE = 1e-3


class NoHessianCalculator:
    """The Müller-Brown calculator, except that a Hessian request raises."""

    def __init__(self):
        """Wrap a default Müller-Brown calculator."""
        self._inner = MullerBrownCalculator()

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate the surface, refusing ``hessian=True``."""
        if hessian:
            raise RuntimeError("AC1 forbids Hessian calls")
        return self._inner.evaluate(state, forces=forces, hessian=hessian)


def starts(seed, n):
    """Draw ``n`` starts in the disk of radius 0.4 around each saddle, as (saddle index, x, y)."""
    rng = np.random.default_rng(seed)
    drawn = []
    for index, (sx, sy) in enumerate(MB_SADDLES):
        for _ in range(n):
            r = RADIUS * np.sqrt(rng.random())
            theta = 2.0 * np.pi * rng.random()
            drawn.append((index, sx + r * np.cos(theta), sy + r * np.sin(theta)))
    return drawn


def nearest_saddle(x):
    """Return (index, distance) of the tabulated saddle nearest the (x, y) of ``x``."""
    distances = [float(np.hypot(x[0] - sx, x[1] - sy)) for sx, sy in MB_SADDLES]
    index = int(np.argmin(distances))
    return index, distances[index]


def run_all(seed, n):
    """Run B0 from every start; return a record per run."""
    records = []
    for start, x, y in starts(seed, n):
        objective = Objective(NoHessianCalculator(), muller_brown_state(x, y, 0.0))
        search = GeodesicLanczosRFO(CartesianCoordinates(1, project_rigid=False), fmax=FMAX_SURFACE)
        result = search.optimize(objective, np.array([x, y, 0.0]))
        end = result.ts_molecule.coords_array().ravel()
        index, distance = nearest_saddle(end)
        records.append(
            {
                "start": start,
                "converged": bool(result.converged),
                "stop_reason": result.diagnostics["stop_reason"],
                "n_hess_calls": result.n_hess_calls,
                "objective_hess_calls": objective.n_hess_calls,
                "at": index if distance < SADDLE_TOLERANCE else None,
            }
        )
    return records


def assert_no_hessian_and_no_false_convergence(records):
    """The checks both tests share: zero Hessian calls and no convergence off a saddle."""
    assert all(r["n_hess_calls"] == 0 and r["objective_hess_calls"] == 0 for r in records)
    assert [r for r in records if r["converged"] and r["at"] is None] == []


def test_ac1_b0_muller_brown_random_starts():
    """AC1: 40 seeded runs, 20 per saddle, no Hessian, no false convergence, >= 30 at a saddle."""
    records = run_all(20261206, 20)
    assert len(records) == 40
    assert all(r["stop_reason"] in LANCZOS_STOP_REASONS for r in records)
    assert_no_hessian_and_no_false_convergence(records)

    at_saddle = [r for r in records if r["converged"] and r["at"] is not None]
    reached = {r["at"] for r in at_saddle}
    own = sum(1 for r in at_saddle if r["at"] == r["start"])
    both = reached == set(range(len(MB_SADDLES)))
    print(f"AC1 to_saddle={len(at_saddle)}/40 own={own}/40 elsewhere=0 hess=0 both={both}")
    assert len(at_saddle) >= 30
    assert both


def test_ac1_calibration_200_per_saddle():
    """AC1 calibration: 200 starts per saddle (seed 1) reach a saddle in at least 75 % of runs."""
    records = run_all(1, 200)
    assert len(records) == 400
    assert all(r["n_hess_calls"] == 0 and r["objective_hess_calls"] == 0 for r in records)
    assert [r for r in records if r["converged"] and r["at"] is None] == []

    at_saddle = [r for r in records if r["converged"] and r["at"] is not None]
    counts = [sum(1 for r in at_saddle if r["start"] == s) for s in range(len(MB_SADDLES))]
    rate = len(at_saddle) / 400
    print(f"AC1cal saddle1={counts[0]}/200 saddle2={counts[1]}/200 rate={rate:.4f}")
    assert rate >= 0.75
