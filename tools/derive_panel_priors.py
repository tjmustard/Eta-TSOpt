"""Turn verified panel runs into candidate ``computed`` motif priors (release-0.7.0, slice 11).

Run it from the repository root::

    python -I tools/derive_panel_priors.py --runs "<glob of run.json paths>" --out <candidates.json>

Each match of ``--runs`` is a run directory (or its ``run.json``) written by
``research/cores/v0.7.0/tools/run_metal.py``: ``run.json``, ``verdict.json`` and ``route/``. A run
is used only when its ``verdict.json`` says ``PASS``; every other run prints
``SKIP <run> reason=<reason>``.

Keys and primitive atoms come from the run's key fixture (``r_key.xyz`` and ``p_key.xyz``, which
sit beside the ``r_run.xyz`` that ``run.json`` names, or are named by ``fixture.key_reactant`` and
``fixture.key_product``) through ``diff_reactant_product``, never from a run geometry. Each
primitive is measured on ``route/ts.xyz`` with ``GeodesicInternals``; the fixtures share one atom
order with the run. Observations are grouped by motif key and the statistics are the miner's own
(``miner._statistics``), rounded to 6 decimals. ``hammond_slope`` is 0.0 with the label
``insufficient``: a panel records no reaction energies.

The output is a motif table of ``computed`` entries (every one ``approved=false``). A key with
fewer than ``MIN_SHIPPED_COMPUTED_SAMPLES`` observations becomes the gap ``below_floor: n=<n>``; a
key whose IQR is 0 at 6 decimals becomes the gap ``degenerate_panel: n=<n> iqr=0`` (F14). The
output is byte-deterministic and holds repository-relative paths only; a home path anywhere in it
is a refusal.

``--root`` (default: the repository root) is the directory the recorded paths are relative to; the
tests point it at a ``tmp_path``.

Exit codes: 0 written, 1 refused (nothing written), 2 bad arguments.
"""

import argparse
import glob
import hashlib
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CoordinateError
from eta_tsopt.library.matcher import ActivePrimitive, diff_reactant_product
from eta_tsopt.library.miner import BOUNDS_RULE, _read_xyz, _rounded, _statistics, _wrap
from eta_tsopt.library.schema import (
    COMPUTED_DERIVER,
    MIN_SHIPPED_COMPUTED_SAMPLES,
    MotifEntry,
    MotifTable,
)

_ROOT = Path(__file__).resolve().parents[1]
_HOME_PARTS: Final = ("/home/", "/Users/", "/root/", "~/", "$HOME", "${HOME}")
_BLOCK = 1 << 20
STATS_RULE: Final = "eta_tsopt.library.miner._statistics"
"""The ``stats_rule`` of a ``computed`` record: the one function that gives the statistics."""


def sha256_of(path: Path) -> str:
    """Return the sha256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(_BLOCK):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class Observation:
    """One primitive of one run: its key, kind, atoms and value on the TS."""

    key: str
    kind: str
    atoms: tuple[int, ...]
    value: float


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def key_fixture(run: dict[str, Any], root: Path) -> tuple[Path, Path]:
    """Return the key fixture files (reactant, product) of a run.

    Raises:
        ValueError: If ``run.json`` names no fixture.
    """
    fixture = run.get("fixture")
    if not isinstance(fixture, dict):
        raise ValueError("no_fixture")
    if "key_reactant" in fixture and "key_product" in fixture:
        return root / str(fixture["key_reactant"]), root / str(fixture["key_product"])
    reactant = fixture.get("reactant")
    if not isinstance(reactant, str):
        raise ValueError("no_fixture")
    folder = (root / reactant).parent
    return folder / "r_key.xyz", folder / "p_key.xyz"


def measure_run(root: Path, run_dir: Path) -> list[Observation]:
    """Return every active primitive of a run, measured on its ``route/ts.xyz``.

    The primitives and their keys come from the key fixture, the values from the TS.

    Raises:
        OSError: If a file cannot be read.
        ValueError: With a short reason (``no_fixture``, ``atom_order``, ``key_fixture``,
            ``coordinates``) if the run cannot be measured.
    """
    run = _read_json(run_dir / "run.json")
    r_key, p_key = key_fixture(run, root)
    symbols, x_r, _ = _read_xyz(r_key)
    other, x_p, _ = _read_xyz(p_key)
    ts_symbols, x_ts, _ = _read_xyz(run_dir / "route" / "ts.xyz")
    if symbols != other or symbols != ts_symbols:
        raise ValueError("atom_order")
    try:
        diff = diff_reactant_product(symbols, x_r, x_p)
    except ValueError as exc:
        raise ValueError("key_fixture") from exc
    actives: list[ActivePrimitive] = [*diff.bonds, *diff.angles, *diff.dihedrals]
    flat = np.asarray(x_ts, dtype=np.float64).reshape(-1)
    try:
        internals = GeodesicInternals(symbols, [a.primitive for a in actives])
        internals.build(flat)
        values = internals.values(flat)[: len(actives)]
    except CoordinateError as exc:
        raise ValueError("coordinates") from exc
    if not bool(np.all(np.isfinite(values))):
        raise ValueError("coordinates")
    out = []
    for active, value in zip(actives, values, strict=True):
        kind = active.primitive.kind
        out.append(
            Observation(
                active.key,
                kind,
                tuple(int(i) for i in active.primitive.atoms),
                _wrap(float(value)) if kind == "dihedral" else float(value),
            )
        )
    return out


def _snapshot_sha(run: dict[str, Any]) -> str:
    return Path(str(run.get("snapshot", ""))).stem


def _local(text: str) -> bool:
    return any(part in text for part in _HOME_PARTS)


def _run_dirs(pattern: str) -> list[Path]:
    found = []
    for match in sorted(glob.glob(pattern, recursive=True)):
        path = Path(match)
        found.append(path.parent if path.name == "run.json" else path)
    return sorted(set(found))


def derive(root: Path, runs: Sequence[Path]) -> tuple[MotifTable, list[str], str]:
    """Derive the candidate table from run directories.

    Returns:
        The table, its ``SKIP`` lines and the ``DERIVE`` summary line.

    Raises:
        ValueError: ``REFUSED ...`` text, if a key's runs disagree on a field it records or a
            home path would be written.
    """
    skips: list[str] = []
    groups: dict[str, dict[str, Any]] = {}
    used = 0
    for run_dir in runs:
        shown = os.path.relpath(run_dir, root).replace(os.sep, "/")
        try:
            verdict = _read_json(run_dir / "verdict.json")
        except (OSError, ValueError):
            skips.append(f"SKIP {shown} reason=no_verdict")
            continue
        if not isinstance(verdict, dict) or verdict.get("verdict") != "PASS":
            reason = verdict.get("reason") if isinstance(verdict, dict) else None
            skips.append(f"SKIP {shown} reason={reason or 'not_pass'}")
            continue
        try:
            run = _read_json(run_dir / "run.json")
            observed = measure_run(root, run_dir)
            ts_sha = sha256_of(run_dir / "route" / "ts.xyz")
            result_sha = sha256_of(run_dir / "route" / "result.json")
        except OSError:
            skips.append(f"SKIP {shown} reason=missing_file")
            continue
        except ValueError as exc:
            skips.append(f"SKIP {shown} reason={exc}")
            continue
        used += 1
        state = {
            "charge": run.get("charge"),
            "multiplicity": run.get("multiplicity"),
            "snapshot": _snapshot_sha(run),
            "xtb_version": run.get("xtb_version"),
            "eta_tsopt_version": run.get("eta_tsopt_version"),
        }
        for obs in observed:
            group = groups.setdefault(obs.key, {"kind": obs.kind, "state": state, "rows": []})
            for field, value in state.items():
                if group["state"][field] != value:
                    raise ValueError(f"REFUSED key={obs.key} {field} differs across runs")
            group["rows"].append(
                (
                    obs,
                    {
                        "run_dir": shown,
                        "ts_sha256": ts_sha,
                        "result_sha256": result_sha,
                        "atoms": list(obs.atoms),
                        "kind": obs.kind,
                    },
                )
            )
    entries: list[MotifEntry] = []
    gaps: list[dict[str, str]] = []
    for key in sorted(groups):
        group = groups[key]
        rows = sorted(group["rows"], key=lambda r: (r[1]["run_dir"], r[1]["atoms"]))
        values = [r[0].value for r in rows]
        n = len(rows)
        kind = group["kind"]
        median, iqr, low, high, _, _ = _statistics(kind, values, [None] * n)
        if n < MIN_SHIPPED_COMPUTED_SAMPLES:
            gaps.append({"key": key, "kind": kind, "reason": f"below_floor: n={n}"})
            continue
        if _rounded(iqr) == 0.0:
            gaps.append({"key": key, "kind": kind, "reason": f"degenerate_panel: n={n} iqr=0"})
            continue
        state = group["state"]
        record = {
            "scheme": "computed",
            "theory": "GFN2-xTB",
            "calculator": "xtb",
            "xtb_version": state["xtb_version"],
            "eta_tsopt_version": state["eta_tsopt_version"],
            "deriver": COMPUTED_DERIVER,
            "charge": state["charge"],
            "multiplicity": state["multiplicity"],
            "n": n,
            "stats_rule": STATS_RULE,
            "bounds_rule": BOUNDS_RULE,
            "slope": "insufficient",
            "snapshot": state["snapshot"],
            "observations": [r[1] for r in rows],
        }
        entries.append(
            MotifEntry.model_validate(
                {
                    "motif_key": key,
                    "primitive_kind": kind,
                    "median_val": _rounded(median),
                    "iqr_val": _rounded(iqr),
                    "min_bound": _rounded(low),
                    "max_bound": _rounded(high),
                    "empirical_k_eff": None,
                    "hammond_slope": 0.0,
                    "sample_count": n,
                    "approved": False,
                    "provenance": [json.dumps(record, sort_keys=True)],
                }
            )
        )
    table = MotifTable(entries, gaps)
    if _local(table.to_json()):
        raise ValueError("REFUSED local=a home path in the output")
    summary = (
        f"DERIVE runs={used} skipped={len(skips)} keys={len(groups)} "
        f"entries={len(entries)} gaps={len(gaps)}"
    )
    return table, skips, summary


def main(argv: Sequence[str] | None = None) -> int:
    """Run the deriver; return the process exit code."""
    parser = argparse.ArgumentParser(prog="derive_panel_priors.py", description=__doc__)
    parser.add_argument("--runs", required=True, help="a glob of run directories or run.json paths")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--root", type=Path, default=_ROOT)
    try:
        args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    root = args.root.resolve()
    runs = [r.resolve() for r in _run_dirs(args.runs)]
    outside = [r for r in runs if root != r and root not in r.parents]
    if outside:
        print(f"REFUSED run={outside[0].name} outside the root")
        return 1
    try:
        table, skips, summary = derive(root, runs)
    except (OSError, ValueError) as exc:
        print(str(exc) if str(exc).startswith("REFUSED") else f"REFUSED derive={exc}")
        return 1
    scratch = args.out.with_name(args.out.name + ".derive-tmp")
    table.dump(scratch)
    os.replace(scratch, args.out)
    for line in skips:
        print(line)
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
