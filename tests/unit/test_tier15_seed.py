"""AC3: Tier 1.5 seeding from a motif prior table, proven on an IDPP surrogate.

``test_ac3_a6a_seeds_surrogate`` and ``test_ac3_a6b_seeds_surrogate`` are release-gate evidence
(mission release-0.5.0, section 5.12). The surrogate and the synthetic table prove the mechanics:
the targets are met, the collision floors hold, the near-linear angle is excluded, the A6b shift
and clip apply, and the prober accepts the seed. They prove no chemistry; the GFN2 acceptance test
(``tests/acceptance/test_ac3_tier15_xtb.py``) does. The table values here are test inputs.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from tier15_surrogate import IDPPSurrogateCalculator, RaisingCalculator

from eta_tsopt.library import (
    ACTIVE_TOL,
    BONDED_FLOOR_RATIO,
    MIN_NONBONDED_ANG,
    TIER15_STOP_REASONS,
    MotifEntry,
    MotifTable,
    Tier15Seed,
    seed_tier15,
)
from eta_tsopt.opt.objective import Objective
from eta_tsopt.probe.subspace_2n import Subspace2NProber
from eta_tsopt.types import Molecule

pytestmark = pytest.mark.usefixtures("no_network")

DATA = Path(__file__).resolve().parents[1] / "data"
TEST_TABLE = DATA / "motif_priors_test.json"
FIXTURES = {
    "sn2": ("sn2_cl_ch3cl", "reactant.xyz", "product.xyz"),
    "diels_alder": ("diels_alder", "reactant.xyz", "product_nearest.xyz"),
    "pd_phcl": ("pd_phcl", "reactant.xyz", "product.xyz"),
}
SN2_ANGLE_KEY = "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"
SN2_BREAKING = "C_sp3_cn4--breaking:acyclic--Cl_term_cn1"
Coords = NDArray[np.float64]


def read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read a standard XYZ file into symbols and a flat ``(3N,)`` array."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows]).reshape(-1)


def load(name: str) -> tuple[list[str], Coords, Coords, Molecule]:
    """Return the symbols, R, P and the template of one fixture (charge from ``meta.json``)."""
    directory, reactant, product = FIXTURES[name]
    symbols, x_r = read_xyz(DATA / directory / reactant)
    _, x_p = read_xyz(DATA / directory / product)
    meta = DATA / directory / "meta.json"
    charge = int(json.loads(meta.read_text())["charge"]) if meta.exists() else 0
    template = Molecule(
        symbols=symbols,
        coordinates=x_r.reshape(-1, 3).tolist(),
        charge=charge,
        spin_multiplicity=1,
    )
    return symbols, x_r, x_p, template


def surrogate_objective(name: str) -> tuple[Objective, Coords, Coords]:
    """Return an objective on the IDPP surrogate of one fixture, with its R and P."""
    _, x_r, x_p, template = load(name)
    return Objective(IDPPSurrogateCalculator(x_r, x_p), template), x_r, x_p


@pytest.fixture(scope="module")
def table() -> MotifTable:
    """The synthetic test table (it loads only with ``allow_synthetic=True``)."""
    return MotifTable.load(TEST_TABLE, allow_synthetic=True)


_SEEDS: dict[tuple[str, str], Tier15Seed] = {}


def seeded(name: str, mode: str, table: MotifTable) -> Tier15Seed:
    """Return the seed of one reaction and mode, computed once for the module."""
    if (name, mode) not in _SEEDS:
        objective, x_r, x_p = surrogate_objective(name)
        kwargs: dict[str, Any] = (
            {"hammond_shift": True, "delta_e_rxn_eh": 0.2} if mode == "A6b" else {}
        )
        _SEEDS[name, mode] = seed_tier15(objective, x_r, x_p, table, **kwargs)
    return _SEEDS[name, mode]


def probe_outcome(name: str, seed: Tier15Seed) -> str:
    """Run the relaxed prober on a seed and name what happened; it must not raise."""
    _, _, _, template = load(name)
    if name == "sn2":
        objective, _, _ = surrogate_objective(name)
        Subspace2NProber(mode="relaxed").probe(objective, seed.x, seed.active)
        return "ok"
    result = Subspace2NProber(mode="relaxed").probe(
        Objective(RaisingCalculator(), template), seed.x, seed.active
    )
    assert result.stop_reason == "calculator_error"
    return "calculator_error"


def check_seed(seed: Tier15Seed) -> None:
    """Assert the common success conditions of item 11."""
    assert seed.stop_reason == "seeded"
    assert seed.converged
    assert seed.diagnostics["active_max_dev"] <= ACTIVE_TOL
    assert seed.diagnostics["nonbonded_min"] >= MIN_NONBONDED_ANG
    assert seed.diagnostics["bonded_ratio_min"] >= BONDED_FLOOR_RATIO
    assert seed.ready_for_probe


def ac3_line(name: str, seed: Tier15Seed, probe: str) -> str:
    """Return the AC3 evidence line of one reaction and mode."""
    diag = seed.diagnostics
    return (
        f"AC3 rxn={name} mode={seed.mode} stop={seed.stop_reason} "
        f"active_dev={diag['active_max_dev']:.1e} nonbonded_min={diag['nonbonded_min']:.3f} "
        f"bonded_ratio_min={diag['bonded_ratio_min']:.3f} "
        f"excluded={[key for _, key, _ in seed.excluded]} probe={probe}"
    )


# ----------------------------------------------------------------- AC3


def test_ac3_a6a_seeds_surrogate(table: MotifTable) -> None:
    """AC3 (A6a): every reaction seeds on the surrogate, meets its targets and clears the floors."""
    for name in FIXTURES:
        seed = seeded(name, "A6a", table)
        check_seed(seed)
        assert seed.mode == "A6a"
        assert seed.delta_e_source is None
        if name == "sn2":
            assert seed.excluded == (((5, 0, 1), SN2_ANGLE_KEY, "near_linear"),)
            assert [p.kind for p in seed.active] == ["bond", "bond"]
        if name == "diels_alder":
            dihedrals = [i for i, p in enumerate(seed.active) if p.kind == "dihedral"]
            assert dihedrals and all(seed.q_target[i] == 0.0 for i in dihedrals)
            assert seed.excluded == ()
        probe = probe_outcome(name, seed)
        assert probe == ("ok" if name == "sn2" else "calculator_error")
        print(ac3_line(name, seed, probe))


def test_ac3_a6b_seeds_surrogate(table: MotifTable) -> None:
    """AC3 (A6b, ΔE = 0.2 Eh): the shift and the clip apply, and the seeds still pass."""
    shift_max = 0.0
    for name in FIXTURES:
        seed = seeded(name, "A6b", table)
        base = seeded(name, "A6a", table)
        check_seed(seed)
        assert seed.mode == "A6b"
        assert seed.delta_e_source == "caller"
        assert seed.delta_e_rxn_eh == 0.2
        assert seed.keys == base.keys
        shift_max = max(shift_max, float(np.abs(seed.q_target - base.q_target).max()))
        if name == "sn2":
            assert seed.q_target[0] == pytest.approx(2.35 + 0.5 * 0.2)
            assert seed.q_target[1] == 2.40
            assert seed.clipped == (SN2_BREAKING,)
        else:
            assert seed.clipped == ()
        if name == "diels_alder":
            assert seed.q_target[:2] == pytest.approx([2.27 + 0.4 * 0.2] * 2)
            assert seed.q_target[:2] == pytest.approx([2.35, 2.35])
        probe = probe_outcome(name, seed)
        print(ac3_line(name, seed, probe))
    assert shift_max >= 1e-3
    print(f"AC3 a6b_shift_max={shift_max:.3f} clipped={SN2_BREAKING}")


# ----------------------------------------------------------------- tables


def entry_with(source: MotifEntry, **changes: Any) -> MotifEntry:
    """Return a copy of an entry with some fields changed, validated again."""
    return MotifEntry(**{**source.model_dump(), **changes})


def table_without(table: MotifTable, drop: set[str]) -> MotifTable:
    """Return the test table less some keys."""
    return MotifTable([e for e in table.entries if e.motif_key not in drop], allow_synthetic=True)


def test_no_prior_exact_only(table: MotifTable) -> None:
    """F3: a bond with no exact prior is ``no_prior`` at level 1, and seeds at level 2."""
    breaking = table.get(SN2_BREAKING)
    assert breaking is not None
    only_sn2 = MotifTable([breaking], allow_synthetic=True)
    objective, x_r, x_p = surrogate_objective("pd_phcl")
    result = seed_tier15(objective, x_r, x_p, only_sn2)
    assert result.stop_reason == "no_prior"
    assert not result.converged
    assert result.missing_keys == (
        "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
        "Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
    )
    assert objective.n_grad_calls == 0
    assert result.diagnostics["n_grad_calls"] == 0
    assert np.array_equal(result.x, x_r)
    assert result.active == ()

    pd_breaking = table.get("C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd")
    assert pd_breaking is not None
    moved = entry_with(pd_breaking, motif_key="C_sp2_cn3--breaking:acyclic--Cl_term_cn1@Pd")
    swapped = MotifTable(
        [e for e in table.entries if e.motif_key != pd_breaking.motif_key] + [moved],
        allow_synthetic=True,
    )
    objective, x_r, x_p = surrogate_objective("pd_phcl")
    level_one = seed_tier15(objective, x_r, x_p, swapped)
    assert level_one.stop_reason == "no_prior"
    assert level_one.missing_keys == ("C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",)
    assert objective.n_grad_calls == 0
    level_two = seed_tier15(objective, x_r, x_p, swapped, max_fallback_level=2)
    assert level_two.stop_reason == "seeded"
    assert level_two.levels == (1, 1, 2)
    assert level_two.q_target[2] == pytest.approx(2.09)


def test_unseeded_angle(table: MotifTable) -> None:
    """F1: an angle with no prior is left free and listed; the bonds still seed."""
    objective, x_r, x_p = surrogate_objective("sn2")
    result = seed_tier15(objective, x_r, x_p, table_without(table, {SN2_ANGLE_KEY}))
    assert result.stop_reason == "seeded"
    assert result.unseeded == (((5, 0, 1), SN2_ANGLE_KEY),)
    assert result.excluded == ()
    assert [p.kind for p in result.active] == ["bond", "bond"]


def test_require_approved_counts_only_approved_entries(table: MotifTable) -> None:
    """The ``require_approved`` default is off; turning it on finds no unapproved test entry."""
    objective, x_r, x_p = surrogate_objective("sn2")
    result = seed_tier15(objective, x_r, x_p, table, require_approved=True)
    assert result.stop_reason == "no_prior"
    assert len(result.missing_keys) == 2
    default = seeded("sn2", "A6a", table)
    assert default.approved == (False, False)
    assert default.levels == (1, 1)
    assert default.theories == (None, None)


# ----------------------------------------------------------------- ΔE


def test_delta_e_paths(table: MotifTable) -> None:
    """A6b: a caller ΔE, a single-point ΔE (2 extra calls), a NaN ΔE and a failing calculator."""
    objective, x_r, x_p = surrogate_objective("sn2")
    bad = seed_tier15(objective, x_r, x_p, table, hammond_shift=True, delta_e_rxn_eh=float("nan"))
    assert bad.stop_reason == "invalid_delta_e"
    assert not bad.converged
    assert math.isnan(bad.delta_e_rxn_eh or 0.0)
    assert objective.n_grad_calls == 0

    with_caller = Objective(IDPPSurrogateCalculator(x_r, x_p), objective.template)
    energy_r = with_caller.at(x_r).energy_eh
    energy_p = with_caller.at(x_p).energy_eh
    caller = Objective(IDPPSurrogateCalculator(x_r, x_p), objective.template)
    given = seed_tier15(
        caller, x_r, x_p, table, hammond_shift=True, delta_e_rxn_eh=energy_p - energy_r
    )
    measured = Objective(IDPPSurrogateCalculator(x_r, x_p), objective.template)
    single = seed_tier15(measured, x_r, x_p, table, hammond_shift=True)
    assert given.stop_reason == single.stop_reason == "seeded"
    assert given.delta_e_source == "caller"
    assert single.delta_e_source == "single_point"
    assert single.delta_e_rxn_eh == pytest.approx(energy_p - energy_r, abs=1e-12)
    assert measured.n_grad_calls - caller.n_grad_calls == 2
    assert single.diagnostics["n_grad_calls"] - given.diagnostics["n_grad_calls"] == 2
    assert np.allclose(single.q_target, given.q_target, atol=1e-12)

    raising = Objective(RaisingCalculator(), objective.template)
    for kwargs in ({"hammond_shift": True}, {}):
        failed = seed_tier15(raising, x_r, x_p, table, **kwargs)
        assert failed.stop_reason == "calculator_error"
        assert not failed.converged


# ----------------------------------------------------------------- arguments and stops


def test_bad_arguments(table: MotifTable) -> None:
    """Each argument error of item 1 is a ``ValueError``; nothing else raises it."""
    objective, x_r, x_p = surrogate_objective("sn2")
    with pytest.raises(ValueError, match="x_r"):
        seed_tier15(objective, x_r[:-3], x_p, table)
    with pytest.raises(ValueError, match="x_p"):
        seed_tier15(objective, x_r, np.append(x_p, 0.0), table)
    for level in (0, 4, -1):
        with pytest.raises(ValueError, match="max_fallback_level"):
            seed_tier15(objective, x_r, x_p, table, max_fallback_level=level)
    for fmax in (0.0, -1e-3, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="fmax"):
            seed_tier15(objective, x_r, x_p, table, fmax=fmax)
    for steps in (0, -5):
        with pytest.raises(ValueError, match="max_steps"):
            seed_tier15(objective, x_r, x_p, table, max_steps=steps)
    with pytest.raises(ValueError, match="delta_e_rxn_eh"):
        seed_tier15(objective, x_r, x_p, table, delta_e_rxn_eh=0.1)
    assert objective.n_grad_calls == 0


def test_stops_return_a_seed_and_never_raise(table: MotifTable) -> None:
    """Each stop is a ``Tier15Seed`` with a stop reason of the declared set."""
    assert len(set(TIER15_STOP_REASONS)) == len(TIER15_STOP_REASONS) == 9
    objective, x_r, x_p = surrogate_objective("sn2")
    capped = seed_tier15(objective, x_r, x_p, table, max_steps=1)
    assert capped.stop_reason == "relax_not_converged"
    assert not capped.converged
    assert capped.diagnostics["relax_converged"] is False
    assert capped.active and capped.diagnostics["active_max_dev"] is None

    first = table.get("C_sp3_cn4--forming:acyclic--Cl_none_cn0")
    assert first is not None

    def with_forming(value: float) -> MotifTable:
        return MotifTable(
            [
                entry_with(first, median_val=value) if e.motif_key == first.motif_key else e
                for e in table.entries
            ],
            allow_synthetic=True,
        )

    for value, reason in ((1e9, "enforce_failed"), (1e4, "coordinate_error")):
        objective, x_r, x_p = surrogate_objective("sn2")
        stopped = seed_tier15(objective, x_r, x_p, with_forming(value))
        assert stopped.stop_reason == reason
        assert not stopped.converged
        assert np.array_equal(stopped.x, x_r) or reason == "coordinate_error"


def test_collision_and_drift_stops(table: MotifTable, monkeypatch: pytest.MonkeyPatch) -> None:
    """The collision floor and the drift tolerance are checked at the result.

    The surrogate cannot crowd a real seed, so each floor is raised for one call; the seeds
    themselves are the ones of ``test_ac3_a6a_seeds_surrogate``.
    """
    monkeypatch.setattr("eta_tsopt.library.seed.MIN_NONBONDED_ANG", 5.0)
    objective, x_r, x_p = surrogate_objective("sn2")
    crowded = seed_tier15(objective, x_r, x_p, table)
    assert crowded.stop_reason == "collision"
    assert not crowded.converged
    assert crowded.diagnostics["nonbonded_min"] < 5.0
    monkeypatch.setattr("eta_tsopt.library.seed.MIN_NONBONDED_ANG", MIN_NONBONDED_ANG)
    monkeypatch.setattr("eta_tsopt.library.seed.BONDED_FLOOR_RATIO", 2.0)
    objective, x_r, x_p = surrogate_objective("sn2")
    assert seed_tier15(objective, x_r, x_p, table).stop_reason == "collision"
    monkeypatch.setattr("eta_tsopt.library.seed.BONDED_FLOOR_RATIO", BONDED_FLOOR_RATIO)
    monkeypatch.setattr("eta_tsopt.library.seed.ACTIVE_TOL", -1.0)
    objective, x_r, x_p = surrogate_objective("sn2")
    assert seed_tier15(objective, x_r, x_p, table).stop_reason == "active_drift"


def test_result_is_read_only(table: MotifTable) -> None:
    """The geometry and the targets of a seed cannot be written."""
    seed = seeded("sn2", "A6a", table)
    assert not seed.x.flags.writeable
    assert not seed.q_target.flags.writeable
    assert seed.x.shape == (18,)
    assert seed.q_target.shape == (len(seed.active),)
    with pytest.raises(ValueError, match="read-only"):
        seed.x[0] = 0.0
