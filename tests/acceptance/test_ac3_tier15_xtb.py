"""AC3 on GFN2-xTB: Tier 1.5 seeding on three real reactions, the release gate of v0.5.0.

For SN2 (Cl- + CH3Cl), Diels-Alder and Pd(PH3)2 + PhCl, in A6a and A6b, ``seed_tier15`` must seed
on a real surface and clear the collision floors, and the seed must be ready for the prober. The
table is the shipped one where it seeds the reaction; otherwise the synthetic test table is used
and the printed line says so, so GFN2 still checks the mechanics. A6b uses a caller ΔE of 0.2 Eh,
as the surrogate tests do, so the shifted targets do not depend on the unrelaxed fixture energies.

The test needs a real xtb binary: with ``ETA_TSOPT_REQUIRE_XTB=1`` a missing xtb is a failure,
otherwise the test skips. A skipped run is not AC3 evidence. It lives outside ``tests/unit``, so
``pytest tests/unit`` never collects it.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray

import eta_tsopt.library
from eta_tsopt.calculators.xtb_cli import XTBCliCalculator
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.library import (
    BONDED_FLOOR_RATIO,
    MIN_NONBONDED_ANG,
    MotifTable,
    Tier15Seed,
    seed_tier15,
)
from eta_tsopt.opt.objective import Objective
from eta_tsopt.probe.subspace_2n import Subspace2NProber
from eta_tsopt.types import Molecule

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unit"))
from tier15_surrogate import RaisingCalculator  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
SHIPPED = Path(eta_tsopt.library.__file__).resolve().parent / "data" / "motif_priors.json"
TEST_TABLE = DATA / "motif_priors_test.json"
FIXTURES = {
    "sn2": ("sn2_cl_ch3cl", "reactant.xyz", "product.xyz"),
    "diels_alder": ("diels_alder", "reactant.xyz", "product_nearest.xyz"),
    "pd_phcl": ("pd_phcl", "reactant.xyz", "product.xyz"),
}
DELTA_E_A6B = 0.2
Coords = NDArray[np.float64]


def _read_xyz(path: Path) -> tuple[list[str], Coords]:
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows]).reshape(-1)


def _load(name: str) -> tuple[Coords, Coords, Molecule]:
    """Return R, P and the template of one fixture (charge from ``meta.json``, else 0)."""
    directory, reactant, product = FIXTURES[name]
    symbols, x_r = _read_xyz(DATA / directory / reactant)
    _, x_p = _read_xyz(DATA / directory / product)
    meta = DATA / directory / "meta.json"
    charge = int(json.loads(meta.read_text())["charge"]) if meta.exists() else 0
    template = Molecule(
        symbols=symbols,
        coordinates=x_r.reshape(-1, 3).tolist(),
        charge=charge,
        spin_multiplicity=1,
    )
    return x_r, x_p, template


def _xtb_version(calculator: XTBCliCalculator) -> str:
    """First ``--version`` line of the binary that mentions a version, stripped."""
    completed = subprocess.run(
        [str(calculator.binary), "--version"], capture_output=True, text=True, timeout=60
    )
    for line in completed.stdout.splitlines():
        if "version" in line:
            return line.strip()
    return "unknown"


def _seed(
    name: str, mode: str, calculator: XTBCliCalculator, shipped: MotifTable | None, test: MotifTable
) -> tuple[Tier15Seed, str, Objective, Molecule]:
    """Seed on the shipped table if it seeds this reaction, else on the test table."""
    x_r, x_p, template = _load(name)
    kwargs = {"hammond_shift": True, "delta_e_rxn_eh": DELTA_E_A6B} if mode == "A6b" else {}
    if shipped is not None:
        objective = Objective(calculator, template)
        seed = seed_tier15(objective, x_r, x_p, shipped, **kwargs)
        if seed.stop_reason != "no_prior":
            return seed, "shipped", objective, template
        print(f"AC3gfn2 rxn={name} table=shipped stop=no_prior keys={list(seed.missing_keys)}")
    objective = Objective(calculator, template)
    return seed_tier15(objective, x_r, x_p, test, **kwargs), "test", objective, template


@pytest.mark.acceptance_xtb
def test_ac3_tier15_gfn2() -> None:
    """AC3: every reaction seeds on GFN2 in both modes, clears the floors and is probe-ready."""
    try:
        calculator = XTBCliCalculator()
    except CalculatorUnavailableError as error:
        if os.environ.get("ETA_TSOPT_REQUIRE_XTB") == "1":
            pytest.fail("AC3 requires xtb (ETA_TSOPT_REQUIRE_XTB=1): " + str(error))
        pytest.skip(str(error))
    version = _xtb_version(calculator)
    shipped = MotifTable.load(SHIPPED) if SHIPPED.exists() else None
    test_table = MotifTable.load(TEST_TABLE, allow_synthetic=True)

    for name in FIXTURES:
        for mode in ("A6a", "A6b"):
            seed, table_name, objective, template = _seed(
                name, mode, calculator, shipped, test_table
            )
            assert seed.stop_reason == "seeded", (name, mode, table_name, seed.stop_reason)
            assert seed.ready_for_probe
            diag = seed.diagnostics
            assert diag["active_max_dev"] <= 1e-6
            assert diag["nonbonded_min"] >= MIN_NONBONDED_ANG
            assert diag["bonded_ratio_min"] >= BONDED_FLOOR_RATIO
            if name == "sn2":
                # A real probe, on GFN2: it must not raise.
                Subspace2NProber(mode="relaxed").probe(objective, seed.x, seed.active)
            else:
                # Readiness only: the prober checks the angles before its first evaluation.
                result = Subspace2NProber(mode="relaxed").probe(
                    Objective(RaisingCalculator(), template), seed.x, seed.active
                )
                assert result.stop_reason == "calculator_error"
            print(
                f"AC3gfn2 rxn={name} table={table_name} mode={mode} stop={seed.stop_reason} "
                f"active_dev={diag['active_max_dev']:.1e} "
                f"nonbonded_min={diag['nonbonded_min']:.3f} "
                f"bonded_ratio_min={diag['bonded_ratio_min']:.3f} xtb={version}"
            )
