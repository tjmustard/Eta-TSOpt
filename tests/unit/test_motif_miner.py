"""AC1: the deterministic motif miner, from XYZ triplets and from a Transition1x-layout HDF5.

The two ``test_ac1_*`` tests are release-gate evidence (mission release-0.5.0, section 5.12).
The triplets are built here from the committed SN2 fixture: the reactant and the product are the
fixture's, and each transition-state image places the two reacting Cl atoms symmetrically on the
C-Cl axis at a seeded distance. The HDF5 child-group names are test names, not claims about
Transition1x. Everything is written under ``tmp_path``; nothing touches the network.
"""

import json
import math
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pytest
from numpy.typing import NDArray

import eta_tsopt
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import (
    FLOAT_DECIMALS,
    MIN_DE_SPREAD_EH,
    MIN_SLOPE_SAMPLES,
    MotifEntry,
    MotifTable,
    Triplet,
    mine,
    read_t1x_hdf5,
    read_xyz_triplets,
)
from eta_tsopt.library.miner import _wrap, main
from eta_tsopt.units import HARTREE_EV

pytestmark = pytest.mark.usefixtures("no_network")

DATA = Path(__file__).resolve().parents[1] / "data"
SEED = 20261206
Coords = NDArray[np.float64]

BOND_FORMING = "C_sp3_cn4--forming:acyclic--Cl_none_cn0"
BOND_BREAKING = "C_sp3_cn4--breaking:acyclic--Cl_term_cn1"
ANGLE = "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"
SN2_KEYS = {BOND_FORMING, BOND_BREAKING, ANGLE}
COMMON = [
    "--dataset-doi", "10.0000/test.dataset",
    "--paper-doi", "10.0000/test.paper",
    "--licence", "MIT",
    "--theory", "test-theory",
    "--ts-kind", "synthetic",
]  # fmt: skip
META: dict[str, Any] = {
    "dataset_doi": "10.0000/test.dataset",
    "paper_doi": "10.0000/test.paper",
    "licence": "MIT",
    "sha256": "0" * 64,
    "command": ["python", "-m", "eta_tsopt.library.miner", "test"],
    "ts_kind": "synthetic",
    "theory": "test-theory",
}
FORBIDDEN = {"positions", "coordinates", "coords", "xyz", "geometry"}


# ----------------------------------------------------------------- fixtures and helpers


def read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read a standard XYZ file: count, comment, then ``symbol x y z`` rows."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


SYMBOLS, X_R = read_xyz(DATA / "sn2_cl_ch3cl" / "reactant.xyz")
_, X_P = read_xyz(DATA / "sn2_cl_ch3cl" / "product.xyz")


def ts_image(d: float, bend: float = 0.0) -> Coords:
    """Return the SN2 reactant with Cl1 and Cl5 placed at distance ``d`` from C.

    ``bend`` is the Cl-C-Cl deviation from linear, in radians; 0 gives the symmetric image.
    """
    x = X_R.copy()
    x[1] = [0.0, 0.0, d]
    angle = math.pi - bend
    x[5] = [d * math.sin(angle), 0.0, d * math.cos(angle)]
    return x


def write_xyz(path: Path, x: Coords, energy: float | None = None) -> None:
    """Write one XYZ file, with an ``energy_eh=`` comment token when ``energy`` is given."""
    comment = "triplet" if energy is None else f"triplet energy_eh={energy!r}"
    rows = [f"{s} {p[0]:.10f} {p[1]:.10f} {p[2]:.10f}" for s, p in zip(SYMBOLS, x, strict=True)]
    path.write_text("\n".join([str(len(SYMBOLS)), comment, *rows]) + "\n")


def seeded_distances(n: int) -> list[float]:
    """Return ``n`` seeded C-Cl distances in Angstrom."""
    rng = np.random.default_rng(SEED)
    return [round(float(v), 6) for v in rng.uniform(2.2, 2.6, size=n)]


def write_triplets(directory: Path, distances: Sequence[float]) -> list[str]:
    """Write ``len(distances)`` triplets; every second one carries energies."""
    directory.mkdir(parents=True, exist_ok=True)
    ids = []
    for i, d in enumerate(distances):
        tid = f"rxn{i:02d}"
        ids.append(tid)
        energies = (-100.0, -99.9, -100.01) if i % 2 == 0 else (None, None, None)
        write_xyz(directory / f"{tid}_R.xyz", X_R, energies[0])
        write_xyz(directory / f"{tid}_TS.xyz", ts_image(d), energies[1])
        write_xyz(directory / f"{tid}_P.xyz", X_P, energies[2])
    return ids


def triplet(
    tid: str, d: float, de: float | None, bend: float = 0.0, x_r: Coords | None = None
) -> Triplet:
    """Return an in-memory SN2 triplet whose reaction energy is ``de`` (or unknown)."""
    e_r, e_p = (None, None) if de is None else (-100.0, -100.0 + de)
    return Triplet(
        tid,
        tuple(SYMBOLS),
        X_R if x_r is None else x_r,
        ts_image(d, bend),
        X_P,
        e_r,
        None if de is None else -99.95,
        e_p,
    )


def run_cli(argv: Sequence[str]) -> int:
    """Run the miner CLI in process."""
    return main(list(argv))


def assert_geometry_free(obj: object) -> None:
    """Fail if a key anywhere is a coordinate name or a list holds a number (F12)."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            assert key not in FORBIDDEN, key
            assert_geometry_free(value)
    elif isinstance(obj, list):
        for value in obj:
            assert not isinstance(value, int | float), obj
            assert_geometry_free(value)


def assert_entry_fields(table_json: dict[str, Any]) -> None:
    """Fail unless every entry has exactly the schema's fields, scalars or None but provenance."""
    fields = set(MotifEntry.model_fields)
    for entry in table_json["entries"]:
        assert set(entry) == fields
        for name, value in entry.items():
            if name == "provenance":
                assert isinstance(value, list)
                assert all(isinstance(v, str) for v in value)
            else:
                assert value is None or isinstance(value, str | int | float | bool), name


def entries(path: Path) -> dict[str, dict[str, Any]]:
    """Return the entries of a table file keyed by motif key."""
    obj = json.loads(path.read_text())
    return {e["motif_key"]: e for e in obj["entries"]}


def hand(values: Sequence[float]) -> tuple[float, float]:
    """Return the hand-computed median and IQR of a list of values."""
    v = np.asarray(values)
    return float(np.median(v)), float(np.percentile(v, 75) - np.percentile(v, 25))


def write_hdf5(path: Path, distances: Sequence[float]) -> int:
    """Write a Transition1x-layout file, in eV, and return the reaction count.

    ``data/<formula>/<rxn>/{reactant_x,ts_x,product_x}`` hold ``positions (1, m, 3)``,
    ``energy (1,)`` and ``atomic_numbers (m,)``. The reactions are created out of sorted order.
    ``train``, ``val`` and ``test`` each hold a SoftLink to one reaction group.
    """
    layout = [("C1H3Cl2_b", "rxn_1"), ("C1H3Cl2_a", "rxn_2"), ("C1H3Cl2_a", "rxn_1")]
    numbers = np.array([ATOMIC_NUMBERS[s] for s in SYMBOLS])
    with h5py.File(path, "w") as f:
        for i, ((formula, rxn), d) in enumerate(zip(layout, distances, strict=False)):
            group = f.create_group(f"data/{formula}/{rxn}")
            for name, x, e in (
                ("reactant_x", X_R, -100.0),
                ("ts_x", ts_image(d), -99.9 + 0.001 * i),
                ("product_x", X_P, -100.02),
            ):
                child = group.create_group(name)
                child["positions"] = x[None, :, :]
                child["energy"] = np.array([e * HARTREE_EV])
                child["atomic_numbers"] = numbers
        for split, (formula, rxn) in zip(("train", "val", "test"), layout, strict=True):
            f.create_group(split)[f"{formula}_{rxn}"] = h5py.SoftLink(f"/data/{formula}/{rxn}")
    return len(layout)


# ----------------------------------------------------------------- AC1


def test_ac1_miner_xyz_triplets_deterministic(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC1 from XYZ: byte-identical reruns, the SN2 keys, hand-computed statistics, no geometry."""
    distances = seeded_distances(4)
    ids = write_triplets(tmp_path / "triplets", distances)
    out = tmp_path / "table.json"
    argv = ["xyz", str(tmp_path / "triplets"), "--out", str(out), *COMMON]
    assert run_cli(argv) == 0
    first = out.read_bytes()
    summary = capsys.readouterr().out.splitlines()[0]
    assert run_cli(argv) == 0
    assert out.read_bytes() == first
    assert first.endswith(b"\n")

    table_json = json.loads(first)
    got = entries(out)
    assert set(got) == SN2_KEYS
    assert_entry_fields(table_json)
    assert_geometry_free(table_json)
    assert len(ids) == 4

    median, iqr = hand(distances)
    for key in (BOND_FORMING, BOND_BREAKING):
        assert got[key]["median_val"] == pytest.approx(median, abs=2e-6)
        assert got[key]["iqr_val"] == pytest.approx(iqr, abs=2e-6)
        assert got[key]["sample_count"] == 4
        assert got[key]["approved"] is False
        assert got[key]["empirical_k_eff"] is None
    assert got[ANGLE]["median_val"] == round(math.pi, FLOAT_DECIMALS)
    assert got[ANGLE]["iqr_val"] == 0.0
    assert got[ANGLE]["sample_count"] == 4

    record = json.loads(got[BOND_FORMING]["provenance"][0])
    assert record["scheme"] == "mined"
    assert record["miner"] == f"eta_tsopt {eta_tsopt.__version__}"
    assert record["command"] == ["python", "-m", "eta_tsopt.library.miner", *argv]
    assert record["bounds"] == "rule:min-iqr,max+iqr"
    assert record["slope"] == "insufficient"
    assert record["n"] == 4
    assert record["dataset_doi"] == "10.0000/test.dataset"
    assert MotifTable.load(out, allow_synthetic=True).to_json() == first.decode()

    assert summary.startswith("MINER source=xyz triplets=4 skipped=0 keys=3 sha256=")
    print(f"AC1 source=xyz triplets={len(ids)} keys={len(got)} identical=True geometry_free=True")


def test_ac1_miner_t1x_layout_hdf5_data_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC1 from HDF5: the data group only, in sorted order, energies converted from eV."""
    distances = seeded_distances(3)
    h5 = tmp_path / "t1x_like.h5"
    reactions = write_hdf5(h5, distances)
    with h5py.File(h5, "r") as f:
        in_data = sum(len(f["data"][formula]) for formula in f["data"])
        links = sum(len(f[split]) for split in ("train", "val", "test"))
        assert f["train"].get(next(iter(f["train"])), getlink=True).__class__ is h5py.SoftLink
    assert in_data == reactions == 3
    assert links == 3

    out = tmp_path / "table.json"
    argv = [
        "hdf5", str(h5), "--out", str(out), *COMMON,
        "--reactant-group", "reactant_x", "--ts-group", "ts_x", "--product-group", "product_x",
        "--energy-unit", "eV",
    ]  # fmt: skip
    assert run_cli(argv) == 0
    first = out.read_bytes()
    summary = capsys.readouterr().out.splitlines()[0]
    assert run_cli(argv) == 0
    assert out.read_bytes() == first

    table_json = json.loads(first)
    got = entries(out)
    assert set(got) == SN2_KEYS
    assert_entry_fields(table_json)
    assert_geometry_free(table_json)
    counts = {key: entry["sample_count"] for key, entry in got.items()}
    assert counts == {key: in_data for key in SN2_KEYS}
    assert summary.startswith(f"MINER source=hdf5 triplets={reactions} skipped=0 keys=3 sha256=")

    read = list(
        read_t1x_hdf5(
            h5,
            reactant="reactant_x",
            transition_state="ts_x",
            product="product_x",
            energy_unit="eV",
        )
    )
    assert [t.id for t in read] == [
        "C1H3Cl2_a/rxn_1",
        "C1H3Cl2_a/rxn_2",
        "C1H3Cl2_b/rxn_1",
    ]
    assert read[0].e_r == pytest.approx(-100.0, abs=1e-9)
    assert read[0].e_p == pytest.approx(-100.02, abs=1e-9)
    print(
        f"AC1 source=hdf5 reactions={reactions} counted={counts[BOND_FORMING]} "
        f"split_links={links} identical=True geometry_free=True"
    )


# ----------------------------------------------------------------- rules


def test_slope_rule() -> None:
    """The Theil-Sen slope needs 30 samples with energies and a 0.01 Eh spread; else 0.0."""
    assert (MIN_SLOPE_SAMPLES, MIN_DE_SPREAD_EH) == (30, 0.01)
    des = np.linspace(-0.02, 0.02, 30)
    exact = [triplet(f"t{i:02d}", 2.3 + 5.0 * float(de), float(de)) for i, de in enumerate(des)]

    def slopes(table: MotifTable) -> dict[str, tuple[float, str]]:
        return {e.motif_key: (e.hammond_slope, str(e.records()[0]["slope"])) for e in table.entries}

    fitted = slopes(mine(exact, source_meta=META))
    for key in (BOND_FORMING, BOND_BREAKING):
        slope, label = fitted[key]
        assert slope == pytest.approx(5.0, abs=1e-6)
        assert label == "theil_sen"

    short = slopes(mine(exact[:29], source_meta=META))
    narrow_des = np.linspace(-0.004, 0.004, 30)
    narrow = [
        triplet(f"n{i:02d}", 2.3 + 5.0 * float(de), float(de)) for i, de in enumerate(narrow_des)
    ]
    no_energy = [*exact[:29], triplet("t29", 2.4, None)]
    for table in (
        short,
        slopes(mine(narrow, source_meta=META)),
        slopes(mine(no_energy, source_meta=META)),
    ):
        for key in (BOND_FORMING, BOND_BREAKING):
            assert table[key] == (0.0, "insufficient")


def test_bounds_rule() -> None:
    """Bounds are min - IQR and max + IQR; an angle's are clipped to [0, pi]."""
    distances = [2.21, 2.34, 2.40, 2.52, 2.58]
    bends = [2.2, 2.1, 2.0, 0.05, 0.0]  # angles pi - bend: 0.94, 1.04, 1.14, 3.09, pi
    table = mine(
        [
            triplet(f"t{i}", d, None, b)
            for i, (d, b) in enumerate(zip(distances, bends, strict=True))
        ],
        source_meta=META,
    )
    by_key = {e.motif_key: e for e in table.entries}
    median, iqr = hand(distances)
    bond = by_key[BOND_FORMING]
    assert bond.iqr_val == pytest.approx(iqr, abs=1e-6)
    assert bond.min_bound == pytest.approx(min(distances) - iqr, abs=1e-6)
    assert bond.max_bound == pytest.approx(max(distances) + iqr, abs=1e-6)
    assert bond.median_val == pytest.approx(median, abs=1e-6)

    angle = by_key[ANGLE]
    values = [math.pi - b for b in bends]
    a_median, a_iqr = hand(values)
    assert min(values) - a_iqr < 0.0 and max(values) + a_iqr > math.pi
    assert angle.min_bound == 0.0
    assert angle.max_bound == round(math.pi, FLOAT_DECIMALS)
    assert angle.median_val == pytest.approx(a_median, abs=1e-6)
    assert angle.iqr_val == pytest.approx(a_iqr, abs=1e-6)
    assert angle.hammond_slope == 0.0
    assert all(e.records()[0]["bounds"] == "rule:min-iqr,max+iqr" for e in table.entries)


def test_wrap() -> None:
    """Dihedrals are wrapped to (-pi, pi]."""
    assert _wrap(math.pi) == math.pi
    assert _wrap(-math.pi) == math.pi
    assert _wrap(1.5 * math.pi) == pytest.approx(-0.5 * math.pi)
    assert _wrap(-1.5 * math.pi) == pytest.approx(0.5 * math.pi)
    assert _wrap(0.3) == 0.3


def test_skips(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A triplet with no bond change is skipped with its reason and does not abort the run."""
    flat = Triplet("aaa_flat", tuple(SYMBOLS), X_R, ts_image(2.3), X_R)
    good = triplet("bbb_good", 2.4, None)
    table = mine([flat, good], source_meta=META)
    assert {e.motif_key for e in table.entries} == SN2_KEYS
    assert all(e.sample_count == 1 for e in table.entries)

    directory = tmp_path / "triplets"
    write_triplets(directory, [2.3, 2.5])
    write_xyz(directory / "aaa_flat_R.xyz", X_R)
    write_xyz(directory / "aaa_flat_TS.xyz", ts_image(2.3))
    write_xyz(directory / "aaa_flat_P.xyz", X_R)
    out = tmp_path / "table.json"
    assert run_cli(["xyz", str(directory), "--out", str(out), *COMMON]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("MINER source=xyz triplets=3 skipped=1 keys=3 sha256=")
    skipped = [line for line in lines if line.startswith("SKIPPED ")]
    assert len(skipped) == 1
    assert skipped[0].startswith("SKIPPED aaa_flat: ") and "no bond changes" in skipped[0]
    assert entries(out)[BOND_FORMING]["sample_count"] == 2


def test_h5py_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without h5py the HDF5 reader raises one documented ImportError."""
    monkeypatch.setitem(sys.modules, "h5py", None)
    with pytest.raises(
        ImportError, match=r"the HDF5 reader needs h5py: pip install 'eta-tsopt\[mining\]'"
    ):
        read_t1x_hdf5(
            tmp_path / "absent.h5",
            reactant="a",
            transition_state="b",
            product="c",
            energy_unit="eV",
        )


# ----------------------------------------------------------------- readers and the CLI


def test_h5py_is_never_imported_at_import_time() -> None:
    """Importing the package, the miner included, does not import h5py."""
    code = (
        "import sys, eta_tsopt, eta_tsopt.library, eta_tsopt.library.miner;"
        "sys.exit(1 if 'h5py' in sys.modules else 0)"
    )
    assert subprocess.run([sys.executable, "-I", "-c", code], check=False).returncode == 0


def test_hdf5_names_and_unit_are_required(tmp_path: Path) -> None:
    """The child-group names and the energy unit have no defaults."""
    with pytest.raises(TypeError):
        read_t1x_hdf5(tmp_path / "x.h5")  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        read_t1x_hdf5(tmp_path / "x.h5", reactant="a", transition_state="b", product="c")  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="energy_unit"):
        read_t1x_hdf5(
            tmp_path / "x.h5", reactant="a", transition_state="b", product="c", energy_unit="kcal"
        )


def test_hdf5_energy_units(tmp_path: Path) -> None:
    """``Eh`` is read as is and ``eV`` is divided by HARTREE_EV."""
    path = tmp_path / "u.h5"
    with h5py.File(path, "w") as f:
        group = f.create_group("data/F/r1")
        for name, x, e in (("r", X_R, 2.0), ("t", ts_image(2.3), 3.0), ("p", X_P, 4.0)):
            child = group.create_group(name)
            child["positions"] = x[None]
            child["energy"] = np.array([e])
            child["atomic_numbers"] = np.array([ATOMIC_NUMBERS[s] for s in SYMBOLS])
    kwargs: dict[str, Any] = {"reactant": "r", "transition_state": "t", "product": "p"}
    (ev,) = read_t1x_hdf5(path, energy_unit="eV", **kwargs)
    (eh,) = read_t1x_hdf5(path, energy_unit="Eh", **kwargs)
    assert (eh.e_r, eh.e_ts, eh.e_p) == (2.0, 3.0, 4.0)
    assert ev.e_r == pytest.approx(2.0 / HARTREE_EV)
    assert ev.e_p == pytest.approx(4.0 / HARTREE_EV)
    assert eh.symbols == tuple(SYMBOLS)


def test_xyz_reader_errors(tmp_path: Path) -> None:
    """An id missing a file, differing symbols or a partial energy token raise ValueError."""
    d = tmp_path / "a"
    write_triplets(d, [2.3])
    (d / "rxn00_P.xyz").unlink()
    with pytest.raises(ValueError, match="rxn00: missing rxn00_P.xyz"):
        read_xyz_triplets(d)

    d = tmp_path / "b"
    write_triplets(d, [2.3])
    swapped = (d / "rxn00_TS.xyz").read_text().replace("Cl ", "Br ", 1)
    (d / "rxn00_TS.xyz").write_text(swapped)
    with pytest.raises(ValueError, match="symbols differ"):
        read_xyz_triplets(d)

    d = tmp_path / "c"
    write_triplets(d, [2.3])
    write_xyz(d / "rxn00_TS.xyz", ts_image(2.3))
    with pytest.raises(ValueError, match="all three files or on none"):
        read_xyz_triplets(d)

    d = tmp_path / "d"
    write_triplets(d, [2.3, 2.4])
    (one, two) = read_xyz_triplets(d)
    assert (one.id, two.id) == ("rxn00", "rxn01")
    assert one.e_r == -100.0 and one.e_ts == -99.9 and one.e_p == -100.01
    assert (two.e_r, two.e_ts, two.e_p) == (None, None, None)


def test_cli_floor_and_arguments(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """``--min-samples`` leaves entries out and counts them; bad arguments exit 2."""
    d = tmp_path / "triplets"
    write_triplets(d, seeded_distances(3))
    out = tmp_path / "t.json"
    assert run_cli(["xyz", str(d), "--out", str(out), *COMMON, "--min-samples", "3"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "keys=3" in lines[0] and "below_floor=0" in lines
    assert run_cli(["xyz", str(d), "--out", str(out), *COMMON, "--min-samples", "4"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "keys=0" in lines[0] and "below_floor=3" in lines
    assert json.loads(out.read_text())["entries"] == []

    assert run_cli(["xyz", str(d), *COMMON]) == 2  # no --out
    assert run_cli(["xyz", str(d), "--out", str(out), *COMMON, "--min-samples", "0"]) == 2
    capsys.readouterr()


def test_xyz_sha256_is_over_the_sorted_triplet_files(tmp_path: Path) -> None:
    """The recorded sha256 is of the triplet files' bytes in sorted name order."""
    import hashlib

    d = tmp_path / "triplets"
    write_triplets(d, seeded_distances(2))
    (d / "README.txt").write_text("not a triplet file")
    out = tmp_path / "t.json"
    assert run_cli(["xyz", str(d), "--out", str(out), *COMMON]) == 0
    blob = b"".join(p.read_bytes() for p in sorted(d.glob("*.xyz"), key=lambda p: p.name))
    record = json.loads(entries(out)[BOND_FORMING]["provenance"][0])
    assert record["sha256"] == hashlib.sha256(blob).hexdigest()
