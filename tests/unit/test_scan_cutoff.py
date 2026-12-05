"""US-001: the step cutoff, its two atoms and the default masses."""

import math

import pytest
from rdkit import Chem

from eta_tsopt import InternalPrimitive
from eta_tsopt.scan import compute_step_cutoff, default_masses, mass_atoms


def test_mass_term_and_clips() -> None:
    """The mass term is k over the sum, the smallest wins, and both clips apply."""
    assert compute_step_cutoff([24.0]) == pytest.approx(0.1, abs=1e-15)
    assert compute_step_cutoff([2.0]) == 0.12
    assert compute_step_cutoff([230.45]) == pytest.approx(2.4 / 230.45, rel=1e-15)
    assert compute_step_cutoff([2.0]) / compute_step_cutoff([230.45]) > 3.0
    assert compute_step_cutoff([24.0, 230.45]) == pytest.approx(2.4 / 230.45, rel=1e-15)
    assert compute_step_cutoff([1e6]) == 0.008


@pytest.mark.parametrize(
    ("k_eff", "expected"), [(100.0, 0.008), (0.25, 0.08), (-0.25, 0.08), (0.0, 0.1)]
)
def test_curvature_term(k_eff: float, expected: float) -> None:
    """The curvature term uses |k_eff|, and 0 adds none."""
    assert compute_step_cutoff([24.0], k_eff=k_eff) == pytest.approx(expected, abs=1e-15)


@pytest.mark.parametrize("mass_sums", [[], [0.0], [-1.0], [math.nan], [math.inf]])
def test_bad_mass_sums(mass_sums: list[float]) -> None:
    """An empty, non-positive or non-finite mass sum is refused."""
    with pytest.raises(ValueError):
        compute_step_cutoff(mass_sums)


def test_bad_curvature() -> None:
    """A non-finite curvature is refused."""
    with pytest.raises(ValueError):
        compute_step_cutoff([24.0], k_eff=math.nan)


@pytest.mark.parametrize(
    ("kind", "atoms", "expected"),
    [
        ("bond", (2, 5), (2, 5)),
        ("angle", (1, 0, 2), (1, 2)),
        ("dihedral", (0, 1, 2, 3), (0, 3)),
    ],
)
def test_mass_atoms(kind: str, atoms: tuple[int, ...], expected: tuple[int, int]) -> None:
    """The first and last atoms of a primitive set its mass sum."""
    primitive = InternalPrimitive.model_validate({"kind": kind, "atoms": atoms, "weight": 1.0})
    assert mass_atoms(primitive) == expected


def test_mass_atoms_rejects_linear_bend() -> None:
    """A linear bend has no cutoff."""
    primitive = InternalPrimitive(kind="linear_bend", atoms=(0, 1, 2), weight=1.0, axis=0)
    with pytest.raises(ValueError):
        mass_atoms(primitive)


def test_default_masses() -> None:
    """The defaults are RDKit's isotopes, so C-C gives 0.1."""
    table = Chem.GetPeriodicTable()
    symbols = ["C", "H", "Pt"]
    masses = default_masses(symbols)
    assert masses == tuple(table.GetMostCommonIsotopeMass(s) for s in symbols)
    assert masses[0] == 12.0
    assert compute_step_cutoff([2 * masses[0]]) == pytest.approx(0.1, abs=1e-15)
