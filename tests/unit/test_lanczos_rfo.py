"""US-001 to US-004: B0, the Hessian-free Lanczos-RFO saddle search (slice 04, Q3-C).

Every calculator that a B0 run sees raises ``RuntimeError`` on ``hessian=True``. The exact
Hessians the HVP tests compare against are computed outside B0, from separate objects.
"""

import dataclasses
from types import SimpleNamespace

import numpy as np
import pytest

from eta_tsopt import CalculatorRunError, CoordinateError
from eta_tsopt.calculators import LEPSCalculator, MullerBrownCalculator
from eta_tsopt.calculators.analytical import (
    MB_SADDLES,
    _result,
    leps_state,
    muller_brown_state,
)
from eta_tsopt.coords import CartesianCoordinates, GeodesicInternals
from eta_tsopt.opt import (
    FMAX_PHYSICAL,
    FMAX_SURFACE,
    LANCZOS_STOP_REASONS,
    GeodesicLanczosRFO,
    LanczosResult,
    Objective,
)
from eta_tsopt.opt import lanczos as lanczos_module
from eta_tsopt.opt.lanczos import (
    HVP_EPSILON,
    HVP_EPSILON_CARTESIAN,
    MAX_LANCZOS,
    _projected_model,
    _ReducedHVP,
)
from eta_tsopt.opt.minimize import reduced_basis
from eta_tsopt.types import Molecule
from eta_tsopt.units import BOHR_ANGSTROM

# The bent H3 start of test_ac5_leps (150 degrees, 0.80 and 1.10 Angstrom).
_THETA = np.radians(150.0)
LEPS_START = np.array(
    [-0.80, 0.0, 0.0, 0.0, 0.0, 0.0, -1.10 * np.cos(_THETA), 1.10 * np.sin(_THETA), 0.0]
)
MB_START = np.array([-0.5, 1.0, 0.0])
NEAR_SADDLE = np.array([MB_SADDLES[0][0] + 0.15, MB_SADDLES[0][1], 0.0])
HVP_TOLERANCE = 1e-5


class NoHessian:
    """A calculator that raises if B0 ever asks for a Hessian."""

    def __init__(self, inner):
        """Wrap ``inner``."""
        self.inner = inner

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate without a Hessian, or raise."""
        if hessian:
            raise RuntimeError("B0 asked for a Hessian")
        return self.inner.evaluate(state, forces=forces, hessian=False)


class OneAtom:
    """A one-particle test surface, given in Hartree and Angstrom; it has no Hessian."""

    def __init__(self, surface):
        """Set ``surface(x) -> (energy, gradient)``."""
        self.surface = surface

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, or raise when a Hessian is asked for."""
        if hessian:
            raise RuntimeError("B0 asked for a Hessian")
        energy, gradient = self.surface(state.coords_array().ravel())
        return SimpleNamespace(
            energy_hartree=energy,
            forces_hartree_per_bohr=-np.reshape(gradient, (1, 3)) * BOHR_ANGSTROM,
            hessian_hartree_per_bohr2=None,
        )


def quadratic(*curvatures):
    """Return a Hessian-free calculator for ``sum(k x^2) / 2``."""
    k = np.array(curvatures, dtype=np.float64)
    return OneAtom(lambda x: (0.5 * float(k @ x**2), k * x))


class Morse:
    """A rotation-invariant pairwise Morse surface (D in Hartree, a in 1/Angstrom)."""

    def __init__(self, reference, depth=0.05, alpha=1.5, allow_hessian=False):
        """Set the equilibrium distances from ``reference``, flat ``(3N,)``."""
        r = reference.reshape(-1, 3)
        self.n = len(r)
        self.depth, self.alpha = depth, alpha
        self.r0 = np.linalg.norm(r[:, None] - r[None], axis=-1)
        self.allow_hessian = allow_hessian

    def energy_gradient(self, x):
        """Return the energy and the flat gradient at ``x``."""
        pos = x.reshape(-1, 3)
        energy, gradient = 0.0, np.zeros_like(pos)
        for i in range(self.n):
            for j in range(i + 1, self.n):
                d = pos[i] - pos[j]
                r = np.linalg.norm(d)
                e = np.exp(-self.alpha * (r - self.r0[i, j]))
                energy += self.depth * (1.0 - e) ** 2
                de = 2.0 * self.depth * (1.0 - e) * self.alpha * e
                gradient[i] += de * d / r
                gradient[j] -= de * d / r
        return energy, gradient.ravel()

    def hessian(self, x, h=1e-5):
        """Return the central difference of the analytic gradient."""
        matrix = np.zeros((x.size, x.size))
        for k in range(x.size):
            step = np.zeros(x.size)
            step[k] = h
            matrix[:, k] = (
                self.energy_gradient(x + step)[1] - self.energy_gradient(x - step)[1]
            ) / (2.0 * h)
        return 0.5 * (matrix + matrix.T)

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate; a Hessian only for the reference object."""
        if hessian and not self.allow_hessian:
            raise RuntimeError("B0 asked for a Hessian")
        x = state.coords_array().ravel()
        energy, gradient = self.energy_gradient(x)
        matrix = self.hessian(x) if hessian else np.zeros((x.size, x.size))
        return _result(energy, gradient, matrix, forces=forces, hessian=hessian)


class Bath:
    """MB on atom 0 (x, y), a stiff z, and a coupled harmonic bath on the other 18 components."""

    def __init__(self):
        """Draw the bath constants from ``default_rng(0)``."""
        rng = np.random.default_rng(0)
        a = rng.standard_normal((18, 18))
        self.k = a @ a.T / 18 + 0.5 * np.eye(18)
        self.c = 0.05 * rng.standard_normal(18)
        self.mb = MullerBrownCalculator()

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate the energy and gradient; raise when a Hessian is asked for."""
        if hessian:
            raise RuntimeError("B0 asked for a Hessian")
        x = state.coords_array().ravel()
        e0 = self.mb.evaluate(muller_brown_state(*x[:3]), forces=True, hessian=False)
        g0 = -np.array(e0.forces_hartree_per_bohr).ravel() / BOHR_ANGSTROM
        y, xy = x[3:], x[:2]
        energy = e0.energy_hartree + 0.5 * y @ self.k @ y + (self.c @ y) * (xy @ xy)
        gradient = np.concatenate([g0, self.k @ y])
        gradient[:2] += 2.0 * (self.c @ y) * xy
        gradient[3:] += self.c * (xy @ xy)
        return _result(energy, gradient, np.zeros((x.size, x.size)), forces=forces, hessian=False)


class Wrapped:
    """Coordinates that delegate to ``inner``, log their calls and can fail a back-transform."""

    def __init__(self, inner, fail=None):
        """Wrap ``inner``; ``fail(index, dq)`` says whether back-transform ``index`` fails."""
        self._inner = inner
        self._fail = fail
        self.step_norms = []
        self.events = []

    def __getattr__(self, name):
        """Delegate everything else."""
        return getattr(self._inner, name)

    def build(self, x):
        """Log and build."""
        self.events.append("build")
        self._inner.build(x)

    def step_cartesian(self, x, dq, mask=None):
        """Log, apply, and report non-convergence where ``fail`` says so."""
        dq = np.asarray(dq, dtype=np.float64)
        index = len(self.step_norms)
        norm = float(np.linalg.norm(dq))
        self.step_norms.append(norm)
        self.events.append("hvp" if abs(norm - HVP_EPSILON) <= 1e-12 else "move")
        result = self._inner.step_cartesian(x, dq, mask)
        if self._fail is not None and self._fail(index, dq):
            return dataclasses.replace(result, converged=False)
        return result


def fail_hvp_displacements(index, dq):
    """Fail every back-transform whose weighted displacement has length ``HVP_EPSILON``."""
    return abs(float(np.linalg.norm(dq)) - HVP_EPSILON) <= 1e-12


def assert_vocabulary(result):
    """(h) A stop reason is one of the documented ones."""
    assert result.diagnostics["stop_reason"] in LANCZOS_STOP_REASONS


def position(result):
    """Return the final flat coordinates."""
    return result.ts_molecule.coords_array().ravel()


def mb_run(x0=MB_START, *, coords=None, calculator=None, **settings):
    """Run B0 on Müller-Brown; returns the result and the objective."""
    objective = Objective(
        NoHessian(calculator or MullerBrownCalculator()), muller_brown_state(0, 0)
    )
    settings.setdefault("fmax", FMAX_SURFACE)
    optimizer = GeodesicLanczosRFO(
        coords or CartesianCoordinates(1, project_rigid=False), **settings
    )
    return optimizer.optimize(objective, x0), objective


def one_atom_run(calculator, **settings):
    """Run B0 from the origin on a one-particle calculator; returns the result."""
    objective = Objective(calculator, muller_brown_state(0, 0))
    settings.setdefault("fmax", FMAX_SURFACE)
    optimizer = GeodesicLanczosRFO(CartesianCoordinates(1, project_rigid=False), **settings)
    return optimizer.optimize(objective, np.zeros(3))


# ---- (a) the Hessian-vector product, both paths --------------------------------------------


def surface(name):
    """Return the exact calculator, the run calculator, template, coordinates and point."""
    if name == "mb":
        x = MB_START
        template = muller_brown_state(*x)
        return (
            MullerBrownCalculator(),
            NoHessian(MullerBrownCalculator()),
            template,
            (CartesianCoordinates(1, project_rigid=False)),
            x,
        )
    if name == "leps":
        template = leps_state(LEPS_START)
        return (
            LEPSCalculator(),
            NoHessian(LEPSCalculator()),
            template,
            (GeodesicInternals(["H"] * 3)),
            LEPS_START,
        )
    ref_pos = np.array(
        [
            [1.6, 0.2, 0.3],
            [0.4, 1.7, -0.2],
            [-1.2, 1.0, 0.5],
            [-1.0, -1.3, -0.4],
            [0.7, -1.5, 0.6],
            [0.2, 0.1, 1.8],
        ]
    )
    reference = np.concatenate([np.zeros(3), ref_pos.ravel()])
    x = reference + 0.15 * np.random.default_rng(5).standard_normal(21)
    template = Molecule(
        symbols=["H"] * 7, coordinates=x.reshape(-1, 3).tolist(), charge=0, spin_multiplicity=2
    )
    return (
        Morse(reference, allow_hessian=True),
        Morse(reference),
        template,
        GeodesicInternals(["H"] * 7),
        x,
    )


SURFACES = ["mb", "leps", "morse"]


class HVPCase:
    """One surface at one point: the built coordinates, the exact reduced reference, the HVP."""

    def __init__(self, name, coords=None):
        """Build ``name``; ``coords`` replaces the coordinates by a wrapper of them."""
        exact, run, template, inner, x = surface(name)
        self.x = np.array(x, dtype=np.float64)
        inner.build(self.x)
        self.coords = inner if coords is None else coords(inner)
        self.basis = reduced_basis(inner, self.x)
        value = Objective(exact, template).at(self.x, hessian=True)
        g, h = value.gradient_eh_per_ang, value.hessian_eh_per_ang2
        self.reference = self.basis.u_r.T @ inner.hessian_to_internal(self.x, h, g) @ self.basis.u_r
        self.objective = Objective(run, template)
        self.gradient = self.objective.at(self.x).gradient_eh_per_ang
        self.hvp = _ReducedHVP(
            self.objective,
            self.coords,
            self.x,
            self.basis,
            self.gradient,
            epsilon=HVP_EPSILON,
            epsilon_cartesian=HVP_EPSILON_CARTESIAN,
        )

    def units(self):
        """Return three seeded unit reduced vectors."""
        rng = np.random.default_rng(0)
        vectors = rng.standard_normal((3, self.basis.rank))
        return [v / np.linalg.norm(v) for v in vectors]

    def calls(self):
        """Return the gradient calls spent since the setup."""
        return self.objective.n_grad_calls - 1


def relative_error(value, reference):
    """Return ``|value - reference| / |reference|``."""
    return float(np.linalg.norm(value - reference) / np.linalg.norm(reference))


@pytest.mark.parametrize("name", SURFACES)
def test_hvp_internal_path_matches_the_exact_hessian(name):
    """(a1) The internal path is within 1e-5 of the exact reduced product, at 2 gradient calls."""
    case = HVPCase(name)
    for u in case.units():
        before = case.calls()
        product = case.hvp.internal(u)
        assert product is not None
        assert case.calls() - before == 2
        assert relative_error(product, case.reference @ u) <= HVP_TOLERANCE
    assert case.objective.n_hess_calls == 0


@pytest.mark.parametrize("name", SURFACES)
def test_hvp_cartesian_path_matches_the_exact_hessian(name):
    """(a2) The Cartesian path is within 1e-5 of the exact reduced product, at 2 gradient calls."""
    case = HVPCase(name)
    for u in case.units():
        before = case.calls()
        product = case.hvp.cartesian(u)
        assert case.calls() - before == 2
        assert relative_error(product, case.reference @ u) <= HVP_TOLERANCE
    assert case.objective.n_hess_calls == 0


@pytest.mark.parametrize("name", SURFACES)
def test_hvp_paths_agree(name):
    """(a3) The two paths agree within the stated 1e-5 relative tolerance."""
    case = HVPCase(name)
    for u in case.units():
        internal, cartesian = case.hvp.internal(u), case.hvp.cartesian(u)
        assert np.linalg.norm(internal - cartesian) <= HVP_TOLERANCE * np.linalg.norm(cartesian)
        product, path = case.hvp(u)
        assert path == "internal"
        assert np.array_equal(product, internal)


@pytest.mark.parametrize("name", SURFACES)
@pytest.mark.parametrize("failing", ["both", "minus"])
def test_forced_back_transform_failure_falls_back_for_that_product(name, failing):
    """(a4) A failed back-transform gives the Cartesian result, with no retry at a smaller step."""
    sides = {0, 1} if failing == "both" else {1}
    # The first back-transform of a product is the + side, the second the - side.
    case = HVPCase(name, coords=lambda inner: Wrapped(inner, lambda i, dq: i in sides))
    plain = HVPCase(name)
    for u in case.units():
        # The wrapper indexes back-transforms by its log, so clearing it restarts the + / - count.
        case.coords.step_norms.clear()
        before = case.calls()
        product, path = case.hvp(u)
        assert path == "cartesian"
        assert case.calls() - before == 2
        assert len(case.coords.step_norms) == 2
        assert np.array_equal(product, plain.hvp.cartesian(u))
    assert case.objective.n_hess_calls == 0


def test_forced_failure_in_a_run_uses_the_cartesian_path_throughout():
    """(a5) Failing every HVP displacement: every product falls back and the run still converges."""
    plain, _ = mb_run()
    coords = Wrapped(CartesianCoordinates(1, project_rigid=False), fail_hvp_displacements)
    result, objective = mb_run(coords=coords)
    diagnostics = result.diagnostics
    assert result.converged, diagnostics
    assert diagnostics["n_hvp_fallbacks"] == sum(diagnostics["lanczos_iterations"]) > 0
    assert all(path == "cartesian" for run in diagnostics["hvp_paths"] for path in run)
    assert objective.n_hess_calls == 0
    assert np.linalg.norm(position(result)[:2] - position(plain)[:2]) <= 1e-6
    assert_vocabulary(result)


@pytest.mark.parametrize("name", ["mb", "leps", "morse"])
def test_an_unforced_run_uses_the_internal_path_only(name):
    """(a5) With nothing failing every product is internal and no fallback is counted."""
    exact, run, template, coords, x = surface(name)
    objective = Objective(run, template)
    fmax = FMAX_SURFACE if name == "mb" else FMAX_PHYSICAL
    optimizer = GeodesicLanczosRFO(coords, fmax=fmax, max_steps=8)
    result = optimizer.optimize(objective, x)
    diagnostics = result.diagnostics
    assert diagnostics["n_hvp_fallbacks"] == 0
    assert diagnostics["hvp_paths"]
    assert all(path == "internal" for run_paths in diagnostics["hvp_paths"] for path in run_paths)
    assert result.n_hess_calls == 0
    assert_vocabulary(result)


def test_no_rebuild_between_a_macro_steps_build_and_its_last_product():
    """(a6) F21: both displacements of every product share one build; one build per point."""
    coords = Wrapped(CartesianCoordinates(1, project_rigid=False))
    result, _ = mb_run(coords=coords)
    diagnostics = result.diagnostics
    assert result.converged
    segments = " ".join(coords.events).split("build")[1:]
    assert len(segments) == diagnostics["n_steps"] + 1
    for segment, iterations in zip(segments, diagnostics["lanczos_iterations"], strict=True):
        assert segment.split().count("hvp") == 2 * iterations


# ---- (b) F2: the projected replacement ------------------------------------------------------


def test_projected_model_has_the_lanczos_pair_as_an_eigenpair():
    """(b) F2: the Ritz vector is an eigenvector of the spliced model with eigenvalue theta1."""
    case = HVPCase("leps")
    h_r = (
        case.basis.u_r.T
        @ case.coords.hessian_to_internal(case.x, np.eye(9), case.gradient)
        @ case.basis.u_r
    )
    h_r = 0.5 * (h_r + h_r.T)
    lanczos = lanczos_module.lanczos_lowest(
        lambda u: case.hvp(u)[0], np.ones(case.basis.rank), max_iter=case.basis.rank
    )
    model = _projected_model(h_r, lanczos.theta1, lanczos.vector)
    assert np.linalg.norm(model @ lanczos.vector - lanczos.theta1 * lanczos.vector) <= 1e-10
    assert np.allclose(model, model.T, atol=0.0)
    # Outside the pair the model is the model Hessian.
    projector = np.eye(len(h_r)) - np.outer(lanczos.vector, lanczos.vector)
    assert np.allclose(projector @ model @ projector, projector @ h_r @ projector, atol=1e-12)


# ---- (c) F1: the n = 21 bath ----------------------------------------------------------------


def test_bath_n21_converges_with_partial_krylov_and_no_hessian():
    """(c) F1: four runs on MB + a stiff bath (n = 21) converge with no Hessian call."""
    rng = np.random.default_rng(2)
    for k in range(4):
        sx, sy = MB_SADDLES[k % 2]
        head = [sx + 0.05 * rng.standard_normal(), sy + 0.05 * rng.standard_normal(), 0.0]
        x0 = np.concatenate([head, 0.05 * rng.standard_normal(18)])
        template = Molecule(
            symbols=["H"] * 7, coordinates=x0.reshape(-1, 3).tolist(), charge=0, spin_multiplicity=2
        )
        objective = Objective(Bath(), template)
        optimizer = GeodesicLanczosRFO(
            CartesianCoordinates(7, project_rigid=False), fmax=FMAX_SURFACE
        )
        result = optimizer.optimize(objective, x0)
        diagnostics = result.diagnostics
        assert result.converged, (k, diagnostics)
        distance = min(np.hypot(*(position(result)[:2] - np.array(s))) for s in MB_SADDLES)
        assert distance < 1e-3
        assert result.n_hess_calls == 0
        assert min(diagnostics["lanczos_iterations"]) < 21
        bound = (2 * MAX_LANCZOS + 1) * diagnostics["n_steps"] + 2 * 21 + 1
        assert result.n_grad_calls <= bound
        assert_vocabulary(result)


# ---- (d)-(e) the verdicts -------------------------------------------------------------------


def test_bowl_is_not_a_saddle():
    """(d) US-004: a minimum with a zero gradient stops as not_a_saddle before any step."""
    result = one_atom_run(quadratic(2.0, 2.0, 2.0))
    assert result.diagnostics["stop_reason"] == "not_a_saddle"
    assert not result.converged
    assert result.diagnostics["n_steps"] == 0
    assert_vocabulary(result)


def test_index_two_is_a_higher_order_saddle():
    """(e) F3: two distinct negative curvatures stop as higher_order_saddle."""
    result = one_atom_run(quadratic(-2.0, -4.0, 10.0))
    assert result.diagnostics["stop_reason"] == "higher_order_saddle"
    assert not result.converged
    assert result.diagnostics["lambda_2"][-1] < 0
    assert_vocabulary(result)


def test_a_degenerate_negative_pair_passes_as_converged():
    """(e) The documented limit: Krylov sees one copy of a degenerate eigenvalue."""
    result = one_atom_run(quadratic(-2.0, -2.0, 10.0))
    assert result.diagnostics["stop_reason"] == "converged"
    assert result.converged
    assert result.diagnostics["lambda_2"][-1] > 0
    assert_vocabulary(result)


# ---- (f) F10: the Lanczos-sign guard --------------------------------------------------------


def forged(rank, theta1=0.5):
    """Return a converged Lanczos result with a non-negative lowest value."""
    vector = np.zeros(rank)
    vector[0] = 1.0
    vector.flags.writeable = False
    return LanczosResult(
        theta1=theta1,
        vector=vector,
        theta2=float("nan"),
        residual=0.0,
        n_iter=1,
        n_matvec=1,
        converged=True,
    )


def test_guard_rolls_back_to_the_origin_and_shrinks_the_radius(monkeypatch):
    """(f) A forced non-negative estimate after a negative origin returns to the origin."""
    real = lanczos_module.lanczos_lowest
    calls = []

    def patched(matvec, v0, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            return forged(len(v0))
        return real(matvec, v0, **kwargs)

    updates = []
    real_update = lanczos_module.bofill_update

    def spy(h, d, y):
        updates.append((np.array(h), np.array(d)))
        return real_update(h, d, y)

    monkeypatch.setattr(lanczos_module, "lanczos_lowest", patched)
    monkeypatch.setattr(lanczos_module, "bofill_update", spy)
    result, _ = mb_run(NEAR_SADDLE)
    diagnostics = result.diagnostics
    assert diagnostics["n_rejected"] == 1
    assert diagnostics["lambda_min"][0] < 0
    assert result.converged, diagnostics
    (h1, d1), (h2, d2) = updates[:2]
    # The matrix before the rejected step's update is restored for the next step.
    assert np.array_equal(h1, np.eye(3))
    assert np.array_equal(h2, h1)
    # The same model plans the same direction from the origin, at less than the rejected length.
    assert d2 @ d1 / (np.linalg.norm(d1) * np.linalg.norm(d2)) > 1.0 - 1e-9
    assert np.linalg.norm(d2) <= 0.5 * np.linalg.norm(d1) * (1.0 + 1e-9)
    assert_vocabulary(result)


def test_guard_gives_up_as_index_lost_after_eight_rejections(monkeypatch):
    """(f) A non-negative estimate every time after a negative origin ends the search."""
    real = lanczos_module.lanczos_lowest
    calls = []

    def patched(matvec, v0, **kwargs):
        calls.append(1)
        return real(matvec, v0, **kwargs) if len(calls) == 1 else forged(len(v0))

    monkeypatch.setattr(lanczos_module, "lanczos_lowest", patched)
    result, _ = mb_run(NEAR_SADDLE)
    diagnostics = result.diagnostics
    assert diagnostics["stop_reason"] == "index_lost"
    assert diagnostics["n_rejected"] == 8
    assert not result.converged
    assert np.isfinite(result.energy_ha)
    assert_vocabulary(result)


# ---- (g) failures ---------------------------------------------------------------------------


class FailingMullerBrown(MullerBrownCalculator):
    """Müller-Brown that raises from its fifth call on."""

    calls = 0

    def evaluate(self, state, *, forces=True, hessian=False):
        """Evaluate, or raise."""
        self.calls += 1
        if self.calls >= 5:
            raise CalculatorRunError("boom")
        return super().evaluate(state, forces=forces, hessian=hessian)


def test_calculator_failure_returns_the_last_good_point():
    """(g) A calculator error gives calculator_error and a finite last good point."""
    result, _ = mb_run(calculator=FailingMullerBrown())
    assert result.diagnostics["stop_reason"] == "calculator_error"
    assert "boom" in result.diagnostics["error"]
    assert not result.converged
    assert np.isfinite(position(result)).all()
    assert np.isfinite(result.energy_ha)
    assert_vocabulary(result)


def test_coordinate_failure_returns_the_last_good_point(monkeypatch):
    """(g) A CoordinateError from a back-transform gives coordinate_error."""
    coords = CartesianCoordinates(1, project_rigid=False)

    def fail(*args, **kwargs):
        raise CoordinateError("no back-transform")

    monkeypatch.setattr(coords, "step_cartesian", fail)
    result, _ = mb_run(coords=coords)
    assert result.diagnostics["stop_reason"] == "coordinate_error"
    assert result.diagnostics["error"] == "no back-transform"
    assert not result.converged
    assert np.isfinite(result.energy_ha)
    assert_vocabulary(result)


# ---- (i) determinism, validation, the result shape -----------------------------------------


def test_a_converged_run_and_its_result_shape():
    """US-001: B0 finds a Müller-Brown saddle with no Hessian and reports its method."""
    result, objective = mb_run(NEAR_SADDLE)
    diagnostics = result.diagnostics
    assert result.converged and diagnostics["stop_reason"] == "converged"
    assert np.hypot(*(position(result)[:2] - np.array(MB_SADDLES[0]))) < 1e-3
    assert result.method_used == "lanczos_rfo"
    assert result.tier_used == "none"
    assert result.imaginary_freq_cm1 is None and not result.irc_verified
    assert result.n_hess_calls == objective.n_hess_calls == 0
    assert diagnostics["n_hessian_refreshes"] == 0
    assert diagnostics["initial_hessian"] == "model"
    assert diagnostics["seed"] == 0
    assert diagnostics["hvp_epsilon"] == HVP_EPSILON
    assert diagnostics["hvp_epsilon_cartesian"] == HVP_EPSILON_CARTESIAN
    runs = len(diagnostics["lambda_min"])
    for key in (
        "lambda_2",
        "lanczos_iterations",
        "lanczos_converged",
        "lanczos_residual",
        "n_hvp_gradient_calls",
        "hvp_paths",
        "min_singular_value",
    ):
        assert len(diagnostics[key]) == runs, key
    assert len(diagnostics["mode_overlap"]) == runs - 1
    assert diagnostics["n_hvp_gradient_calls"] == [2 * n for n in diagnostics["lanczos_iterations"]]
    assert diagnostics["n_hvp_fallbacks"] == 0
    assert_vocabulary(result)


def test_runs_are_deterministic_and_leave_x0_alone():
    """(i) Two runs with the same seed agree; x0 is never modified."""
    x0 = MB_START.copy()
    first, _ = mb_run(x0)
    second, _ = mb_run(x0)
    assert np.array_equal(x0, MB_START)
    assert np.array_equal(position(first), position(second))
    assert first.energy_ha == second.energy_ha
    assert first.n_grad_calls == second.n_grad_calls
    for key in ("lambda_min", "lanczos_iterations", "hvp_paths", "n_steps", "stop_reason"):
        assert first.diagnostics[key] == second.diagnostics[key]


@pytest.mark.parametrize(
    "settings",
    [
        {"trust_radius": 0.0},
        {"trust_radius": 0.2},
        {"fmax": 0.0},
        {"fmax": float("nan")},
        {"max_steps": 0},
        {"max_lanczos": 0},
        {"hvp_epsilon": -1e-4},
        {"hvp_epsilon_cartesian": float("inf")},
        {"lanczos_tol_abs": 0.0},
        {"seed": -1},
    ],
)
def test_setting_validation(settings):
    """(i) A setting out of range raises ValueError."""
    with pytest.raises(ValueError):
        GeodesicLanczosRFO(CartesianCoordinates(1, project_rigid=False), **settings)


@pytest.mark.parametrize("x0", [np.zeros(4), np.array([0.0, np.nan, 0.0]), np.zeros((1, 3))])
def test_x0_validation(x0):
    """(i) A start with another shape or a non-finite value raises ValueError."""
    optimizer = GeodesicLanczosRFO(CartesianCoordinates(1, project_rigid=False))
    objective = Objective(NoHessian(MullerBrownCalculator()), muller_brown_state(0, 0))
    with pytest.raises(ValueError):
        optimizer.optimize(objective, x0)


def test_stop_reason_vocabulary():
    """(h) The documented vocabulary."""
    assert LANCZOS_STOP_REASONS == (
        "converged",
        "not_a_saddle",
        "higher_order_saddle",
        "index_lost",
        "max_steps",
        "min_trust_radius",
        "calculator_error",
        "coordinate_error",
    )
