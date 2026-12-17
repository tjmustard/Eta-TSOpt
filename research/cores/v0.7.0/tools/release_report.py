"""Write the v0.7.0 release record ``research/cores/v0.7.0/RELEASE.md`` (release-0.7.0 slice 17).

``RELEASE.md`` is generated from the shipped tables (``src/eta_tsopt/library/data``) and the
committed records (``GATE.md``, ``GATE2.md``, ``STALL.md``, ``runs2/SUMMARY.md``, ``PREVIEW.md``).
It is byte-deterministic, holds repo-relative paths only and runs no calculator.

This module also holds the stated CHANGELOG lines (item 5a and 5b of the slice), so that
``tests/unit/test_library_validation.py`` and the file ``CHANGELOG.md`` share one text.

Run: ``uv run --frozen python -I research/cores/v0.7.0/tools/release_report.py`` (writes the file),
or ``--check`` to compare it with the committed one (exit 1 on a difference).
"""

import argparse
import ast
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from eta_tsopt.library.tools import validate_library

HERE: Final = Path(__file__).resolve()
REPO: Final = HERE.parents[4]
ROOT: Final = HERE.parents[1]
DATA: Final = REPO / "src/eta_tsopt/library/data"
OUT: Final = ROOT / "RELEASE.md"

_METAL_SYMBOLS: Final = frozenset(
    "Sc Ti V Cr Mn Fe Co Ni Cu Zn Y Zr Nb Mo Tc Ru Rh Pd Ag Cd La Hf Ta W Re Os Ir Pt Au Hg".split()
)
"""The d-block symbols: a template holding one is a metal core, as ``validate_library`` counts."""

# --------------------------------------------------------------------------- CHANGELOG lines

CHANGELOG_NOT_PROMISED: Final = (
    "- Metal coverage is Pd only. TJ waived the five-family gate for Pd alone: Pd passed the "
    "second Phase G and ships its GFN2 panel; Ni, Pt/Ir, Rh and Ru ship no metal prior or core "
    "in this release.",
    "- The two Phase G records ship as measured: attempt 1 passed 0 of 5 "
    "(research/cores/v0.7.0/GATE.md, diagnosed in DIAGNOSIS.md) and attempt 2 passed 1 of 5, Pd "
    "(GATE2.md, diagnosed in DIAGNOSIS2.md, with the follow-up measurements in "
    "measure-r28/MEASURE_R28.md).",
    "- Ni, Pt/Ir, Rh and Ru move to v0.8.0, starting from those measurements. AC2 does not test "
    "Ni, Pt/Ir or Rh in this release: their held-outs are run only with their panels.",
    "- AC2 does not gate Ru in this release. No Ru [2+2] key ships in v0.7.0, so the Ru "
    "held-outs (two Martínez 2022 [2+2] transition states, kept local-only) cannot reach a "
    "level-1 prediction. Their accuracy is reported, not gated, and they are kept for when a Ru "
    "[2+2] key ships.",
)
"""Item 5a's first four lines (R23, R29; R44 removed ``AC2 gates Pd.`` from the fourth)."""

FIFTH_TEMPLATE: Final = (
    "- AC1's metal targets are reported, not gated, in this release: v0.7.0 ships "
    "{organometallic} organometallic/halide keys and {cores} metal cores across {families} "
    "{noun} ({names}), against the handoff's 40, 15 and five families. Those targets move to "
    "v0.8.0 with Ni, Pt/Ir, Rh and Ru. The organic target (150) and zero findings are gated."
)
"""Item 5a's fifth line (R30), a template rendered from ``validate_library().counts``."""

SIXTH_VARIANTS: Final = {
    "pyrrolyl": (
        "- The Pd C-N reductive elimination type (pd_re_arn) models an N-aryl pyrrole forming, "
        "cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2, not primary-amine coupling "
        "(ArNH2): with an NH2 donor the GFN2 relax bonds the amido N to a cis PH3 "
        "(research/cores/v0.7.0/arn-fix/ARN_FIX.md)."
    ),
    "NH2": (
        "- The Pd C-N reductive elimination type (pd_re_arn) keeps its NH2 donor: with it the "
        "GFN2 relax bonds the amido N to a cis PH3 at 4 of 5 reactants (H, Me, OMe, CF3), and "
        "those runs stop before the band with relax_graph_changed "
        "(research/cores/v0.7.0/arn-fix/ARN_FIX.md)."
    ),
}
"""Item 5a's sixth line (R40, R41), by the donor the ``pd_re_arn`` row of ``TYPES`` names."""

SEVENTH_LINE: Final = (
    "- AC2 does not gate Pd in this release. The Pd held-out (2-chloropyridine oxidative "
    "addition) failed in its reactant relax: in GFN2 the pyridine N binds Pd, from the built "
    "start and from two starts turned away from it "
    "(research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md). With no held-out transition state, "
    "the Pd priors and cores have no out-of-sample test in this release; the AC2 prediction "
    "lines are reported. No AC2 case is gated in v0.7.0."
)
"""Item 5a's seventh line (R44)."""

CHANGELOG_ADDED: Final = (
    "- route --traj and a TrajectoryRecorder constructor keyword on the optimizers, scanners, "
    "prober, CI-NEB and router: every search path is saved as multi-frame XYZ. Off by default; "
    "a result is the same with it on or off.",
    '- diagnostics["checks"]: one record per checked stage, naming the first failed test, the '
    "full frequency spectrum, each soft mode's overlap with the active bonds and each "
    'roll-down\'s outcome. diagnostics["irc"] is unchanged.',
    "- route --only-stage and --max-grad-equiv (only_stage, max_grad_equiv): run one stage "
    "alone, under a hard search-only budget in gradient-equivalents; a refused stage ends with "
    "reason budget_exhausted.",
)
CHANGELOG_CHANGED: Final = (
    "- The scan's default first step is the smaller of today's default and 5.8 / m_w for "
    "bond-only directions (ADR-0072): heavier pairs such as C-Br and C-I start smaller, and "
    "every pair lighter than Pd-Cl keeps today's step.",
    "- Tier 3 starts from the best one-negative-mode step an earlier stage reached, recorded in "
    'diagnostics["tier3_start"], instead of the input geometry; with no such step it starts '
    "from the input geometry as before.",
    "- The constrained relaxation in the scanners and Subspace2NProber may take 500 steps by "
    "default, not 200 (MAX_RELAX_STEPS; ADR-0074): Pd relaxations that stopped on the old cap "
    "now converge, and a relaxation that still fails costs up to 501 gradients. An explicit "
    "max_relax_steps is unchanged.",
)

# --------------------------------------------------------------------------- stated lines

STATED_NI: Final = (
    "The open-shell Ni radical alkyl-aryl reductive elimination is out of scope "
    "(mission section 3.2)."
)
STATED_AC2_LIMIT: Final = (
    "AC2 tests one new substrate class per family at level 1; Ru compares GFN2-derived priors "
    "with a DFT geometry (the advisor's ~0.1 A note); a miss is reported with its number, "
    "never tuned."
)
STATED_APPROVED: Final = "Every shipped value is approved=false (TJ Q2)."
STATED_RU: Final = (
    "AC2[Ru] is reported, not gated, in v0.7.0: no Ru [2+2] key ships, so the two Martinez 2022 "
    "[2+2] held-outs cannot reach a level-1 hit; they are kept, local-only, for when one ships."
)
STATED_PD: Final = (
    "AC2[Pd] is reported, not gated, in v0.7.0: the Pd held-out (2-chloropyridine) failed in "
    "its reactant relax, where GFN2 binds the pyridine N to Pd "
    "(research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md), so there is no held-out TS and the "
    "Pd priors and cores have no out-of-sample test in this release."
)


# --------------------------------------------------------------------------- readers


def metal_families(templates: Sequence[Mapping[str, Any]]) -> list[str]:
    """Return the sorted metal families of the templates that hold a metal (Pt and Ir share one)."""
    found: set[str] = set()
    for template in templates:
        found |= {
            "Pt/Ir" if s in ("Pt", "Ir") else s
            for s in template["core_symbols"]
            if s in _METAL_SYMBOLS
        }
    return sorted(found)


def _load(name: str) -> dict[str, Any]:
    loaded = json.loads((DATA / name).read_text())
    if not isinstance(loaded, dict):
        raise ValueError(f"{name}: not a JSON object")
    return loaded


def _records(item: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [json.loads(raw) for raw in item["provenance"]]


def _first(records: Sequence[Mapping[str, Any]], schemes: Sequence[str]) -> dict[str, Any]:
    for record in records:
        if record.get("scheme") in schemes:
            return dict(record)
    return {}


def pd_re_arn_donor() -> str:
    """Return ``pyrrolyl`` or ``NH2``: the donor the ``pd_re_arn`` row of ``TYPES`` models.

    Raises:
        ValueError: If the row is missing or its model names neither donor.
    """
    tree = ast.parse((HERE.parent / "make_core_template.py").read_text())
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "TYPES"
            and node.value is not None
        ):
            rows = ast.literal_eval(node.value)
            for family, rxn, _tid, model in rows:
                if rxn == "pd_re_arn":
                    for donor in SIXTH_VARIANTS:
                        if donor in model:
                            return donor
                    raise ValueError(f"pd_re_arn model names no known donor: {model}")
    raise ValueError("make_core_template.py: no TYPES row for pd_re_arn")


def render_fifth(counts: Mapping[str, int], names: Sequence[str]) -> str:
    """Return item 5a's fifth line rendered from ``validate_library().counts`` (R30)."""
    families = counts["families"]
    return FIFTH_TEMPLATE.format(
        organometallic=counts["organometallic"],
        cores=counts["cores"],
        families=families,
        noun="family" if families == 1 else "families",
        names=", ".join(names),
    )


def not_promised_lines(counts: Mapping[str, int], names: Sequence[str]) -> list[str]:
    """Return the seven ``Not promised:`` lines of item 5a, in order (R30, R40, R44)."""
    return [
        *CHANGELOG_NOT_PROMISED,
        render_fifth(counts, names),
        SIXTH_VARIANTS[pd_re_arn_donor()],
        SEVENTH_LINE,
    ]


def ac1_line(counts: Mapping[str, int]) -> str:
    """Return the ``AC1`` evidence line (metal counts reported, not gated)."""
    return (
        f"AC1 organic={counts['organic']} organometallic={counts['organometallic']} "
        f"organometallic_bonds={counts['organometallic_bonds']} cores={counts['cores']} "
        f"families={counts['families']} metal_gated=false"
    )


def _file_line(path: Path, prefix: str) -> str:
    """Return the one line of ``path`` that starts with ``prefix``."""
    hits = [ln for ln in path.read_text().splitlines() if ln.startswith(prefix)]
    if len(hits) != 1:
        raise ValueError(f"{path.name}: expected one line starting {prefix!r}, got {len(hits)}")
    return hits[0]


def _after_line(path: Path, prefix: str) -> str:
    """Return the line that follows the line of ``path`` starting with ``prefix``."""
    lines = path.read_text().splitlines()
    index = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
    if len(index) != 1 or index[0] + 1 >= len(lines):
        raise ValueError(f"{path.name}: no unique line starting {prefix!r} with one after it")
    return lines[index[0] + 1]


def _num(value: Any) -> str:
    return "-" if value is None else f"{value:.6f}"


# --------------------------------------------------------------------------- the record


def render() -> str:
    """Return the text of ``RELEASE.md``, from the shipped tables and the committed records."""
    report = validate_library()
    counts = dict(report.counts)
    motifs = _load("motif_priors.json")
    cores = _load("conserved_cores.json")
    metal_cores = [
        t for t in cores["templates"] if any(s in _METAL_SYMBOLS for s in t["core_symbols"])
    ]
    names = metal_families(metal_cores)
    out: list[str] = [
        "# RELEASE v0.7.0: the release record (release_report.py)",
        "",
        "Generated from the shipped tables and the committed records; repo-relative paths only.",
        "",
        "## Library counts",
        "",
        "VALIDATE counts organic={organic} organometallic={organometallic} "
        "organometallic_bonds={organometallic_bonds} cores={cores} families={families}".format(
            **counts
        ),
        "VALIDATE targets "
        + " ".join(f"{k}={'met' if v else 'unmet'}" for k, v in report.targets_met.items()),
        ac1_line(counts),
        render_fifth(counts, names),
        "",
        "## Shipped metal cores",
        "",
    ]
    for t in metal_cores:
        rec = _first(_records(t), ("computed",))
        out.append(
            f"CORE template_id={t['template_id']} reaction_class={t['reaction_class']} "
            f"theory={rec.get('method', '-')} xtb_version={rec.get('xtb_version', '-')} "
            f"eta_tsopt_version={rec.get('eta_tsopt_version', '-')}"
        )
    out += ["", "## Shipped computed priors", ""]
    for e in motifs["entries"]:
        rec = _first(_records(e), ("computed",))
        if rec:
            out.append(
                f"COMPUTED key={e['motif_key']} n={e['sample_count']} "
                f"median={_num(e['median_val'])} iqr={_num(e['iqr_val'])} "
                f"theory={rec.get('theory', '-')}"
            )
    out += ["", "## Comparisons", ""]
    for c in motifs["comparisons"]:
        rec = _first(_records(c), ("lit", "computed_ts", "computed", "mined"))
        out.append(
            f"COMPARISON key={c['motif_key']} scheme={rec.get('scheme', '-')} "
            f"theory={rec.get('theory', '-')} median={_num(c['median_val'])} "
            f"n={c['sample_count']}"
        )
    out += ["", "## Gaps", ""]
    for g in motifs["gaps"]:
        out.append(f"GAP motifs key={g['key']} kind={g['kind']} reason={g['reason']}")
    for g in cores["gaps"]:
        out.append(f"GAP cores template_id={g['template_id']} reason={g['reason']}")
    summary = ROOT / "runs2/SUMMARY.md"
    out += [
        "",
        "## Phase G and the stall record",
        "",
        _file_line(ROOT / "GATE.md", "GATE totals"),
        _file_line(ROOT / "GATE2.md", "GATE totals"),
        _file_line(ROOT / "STALL.md", "STALL2 family=pd"),
        "",
        "## Panel re-run (runs2/SUMMARY.md)",
        "",
        _file_line(summary, "PANEL2"),
        _file_line(summary, "HELDOUT pd"),
        _after_line(summary, "HELDOUT pd"),
        "",
        "## Method preview (PREVIEW.md)",
        "",
        _file_line(ROOT / "PREVIEW.md", "Job 1 ("),
    ]
    out += [ln for ln in (ROOT / "PREVIEW.md").read_text().splitlines() if ln.startswith("METHOD ")]
    out += [
        "",
        "## Stated",
        "",
        STATED_NI,
        STATED_AC2_LIMIT,
        STATED_APPROVED,
        STATED_RU,
        STATED_PD,
        *CHANGELOG_NOT_PROMISED[:3],
        render_fifth(counts, names),
        ac1_line(counts),
        "",
    ]
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    """Write ``RELEASE.md``, or with ``--check`` compare it; return the exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare, do not write")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    text = render()
    if args.check:
        same = args.out.is_file() and args.out.read_text() == text
        print("RELEASE " + ("ok" if same else "DIFFERS"))
        return 0 if same else 1
    args.out.write_text(text)
    print(f"RELEASE wrote {args.out.name} lines={text.count(chr(10))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
