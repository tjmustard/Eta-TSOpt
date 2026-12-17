"""Slice 41 (OPR.0.7.0.41): the scan's first step scales inversely with mass (TJ #5; ADR-0072)."""

import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import numpy as np
import pytest

from eta_tsopt import CalculatorRunError, InternalPrimitive, Molecule
from eta_tsopt.library import diff_reactant_product
from eta_tsopt.opt import Objective
from eta_tsopt.router.universal import UniversalTSRouter
from eta_tsopt.scan import BracketedBisectionScanner, CartesianSingleCoordScanner
from eta_tsopt.scan.cutoff import (
    CUTOFF_K_ANG_DA,
    K_INIT_ANG_DA,
    compute_step_cutoff,
    default_masses,
    initial_step_mass,
    mass_atoms,
)

REPO = Path(__file__).resolve().parents[2]
PANEL = REPO / "tests" / "data" / "metal"
HALIDES = ("cl", "br", "i")
BOND = InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0)


def _xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def _setup(
    scanner: Any, symbols: list[str], x0: np.ndarray, active: Any, direction: Any, **kwargs: Any
) -> Any:
    """Run the scanner's own ``_setup`` (it evaluates nothing) on an objective stub."""
    objective = SimpleNamespace(template=SimpleNamespace(symbols=tuple(symbols)))
    return scanner._setup(
        objective,
        x0.ravel(),
        tuple(active),
        direction,
        masses=kwargs.get("masses"),
        k_eff=None,
        motif_max_bound=None,
        bystander_exempt=(),
    )


def _today(symbols: list[str], active: Any) -> float:
    """What the default first step was before the rule: ``max(0.1, 2 x step cutoff)``."""
    values = default_masses(symbols)
    sums = [values[a] + values[b] for a, b in map(mass_atoms, active)]
    return max(0.1, 2.0 * compute_step_cutoff(sums))


def _panel(halide: str) -> tuple[list[str], np.ndarray, Any, np.ndarray]:
    """The router's actives and unit direction on a panel fixture's ``r_run``/``p_run``."""
    folder = PANEL / f"pd_oa_ar{halide}" / "H"
    symbols, xr = _xyz(folder / "r_run.xyz")
    _, xp = _xyz(folder / "p_run.xyz")
    diff = diff_reactant_product(symbols, xr, xp)
    run = SimpleNamespace(
        reaction=None, diff=diff, reactant=xr.ravel(), product=xp.ravel(), diagnostics={}
    )
    reaction = UniversalTSRouter._reaction(cast(Any, None), cast(Any, run))
    return symbols, xr, reaction.actives, np.asarray(reaction.unit)


def _single_bond(symbols: list[str], r0: float = 2.0) -> tuple[list[str], np.ndarray]:
    return symbols, np.array([[0.0, 0.0, 0.0], [r0, 0.0, 0.0]])


@pytest.mark.parametrize("scanner_type", [BracketedBisectionScanner])
def test_halide_order_and_formula(scanner_type: Any) -> None:
    """Cl > Br > I, each equal to ``min(today, K_INIT / m_w)`` computed here (R34: no anchor)."""
    steps: dict[str, float] = {}
    for halide in HALIDES:
        symbols, xr, active, unit = _panel(halide)
        assert all(p.kind == "bond" for p in active) and len(active) == 2
        values = default_masses(symbols)
        sums = [values[a] + values[b] for a, b in map(mass_atoms, active)]
        m_w = float(sum(u * u * s for u, s in zip(unit, sums, strict=True)))
        setup = _setup(scanner_type(), symbols, xr, active, unit)
        assert setup.initial_step == pytest.approx(
            min(_today(symbols, active), K_INIT_ANG_DA / m_w), abs=1e-12
        )
        assert initial_step_mass(sums, unit) == pytest.approx(m_w, abs=1e-12)
        steps[halide] = setup.initial_step
    assert steps["cl"] > steps["br"] > steps["i"]


@pytest.mark.parametrize(
    ("symbols", "expected"),
    [
        (["C", "C"], 0.2),
        (["C", "H"], 0.24),
        (["O", "H"], 0.24),
        (["H", "H"], 0.24),
    ],
)
@pytest.mark.parametrize("scanner_type", [BracketedBisectionScanner, CartesianSingleCoordScanner])
def test_light_pairs_keep_today(symbols: list[str], expected: float, scanner_type: Any) -> None:
    """Every pair lighter than the Pd-Cl anchor keeps today's step (F3 table under the min)."""
    s, x0 = _single_bond(symbols, 1.5)
    setup = _setup(scanner_type(), s, x0, [BOND], [1.0])
    assert setup.initial_step == pytest.approx(expected, abs=1e-12)
    assert setup.initial_step == pytest.approx(_today(s, [BOND]), abs=1e-12)
    # The rule would give K_INIT / m_w, which is the larger of the two for these masses.
    values = default_masses(s)
    assert K_INIT_ANG_DA / (values[0] + values[1]) >= setup.initial_step


def test_heavy_pair_gets_the_rule() -> None:
    """A Pd-I bond (m_w = 233.8 Da) is smaller than the floor: K_INIT / m_w."""
    s, x0 = _single_bond(["Pd", "I"], 2.7)
    setup = _setup(BracketedBisectionScanner(), s, x0, [BOND], [1.0])
    values = default_masses(s)
    assert setup.initial_step == pytest.approx(K_INIT_ANG_DA / (values[0] + values[1]), abs=1e-12)
    assert setup.initial_step < 0.1
    assert setup.initial_step > setup.step_cutoff


def test_angle_direction_keeps_today() -> None:
    """A direction with an angle keeps today's default and records ``m_w_da`` as ``None``."""
    symbols = ["Pd", "I", "C"]
    x0 = np.array([[0.0, 0.0, 0.0], [2.7, 0.0, 0.0], [0.0, 2.0, 0.0]])
    angle = InternalPrimitive(kind="angle", atoms=(1, 0, 2), weight=1.0)
    active = [BOND, angle]
    setup = _setup(BracketedBisectionScanner(), symbols, x0, active, [1.0, 1.0])
    assert setup.initial_step == pytest.approx(_today(symbols, active), abs=1e-12)
    assert setup.m_w is None and setup.k_init is None


def test_explicit_step_wins() -> None:
    """An explicit ``initial_step`` is used as given; the guard on it is unchanged."""
    s, x0 = _single_bond(["Pd", "I"], 2.7)
    setup = _setup(BracketedBisectionScanner(initial_step=0.15), s, x0, [BOND], [1.0])
    assert setup.initial_step == 0.15
    assert setup.m_w is None and setup.k_init is None
    with pytest.raises(ValueError, match="step cutoff"):
        _setup(BracketedBisectionScanner(initial_step=0.005), s, x0, [BOND], [1.0])


def test_guard_when_the_rule_crosses_the_clip() -> None:
    """A synthetic mass past the 0.008 Å clip leaves ``K_INIT / m_w`` at or below the cutoff."""
    s, x0 = _single_bond(["C", "C"], 1.5)
    # m_w = 1000 Da: K_INIT / m_w = 0.0058 Å <= the clipped cutoff 0.008 Å.
    with pytest.raises(ValueError, match="step cutoff"):
        _setup(BracketedBisectionScanner(), s, x0, [BOND], [1.0], masses=[500.0, 500.0])


def test_initial_step_mass_is_none_on_a_bad_direction() -> None:
    """``None`` for a length mismatch or a zero norm; else the weighted sum."""
    assert initial_step_mass([30.0, 40.0], [1.0]) is None
    assert initial_step_mass([30.0, 40.0], [0.0, 0.0]) is None
    assert initial_step_mass([30.0, 40.0], [1.0, 0.0]) == pytest.approx(30.0)
    assert initial_step_mass([30.0, 40.0], [3.0, 4.0]) == pytest.approx(0.36 * 30 + 0.64 * 40)
    assert K_INIT_ANG_DA == 5.8 and CUTOFF_K_ANG_DA == 2.4


def test_scan_diagnostics_record_m_w_and_k_init() -> None:
    """The scan's diagnostics carry both keys; ``initial_step`` stays the resolved step."""

    class Flat:
        calls = 0

        def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> Any:
            raise CalculatorRunError("boom")

    molecule = Molecule(
        symbols=["Pd", "I"],
        coordinates=[[0.0, 0.0, 0.0], [2.7, 0.0, 0.0]],
        charge=0,
        spin_multiplicity=2,
    )
    # A failed pre-relax is enough: the diagnostics are assembled for every outcome.
    objective = Objective(Flat(), molecule)  # type: ignore[arg-type]
    result = BracketedBisectionScanner().scan(
        objective, molecule.coords_array().ravel(), [BOND], [1.0]
    )
    values = default_masses(["Pd", "I"])
    expected_mw = values[0] + values[1]
    assert result.diagnostics["k_init_ang_da"] == K_INIT_ANG_DA
    assert result.diagnostics["m_w_da"] == pytest.approx(expected_mw)
    assert result.diagnostics["initial_step"] == pytest.approx(K_INIT_ANG_DA / expected_mw)
    json.dumps(result.diagnostics, allow_nan=False)
    assert math.isfinite(result.diagnostics["initial_step"])
