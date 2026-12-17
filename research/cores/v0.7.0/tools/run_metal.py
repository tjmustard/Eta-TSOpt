"""Record, drive and judge one metal run: band, then ``route`` (release-0.7.0 §5.8, §5.12).

``(--rxn RXN --sub SUB [--sub SUB ...] | --heldout FAMILY) [--root DIR]``. Each run writes
``run.json`` first, runs ``band_guess.py``, then ``eta_tsopt route`` on the pre-v0.7.0 priors
snapshot, then ``spin_check.py`` for Ni, and writes ``verdict.json`` and one ``RUN`` line.

One attempt each: a run directory that holds ``run.json`` is refused (exit 2) before anything
runs. The PASS rule is fixed in :func:`judge`. Exit 0 iff every run was judged. No gradient, step
or wall cap.
"""

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import eta_tsopt
from eta_tsopt.calculators.xtb_cli import resolve_binary
from eta_tsopt.library.snapshots import logical_name, snapshot_file, snapshot_status

REPO: Final = Path(__file__).resolve().parents[4]
DEFAULT_ROOT: Final = Path("research/cores/v0.7.0")
TOOLS: Final = DEFAULT_ROOT / "tools"
PRE_V070_SNAPSHOT: Final = "688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad"
SNAPSHOT: Final = logical_name(PRE_V070_SNAPSHOT)
"""The name a record keeps; the run reads ``snapshot_file(PRE_V070_SNAPSHOT)`` (local-only)."""
SOFT_MODE_OVERLAP_MAX: Final = 0.30
"""TJ's R23 rule on Pd (R31, R32): a soft mode that overlaps a forming or breaking stretch by this
much or more, at the returned saddle, fails the run (``soft_mode_along_active``)."""


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return document if isinstance(document, dict) else None


def _write_json(path: Path, document: dict[str, Any], mode: str = "w") -> None:
    with path.open(mode, encoding="utf-8") as handle:
        handle.write(json.dumps(document, sort_keys=True, indent=1) + "\n")


def _xtb_version_line() -> str:
    """Return the ``xtb version`` line of the binary the runs use (``ETA_TSOPT_XTB``)."""
    completed = subprocess.run(
        [str(resolve_binary(None)), "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    for line in completed.stdout.splitlines():
        if "xtb version" in line:
            return line.strip(" *")
    raise ValueError("xtb --version printed no version")


def _returned_check(result: dict[str, Any]) -> dict[str, Any] | None:
    """Return the check record of the returned stage: the last with ``test_failed`` null."""
    checks = result.get("diagnostics", {}).get("checks")
    if not isinstance(checks, list):
        return None
    clean = [c for c in checks if isinstance(c, dict) and c.get("test_failed") is None]
    return clean[-1] if clean else None


def soft_mode_max_overlap(result: dict[str, Any]) -> float | None:
    """Return the largest soft-mode overlap of the returned check record, or ``None``."""
    record = _returned_check(result)
    if record is None:
        return None
    values = [
        float(row[2])
        for mode in record.get("soft_mode_overlaps") or []
        for row in mode.get("active") or []
    ]
    return max(values) if values else None


def _rounded(value: float | None) -> float | None:
    return None if value is None else round(value, 6)


def checks_summary(result: dict[str, Any]) -> str:
    """Return ``<stage>:<test_failed|pass>`` per check record, joined by ``,`` (or ``none``)."""
    checks = result.get("diagnostics", {}).get("checks")
    if not isinstance(checks, list):
        return "none"
    items = [f"{c.get('stage')}:{c.get('test_failed') or 'pass'}" for c in checks]
    return ",".join(items) or "none"


def judge(
    band_failure: str | None,
    route_exit: int | None,
    result: dict[str, Any],
    spin: list[int] | None,
) -> str | None:
    """Return the first reason a run fails, or ``None`` for PASS (mission §5.8, fixed).

    ``spin`` is the ``lower`` multiplicity of every ``SPIN`` line of a Ni run (empty if there is
    none), or ``None`` for another metal.
    """
    if band_failure is not None:
        return f"band:{band_failure}"
    if route_exit != 0:
        return f"route_exit_{route_exit}"
    irc = result.get("diagnostics", {}).get("irc", {})
    if result.get("converged") is not True:
        return "not_converged"
    if result.get("irc_verified") is not True:
        return "irc_not_verified"
    if irc.get("irc_reaction_match") is not True:
        return "reaction_mismatch"
    if irc.get("n_below_cutoff") != 1:
        return f"n_below_cutoff_{irc.get('n_below_cutoff')}"
    if _returned_check(result) is None:
        return "check_record_missing"
    overlap = soft_mode_max_overlap(result)
    if overlap is not None and overlap >= SOFT_MODE_OVERLAP_MAX:
        return "soft_mode_along_active"
    if spin is not None and (not spin or any(lower != 1 for lower in spin)):
        return "spin_state"
    return None


def judge_slice09(
    band_failure: str | None,
    route_exit: int | None,
    result: dict[str, Any],
    spin: list[int] | None,
) -> str | None:
    """Return slice 09's reason (mission §5.8 with R8): ``judge`` without the check-record rules.

    The rule every committed gate verdict was written by, kept for the two gate tests that
    re-judge runs made before slice 39 (R42). ``_run_one`` never calls it.

    ``spin`` is the ``lower`` multiplicity of every ``SPIN`` line of a Ni run (empty if there is
    none), or ``None`` for another metal.
    """
    if band_failure is not None:
        return f"band:{band_failure}"
    if route_exit != 0:
        return f"route_exit_{route_exit}"
    irc = result.get("diagnostics", {}).get("irc", {})
    if result.get("converged") is not True:
        return "not_converged"
    if result.get("irc_verified") is not True:
        return "irc_not_verified"
    if irc.get("irc_reaction_match") is not True:
        return "reaction_mismatch"
    if irc.get("n_below_cutoff") != 1:
        return f"n_below_cutoff_{irc.get('n_below_cutoff')}"
    if spin is not None and (not spin or any(lower != 1 for lower in spin)):
        return "spin_state"
    return None


def _commands(
    fixture: str,
    run_dir: str,
    charge: int,
    mult: int,
    priors: str = SNAPSHOT,
    *,
    traj: bool = False,
) -> tuple[list[str], list[str]]:
    """Return the band and the route command of a run directory.

    ``priors`` is what ``--priors`` names: the logical name in a recorded command, the resolved
    local file in the one that is run. ``traj`` adds ``--traj`` to the route command; the default
    is the command attempt 2 recorded, which ``measure_r28`` replays (R44).
    """
    state = ["--charge", str(charge), "--mult", str(mult)]
    band = [
        "python",
        (TOOLS / "band_guess.py").as_posix(),
        "--reactant",
        f"{fixture}/r_run.xyz",
        "--product",
        f"{fixture}/p_run.xyz",
        "--calc",
        "xtb",
        *state,
        "--out",
        f"{run_dir}/band",
    ]
    route = [
        "python",
        "-m",
        "eta_tsopt",
        "route",
        "--guess",
        f"{run_dir}/band/guess.xyz",
        "--reactant",
        f"{run_dir}/band/r_relaxed.xyz",
        "--product",
        f"{run_dir}/band/p_relaxed.xyz",
        "--calc",
        "xtb",
        *state,
        "--priors",
        priors,
        "--no-cores",
        "--no-stage",
        *(["--traj"] if traj else []),
        "--out",
        f"{run_dir}/route",
    ]
    return band, route


def _call(command: Sequence[str]) -> int:
    """Run a recorded command with this interpreter and the caller's environment."""
    sys.stdout.flush()
    return subprocess.run([sys.executable, *command[1:]], cwd=REPO, check=False).returncode


def _run_one(run_id: str, plan: dict[str, Any], version: str) -> None:
    """Record, run and judge one run directory."""
    fixture, state = plan["fixture"], plan["state"]
    run_dir: Path = plan["run_dir"]
    charge, mult = state["charge"], state["multiplicity"]
    nickel = "Ni" in [
        line.split()[0]
        for line in (REPO / fixture / "r_run.xyz").read_text(encoding="utf-8").splitlines()[2:]
        if line.split()
    ]
    # The command actually run; an external root is written ``<root>/``, never as a path.
    recorded = _commands(fixture, plan["recorded"], charge, mult, traj=True)
    actual = _commands(
        fixture, plan["actual"], charge, mult, str(snapshot_file(PRE_V070_SNAPSHOT)), traj=True
    )
    run = {
        "rxn": state["rxn"],
        **plan["name"],
        "fixture": {
            "metadata": f"{fixture}/fixture.json",
            "reactant": f"{fixture}/r_run.xyz",
            "product": f"{fixture}/p_run.xyz",
        },
        "charge": charge,
        "multiplicity": mult,
        "multiplicity_reason": state["multiplicity_reason"],
        "snapshot": SNAPSHOT,
        "root": plan["root"],
        "driver_command": plan["driver_command"],
        "band_command": recorded[0],
        "route_command": recorded[1],
        "eta_tsopt_version": eta_tsopt.__version__,
        "xtb_version": version,
    }
    if nickel:
        run["spin_points"] = [1, 3]
    run_dir.mkdir(parents=True, exist_ok=True)
    _write_json(run_dir / "run.json", run, mode="x")

    band_exit = _call(actual[0])
    band = _read_json(run_dir / "band" / "band.json")
    failure = None if band is None else band.get("failure")
    if band is None:
        failure = f"exit_{band_exit}"
    band = band or {}

    route_exit: int | None = None
    route_wall = 0.0
    result: dict[str, Any] = {}
    if failure is None:
        started = time.perf_counter()
        route_exit = _call(actual[1])
        route_wall = time.perf_counter() - started
        result = _read_json(run_dir / "route" / "result.json") or {}

    spin: list[int] | None = None
    if nickel:
        spin = []
        relaxed = [run_dir / "band" / f"{end}_relaxed.xyz" for end in ("r", "p")]
        if all(path.is_file() for path in relaxed):
            spin_command = [
                "python",
                (TOOLS / "spin_check.py").as_posix(),
                "--run-dir",
                plan["actual"],
            ]
            if _call(spin_command) == 0:
                document = _read_json(run_dir / "spin.json") or {}
                spin = [point["lower"] for point in document.get("points", [])]

    reason = judge(failure, route_exit, result, spin)
    keys = (band.get("run_diff") or {}).get("keys") or []
    relax = band.get("relax_grad_calls") or {}
    counts = [relax.get("r"), relax.get("p")]
    fields = {
        "band_converged": band.get("converged"),
        "band_grad": band.get("n_grad_calls"),
        "relax_grad": sum(counts) if all(isinstance(n, int) for n in counts) else None,
        "band_wall_s": band.get("wall_s"),
        "route_exit": route_exit,
        "route_grad": result.get("n_grad_calls"),
        "route_hess": result.get("n_hess_calls"),
        "route_wall_s": round(route_wall, 3),
        "tiers": ",".join(result.get("diagnostics", {}).get("stages", [])) or "none",
        "run_diff": ",".join(keys) or "none",
        "soft_mode_max_overlap": _rounded(soft_mode_max_overlap(result)),
        "checks": checks_summary(result),
    }
    verdict = {"verdict": "PASS" if reason is None else "FAIL", "reason": reason or "ok", **fields}
    _write_json(run_dir / "verdict.json", verdict)
    print(
        f"RUN {run_id} " + " ".join(f"{key}={value}" for key, value in verdict.items()),
        flush=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Drive the runs of the command line, serially; exit 0 iff every run was judged."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--rxn")
    which.add_argument("--heldout")
    parser.add_argument("--sub", action="append")
    parser.add_argument("--root", type=Path)
    args = parser.parse_args(arguments)
    if (args.rxn is None) != (args.sub is None):
        parser.error("--sub goes with --rxn, and --rxn needs at least one --sub")
    state_of_snapshot = snapshot_status(PRE_V070_SNAPSHOT)
    if state_of_snapshot != "ok":
        print(
            f"run_metal: the priors snapshot is {state_of_snapshot} under the local-only root "
            "(see docs/LICENSING.md); no run was started",
            file=sys.stderr,
        )
        return 2

    driver = ["python", (TOOLS / "run_metal.py").as_posix()]
    skip = False
    for item in arguments:
        if skip or item.startswith("--root="):
            skip = False
        elif item == "--root":
            skip = True
        else:
            driver.append(item)

    if args.heldout is not None:
        cases = [(f"heldout/{args.heldout}", f"tests/data/heldout/{args.heldout}")]
        names = [{"family": args.heldout}]
    else:
        cases = [(f"{args.rxn}/{sub}", f"tests/data/metal/{args.rxn}/{sub}") for sub in args.sub]
        names = [{"sub": sub} for sub in args.sub]
    if len({run_id for run_id, _ in cases}) != len(cases):
        parser.error("a --sub is given twice: one attempt each")

    root = DEFAULT_ROOT if args.root is None else args.root.resolve()
    shown = root.as_posix()
    if root.is_absolute():
        inside = root.is_relative_to(REPO)
        shown = root.relative_to(REPO).as_posix() if inside else "<root>"
        root = Path(shown) if inside else root
    if Path(shown) != DEFAULT_ROOT:
        driver += ["--root", shown]
    plans: list[tuple[str, dict[str, Any]]] = []
    for (run_id, fixture), name in zip(cases, names, strict=True):
        run_dir = REPO / root / run_id
        if (run_dir / "run.json").exists():
            print(f"RUN {run_id} verdict=REFUSED reason=exists")
            return 2
        state = _read_json(REPO / fixture / "fixture.json")
        needed = ("rxn", "charge", "multiplicity", "multiplicity_reason")
        if state is None or any(key not in state for key in needed):
            print(f"run_metal: {fixture}/fixture.json is missing or incomplete", file=sys.stderr)
            return 2
        plans.append(
            (
                run_id,
                {
                    "fixture": fixture,
                    "state": state,
                    "name": name,
                    "run_dir": run_dir,
                    "actual": (root / run_id).as_posix(),
                    "recorded": (Path(shown) / run_id).as_posix(),
                    "root": "external" if shown == "<root>" else shown,
                    "driver_command": driver,
                },
            )
        )
    version = _xtb_version_line()
    for run_id, plan in plans:
        _run_one(run_id, plan, version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
