"""Conserved-core matching, projection and the Tier 1 gate (slice 01-core-projection).

``test_ac1_projection_surrogate`` and ``test_ac1_two_fragment_spectators_kept`` are release-gate
evidence (mission release-0.6.0, section 5.12). The surrogate and the synthetic cores prove the
mechanics, not chemistry.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from numpy.typing import NDArray
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CalculatorError
from eta_tsopt.library import (
    CLASH_MIN_ANG,
    CORE_FIT_RMSD_MAX_ANG,
    CORE_MAX_MATCHES,
    TIER1_GATE_EH_PER_ANG,
    CoreProjection,
    CoreTemplate3D,
    covalent_graph,
    match_core,
    project_conserved_core,
    projection,
)
from eta_tsopt.opt.irc import IRCVerifier
from eta_tsopt.opt.minimize import GeodesicMinimizer
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.types import EvalResult, InternalPrimitive, Molecule
from eta_tsopt.units import BOHR_ANGSTROM

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

DATA = Path(__file__).resolve().parents[1] / "data"
SYNTHETIC = json.dumps({"scheme": "synthetic", "note": "test geometry"}, sort_keys=True)
Coords = NDArray[np.float64]

# The surrogate's saddle core, centroid frame (test_core_surrogate_saddle re-derives it).
SURROGATE_CORE = [
    [-0.941562, -0.938635, 0.0],
    [0.941562, -0.929816, 0.0],
    [-0.941562, 0.938635, 0.0],
    [0.941562, 0.929816, 0.0],
]
DA_SMARTS = "[#6:1]~[#6:2]~[#6:3]~[#6:4].[#6:5]~[#6:6]"


def bonds(*pairs: tuple[int, int]) -> list[InternalPrimitive]:
    """Return weight-1 bond primitives."""
    return [InternalPrimitive(kind="bond", atoms=p, weight=1.0) for p in pairs]


def make_template(
    smarts: str, symbols: list[str], coords: Any, actives: list[InternalPrimitive]
) -> CoreTemplate3D:
    """Return a synthetic template."""
    return CoreTemplate3D(
        template_id="synthetic_v1",
        reaction_class="test",
        core_smarts=smarts,
        core_symbols=symbols,
        core_coords=np.asarray(coords).tolist(),
        active_primitives=actives,
        expected_imag_freq_range=None,
        approved=False,
        provenance=[SYNTHETIC],
    )


SURROGATE_TEMPLATE = make_template(
    "[#6:1]~[#6:2].[#6:3]~[#6:4]", ["C"] * 4, SURROGATE_CORE, bonds(*surrogate.SIDES)
)


def read_da() -> tuple[list[str], Coords]:
    """Read the Diels-Alder reactant fixture."""
    lines = (DATA / "diels_alder" / "reactant.xyz").read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def da_template() -> CoreTemplate3D:
    """The reactant's own six carbons, centred, with the dienophile shifted by 0.1."""
    _, x = read_da()
    core = x[:6].copy()
    core[4:] += [0.1, 0.0, 0.0]
    return make_template(DA_SMARTS, ["C"] * 6, core - core.mean(axis=0), bonds((0, 5), (3, 4)))


def surrogate_objective(**kwargs: Any) -> Objective:
    """Return an objective on the surrogate at R."""
    return Objective(surrogate.CoreSurrogate(**kwargs), surrogate.molecule(surrogate.reactant()))


def test_constants() -> None:
    """The stated rules have the values the spec gives."""
    assert TIER1_GATE_EH_PER_ANG == 0.08
    assert CORE_FIT_RMSD_MAX_ANG == 0.5
    assert CORE_MAX_MATCHES == 10000
    assert CLASH_MIN_ANG == 0.5


def test_core_surrogate_saddle() -> None:
    """The saddle, its IRC verdict and its R, P and saddle graphs."""
    symbols, x0 = surrogate.SYMBOLS, surrogate.saddle_start()
    objective = surrogate_objective()
    coords = GeodesicInternals(symbols, bonds(*surrogate.SIDES))
    ts = GeodesicPRFOOptimizer(coords, fmax=1e-6, max_steps=300).optimize(objective, x0)
    assert ts.converged
    x = ts.ts_molecule.coords_array()
    assert ts.energy_ha == pytest.approx(surrogate.SADDLE_ENERGY_EH, abs=1e-5)
    lowest = np.linalg.eigvalsh(surrogate.CoreSurrogate().hessian(x))[0]
    assert lowest == pytest.approx(surrogate.SADDLE_LOWEST_EIGENVALUE, abs=1e-4)
    np.testing.assert_allclose(x[:4] - x[:4].mean(axis=0), SURROGATE_CORE, atol=1e-4)

    assert covalent_graph(symbols, surrogate.reactant()) == surrogate.R_BONDS
    assert covalent_graph(symbols, x) == surrogate.SADDLE_BONDS

    report = IRCVerifier(
        lambda: GeodesicMinimizer(GeodesicInternals(symbols), fmax=1e-4, max_steps=500),
        mode="eigenvalues",
    ).verify(objective, x.reshape(-1))
    assert report.irc_verified
    assert report.forward is not None and report.backward is not None
    ends = {covalent_graph(symbols, e.x) for e in (report.forward, report.backward)}
    assert ends == {surrogate.R_BONDS, surrogate.P_BONDS}


def test_surrogate_gradient_matches_finite_difference() -> None:
    """The analytic gradient is right."""
    calculator = surrogate.CoreSurrogate(hindered=True)
    x = surrogate.reactant() + 0.05 * np.random.default_rng(0).standard_normal(18)

    def energy(flat: Coords) -> float:
        return calculator.energy_gradient(flat.reshape(-1, 3))[0]

    numeric = [(energy(x + s) - energy(x - s)) / 2e-5 for s in 1e-5 * np.eye(18)]
    analytic = calculator.energy_gradient(x.reshape(-1, 3))[1].reshape(-1)
    np.testing.assert_allclose(analytic, numeric, atol=1e-8)


def test_match_diels_alder(monkeypatch: pytest.MonkeyPatch) -> None:
    """Four matches on the fixture; a lower cap sets truncated."""
    symbols, x = read_da()
    match = match_core(symbols, x, da_template())
    assert match.matched and not match.truncated
    assert match.n_matches == 4
    assert set(match.atom_map) == set(range(6))
    graph = covalent_graph(symbols, x)
    chain = match.atom_map[:4]
    assert all(tuple(sorted(pair)) in graph for pair in zip(chain, chain[1:], strict=False))
    assert not match.x_fit.flags.writeable

    monkeypatch.setattr(projection, "CORE_MAX_MATCHES", 2)
    assert match_core(symbols, x, da_template()).truncated


def snapped_geometry(
    symbols: list[str], x: Coords, template: CoreTemplate3D, monkeypatch: pytest.MonkeyPatch
) -> Coords:
    """Return the geometry the relaxation starts from, captured at the minimiser."""
    seen: list[Coords] = []
    original = GeodesicMinimizer.minimize

    def spy(self: GeodesicMinimizer, objective: Objective, x0: Any) -> Any:
        seen.append(np.array(x0))
        return original(self, objective, x0)

    monkeypatch.setattr(GeodesicMinimizer, "minimize", spy)
    molecule = Molecule(
        symbols=symbols, coordinates=x.reshape(-1, 3).tolist(), charge=0, spin_multiplicity=1
    )
    project_conserved_core(
        Objective(Flat(), molecule), x.reshape(-1), template, max_steps=1, fmax=1e-12
    )
    monkeypatch.setattr(GeodesicMinimizer, "minimize", original)
    assert len(seen) == 1
    return seen[0]


class Flat:
    """A zero-energy surface: only the snap matters to its user."""

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Return zero energy and forces."""
        return EvalResult(energy_hartree=0.0, forces_hartree_per_bohr=np.zeros((state.n_atoms, 3)))


def test_ac1_two_fragment_spectators_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """The snap loses and adds no spectator bond."""
    da_symbols, da_x = read_da()
    cases = [
        (surrogate.SYMBOLS, surrogate.reactant(), SURROGATE_TEMPLATE),
        (da_symbols, da_x.reshape(-1), da_template()),
    ]
    for symbols, x, template in cases:
        core = set(match_core(symbols, x, template).atom_map)
        snapped = snapped_geometry(symbols, x, template, monkeypatch)
        before = {e for e in covalent_graph(symbols, x) if not set(e) <= core}
        after = {e for e in covalent_graph(symbols, snapped) if not set(e) <= core}
        assert before - after == set()
        assert after - before == set()
        assert before
    print("AC1 spectators fragments=2 lost=0 new=0")


def test_ac1_projection_surrogate() -> None:
    """R projects, passes the gate and P-RFO converges."""
    objective = surrogate_objective()
    result = project_conserved_core(objective, surrogate.reactant(), SURROGATE_TEMPLATE)
    assert result.stop_reason == "projected" and result.relax_converged
    assert result.matched and result.atom_map == (0, 1, 2, 3) and result.n_matches == 8
    assert result.core_rmsd < 0.01
    assert result.gate_passed and result.gate_norm < TIER1_GATE_EH_PER_ANG
    assert result.n_grad_calls == objective.n_grad_calls and result.n_hess_calls == 0
    assert result.diagnostics["template_id"] == "synthetic_v1"
    assert [p.atoms for p in result.active] == list(surrogate.SIDES)
    kept = {(0, 4), (2, 5)} <= covalent_graph(surrogate.SYMBOLS, result.x)
    assert kept
    coords = GeodesicInternals(surrogate.SYMBOLS, result.active)
    ts = GeodesicPRFOOptimizer(coords).optimize(objective, result.x)
    assert ts.converged
    print(
        f"AC1 surrogate core_rmsd={result.core_rmsd:.2e} relax={result.relax_converged} "
        f"spectator_bonds_kept={kept} gate_norm={result.gate_norm:.6f} "
        f"prfo_converged={ts.converged}"
    )


def test_hindered_surrogate_trips_the_gate() -> None:
    """The hindered variant exceeds the gate."""
    result = project_conserved_core(
        surrogate_objective(hindered=True), surrogate.reactant(), SURROGATE_TEMPLATE
    )
    assert result.stop_reason == "projected"
    assert result.gate_norm > TIER1_GATE_EH_PER_ANG and not result.gate_passed
    print(f"gate hindered gate_norm={result.gate_norm:.6f}")


class Springs:
    """Harmonic pair springs, so the gradient is a known sum of bond rows."""

    def __init__(self, springs: dict[tuple[int, int], float], rest: Coords) -> None:
        """Hold the pair forces."""
        self.springs = springs
        self.rest = rest.reshape(-1, 3)

    def gradient(self, positions: Coords) -> Coords:
        """Return the gradient of the pair forces."""
        out = np.zeros_like(positions)
        for (i, j), force in self.springs.items():
            delta = positions[j] - positions[i]
            unit = delta / np.linalg.norm(delta)
            out[i] -= force * unit
            out[j] += force * unit
        return out

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Return the forces in eta's units."""
        gradient = self.gradient(state.coords_array())
        return EvalResult(energy_hartree=0.0, forces_hartree_per_bohr=-gradient * BOHR_ANGSTROM)


# A tetrahedron of carbons: its six pair distances are independent.
TETRA = 1.5 / np.sqrt(8.0) * np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
TETRA_TEMPLATE = make_template(
    "[#6:1]1~[#6:2]~[#6:3]~[#6:4]~1", ["C"] * 4, TETRA - TETRA.mean(axis=0), bonds((0, 1))
)


def tetra_projection(springs: dict[tuple[int, int], float]) -> CoreProjection:
    """Project the tetrahedron core under the given pair forces."""
    molecule = Molecule(
        symbols=["C"] * 4, coordinates=TETRA.tolist(), charge=0, spin_multiplicity=1
    )
    objective = Objective(Springs(springs, TETRA), molecule)
    return project_conserved_core(objective, TETRA.reshape(-1), TETRA_TEMPLATE)


def test_gate_norm_is_the_active_multiplier() -> None:
    """A force on the active row is the gate norm."""
    atom_map = match_core(["C"] * 4, TETRA, TETRA_TEMPLATE).atom_map
    active = (atom_map[0], atom_map[1])
    result = tetra_projection({active: 0.05})
    assert result.stop_reason == "projected"
    assert result.gate_norm == pytest.approx(0.05, abs=1e-10)


def test_gate_ignores_strain_on_a_non_active_pair() -> None:
    """F7: non-active strain does not leak."""
    atom_map = match_core(["C"] * 4, TETRA, TETRA_TEMPLATE).atom_map
    result = tetra_projection({(atom_map[2], atom_map[3]): 0.5})
    assert result.stop_reason == "projected"
    assert result.gate_norm < 1e-10
    assert result.core_cart_grad_norm > 0.1


def test_clash_is_coordinate_error() -> None:
    """A clash after the snap stops without a call."""
    # The core snaps to the origin. Spectator 5 is unbonded, so it keeps its place: 0.3 from
    # where core atom 0 lands. Everything else starts far away.
    x = surrogate.reactant().reshape(-1, 3) + [100.0, 0.0, 0.0]
    x[5] = np.array(SURROGATE_CORE[0]) + [0.0, 0.0, 0.3]
    objective = Objective(surrogate.CoreSurrogate(), surrogate.molecule(x))
    result = project_conserved_core(objective, x.reshape(-1), SURROGATE_TEMPLATE)
    assert result.stop_reason == "coordinate_error"
    assert result.n_grad_calls == 0 and np.isnan(result.gate_norm) and not result.gate_passed


def test_max_steps_is_relax_failed() -> None:
    """A capped relaxation is relax_failed."""
    result = project_conserved_core(
        surrogate_objective(hindered=True),
        surrogate.reactant(),
        SURROGATE_TEMPLATE,
        max_steps=1,
    )
    assert result.stop_reason == "relax_failed" and not result.relax_converged
    assert np.isnan(result.gate_norm) and not result.gate_passed


def test_no_match_makes_no_call() -> None:
    """No match spends nothing."""
    template = make_template(
        "[#7:1]~[#7:2]", ["N", "N"], [[-0.6, 0, 0], [0.6, 0, 0]], bonds((0, 1))
    )
    objective = surrogate_objective()
    result = project_conserved_core(objective, surrogate.reactant(), template)
    assert result.stop_reason == "no_match" and not result.matched
    assert objective.n_grad_calls == 0 and result.n_grad_calls == 0 and result.active == ()


class Boom(CalculatorError):
    """A marked calculator error."""


class FailsOnCall:
    """Raise ``Boom`` on one numbered call."""

    def __init__(self, inner: Any, call: int) -> None:
        """Wrap a calculator."""
        self.inner, self.call, self.n = inner, call, 0

    def evaluate(self, state: Any, **kwargs: Any) -> EvalResult:
        """Evaluate, or raise on the chosen call."""
        self.n += 1
        if self.n == self.call:
            raise Boom("boom")
        result: EvalResult = self.inner.evaluate(state, **kwargs)
        return result


@pytest.mark.parametrize("stage", ["relaxation", "gate"])
def test_calculator_error_propagates(stage: str) -> None:
    """A calculator failure is raised unchanged."""
    clean = project_conserved_core(surrogate_objective(), surrogate.reactant(), SURROGATE_TEMPLATE)
    # The gate's gradient call is the last one of a clean run.
    call = clean.n_grad_calls if stage == "gate" else 1
    calculator = FailsOnCall(surrogate.CoreSurrogate(), call)
    objective = Objective(calculator, surrogate.molecule(surrogate.reactant()))
    with pytest.raises(Boom):
        project_conserved_core(objective, surrogate.reactant(), SURROGATE_TEMPLATE)
    assert calculator.n == call


@pytest.mark.parametrize(
    ("x", "kwargs"),
    [
        (np.zeros(3), {}),
        (np.full(18, np.nan), {}),
        (surrogate.reactant(), {"tier1_gate": 0.0}),
        (surrogate.reactant(), {"max_steps": 0}),
    ],
)
def test_bad_arguments_raise(x: Coords, kwargs: dict[str, Any]) -> None:
    """Bad arguments raise before any call."""
    objective = surrogate_objective()
    with pytest.raises(ValueError):
        project_conserved_core(objective, x, SURROGATE_TEMPLATE, **kwargs)
    assert objective.n_grad_calls == 0


def test_inputs_unchanged() -> None:
    """Neither x nor the template is modified."""
    x = surrogate.reactant()
    before_x, before_template = x.copy(), SURROGATE_TEMPLATE.model_dump()
    result = project_conserved_core(surrogate_objective(), x, SURROGATE_TEMPLATE)
    np.testing.assert_array_equal(x, before_x)
    assert SURROGATE_TEMPLATE.model_dump() == before_template
    assert not result.x.flags.writeable
