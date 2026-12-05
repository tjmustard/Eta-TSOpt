"""US-008 (AC3): eight P-RFO searches on Müller-Brown, each verified down both sides."""

import numpy as np
import pytest

from eta_tsopt.calculators import MullerBrownCalculator
from eta_tsopt.calculators.analytical import MB_MINIMA, MB_SADDLES, muller_brown_state
from eta_tsopt.coords import CartesianCoordinates
from eta_tsopt.opt import (
    FMAX_SURFACE,
    GeodesicMinimizer,
    GeodesicPRFOOptimizer,
    IRCVerifier,
    Objective,
)

OFFSETS = ((0.15, 0.0, 0.0), (-0.15, 0.0, 0.0), (0.0, 0.15, 0.0), (0.0, -0.15, 0.0))

# Indices into MB_MINIMA of the two minima each saddle joins, in MB_SADDLES order.
JOINED = ({0, 2}, {2, 1})


def cartesian():
    """One free particle."""
    return CartesianCoordinates(1, project_rigid=False)


def tabulated_minimum(x):
    """Return the index of the tabulated minimum within 1e-3 of ``x``."""
    distances = [np.linalg.norm(x[:2] - minimum) for minimum in MB_MINIMA]
    index = int(np.argmin(distances))
    assert distances[index] < 1e-3, x
    return index


@pytest.mark.parametrize("offset", OFFSETS)
@pytest.mark.parametrize("saddle", range(len(MB_SADDLES)))
def test_saddle_search_and_verification(saddle, offset):
    """AC3: converge to the start's own saddle in under 15 gradient calls and verify it."""
    point = np.array([*MB_SADDLES[saddle], 0.0])
    objective = Objective(MullerBrownCalculator(), muller_brown_state(*MB_SADDLES[saddle]))
    optimizer = GeodesicPRFOOptimizer(cartesian(), fmax=FMAX_SURFACE)
    result = optimizer.optimize(objective, point + offset)
    x = result.ts_molecule.coords_array().ravel()

    assert result.converged, result.diagnostics
    np.testing.assert_allclose(x[:2], point[:2], rtol=0, atol=1e-3)
    assert result.n_grad_calls < 15

    verifier = IRCVerifier(
        lambda: GeodesicMinimizer(cartesian(), fmax=FMAX_SURFACE),
        mode="eigenvalues",
        rigid_modes="none",
    )
    report = verifier.verify(objective, x)
    assert report.irc_verified, report
    ends = [tabulated_minimum(side.x) for side in (report.forward, report.backward)]
    assert set(ends) == JOINED[saddle]
    print(
        f"saddle {MB_SADDLES[saddle]} offset {offset}: n_grad_calls={result.n_grad_calls} "
        f"n_hess_calls={result.n_hess_calls} error={np.linalg.norm(x[:2] - point[:2]):.1e} "
        f"minima={[MB_MINIMA[i] for i in ends]}"
    )
