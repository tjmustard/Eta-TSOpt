"""The zoom band (release-0.7.0 slice 43, ADR-W07 = ADR-0073). No GFN2, no calculator job.

The pure functions are tested directly. ``run_band`` runs the LEPS end-point relax and the IDPP
seed, with ``ClimbingImageNEB.optimize`` patched to return scripted bands.
"""

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators.analytical import LEPSCalculator
from eta_tsopt.units import HARTREE_KCAL_MOL

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "research/cores/v0.7.0/tools/band_guess.py"
LEPS_R = [["H", 0.0], ["H", 0.74], ["H", 3.0]]
LEPS_P = [["H", 0.0], ["H", 2.26], ["H", 3.0]]
K = 9


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("band_guess", TOOL)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    exec(compile(TOOL.read_text(), str(TOOL), "exec"), module.__dict__)  # no bytecode
    return module


def _line(path: Path, atoms: list[list[Any]]) -> Path:
    rows = [f"{a[0]} {a[1]} 0.0 0.0" for a in atoms]
    path.write_text("\n".join([str(len(atoms)), "", *rows]) + "\n")
    return path


def _band(
    kcal: list[float],
    path: np.ndarray,
    *,
    converged: bool = True,
    stop: str = "converged",
    **kw: Any,
) -> SimpleNamespace:
    """A scripted ``NEBResult``: energies are kcal/mol above the first row."""
    fields: dict[str, Any] = {
        "converged": converged,
        "stop_reason": stop,
        "path": path,
        "energies_eh": np.asarray(kcal) / HARTREE_KCAL_MOL - 1.0,
        "climbing_index": 1 + int(np.argmax(kcal[1:-1])),
        "n_iter": 7,
        "n_grad_calls": 2 + K * 7,
        "error": None,
        "failing_image": None,
        "failing_coords": None,
    }
    fields.update(kw)
    return SimpleNamespace(**fields)


def _top(peak: int, margin: float, *, rows: int = K + 2) -> list[float]:
    """Energies with the highest interior image at ``peak``, ``margin`` kcal over its neighbours."""
    base = [10.0 - 0.01 * abs(i - peak) for i in range(rows)]
    base[peak] = 10.0 + margin
    base[peak - 1] = base[peak + 1] = 10.0
    base[0] = base[-1] = 0.0 if peak not in (1, rows - 2) else base[0]
    return base


def _script(
    tool: ModuleType, monkeypatch: pytest.MonkeyPatch, plans: list[Any]
) -> list[np.ndarray]:
    """Patch ``optimize`` to return ``plans[i](seed)`` on its i-th call; return the seeds."""
    seeds: list[np.ndarray] = []

    def optimize(self: Any, calculator: Any, template: Any, seed: Any) -> Any:
        seeds.append(np.asarray(seed, dtype=float))
        return plans[len(seeds) - 1](seeds[-1])

    monkeypatch.setattr(tool.ClimbingImageNEB, "optimize", optimize)
    return seeds


def _run(tool: ModuleType, tmp_path: Path) -> tuple[int, dict[str, Any]]:
    r, p = _line(tmp_path / "r.xyz", LEPS_R), _line(tmp_path / "p.xyz", LEPS_P)
    code = tool.run_band(r, p, LEPSCalculator(), 0, 2, tmp_path / "out")
    return code, json.loads((tmp_path / "out/band.json").read_text())


def _guess_comment(tmp_path: Path) -> str:
    return (tmp_path / "out/guess.xyz").read_text().splitlines()[1]


def test_threshold_scales_with_spacing_squared() -> None:
    """Spacing ratios 1, 1/5 and 1/25 give 0.5, 0.02 and 0.005 kcal/mol (the floor)."""
    tool = _tool()
    assert tool.ill_threshold_kcal(1.0, 1.0) == pytest.approx(0.5, abs=1e-12)
    assert tool.ill_threshold_kcal(0.2, 1.0) == pytest.approx(0.02, abs=1e-12)
    assert tool.ill_threshold_kcal(0.04, 1.0) == pytest.approx(0.005, abs=1e-12)
    assert (tool.BAND_K, tool.BAND_MAX_REFINEMENTS) == (9, 2)


def test_arc_seed_ends_steps_and_peak() -> None:
    """Ends exact, ``K + 2`` rows, equal arc-length steps, and ``x[p]`` kept on a seed point."""
    tool = _tool()
    lo, mid, hi = np.zeros(3), np.array([5.0, 0.0, 0.0]), np.array([5.0, 5.0, 0.0])
    rows = tool.arc_seed(lo, mid, hi)
    assert rows.shape == (K + 2, 3)
    assert np.array_equal(rows[0], lo) and np.array_equal(rows[-1], hi)
    steps = np.linalg.norm(np.diff(rows, axis=0), axis=1)
    assert steps[:5] == pytest.approx(1.0, abs=1e-12)  # corner at arc length 5 = row 5
    assert np.any(np.all(np.isclose(rows, mid), axis=1))
    # A corner between seed points: each row sits at arc length i * (a + b) / (K + 1).
    corner = np.array([3.0, 0.0, 0.0])
    rows = tool.arc_seed(lo, corner, hi)
    a_len, b_len = 3.0, float(np.linalg.norm(hi - corner))
    for i, row in enumerate(rows):
        s_i = i * (a_len + b_len) / (K + 1)
        expected = s_i if s_i <= a_len else a_len + float(np.linalg.norm(row - corner))
        measured = float(np.linalg.norm(row - lo)) if s_i <= a_len else expected
        assert measured == pytest.approx(s_i, abs=1e-9)


def test_edge_rule() -> None:
    """A row-1 peak by an original end is ill-defined at any margin; else the margin decides."""
    tool = _tool()
    path = np.cumsum(np.ones((K + 2, 3)), axis=0)
    energies = np.asarray(_top(1, 50.0)) / HARTREE_KCAL_MOL
    original = tool.peak_test(path, energies, [True, True], tool.mean_spacing(path))
    assert original["edge"] is True and original["ill_defined"] is True
    zoom = tool.peak_test(path, energies, [False, True], tool.mean_spacing(path))
    assert zoom["edge"] is False and zoom["ill_defined"] is False
    assert zoom["peak_image"] == 1
    flat = np.asarray(_top(1, 0.001)) / HARTREE_KCAL_MOL
    assert tool.peak_test(path, flat, [False, True], tool.mean_spacing(path))["ill_defined"]
    tie = np.zeros(K + 2)
    tie[4] = tie[6] = 1.0 / HARTREE_KCAL_MOL
    assert tool.peak_test(path, tie, [True, True], 1.0)["peak_image"] == 4  # the lower row


def test_no_zoom_keeps_todays_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A well-defined L0 runs one level; the old keys keep their values."""
    tool = _tool()
    _script(tool, monkeypatch, [lambda s: _band(_top(5, 3.0), s)])
    code, record = _run(tool, tmp_path)
    assert code == 0 and record["failure"] is None
    assert record["converged"] is True and record["n_grad_calls"] == 2 + K * 7
    assert record["image_energies_eh"] == pytest.approx(
        list(np.asarray(_top(5, 3.0)) / HARTREE_KCAL_MOL - 1.0)
    )
    assert [r["level"] for r in record["refinements"]] == [0]
    assert record["peak_ill_defined"] is False and record["zoom_scope"] == "local"
    assert (record["guess_level"], record["guess_image"]) == (0, 5)
    assert _guess_comment(tmp_path) == "guess level=0 image=5"
    assert record["refinements"][0]["parent_level"] is None
    assert record["refinements"][0]["original_ends"] == [True, True]


def test_one_zoom_resolves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An interior L0 flag is followed by a well-defined L1; the hand-off is L1's."""
    tool = _tool()
    plans = [
        lambda s: _band(_top(5, 0.1), s),
        lambda s: _band(_top(4, 2.0), s, n_grad_calls=50, climbing_index=4),
    ]
    seeds = _script(tool, monkeypatch, plans)
    code, record = _run(tool, tmp_path)
    assert code == 0 and len(seeds) == 2 and seeds[1].shape == (K + 2, seeds[0].shape[1])
    levels = record["refinements"]
    assert [lv["level"] for lv in levels] == [0, 1]
    assert levels[0]["ill_defined"] is True and levels[1]["ill_defined"] is False
    assert (levels[1]["parent_level"], levels[1]["parent_images"]) == (0, [4, 6])
    assert levels[1]["original_ends"] == [False, False]
    assert record["guess_level"] == 1 and record["guess_image"] == 4
    assert record["peak_ill_defined"] is False
    assert record["n_grad_calls"] == 2 + K * 7 + 50
    assert levels[0]["n_grad_calls"] == 2 + K * 7
    assert record["image_energies_eh"] == levels[0]["image_energies_eh"]  # L0's profile stays
    assert _guess_comment(tmp_path) == "guess level=1 image=4"


def test_cap_stops_at_two_zooms(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A flat top at every level gives three levels, ``peak_ill_defined: true``, hand-off at L2."""
    tool = _tool()
    seeds = _script(tool, monkeypatch, [lambda s: _band(_top(5, 0.0001), s)] * 4)
    code, record = _run(tool, tmp_path)
    assert code == 0 and len(seeds) == 3
    assert [lv["level"] for lv in record["refinements"]] == [0, 1, 2]
    assert record["peak_ill_defined"] is True and record["guess_level"] == 2
    thresholds = [lv["threshold_kcal"] for lv in record["refinements"]]
    assert thresholds[0] == pytest.approx(0.5) and thresholds[2] >= 0.005
    assert _guess_comment(tmp_path).startswith("guess level=2 ")


def test_failed_zoom_hands_on_l0(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A zoom ending ``max_iter`` is recorded with ``ill_defined: null``; L0's image is handed."""
    tool = _tool()
    plans = [
        lambda s: _band(_top(5, 0.1), s),
        lambda s: _band(_top(5, 0.1), s, converged=False, stop="max_iter"),
    ]
    _script(tool, monkeypatch, plans)
    code, record = _run(tool, tmp_path)
    assert code == 0
    assert record["refinements"][1]["ill_defined"] is None
    assert record["refinements"][1]["stop_reason"] == "max_iter"
    assert record["guess_level"] == 0 and record["guess_image"] == 5
    assert record["peak_ill_defined"] is True


def test_zoom_calculator_error_does_not_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A calculator error at a zoom is recorded in its entry; the run exits 0."""
    tool = _tool()
    plans = [
        lambda s: _band(_top(5, 0.1), s),
        lambda s: _band(
            _top(5, 0.1),
            s,
            converged=False,
            stop="calculator_error",
            error=f"CalculatorError: boom {Path.home()}",
            failing_image=3,
        ),
    ]
    _script(tool, monkeypatch, plans)
    code, record = _run(tool, tmp_path)
    assert code == 0 and record["failure"] is None
    entry = record["refinements"][1]
    assert entry["stop_reason"] == "calculator_error" and entry["failing_image"] == 3
    assert entry["band_error"] == "CalculatorError: boom ~"
    assert record["guess_level"] == 0 and (tmp_path / "out/guess.xyz").is_file()


def test_l0_calculator_error_keeps_today(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A calculator error at L0 keeps ``failure`` and exit 1, with no guess."""
    tool = _tool()
    plan = lambda s: _band(  # noqa: E731
        _top(5, 1.0), s, converged=False, stop="calculator_error", error="E: x", failing_image=2
    )
    _script(tool, monkeypatch, [plan])
    code, record = _run(tool, tmp_path)
    assert code == 1 and record["failure"] == "calculator_error"
    assert record["band_failing_image"] == 2 and not (tmp_path / "out/guess.xyz").exists()
    assert record["peak_ill_defined"] is None and record["guess_level"] is None


def test_edge_window_zooms_on_row_0_and_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An L0 peak at row 1 zooms on rows 0 and 2, with only the reactant end original."""
    tool = _tool()
    plans = [
        lambda s: _band(_top(1, 5.0), s),
        lambda s: _band(_top(5, 2.0), s),
    ]
    seeds = _script(tool, monkeypatch, plans)
    code, record = _run(tool, tmp_path)
    assert code == 0
    level1 = record["refinements"][1]
    assert level1["parent_images"] == [0, 2] and level1["original_ends"] == [True, False]
    assert record["refinements"][0]["edge"] is True
    assert np.array_equal(seeds[1][0], seeds[0][0])  # window end 0 is L0's row 0


def test_unconverged_l0_has_no_zoom(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """L0 not converged: one level, ``peak_ill_defined`` null, today's hand-off rule."""
    tool = _tool()
    _script(tool, monkeypatch, [lambda s: _band(_top(5, 0.1), s, converged=False, stop="max_iter")])
    code, record = _run(tool, tmp_path)
    assert code == 0 and len(record["refinements"]) == 1
    assert record["peak_ill_defined"] is None and record["guess_level"] == 0


def test_constants_match_adr_0073() -> None:
    """The constants equal the values ADR-0073 quotes (read from the ADR file)."""
    tool = _tool()
    text = next((REPO / "lore/ADRs").glob("ADR-0073-*.md")).read_text()
    assert f"max({tool.BAND_ILL_DEFINED_KCAL} × (Δs_L / Δs_0)², {tool.BAND_ILL_FLOOR_KCAL})" in text
    assert f"`BAND_MAX_REFINEMENTS = {tool.BAND_MAX_REFINEMENTS}`" in text
    assert re.search(rf"K = {tool.BAND_K} interior images", text)
    assert f"floor 0.005 kcal/mol, at most {tool.BAND_MAX_REFINEMENTS} zooms" in text
