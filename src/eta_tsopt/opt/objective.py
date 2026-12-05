"""The optimizer-owned view of a calculator: unit conversion, validation and call counting."""

from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np
from numpy.typing import ArrayLike, NDArray

from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.errors import CalculatorError, CalculatorRunError
from eta_tsopt.types import Molecule
from eta_tsopt.units import forces_bohr_to_gradient_ang, hessian_bohr2_to_ang2


class _EngineShaped(Protocol):
    """An Eta-RxnCat-style engine: the same call, any result with eta's field names."""

    def evaluate(self, state: Any, *, forces: bool = ..., hessian: bool = ...) -> Any:
        """Evaluate ``state``."""
        ...


@dataclass(frozen=True)
class ObjectiveValue:
    """One evaluation in optimizer units.

    Attributes:
        energy_eh: Energy in Hartree.
        gradient_eh_per_ang: Gradient in Hartree/Angstrom, shape ``(3N,)``.
        hessian_eh_per_ang2: Hessian in Hartree/Angstrom^2, shape ``(3N, 3N)``, or ``None``.
    """

    energy_eh: float
    gradient_eh_per_ang: NDArray[np.float64]
    hessian_eh_per_ang2: NDArray[np.float64] | None


def _checked(value: object, shape: tuple[int, ...], name: str) -> NDArray[np.float64]:
    """Return a calculator's output as a finite float64 array of ``shape``."""
    if value is None:
        raise CalculatorRunError(f"calculator returned no {name}")
    try:
        array = np.array(value, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise CalculatorRunError(f"calculator returned a non-numeric {name}") from exc
    if array.shape != shape:
        raise CalculatorRunError(f"{name} has shape {array.shape}, expected {shape}")
    if not np.isfinite(array).all():
        raise CalculatorRunError(f"calculator returned a non-finite {name}")
    return array


class Objective:
    """A calculator bound to one molecule, seen as a function of the flat coordinates.

    Not thread-safe: the counters are updated without a lock. Give each worker its own.
    """

    def __init__(self, calculator: CalculatorProtocol | _EngineShaped, template: Molecule) -> None:
        """Bind a calculator to a molecule.

        Args:
            calculator: Any object with ``evaluate(state, *, forces, hessian)`` whose result has
                ``energy_hartree``, ``forces_hartree_per_bohr`` and
                ``hessian_hartree_per_bohr2`` (lists or arrays).
            template: Supplies everything but the coordinates; never modified.
        """
        self._calculator = calculator
        self._template = template
        self._n_grad_calls = 0
        self._n_hess_calls = 0
        self._n_fd_gradient_runs = 0
        self._last_hessian_method: str | None = None

    @property
    def template(self) -> Molecule:
        """The bound template (immutable)."""
        return self._template

    @property
    def calculator(self) -> object:
        """The bound calculator."""
        return self._calculator

    @property
    def n_grad_calls(self) -> int:
        """Calls made with ``hessian=False``, including calls that raised."""
        return self._n_grad_calls

    @property
    def n_hess_calls(self) -> int:
        """Calls made with ``hessian=True``, including calls that raised."""
        return self._n_hess_calls

    @property
    def n_fd_gradient_runs(self) -> int:
        """Gradient evaluations the calculator reports having spent on finite differences."""
        return self._n_fd_gradient_runs

    @property
    def last_hessian_method(self) -> str | None:
        """``hessian_method`` of the latest Hessian, or ``None`` if unknown."""
        return self._last_hessian_method

    def at(self, x_ang: ArrayLike, hessian: bool = False) -> ObjectiveValue:
        """Evaluate at the given coordinates.

        Args:
            x_ang: Coordinates in Angstrom, shape ``(3N,)``; never modified.
            hessian: Whether to ask for the Hessian too.

        Returns:
            Energy, gradient and optional Hessian in Hartree and Angstrom.

        Raises:
            CalculatorError: If the calculator raised one; propagated unchanged.
            CalculatorRunError: If the calculator raised anything else, or returned a value that
                is missing, wrongly shaped or non-finite.
            ValueError: If ``x_ang`` is not a valid geometry for the template.
        """
        state = self._template.with_coordinates(x_ang)
        if hessian:
            self._n_hess_calls += 1
        else:
            self._n_grad_calls += 1
        try:
            result = self._calculator.evaluate(state, forces=True, hessian=hessian)
        except CalculatorError:
            raise
        except Exception as exc:
            raise CalculatorRunError(f"calculator failed: {type(exc).__name__}: {exc}") from exc
        self._n_fd_gradient_runs += getattr(result, "fd_gradient_runs", 0)

        n_atoms = state.n_atoms
        energy = _checked(getattr(result, "energy_hartree", None), (), "energy")
        forces = _checked(getattr(result, "forces_hartree_per_bohr", None), (n_atoms, 3), "forces")
        matrix = None
        if hessian:
            matrix = hessian_bohr2_to_ang2(
                _checked(
                    getattr(result, "hessian_hartree_per_bohr2", None),
                    (3 * n_atoms, 3 * n_atoms),
                    "Hessian",
                )
            )
            self._last_hessian_method = getattr(result, "hessian_method", None)
        return ObjectiveValue(
            energy_eh=float(energy),
            gradient_eh_per_ang=forces_bohr_to_gradient_ang(forces).ravel(),
            hessian_eh_per_ang2=matrix,
        )
