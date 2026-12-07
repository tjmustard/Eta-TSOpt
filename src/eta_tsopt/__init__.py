"""Eta-TSOpt: transition-state search, a sister library of Eta-RxnCat."""

from eta_tsopt.errors import (
    CalculatorError,
    CalculatorRunError,
    CalculatorUnavailableError,
    CoordinateError,
    CoordinateRankError,
    TSOptError,
)
from eta_tsopt.types import EvalResult, InternalPrimitive, Molecule, TSResult

__version__ = "0.5.0"

__all__ = [
    "CalculatorError",
    "CalculatorRunError",
    "CalculatorUnavailableError",
    "CoordinateError",
    "CoordinateRankError",
    "EvalResult",
    "InternalPrimitive",
    "Molecule",
    "TSOptError",
    "TSResult",
    "__version__",
]
