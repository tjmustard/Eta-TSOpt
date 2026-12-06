"""Geometry of the rotamer-slip guard: which atoms are fitted, which are measured, and the RMSD.

A relaxed probe is only meaningful if its two relaxed points sit in the same rotamer. The guard
compares them on the heavy spectator atoms after superposing them on the reacting atoms.
"""

from collections.abc import Sequence
from typing import Final

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.types import InternalPrimitive

_COLLINEAR_TOL_ANG: Final = 1e-6
"""Active atoms whose second singular value is below this are collinear, Angstrom."""


def slip_atom_sets(
    symbols: Sequence[str], active: Sequence[InternalPrimitive], x0: ArrayLike
) -> tuple[list[int], list[int], str]:
    """Choose the atoms of the guard at ``x0``.

    The spectators are the atoms of no active primitive. The fit set is the active atoms, or all
    atoms if the active ones cannot fix a rotation (fewer than three, or collinear).

    Args:
        symbols: Element symbols.
        active: The active primitives.
        x0: Probe starting coordinates in Angstrom, shape ``(3M,)``.

    Returns:
        The fit atoms, the heavy spectator atoms and the alignment's name: ``active_atoms``,
        ``all_atoms`` or ``no_heavy_spectators``.
    """
    active_atoms = sorted({atom for primitive in active for atom in primitive.atoms})
    heavy = [i for i, s in enumerate(symbols) if i not in active_atoms and s != "H"]
    fit, alignment = active_atoms, "active_atoms"
    points = np.reshape(np.asarray(x0, dtype=np.float64), (-1, 3))[active_atoms]
    # Collinearity is a second singular value of zero: three points always lie in a plane, so the
    # third one is zero for any three atoms.
    if (
        len(active_atoms) < 3
        or np.linalg.svd(points - points.mean(axis=0), compute_uv=False)[1] < _COLLINEAR_TOL_ANG
    ):
        fit, alignment = list(range(len(symbols))), "all_atoms"
    return fit, heavy, alignment if heavy else "no_heavy_spectators"


def slip_rmsd_between(
    a: ArrayLike, b: ArrayLike, fit: Sequence[int], measured: Sequence[int]
) -> float:
    """Return the RMSD over ``measured`` atoms after superposing ``a`` on ``b`` by ``fit`` atoms.

    The superposition is a proper rotation (determinant +1, so never a reflection) about the fit
    atoms' centroids. The measured atoms are not refitted.

    Args:
        a: Coordinates in Angstrom, shape ``(3M,)`` or ``(M, 3)``.
        b: Reference coordinates, same shape.
        fit: Atoms that fix the superposition.
        measured: Atoms the RMSD is taken over.

    Returns:
        The RMSD in Angstrom; 0.0 if no atom is measured.
    """
    if not len(measured):
        return 0.0
    pa: NDArray[np.float64] = np.reshape(np.asarray(a, dtype=np.float64), (-1, 3))
    pb: NDArray[np.float64] = np.reshape(np.asarray(b, dtype=np.float64), (-1, 3))
    centre_a = pa[list(fit)].mean(axis=0)
    centre_b = pb[list(fit)].mean(axis=0)
    u, _, vt = np.linalg.svd((pa[list(fit)] - centre_a).T @ (pb[list(fit)] - centre_b))
    # Flip the last singular vector if the best orthogonal matrix is a reflection.
    u[:, -1] *= np.sign(np.linalg.det(u @ vt))
    aligned = (pa - centre_a) @ (u @ vt) + centre_b
    difference = aligned[list(measured)] - pb[list(measured)]
    return float(np.sqrt((difference**2).sum(axis=1).mean()))
