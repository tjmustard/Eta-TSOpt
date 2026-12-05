"""US-002 and US-003: the record types, the bracket and the trajectory round trip."""

import dataclasses
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from eta_tsopt import InternalPrimitive, Molecule
from eta_tsopt.scan import ScanRecord, ScanResult, read_trajectory
from eta_tsopt.scan.records import bracket_of

SYMBOLS = ("C", "C", "H")
COORDS = np.array([0.0, 0.0, 0.0, 1.5, 0.0, 0.0, 1.5 + 0.1 + 0.2, 1.0 / 3.0, -2e-17])
ACTIVE = (
    InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0),
    InternalPrimitive(kind="angle", atoms=(0, 1, 2), weight=1.0),
    InternalPrimitive(kind="dihedral", atoms=(0, 1, 2, 3), weight=1.0),
)


def make_record(**changes: Any) -> ScanRecord:
    """Return a valid record with ``changes`` applied."""
    fields: dict[str, Any] = {
        "step_idx": 0,
        "displacement": 0.0,
        "step_size": 0.2,
        "energy_eh": -1.0 / 3.0,
        "direction": 1,
        "phase": "pre_relax",
        "active_values": (1.5,),
        "outcome": "start",
        "relax_converged": True,
        "coords": COORDS,
    }
    return ScanRecord(**(fields | changes))


def make_records() -> tuple[ScanRecord, ...]:
    """Return four records covering a wall, a reversal and three active values."""
    return (
        make_record(),
        make_record(
            step_idx=1,
            displacement=0.1 + 0.2,
            phase="valley_climb",
            outcome="uphill",
            active_values=(1.5 + 0.1 + 0.2, 2.0 / 3.0, -0.1 * 3),
            coords=COORDS + 0.1,
        ),
        make_record(
            step_idx=2,
            displacement=0.7,
            energy_eh=math.nan,
            phase="valley_climb",
            outcome="wall",
            relax_converged=False,
            coords=COORDS / 7.0,
        ),
        make_record(
            step_idx=3,
            displacement=-0.1 * 3,
            step_size=0.1,
            direction=-1,
            phase="peak_bracket",
            outcome="downhill",
        ),
    )


def make_result(**changes: Any) -> ScanResult:
    """Return a hand-built result on three atoms with ``changes`` applied."""
    records = make_records()
    fields: dict[str, Any] = {
        "converged": True,
        "stop_reason": "converged",
        "best_coords": COORDS,
        "best_molecule": Molecule(
            symbols=list(SYMBOLS),
            coordinates=COORDS.reshape(3, 3).tolist(),
            charge=0,
            spin_multiplicity=2,
        ),
        "best_energy_eh": -1.0 / 3.0,
        "best_displacement": 0.0,
        "best_index": 0,
        "bracket": (-0.1 * 3, 0.1 + 0.2),
        "step_cutoff": 0.1,
        "final_step": 0.1,
        "direction": (1.0 / math.sqrt(2.0), -1.0 / math.sqrt(2.0), 0.0),
        "active_primitives": ACTIVE,
        "q0_active_values": (1.5, 2.0 / 3.0, 0.1 + 0.2),
        "symbols": SYMBOLS,
        "records": records,
        "n_grad_calls": 4,
        "n_hess_calls": 0,
        "wall_time_sec": 0.5,
        "diagnostics": {"scanner": "A2"},
    }
    return ScanResult(**(fields | changes))


def test_coordinates_are_read_only_copies() -> None:
    """Stored arrays are copies that refuse writes."""
    source = COORDS.copy()
    record = make_record(coords=source)
    result = make_result(best_coords=source)
    source[0] = 9.0
    for array in (record.coords, result.best_coords):
        assert array[0] == 0.0
        with pytest.raises(ValueError):
            array[0] = 1.0


@pytest.mark.parametrize(
    "changes", [{"phase": "climb"}, {"outcome": "flat"}, {"direction": 0}, {"direction": 2}]
)
def test_record_rejects_unknown_values(changes: dict[str, Any]) -> None:
    """A phase, outcome or direction outside its set is refused."""
    with pytest.raises(ValueError):
        make_record(**changes)


def test_result_rejects_unknown_stop_reason() -> None:
    """A stop reason outside the set is refused."""
    with pytest.raises(ValueError):
        make_result(stop_reason="max_steps")


@pytest.mark.parametrize(
    ("best", "expected"), [(0.3, (0.2, 0.35)), (0.4, (0.35, None)), (0.0, (None, 0.2))]
)
def test_bracket_of(best: float, expected: tuple[float | None, float | None]) -> None:
    """The bracket is the nearest displacement on each side."""
    records = [make_record(displacement=d) for d in (0.0, 0.2, 0.4, 0.3, 0.35)]
    assert bracket_of(records, best) == expected


def test_trajectory_round_trip(tmp_path: Path) -> None:
    """Every record field and run field reads back exactly."""
    result = make_result()
    path = tmp_path / "scan.xyz"
    result.write_trajectory(path)
    run, records = read_trajectory(path)

    comment = path.read_text(encoding="utf-8").splitlines()[1]
    written = dict(token.split("=", 1) for token in comment.split(" ")[:5])
    assert run == written
    assert run == {
        "scanner": "A2",
        "direction": ",".join(repr(v) for v in result.direction),
        "active": "bond:0-1;angle:0-1-2;dihedral:0-1-2-3",
        "q0_active": ",".join(repr(v) for v in result.q0_active_values),
        "step_cutoff": "0.1",
    }

    assert len(records) == len(result.records) == 4
    for read, original in zip(records, result.records, strict=True):
        for field in dataclasses.fields(ScanRecord):
            got, want = getattr(read, field.name), getattr(original, field.name)
            if field.name == "coords":
                assert np.array_equal(got, want)
            elif field.name == "energy_eh" and math.isnan(want):
                assert math.isnan(got)
            else:
                assert got == want, field.name
                assert type(got) is type(want), field.name


def test_trajectory_is_overwritten(tmp_path: Path) -> None:
    """A second write replaces the first."""
    path = tmp_path / "scan.xyz"
    make_result().write_trajectory(path)
    make_result(records=make_records()[:2], diagnostics={}).write_trajectory(path)
    run, records = read_trajectory(path)
    assert run["scanner"] == ""
    assert [r.step_idx for r in records] == [0, 1]


def test_trajectory_missing_directory(tmp_path: Path) -> None:
    """The write's OSError propagates."""
    with pytest.raises(OSError):
        make_result().write_trajectory(tmp_path / "missing" / "scan.xyz")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("3\n", "4\n"),
        ("3\n", "x\n"),
        ("phase=pre_relax", "phase=climb"),
        ("relax_converged=True", "relax_converged=yes"),
        ("step_idx=0 ", ""),
        ("C 0.0 0.0 0.0", "C 0.0 0.0"),
    ],
)
def test_malformed_frame(tmp_path: Path, old: str, new: str) -> None:
    """A damaged frame raises ValueError."""
    path = tmp_path / "scan.xyz"
    make_result().write_trajectory(path)
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ValueError):
        read_trajectory(path)
