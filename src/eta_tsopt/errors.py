"""Exception hierarchy of eta_tsopt."""


class TSOptError(Exception):
    """Base class of every eta_tsopt error."""


class CalculatorError(TSOptError):
    """A calculator could not deliver a result."""


class BudgetExhaustedError(CalculatorError):
    """A hard search budget refused a calculator call (``max_grad_equiv`` of the router).

    A ``CalculatorError`` so that every optimizer ends cleanly on it with its partial result;
    the router re-labels the stage ``budget_exhausted``.
    """


class CalculatorUnavailableError(CalculatorError):
    """A required binary, package or checkpoint is missing."""


class CalculatorRunError(CalculatorError):
    """A calculator ran and failed, or returned unusable output."""


class CoordinateError(TSOptError):
    """A coordinate system could not be built or applied."""


class CoordinateRankError(CoordinateError):
    """The internal coordinates do not span the expected degrees of freedom.

    Attributes:
        expected: Number of internal degrees of freedom required.
        actual: Rank actually obtained.
    """

    def __init__(self, expected: int, actual: int) -> None:
        """Record the expected and actual ranks.

        Args:
            expected: Number of internal degrees of freedom required.
            actual: Rank actually obtained.
        """
        super().__init__(f"coordinate rank deficient: expected {expected}, got {actual}")
        self.expected = expected
        self.actual = actual
