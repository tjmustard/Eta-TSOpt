"""The command line: ``route`` and ``learned review``/``merge`` (mission release-0.6.0, 5.9).

``route`` searches for a transition state from XYZ files and writes only into its ``--out``
directory. ``learned`` is the person's approval step for the candidates that ``route`` stages.

Exit codes: 0 for success; 1 for an unverified search, a refused merge or a skipped write; 2 for a
bad argument or file, before any calculator call.

Units: Angstrom, Hartree.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np

from eta_tsopt.calculators.analytical import LEPSCalculator
from eta_tsopt.calculators.xtb_cli import XTBCliCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.library.cores import CoreTable
from eta_tsopt.library.overlay import merge_candidates, review
from eta_tsopt.router.universal import UniversalTSRouter
from eta_tsopt.types import InternalPrimitive, Molecule, TSResult

_STAGING_NAME: Final = "learned_candidates.json"
_ACTIVE: Final = re.compile(r"(bond|angle|dihedral):([0-9]+(?:-[0-9]+)*)")
_LOCK_NOTE: Final = (
    "Writing a file leaves an empty <path>.lock beside it. It is reused and never removed."
)
_FIRST_REVIEW: Final = "omit --learned before the first merge"


@dataclass(frozen=True)
class _Backend:
    """One ``--calc`` choice."""

    factory: Callable[[], Any]
    theory: str
    n_atoms: int | None = None  # the only atom count the surface takes


CALCULATORS: dict[str, _Backend] = {
    "xtb": _Backend(XTBCliCalculator, "GFN2-xTB"),
    "leps": _Backend(LEPSCalculator, "LEPS", n_atoms=3),
}


def _read_xyz(path: str) -> tuple[list[str], list[list[float]]]:
    """Read a one-frame XYZ file: count, comment, then ``symbol x y z`` lines in Angstrom.

    Raises:
        ValueError: If the file is missing or not of that form.
    """
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        count = int(lines[0])
        rows = [line.split() for line in lines[2 : 2 + count]]
        if count < 1 or len(rows) != count or any(line.strip() for line in lines[2 + count :]):
            raise ValueError(f"expected {count} atom lines")
        if any(len(row) != 4 for row in rows):
            raise ValueError("an atom line is 'symbol x y z'")
        return [row[0] for row in rows], [[float(v) for v in row[1:]] for row in rows]
    except (OSError, ValueError, IndexError) as exc:
        raise ValueError(f"cannot read XYZ file {path}: {exc}") from exc


def _write_xyz(path: Path, molecule: Molecule, comment: str) -> None:
    rows = [
        f"{symbol} {x:.10f} {y:.10f} {z:.10f}"
        for symbol, (x, y, z) in zip(molecule.symbols, molecule.coordinates, strict=True)
    ]
    path.write_text("\n".join([str(molecule.n_atoms), comment, *rows]) + "\n", encoding="utf-8")


def _parse_active(specs: Sequence[str]) -> list[InternalPrimitive]:
    """Parse ``--active`` values, each comma-separated ``kind:i-j[-k[-l]]``, 0-based."""
    primitives = []
    for item in (item for spec in specs for item in spec.split(",")):
        found = _ACTIVE.fullmatch(item)
        if found is None:
            raise ValueError(f"malformed --active item {item!r}")
        atoms = tuple(int(i) for i in found[2].split("-"))
        primitives.append(InternalPrimitive(kind=found[1], atoms=atoms, weight=1.0))
    return primitives


def _plain(value: Any) -> Any:
    """Return ``value`` as JSON-plain Python, with a non-finite float as ``None``."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    if isinstance(value, np.ndarray | np.generic):
        return _plain(value.tolist())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _write_result(out: Path, result: TSResult) -> None:
    comment = (
        f"tier={result.tier_used} converged={result.converged} irc={result.irc_verified} "
        f"energy_ha={result.energy_ha}"
    )
    _write_xyz(out / "ts.xyz", result.ts_molecule, comment)
    document = _plain(result.model_dump(mode="python"))
    text = json.dumps(document, sort_keys=True, indent=1, allow_nan=False) + "\n"
    (out / "result.json").write_text(text, encoding="utf-8")


def _search(args: argparse.Namespace) -> TSResult:
    """Check every argument, then route; ``--out`` exists afterwards.

    Raises:
        ValueError: On a bad argument or file, before any calculator call.
        OSError: If ``--out`` cannot be used.
    """
    out = Path(args.out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"--out must not exist or be an empty directory: {out}")

    symbols, coordinates = _read_xyz(args.guess)
    ends: dict[str, list[list[float]] | None] = {}
    for name in ("reactant", "product"):
        path = getattr(args, name)
        ends[name] = None
        if path is not None:
            other, ends[name] = _read_xyz(path)
            if other != symbols:
                raise ValueError(f"--{name} and --guess have different element sequences")
    backend = CALCULATORS[args.calc]
    if backend.n_atoms is not None and len(symbols) != backend.n_atoms:
        raise ValueError(f"--calc {args.calc} takes {backend.n_atoms} atoms, got {len(symbols)}")
    molecule = Molecule(
        symbols=symbols,
        coordinates=coordinates,
        charge=args.charge,
        spin_multiplicity=args.mult,
    )
    actives = None if args.active is None else _parse_active(args.active)
    router = UniversalTSRouter(
        cores=CoreTable.empty() if args.no_cores else None,
        theory=backend.theory,
        irc=not args.no_irc,
        irc_mode=args.irc_mode,
        max_grad_calls=args.max_grad_calls,
        learned_staging_path=None if args.no_stage else out / _STAGING_NAME,
    )
    try:
        calculator = backend.factory()
    except CalculatorUnavailableError as exc:  # a bad invocation: exit 2
        raise ValueError(str(exc)) from exc

    # The router stages into --out, so it exists before the search. Parents are not made.
    created = not out.exists()
    out.mkdir(exist_ok=True)
    try:
        return router.route(
            molecule,
            calculator,
            reactant=ends["reactant"],
            product=ends["product"],
            active_primitives=actives,
        )
    except ValueError:
        if created:
            out.rmdir()
        raise


def _route(args: argparse.Namespace) -> int:
    try:
        result = _search(args)
    except (ValueError, OSError) as exc:
        print(f"route: {exc}", file=sys.stderr)
        return 2
    _write_result(Path(args.out), result)
    match = result.diagnostics["irc"]["irc_reaction_match"]
    suffix = f" match={match}" if isinstance(match, bool) else ""
    print(
        f"ROUTE tier={result.tier_used} converged={result.converged} irc={result.irc_verified} "
        f"grad={result.n_grad_calls} hess={result.n_hess_calls} "
        f"learned={result.diagnostics['learned']}{suffix}"
    )
    return 0 if result.converged and (result.irc_verified or args.no_irc) and match is not False else 1  # fmt: skip  # noqa: E501


def _review(args: argparse.Namespace) -> int:
    try:
        lines = review(args.candidates, args.learned)
    except ValueError as exc:
        message = str(exc)
        if args.learned is not None and message == f"no such file: {Path(args.learned)}":
            message += f" ({_FIRST_REVIEW})"
        print(f"learned review: {message}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return 0


def _merge(args: argparse.Namespace) -> int:
    accept = args.accept if args.accept == "all" else set(args.accept.split(","))
    if not Path(args.candidates).is_file():
        print(f"learned merge: no such file: {args.candidates}", file=sys.stderr)
        return 2
    try:
        outcome = merge_candidates(args.candidates, args.into, accept)
    except ValueError as exc:
        print(f"learned merge: {exc}", file=sys.stderr)
        return 2
    if outcome.status == "merged":
        print(f"MERGED n={outcome.n_merged} keys={len(outcome.keys)} remaining={outcome.remaining}")
        return 0
    if outcome.status == "refused":
        for candidate_id, reason in outcome.refused:
            print(f"REFUSED {candidate_id} {reason}")
    else:
        print(f"SKIPPED {outcome.status}")
    return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m eta_tsopt")
    commands = parser.add_subparsers(dest="command", required=True)

    route = commands.add_parser("route", help="search for a transition state")
    route.add_argument("--guess", required=True, help="XYZ file of the starting geometry")
    route.add_argument("--reactant", help="XYZ file; with --product")
    route.add_argument("--product", help="XYZ file; with --reactant")
    route.add_argument(
        "--active",
        action="append",
        help="reacting primitives, 0-based, comma-separated: bond:i-j, angle:i-j-k, "
        "dihedral:i-j-k-l; may repeat",
    )
    route.add_argument("--calc", required=True, choices=sorted(CALCULATORS))
    route.add_argument("--charge", required=True, type=int)
    route.add_argument("--mult", required=True, type=int, help="spin multiplicity")
    route.add_argument("--irc-mode", choices=("frequencies", "eigenvalues"), default="frequencies")
    route.add_argument("--no-irc", action="store_true", help="skip the IRC check")
    route.add_argument("--no-cores", action="store_true", help="use no core templates")
    route.add_argument(
        "--no-stage", action="store_true", help=f"do not write {_STAGING_NAME} into --out"
    )
    route.add_argument("--max-grad-calls", type=int)
    route.add_argument("--out", required=True, help="new or empty output directory")
    route.set_defaults(run=_route)

    learned = commands.add_parser(
        "learned", help="review and merge staged candidates", description=_LOCK_NOTE
    )
    actions = learned.add_subparsers(dest="action", required=True)
    shown = actions.add_parser("review", help="print the staged candidates; write nothing")
    shown.add_argument("candidates")
    shown.add_argument(
        "--learned",
        help=f"learned table to compare with; it must exist, so {_FIRST_REVIEW}",
    )
    shown.set_defaults(run=_review)
    merge = actions.add_parser(
        "merge", help="move accepted candidates into a learned table", description=_LOCK_NOTE
    )
    merge.add_argument("candidates")
    merge.add_argument("--into", required=True, help="learned table; created if missing")
    merge.add_argument("--accept", required=True, help="candidate ids, comma-separated, or 'all'")
    merge.set_defaults(run=_merge)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command and return its exit code."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:  # argparse: 2 on an error, 0 after --help
        return int(exc.code or 0)
    run: Callable[[argparse.Namespace], int] = args.run
    return run(args)
