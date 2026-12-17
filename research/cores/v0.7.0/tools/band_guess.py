"""Relax the run end points and build the CI-NEB guess of one run (release-0.7.0 §5.8).

``--reactant R --product P --calc <name> --charge Q --mult M --out DIR``: each end point is
relaxed with ``GeodesicMinimizer``, then ``idpp_seed`` and ``ClimbingImageNEB()`` run between
them at ``find_ts_b1``'s defaults. Writes ``r_relaxed.xyz``, ``p_relaxed.xyz``, ``guess.xyz``
(the climbing image, else the highest interior image) and ``band.json``. Exit 1, with
``failure`` in ``band.json`` and no guess, when the relaxed end points have equal covalent graphs,
when a metal system's relaxed run diff has no ``@<M>`` token, or on a calculator
error in the relax or the band. ``band.json`` records the band's calculator error and failing row
(``band_error``, ``band_failing_image``) and each relax's (``relax_error``), with the home
directory written as ``~``; a band calculator error also writes the coordinates the failing image
was sent as ``failing_image.xyz``. No gradient cap of any kind.

It always records (R32, slice 40) into ``--out``: ``band/L0/band_final.xyz`` (every image of the
reported band), ``band/L0/peak_per_iter.xyz`` (the highest interior image of each iteration) and,
for an end point whose relaxation did not converge, ``r.relax.xyz`` or ``p.relax.xyz`` (that
relaxation's path, TJ's C9). ``band.json`` gains ``traj``: ``{stream: {path, frames}}``.

Zoom (R32, slice 43, ADR-0073 = ADR-W07): the band stays sparse (``BAND_K`` = 9 interior images)
and zooms only on an ill-defined peak. The converged level's peak is ill-defined when it is the
first or last interior image next to an original reactant or product end, or when its margin over
its higher neighbour is below ``max(0.5 x (ds_L / ds_0)^2, 0.005)`` kcal/mol. Then a zoom CI-NEB of
``BAND_K`` images runs between the peak's two neighbours, held fixed and not relaxed, seeded by arc
length along p-1, p, p+1; at most ``BAND_MAX_REFINEMENTS`` zooms run. ``band.json`` keeps L0's
profile, barrier and ``image_energies_eh``, and gains ``refinements`` (one entry per level),
``peak_ill_defined``, ``guess_level``, ``guess_image`` and ``zoom_scope``; ``n_grad_calls`` is the
total over every level. ``guess.xyz`` is the climbing image of the last converged level.

Relax-graph guard (R32, slice 44, TJ's C8): after both relaxes, each relaxed end is compared with
its input on the scoped covalent graph, every bond with neither atom the metal plus the metal's
P, N and halide bonds (metal-carbon and metal-hydrogen contacts ignored). A change stops the run
before the band: ``failure: "relax_graph_changed"``, exit 1, and ``band.json`` gains
``relax_graph_changed: {"r": ..., "p": ...}`` (``null`` when the guard passes).

End-point relaxation cap (R41, slice 44, ADR-0075): each end-point relaxation may take
``END_RELAX_MAX_STEPS`` (500) steps; a relaxation that stops at the cap is recorded as before.
"""

import argparse
import json
import math
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.cli import CALCULATORS
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.library.schema import TRANSITION_Z
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer
from eta_tsopt.opt.neb_idpp import ClimbingImageNEB, idpp_seed
from eta_tsopt.opt.objective import Objective
from eta_tsopt.traj import XYZTrajectoryRecorder, scoped
from eta_tsopt.types import Molecule
from eta_tsopt.units import HARTREE_KCAL_MOL

BAND_K = 9
"""Interior images of the first band and of every zoom (ADR-W07)."""
BAND_MAX_REFINEMENTS = 2
"""Most zoom bands one run may add (TQ6 A)."""
BAND_ILL_DEFINED_KCAL = 0.5
"""Peak margin, kcal/mol, below which the first band's peak is ill-defined (Q2 A)."""
BAND_ILL_FLOOR_KCAL = 0.005
"""Lowest threshold a zoom level may use, kcal/mol (TQ6 A)."""
END_RELAX_MAX_STEPS = 500
"""Step cap of each end-point relaxation (R41, ADR-0075); ``GeodesicMinimizer``'s default is 200."""


def read_xyz(path: Path) -> tuple[list[str], list[list[float]]]:
    """Read the symbols and positions of an XYZ file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], [[float(v) for v in r[1:4]] for r in rows]


def write_xyz(path: Path, symbols: Sequence[str], x: np.ndarray, comment: str) -> None:
    """Write one XYZ frame."""
    rows = [f"{s} {a:.10f} {b:.10f} {c:.10f}" for s, (a, b, c) in zip(symbols, x, strict=True)]
    path.write_text("\n".join([str(len(symbols)), comment, *rows]) + "\n", encoding="utf-8")


def scrub_home(text: str) -> str:
    """Return ``text`` with every occurrence of the home directory replaced by ``~``."""
    return text.replace(str(Path.home()), "~")


GUARD_METAL_PARTNERS = frozenset({"P", "N", "F", "Cl", "Br", "I"})


def scoped_graph(symbols: Sequence[str], x: object) -> frozenset[tuple[int, int]]:
    """Return the covalent graph restricted to the relax-graph guard's scope (C8)."""
    edges = covalent_graph(symbols, x)
    keep = set()
    for i, j in edges:
        metal_i = ATOMIC_NUMBERS[symbols[i]] in TRANSITION_Z
        metal_j = ATOMIC_NUMBERS[symbols[j]] in TRANSITION_Z
        if metal_i and metal_j:
            continue
        if metal_i or metal_j:
            other = symbols[j] if metal_i else symbols[i]
            if other not in GUARD_METAL_PARTNERS:
                continue
        keep.add((i, j))
    return frozenset(keep)


def relax_graph_guard(
    symbols: Sequence[str], fixture_x: object, relaxed_x: object
) -> dict[str, Any] | None:
    """Return the scoped bonds a relax formed or broke, or ``None`` when the graphs are equal.

    The result is ``{"formed": [[i, j], ...], "broken": [...], "formed_names": ["N-P", ...],
    "broken_names": [...]}``, each list sorted.
    """
    before = scoped_graph(symbols, fixture_x)
    after = scoped_graph(symbols, relaxed_x)
    if before == after:
        return None
    formed, broken = sorted(after - before), sorted(before - after)

    def names(pairs: list[tuple[int, int]]) -> list[str]:
        return ["-".join(sorted((symbols[i], symbols[j]))) for i, j in pairs]

    return {
        "formed": [list(e) for e in formed],
        "broken": [list(e) for e in broken],
        "formed_names": names(formed),
        "broken_names": names(broken),
    }


def mean_spacing(path: np.ndarray) -> float:
    """Return the mean 3N Cartesian distance, Angstrom, between adjacent rows of a band."""
    rows = np.asarray(path, dtype=float)
    return float(np.mean(np.linalg.norm(np.diff(rows, axis=0), axis=1)))


def ill_threshold_kcal(spacing: float, spacing0: float) -> float:
    """Return ``max(0.5 (ds_L / ds_0)^2, 0.005)`` kcal/mol for a level of spacing ``spacing``."""
    ratio = spacing / spacing0 if spacing0 > 0 else 1.0
    return max(BAND_ILL_DEFINED_KCAL * ratio * ratio, BAND_ILL_FLOOR_KCAL)


def peak_test(
    path: np.ndarray,
    energies_eh: Sequence[float],
    original_ends: Sequence[bool],
    spacing0: float,
) -> dict[str, Any]:
    """Test the peak of a converged band of rows ``0..K+1``; see the module docstring.

    Returns ``peak_image``, ``peak_minus_neighbour_kcal``, ``d_peak_neighbour_ang``,
    ``spacing_ang``, ``threshold_kcal``, ``edge`` and ``ill_defined``.
    A tie for the peak goes to the lower row.
    """
    energies = np.asarray(energies_eh, dtype=float)
    rows = np.asarray(path, dtype=float)
    k = len(energies) - 2
    peak = 1 + int(np.argmax(energies[1 : k + 1]))
    higher = peak - 1 if energies[peak - 1] >= energies[peak + 1] else peak + 1
    margin = float(energies[peak] - energies[higher]) * HARTREE_KCAL_MOL
    spacing = mean_spacing(rows)
    threshold = ill_threshold_kcal(spacing, spacing0)
    edge = (peak == 1 and bool(original_ends[0])) or (peak == k and bool(original_ends[1]))
    return {
        "peak_image": peak,
        "peak_minus_neighbour_kcal": margin,
        "d_peak_neighbour_ang": float(np.linalg.norm(rows[peak] - rows[higher])),
        "spacing_ang": spacing,
        "threshold_kcal": threshold,
        "edge": edge,
        "ill_defined": bool(edge or margin < threshold),
    }


def arc_seed(lo: np.ndarray, mid: np.ndarray, hi: np.ndarray, k: int = BAND_K) -> np.ndarray:
    """Return ``k + 2`` rows at equal arc length along ``lo -> mid -> hi``; the ends are exact."""
    a, b = float(np.linalg.norm(mid - lo)), float(np.linalg.norm(hi - mid))
    rows = np.empty((k + 2, lo.size))
    for i in range(k + 2):
        s = i * (a + b) / (k + 1)
        if s <= a:
            t = 0.0 if a == 0 else s / a
            rows[i] = lo + t * (mid - lo)
        else:
            t = 1.0 if b == 0 else (s - a) / b
            rows[i] = mid + min(t, 1.0) * (hi - mid)
    rows[0], rows[-1] = lo, hi
    return rows


def _finite(values: Sequence[float]) -> list[float | None]:
    return [float(v) if math.isfinite(v) else None for v in values]


def run_band(
    reactant: Path,
    product: Path,
    calculator: CalculatorProtocol,
    charge: int,
    mult: int,
    out: Path,
) -> int:
    """Relax, band and write the outputs under ``out``; return the exit code."""
    started = time.perf_counter()
    symbols, x_r = read_xyz(reactant)
    symbols_p, x_p = read_xyz(product)
    if symbols != symbols_p:
        raise ValueError("reactant and product differ in atom order")
    out.mkdir(parents=True, exist_ok=True)
    recorder = XYZTrajectoryRecorder(out, symbols)
    template = Molecule(symbols=symbols, coordinates=x_r, charge=charge, spin_multiplicity=mult)

    ends: dict[str, np.ndarray] = {}
    relaxed: dict[str, bool] = {}
    relax_grad_calls: dict[str, int | None] = {"r": None, "p": None}  # None: relax not run
    relax_errors: dict[str, str | None] = {"r": None, "p": None}
    calculator_failed = False
    for name, start in (("r", x_r), ("p", x_p)):
        minimizer = GeodesicMinimizer(
            GeodesicInternals(symbols),
            fmax=FMAX_PHYSICAL,
            max_steps=END_RELAX_MAX_STEPS,
            recorder=scoped(recorder, name),
        )
        result = minimizer.minimize(Objective(calculator, template), np.ravel(start))
        ends[name], relaxed[name] = result.x, bool(result.converged)
        relax_grad_calls[name] = int(result.n_grad_calls)
        if result.diagnostics["stop_reason"] == "calculator_error":
            calculator_failed = True
            relax_errors[name] = scrub_home(str(result.diagnostics["error"]))
        write_xyz(out / f"{name}_relaxed.xyz", symbols, result.x.reshape(-1, 3), f"{name}_relaxed")

    record: dict[str, Any] = {
        "relax_converged": relaxed,
        "relax_grad_calls": relax_grad_calls,
        "converged": None,
        "n_grad_calls": 0,
        "image_energies_eh": [],
        "charge": charge,
        "multiplicity": mult,
        "run_diff": None,
        "failure": None,
        "band_error": None,
        "band_failing_image": None,
        "relax_error": relax_errors if calculator_failed else None,
        "relax_graph_changed": None,
        "refinements": [],
        "peak_ill_defined": None,
        "guess_level": None,
        "guess_image": None,
        "zoom_scope": "local",
        "traj": {},
    }

    def finish() -> int:
        record["wall_s"] = round(time.perf_counter() - started, 3)
        record["traj"] = recorder.manifest()
        text = json.dumps(record, sort_keys=True, indent=1, allow_nan=False) + "\n"
        (out / "band.json").write_text(text, encoding="utf-8")
        return 0 if record["failure"] is None else 1

    if calculator_failed:
        record["failure"] = "calculator_error"
        return finish()
    inputs = {"r": np.asarray(x_r, dtype=float), "p": np.asarray(x_p, dtype=float)}
    changed = {
        name: relax_graph_guard(symbols, inputs[name].reshape(-1, 3), ends[name].reshape(-1, 3))
        for name in ("r", "p")
    }
    if any(changed.values()):
        record["relax_graph_changed"] = changed
        record["failure"] = "relax_graph_changed"
        return finish()
    graphs = [covalent_graph(symbols, ends[name].reshape(-1, 3)) for name in ("r", "p")]
    if graphs[0] == graphs[1]:
        record["failure"] = "endpoints_same_graph"
        return finish()
    diff = diff_reactant_product(symbols, ends["r"], ends["p"])
    primitives = diff.bonds + diff.angles + diff.dihedrals
    record["run_diff"] = {
        "bonds": [
            {"atoms": list(b.primitive.atoms), "action": b.action, "key": b.key} for b in diff.bonds
        ],
        "keys": [p.key for p in primitives],
    }
    metal = any(ATOMIC_NUMBERS[s] in TRANSITION_Z for s in symbols)
    if metal and not any("@" in p.key for p in primitives):
        record["failure"] = "no_context"
        return finish()

    seed = idpp_seed(ends["r"], ends["p"])
    path: np.ndarray = seed.path
    parent: tuple[int, int] | None = None  # (level, peak row) the next zoom is cut from
    original = [True, True]
    levels: list[Any] = []  # the NEBResult of each level run
    refinements: list[dict[str, Any]] = []
    spacing0 = 0.0
    n_total = 0
    level = 0
    while True:
        neb = ClimbingImageNEB(recorder=scoped(recorder, f"band/L{level}", "/"))
        band = neb.optimize(calculator, template, path)
        n_total += int(band.n_grad_calls)
        levels.append(band)
        failed = band.stop_reason == "calculator_error"
        if level == 0 and not failed:
            spacing0 = mean_spacing(band.path)
        entry: dict[str, Any] = {
            "level": level,
            "parent_level": None if parent is None else parent[0],
            "parent_images": None if parent is None else [parent[1] - 1, parent[1] + 1],
            "original_ends": list(original),
            "K": int(band.path.shape[0]) - 2,
            "converged": bool(band.converged),
            "stop_reason": band.stop_reason,
            "n_iter": int(band.n_iter),
            "n_grad_calls": int(band.n_grad_calls),
            "spacing_ang": None,
            "threshold_kcal": None,
            "peak_image": None,
            "peak_minus_neighbour_kcal": None,
            "d_peak_neighbour_ang": None,
            "edge": None,
            "ill_defined": None,
            "image_energies_eh": _finite(band.energies_eh),
            "band_error": None,
            "failing_image": None,
        }
        refinements.append(entry)
        if level == 0:
            record["converged"] = bool(band.converged)
            record["n_grad_calls"] = int(band.n_grad_calls)
            record["image_energies_eh"] = entry["image_energies_eh"]
        if failed:
            entry["band_error"] = None if band.error is None else scrub_home(band.error)
            entry["failing_image"] = None if band.failing_image is None else int(band.failing_image)
            if level == 0:
                record["failure"] = "calculator_error"
                record["band_error"] = entry["band_error"]
                record["band_failing_image"] = entry["failing_image"]
                if band.failing_coords is not None:
                    failing = np.asarray(band.failing_coords).reshape(-1, 3)
                    comment = f"failing image={band.failing_image}"
                    write_xyz(out / "failing_image.xyz", symbols, failing, comment)
            break
        entry["spacing_ang"] = mean_spacing(band.path)
        entry["threshold_kcal"] = ill_threshold_kcal(entry["spacing_ang"], spacing0)
        if not band.converged:
            break
        entry.update(peak_test(band.path, band.energies_eh, original, spacing0))
        if not entry["ill_defined"] or level >= BAND_MAX_REFINEMENTS:
            break
        p = int(entry["peak_image"])
        last = int(band.path.shape[0]) - 1
        path = arc_seed(band.path[p - 1], band.path[p], band.path[p + 1])
        original = [original[0] and p - 1 == 0, original[1] and p + 1 == last]
        parent = (level, p)
        level += 1
    record["n_grad_calls"] = n_total
    record["refinements"] = refinements
    if record["failure"] is not None:
        return finish()
    tested = [e for e in refinements if e["ill_defined"] is not None]
    record["peak_ill_defined"] = tested[-1]["ill_defined"] if tested else None
    converged_levels = [i for i, b in enumerate(levels) if b.converged]
    hand = converged_levels[-1] if converged_levels else 0
    band = levels[hand]

    # The image find_ts_b1 hands its P-RFO.
    interior = band.energies_eh[1:-1]
    if band.climbing_index is not None:
        row = band.climbing_index
    elif np.any(np.isfinite(interior)):
        row = 1 + int(np.nanargmax(interior))
    else:
        row = 1 + (band.path.shape[0] - 2) // 2
    record["guess_level"], record["guess_image"] = hand, int(row)
    comment = f"guess level={hand} image={row}"
    write_xyz(out / "guess.xyz", symbols, band.path[row].reshape(-1, 3), comment)
    return finish()


def main(argv: Sequence[str] | None = None) -> int:
    """Run the band for the command line and return its exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--reactant", type=Path, required=True)
    parser.add_argument("--product", type=Path, required=True)
    parser.add_argument("--calc", required=True, choices=sorted(CALCULATORS))
    parser.add_argument("--charge", type=int, required=True)
    parser.add_argument("--mult", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    return run_band(
        args.reactant,
        args.product,
        CALCULATORS[args.calc].factory(),
        args.charge,
        args.mult,
        args.out,
    )


if __name__ == "__main__":
    sys.exit(main())
