"""Replan R4 of release-0.5.0 (slice 05, item 0a): the HDF5 energy dataset has a name.

The real Transition1x file names its energy dataset ``wB97x_6-31G(d).energy`` and keeps three
child groups beside four reaction-level datasets. These tests write that layout synthetically
under ``tmp_path``; nothing touches the network or the real file. Slice 03's and item 0's test
modules are not edited.
"""

import inspect
from pathlib import Path

import h5py
import numpy as np
import pytest
from test_motif_miner import SYMBOLS, X_P, X_R, ts_image

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import read_t1x_hdf5
from eta_tsopt.library.miner import main
from eta_tsopt.units import HARTREE_EV

pytestmark = pytest.mark.usefixtures("no_network")

REAL = "wB97x_6-31G(d).energy"
COMMON = [
    "--dataset-doi", "10.0000/test.dataset",
    "--paper-doi", "10.0000/test.paper",
    "--licence", "MIT",
    "--theory", "test-theory",
    "--ts-kind", "synthetic",
]  # fmt: skip
DISTANCES = [2.3, 2.45, 2.5]
REACTIONS = [("C1H3Cl2", "rxn1"), ("C1H3Cl2", "rxn2"), ("C1H3Cl2", "rxn3")]


def write_file(path: Path, *, real: bool) -> None:
    """Write three reactions in the real layout (``real``) or in slice 03's layout."""
    numbers = np.array([ATOMIC_NUMBERS[s] for s in SYMBOLS], dtype=np.int32)
    names = ("reactant", "transition_state", "product") if real else ("r", "ts", "p")
    energy_name = REAL if real else "energy"
    with h5py.File(path, "w") as f:
        for (formula, rxn), d in zip(REACTIONS, DISTANCES, strict=True):
            group = f.create_group(f"data/{formula}/{rxn}")
            if real:
                group["atomic_numbers"] = numbers
                group["positions"] = X_R[None, :, :]
                group[REAL] = np.array([-100.0 * HARTREE_EV])
                group["wB97x_6-31G(d).forces"] = np.zeros((1, len(SYMBOLS), 3))
            for name, x, e in zip(
                names,
                (X_R, ts_image(d), X_P),
                (-100.0, -99.9, -100.02),
                strict=True,
            ):
                child = group.create_group(name)
                child["atomic_numbers"] = numbers
                child["positions"] = x[None, :, :]
                child[energy_name] = np.array([e * HARTREE_EV])
                if real:
                    child["hash"] = np.int64(7)
                    child["wB97x_6-31G(d).forces"] = np.zeros((1, len(SYMBOLS), 3))


def cli(path: Path, out: Path, *extra: str, real: bool = True) -> list[str]:
    """Return the CLI argv for the file."""
    names = (
        ["--reactant-group", "reactant", "--ts-group", "transition_state"]
        + ["--product-group", "product"]
        if real
        else ["--reactant-group", "r", "--ts-group", "ts", "--product-group", "p"]
    )
    return ["hdf5", str(path), *names, "--energy-unit", "eV", "--out", str(out), *COMMON, *extra]


def test_r4_real_layout(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The named energy dataset in the real layout reads the same triplets as slice 03's layout."""
    real, plain = tmp_path / "real.h5", tmp_path / "plain.h5"
    write_file(real, real=True)
    write_file(plain, real=False)
    got = list(
        read_t1x_hdf5(real, reactant="reactant", transition_state="transition_state",
                      product="product", energy_unit="eV", energy_dataset=REAL)
    )  # fmt: skip
    want = list(
        read_t1x_hdf5(plain, reactant="r", transition_state="ts", product="p", energy_unit="eV")
    )
    assert (
        [t.id for t in got]
        == [t.id for t in want]
        == ["C1H3Cl2/rxn1", "C1H3Cl2/rxn2", "C1H3Cl2/rxn3"]
    )
    for a, b in zip(got, want, strict=True):
        assert a.symbols == b.symbols
        for x, y in ((a.x_r, b.x_r), (a.x_ts, b.x_ts), (a.x_p, b.x_p)):
            assert np.array_equal(x, y)
        assert (a.e_r, a.e_ts, a.e_p) == (b.e_r, b.e_ts, b.e_p)
    out = tmp_path / "t.json"
    assert main(cli(real, out, "--energy-dataset", REAL)) == 0
    assert "triplets=3 skipped=0" in capsys.readouterr().out
    assert out.is_file()


def test_r4_default_name_on_real_layout(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Without the option every reaction of the real layout is a skip naming ``'energy'``."""
    real = tmp_path / "real.h5"
    write_file(real, real=True)
    out = tmp_path / "t.json"
    assert main(cli(real, out)) == 1
    captured = capsys.readouterr()
    assert "error: every triplet was skipped; check the child-group names and --energy-dataset" in (
        captured.err
    )
    assert not out.exists()
    skips: list[tuple[str, str]] = []
    assert not list(
        read_t1x_hdf5(real, reactant="reactant", transition_state="transition_state",
                      product="product", energy_unit="eV", skips=skips)
    )  # fmt: skip
    assert len(skips) == 3
    assert all(reason.startswith("read: ") and "'energy'" in reason for _, reason in skips)


def test_r4_bad_energy_dataset_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """An empty name or one with ``/`` is an argument error, before the file is opened."""
    real = tmp_path / "real.h5"
    write_file(real, real=True)
    out = tmp_path / "t.json"
    for name in ("", "a/b"):
        with pytest.raises(ValueError, match="non-empty name without"):
            read_t1x_hdf5(tmp_path / "missing.h5", reactant="r", transition_state="ts",
                          product="p", energy_unit="eV", energy_dataset=name)  # fmt: skip
        assert main(cli(real, out, "--energy-dataset", name)) == 2
        err = capsys.readouterr().err
        assert "error: --energy-dataset must be a non-empty name without '/'" in err
        assert not out.exists()


def test_r4_default_is_energy() -> None:
    """The reader's default keeps slice 03's behaviour."""
    param = inspect.signature(read_t1x_hdf5).parameters["energy_dataset"]
    assert param.default == "energy"
