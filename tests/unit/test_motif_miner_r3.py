"""Replan R3 of release-0.5.0 (slice 05, item 0): the miner made safe for real Transition1x data.

Covered, all on synthetic data under ``tmp_path`` and with no network: a coordinate failure is a
skip (R3-C), a bad HDF5 reaction is a skip with a list and an error without one (R3-R, R3-Z), the
slope fit uses bounded memory (R3-S), dihedral statistics are taken on the circle (R3-D) and an
all-skipped run exits 1 (R3-E). Slice 03's ``test_motif_miner.py`` is not touched.
"""

import math
import tracemalloc
from collections.abc import Sequence
from pathlib import Path

import h5py
import numpy as np
import pytest
from numpy.typing import NDArray
from scipy.stats import theilslopes  # type: ignore[import-untyped]  # no stubs; none may be added

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import MIN_DE_SPREAD_EH, read_t1x_hdf5
from eta_tsopt.library.miner import MAX_SLOPE_SAMPLES, _statistics, _wrap, main
from eta_tsopt.units import HARTREE_EV

pytestmark = pytest.mark.usefixtures("no_network")

DATA = Path(__file__).resolve().parents[1] / "data"
SEED = 20261207
Coords = NDArray[np.float64]

COMMON = [
    "--dataset-doi", "10.0000/test.dataset",
    "--paper-doi", "10.0000/test.paper",
    "--licence", "MIT",
    "--theory", "test-theory",
    "--ts-kind", "synthetic",
]  # fmt: skip
GROUPS = ["--reactant-group", "reactant_x", "--ts-group", "ts_x", "--product-group", "product_x"]


def read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read a standard XYZ file: count, comment, then ``symbol x y z`` rows."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


SYMBOLS, X_R = read_xyz(DATA / "sn2_cl_ch3cl" / "reactant.xyz")
_, X_P = read_xyz(DATA / "sn2_cl_ch3cl" / "product.xyz")


def ts_image(d: float) -> Coords:
    """Return the SN2 reactant with the two reacting Cl atoms at distance ``d`` from C."""
    x = X_R.copy()
    x[1] = [0.0, 0.0, d]
    x[5] = [0.0, 0.0, -d]
    return x


def write_xyz(path: Path, x: Coords) -> None:
    """Write one XYZ file."""
    rows = [f"{s} {p[0]:.10f} {p[1]:.10f} {p[2]:.10f}" for s, p in zip(SYMBOLS, x, strict=True)]
    path.write_text("\n".join([str(len(SYMBOLS)), "triplet", *rows]) + "\n")


def write_triplet(directory: Path, tid: str, x_r: Coords, x_ts: Coords, x_p: Coords) -> None:
    """Write the three files of one triplet."""
    write_xyz(directory / f"{tid}_R.xyz", x_r)
    write_xyz(directory / f"{tid}_TS.xyz", x_ts)
    write_xyz(directory / f"{tid}_P.xyz", x_p)


def write_reaction(
    f: h5py.File,
    rxn: str,
    d: float,
    *,
    numbers: Sequence[int] | None = None,
    ts_numbers: Sequence[int] | None = None,
    skip_ts_energy: bool = False,
    ts_energy: float = -99.9,
) -> None:
    """Write one ``data/C1H3Cl2/<rxn>`` reaction, with the named defects."""
    base = np.array([ATOMIC_NUMBERS[s] for s in SYMBOLS]) if numbers is None else np.array(numbers)
    group = f.create_group(f"data/C1H3Cl2/{rxn}")
    for name, x, e in (
        ("reactant_x", X_R, -100.0),
        ("ts_x", ts_image(d), ts_energy),
        ("product_x", X_P, -100.02),
    ):
        child = group.create_group(name)
        child["positions"] = x[None, :, :]
        if not (name == "ts_x" and skip_ts_energy):
            child["energy"] = np.array([e * HARTREE_EV])
        child["atomic_numbers"] = (
            np.array(ts_numbers) if name == "ts_x" and ts_numbers is not None else base
        )


# ----------------------------------------------------------------- R3-C


def test_r3_coordinate_error_is_skipped(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A transition state with two coincident atoms is a ``coordinates:`` skip, exit 0."""
    directory = tmp_path / "xyz"
    directory.mkdir()
    write_triplet(directory, "rxn00", X_R, ts_image(2.4), X_P)
    bad = ts_image(2.4)
    bad[5] = bad[1]
    write_triplet(directory, "rxn01", X_R, bad, X_P)
    out = tmp_path / "t.json"
    assert main(["xyz", str(directory), "--out", str(out), *COMMON]) == 0
    text = capsys.readouterr().out
    assert "triplets=2 skipped=1" in text
    assert "SKIPPED rxn01: coordinates: two atoms coincide" in text
    assert out.is_file()
    assert "SKIPPED rxn00" not in text


# ----------------------------------------------------------------- R3-R and R3-Z


def test_r3_hdf5_reaction_failures_are_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """One good reaction and four bad ones: the CLI skips the bad, the bare reader still raises."""
    path = tmp_path / "t1x.h5"
    numbers = [ATOMIC_NUMBERS[s] for s in SYMBOLS]
    with h5py.File(path, "w") as f:
        write_reaction(f, "rxn_0", 2.4)
        write_reaction(f, "rxn_1", 2.4, ts_numbers=[*numbers[:-1], numbers[-1] + 1])
        write_reaction(f, "rxn_2", 2.4, skip_ts_energy=True)
        write_reaction(f, "rxn_3", 2.4, numbers=[0, *numbers[1:]])
        write_reaction(f, "rxn_4", 2.4, ts_energy=float("nan"))
    out = tmp_path / "t.json"
    argv = ["hdf5", str(path), *GROUPS, "--energy-unit", "eV", "--out", str(out), *COMMON]
    assert main(argv) == 0
    text = capsys.readouterr().out
    assert "triplets=5 skipped=4" in text
    lines = [line for line in text.splitlines() if line.startswith("SKIPPED")]
    assert [line.split(":")[0] for line in lines] == [
        f"SKIPPED C1H3Cl2/rxn_{i}" for i in (1, 2, 3, 4)
    ]
    assert all(": read: " in line for line in lines)
    assert "atomic number 0 out of range 1.." in lines[2]
    assert "Og" not in text
    assert out.is_file()
    # The reader, given no skip list, raises on the first bad reaction as audited.
    with pytest.raises(ValueError, match="atoms differ"):
        list(read_t1x_hdf5(path, reactant="reactant_x", transition_state="ts_x",
                           product="product_x", energy_unit="eV"))  # fmt: skip
    # Z = 0 is out of range; it is never mapped to the last element.
    zero = tmp_path / "z0.h5"
    with h5py.File(zero, "w") as f:
        write_reaction(f, "rxn_0", 2.4, numbers=[0, *numbers[1:]])
    with pytest.raises(ValueError, match="out of range"):
        list(read_t1x_hdf5(zero, reactant="reactant_x", transition_state="ts_x",
                           product="product_x", energy_unit="eV"))  # fmt: skip


# ----------------------------------------------------------------- R3-E


def test_r3_all_skipped_exits_1(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Every triplet flat (reactant equals product): exit 1 and no table."""
    directory = tmp_path / "xyz"
    directory.mkdir()
    for i in range(3):
        write_triplet(directory, f"rxn{i:02d}", X_R, ts_image(2.4), X_R)
    out = tmp_path / "t.json"
    assert main(["xyz", str(directory), "--out", str(out), *COMMON]) == 1
    captured = capsys.readouterr()
    assert "error: every triplet was skipped; check the child-group names" in captured.err
    assert not out.exists()


# ----------------------------------------------------------------- R3-S


def _slope_inputs(n: int) -> tuple[list[float], list[float | None]]:
    rng = np.random.default_rng(SEED)
    de = rng.uniform(-0.1, 0.1, size=n)
    v = 2.0 + 3.0 * de + rng.normal(0.0, 0.05, size=n)
    return [float(x) for x in v], [float(x) for x in de]


def test_r3_slope_cap() -> None:
    """Below the cap the fit is exact; above it, the strided subset; the gate sees all n."""
    assert MAX_SLOPE_SAMPLES == 2000
    v, de = _slope_inputs(1500)
    slope, label = _statistics("bond", v, de)[4:]
    assert label == "theil_sen"
    assert slope == float(theilslopes(np.asarray(v), np.asarray(de, dtype=np.float64)).slope)

    v, de = _slope_inputs(6000)
    idx = [(i * 6000) // MAX_SLOPE_SAMPLES for i in range(MAX_SLOPE_SAMPLES)]
    expected = float(theilslopes(np.asarray(v)[idx], np.asarray(de, dtype=np.float64)[idx]).slope)
    tracemalloc.start()
    try:
        first = _statistics("bond", v, de)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert first[4] == expected
    assert first[5] == "theil_sen"
    assert _statistics("bond", v, de) == first
    assert peak < 400 * 2**20

    # The gate is the spread over all n: 300 extreme samples, all inside the strided subset, give
    # the subset a spread of 0.5 but the full set none (they are 5 % of n, under the 10 % tail).
    de_gate: list[float | None] = [0.0] * 6000
    for i in range(300):
        de_gate[3 * i] = 0.5
    assert (
        np.percentile(np.asarray(de_gate)[idx], 90) - np.percentile(np.asarray(de_gate)[idx], 10)
        >= MIN_DE_SPREAD_EH
    )
    assert _statistics("bond", v, de_gate)[4:] == (0.0, "insufficient")


# ----------------------------------------------------------------- R3-D


def _wrapped(centre: float, n: int, sd: float, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    return [_wrap(float(x)) for x in rng.normal(centre, sd, size=n)]


def _plain(v: Sequence[float]) -> tuple[float, float, float, float]:
    a = np.asarray(v)
    iqr = float(np.percentile(a, 75) - np.percentile(a, 25))
    return float(np.median(a)), iqr, float(a.min()) - iqr, float(a.max()) + iqr


def test_r3_dihedral_circular() -> None:
    """Dihedral statistics are taken on the circle, with bounds clipped to [-pi, pi]."""
    none: list[float | None] = [None] * 200

    # A set straddling pi: the plain rule would give a median near 0 and an IQR near pi.
    straddle = _wrapped(math.pi, 200, 0.1, SEED)
    assert min(straddle) < -2.5 and max(straddle) > 2.5
    median, iqr, low, high, slope, label = _statistics("dihedral", straddle, none)
    assert abs(median) > 3.0
    assert iqr < 0.5
    assert -math.pi <= low <= median <= high <= math.pi
    assert (slope, label) == (0.0, "insufficient")

    # A set near 0.4: the circular rule is the plain rule.
    near = _wrapped(0.4, 200, 0.1, SEED + 1)
    p_median, p_iqr, p_low, p_high = _plain(near)
    got = _statistics("dihedral", near, none)
    assert got[:4] == pytest.approx((p_median, p_iqr, p_low, p_high), abs=1e-12)

    # A set near pi that does not cross it: only the upper bound is clipped, to pi.
    rng = np.random.default_rng(SEED + 2)
    edge = [float(x) for x in rng.uniform(2.9, 3.1, size=200)]
    p_median, p_iqr, p_low, p_high = _plain(edge)
    assert p_high > math.pi
    got = _statistics("dihedral", edge, none)
    assert got[:3] == pytest.approx((p_median, p_iqr, p_low), abs=1e-12)
    assert got[3] == math.pi

    # Small sets keep min <= median <= max inside [-pi, pi].
    for values in ([3.14], [-3.1, 3.1], [-math.pi + 1e-9, math.pi]):
        m, _, lo, hi, _, _ = _statistics("dihedral", values, [None] * len(values))
        assert -math.pi <= lo <= m <= hi <= math.pi, values

    # Permuting the samples changes nothing.
    shuffled = list(straddle)
    np.random.default_rng(SEED + 3).shuffle(shuffled)
    assert _statistics("dihedral", shuffled, none) == _statistics("dihedral", straddle, none)
