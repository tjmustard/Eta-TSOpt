"""Scan records, the scan result and the multi-frame XYZ trajectory (mission 5.6).

A trajectory holds one XYZ frame per record. A frame's comment line is the run fields followed by
the record's own fields, as ``key=value``. The fields are read by position: ``direction`` names both
the run's direction vector and the record's +1 or -1.
"""

import dataclasses
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from eta_tsopt.types import InternalPrimitive, Molecule

Vector = NDArray[np.float64]

SCAN_STOP_REASONS: Final = (
    "converged",
    "no_barrier_found",
    "displacement_limit",
    "bystander_bond_cleaved",
    "relaxation_failed",
    "max_points",
    "calculator_error",
    "coordinate_error",
)
"""Every value ``ScanResult.stop_reason`` can take."""

SCAN_PHASES: Final = ("pre_relax", "valley_climb", "peak_bracket")
"""Every value ``ScanRecord.phase`` can take."""

SCAN_OUTCOMES: Final = ("start", "uphill", "downhill", "wall", "stopped")
"""Every value ``ScanRecord.outcome`` can take."""

_DIRECTIONS: Final = (1, -1)
_RUN_KEYS: Final = ("scanner", "direction", "active", "q0_active", "step_cutoff")


def _read_only(coords: Vector) -> Vector:
    array = np.array(coords, dtype=np.float64)
    array.flags.writeable = False
    return array


@dataclass(frozen=True)
class ScanRecord:
    """One point of a scan.

    Attributes:
        step_idx: Position of the point in the scan.
        displacement: Distance along the scan direction from the start.
        step_size: Step that led to the point.
        energy_eh: Relaxed energy in Hartree; ``nan`` for a wall.
        direction: +1 or -1.
        phase: One of ``SCAN_PHASES``.
        active_values: Values of the active coordinates, Å or rad.
        outcome: One of ``SCAN_OUTCOMES``.
        relax_converged: Whether the relaxation converged.
        coords: Coordinates in Å, shape ``(3N,)``, stored as a read-only copy.
    """

    step_idx: int
    displacement: float
    step_size: float
    energy_eh: float
    direction: int
    phase: str
    active_values: tuple[float, ...]
    outcome: str
    relax_converged: bool
    coords: Vector

    def __post_init__(self) -> None:
        """Check the enumerated fields and freeze the coordinates."""
        if self.phase not in SCAN_PHASES:
            raise ValueError(f"phase must be one of {SCAN_PHASES}, got {self.phase!r}")
        if self.outcome not in SCAN_OUTCOMES:
            raise ValueError(f"outcome must be one of {SCAN_OUTCOMES}, got {self.outcome!r}")
        if self.direction not in _DIRECTIONS:
            raise ValueError(f"direction must be +1 or -1, got {self.direction}")
        object.__setattr__(self, "coords", _read_only(self.coords))


_RECORD_KEYS: Final = tuple(f.name for f in dataclasses.fields(ScanRecord) if f.name != "coords")


@dataclass(frozen=True)
class ScanResult:
    """Outcome of a scan.

    Attributes:
        converged: Whether the scan bracketed a barrier to within ``step_cutoff``.
        stop_reason: One of ``SCAN_STOP_REASONS``.
        best_coords: Coordinates of the best point in Å, shape ``(3N,)``, read-only.
        best_molecule: The template at ``best_coords``.
        best_energy_eh: Energy of the best point in Hartree.
        best_displacement: Displacement of the best point.
        best_index: Index of the best point in ``records``.
        bracket: Nearest record displacements below and above ``best_displacement``.
        step_cutoff: Step size at which contraction stops.
        final_step: Step size when the scan ended.
        direction: The scan direction over the active coordinates.
        active_primitives: The coordinates scanned.
        q0_active_values: Their values at the start.
        symbols: Element symbols, one per atom.
        records: Every point, in order.
        n_grad_calls: Gradient evaluations spent by the scan.
        n_hess_calls: Hessian evaluations spent by the scan.
        wall_time_sec: Wall time in seconds.
        diagnostics: Stop reason, settings and counts.
    """

    converged: bool
    stop_reason: str
    best_coords: Vector
    best_molecule: Molecule
    best_energy_eh: float
    best_displacement: float
    best_index: int
    bracket: tuple[float | None, float | None]
    step_cutoff: float
    final_step: float
    direction: tuple[float, ...]
    active_primitives: tuple[InternalPrimitive, ...]
    q0_active_values: tuple[float, ...]
    symbols: tuple[str, ...]
    records: tuple[ScanRecord, ...]
    n_grad_calls: int
    n_hess_calls: int
    wall_time_sec: float
    diagnostics: dict[str, Any]

    def __post_init__(self) -> None:
        """Check the stop reason and freeze the best coordinates."""
        if self.stop_reason not in SCAN_STOP_REASONS:
            raise ValueError(
                f"stop_reason must be one of {SCAN_STOP_REASONS}, got {self.stop_reason!r}"
            )
        object.__setattr__(self, "best_coords", _read_only(self.best_coords))

    def write_trajectory(self, path: str | os.PathLike[str]) -> None:
        """Write one XYZ frame per record, in order, replacing any existing file.

        Args:
            path: The file to write.

        Raises:
            OSError: If the file cannot be written.
        """
        active = ";".join(
            f"{p.kind}:{'-'.join(str(i) for i in p.atoms)}" for p in self.active_primitives
        )
        run_values = (
            str(self.diagnostics.get("scanner", "")),
            _format_floats(self.direction),
            active,
            _format_floats(self.q0_active_values),
            repr(float(self.step_cutoff)),
        )
        run_fields = [f"{key}={value}" for key, value in zip(_RUN_KEYS, run_values, strict=True)]
        lines: list[str] = []
        for record in self.records:
            lines.append(str(len(self.symbols)))
            record_values = (
                str(record.step_idx),
                repr(float(record.displacement)),
                repr(float(record.step_size)),
                repr(float(record.energy_eh)),
                str(record.direction),
                record.phase,
                _format_floats(record.active_values),
                record.outcome,
                "True" if record.relax_converged else "False",
            )
            record_fields = [
                f"{key}={value}" for key, value in zip(_RECORD_KEYS, record_values, strict=True)
            ]
            lines.append(" ".join(run_fields + record_fields))
            rows = record.coords.reshape(len(self.symbols), 3)
            for symbol, row in zip(self.symbols, rows, strict=True):
                lines.append(" ".join([symbol, *(repr(float(v)) for v in row)]))
        Path(path).write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def bracket_of(
    records: Sequence[ScanRecord], best_displacement: float
) -> tuple[float | None, float | None]:
    """Return the record displacements nearest ``best_displacement`` on each side.

    Args:
        records: The points of a scan, in any order.
        best_displacement: The displacement to bracket.

    Returns:
        The largest displacement below it and the smallest above it, ``None`` on a side with none.
    """
    below = (r.displacement for r in records if r.displacement < best_displacement)
    above = (r.displacement for r in records if r.displacement > best_displacement)
    return max(below, default=None), min(above, default=None)


def read_trajectory(
    path: str | os.PathLike[str],
) -> tuple[dict[str, str], tuple[ScanRecord, ...]]:
    """Read a trajectory written by :meth:`ScanResult.write_trajectory`.

    Args:
        path: The file to read.

    Returns:
        The run fields of the first frame, as strings, and one record per frame.

    Raises:
        ValueError: If a frame is malformed.
        OSError: If the file cannot be read.
    """
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    run_fields: dict[str, str] = {}
    records: list[ScanRecord] = []
    start = 0
    while start < len(lines):
        n_atoms = int(lines[start])
        end = start + 2 + n_atoms
        if n_atoms < 1 or end > len(lines):
            raise ValueError(f"truncated or empty frame at line {start + 1}")
        run, record = _parse_comment(lines[start + 1])
        coords: list[float] = []
        for line in lines[start + 2 : end]:
            parts = line.split(" ")
            if len(parts) != 4:
                raise ValueError(f"malformed atom line: {line!r}")
            coords.extend(float(v) for v in parts[1:])
        if record["relax_converged"] not in ("True", "False"):
            raise ValueError(f"relax_converged is not a bool: {record['relax_converged']!r}")
        records.append(
            ScanRecord(
                step_idx=int(record["step_idx"]),
                displacement=float(record["displacement"]),
                step_size=float(record["step_size"]),
                energy_eh=float(record["energy_eh"]),
                direction=int(record["direction"]),
                phase=record["phase"],
                active_values=_parse_floats(record["active_values"]),
                outcome=record["outcome"],
                relax_converged=record["relax_converged"] == "True",
                coords=np.array(coords, dtype=np.float64),
            )
        )
        if not run_fields:
            run_fields = run
        start = end
    return run_fields, tuple(records)


def _format_floats(values: Sequence[float]) -> str:
    return ",".join(repr(float(v)) for v in values)


def _parse_floats(text: str) -> tuple[float, ...]:
    return tuple(float(v) for v in text.split(",")) if text else ()


def _parse_comment(line: str) -> tuple[dict[str, str], dict[str, str]]:
    """Split a comment line into its run fields and its record fields."""
    pairs = [token.partition("=") for token in line.split(" ")]
    expected = _RUN_KEYS + _RECORD_KEYS
    if tuple(key for key, _, _ in pairs) != expected or not all(sep for _, sep, _ in pairs):
        raise ValueError(f"malformed comment line: {line!r}")
    values = [value for _, _, value in pairs]
    n_run = len(_RUN_KEYS)
    return (
        dict(zip(_RUN_KEYS, values[:n_run], strict=True)),
        dict(zip(_RECORD_KEYS, values[n_run:], strict=True)),
    )
