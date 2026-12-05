"""The calculator protocol, with the call shape of Eta-RxnCat's ``Engine.evaluate``."""

from typing import Protocol, runtime_checkable

from eta_tsopt.types import EvalResult, Molecule


@runtime_checkable
class CalculatorProtocol(Protocol):
    """Anything that evaluates the energy and derivatives of a molecule.

    Calculators carry no call counters: counting belongs to ``eta_tsopt.opt.Objective``.
    """

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> EvalResult:
        """Evaluate ``state``.

        Args:
            state: The molecule, coordinates in Angstrom.
            forces: Whether to return forces.
            hessian: Whether to return the Hessian; implies ``forces``.

        Returns:
            The energy and the requested derivatives, in Hartree and Bohr.

        Raises:
            CalculatorError: If the calculator cannot deliver a result.
        """
        ...
