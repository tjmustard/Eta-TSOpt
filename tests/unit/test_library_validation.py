"""AC1, AC2 and the release record of v0.7.0 (release-0.7.0 slice 17).

AC1 asserts ``validate_library()`` on the shipped tables: zero findings and the organic count at the
handoff's target. The metal targets are printed, not asserted (R30). AC2 predicts every active bond
of a held-out reaction from the shipped level-1 priors and measures it against the held-out TS. In
v0.7.0 neither family is gated: Ru's accuracy is reported (R23) and the Pd held-out has no TS (R44),
so each case asserts its inputs only. No GFN2 runs here; nothing is written outside ``tmp_path``.
"""

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library.tools import (
    HANDOFF_TARGETS,
    inspect_reaction_priors,
    measure_bonds,
    validate_library,
)

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO: Final = Path(__file__).resolve().parents[2]
TOOLS: Final = REPO / "research/cores/v0.7.0/tools"
CORES: Final = REPO / "research/cores/v0.7.0"
AC2_ACCURACY_MAX_ANG: Final = 0.12
"""The handoff's number (mission section 5.1): a level-1 prior must land within it of the TS."""


def _tool(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    path = TOOLS / f"{name}.py"
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


HELPER: Final = _tool("ru_heldout")
REPORT: Final = _tool("release_report")
# Resolved once, at import: guard_home points HOME at tmp_path inside every test, so the default
# root (under Path.home()) would be wrong there.
RU_ROOT: Final[Path] = HELPER.heldout_root()

PD_DIR: Final = REPO / "tests/data/heldout/pd"
PD_VERDICT: Final = CORES / "heldout/pd/verdict.json"
PD_FAIL: Final = "FAIL:band:relax_graph_changed"
RU_CASES: Final = ("TS_trans", "TS_cis")


def _symbols(path: Path) -> list[str]:
    """Return the element symbols of an XYZ file, in order."""
    lines = path.read_text().splitlines()
    return [ln.split()[0] for ln in lines[2 : 2 + int(lines[0])]]


def _fmt(value: float | None) -> str:
    return "-" if value is None else f"{value:.6f}"


def _bonds(r_key: Path, p_key: Path) -> list[Any]:
    """Return the shipped level-1 ``PriorRow`` of every active bond (angles and dihedrals out)."""
    report = inspect_reaction_priors(r_key, p_key, max_level=1)
    return [row for row in report.priors if row.kind == "bond"]


def test_ac1_validate_shipped() -> None:
    """AC1: zero findings and the organic target; the metal counts are reported, not gated (R30)."""
    report = validate_library()
    counts = dict(report.counts)
    print(REPORT.ac1_line(counts))
    # The inputs bind: a missing count key raises here, whatever the metal numbers are.
    for key in HANDOFF_TARGETS:
        assert key in counts
        assert key in report.targets_met
    assert list(report.findings) == []
    assert counts["organic"] >= HANDOFF_TARGETS["organic"]
    assert report.targets_met["organic"]


def _pd_case() -> None:
    """AC2[Pd], report-only (R44): inputs bind, the prediction is printed and never asserted."""
    r_key, p_key = PD_DIR / "r_key.xyz", PD_DIR / "p_key.xyz"
    for path in (r_key, p_key, PD_VERDICT):
        assert path.is_file(), f"AC2 family=Pd {path.name} FAIL:absent"
    assert _symbols(r_key) == _symbols(p_key)
    verdict = json.loads(PD_VERDICT.read_text())
    assert verdict["verdict"] == "FAIL", verdict
    assert verdict["reason"] == "band:relax_graph_changed", verdict
    rows = _bonds(r_key, p_key)
    misses = 0
    for row in rows:
        hit = row.level == 1
        misses += not hit
        print(
            f"AC2 family=Pd heldout=2-chloropyridine bond={row.key} hit={1 if hit else 'miss'} "
            f"pred={_fmt(row.median_val if hit else None)} ref=n/a err=n/a pass=n/a"
        )
    print(
        f"AC2 family=Pd bonds={len(rows)} misses={misses} max_abs_err=n/a pass=n/a "
        f"gated=false heldout={PD_FAIL}"
    )


def _ru_case() -> None:
    """AC2[Ru], report-only (R23): inputs bind (R10), the accuracy is printed and never asserted."""
    states = HELPER.status(RU_ROOT)
    rows_all: list[tuple[str, Any, float | None]] = []
    for case in RU_CASES:
        wanted = [rel for rel in states if rel.startswith(f"ru/{case}")]
        bad = {states[rel] for rel in wanted} - {"ok"}
        if bad:
            tag = "FAIL:sha256" if "FAIL:sha256" in bad else "FAIL:absent"
            print(f"AC2 family=Ru heldout={case} {tag}")
    assert all(state == "ok" for state in states.values()), states
    for case in RU_CASES:
        r_key = RU_ROOT / f"ru/{case}/r_key.xyz"
        p_key = RU_ROOT / f"ru/{case}/p_key.xyz"
        ts = RU_ROOT / f"ru/{case}.xyz"
        assert _symbols(ts) == _symbols(r_key) == _symbols(p_key), case
        for row in _bonds(r_key, p_key):
            hit = row.level == 1
            ref = measure_bonds(ts, [list(row.atoms[:2])])[0]
            err = abs(row.median_val - ref) if hit else None
            ok = hit and err is not None and err < AC2_ACCURACY_MAX_ANG
            print(
                f"AC2 family=Ru heldout={case} bond={row.key} hit={1 if hit else 'miss'} "
                f"pred={_fmt(row.median_val if hit else None)} ref={ref:.6f} "
                f"err={_fmt(err)} pass={ok}"
            )
            rows_all.append((case, row, err if ok else None))
    errors = [e for _, row, e in rows_all if e is not None]
    misses = sum(row.level != 1 for _, row, _ in rows_all)
    ok_all = bool(rows_all) and len(errors) == len(rows_all)
    worst = f"{max(errors):.6f}" if errors else "n/a"
    print(
        f"AC2 family=Ru bonds={len(rows_all)} misses={misses} max_abs_err={worst} "
        f"pass={ok_all} gated=false"
    )


@pytest.mark.parametrize("family", ["Pd", "Ru"])
def test_ac2_heldout_accuracy(family: str) -> None:
    """AC2: the level-1 priors against each held-out TS; reported, not gated, in v0.7.0."""
    {"Pd": _pd_case, "Ru": _ru_case}[family]()


def _lines(path: Path) -> list[str]:
    return path.read_text().splitlines()


def test_release_record_regenerates(tmp_path: Path) -> None:
    """RELEASE.md regenerates byte-identical; CHANGELOG.md holds each stated line exactly once."""
    out = tmp_path / "RELEASE.md"
    assert REPORT.main(["--out", str(out)]) == 0
    committed = CORES / "RELEASE.md"
    assert out.read_bytes() == committed.read_bytes()
    assert "/home/" not in committed.read_text()

    counts = dict(validate_library().counts)
    cores = json.loads((REPO / "src/eta_tsopt/library/data/conserved_cores.json").read_text())
    names = REPORT.metal_families(
        [t for t in cores["templates"] if set(t["core_symbols"]) & REPORT._METAL_SYMBOLS]
    )
    changelog = _lines(REPO / "CHANGELOG.md")
    not_promised = REPORT.not_promised_lines(counts, names)
    assert len(not_promised) == 7
    expected = [
        *REPORT.CHANGELOG_ADDED,
        *REPORT.CHANGELOG_CHANGED,
        *not_promised,
    ]
    assert len(expected) == 13
    for line in expected:
        assert changelog.count(line) == 1, line
    # The sixth line is the donor the pd_re_arn row of TYPES models, and only that one.
    donor = REPORT.pd_re_arn_donor()
    for other, text in REPORT.SIXTH_VARIANTS.items():
        assert changelog.count(text) == (1 if other == donor else 0), other
    # R44 removed the Pd gate from the fourth line.
    assert not REPORT.CHANGELOG_NOT_PROMISED[3].endswith("AC2 gates Pd.")
    assert not any(line.endswith("AC2 gates Pd.") for line in changelog)
