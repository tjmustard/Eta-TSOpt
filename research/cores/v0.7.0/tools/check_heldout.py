"""Check that each held-out matches its panel's active descriptors and differs in neighbourhood.

For every held-out (Pd, Ni, PtIr, Rh, and Ru's two TSs) the key diff's active atoms must have the
same descriptors, with the metal context, as those of every panel fixture of its type present, and
the descriptor multiset of the atoms within two bonds of an active atom (reactant or product graph,
descriptors counted in the reactant) must differ from every one. Prints one
``HELDOUT <family> <id> descriptors=<equal|DIFF> neighbourhood=<differs|SAME> ok|FAIL`` line each;
exit 0 iff every line is ``ok``. No calculator.

Ru's files are local-only, read through ``ru_heldout.py`` from ``--ru-root``. A Ru case with a
file whose sha256 differs prints ``HELDOUT Ru <case> FAIL:sha256``; otherwise one with a missing
file prints ``HELDOUT Ru <case> FAIL:absent``. Either makes the exit 1.

``rerun --work W`` runs every own held-out that has a committed run again through
``run_metal.py --heldout <family> --root W`` (GFN2, a host job), and prints
``HELDOUT rerun <family> verdict=<v> ts_rmsd=<r> ok|FAIL:<reason>``: both verdicts must be PASS
and the aligned all-atom RMSD of ``route/ts.xyz`` at most ``RERUN_TOL_ANG``. A family with no
committed run prints ``HELDOUT rerun <family> FAIL:no_run``. Exit 0 iff every line is ``ok``.
"""

import argparse
import importlib.util
import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Final

import numpy as np

from eta_tsopt.library.matcher import diff_reactant_product, hyb_label
from eta_tsopt.opt.irc import kabsch_rmsd

REPO: Final = Path(__file__).resolve().parents[4]
COMMITTED: Final = REPO / "research/cores/v0.7.0"
RUN_METAL: Final = REPO / "research/cores/v0.7.0/tools/run_metal.py"
OWN_HELDOUTS: Final = ("pd", "ni", "ptir", "rh")
RERUN_TOL_ANG: Final = 0.01
HELDOUTS: Final = (
    ("Pd", "2-chloropyridine", "pd", "pd_oa_arcl"),
    ("Ni", "2-chloropyridine", "ni", "ni_oa_arcl"),
    ("PtIr", "H-SiCl3", "ptir", "pt_oa_sih"),
    ("Rh", "VCP+2-butyne", "rh", "rh_52_re"),
    ("Ru", "TS_trans", "ru/TS_trans", "ru_22_form"),
    ("Ru", "TS_cis", "ru/TS_cis", "ru_22_form"),
)


def _helper() -> ModuleType:
    """Load ``ru_heldout.py`` by file path: ``python -I`` drops the script's directory."""
    file = Path(__file__).resolve().parent / "ru_heldout.py"
    spec = importlib.util.spec_from_file_location("ru_heldout", file)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(file.read_text(), str(file), "exec"), module.__dict__)
    return module


RU_HELDOUT: Final = _helper()


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    """Read the symbols and positions of an XYZ file."""
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def signature(directory: Path) -> tuple[list[str], list[str]]:
    """Return the sorted active descriptors and the sorted distance-<=2 descriptors of a case."""
    symbols, x_r = read_xyz(directory / "r_key.xyz")
    symbols_p, x_p = read_xyz(directory / "p_key.xyz")
    if symbols != symbols_p:
        raise ValueError(f"{directory.name}: r_key and p_key differ in atom order")
    diff = diff_reactant_product(symbols, x_r, x_p)
    context = "@" + diff.bonds[0].key.partition("@")[2]
    desc = [f"{s}_{hyb_label(s, c)}_cn{c}{context}" for s, c in zip(symbols, diff.cn, strict=True)]
    active = {i for edge in diff.forming + diff.breaking for i in edge}
    near = set(active)
    edges = set(diff.reactant_bonds) | set(diff.product_bonds)
    for _ in range(2):
        near |= {j for edge in edges if near.intersection(edge) for j in edge}
    return sorted(desc[i] for i in active), sorted(desc[i] for i in near)


def check(metal: Path, heldout: Path, ru_root: Path | None = None) -> list[tuple[str, bool]]:
    """Return one (line, ok) per held-out."""
    local = RU_HELDOUT.heldout_root() if ru_root is None else ru_root
    states = RU_HELDOUT.status(local)
    results = []
    for family, name, sub_dir, rxn in HELDOUTS:
        panel = [signature(d) for d in sorted((metal / rxn).glob("*")) if d.is_dir()]
        root = heldout
        if family == "Ru":
            files = (f"{sub_dir}.xyz", f"{sub_dir}/r_key.xyz", f"{sub_dir}/p_key.xyz")
            found = {states[rel] for rel in files}
            if found != {"ok"}:
                reason = "sha256" if "FAIL:sha256" in found else "absent"
                results.append((f"HELDOUT {family} {name} FAIL:{reason}", False))
                continue
            root = local
        active, near = signature(root / sub_dir)
        equal = bool(panel) and all(a == active for a, _ in panel)
        differs = bool(panel) and all(n != near for _, n in panel)
        ok = equal and differs
        results.append(
            (
                f"HELDOUT {family} {name} descriptors={'equal' if equal else 'DIFF'} "
                f"neighbourhood={'differs' if differs else 'SAME'} {'ok' if ok else 'FAIL'}",
                ok,
            )
        )
    return results


def _verdict(run_dir: Path) -> str:
    try:
        return str(json.loads((run_dir / "verdict.json").read_text(encoding="utf-8"))["verdict"])
    except (OSError, ValueError, KeyError, TypeError):
        return "none"


def _rerun_one(family: str, work: Path) -> tuple[str, bool]:
    """Run one committed held-out again and return its (line, ok)."""
    committed = COMMITTED / "heldout" / family
    if not (committed / "run.json").is_file():
        return f"HELDOUT rerun {family} FAIL:no_run", False
    sys.stdout.flush()
    command = [sys.executable, str(RUN_METAL), "--heldout", family, "--root", str(work)]
    exit_code = subprocess.run(command, check=False).returncode
    again = work / "heldout" / family
    verdict, rmsd, failure = "none", float("nan"), None
    if exit_code != 0:
        failure = f"run_metal_exit_{exit_code}"
    else:
        verdict = _verdict(again)
        paths = [committed / "route/ts.xyz", again / "route/ts.xyz"]
        if all(path.is_file() for path in paths):
            (symbols_a, x_a), (symbols_b, x_b) = (read_xyz(path) for path in paths)
            if symbols_a == symbols_b:
                rmsd = float(kabsch_rmsd(x_b, x_a))
        if verdict != "PASS":
            failure = "verdict"
        elif _verdict(committed) != "PASS":
            failure = "committed_verdict"
        elif not rmsd <= RERUN_TOL_ANG:
            failure = "ts_rmsd"
    status = "ok" if failure is None else f"FAIL:{failure}"
    line = f"HELDOUT rerun {family} verdict={verdict} ts_rmsd={rmsd:.6f} {status}"
    return line, failure is None


def rerun(work: Path) -> int:
    """Re-run the committed own held-outs under ``work``; return the exit code."""
    directory = work.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    failures = 0
    for family in OWN_HELDOUTS:
        line, ok = _rerun_one(family, directory)
        failures += not ok
        print(line, flush=True)
    return 1 if failures else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Print the lines; exit 0 iff all are ``ok``."""
    args_in = list(sys.argv[1:] if argv is None else argv)
    if args_in[:1] == ["rerun"]:
        again = argparse.ArgumentParser(prog="check_heldout.py rerun")
        again.add_argument("--work", type=Path, required=True)
        return rerun(again.parse_args(args_in[1:]).work)
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--metal", type=Path, default=REPO / "tests/data/metal")
    parser.add_argument("--heldout", type=Path, default=REPO / "tests/data/heldout")
    parser.add_argument("--ru-root", type=Path, default=None)
    args = parser.parse_args(args_in)
    results = check(args.metal, args.heldout, args.ru_root)
    for line, _ in results:
        print(line)
    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
