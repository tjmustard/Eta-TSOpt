"""Write a panel type's ``PANEL.md`` and the stall record ``STALL.md`` (release-0.7.0 slice 12).

``--rxn <rxn>`` writes ``research/cores/v0.7.0/runs/<rxn>/PANEL.md`` from the runs under
``runs/<rxn>/``: one ``RUN`` line per substituent (from its ``verdict.json``) and, after it, a
``BAND`` line (slice 43: levels, hand-off, cost and margins, from
``band/band.json``), the type's wall and call totals (the gradient total is the sum of
``relax_grad``, ``band_grad`` and ``route_grad``,
``None`` adding 0, as ``gate_report.py``), each key its runs derive (``n``, median, IQR, theory),
and the core's ``CORE`` line or its gap. A run that was packed (``traj/MANIFEST.json``, slice 40)
adds one ``TRAJ <path> frames=<n> e_first=<Eh> e_last=<Eh> min_fmax_frame=<i>`` line per stream
under its ``RUN`` line, and ``--rxn`` writes its ``RUN.md`` (one energy-versus-step table per
stream) next to its ``verdict.json``. Both are read from the committed frames.

``--summary`` writes ``runs2/SUMMARY.md`` (slice 46): ``PANEL2``, ``HELDOUT``, the W02 ``RECHECK``
lines and the W09 ``ARAR`` blocks. A ``CHECKS`` line follows each ``BAND`` line.

``--stall --family <f>`` writes ``research/cores/v0.7.0/STALL.md``: one ``STALL2`` line per family
run so far, in the order ``pd, ni, ptir, rh, ru``, and exits 0 on ``continue`` and 1 on ``stop`` for
``<f>``'s line. The counts come from ``validate_library`` on the shipped tables and the ceiling
table of mission section 5.12 (a stated constant). Nothing here is typed by hand: every line is
regenerated from the committed runs and tables.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from eta_tsopt.library.cores import CoreTable
from eta_tsopt.library.tools import validate_library
from eta_tsopt.traj import read_trajectory

HERE: Final = Path(__file__).resolve()
REPO: Final = HERE.parents[4]
ROOT: Final = HERE.parents[1]
RUNS: Final = ROOT / "runs2"
"""R3 (slice 46): the re-run root. ``runs/`` keeps only the committed gate-2 runs."""
HELDOUT: Final = ROOT / "heldout"
FAMILIES: Final = ("pd", "ni", "ptir", "rh", "ru")
PANEL_SUBS: Final = ("H", "Me", "OMe", "F", "CF3")

CEILING: Final = {"pd": (11, 5), "ni": (8, 3), "ptir": (21, 5), "rh": (14, 3), "ru": (5, 1)}
"""Mission 5.12's measured ceiling per family: (keys, types). Held whole for v0.8.0's panels."""
V070_FAMILIES: Final = ("pd",)
"""R29: the families v0.7.0 runs. ``R`` and ``T`` sum the ceiling over those after the family."""
V070_COUNTS_GATE: Final = False
"""R30: AC1's metal counts are reported, not a stop, in v0.7.0; v0.8.0's panels set it True."""
V070_HELDOUT_GATE: Final = False
"""R44 (TJ's "TS: B"): a held-out FAIL is reported, not a stop, in v0.7.0; ``core`` >= 1 binds.

Slice 49 diagnosed the Pd held-out FAIL as a real minimum, so the first run stands and nothing is
re-run. v0.8.0's panels set this True again.
"""
S_FLOOR: Final = 40
C_FLOOR: Final = 15

# The ``RUN`` line's field order (``run_metal.py``).
FIELDS: Final = (
    "verdict",
    "reason",
    "band_converged",
    "band_grad",
    "relax_grad",
    "band_wall_s",
    "route_exit",
    "route_grad",
    "route_hess",
    "route_wall_s",
    "tiers",
    "run_diff",
)
HEADER: Final = (
    "# PANEL {rxn}: written by panel_report.py. grad_calls = relax_grad + band_grad + route_grad "
    "summed over the runs present (None adds 0); hess_calls = route_hess."
)


def _sibling(path: Path) -> dict[str, Any]:
    """Return the namespace of a script, loaded without writing bytecode."""
    namespace: dict[str, Any] = {"__name__": path.stem, "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def _types() -> tuple[tuple[str, str, str, str], ...]:
    types: tuple[tuple[str, str, str, str], ...] = _sibling(
        HERE.with_name("make_core_template.py")
    )["TYPES"]
    return types


def _json(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


TRAJ_STEP_KEYS: Final = ("step", "iter", "image", "step_idx")
"""The scalar a stream's table calls its step, the first one its frames carry."""


def _streams(directory: Path) -> list[tuple[str, list[dict[str, Any]]]]:
    """Return ``(path, scalars per frame)`` for each stream of the run's ``MANIFEST.json``."""
    manifest = directory / "traj" / "MANIFEST.json"
    if not manifest.is_file():
        return []
    entries: list[dict[str, Any]] = json.loads(manifest.read_text(encoding="utf-8"))
    return [
        (e["path"], [scalars for _, _, scalars in read_trajectory(directory / e["path"])])
        for e in entries
    ]


def _eh(value: Any) -> str:
    return "" if value is None else f"{float(value):.8f}"


def traj_lines(directory: Path) -> list[str]:
    """Return the ``TRAJ`` lines of one run: one per stream of its manifest, in manifest order."""
    lines = []
    for path, frames in _streams(directory):
        energies = [f.get("energy_eh") for f in frames]
        forces = [
            (i, f["fmax_eh_per_ang"])
            for i, f in enumerate(frames)
            if f.get("fmax_eh_per_ang") is not None
        ]
        lowest = "" if not forces else str(min(forces, key=lambda item: (item[1], item[0]))[0])
        lines.append(
            f"TRAJ {path} frames={len(frames)} e_first={_eh(energies[0])} "
            f"e_last={_eh(energies[-1])} min_fmax_frame={lowest}"
        )
    return lines


def run_md(directory: Path) -> str | None:
    """Return the text of a run's ``RUN.md``, or ``None`` when the run has no manifest."""
    streams = _streams(directory)
    if not streams:
        return None
    lines = [
        f"# RUN {directory.parent.name}/{directory.name}: written by panel_report.py from "
        "traj/MANIFEST.json."
    ]
    for path, frames in streams:
        lines += [
            "",
            f"## {path} (frames={len(frames)})",
            "",
            "| frame | step | energy_eh |",
            "|---|---|---|",
        ]
        for i, scalars in enumerate(frames):
            label = next((scalars[k] for k in TRAJ_STEP_KEYS if k in scalars), i)
            lines.append(f"| {i} | {label} | {_eh(scalars.get('energy_eh'))} |")
    return "\n".join(lines) + "\n"


def _cell(value: Any, spec: str = "") -> str:
    if value is None:
        return "null"
    return str(value).lower() if isinstance(value, bool) else format(value, spec)


def band_line(rxn: str, sub: str, directory: Path) -> str | None:
    """Return the ``BAND`` line of a run, read from its ``band/band.json``; ``None`` without one."""
    path = directory / "band" / "band.json"
    if not path.is_file():
        return None
    record = _json(path)
    levels = record.get("refinements")
    if not levels:
        return f"BAND {rxn}/{sub} levels=n/a"

    def join(key: str, spec: str = "") -> str:
        return ",".join(_cell(level[key], spec) for level in levels)

    return (
        f"BAND {rxn}/{sub} levels={len(levels)} "
        f"peak_ill_defined={_cell(record.get('peak_ill_defined'))} "
        f"guess_level={_cell(record.get('guess_level'))} "
        f"grad_total={_cell(record.get('n_grad_calls'))} grad_per_level={join('n_grad_calls')} "
        f"margins_kcal={join('peak_minus_neighbour_kcal', '.4f')} "
        f"thresholds_kcal={join('threshold_kcal', '.4f')}"
    )


def _returned_check(result: dict[str, Any]) -> dict[str, Any] | None:
    checks = result.get("diagnostics", {}).get("checks")
    clean = [c for c in checks or [] if c.get("test_failed") is None]
    return clean[-1] if clean else None


def _route_result(directory: Path) -> dict[str, Any]:
    path = directory / "route" / "result.json"
    return _json(path) if path.is_file() else {}


def checks_line(rxn: str, sub: str, directory: Path) -> str:
    """Return the ``CHECKS`` line of a run: its check records and its Tier 3 start."""
    result = _route_result(directory)
    diagnostics = result.get("diagnostics", {})
    checks = ",".join(
        f"{c.get('stage')}:{c.get('test_failed') or 'pass'}"
        for c in diagnostics.get("checks") or []
    )
    start = diagnostics.get("tier3_start")
    where = "none"
    if start:
        where = str(start.get("source_stage"))
        if start.get("step") is not None:
            where += f":{start['step']}"
    return f"CHECKS {rxn}/{sub} {checks or 'none'}  tier3_start={where}"


def _floats(values: Any) -> str:
    return ",".join(f"{float(v):.1f}" for v in values or []) or "none"


def recheck_lines(rxn: str, sub: str, directory: Path) -> list[str]:
    """Return one ``RECHECK`` line per check record of a run (W02)."""
    lines = []
    for record in _route_result(directory).get("diagnostics", {}).get("checks") or []:

        def end(side: str, record: dict[str, Any] = record) -> str:
            value = record.get(side) or {}
            return f"{_cell(value.get('ran'))}/{value.get('stop_reason')}"

        lines.append(
            f"RECHECK {rxn}/{sub} stage={record.get('stage')} "
            f"test_failed={_cell(record.get('test_failed'))} "
            f"n_below_cutoff={_cell(record.get('n_below_cutoff'))} "
            f"imaginary_cm1={_floats(record.get('imaginary_cm1'))} "
            f"soft_imaginary_cm1={_floats(record.get('soft_imaginary_cm1'))} "
            f"forward={end('forward')} backward={end('backward')} "
            f"reaction_match={_cell(record.get('reaction_match'))}"
        )
    return lines


def arar_block(sub: str, directory: Path, runs: Path = RUNS) -> list[str]:
    """Return the ``ARAR`` block of one ``pd_re_arar`` run (W09): PASS or FAIL, with reasons."""
    rxn = "pd_re_arar"
    verdict = _json(directory / "verdict.json")
    lines = [f"ARAR {sub} verdict={verdict['verdict']} reason={verdict['reason']}"]
    band = band_line(rxn, sub, directory)
    if band is not None:
        lines.append(band)
    lines.append(checks_line(rxn, sub, directory))
    record = _returned_check(_route_result(directory))
    values = None if record is None else record.get("frequencies_cm1") or record.get("eigenvalues")
    lowest = sorted(values or [])[:6]
    lines.append(f"ARAR {sub} lowest6={','.join(f'{float(v):.2f}' for v in lowest) or 'none'}")
    return lines


def summary_text(runs: Path = RUNS, heldout: Path = HELDOUT) -> str:
    """Return the text of ``SUMMARY.md``: the panel total, the held-out, W02 and W09."""
    types = [row[1] for row in _types() if row[0] == "pd"]
    passed = 0
    for rxn in types:
        for sub in PANEL_SUBS:
            path = runs / rxn / sub / "verdict.json"
            passed += path.is_file() and _json(path)["verdict"] == "PASS"
    total = len(types) * len(PANEL_SUBS)
    lines = [
        "# SUMMARY pd panel re-run: written by panel_report.py.",
        f"PANEL2 passed={passed}/{total}",
        "first panel (slice 12, uncommitted, R31): 3/25",
    ]
    held = heldout / "pd" / "verdict.json"
    verdict = _json(held) if held.is_file() else {"verdict": "n/a", "reason": "n/a"}
    lines.append(f"HELDOUT pd verdict={verdict['verdict']} reason={verdict['reason']}")
    lines.append(
        "The Pd held-out is the only out-of-sample evidence for K_INIT (ADR-0072) and ΔE_ill "
        "(ADR-0073); the 25 panel runs are in-sample for both, because both were chosen on the "
        "first panel."
    )
    if verdict["verdict"] == "FAIL":
        lines.append(
            "The Pd held-out run failed (reason above), so in v0.7.0 K_INIT and ΔE_ill have no "
            "out-of-sample evidence (R44)."
        )
    for rxn in ("pd_oa_arbr", "pd_oa_ari"):
        directory = runs / rxn / "F"
        if (directory / "verdict.json").is_file():
            lines += recheck_lines(rxn, "F", directory)
    for sub in PANEL_SUBS:
        directory = runs / "pd_re_arar" / sub
        if (directory / "verdict.json").is_file():
            lines += arar_block(sub, directory)
    return "\n".join(lines) + "\n"


def key_lines(rxn: str, directories: Sequence[Path]) -> list[str]:
    """Return the ``KEY`` and ``KEYGAP`` lines the runs of a type derive."""
    if not directories:
        return []
    derive = _sibling(REPO / "tools" / "derive_panel_priors.py")["derive"]
    table, _, _ = derive(REPO, list(directories))
    lines = []
    for entry in table.entries:
        record = json.loads(entry.provenance[0])
        lines.append(
            f"KEY {entry.motif_key} n={entry.sample_count} median={entry.median_val} "
            f"iqr={entry.iqr_val} theory={record['theory']}"
        )
    lines += [f"KEYGAP {gap['key']} reason={gap['reason']}" for gap in table.gaps]
    return lines


def core_line(rxn: str, table: CoreTable) -> str:
    """Return the ``CORE`` line of a type, or its gap, from the shipped core table."""
    template_id = next(t[2] for t in _types() if t[1] == rxn)
    for template in table.templates:
        if template.template_id == template_id:
            record = template.records()[0]
            return (
                f"CORE {template_id} atoms={len(template.core_symbols)} "
                f"imag_freq_cm1={record['imag_freq_cm1']} approved={template.approved}"
            )
    for gap in table.gaps:
        if gap["template_id"] == template_id:
            return f"CORE {template_id} gap reason={gap['reason']}"
    return f"CORE {template_id} absent"


def panel_text(rxn: str, runs: Path = RUNS, table: CoreTable | None = None) -> str:
    """Return the text of ``PANEL.md`` for ``rxn``."""
    table = CoreTable.load_shipped() if table is None else table
    lines = [HEADER.format(rxn=rxn)]
    verdicts: list[dict[str, Any]] = []
    directories: list[Path] = []
    for sub in PANEL_SUBS:
        directory = runs / rxn / sub
        if not ((directory / "run.json").is_file() and (directory / "verdict.json").is_file()):
            lines.append(f"RUN {rxn}/{sub} missing")
            continue
        verdict = _json(directory / "verdict.json")
        verdicts.append(verdict)
        directories.append(directory)
        fields = " ".join(f"{key}={verdict[key]}" for key in FIELDS)
        lines.append(f"RUN {rxn}/{sub} {fields}")
        band = band_line(rxn, sub, directory)
        if band is not None:
            lines.append(band)
        lines.append(checks_line(rxn, sub, directory))
        lines += traj_lines(directory)

    def total(*keys: str) -> Any:
        return sum(v[key] or 0 for v in verdicts for key in keys)

    passed = sum(v["verdict"] == "PASS" for v in verdicts)
    lines.append(
        f"PANEL totals rxn={rxn} wall_s={total('band_wall_s', 'route_wall_s'):.3f} "
        f"grad_calls={total('relax_grad', 'band_grad', 'route_grad')} "
        f"hess_calls={total('route_hess')} passed={passed}/{len(PANEL_SUBS)}"
    )
    lines += key_lines(rxn, directories)
    lines.append(core_line(rxn, table))
    return "\n".join(lines) + "\n"


def stall_verdict(
    s: int,
    r: int,
    c: int,
    t: int,
    core: int,
    held: str,
    counts_gate: bool | None = None,
    heldout_gate: bool | None = None,
) -> tuple[bool, str]:
    """Return (stop, reason) of stall point 2 for one family's figures.

    Stop iff ``core == 0``, or (only when the held-out gate, R44) the held-out is ``FAIL``, or
    (only when the counts gate) ``S + R < 40`` or ``C + T < 15``. ``reason`` names each
    inequality that holds, in the order ``S+R<40``, ``C+T<15``, ``core=0``, ``heldout=FAIL``,
    or is ``none``.
    """
    gate = V070_COUNTS_GATE if counts_gate is None else counts_gate
    held_gate = V070_HELDOUT_GATE if heldout_gate is None else heldout_gate
    holds = {
        "S+R<40": s + r < S_FLOOR,
        "C+T<15": c + t < C_FLOOR,
        "core=0": core == 0,
        "heldout=FAIL": held == "FAIL",
    }
    stop = holds["core=0"] or (held_gate and holds["heldout=FAIL"])
    if gate:
        stop = stop or holds["S+R<40"] or holds["C+T<15"]
    return stop, ",".join(name for name, hit in holds.items() if hit) or "none"


def stall_line(family: str, heldout: Path = HELDOUT) -> tuple[str, bool]:
    """Return the ``STALL2`` line of one family and whether it is a ``stop``."""
    report = validate_library()
    s, c = report.counts["organometallic"], report.counts["cores"]
    after = V070_FAMILIES[V070_FAMILIES.index(family) + 1 :] if family in V070_FAMILIES else ()
    r = sum(CEILING[f][0] for f in after)
    t = sum(CEILING[f][1] for f in after)
    ids = {row[2] for row in _types() if row[0] == family}
    core = sum(template.template_id in ids for template in CoreTable.load_shipped().templates)
    verdict_file = heldout / family / "verdict.json"
    held = _json(verdict_file)["verdict"] if verdict_file.is_file() else "n/a"
    stop, reason = stall_verdict(s, r, c, t, core, held)
    line = (
        f"STALL2 family={family} S={s} R={r} C={c} T={t} core={core} heldout={held} "
        f"verdict={'stop' if stop else 'continue'} reason={reason}"
    )
    return line, stop


def families_run() -> list[str]:
    """Return the families v0.7.0 runs (R29), in family order."""
    return [f for f in FAMILIES if f in V070_FAMILIES]


def main(argv: Sequence[str] | None = None) -> int:
    """Write the requested record; for ``--stall`` return 0 on continue and 1 on stop."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--rxn")
    which.add_argument("--stall", action="store_true")
    which.add_argument("--summary", action="store_true")
    parser.add_argument("--family", choices=FAMILIES)
    args = parser.parse_args(argv)
    if args.summary:
        text = summary_text()
        (RUNS / "SUMMARY.md").write_text(text, encoding="utf-8")
        print(text, end="")
        return 0
    if args.stall:
        if args.family is None:
            parser.error("--stall needs --family")
        lines = []
        stop = False
        for family in families_run():
            line, hit = stall_line(family)
            lines.append(line)
            if family == args.family:
                stop = hit
        if args.family not in families_run():
            parser.error(f"no run of family {args.family} yet")
        text = "\n".join(lines) + "\n"
        (ROOT / "STALL.md").write_text(text, encoding="utf-8")
        print(text, end="")
        return 1 if stop else 0
    if args.rxn not in {row[1] for row in _types()}:
        parser.error(f"unknown rxn {args.rxn}")
    text = panel_text(args.rxn)
    (RUNS / args.rxn / "PANEL.md").write_text(text, encoding="utf-8")
    for sub in PANEL_SUBS:
        document = run_md(RUNS / args.rxn / sub)
        if document is not None:
            (RUNS / args.rxn / sub / "RUN.md").write_text(document, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
