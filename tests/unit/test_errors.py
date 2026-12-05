"""Exception hierarchy."""

import pytest

from eta_tsopt import errors


@pytest.mark.parametrize(
    ("child", "parent"),
    [
        (errors.TSOptError, Exception),
        (errors.CalculatorError, errors.TSOptError),
        (errors.CalculatorUnavailableError, errors.CalculatorError),
        (errors.CalculatorRunError, errors.CalculatorError),
        (errors.CoordinateError, errors.TSOptError),
        (errors.CoordinateRankError, errors.CoordinateError),
    ],
)
def test_hierarchy(child: type, parent: type) -> None:
    """Each error derives from its documented parent."""
    assert issubclass(child, parent)


def test_rank_error_names_both_ranks() -> None:
    """The rank error stores and reports expected and actual."""
    error = errors.CoordinateRankError(6, 5)
    assert (error.expected, error.actual) == (6, 5)
    assert "6" in str(error)
    assert "5" in str(error)
