"""The deterministic motif miner: statistics and provenance from R/TS/P triplets.

Two sources feed it: a directory of ``<id>_R.xyz`` / ``<id>_TS.xyz`` / ``<id>_P.xyz`` files, and a
Transition1x-layout HDF5 read from its ``data`` group only. For each triplet the reactant/product
diff (``diff_reactant_product``) names the active primitives; each primitive's value is read at
the transition-state geometry and collected under its motif key. Per key the miner records the
median, the IQR, rule bounds, a Theil-Sen Hammond slope under stated floors and one ``mined``
provenance record.

The output is byte-deterministic and holds statistics and provenance only: no coordinate, no
per-sample value and no list of numbers is ever written (mission release-0.5.0, F12). A miner
output is not the shipped table; it is built with ``allow_synthetic=True`` and no gaps, and
slice 05 applies the shipped load to what it ships.

Units: Angstrom for bonds, radians for angles and dihedrals, Eh for energies, Angstrom per Eh or
radians per Eh for a slope. ``h5py`` is imported lazily, only by the HDF5 reader.

Stated rules (replan R3, release-0.5.0; each is a rule of this miner, like the floors, and none is
a cited value):

* R3-C: a ``CoordinateError`` from building or evaluating a triplet's internals, or a non-finite
  value, skips that triplet (reason ``coordinates: ...``); it never ends the run.
* R3-R: the HDF5 reader, given a ``skips`` list, skips a bad reaction (reason ``read: ...``)
  instead of raising; file-level faults still abort.
* R3-Z: an atomic number outside ``1..len(ELEMENT_SYMBOLS)`` is a ``ValueError``.
* R3-S: a slope over more than ``MAX_SLOPE_SAMPLES`` samples is fitted on a deterministic strided
  subsample (positions ``(i * n) // MAX_SLOPE_SAMPLES``); the label and ``n`` are unchanged.
* R3-D: dihedral statistics are taken on the circle in the largest-gap frame, and a dihedral's
  bounds are clipped to [-pi, pi].
* R3-E: a run that read at least one triplet and skipped every one writes no table and exits 1.
* R4-N (replan R4): the HDF5 energy dataset in each child group is named by ``energy_dataset``
  (``--energy-dataset``), default ``energy``; an empty name or one with ``/`` is an argument error.

The CLI is ``python -m eta_tsopt.library.miner``.
"""

import argparse
import hashlib
import importlib
import json
import math
import re
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray
from scipy.stats import theilslopes  # type: ignore[import-untyped]  # no stubs; none may be added

import eta_tsopt
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.elements import ELEMENT_SYMBOLS
from eta_tsopt.errors import CoordinateError
from eta_tsopt.library.matcher import diff_reactant_product
from eta_tsopt.library.schema import MotifEntry, MotifTable
from eta_tsopt.units import HARTREE_EV

MIN_SLOPE_SAMPLES: Final = 30
"""Fewest samples under one key for a Hammond slope to be fitted."""

MIN_DE_SPREAD_EH: Final = 0.01
"""Least spread (90th minus 10th percentile of the reaction energy, in Eh) for a slope fit."""

MAX_SLOPE_SAMPLES: Final = 2000
"""Most samples one Theil-Sen fit takes; above it a strided subsample is fitted (R3-S, a rule)."""

FLOAT_DECIMALS: Final = 6
"""Every float in the output is rounded to this many decimals."""

BOUNDS_RULE: Final = "rule:min-iqr,max+iqr"
"""The stated rule behind a mined entry's bounds (F4); it is recorded in the provenance."""

_SOURCE_META_FIELDS: Final = (
    "dataset_doi",
    "paper_doi",
    "licence",
    "sha256",
    "command",
    "ts_kind",
    "theory",
)
_ENERGY_RE: Final = re.compile(r"(?:^|\s)energy_eh=(\S+)")
_BAD_ENERGY_DATASET: Final = "--energy-dataset must be a non-empty name without '/'"
_HDF5_NEEDS_H5PY: Final = "the HDF5 reader needs h5py: pip install 'eta-tsopt[mining]'"
_BLOCK: Final = 1 << 20
_ENERGY_UNITS: Final = ("eV", "Eh")

Coords = NDArray[np.float64]


@dataclass(frozen=True, eq=False)
class Triplet:
    """One reaction as a reactant, a transition state and a product on one atom order.

    Attributes:
        id: The reaction's name; triplets are mined in sorted ``id`` order.
        symbols: Element symbols, one per atom.
        x_r: Reactant positions in Angstrom, shape ``(N, 3)``.
        x_ts: Transition-state positions in Angstrom.
        x_p: Product positions in Angstrom.
        e_r: Reactant energy in Eh, or ``None``.
        e_ts: Transition-state energy in Eh, or ``None``.
        e_p: Product energy in Eh, or ``None``.
    """

    id: str
    symbols: tuple[str, ...]
    x_r: Coords
    x_ts: Coords
    x_p: Coords
    e_r: float | None = None
    e_ts: float | None = None
    e_p: float | None = None


@dataclass(frozen=True)
class _Skip:
    """A triplet the miner left out, with the reason."""

    id: str
    reason: str


# --------------------------------------------------------------------------- readers

_XYZ_SUFFIXES: Final = ("_R.xyz", "_TS.xyz", "_P.xyz")


def _triplet_files(directory: Path) -> list[Path]:
    """Return the triplet files of a directory, sorted by name."""
    return sorted(
        (p for p in directory.iterdir() if p.is_file() and p.name.endswith(_XYZ_SUFFIXES)),
        key=lambda p: p.name,
    )


def _read_xyz(path: Path) -> tuple[tuple[str, ...], Coords, float | None]:
    """Read one XYZ file: its symbols, positions and the optional ``energy_eh=`` comment token."""
    lines = path.read_text(encoding="utf-8").splitlines()
    try:
        count = int(lines[0])
        comment = lines[1] if len(lines) > 1 else ""
        rows = [line.split() for line in lines[2 : 2 + count]]
        if len(rows) != count or any(len(r) < 4 for r in rows):
            raise ValueError("fewer atom rows than the count line states")
        symbols = tuple(r[0] for r in rows)
        positions = np.array([[float(v) for v in r[1:4]] for r in rows], dtype=np.float64)
    except (ValueError, IndexError) as exc:
        raise ValueError(f"{path.name}: not a readable XYZ file ({exc})") from exc
    match = _ENERGY_RE.search(comment)
    energy = None
    if match is not None:
        try:
            energy = float(match.group(1))
        except ValueError as exc:
            raise ValueError(f"{path.name}: energy_eh={match.group(1)!r} is not a number") from exc
    return symbols, positions, energy


def read_xyz_triplets(directory: str | Path) -> list[Triplet]:
    """Read the R/TS/P XYZ triplets of a directory.

    The files are ``<id>_R.xyz``, ``<id>_TS.xyz`` and ``<id>_P.xyz``; the ids come from the
    ``sorted()`` file names. A comment token ``energy_eh=<float>`` on the three files of an id
    gives E_R, E_TS and E_P in Eh; it must be on all three or on none.

    Args:
        directory: The directory holding the files.

    Returns:
        One ``Triplet`` per id, in sorted id order.

    Raises:
        ValueError: If an id lacks one of the three files, the symbols differ across the three,
            the energy token is on some of the three only, or a file cannot be read.
    """
    root = Path(directory)
    ids: set[str] = set()
    for path in _triplet_files(root):
        for suffix in _XYZ_SUFFIXES:
            if path.name.endswith(suffix):
                ids.add(path.name[: -len(suffix)])
    triplets: list[Triplet] = []
    for tid in sorted(ids):
        paths = [root / f"{tid}{suffix}" for suffix in _XYZ_SUFFIXES]
        missing = [p.name for p in paths if not p.is_file()]
        if missing:
            raise ValueError(f"{tid}: missing {', '.join(missing)}")
        read = [_read_xyz(p) for p in paths]
        if not (read[0][0] == read[1][0] == read[2][0]):
            raise ValueError(f"{tid}: the element symbols differ across R, TS and P")
        energies = [r[2] for r in read]
        if any(e is None for e in energies) and any(e is not None for e in energies):
            raise ValueError(f"{tid}: energy_eh must be on all three files or on none")
        e_r, e_ts, e_p = energies
        triplets.append(
            Triplet(tid, read[0][0], read[0][1], read[1][1], read[2][1], e_r, e_ts, e_p)
        )
    return triplets


def _import_h5py() -> Any:
    """Import h5py, or raise the one ``ImportError`` the reader documents."""
    try:
        return importlib.import_module("h5py")
    except ImportError as exc:
        raise ImportError(_HDF5_NEEDS_H5PY) from exc


def read_t1x_hdf5(
    path: str | Path,
    *,
    reactant: str,
    transition_state: str,
    product: str,
    energy_unit: str,
    skips: list[tuple[str, str]] | None = None,
    energy_dataset: str = "energy",
) -> Iterator[Triplet]:
    """Read the reactions of a Transition1x-layout HDF5 from its ``data`` group only.

    The layout is ``data/<formula>/<reaction>/<child>/{atomic_numbers, positions,
    <energy_dataset>}``, the energy dataset being named ``energy`` by default. It
    goes formula by formula and reaction by reaction, each in ``sorted()`` order, and never reads
    ``train``, ``val`` or ``test``: they hold the same reactions again. The paper's ``hash``
    dataset is not used either: a product reused as another reaction's reactant is a different
    reaction (F6), so the reaction is the unit, not the structure.

    Per reaction the symbols come from ``atomic_numbers``, the positions are ``positions[0]`` in
    Angstrom and the energy is ``energy[0]``, converted from eV with ``HARTREE_EV`` when
    ``energy_unit`` is ``"eV"``. The three child-group names and the unit are required: the
    published layout does not print them, so the file's own are passed in.

    Args:
        path: The HDF5 file.
        reactant: Name of the reactant child group.
        transition_state: Name of the transition-state child group.
        product: Name of the product child group.
        energy_unit: ``"eV"`` or ``"Eh"``, the unit of every ``energy`` dataset.
        energy_dataset: The name of the energy dataset in each child group (R4-N), default
            ``"energy"``; the real Transition1x file names it ``wB97x_6-31G(d).energy``. An empty
            name, or one containing ``/``, is a ``ValueError`` raised before the file is opened.
        skips: ``None`` (the default) raises ``ValueError`` on the first bad reaction. A list
            makes a bad reaction a skip (R3-R): ``(<formula>/<reaction>, "read: <message>")`` is
            appended and the reaction is not yielded. A bad reaction is a missing child group or
            dataset, children that disagree on ``atomic_numbers``, an atomic number out of range
            (R3-Z), a ``positions[0]`` whose shape is not ``(len(atomic_numbers), 3)``, or a
            non-finite position or energy. File-level faults (no ``data`` group, a file that will
            not open, any other h5py exception) still abort the run.

    Returns:
        An iterator of ``Triplet``, ids ``<formula>/<reaction>``.

    Raises:
        ImportError: If h5py is not installed.
        ValueError: If ``energy_unit`` is neither ``"eV"`` nor ``"Eh"``, if ``energy_dataset`` is
            empty or contains ``/``, or (while iterating, and
            only when ``skips`` is ``None``) a reaction is bad as described above.
    """
    if energy_unit not in _ENERGY_UNITS:
        raise ValueError(f"energy_unit must be one of {_ENERGY_UNITS}, got {energy_unit!r}")
    if not energy_dataset or "/" in energy_dataset:
        raise ValueError(_BAD_ENERGY_DATASET)
    h5py = _import_h5py()
    return _iter_t1x(
        h5py, Path(path), (reactant, transition_state, product), energy_unit, skips, energy_dataset
    )


def _iter_t1x(
    h5py: Any,
    path: Path,
    children: tuple[str, str, str],
    energy_unit: str,
    skips: list[tuple[str, str]] | None,
    energy_dataset: str,
) -> Iterator[Triplet]:
    scale = 1.0 / HARTREE_EV if energy_unit == "eV" else 1.0
    with h5py.File(path, "r") as handle:
        data = handle["data"]
        for formula in sorted(data):
            for reaction in sorted(data[formula]):
                group = data[formula][reaction]
                label = f"{formula}/{reaction}"
                try:
                    read = [_read_child(group, name, label, energy_dataset) for name in children]
                    if not (read[0][0] == read[1][0] == read[2][0]):
                        raise ValueError(f"{label}: the atoms differ across the three children")
                except ValueError as exc:
                    if skips is None:
                        raise
                    skips.append((label, f"read: {exc}"))
                    continue
                energies = [e * scale for _, _, e in read]
                yield Triplet(label, read[0][0], read[0][1], read[1][1], read[2][1], *energies)


def _read_child(
    group: Any, name: str, label: str, energy_dataset: str = "energy"
) -> tuple[tuple[str, ...], Coords, float]:
    """Read one child group: its symbols, ``positions[0]`` and ``<energy_dataset>[0]``."""
    try:
        child = group[name]
        numbers = np.asarray(child["atomic_numbers"][()], dtype=np.int64)
        positions = np.asarray(child["positions"][0], dtype=np.float64)
        energy = float(child[energy_dataset][0])
    except KeyError as exc:
        raise ValueError(f"{label}/{name}: missing dataset {exc}") from exc
    for z in numbers:
        if not 1 <= int(z) <= len(ELEMENT_SYMBOLS):
            raise ValueError(
                f"{label}/{name}: atomic number {int(z)} out of range 1..{len(ELEMENT_SYMBOLS)}"
            )
    if positions.shape != (len(numbers), 3):
        raise ValueError(
            f"{label}/{name}: positions[0] has shape {positions.shape}, "
            f"expected {(len(numbers), 3)}"
        )
    if not (bool(np.all(np.isfinite(positions))) and math.isfinite(energy)):
        raise ValueError(f"{label}/{name}: non-finite position or energy")
    symbols = tuple(ELEMENT_SYMBOLS[int(z) - 1] for z in numbers)
    return symbols, positions, energy


# --------------------------------------------------------------------------- mining


def _wrap(angle: float) -> float:
    """Wrap an angle to (-pi, pi]."""
    wrapped = math.remainder(angle, 2.0 * math.pi)
    return wrapped + 2.0 * math.pi if wrapped <= -math.pi else wrapped


def _rounded(x: float) -> float:
    return round(float(x), FLOAT_DECIMALS)


def _circular_frame(v: Coords) -> tuple[Coords, float]:
    """Unwrap dihedral samples in (-pi, pi] to the largest-gap frame (R3-D).

    Returns the samples ``u`` in the sample order of ``v`` (each ``v`` if it is at or above the
    start of the cut, else ``v + 2 pi``) and the cut's start. The wrap gap wins a tie; otherwise
    the first gap in sorted order wins.
    """
    s = np.sort(v)
    gaps = np.diff(s)
    wrap = float(s[0] + 2.0 * math.pi - s[-1])
    if len(gaps) == 0 or wrap >= float(gaps.max()):
        start = float(s[0])
    else:
        start = float(s[int(np.argmax(gaps)) + 1])
    return np.where(v >= start, v, v + 2.0 * math.pi), start


def _statistics(
    kind: str, values: Sequence[float], de: Sequence[float | None]
) -> tuple[float, float, float, float, float, str]:
    """Return median, IQR, min bound, max bound, slope and the slope label of one key.

    Dihedrals are measured in the largest-gap frame and their bounds clipped to [-pi, pi]
    (R3-D); a slope over more than ``MAX_SLOPE_SAMPLES`` samples is fitted on a strided subsample
    (R3-S), the gate being checked on all of them.
    """
    v = np.asarray(values, dtype=np.float64)
    if kind == "dihedral":
        v, _ = _circular_frame(v)
    q1, q3 = np.percentile(v, 25, method="linear"), np.percentile(v, 75, method="linear")
    iqr = float(q3 - q1)
    low, high = float(v.min()) - iqr, float(v.max()) + iqr
    median = float(np.median(v))
    if kind == "angle":
        low, high = max(low, 0.0), min(high, math.pi)
    elif kind == "dihedral":
        shift = -2.0 * math.pi if median > math.pi else 0.0
        median += shift
        low, high = max(low + shift, -math.pi), min(high + shift, math.pi)
    slope, label = 0.0, "insufficient"
    if len(v) >= MIN_SLOPE_SAMPLES and all(d is not None for d in de):
        d = np.asarray(de, dtype=np.float64)
        spread = float(
            np.percentile(d, 90, method="linear") - np.percentile(d, 10, method="linear")
        )
        if spread >= MIN_DE_SPREAD_EH:
            fit_v, fit_d = v, d
            if len(v) > MAX_SLOPE_SAMPLES:
                idx = (np.arange(MAX_SLOPE_SAMPLES, dtype=np.int64) * len(v)) // MAX_SLOPE_SAMPLES
                fit_v, fit_d = v[idx], d[idx]
            slope, label = float(theilslopes(fit_v, fit_d).slope), "theil_sen"
    return median, iqr, low, high, slope, label


def _check_meta(source_meta: Mapping[str, Any]) -> None:
    missing = [f for f in _SOURCE_META_FIELDS if f not in source_meta]
    if missing:
        raise ValueError(f"source_meta lacks {', '.join(missing)}")


def _mine(
    triplets: Sequence[Triplet], source_meta: Mapping[str, Any]
) -> tuple[MotifTable, list[_Skip]]:
    """Mine the table and the list of skipped triplets (the work behind ``mine``)."""
    _check_meta(source_meta)
    samples: dict[str, tuple[str, list[float], list[float | None]]] = {}
    skipped: list[_Skip] = []
    for t in sorted(triplets, key=lambda item: item.id):
        try:
            diff = diff_reactant_product(t.symbols, t.x_r, t.x_p)
        except ValueError as exc:
            skipped.append(_Skip(t.id, str(exc)))
            continue
        actives = [*diff.bonds, *diff.angles, *diff.dihedrals]
        flat_ts = np.asarray(t.x_ts, dtype=np.float64).reshape(-1)
        try:
            internals = GeodesicInternals(t.symbols, [a.primitive for a in actives])
            internals.build(flat_ts)
            values = internals.values(flat_ts)[: len(actives)]
        except CoordinateError as exc:
            skipped.append(_Skip(t.id, f"coordinates: {exc}"))
            continue
        if not bool(np.all(np.isfinite(values))):
            skipped.append(_Skip(t.id, "coordinates: non-finite value"))
            continue
        de = None if t.e_r is None or t.e_p is None else t.e_p - t.e_r
        for active, value in zip(actives, values, strict=True):
            kind = active.primitive.kind
            sample = _wrap(float(value)) if kind == "dihedral" else float(value)
            _, vs, ds = samples.setdefault(active.key, (kind, [], []))
            vs.append(sample)
            ds.append(de)
    miner = f"eta_tsopt {eta_tsopt.__version__}"
    entries = []
    for key in sorted(samples):
        primitive_kind, vs, ds = samples[key]
        median, iqr, low, high, slope, label = _statistics(primitive_kind, vs, ds)
        record = {
            "scheme": "mined",
            **{f: source_meta[f] for f in _SOURCE_META_FIELDS},
            "miner": miner,
            "n": len(vs),
            "bounds": BOUNDS_RULE,
            "slope": label,
        }
        entries.append(
            MotifEntry.model_validate(
                {
                    "motif_key": key,
                    "primitive_kind": primitive_kind,
                    "median_val": _rounded(median),
                    "iqr_val": _rounded(iqr),
                    "min_bound": _rounded(low),
                    "max_bound": _rounded(high),
                    "empirical_k_eff": None,
                    "hammond_slope": _rounded(slope),
                    "sample_count": len(vs),
                    "approved": False,
                    "provenance": [json.dumps(record, sort_keys=True)],
                }
            )
        )
    return MotifTable(entries, (), allow_synthetic=True), skipped


def mine(triplets: Sequence[Triplet], *, source_meta: Mapping[str, Any]) -> MotifTable:
    """Mine a motif table from R/TS/P triplets.

    Per triplet, ``diff_reactant_product`` gives the active primitives; a triplet it rejects
    (``ValueError``, for example no bond change) is skipped, not fatal. So is a triplet whose
    internals raise ``CoordinateError`` or give a non-finite value (R3-C, reason ``coordinates:
    ...``). Each primitive's value is read at the transition state (dihedrals wrapped to
    (-pi, pi]) and filed under its motif key. Per key, over the samples taken in sorted triplet
    order:

    * ``median_val`` is ``np.median``; ``iqr_val`` is the linear 75th minus 25th percentile;
    * the bounds are ``min - iqr`` and ``max + iqr`` (angles clipped to [0, pi]), the stated rule
      ``"rule:min-iqr,max+iqr"``;
    * a dihedral's median, IQR and bounds are measured on the circle (R3-D): the samples are cut
      at the largest gap (the wrap gap wins a tie), unwrapped past it, the median is returned to
      (-pi, pi] and the bounds are clipped to [-pi, pi]; the label stays the same rule;
    * ``hammond_slope`` is the Theil-Sen slope of value against E_P - E_R when the key has at
      least ``MIN_SLOPE_SAMPLES`` samples, all with an energy, and the 10th-90th percentile
      spread of E_P - E_R over all of them is at least ``MIN_DE_SPREAD_EH``; otherwise 0.0 and
      ``"insufficient"``. Above ``MAX_SLOPE_SAMPLES`` samples the fit runs on the samples at
      positions ``(i * n) // MAX_SLOPE_SAMPLES`` (R3-S; deterministic, label and ``n`` unchanged);
    * ``approved`` is False and ``empirical_k_eff`` is None; one ``mined`` record carries
      ``source_meta`` and the run's ``n``, ``bounds`` and ``slope``.

    Every float is rounded to ``FLOAT_DECIMALS``. The table is built with ``allow_synthetic=True``
    and no gaps: it is not the shipped table.

    Args:
        triplets: The reactions, in any order; they are mined sorted by ``id``.
        source_meta: ``dataset_doi``, ``paper_doi``, ``licence``, ``sha256``, ``command`` (a list
            of str), ``ts_kind`` and ``theory``.

    Returns:
        The mined table.

    Raises:
        ValueError: If ``source_meta`` lacks a field or a provenance field is malformed.
    """
    return _mine(triplets, source_meta)[0]


# --------------------------------------------------------------------------- CLI


def _sha256_stream(paths: Sequence[Path]) -> str:
    digest = hashlib.sha256()
    for path in paths:
        with path.open("rb") as handle:
            while block := handle.read(_BLOCK):
                digest.update(block)
    return digest.hexdigest()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m eta_tsopt.library.miner",
        description="Mine motif statistics from R/TS/P triplets.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--out", required=True, help="the table JSON to write")
    common.add_argument("--dataset-doi", required=True)
    common.add_argument("--paper-doi", required=True)
    common.add_argument("--licence", required=True)
    common.add_argument("--theory", required=True)
    common.add_argument("--ts-kind", required=True)
    common.add_argument("--min-samples", type=int, default=1, help="entries below it are left out")
    sub = parser.add_subparsers(dest="source", required=True)
    xyz = sub.add_parser("xyz", parents=[common], help="a directory of R/TS/P XYZ triplets")
    xyz.add_argument("directory")
    hdf5 = sub.add_parser("hdf5", parents=[common], help="a Transition1x-layout HDF5 file")
    hdf5.add_argument("file")
    hdf5.add_argument("--reactant-group", required=True)
    hdf5.add_argument("--ts-group", required=True)
    hdf5.add_argument("--product-group", required=True)
    hdf5.add_argument("--energy-unit", required=True, choices=_ENERGY_UNITS)
    hdf5.add_argument(
        "--energy-dataset",
        default="energy",
        help="the energy dataset in each child group (default: energy)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the miner CLI; return its exit code.

    The exit code is 0, 1 when every triplet was skipped, or 2 on an argument error. The
    ``MINER`` line counts every reaction read, reader skips included, and every skip (reader,
    diff and coordinate) in ``skipped=``. A run that read at least one triplet and skipped all of
    them writes no table, prints an error to stderr and returns 1 (R3-E).

    Args:
        argv: The arguments, default ``sys.argv[1:]``.

    Returns:
        The exit code.
    """
    args_in = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _parser().parse_args(args_in)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    if args.min_samples < 1:
        print("error: --min-samples must be >= 1", file=sys.stderr)
        return 2
    if args.source == "hdf5" and (not args.energy_dataset or "/" in args.energy_dataset):
        print(f"error: {_BAD_ENERGY_DATASET}", file=sys.stderr)
        return 2
    reader_skips: list[tuple[str, str]] = []
    if args.source == "xyz":
        directory = Path(args.directory)
        triplets = read_xyz_triplets(directory)
        files = _triplet_files(directory)
    else:
        files = [Path(args.file)]
        triplets = list(
            read_t1x_hdf5(
                args.file,
                reactant=args.reactant_group,
                transition_state=args.ts_group,
                product=args.product_group,
                energy_unit=args.energy_unit,
                skips=reader_skips,
                energy_dataset=args.energy_dataset,
            )
        )
    sha = _sha256_stream(files)
    meta = {
        "dataset_doi": args.dataset_doi,
        "paper_doi": args.paper_doi,
        "licence": args.licence,
        "sha256": sha,
        "command": ["python", "-m", "eta_tsopt.library.miner", *args_in],
        "ts_kind": args.ts_kind,
        "theory": args.theory,
    }
    table, mine_skips = _mine(triplets, meta)
    read_count = len(triplets) + len(reader_skips)
    skipped = sorted(
        [*(_Skip(i, r) for i, r in reader_skips), *mine_skips], key=lambda item: item.id
    )
    if read_count > 0 and len(skipped) == read_count:
        print(
            "error: every triplet was skipped; check the child-group names and --energy-dataset",
            file=sys.stderr,
        )
        return 1
    kept = [e for e in table.entries if e.sample_count >= args.min_samples]
    below_floor = len(table) - len(kept)
    result = MotifTable(kept, (), allow_synthetic=True)
    result.dump(args.out)
    print(
        f"MINER source={args.source} triplets={read_count} skipped={len(skipped)} "
        f"keys={len(result)} sha256={sha}"
    )
    print(f"below_floor={below_floor}")
    for skip in skipped:
        print(f"SKIPPED {skip.id}: {skip.reason}")
    return 0


__all__ = [
    "FLOAT_DECIMALS",
    "MAX_SLOPE_SAMPLES",
    "MIN_DE_SPREAD_EH",
    "MIN_SLOPE_SAMPLES",
    "Triplet",
    "main",
    "mine",
    "read_t1x_hdf5",
    "read_xyz_triplets",
]

if __name__ == "__main__":
    sys.exit(main())
