"""The mass-aware step cutoff at which a bracketed scan stops contracting (mission 5.3).

The cutoff is ``k / (m_a + m_b)`` over the active coordinates, optionally tightened by the curvature
along the scan, then clipped to a fixed range.
"""

import math
from collections.abc import Sequence
from typing import Final

from rdkit import Chem

from eta_tsopt.types import InternalPrimitive

CUTOFF_K_ANG_DA: Final = 2.4
"""Mass constant, Å·Da: 0.10 Å × 24.000 Da (TJ Q1, C-C = 0.10; isotopic masses, red-team F1)."""

K_INIT_ANG_DA: Final = 5.8
"""First scan step constant, Å·Da: C–Cl OA keeps 0.10 Å (TJ Q1 A, TQ1 A; ADR-0072)."""

CUTOFF_MIN_ANG: Final = 0.008
"""Smallest step cutoff, Å (mission 5.3)."""

CUTOFF_MAX_ANG: Final = 0.12
"""Largest step cutoff, Å (mission 5.3)."""

CURVATURE_COEFF: Final = 0.04
"""Coefficient of the curvature term ``0.04 / sqrt(|k_eff|)`` (mission 5.3)."""

MASSES_SOURCE_RDKIT: Final = "rdkit-most-common-isotope"
"""``diagnostics["masses_source"]`` for the :func:`default_masses` lookup."""

MASSES_SOURCE_ARGUMENT: Final = "argument"
"""``diagnostics["masses_source"]`` for masses the caller passed."""


def compute_step_cutoff(mass_sums: Sequence[float], k_eff: float | None = None) -> float:
    """Return the step size at which a bracketed scan stops contracting.

    The unit is Å, or radians for an angle or dihedral under TJ's provisional rule
    (1 rad ≙ 1 Å, Q2), to be tuned in v0.9.x.

    Args:
        mass_sums: One two-atom mass sum in Da per active coordinate (see :func:`mass_atoms`).
        k_eff: Effective curvature along the scan. ``None`` or 0 adds no curvature term; the
            sign is ignored.

    Returns:
        The smallest of the mass terms and the curvature term, clipped to
        ``[CUTOFF_MIN_ANG, CUTOFF_MAX_ANG]``.

    Raises:
        ValueError: If ``mass_sums`` is empty, a sum is not finite and positive, or ``k_eff`` is
            not finite.
    """
    if not mass_sums:
        raise ValueError("mass_sums is empty")
    if not all(math.isfinite(m) and m > 0.0 for m in mass_sums):
        raise ValueError(f"mass sums must be finite and positive, got {list(mass_sums)}")
    if k_eff is not None and not math.isfinite(k_eff):
        raise ValueError(f"k_eff must be finite, got {k_eff}")
    cutoff = min(CUTOFF_K_ANG_DA / m for m in mass_sums)
    if k_eff is not None and k_eff != 0.0:
        cutoff = min(cutoff, CURVATURE_COEFF / math.sqrt(abs(k_eff)))
    return float(min(max(cutoff, CUTOFF_MIN_ANG), CUTOFF_MAX_ANG))


def initial_step_mass(mass_sums: Sequence[float], unit: Sequence[float]) -> float | None:
    """Return the direction-weighted pair mass ``m_w = sum_i u_i^2 * mass_sums[i]`` in Da.

    The first scan step is ``K_INIT_ANG_DA / m_w`` (ADR-0072). ``unit`` is the scan direction
    over the same coordinates as ``mass_sums``; it is normalised here, so any non-zero scale works.
    The caller decides which coordinates count (only bonds, for the rule).

    Args:
        mass_sums: One two-atom mass sum in Da per active coordinate (see :func:`mass_atoms`).
        unit: The scan direction, one entry per coordinate.

    Returns:
        ``m_w`` in Da, or ``None`` when the lengths differ or the direction has no length.
    """
    if len(mass_sums) != len(unit):
        return None
    norm_sq = math.fsum(u * u for u in unit)
    if not (math.isfinite(norm_sq) and norm_sq > 0.0):
        return None
    return math.fsum(u * u * m for u, m in zip(unit, mass_sums, strict=True)) / norm_sq


def mass_atoms(primitive: InternalPrimitive) -> tuple[int, int]:
    """Return the two atoms whose masses set the cutoff of one coordinate.

    The architect's provisional choice (TJ Q2: "an inverse of the weight of the two atoms"): the
    end atoms carry an angle's or dihedral's motion. A bond gives both of its atoms.

    Args:
        primitive: A bond, angle or dihedral.

    Returns:
        The first and last atom indices of the primitive.

    Raises:
        ValueError: For a ``linear_bend``.
    """
    if primitive.kind == "linear_bend":
        raise ValueError("a linear_bend has no step cutoff")
    return primitive.atoms[0], primitive.atoms[-1]


def default_masses(symbols: Sequence[str]) -> tuple[float, ...]:
    """Return the most-common-isotope mass in Da of each element symbol.

    The RDKit lookup ``IRCVerifier`` makes (ADR-0009).

    Args:
        symbols: Element symbols, one per atom.
    """
    table = Chem.GetPeriodicTable()
    return tuple(float(table.GetMostCommonIsotopeMass(symbol)) for symbol in symbols)
