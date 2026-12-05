"""Coordinate systems: one interface, Cartesian and Morse-weighted geodesic internals."""

from eta_tsopt.coords.base import BackTransformResult, CoordinateSystem, check_completeness
from eta_tsopt.coords.cartesian import CartesianCoordinates
from eta_tsopt.coords.geodesic import GeodesicInternals

__all__ = [
    "BackTransformResult",
    "CartesianCoordinates",
    "CoordinateSystem",
    "GeodesicInternals",
    "check_completeness",
]
