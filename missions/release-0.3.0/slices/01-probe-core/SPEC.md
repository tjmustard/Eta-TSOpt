---
id: OPR.0.3.0.1
slice: 01-probe-core
mission: release-0.3.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Create eta_tsopt.probe with Subspace2NProber.probe(): stencil, rigid and relaxed evaluation (no guard), three executors, the mode's projection, central-difference H_active, tie-safe v_min, decision and noise diagnostics, proven by mechanics tests and LEPS and chain value tests."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: probe
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/probe/**", tests/unit/test_subspace_2n.py, tests/unit/probe_surfaces.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Probe core: stencil, both modes, executors, assembly, decision

## Intent

Create `eta_tsopt.probe` with `Subspace2NProber.probe()`. It covers:
- the stencil;
- rigid and relaxed evaluation, the latter without the slip guard;
- the three executors;
- the mode's projection;
- central-difference assembly of `H_active`;
- the spectrum, the tie-safe `v_min` sign, the decision and the noise diagnostics;
- failures and the full record.

It is proven by mechanics tests and two value tests on cheap surfaces.

**Ledger node:** `probe` (Module, parent `eta_tsopt`; created by resolve with `ensure-node`, its
edges and files left to the audit). This slice creates the package. Slice 02 adds the slip guard,
slice 03 adds `run()`, and slice 04 adds AC1. The mission's design annex is
`missions/release-0.3.0/SPEC.md` §5. Everything this slice needs is restated below.

## 1. The Confidence Mandate

**Score: 9/10.** Every number this slice pins was prototyped against the code at `c8114a0`:
- the LEPS value test (3.87e-3, ratio 4.0);
- the chain Schur test (1.8e-6, and full-pinv 2.8e-2);
- the call counts (rigid 5, relaxed 10 on LEPS).

The scripts are in `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/` (P1, P2). The point below 10: the
prototype is not the shipped code, and the process executor's spawn start-up has not been timed in
the unit run (expected about 1 s). Questions to reach 10: none.

## Mini-requirements

1. **US-001 the stencil.**
   - **Validation.** `probe(objective, x0, active_primitives, *, product_active_values=None)`
     checks, before any evaluation:
     - x0 shape (3M,) and finite;
     - N ≥ 1;
     - each primitive's kind in {bond, angle, dihedral} (a `linear_bend` raises);
     - atoms in range;
     - no duplicate (canonical: the same kind and the same atoms, or reversed);
     - `deltas`, if given, of length N, finite and > 0;
     - `product_active_values`, if given, of length N and finite.
   - **Defaults.** δ_i defaults to `DELTA_BOND_ANG` = 0.03 (bond) or `DELTA_ANGULAR_RAD` = 0.05
     (angle, dihedral).
   - **Coordinates.** A `GeodesicInternals(objective.template.symbols, active_primitives=active)` is
     built at x0. q0 = `values(x0)[:N]`. An active angle above 175° at q0 raises `ValueError`.
   - **Tasks.** There are 2N, in order i = 0..N−1, s = +1 then −1. The target is q0 with
     `q0[i] + s·δ_i`. An angle target outside (0, 175°] raises `ValueError` before any evaluation.
     A dihedral target wraps into (−π, π].
   - **Seeds.** `enforce(x0, range(N), target)` on a fresh `GeodesicInternals` built at x0. A
     `CoordinateError` gives the US-008 stop `coordinate_error`.
2. **US-002 rigid.**
   - **Evaluation.** One `Objective.at` per seed, plus one at x0. There is no pre-relax, and
     `fmax`, `relax_converged` and `relax_gradient_max` are `None` on tasks.
   - **Counts.** `n_grad_calls == 2N + 1` and `n_hess_calls == 0` (tested on LEPS N = 2: 5).
   - **Projection.** The handoff's: `(b_pinv(x).T @ g_x)[:N]`.
3. **US-003 relaxed (no guard in this slice).**
   - **Pre-relax.** When `pre_relax` is True (the default), x0 is first relaxed by
     `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_relax_steps,
     frozen_primitive_indices=range(N))`. If that does not converge, the probe stops with
     `relaxation_failed`.
   - **x0.** Then one `Objective.at(x0)`. `diagnostics["x0_grad_calls"]` = the pre-relax calls + 1
     (1 without pre-relax).
   - **Tasks.** Each task relaxes its seed on its own coordinates to `fmax_i = fmax·δ_i/δ_i⁰`,
     where δ_i⁰ is the pair's starting δ (equal to δ_i in this slice). Then it makes one
     `Objective.at(result.x)`. `task.n_grad_calls` = the relaxation's calls + 1, and the task
     records `fmax`, `relax_converged` and `relax_gradient_max`.
   - **Failure.** A task whose relaxation does not converge stops the probe with
     `relaxation_failed`.
   - **Counts.** `n_grad_calls = x0_grad_calls + Σ task.n_grad_calls` (tested on LEPS, where the
     prototype gave 10).
   - **Projection.** `numpy.linalg.lstsq(b_matrix(x)[:N].T, g_x, rcond=None)[0]` on coordinates
     built at x.
4. **US-004 executors.**
   - **Arguments.** `executor` is one of `PROBE_EXECUTORS`. `max_workers` is None for serial, or
     an int ≥ 1; for `thread` and `process` it is required (`ValueError` when None).
   - **`thread`:** `ThreadPoolExecutor(max_workers)`.
   - **`process`:** `ProcessPoolExecutor(max_workers, mp_context=multiprocessing.get_context("spawn"))`.
     `pickle.dumps((objective.calculator, objective.template))` is checked first, and a failure
     raises `ValueError` before any evaluation.
   - **Task function.** A module-level function takes the calculator, template, symbols, active
     primitives, x0, target and settings. It builds its own `Objective` and `GeodesicInternals`
     and returns the `ProbeTask`.
   - **Assembly.** Results go by `(i, s, round)`.
   - **Tests.** On LEPS collinear (0.90, 0.93), relaxed, `serial`, `thread` (2 workers) and
     `process` (2 workers) give `np.array_equal` `H_active` and identical task call counts.
5. **US-006 assembly.**
   - **Projections.** Every task records `g_active` (the mode's), `g_active_rows` and
     `g_active_full_pinv`. `g0` uses the mode's projection at x0, and
     `diagnostics["g0_rows"]` and `["g0_full_pinv"]` hold both.
   - **Hessian.** `H_raw[i, :] = (g_active(x_i+) − g_active(x_i−)) / (2 δ_i)` and
     `H_active = 0.5·(H_raw + H_raw.T)`. `eigenvalues, eigenvectors = numpy.linalg.eigh(H_active)`,
     and `v_min = eigenvectors[:, 0]`.
   - **Sign.** k is the lowest index with `|v_k| ≥ max|v| − 1e-8` (`V_MIN_TIE_TOL`); multiply by
     the sign of `v_k` so it is positive. Tested: at a symmetric 2×2 `[[a, b], [b, a]]` (b > 0),
     `v_min` = (1, −1)/√2 exactly in sign.
   - **Diagnostics.**
     - `hessian_asymmetry` = ‖H_raw − H_rawᵀ‖_F / ‖H_raw‖_F (0 when ‖H_raw‖ = 0).
     - `noise_estimate` = max(relax_noise, asym_noise), where
       relax_noise = max_i (gmax(x_i+) + gmax(x_i−))/(2δ_i), with 0 in rigid mode, and
       asym_noise = max|H_raw − H_rawᵀ|/2.
     - `decision_margin` = |λ_min + t| / noise_estimate, or `float("inf")` when the noise is 0.
5b. **US-007 decision.**
   - **Rule.**
     - `prfo_jump` if `λ_min < −t` and (N == 1 or `λ₂ > 0`).
     - `scan` if `λ_min ≥ −t`.
     - Otherwise `higher_order`.
   - **Flag.** `diagnostics["lambda_2_within_threshold"]` is True when N ≥ 2 and −t < λ₂ ≤ 0, and
     False otherwise.
   - **Tests.** These use a stub calculator whose energy is a quadratic form in the two active bond
     lengths of a 3-atom collinear system, in rigid mode: (a) λ = (−0.1, 0.5) gives `prfo_jump`;
     (b) λ = (0.01, 0.5) gives `scan`; (c) λ = (−0.1, −0.0005) gives `higher_order` with
     `lambda_2_within_threshold` True; (d) λ_min = −t exactly gives `scan` (allow a 1e-6 band in
     how the stub reaches it, or test the decision function directly with a given spectrum).
6. **US-008 failures return.**
   - **Stops.** A `CalculatorError` from any evaluation gives `calculator_error`. A
     `CoordinateError` gives `coordinate_error`. A non-finite gradient or energy (a defence; `Objective.at`
     already raises `CalculatorRunError`, which is a `CalculatorError`) gives `calculator_error`. A
     non-converged relaxation gives `relaxation_failed`.
   - **The result.** Each returns `ProbeResult(converged=False, decision=None, h_active=None, …)`
     with the finished tasks kept, and `diagnostics["error"]` and `diagnostics["failed_task"]`
     (`(i, s, round)`, or `"x0"`) set.
   - **Raises.** Bad arguments raise `ValueError`. Any other exception propagates.
   - **Tests.** A calculator that raises `CalculatorRunError` on its 3rd call, and a relaxation with
     `max_relax_steps=1` on the chain.
7. **US-014 the record.**
   - **Results.** `ProbeResult`, `ProbeTask` and `ProbeRun` are frozen dataclasses, with the fields
     of the contract below. Arrays are read-only (`flags.writeable = False`).
   - **Rebuild test.** H rebuilt from `tasks` (the last round per (i, s)) equals `h_active`
     bit-for-bit.
   - **Diagnostics.** Always present: `mode`, `executor`, `max_workers`, `n_tasks`, `n_rounds`
     (1 in this slice), `pre_relaxed`, `x0_grad_calls`, `slip_alignment`
     (`"not_applicable"` in this slice; slice 02 sets it), `provisional_angle_rule`,
     `hessian_asymmetry`, `noise_estimate`, `decision_margin`, `lambda_2_within_threshold`,
     `fmax`, `ts_version` (`eta_tsopt.__version__`), and `product_active_values` (a tuple or None).
   - **Slip fields.** `slip_counts` are all 0, `rotamer_slip_detected` is False, and
     `spectator_rmsd` is all `None` in this slice.
8. **US-015 value test, LEPS** (red-team F3).
   - **Setup.** Collinear `X(r1, r2) = [0,0,0, r1,0,0, r1+r2,0,0]` at (0.95, 0.85). Rigid, active
     bonds (0, 1) and (1, 2).
   - **Reference.** `H_ref[i, :]` = the central difference (h = 1e-6) of the analytic gradient in
     (r_AB, r_BC). Moving r_AB moves atoms B and C by +h in x, and moving r_BC moves C. Take
     d/dr_AB = g_x[3] + g_x[6] and d/dr_BC = g_x[6], from `LEPSCalculator` forces ÷ −BOHR_ANGSTROM.
     Symmetrise it.
   - **Assert.**
     - max|H_active − H_ref| ≤ 6e-3 at δ = 0.03 (prototype 3.87e-3);
     - err(0.03)/err(0.015) ∈ [3.0, 5.0] (prototype 4.0);
     - the angle between `v_min` and the reference eigenvector is ≤ 0.5° (prototype 0.06°).
9. **US-016 value test, chain** (red-team F3, F4). The test-local surface goes in
   `tests/unit/probe_surfaces.py` (docstrings, ruff-clean, never in `src/`).
   - **The surface.** Five C atoms, charge 0, singlet. Nine primitives q:
     - bonds (0,1), (1,2), (2,3), (3,4);
     - angles (0,1,2), (1,2,3), (2,3,4);
     - dihedrals (0,1,2,3), (1,2,3,4).
   - **Internals.** Values and B rows come from a `GeodesicInternals(["C"]*5, active_primitives=q)`
     built at each x (rows 0..8).
   - **Energy.** `E = ½ dᵀKd`, with `d = q − q*`, the dihedral entries wrapped to (−π, π], and
     `q* = (1.5, 1.5, 1.5, 1.5, radians(109.5) ×3, 1.0, −1.0)`.
   - **K.** `K = diag(0.30, 0.25, 0.30, 0.30, 0.10, 0.10, 0.10, 0.02, 0.02)` with symmetric
     K[0,1] = 0.12, K[1,5] = 0.04, K[0,4] = 0.03, K[1,2] = 0.06, K[1,7] = 0.01, K[0,8] = 0.004.
   - **Output.** The gradient is `Bᵀ K d`. `evaluate()` returns `energy_hartree`,
     `forces_hartree_per_bohr = −gradient·BOHR_ANGSTROM` (shape (5, 3)) and
     `hessian_hartree_per_bohr2=None`.
   - **x0 helper.** A Z-matrix builder places atom 0 at the origin and atom 1 on +x, puts atom 2 in
     the xy plane, and adds atoms 3 and 4 by bond, angle and dihedral. A test checks that it
     reproduces q* to 1e-12.
   - **The test.** x0 = Z-matrix(q* with r23 + 0.05, θ123 + 0.1, φ0123 + 0.3). Active (0,1) and
     (1,2). Relaxed, all defaults. Schur = K_AA − K_AS K_SS⁻¹ K_SA with A = {0, 1}
     (≈ [[0.2902, 0.12], [0.12, 0.217]]). Assert:
     - `converged`;
     - max|H_active − Schur| ≤ 1e-4 (prototype 1.8e-6);
     - the matrix assembled the same way from `g_active_full_pinv` differs from Schur by ≥ 1e-2
       somewhere (prototype 2.8e-2);
     - `mode="rigid"` differs from Schur by ≥ 1e-2 (prototype 2.5e-2).
10. **Constants and exports.** `eta_tsopt/probe/__init__.py` exports `Subspace2NProber`,
    `ProbeTask`, `ProbeResult`, `ProbeRun` and every constant:
    - `DELTA_BOND_ANG = 0.03`, `DELTA_ANGULAR_RAD = 0.05`, `SLIP_RMSD_ANG = 0.25`,
      `MAX_SLIP_HALVINGS = 3`;
    - `NEGATIVE_CURVATURE_THRESHOLD = 1e-3`, `ORIENTATION_TOL = 1e-4`, `MIN_K_EFF = 1e-3`;
    - `FMAX_PROBE = FMAX_SCAN / 10`, `JUMP_TRUST_RADIUS_ANG = 0.15`, `MAX_JUMP_RESCALES = 5`,
      `V_MIN_TIE_TOL = 1e-8`;
    - `PROBE_MODES`, `PROBE_EXECUTORS`, `PROBE_DECISIONS`, `PROBE_STOP_REASONS` (including
      `rotamer_slip_unresolved`) and `RUN_OUTCOMES`.

    `ProbeRun` is defined here (its fields below); `run()` is slice 03's.
    - **The constructor.** It validates every argument and raises `ValueError`: `mode`,
      `executor`, `max_workers`, `deltas`, `fmax` > 0 finite, `max_relax_steps` ≥ 1, `slip_rmsd`
      > 0, `max_slip_halvings` ≥ 0 int, and `negative_curvature_threshold` > 0 finite.

Contract (frozen dataclasses; arrays read-only):

```python
ProbeTask(index, sign, round, delta, fmax: float | None, target_active_values: tuple[float, ...],
          coords, energy_eh, gradient, g_active, g_active_rows, g_active_full_pinv,
          relax_converged: bool | None, relax_gradient_max: float | None,
          n_grad_calls, n_hess_calls)
ProbeResult(converged, stop_reason, mode, decision, active_primitives, q0_active_values, x0_coords,
            g0, h_active, eigenvalues, eigenvectors, v_min, deltas, rotamer_slip_detected,
            slip_counts, spectator_rmsd, tasks, n_grad_calls, n_hess_calls, wall_time_sec,
            diagnostics)
ProbeRun(probe, outcome, detail, scan, ts, jump_coords)
Subspace2NProber(*, mode="relaxed", deltas=None, executor="serial", max_workers=None,
    pre_relax=True, fmax=FMAX_PROBE, max_relax_steps=200, slip_rmsd=0.25, max_slip_halvings=3,
    negative_curvature_threshold=1e-3)
```

## 3. Implementation Plan (Task List)

- [ ] `src/eta_tsopt/probe/__init__.py` and `subspace_2n.py`: the constants, the dataclasses and
  constructor validation.
- [ ] The stencil, the seeds and the task function (both modes), with the projections.
- [ ] The executors, the assembly by key, the spectrum, the sign, the decision and the noise
  diagnostics.
- [ ] Failures (US-008) and the diagnostics.
- [ ] `tests/unit/probe_surfaces.py` (the chain surface, the Z-matrix helper and the LEPS `X()`).
- [ ] `tests/unit/test_subspace_2n.py`: US-001..US-004, US-006..US-008, US-014..US-016.
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **Composed classes.** **DO NOT** change `GeodesicMinimizer`, `GeodesicPRFOOptimizer`,
  `GeodesicInternals`, `Objective`, any calculator, or any file outside `src/eta_tsopt/probe/`
  and the tests listed.
- **Concurrency.**
  - **DO NOT** share an `Objective` or a `GeodesicInternals` between tasks.
  - **DO NOT** assemble by completion order.
- **Projection.** **DO NOT** use the handoff's full-pinv projection in relaxed mode. It is recorded
  only.
- **Tests.**
  - **DO NOT** run xtb or UMA in `tests/unit`, and do not use Müller-Brown.
  - **DO NOT** loosen 6e-3, [3.0, 5.0], 0.5°, 1e-4 or 1e-2. A failing pin goes to the lead.
  - **DO NOT** put test surfaces in `src/`.
- **Scope.** **DO NOT** implement the slip guard or `run()` (slices 02 and 03).

## Proof contract

- [ ] `tests/unit/test_subspace_2n.py` passes. It covers US-001..US-004, US-006..US-008 and US-014,
  plus US-015 (LEPS: prototype 3.87e-3, ratio 4.0, 0.06°) and US-016 (chain: prototype 1.8e-6;
  full-pinv 2.8e-2; rigid 2.5e-2).
- [ ] The rigid count is 5 and the relaxed count follows the F5 formula on LEPS. The executors give
  bit-identical `H_active`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.3.0/SPEC.md` §2.3 (F2, F3, F4, F5, F6, F8, F10), §4 US-001..US-008,
  US-014..US-016, and §5.1–§5.4, §5.6, §5.8 and §5.9.
- **Handoff.** `docs/handoff/v0.3.0.md` §2.1, §2.2, §2.4 and §2.5.
- **Code.**
  - `src/eta_tsopt/coords/geodesic.py` (`enforce`, `b_matrix`, `b_pinv`, `values`).
  - `src/eta_tsopt/opt/minimize.py` (`GeodesicMinimizer`, `MinimizeResult`: no gradient vector).
  - `src/eta_tsopt/opt/objective.py`.
  - `src/eta_tsopt/scan/__init__.py` (`FMAX_SCAN`).
  - `src/eta_tsopt/calculators/analytical.py` (LEPS).
  - `tests/unit/test_minimize_surfaces.py` (the test-local calculator pattern).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/` (`prober.py`, `chain.py`,
  `p1_leps.py`, `p2_noise.py`, `EVIDENCE.md`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- none
