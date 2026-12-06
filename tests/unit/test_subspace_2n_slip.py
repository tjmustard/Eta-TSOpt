"""The rotamer-slip guard of the probe (mission release-0.3.0, slice 02-slip-guard)."""

import numpy as np
import pytest
from probe_surfaces import (
    CHAIN_Q_STAR,
    ChainCalculator,
    TiltedChainSurface,
    X,
    bond,
    chain_molecule,
    chain_zmatrix,
    tilted_force_constants,
)

from eta_tsopt import Molecule
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.opt import Objective
from eta_tsopt.probe import FMAX_PROBE, PROBE_STOP_REASONS, Subspace2NProber
from eta_tsopt.probe._slip import slip_atom_sets, slip_rmsd_between

ACTIVE = (bond(0, 1), bond(1, 2))
# Four atoms that are not in one plane, so that a mirror image is not a rotation, and two more.
POINTS = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.5, 0.0, 0.0],
        [0.3, 1.4, 0.0],
        [0.2, 0.5, 1.3],
        [2.1, 1.1, -0.4],
        [-0.9, -0.7, 0.8],
    ]
)
FIT, MEASURED = [0, 1, 2, 3], [4, 5]


def rotation():
    """Return a proper rotation about three axes."""
    matrix = np.eye(3)
    for axis, angle in ((0, 0.7), (1, -1.9), (2, 2.4)):
        i, j = (k for k in range(3) if k != axis)
        step = np.eye(3)
        step[[i, i, j, j], [i, j, i, j]] = (
            np.cos(angle),
            -np.sin(angle),
            np.sin(angle),
            np.cos(angle),
        )
        matrix = matrix @ step
    return matrix


# --- US-005: the RMSD and the atom sets ----------------------------------------------------------


def test_rmsd_ignores_a_rigid_motion():
    """A rotated and translated copy fits exactly."""
    moved = POINTS @ rotation() + np.array([1.0, -2.0, 3.0])
    assert slip_rmsd_between(moved, POINTS, FIT, MEASURED) < 1e-12
    assert slip_rmsd_between(moved.ravel(), POINTS.ravel(), FIT, MEASURED) < 1e-12


def test_rmsd_of_one_moved_spectator():
    """One spectator 0.3 Angstrom away gives 0.3 / sqrt(number of measured atoms)."""
    moved = POINTS.copy()
    moved[4, 0] += 0.3
    assert slip_rmsd_between(moved, POINTS, FIT, MEASURED) == pytest.approx(0.3 / np.sqrt(2.0))
    assert slip_rmsd_between(moved, POINTS, FIT, []) == 0.0


def test_rmsd_does_not_fit_by_reflection():
    """A mirror image stays different."""
    mirrored = POINTS * np.array([1.0, 1.0, -1.0])
    assert slip_rmsd_between(mirrored, POINTS, FIT, MEASURED) > 0.1


def test_atom_sets():
    """Spectators are the other atoms, heavy ones are not H, and a poor fit set uses all atoms."""
    bent = np.array([[0.0, 0, 0], [1.5, 0, 0], [2.0, 1.4, 0], [3.5, 1.4, 0], [4.0, 2.8, 0.5]])
    symbols = ["C", "C", "C", "H", "C"]
    assert slip_atom_sets(symbols, ACTIVE, bent) == ([0, 1, 2], [4], "active_atoms")
    straight = bent.copy()
    straight[2] = (3.0, 0.0, 0.0)
    everything = [0, 1, 2, 3, 4]
    assert slip_atom_sets(symbols, ACTIVE, straight) == (everything, [4], "all_atoms")
    assert slip_atom_sets(symbols, (bond(0, 1),), bent) == (everything, [2, 4], "all_atoms")
    hydrogens = ["C", "C", "C", "H", "H"]
    assert slip_atom_sets(hydrogens, ACTIVE, bent) == ([0, 1, 2], [], "no_heavy_spectators")


def test_collinear_is_rank_one_not_flat():
    """A planar active set keeps its fit; atoms on a line cannot fix a rotation (replan R1)."""
    square = np.array([[0.0, 0, 0], [1.5, 0, 0], [1.5, 1.5, 0], [0.0, 1.5, 0], [0.7, 0.7, 1.5]])
    ring = (bond(0, 1), bond(2, 3))
    assert slip_atom_sets(["C"] * 5, ring, square) == ([0, 1, 2, 3], [4], "active_atoms")
    line = np.array([[0.0, 0, 0], [1.5, 0, 0], [3.0, 0, 0], [3.5, 1.4, 0]])
    assert slip_atom_sets(["C"] * 4, ACTIVE, line) == ([0, 1, 2, 3], [3], "all_atoms")


# --- US-013: AC3 ---------------------------------------------------------------------------------


def tilted_probe(**settings):
    """Probe the tilted chain from the well at phi1234 = -1."""
    q = CHAIN_Q_STAR.copy()
    q[8] = -1.0
    x0 = chain_zmatrix(q)
    objective = Objective(TiltedChainSurface(), chain_molecule(x0))
    return Subspace2NProber(**settings).probe(objective, x0, ACTIVE)


def schur_complement():
    """Return the exact Hessian of the relaxed tilted chain in (r01, r12)."""
    k = tilted_force_constants()
    k[8, 8] = 8.0 * 2e-4 / 0.5**2
    k[1, 8] = k[8, 1] = 0.014 / 0.5
    return k[:2, :2] - k[:2, 2:] @ np.linalg.solve(k[2:, 2:], k[2:, :2])


def pair_rmsd(result, index, round_):
    """Return the pair RMSD of one round, from the tasks."""
    points = {(t.index, t.sign, t.round): t.coords for t in result.tasks}
    fit, heavy, _ = slip_atom_sets(["C"] * 5, ACTIVE, result.x0_coords)
    return slip_rmsd_between(points[index, -1, round_], points[index, 1, round_], fit, heavy)


def test_ac3_a_slipped_pair_is_retried_at_half_delta():
    """AC3: pair 1 slips, one halving clears it and the Hessian is the relaxed one."""
    result = tilted_probe()
    assert result.converged, result.diagnostics
    assert result.rotamer_slip_detected
    assert result.slip_counts == (0, 1)
    assert result.deltas == (0.03, 0.015)
    assert result.diagnostics["slip_alignment"] == "active_atoms"
    assert result.diagnostics["n_rounds"] == 2
    assert pair_rmsd(result, 0, 0) <= 0.25
    assert pair_rmsd(result, 1, 0) > 0.25
    assert max(result.spectator_rmsd[1]) <= 0.25
    assert result.spectator_rmsd[0][0] == pair_rmsd(result, 0, 0)
    assert result.spectator_rmsd[1][0] == pair_rmsd(result, 1, 1)
    keys = [(t.round, t.index, t.sign) for t in result.tasks]
    assert keys == [(0, 0, 1), (0, 0, -1), (0, 1, 1), (0, 1, -1), (1, 1, 1), (1, 1, -1)]
    for task in result.tasks:
        assert task.delta == (0.015 if task.round else 0.03)
        assert task.fmax == (FMAX_PROBE / 2 if task.round else FMAX_PROBE)
    assert np.abs(result.h_active - schur_complement()).max() <= 0.02


def test_unresolved_slip_stops_the_probe():
    """With no retry allowed, the slip ends the probe and every task is kept."""
    result = tilted_probe(max_slip_halvings=0)
    assert not result.converged
    assert result.stop_reason == "rotamer_slip_unresolved"
    assert result.stop_reason in PROBE_STOP_REASONS
    assert result.decision is None and result.h_active is None
    assert len(result.tasks) == 4
    assert result.diagnostics["failed_task"] == (1, None, 0)
    assert result.diagnostics["error"]
    assert result.diagnostics["n_rounds"] == 1
    assert result.rotamer_slip_detected
    assert result.slip_counts == (0, 0)
    assert result.deltas == (0.03, 0.03)
    assert max(result.spectator_rmsd[1]) > 0.25


def test_slip_that_outlasts_every_retry():
    """A threshold nothing passes retries each pair three times, always from ``x0``."""
    result = tilted_probe(slip_rmsd=1e-12)
    assert result.stop_reason == "rotamer_slip_unresolved"
    assert result.slip_counts == (3, 3)
    assert result.deltas == (0.00375, 0.00375)
    assert result.diagnostics["failed_task"] == (0, None, 3)
    assert result.diagnostics["n_rounds"] == 4
    assert len(result.tasks) == 16
    for task in result.tasks:
        assert task.delta == 0.03 / 2**task.round
        assert task.fmax == FMAX_PROBE / 2**task.round


# --- The fallbacks -------------------------------------------------------------------------------


def test_all_hydrogen_system_has_nothing_to_measure():
    """LEPS: no heavy spectator, so the guard always passes."""
    x0 = X(0.90, 0.93)
    result = Subspace2NProber().probe(Objective(LEPSCalculator(), leps_state(x0)), x0, ACTIVE)
    assert result.converged, result.diagnostics
    assert result.diagnostics["slip_alignment"] == "no_heavy_spectators"
    assert result.slip_counts == (0, 0)
    assert result.rotamer_slip_detected is False
    assert result.spectator_rmsd == ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))


class FourAtomChain:
    """The chain surface with its fifth atom held at the ideal position, off the molecule."""

    def evaluate(self, state, *, forces=True, hessian=False):
        """Return the energy and forces of the first four atoms."""
        ideal = chain_zmatrix(CHAIN_Q_STAR)
        x = np.concatenate([state.coords_array().ravel(), ideal[12:]])
        value = ChainCalculator().evaluate(chain_molecule(x))
        value.forces_hartree_per_bohr = value.forces_hartree_per_bohr[:4]
        return value


def test_two_active_atoms_fit_on_all_atoms():
    """One bond cannot fix a rotation."""
    x0 = chain_zmatrix(CHAIN_Q_STAR)[:12]
    molecule = Molecule(
        symbols=["C"] * 4,
        coordinates=x0.reshape(4, 3).tolist(),
        charge=0,
        spin_multiplicity=1,
    )
    result = Subspace2NProber().probe(Objective(FourAtomChain(), molecule), x0, (bond(0, 1),))
    assert result.converged, result.diagnostics
    assert result.diagnostics["slip_alignment"] == "all_atoms"
    assert max(result.spectator_rmsd[0]) <= 0.25
