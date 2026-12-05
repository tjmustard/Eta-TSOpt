---
id: OPR.0.1.0.6
slice: 06-minimizer
mission: release-0.1.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Provide GeodesicMinimizer, an RFO minimiser on a Cartesian BFGS Hessian that runs on any CoordinateSystem, holds frozen primitives exactly, never raises on optimisation failure, and supplies the reduced-basis step machinery the P-RFO reuses."
depends_on: [OPR.0.1.0.1, OPR.0.1.0.3, OPR.0.1.0.5, OPR.0.1.0.8]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: minimizer
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/minimize.py, src/eta_tsopt/opt/objective.py, src/eta_tsopt/opt/__init__.py, tests/unit/test_minimize.py, tests/unit/test_minimize_surfaces.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: GeodesicMinimizer with frozen primitives

## Intent

Provide `GeodesicMinimizer`, an RFO minimiser on a Cartesian BFGS Hessian. It runs unchanged on any `CoordinateSystem` and holds chosen primitives exactly (`frozen_primitive_indices`, the v0.2.0/v0.3.0 seam). It never raises on an optimisation failure: it returns `converged=False` with a stop reason. It also adds the optimizer step machinery that slice 07's P-RFO reuses.

**Ledger node:** `minimizer` (Module, parent `eta_tsopt`; depends on `calculators_core`, `coordinates`). Its file: `src/eta_tsopt/opt/minimize.py`. This slice also adds two read-only properties to `src/eta_tsopt/opt/objective.py` (node `calculators_core`, US-001) and exports the new names from `src/eta_tsopt/opt/__init__.py`.

## 1. The Confidence Mandate

**Score: 9/10.** The design is mission §5.4 (Hessian in Cartesian space, BFGS, update skip rule) and §5.6 (minimiser signature, frozen primitives, caps, failure semantics, `diagnostics` keys), from red-team findings F4, F9 and F25. The mission left five mechanical points to the builder. This slice pins them so the builder has nothing to guess:
- **The step basis.** Steps are taken in the non-redundant basis U_r of range(weighted B), which removes the zero eigenvalues of redundant internals (US-003).
- **The frozen projector.** It is the null space of the frozen rows of U_r (US-004).
- **The step rule.** Uphill steps are rejected, and R grows only on a boundary step (US-005).
- **The initial Hessian.** It is 1.0·I Eh/Å² (US-006).
- **The result type.** It is a `MinimizeResult` dataclass, not `TSResult`, because a minimum is not a transition state (US-007).

Resolve checked these rules in a throwaway Cartesian prototype on 2026-12-05 (not shipped), built on the audited slice 03 calculators. From the 16 IRC displacements of the two Müller-Brown saddles, every relaxation converged to its tabulated minimum (within 5e-7) in 9–14 steps at `FMAX_SURFACE`. From the two displaced LEPS saddle points, both relaxed in 11 steps to H₂ + H (r = 0.7418 Å).

The point below 10: minimisation on `GeodesicInternals`, frozen or not, was not prototyped, because slice 05 is not yet built. US-009 tests it deterministically: LEPS to H₂ + H, and a frozen angle on an exactly solvable surface. An error cannot pass silently.

Questions to reach 10: none open. If US-009 fails, stop and report it to the lead; do not loosen the test.

## Mini-requirements

1. US-001 (`Objective` accessors): `Objective` gains two read-only properties:
   - `template -> Molecule`, the bound template (the same object, which is immutable);
   - `calculator -> object`, the bound calculator.

   No other change to `objective.py`. Its existing tests keep passing.
2. US-002 (constants and result type), all in `eta_tsopt.opt.minimize`:
   - `FMAX_PHYSICAL = 0.02 / HARTREE_EV` (Eh/Å, ≈ 7.35e-4; `HARTREE_EV` from `eta_tsopt.units`).
   - `FMAX_SURFACE = 1e-4` (Müller-Brown units).
   - `TRUST_RADIUS_MAX = 0.15` (Å).
   - `STOP_REASONS = ("converged", "max_steps", "max_hessian_refreshes", "calculator_error", "coordinate_error")`.
   - `MinimizeResult` is a frozen dataclass with these fields:
     - `converged: bool`;
     - `x: NDArray (3N,)` (Å, read-only);
     - `molecule: Molecule` (`objective.template.with_coordinates(x)`);
     - `energy_eh: float` (`nan` if no evaluation succeeded);
     - `gradient_max: float` (the max |projected Cartesian gradient| at `x`, `nan` if none);
     - `n_grad_calls: int`, `n_hess_calls: int`;
     - `wall_time_sec: float`;
     - `diagnostics: dict[str, Any]`.
3. US-003 (the reduced step basis; shared with slice 07): at each iterate, after `coords.build(x)`, with B = `coords.b_matrix(x)` (weighted, M × 3N):
   - Take the SVD B = U Σ Vᵀ and keep the r columns with σ > 1e-6: U_r (M × r) and B⁺ = V_r Σ_r⁻¹ U_rᵀ. Use this B⁺ for every transform in the step, so the basis and the pseudo-inverse agree.
   - g_q = (B⁺)ᵀ g_x and g_r = U_rᵀ g_q.
   - H_q = `coords.hessian_to_internal(x, H_x, g_x)` and H_r = U_rᵀ H_q U_r, symmetrised.
   - A reduced step s_r maps to s_q = U_r s_r (weighted internals). Its linearised Cartesian image is Δx_lin = B⁺ s_q, and the raw internal step handed to `step_cartesian` is dq = s_q / w (elementwise, w = `coords.weights`).
   - Expose this as a public helper `reduced_basis(coords, x) -> ReducedBasis` (a frozen dataclass: `b`, `b_pinv`, `u_r`, `rank`). Slice 07 imports it.
4. US-004 (frozen primitives): `frozen_primitive_indices` is a tuple of primitive indices (default `()`).
   - **At start.** After `build(x0)`, every index must be < `len(coords.primitives)`, else `ValueError`. Their targets t are `coords.values(x0)` at those indices. Record the frozen primitives (kind, atoms) at x0.
   - **After every rebuild.** The primitive at each frozen index must still have the same kind and atoms, else `CoordinateError("frozen primitive <i> changed on rebuild")`. Only `GeodesicInternals` active primitives (indices 0…k−1) are stable, and the docstring says so.
   - **The projection.** C = the frozen rows of U_r (k × r). V_free is an orthonormal basis of null(C), from its SVD with σ > 1e-6 treated as rank; with no frozen primitives, V_free = I_r. The minimiser works in V_free coordinates: g_f = V_freeᵀ g_r and H_f = V_freeᵀ H_r V_free, and s_r = V_free s_f.
   - **The converged gradient.** The projected Cartesian gradient is g_conv = Bᵀ U_r V_free g_f, and convergence is max |g_conv| ≤ `fmax`. With no frozen primitives on `CartesianCoordinates(project_rigid=False)`, g_conv equals g_x.
   - **The polish.** After every step's back-transform, x ← `coords.enforce(x, frozen, t)` (skipped when nothing is frozen). A `CoordinateError` from it stops the run with `stop_reason="coordinate_error"`.
   - **The record.** `diagnostics["frozen_max_deviation"]` is a list with one entry per accepted step: max over frozen i of |wrap(t_i − q_i(x))| (wrap only for dihedrals; Å or rad). It is empty when nothing is frozen.
5. US-005 (`GeodesicMinimizer(coords, *, fmax, max_steps=200, trust_radius=0.15, frozen_primitive_indices=(), initial_hessian="identity")`, `minimize(objective, x0) -> MinimizeResult`):
   - **Arguments.** `trust_radius` must be in (0, 0.15], else `ValueError`, and R starts there. `x0` is `(3N,)` in Å and is never mutated.
   - **Evaluation.** E, g_x = `objective.at(x0)`.
   - **Each iteration.**
     1. Build the US-003 basis and the US-004 projection.
     2. If max |g_conv| ≤ `fmax`, stop `converged`. If the accepted plus rejected step count has reached `max_steps`, stop `max_steps`.
     3. **RFO step.** Let λ_n be the lowest eigenvalue of the augmented matrix [[H_f, g_f], [g_fᵀ, 0]]. Then s_f = −(H_f − λ_n I)⁻¹ g_f.
     4. **Trust.** If ‖Δx_lin‖₂ > R, scale s_f by R/‖Δx_lin‖₂. The predicted change is ΔE_pred = g_fᵀ s_f + ½ s_fᵀ H_f s_f.
     5. **The new point.** `bt = coords.step_cartesian(x, dq)` with mask None. If `bt.converged` is False, increment `diagnostics["backtransform_fallbacks"]`. Then apply the frozen polish (US-004), giving x_new.
     6. **Evaluate** at x_new; the step counts toward `n_steps`. With ΔE = E_new − E: if |ΔE_pred| > 1e-12, ρ = ΔE/ΔE_pred, otherwise ρ = 1.
     7. **Update R.** If ρ < 0.25, R ← R/2. Else if ρ > 0.75 and ‖Δx_lin‖₂ ≥ 0.99·R, R ← min(2R, 0.15).
     8. **Accept or reject.** If ΔE > 0 the step is **rejected**: x, E, g_x and H_x are kept. Otherwise it is accepted: H_x gets a BFGS update with d = x_new − x (actual) and y = g_new − g_x. The update is skipped when |y − H_x d|·|d| < 1e-12 or when yᵀd ≤ 1e-12. Then x, E, g_x ← new.
   - **The Hessian.** H_x is held in Cartesian space (Eh/Å², 3N × 3N), and nothing is stored in internal space.
   - **Units.** Everything is in Å, Eh, Eh/Å and Eh/Å².
6. US-006 (initial Hessian): `initial_hessian` is `"identity"` (1.0·I₃ₙ Eh/Å², the default) or `"exact"` (`objective.at(x0, hessian=True)`, one Hessian call that also supplies E and g_x). `diagnostics["initial_hessian"]` records which. Anything else raises `ValueError`.
7. US-007 (failure semantics, mission §5.6): `minimize` never raises for an optimisation failure.
   - A `CalculatorError` (from `Objective`, which already wraps a calculator's other exceptions) gives `converged=False` and `stop_reason="calculator_error"`. A `CoordinateError` (including `CoordinateRankError`) gives `stop_reason="coordinate_error"`. Both record `diagnostics["error"] = str(exc)`.
   - The result carries the last good x, E and gradient. If the very first evaluation failed, it carries x0, with `energy_eh` and `gradient_max` set to `nan`.
   - Any other exception is a bug and propagates.
   - `n_grad_calls` and `n_hess_calls` are the **deltas** of the objective's counters over this call, so a reused `Objective` does not inflate them.
8. US-008 (`diagnostics`, every run): at least these keys:
   - `stop_reason`, `n_steps` (accepted plus rejected), `n_rejected`, `fmax`, `max_steps`;
   - `trust_radius_initial`, `trust_radius_final`;
   - `n_hessian_refreshes` (always 0 here);
   - `n_fd_gradient_runs` (the counter's delta), `hessian_method` (`objective.last_hessian_method`);
   - `coordinate_system` (`type(coords).__name__`), `calculator` (`type(objective.calculator).__name__`);
   - `backtransform_fallbacks`, `initial_hessian`, `frozen_max_deviation`;
   - `ts_version` (`eta_tsopt.__version__`).

   The one conditional key is `error`, present only on the two error stops.
9. US-009 (results, deterministic; prototype values in the Confidence Mandate):
   - **Müller-Brown.** On `CartesianCoordinates(1, project_rigid=False)` with `fmax=FMAX_SURFACE`, from each tabulated minimum offset by (+0.10, +0.10, 0) and by (−0.10, −0.05, 0), the run converges to that minimum within 1e-3, in ≤ 200 steps.
   - **LEPS.** On `GeodesicInternals(["H","H","H"])` with `fmax=FMAX_PHYSICAL`, from (r_AB 0.80, r_BC 1.10, 150°) the run converges to H₂ + H: the shortest pair is 0.742 ± 5e-3 Å, both other pairs are > 1.5 Å, and E < E(start).
   - **Frozen, on an exactly solvable surface.** A test-local "spring water" calculator gives V = ½·0.5·[(r₁ − 0.96)² + (r₂ − 0.96)²] + ½·0.2·(θ − 104.5°·π/180)² (Eh, Å, rad) on O, H, H, with forces by analytic derivative or central FD (h = 1e-6 Å). Use `GeodesicInternals(["O","H","H"], active_primitives=(angle (1, 0, 2),))` and `frozen_primitive_indices=(0,)`, starting from r₁ = 1.00, r₂ = 0.93, θ = 95°, with `fmax=1e-6` (a bond constant of 0.5 Eh/Å² puts the bond error at about 2e-6 Å). The run converges with r₁ and r₂ within 1e-4 of 0.96. Every entry of `frozen_max_deviation` is ≤ 1e-8, and the final θ is within 1e-8 rad of 95°.
   - **The eta-shaped engine (mission US-002).** A test-local fake engine has `evaluate(state, *, forces, hessian)` returning a plain object with **lists** under eta's names (`energy_hartree`, `forces_hartree_per_bohr`, `hessian_hartree_per_bohr2=None`) and computing the Müller-Brown surface. Through `Objective`, it drives `GeodesicMinimizer` on `CartesianCoordinates(1, False)` to the same minimum as `MullerBrownCalculator` from the same start, within 1e-8.

## 3. Implementation Plan (Task List)

- [x] `opt/objective.py`: the `template` and `calculator` properties (US-001).
- [x] `opt/minimize.py`: constants, `MinimizeResult`, `ReducedBasis` and `reduced_basis`, plus the public helpers slice 07 reuses: `rfo_min_step(h, g)`, `bfgs_update(h, d, y)`, `base_diagnostics(...)` and the frozen projector.
- [x] `opt/minimize.py`: `GeodesicMinimizer.minimize` (US-005 to US-008).
- [x] `opt/__init__.py`: export `GeodesicMinimizer`, `MinimizeResult`, `FMAX_PHYSICAL`, `FMAX_SURFACE`.
- [x] Write the tests in the Proof contract, then run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to. The minimiser is built from this spec, mission §5.4/§5.6 and the literature (RFO: Banerjee et al., J. Phys. Chem. 1985, 89, 52).
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`, and **DO NOT** import `eta_rxncat` or `ase`.
- **DO NOT** store or update a Hessian in internal space. H_x is Cartesian.
- **DO NOT** raise for `max_steps`, a `CalculatorError` or a `CoordinateError`; return `converged=False` with the stop reason. **DO NOT** catch any other exception.
- **DO NOT** report `converged=True` unless max |g_conv| ≤ `fmax` at the returned x.
- **DO NOT** let R exceed 0.15 Å, or change the US-002 constants.
- **DO NOT** change `objective.py` beyond the two properties, or any calculator or `coords/` module. A problem found there goes to the lead.
- **DO NOT** mutate the caller's `x0`, `Molecule` or `Objective` configuration.
- **DO NOT** build P-RFO or IRC (slice 07).

## Proof contract

- [ ] `tests/unit/test_minimize.py`:
  - US-001 (the properties return the bound objects);
  - US-002 (the constant values; `MinimizeResult.x` is read-only);
  - US-003 (`reduced_basis` on water, `GeodesicInternals`: rank = 3, B·B⁺·B = B to 1e-10, and U_rᵀU_r = I);
  - `bfgs_update` meets the secant condition (H_new·d = y to 1e-10) and stays exactly symmetric on a seeded random case (`default_rng(20261205)`, yᵀd > 0), and it returns H unchanged when yᵀd ≤ 1e-12;
  - US-004 (`ValueError` for an out-of-range frozen index; a frozen primitive that changes on rebuild gives `stop_reason="coordinate_error"`);
  - US-006 (`"exact"` uses exactly 1 Hessian call; a bad value raises);
  - US-007:
    - a fake calculator raising `CalculatorRunError` on its 3rd call stops with `calculator_error` and `error` set;
    - a calculator raising `RuntimeError` is wrapped by `Objective` and stops the same way;
    - a coordinate system whose `build` raises `CoordinateRankError` stops with `coordinate_error`;
    - one raising `TypeError` propagates;
    - `max_steps=2` stops with `max_steps`;
    - counter deltas are correct on a reused `Objective`;
  - US-008 (every key present on a converged run and on each failure stop).
- [ ] `tests/unit/test_minimize_surfaces.py`: US-009 (Müller-Brown, LEPS, spring water with a frozen angle, the eta-shaped list engine).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md`:
  - §5.3: the `CoordinateSystem` interface, `enforce`, and weighted versus raw quantities;
  - §5.4: the Cartesian Hessian, the curvature term, and the update skip rule;
  - §5.6: the minimiser, caps, failure semantics and `diagnostics`;
  - §2.3: F4, F9, F25;
  - US-002 and US-007.
- Lore: ADR-0006 (working units, trust radius on the Cartesian step), ADR-0007 (Hessian in Cartesian space), ADR-0008 (failure returns `converged=False` with a stop reason).
- Slice 03 provides `Objective`, `ObjectiveValue`, `MullerBrownCalculator`, `MB_MINIMA`, `LEPSCalculator` and `leps_state`. Slice 05 provides `CoordinateSystem`, `CartesianCoordinates`, `GeodesicInternals` and `BackTransformResult`.
- Literature: Banerjee, Adams, Simons & Shepard, J. Phys. Chem. 1985, 89, 52 (RFO); the standard BFGS update.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.1 (01-core-contract)
- OPR.0.1.0.3 (03-calculator-protocol)
- OPR.0.1.0.5 (05-coordinates)
- OPR.0.1.0.8 (08-geodesic-limits; replan R3: the coordinates this slice runs on)
