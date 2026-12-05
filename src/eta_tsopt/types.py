"""Core data contracts: molecules, internal primitives, evaluation and search results.

from Eta-RxnCat src/eta_rxncat/core/models.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: MolecularState renamed Molecule; numpy accessors added

``Molecule`` (with ``CoreModel``, ``_duplicates`` and the scalar type aliases) is the ported part;
``InternalPrimitive``, ``EvalResult`` and ``TSResult`` are TS's own.
"""  # noqa: E501

from collections.abc import Iterable
from typing import Annotated, Any, Literal, Self

import numpy as np
from numpy.typing import ArrayLike, NDArray
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StrictInt,
    field_validator,
    model_validator,
)

from eta_tsopt.elements import ATOMIC_NUMBERS

ScalarValue = str | int | float | bool
"""Value type allowed in free-form metadata maps."""

PositiveInt = Annotated[StrictInt, Field(ge=1)]
NonNegativeInt = Annotated[StrictInt, Field(ge=0)]


class CoreModel(BaseModel):
    """Base for every core contract: unknown keys rejected, instances immutable."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _duplicates(values: Iterable[int]) -> list[int]:
    """Return the values that occur more than once, sorted."""
    seen: set[int] = set()
    dupes: set[int] = set()
    for value in values:
        if value in seen:
            dupes.add(value)
        seen.add(value)
    return sorted(dupes)


class Molecule(CoreModel):
    """One molecular structure with explicit, never-defaulted charge and spin multiplicity.

    Attributes:
        symbols: Canonical element symbols (Z 1-118), one per atom.
        coordinates: Cartesian coordinates in Angstrom, one finite ``[x, y, z]`` row per atom.
        charge: Total formal charge.
        spin_multiplicity: ``2S + 1``.
        active_atom_indices: Unique 0-based indices of the reacting atoms.
        metadata: Free-form scalar annotations.
    """

    symbols: list[str] = Field(min_length=1)
    coordinates: list[list[FiniteFloat]]
    charge: StrictInt
    spin_multiplicity: PositiveInt
    active_atom_indices: list[StrictInt] = Field(default_factory=list)
    metadata: dict[str, ScalarValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_state(self) -> Self:
        unknown = [s for s in self.symbols if s not in ATOMIC_NUMBERS]
        if unknown:
            raise ValueError(f"unknown or non-canonical element symbol(s): {unknown}")
        n_atoms = len(self.symbols)
        if len(self.coordinates) != n_atoms:
            raise ValueError(f"{n_atoms} symbols but {len(self.coordinates)} coordinate rows")
        for row_index, row in enumerate(self.coordinates):
            if len(row) != 3:
                raise ValueError(f"coordinate row {row_index} has {len(row)} values, expected 3")
        out_of_range = [i for i in self.active_atom_indices if not 0 <= i < n_atoms]
        if out_of_range:
            raise ValueError(f"active_atom_indices {out_of_range} out of range for {n_atoms} atoms")
        dupes = _duplicates(self.active_atom_indices)
        if dupes:
            raise ValueError(f"duplicate active_atom_indices: {dupes}")
        self._check_electrons()
        return self

    def _check_electrons(self) -> None:
        """Check that charge and multiplicity are possible for this electron count."""
        n_electrons = sum(ATOMIC_NUMBERS[s] for s in self.symbols) - self.charge
        unpaired = self.spin_multiplicity - 1
        if n_electrons < 0:
            raise ValueError(f"charge {self.charge} leaves {n_electrons} electrons")
        if unpaired > n_electrons or (n_electrons - unpaired) % 2 != 0:
            raise ValueError(
                f"spin_multiplicity {self.spin_multiplicity} is impossible with "
                f"{n_electrons} electrons (charge {self.charge})"
            )

    @property
    def n_atoms(self) -> int:
        """Number of atoms."""
        return len(self.symbols)

    def coords_array(self) -> NDArray[np.float64]:
        """Return the coordinates in Angstrom as a new ``(N, 3)`` array."""
        return np.array(self.coordinates, dtype=np.float64)

    def with_coordinates(self, x: ArrayLike) -> "Molecule":
        """Return a new validated molecule at other coordinates.

        Args:
            x: Coordinates in Angstrom, shape ``(N, 3)`` or ``(3N,)``.

        Returns:
            A molecule equal to this one in every other field. Neither this model nor ``x`` is
            modified.

        Raises:
            ValueError: If ``x`` has another shape or holds a non-finite value.
        """
        array = np.array(x, dtype=np.float64)
        n_atoms = self.n_atoms
        if array.shape not in ((n_atoms, 3), (3 * n_atoms,)):
            raise ValueError(
                f"coordinates must have shape ({n_atoms}, 3) or ({3 * n_atoms},), got {array.shape}"
            )
        data = self.model_dump()
        data["coordinates"] = array.reshape(n_atoms, 3).tolist()
        return Molecule.model_validate(data)


_PRIMITIVE_SIZES: dict[str, int] = {"bond": 2, "angle": 3, "dihedral": 4, "linear_bend": 3}


class InternalPrimitive(CoreModel):
    """One primitive internal coordinate.

    Attributes:
        kind: ``bond``, ``angle``, ``dihedral`` or ``linear_bend``.
        atoms: Distinct 0-based atom indices (2, 3, 4 or 3 of them, by kind).
        weight: Finite positive weight of the coordinate.
        axis: 0 or 1 for a ``linear_bend``, ``None`` for every other kind.
    """

    kind: Literal["bond", "angle", "dihedral", "linear_bend"]
    atoms: tuple[int, ...]
    weight: float = Field(gt=0, allow_inf_nan=False)
    axis: int | None = None

    @model_validator(mode="after")
    def _check_primitive(self) -> Self:
        size = _PRIMITIVE_SIZES[self.kind]
        if len(self.atoms) != size:
            raise ValueError(f"a {self.kind} takes {size} atoms, got {len(self.atoms)}")
        if any(i < 0 for i in self.atoms):
            raise ValueError(f"negative atom index in {self.atoms}")
        if _duplicates(self.atoms):
            raise ValueError(f"atoms must be distinct, got {self.atoms}")
        if self.kind == "linear_bend":
            if self.axis not in (0, 1):
                raise ValueError(f"a linear_bend needs axis 0 or 1, got {self.axis}")
        elif self.axis is not None:
            raise ValueError(f"a {self.kind} takes no axis, got {self.axis}")
        return self


class EvalResult(CoreModel):
    """Result of one calculator evaluation, in eta's field names and units.

    Array inputs are copied to float64 and stored read-only.

    Attributes:
        energy_hartree: Energy in Hartree.
        forces_hartree_per_bohr: Forces, shape ``(N, 3)``, or ``None``.
        hessian_hartree_per_bohr2: Symmetric Hessian, shape ``(3N, 3N)`` indexed
            ``3 * atom + axis``, or ``None``.
        hessian_method: How the Hessian was obtained; set exactly when the Hessian is.
        hessian_max_asymmetry: Largest asymmetry before symmetrisation; set exactly when the
            Hessian is.
        fd_gradient_runs: Gradient evaluations spent inside a finite-difference Hessian.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)

    energy_hartree: FiniteFloat
    forces_hartree_per_bohr: NDArray[np.float64] | None = None
    hessian_hartree_per_bohr2: NDArray[np.float64] | None = None
    hessian_method: Literal["analytic", "finite_difference"] | None = None
    hessian_max_asymmetry: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    fd_gradient_runs: int = Field(default=0, ge=0)

    @field_validator("forces_hartree_per_bohr", "hessian_hartree_per_bohr2", mode="before")
    @classmethod
    def _freeze_array(cls, value: object) -> NDArray[np.float64] | None:
        if value is None:
            return None
        try:
            array = np.array(value, dtype=np.float64)
        except TypeError as error:
            raise ValueError(f"not a numeric array: {error}") from error
        if not np.isfinite(array).all():
            raise ValueError("array holds non-finite values")
        array.flags.writeable = False
        return array

    @model_validator(mode="after")
    def _check_arrays(self) -> Self:
        forces = self.forces_hartree_per_bohr
        hessian = self.hessian_hartree_per_bohr2
        if forces is not None and (forces.ndim != 2 or forces.shape[1] != 3 or not len(forces)):
            raise ValueError(f"forces must have shape (N, 3) with N >= 1, got {forces.shape}")
        if hessian is not None:
            if (
                hessian.ndim != 2
                or hessian.shape[0] != hessian.shape[1]
                or hessian.shape[0] % 3
                or not len(hessian)
            ):
                raise ValueError(f"hessian must have shape (3N, 3N), got {hessian.shape}")
            if forces is not None and hessian.shape[0] != forces.size:
                raise ValueError(
                    f"hessian {hessian.shape} does not match forces for {len(forces)} atoms"
                )
            if not np.array_equal(hessian, hessian.T):
                raise ValueError("hessian is not exactly symmetric")
            if self.hessian_method is None or self.hessian_max_asymmetry is None:
                raise ValueError("a hessian needs hessian_method and hessian_max_asymmetry")
        elif self.hessian_method is not None or self.hessian_max_asymmetry is not None:
            raise ValueError("hessian_method and hessian_max_asymmetry need a hessian")
        return self


class TSResult(BaseModel):
    """Outcome of a transition-state search.

    Attributes:
        converged: Whether the optimizer met its convergence criterion.
        method_used: Optimization method.
        tier_used: Routing tier that produced the result.
        ts_molecule: Final structure.
        energy_ha: Final energy in Hartree.
        imaginary_freq_cm1: Imaginary frequency in cm^-1, if computed.
        irc_verified: Whether an IRC check verified the saddle.
        n_grad_calls: Gradient evaluations used.
        n_hess_calls: Hessian evaluations used.
        wall_time_sec: Wall time in seconds.
        diagnostics: Free-form diagnostic values.
    """

    model_config = ConfigDict(extra="forbid")

    converged: bool
    method_used: str
    tier_used: str
    ts_molecule: Molecule
    energy_ha: float
    imaginary_freq_cm1: float | None
    irc_verified: bool
    n_grad_calls: int = Field(ge=0)
    n_hess_calls: int = Field(ge=0)
    wall_time_sec: float = Field(ge=0)
    diagnostics: dict[str, Any]
