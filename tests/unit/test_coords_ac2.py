"""US-010, acceptance criterion AC2: stretch a ring bond of cyclohexene (TJ P3a A)."""

import numpy as np
from test_geodesic_primitives import rdkit_geometry

from eta_tsopt import InternalPrimitive
from eta_tsopt.coords import GeodesicInternals

RING_ANGLES = ((5, 0, 1), (0, 1, 2), (1, 2, 3), (2, 3, 4), (3, 4, 5), (4, 5, 0))


def bond_length(x, i, j):
    """Return a distance in Angstrom."""
    r = x.reshape(-1, 3)
    return float(np.linalg.norm(r[i] - r[j]))


def angle_degrees(x, i, j, k):
    """Return the angle i-j-k, measured geometrically."""
    r = x.reshape(-1, 3)
    u, v = r[i] - r[j], r[k] - r[j]
    return float(np.degrees(np.arccos(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)))))


def test_ac2_cyclohexene_ring_bond():
    """C3-C4 grows by 0.300 A while the six ring angles stay within 0.5 degrees."""
    symbols, x = rdkit_geometry("C1=CCCCC1")
    system = GeodesicInternals(symbols, [InternalPrimitive(kind="bond", atoms=(3, 4), weight=1.0)])
    system.build(x)
    dq = np.zeros(len(system.primitives))
    dq[0] = 0.3
    mask = [0] + [i for i, p in enumerate(system.primitives) if p.kind != "bond"]

    result = system.step_cartesian(x, dq, mask)

    before, after = bond_length(x, 3, 4), bond_length(result.x, 3, 4)
    changes = [angle_degrees(result.x, *a) - angle_degrees(x, *a) for a in RING_ANGLES]
    print(f"\nAC2 r_34: {before:.6f} -> {after:.6f} A (change {after - before:+.6f})")
    for atoms, change in zip(RING_ANGLES, changes, strict=True):
        print(f"AC2 ring angle {atoms}: change {change:+.3e} deg")
    print(f"AC2 converged={result.converged} iterations={result.iterations}")

    assert abs((after - before) - 0.3) <= 0.001
    assert max(abs(change) for change in changes) < 0.5
    assert result.converged
    assert result.iterations <= 25
