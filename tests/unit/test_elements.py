"""Periodic-table constants."""

from eta_tsopt.elements import ATOMIC_NUMBERS, ELEMENT_SYMBOLS


def test_elements() -> None:
    """All 118 elements are numbered from hydrogen to oganesson."""
    assert len(ELEMENT_SYMBOLS) == 118
    assert ATOMIC_NUMBERS["H"] == 1
    assert ATOMIC_NUMBERS["Og"] == 118
