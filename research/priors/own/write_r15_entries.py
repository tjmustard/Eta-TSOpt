"""Replace the three restricted ``lit`` priors with TS-computed ``computed_ts`` entries (R15).

Run it once, from anywhere::

    python -I research/priors/own/write_r15_entries.py [--table <motif_priors.json>]
        [--cores <conserved_cores.json>] [--sources <sources.json>] [--root <dir>]

The three files default to the shipped data files under ``--root`` (the repository root, default:
three levels above this file). It rewrites them in place.

**Pre-state.** The motif table must hold exactly the three ``lit`` entries the slice names (the two
Kubelka C-Cl keys and the Black C-C key, each with its DOI), else it refuses: exit 1, nothing
written.

**The DA entry** comes from the committed ``computed`` record of the v0.6.0 Diels-Alder core: its
command, env, inputs, versions, hashes and snapshot. The atoms are the pairs the reaction's own bond
diff gives for the key, and the values are measured on the core's ``ts.xyz``.

**The SN2 entries** come from ``research/priors/own/sn2_cl_ch3cl/`` when its ``result.json``
verifies (the rule of ``tools/check_cores.py``): the same measurement on its ``ts.xyz``. When it
does not verify, the two keys become gaps and no cited value stays. The run's recorded exit and
versions are read from ``research/priors/own/sn2_cl_ch3cl.run.json``.

Each new entry replaces the ``lit`` entry at its key; nothing else in the table changes. It then
runs ``tools/backfill_sources.py`` (write mode) so each entry gets the ``source`` records of what
steered its run and the ledger's ``taken`` figures follow.

No coordinate, distance or statistic is typed in this file: every value is measured.

The exit code is 0 on success, 1 on a refusal or an error, 2 on a bad argument.
"""

import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

from eta_tsopt.library.cores import CoreTable
from eta_tsopt.library.schema import COMPUTED_TS_RULE, MotifEntry, MotifTable
from eta_tsopt.library.snapshots import (
    SnapshotAbsent,
    SnapshotMismatch,
    logical_name,
    require_snapshot,
)
from eta_tsopt.library.tools import measure_bonds, reaction_bond_atoms

_ROOT = Path(__file__).resolve().parents[3]
_SN2_DIR = "research/priors/own/sn2_cl_ch3cl"
_SN2_RUN = "research/priors/own/sn2_cl_ch3cl.run.json"
_SNAPSHOT = "688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad"
_DA_TEMPLATE = "diels_alder_c6_4plus2_v1"
_KUBELKA = "10.1021/acs.jpca.6b12240"
_BLACK = "10.1073/pnas.1209316109"
_PRE_STATE = {
    "C_sp3_cn4--breaking:acyclic--Cl_term_cn1": _KUBELKA,
    "C_sp3_cn4--forming:acyclic--Cl_none_cn0": _KUBELKA,
    "C_sp2_cn3--forming:ring6--C_sp2_cn3": _BLACK,
}
_SN2_KEYS = (
    "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
    "C_sp3_cn4--forming:acyclic--Cl_none_cn0",
)
_DA_KEY = "C_sp2_cn3--forming:ring6--C_sp2_cn3"
# The argv of the SN2 run after ``uv run --frozen``, as submitted (the xtb binary comes from the
# ETA_TSOPT_XTB variable, whose value is a home path and so is not recorded in ``env``).
_SN2_COMMAND = [
    "python",
    "-m",
    "eta_tsopt",
    "route",
    "--guess",
    "tests/data/sn2_cl_ch3cl/reactant.xyz",
    "--reactant",
    "tests/data/sn2_cl_ch3cl/reactant.xyz",
    "--product",
    "tests/data/sn2_cl_ch3cl/product.xyz",
    "--calc",
    "xtb",
    "--charge",
    "-1",
    "--mult",
    "1",
    "--no-cores",
    "--no-stage",
    "--priors",
    logical_name(_SNAPSHOT),
    "--out",
    _SN2_DIR,
]
_SN2_ENV = {"OMP_NUM_THREADS": "1"}


class _Refusal(Exception):
    """The pre-state or a run does not allow the write."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tool(root: Path, name: str) -> ModuleType:
    """Load a script of ``tools/`` by path (``python -I`` puts no directory on ``sys.path``)."""
    path = root / "tools" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_r15_{name}", path)
    if spec is None or spec.loader is None:
        raise _Refusal(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _check_pre_state(motifs: MotifTable) -> None:
    found: dict[str, str] = {}
    for entry in motifs.entries:
        for rec in entry.records():
            if rec["scheme"] == "lit" and rec["doi"] in (_KUBELKA, _BLACK):
                found[entry.motif_key] = str(rec["doi"])
    if found != _PRE_STATE:
        raise _Refusal(f"the table does not hold exactly the three expected lit entries: {found}")


def _record(
    *,
    run_dir: str,
    command: list[str],
    env: dict[str, str],
    inputs: dict[str, dict[str, str]],
    xtb_version: str,
    eta_tsopt_version: str,
    charge: int,
    multiplicity: int,
    ts_sha256: str,
    result_sha256: str,
    snapshot: str,
    atoms: tuple[tuple[int, int], ...],
    values: list[float],
) -> dict[str, Any]:
    return {
        "scheme": "computed_ts",
        "theory": "GFN2-xTB",
        "calculator": "xtb",
        "xtb_version": xtb_version,
        "eta_tsopt_version": eta_tsopt_version,
        "charge": charge,
        "multiplicity": multiplicity,
        "run_dir": run_dir,
        "command": command,
        "env": env,
        "inputs": inputs,
        "ts_sha256": ts_sha256,
        "result_sha256": result_sha256,
        "snapshot": snapshot,
        "atoms": [list(pair) for pair in atoms],
        "values": values,
        "rule": COMPUTED_TS_RULE,
    }


def _entry(key: str, rec: dict[str, Any]) -> MotifEntry:
    median = round(statistics.median(rec["values"]), 6)
    return MotifEntry(
        motif_key=key,
        primitive_kind="bond",
        median_val=median,
        iqr_val=0.0,
        sample_count=1,
        provenance=[json.dumps(rec, sort_keys=True)],
    )


def _verified(root: Path, run: Path) -> str | None:
    """Return ``None`` when the run verifies, else the failed check (``no_result`` if none)."""
    result_path = run / "result.json"
    if not (run / "ts.xyz").is_file() or not result_path.is_file():
        return "no_result"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    failure = _tool(root, "check_cores")._verdict_failure(result)
    return None if failure is None else str(failure)


def _measured(
    root: Path, key: str, rec_inputs: dict[str, dict[str, str]], run: Path
) -> tuple[tuple[tuple[int, int], ...], list[float]]:
    emitted = reaction_bond_atoms(
        root / rec_inputs["reactant"]["path"], root / rec_inputs["product"]["path"]
    )
    atoms = emitted[key]
    return atoms, measure_bonds(run / "ts.xyz", atoms)


def _da_entry(root: Path, cores: CoreTable) -> MotifEntry:
    template = next((t for t in cores.templates if t.template_id == _DA_TEMPLATE), None)
    if template is None:
        raise _Refusal(f"the core table has no {_DA_TEMPLATE}")
    core = next(r for r in template.records() if r["scheme"] == "computed")
    run = root / str(core["artifact_dir"])
    failure = _verified(root, run)
    if failure is not None:
        raise _Refusal(f"the DA core run does not verify: {failure}")
    if _sha256(run / "ts.xyz") != core["ts_sha256"]:
        raise _Refusal("the DA core's ts.xyz differs from its record")
    atoms, values = _measured(root, _DA_KEY, core["inputs"], run)
    rec = _record(
        run_dir=str(core["artifact_dir"]),
        command=list(core["command"]),
        env=dict(core["env"]),
        inputs=core["inputs"],
        xtb_version=str(core["xtb_version"]),
        eta_tsopt_version=str(core["eta_tsopt_version"]),
        charge=int(core["charge"]),
        multiplicity=int(core["multiplicity"]),
        ts_sha256=str(core["ts_sha256"]),
        result_sha256=str(core["result_sha256"]),
        snapshot=str(core["priors_sha256"]),
        atoms=atoms,
        values=values,
    )
    return _entry(_DA_KEY, rec)


def _sn2_entries(root: Path) -> tuple[list[MotifEntry], list[dict[str, str]]]:
    """Return the SN2 entries, or (when the run does not verify) the two gaps."""
    run = root / _SN2_DIR
    if not run.is_dir():
        raise _Refusal(f"{_SN2_DIR} does not exist: run the host job first")
    failure = _verified(root, run)
    if failure is not None:
        reason = f"R15: TS's own GFN2 SN2 run did not verify ({failure}); {_SN2_DIR}"
        return [], [{"key": k, "kind": "bond", "reason": reason} for k in _SN2_KEYS]
    meta = json.loads((root / _SN2_RUN).read_text(encoding="utf-8"))
    result = json.loads((run / "result.json").read_text(encoding="utf-8"))
    inputs = {
        role: {"path": path, "sha256": _sha256(root / path)}
        for role, path in (
            ("reactant", "tests/data/sn2_cl_ch3cl/reactant.xyz"),
            ("product", "tests/data/sn2_cl_ch3cl/product.xyz"),
            ("guess", "tests/data/sn2_cl_ch3cl/reactant.xyz"),
        )
    }
    try:
        require_snapshot(_SNAPSHOT)
    except (SnapshotAbsent, SnapshotMismatch) as exc:
        raise _Refusal(f"the pre-v0.7.0 snapshot is not usable: {exc}") from exc
    entries = []
    for key in _SN2_KEYS:
        atoms, values = _measured(root, key, inputs, run)
        rec = _record(
            run_dir=_SN2_DIR,
            command=list(_SN2_COMMAND),
            env=dict(_SN2_ENV),
            inputs=inputs,
            xtb_version=str(meta["xtb_version"]),
            eta_tsopt_version=str(meta["eta_tsopt_version"]),
            charge=int(result["ts_molecule"]["charge"]),
            multiplicity=int(result["ts_molecule"]["spin_multiplicity"]),
            ts_sha256=_sha256(run / "ts.xyz"),
            result_sha256=_sha256(run / "result.json"),
            snapshot=_SNAPSHOT,
            atoms=atoms,
            values=values,
        )
        entries.append(_entry(key, rec))
    return entries, []


def _plan(motifs_path: Path, cores_path: Path, root: Path) -> str:
    motifs = MotifTable.load(motifs_path)
    cores = CoreTable.load(cores_path)
    _check_pre_state(motifs)
    sn2_entries, sn2_gaps = _sn2_entries(root)
    new = {e.motif_key: e for e in (_da_entry(root, cores), *sn2_entries)}
    entries = [e for e in motifs.entries if e.motif_key not in _PRE_STATE] + list(new.values())
    return MotifTable(entries, [*motifs.gaps, *sn2_gaps]).to_json()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="write_r15_entries.py", description=__doc__)
    parser.add_argument("--root", default=str(_ROOT), help="repository root")
    parser.add_argument("--table", help="motif table file (default: the shipped one under root)")
    parser.add_argument("--cores", help="core table file (default: the shipped one under root)")
    parser.add_argument("--sources", help="source ledger file (default: the shipped one)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Write the entries and the source records; return the exit code."""
    try:
        args = _parser().parse_args(list(sys.argv[1:] if argv is None else argv))
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    root = Path(args.root)
    data = root / "src" / "eta_tsopt" / "library" / "data"
    table = Path(args.table) if args.table else data / "motif_priors.json"
    cores = Path(args.cores) if args.cores else data / "conserved_cores.json"
    sources = Path(args.sources) if args.sources else data / "sources.json"
    originals = {p: p.read_bytes() for p in (table, cores, sources)}
    try:
        text = _plan(table, cores, root)
        # The backfill refuses a file that is not what its loader writes back, so the table is
        # written first and the backfill then adds the ``source`` records and the ``taken`` figures.
        table.write_bytes(text.encode("utf-8"))
        code = _tool(root, "backfill_sources").main(
            ["--motifs", str(table), "--cores", str(cores), "--sources", str(sources)]
            + ["--root", str(root)]
        )
    except (_Refusal, ValueError, OSError, KeyError) as exc:
        print(f"R15 refused: {' '.join(str(exc).split())}")
        code = 1
    if code != 0:
        for path, data in originals.items():
            path.write_bytes(data)  # nothing stays written on a refusal
        return 1
    print(f"R15 written table={table.name} backfill_exit={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
