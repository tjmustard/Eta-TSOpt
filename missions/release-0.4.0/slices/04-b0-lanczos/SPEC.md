---
id: OPR.0.4.0.4
slice: 04-b0-lanczos
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Create lanczos.py with lanczos_lowest and GeodesicLanczosRFO (B0): Hessian-free Lanczos lowest pair from internal-first finite-difference HVPs with a per-product Cartesian fallback (TJ: Q3-C; replan R2), projected-replacement model, P-RFO step, honest verdicts and a Lanczos-sign guard with rollback, proven by Lanczos, HVP, bath and verdict tests."
depends_on: [OPR.0.4.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/lanczos.py, src/eta_tsopt/opt/__init__.py, tests/unit/test_lanczos.py, tests/unit/test_lanczos_rfo.py, tests/unit/test_package.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0028, ADR-0029, ADR-0030]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: B0: `lanczos_lowest` and `GeodesicLanczosRFO`

## Intent

Create `src/eta_tsopt/opt/lanczos.py` with two public pieces:
- **`lanczos_lowest`.** Lanczos with full reorthogonalisation on a matrix-vector callable.
- **`GeodesicLanczosRFO` (B0).** At each macro-step it estimates the lowest eigenpair of the
  reduced internal Hessian from finite-difference Hessian-vector products (two gradient calls each,
  never a Hessian). Each product displaces in the weighted internals first, and falls back to a
  Cartesian displacement for that product only if a back-transformation fails (TJ's Q3-C). It splices that pair into a Bofill-updated model by projected replacement, and
  takes the P-RFO partitioned step along it under the P-RFO's trust rule.

B0 returns honest verdicts (`converged`, `not_a_saddle`, `higher_order_saddle`) and a
Lanczos-sign guard with full rollback. It is proven by Lanczos unit tests, HVP accuracy, a
21-dimensional bath and the verdict surfaces.

**Ledger node:** `saddle_search`. The new file is unmapped until the audit's reconcile. The design
annex is `missions/release-0.4.0/SPEC.md` §5.3 and §5.4. Everything needed is restated here.

**TJ's decision (Q3).** Row `qitem-20261206193733-a8c9515fea2648e0`, relayed by
`qitem-20261206202525-1b5b575f`, 12-06 ~19:40Z, verbatim: **"C: B, fall back to A"**. This is not
the recommendation (the red team advised against it in F14), and his call stands.

**The advisor's notes, which TJ saw, are requirements here:**
- log which path each product used, and count fallbacks per run;
- test both paths, including a forced back-transform failure, and assert that they agree within a
  stated tolerance;
- project u onto the non-redundant space before either path.

**Replan R2** (mission §2.4). It changes requirement 1's HVP constants, requirement 3 (the HVP), the
constructor and the diagnostics in requirements 4 and 6, and test 9(a). The Lanczos, the model, the
loop and the verdicts are unchanged.

## 1. The Confidence Mandate

**Score: 9/10.** This exact algorithm was prototyped (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p3_b0.py`,
`EVIDENCE.md` P3):
- **Müller-Brown,** 200 starts per saddle: 165/200 and 198/200 reach a saddle, 0 elsewhere, 0
  Hessian calls.
- **The MB + bath surface of requirement 9** (n = 21): 6 of 6 runs converged in 21–48 steps, at
  3.3–3.6 gradient calls per step, with 0 rejections.
- **The Q3-C HVP** (`proto/p5_hvp_internal.py`, `p5_hvp_internal.out`, `EVIDENCE.md` P5). The
  maximum relative error against U_rᵀ `hessian_to_internal(x, H_exact, g)` U_r u, over 3–5 points × 6
  unit u, at ε = 1e-4:

  | Surface / coordinates | Internal path | Cartesian path |
  |---|---|---|
  | MB / Cartesian(1) | 1.4e-7 | 1.4e-7 |
  | MB + bath n = 21 / Cartesian(7) | 2.5e-8 | 2.5e-8 |
  | LEPS bent / GeodesicInternals | 1.7e-6 | 3.3e-7 |
  | Morse 7-atom cluster / GeodesicInternals (rank 15) | 1.2e-6 | 2.1e-8 |

  - **Both paths are O(ε²).** Both are 100× worse at ε = 1e-3 and 100× better at 1e-5.
  - **The back-transformations** took 2–3 iterations each, with 0 failures.
  - **Cost:** 2 gradient calls per product on both paths.
  - **Rejected by measurement:** taking B⁺ at the base point for both displacements misses the
    curvature term K. The error is 0.40 on LEPS and 0.052 on Morse-7, independent of ε.
  - **Not a valid internal-path test surface:** MB + bath under `GeodesicInternals`. The surface is
    not rotation-invariant, so g_x has rigid-body components the internals cannot carry, and both
    internal variants sit at a 7–12 % floor. The internal-path tests use rotation-invariant
    surfaces only.

**What holds it below 10.**
- The prototype is not the shipped code.
- The forced-fallback behaviour inside a full run was not prototyped. It follows from the
  definitions, and test 9(a) pins it.
- The index-2 and bowl verdict tests were not prototyped; they follow from the definitions.

Questions to reach 10: none open for this slice.

## Mini-requirements

1. **The constants** (`Final`):
   - `HVP_EPSILON = 1e-4` (weighted internal units: the primary, internal path);
   - `HVP_EPSILON_CARTESIAN = 1e-4` (Å: the per-product fallback);
   - `HVP_PATHS = ("internal", "cartesian")`;
   - `MAX_LANCZOS = 6`;
   - `LANCZOS_TOL_REL = 1e-2`;
   - `LANCZOS_TOL_ABS = 1e-4` (Eh per (weighted internal unit)²);
   - `MAX_CONSECUTIVE_REJECTIONS = 8`;
   - `LANCZOS_STOP_REASONS = ("converged", "not_a_saddle", "higher_order_saddle", "index_lost",
     "max_steps", "min_trust_radius", "calculator_error", "coordinate_error")`.
2. **`lanczos_lowest(matvec, v0, *, max_iter, tol_abs=LANCZOS_TOL_ABS, tol_rel=LANCZOS_TOL_REL)
   -> LanczosResult`** (Lanczos 1950; Paige 1972).
   - **Inputs.** `matvec` maps a `(n,)` array to a `(n,)` array and is assumed symmetric. `v0` is
     `(n,)`, finite and non-zero, else `ValueError`. `max_iter` is an int ≥ 1, else `ValueError`.
   - **The loop.** q₁ = v0/‖v0‖. Each product orthogonalises against all previous q by classical
     Gram-Schmidt applied twice, and builds T_k.
     - **The Ritz pair.** θ = `eigh(T_k)` ascending, v = Q_k s₁, residual = β_k·|s₁[k − 1]|.
     - **Converged** when the residual ≤ tol_rel·|θ₁| + tol_abs, or on breakdown
       (β_k ≤ 1e-12·max(1, max|T_k|)), or when k = n.
     - **Unconverged** at k = `max_iter`.
   - **`LanczosResult`** (frozen):
     - `theta1`, `vector` (unit, read-only);
     - `theta2` (θ₂, or `nan` when k = 1), `residual`;
     - `n_iter`, `n_matvec` (= n_iter), `converged`.
3. **The HVP (Q3-C: internal first, Cartesian fallback)**, a private function in `lanczos.py`,
   at a built point x. It returns `(A u, path)`.
   - **Held per macro-step** (computed after that step's single `coords.build(x)`):
     - `basis = reduced_basis(coords, x)`, U_r = `basis.u_r`, T = `basis.b_pinv` @ U_r;
     - g at x;
     - the curvature term C_r = U_rᵀ `coords.hessian_to_internal(x, np.zeros((3N, 3N)), g)` U_r,
       through the public API only.
   - **F21, no rebuild.** `coords.build` is never called between a macro-step's build and the end
     of its HVPs, so both displacements of every product use the same primitives, weights and U_r.
   - **The non-redundant projection.** u is a reduced vector (length `rank`). The weighted internal
     direction is δ = U_r u, which lies in range(b) by construction, because U_r is orthonormal and
     spans it. No full-length (M) internal vector is ever formed or displaced.
     - Write n = ‖u‖ and û = u/n.
   - **The internal path** (the handoff's g_q(q ± εu), with ε = `hvp_epsilon`):
     1. **Back-transform both sides first.** r± = `coords.step_cartesian(x, ±ε (U_r û) /
        coords.weights)`, both computed before any gradient call.
     2. **If both converged:** g± = `objective.at(r±.x)` gradients, and
        A u = n · U_rᵀ (`coords.b_pinv(r₊.x)`ᵀ g₊ − `coords.b_pinv(r₋.x)`ᵀ g₋) / (2ε).
        - **B⁺ is taken at each displaced point.** That carries the curvature term, so no C_r is
          added on this path.
        - **path = "internal"**, at exactly 2 gradient calls.
   - **The fallback, for this product only,** taken when either r± has `converged` False. There is
     **no ε/2 retry.**
     - **Cost of the failed attempt:** none in gradient calls, because the back-transforms come
       first. It is still counted in `n_hvp_fallbacks`.
     - **The Cartesian path**, with ε_c = `hvp_epsilon_cartesian`: d = T u, h = ‖d‖, d̂ = d/h,
       A u = U_rᵀ `basis.b_pinv`ᵀ [(g(x + ε_c d̂) − g(x − ε_c d̂))·h/(2ε_c)] + C_r u.
     - **path = "cartesian"**, at exactly 2 gradient calls.
   - **Every product** costs exactly 2 gradient calls, never `hessian=True`, from `objective.at(·)`.
   - **Forbidden:** holding B⁺ at the base point for the internal path. It misses K (P5: 0.40 and
     0.052 relative error).
   - **A mixed run.** The two paths agree only to O(ε²), about 2e-6 on the test surfaces. A Lanczos
     run that mixes them sees a slightly inconsistent operator. That is accepted and logged
     (`hvp_paths`).
4. **`GeodesicLanczosRFO(coords, *, trust_radius=TRUST_RADIUS_MAX, fmax=FMAX_PHYSICAL,
   max_steps=200, max_lanczos=MAX_LANCZOS, hvp_epsilon=HVP_EPSILON,
   hvp_epsilon_cartesian=HVP_EPSILON_CARTESIAN, lanczos_tol_abs=LANCZOS_TOL_ABS, seed=0)`.**
   - **Validation.** `trust_radius` must be in (0, 0.15]; the other numbers positive and finite;
     the integers ≥ 1. Otherwise `ValueError`.
   - **`.optimize(objective, x0) -> TSResult`.** x0 must be `(3N,)` and finite, else `ValueError`.
     It never modifies x0.
5. **The loop** (`missions/release-0.4.0/SPEC.md` §5.3, §5.4).
   1. **Start.** `objective.at(x0)` (E, g); H_x = I(3N); R = `trust_radius`; `rng =
      np.random.default_rng(seed)`; no carried mode.
   2. **At each point x.**
      - **Setup.** `coords.build(x)`; the basis; g_r = U_rᵀ b⁺ᵀ g;
        `gmax = max|basis.b.T @ (U_r @ g_r)|`; C_r.
      - **The start vector** is the carried mode's Cartesian image c, as U_rᵀ (basis.b @ c),
        normalised, if one exists with that norm ≥ 1e-8. Otherwise `rng.standard_normal(rank)`.
      - **Lanczos.** `lanczos_lowest` with `max_iter = rank if gmax ≤ fmax else max_lanczos`, and
        `tol_abs = lanczos_tol_abs`.
   3. **The guard (F10).** It fires if the previous accepted step left from an origin with θ₁ < 0,
      and this point's estimate is converged with θ₁ ≥ 0.
      - **Rollback.** Restore the origin's x, E, g, H_x (the matrix before that step's Bofill
        update) and carried mode.
      - **Shrink.** R = min(R, step length)/2.
      - **Count.** `n_rejected += 1`, `n_steps += 1`, consecutive += 1.
      - **Then.**
        - stop `min_trust_radius` if R < `TRUST_RADIUS_MIN`;
        - stop `index_lost` if consecutive ≥ `MAX_CONSECUTIVE_REJECTIONS`;
        - stop `max_steps` if n_steps ≥ `max_steps`;
        - otherwise re-plan from the origin, reusing its stored Lanczos result. No new products
          are spent at the origin.
   4. **Verdict at gmax ≤ fmax.**
      - `higher_order_saddle` if θ₂ < 0;
      - `converged` if θ₁ < 0;
      - `not_a_saddle` if the estimate is converged and θ₁ ≥ 0.
      - (At gmax ≤ fmax, Lanczos runs to `rank`, so it is converged.)
      - Stop `max_steps` if n_steps ≥ `max_steps`.
   5. **The step.**
      - **The model.** H_r = sym(U_rᵀ `hessian_to_internal(x, H_x, g)` U_r); P = I − v vᵀ;
        H_r′ = P H_r P + θ₁ v vᵀ.
      - **The mode.** (values, vectors) = `eigh(H_r′)`; `followed` = argmax |vectorsᵀ v|.
      - **The partitioned step.** s = `_prfo_step(values, vectors, g_r, followed)`, imported from
        `eta_tsopt.opt.prfo` unchanged.
      - **Trust.** L = ‖T s‖. If L > R, then s ← s·R/L and L = R.
      - **The prediction.** predicted = g_r·s + ½ sᵀH_r′s.
      - **The move.** `moved = coords.step_cartesian(x, (U_r @ s) / coords.weights)`; count
        `backtransform_fallbacks` when `moved.converged` is False. Then `objective.at(moved.x)`
        and `n_steps += 1`.
      - **The ratio rule** (if |predicted| > 1e-12): ratio = ΔE/predicted. Halve R if
        ratio ∉ [0.25, 1.75]; R = min(2R, 0.15) if ratio ∈ [0.75, 1.25].
      - **Record the origin:** x, E, g, H_x (before the update), θ₁, the Lanczos result, and L.
        Carry the mode c = T v / ‖T v‖.
      - **Update.** H_x ← `bofill_update(H_x, x_new − x, g_new − g)`; consecutive = 0 on an
        accepted point.
   6. **Failures.** `CalculatorError` gives `calculator_error`, and `CoordinateError` gives
      `coordinate_error` (with the message in `diagnostics["error"]`). The result carries the last
      point whose evaluation and coordinates both succeeded.
6. **The result.** `TSResult`:
   - `converged = stop_reason == "converged"`, `method_used="lanczos_rfo"`, `tier_used="none"`;
   - `ts_molecule`, `energy_ha` at the last good point;
   - `imaginary_freq_cm1=None`, `irc_verified=False`;
   - the counts as deltas of the objective's counters;
   - **`diagnostics`:**
     - `base_diagnostics(…, n_hessian_refreshes=0, …)`;
     - the per-step lists `lambda_min`, `lambda_2` (nan → `float("nan")`), `lanczos_iterations`,
       `lanczos_converged`, `lanczos_residual`, `n_hvp_gradient_calls`, `mode_overlap`
       (|c_k·c_{k−1}|) and `min_singular_value`;
     - `hvp_paths`: one list per macro-step, each holding the path (from `HVP_PATHS`) of every
       product in order;
     - `n_hvp_fallbacks` (an int per run);
     - `n_rejected`, `initial_hessian="model"`, `hvp_epsilon`, `hvp_epsilon_cartesian`, `seed`;
     - `error` when set.

   **The docstring** says `converged=True` proves at least one negative curvature direction, not
   exactly one: a proven index ≥ 2 stops `higher_order_saddle`, and the index is verified by
   `IRCVerifier.attach`. A `mode_overlap` jump at a degenerate λ_min is expected.
7. **Exports** (`opt/__init__.py`, `__all__`): `GeodesicLanczosRFO`, `LanczosResult`,
   `lanczos_lowest`, `LANCZOS_STOP_REASONS`.
8. **Lanczos tests** (`tests/unit/test_lanczos.py`):
   - (a) **Full dimension.** Seeded random symmetric A (n = 5, 12, 30) with a gap ≥ 0.1 at the
     bottom; at `max_iter = n`, θ₁ = `eigvalsh(A)[0]` to 1e-8, |v·v_exact| > 1 − 1e-8, and
     `converged`.
   - (b) **Breakdown.** v0 = the exact lowest eigenvector gives `n_iter == 1`, `converged`,
     residual ≤ 1e-10, θ₂ nan.
   - (c) **Degenerate.** diag(−1, −1, 2, 3) from a generic v0: θ₁ = −1 to 1e-10, and v lies in
     span(e₁, e₂).
   - (d) **Partial.** n = 30, `max_iter = 4`: θ₁ ≥ λ₁ − 1e-12 and θ₂ ≥ λ₂ − 1e-12 (Ritz upper
     bounds).
   - (e) **Errors.** A zero v0, a nan v0, a wrong shape, and `max_iter = 0` raise `ValueError`.
9. **B0 tests** (`tests/unit/test_lanczos_rfo.py`; every calculator here raises `RuntimeError` on
   `hessian=True`, wrapped where it is an existing one).
   - (a) **US-002 HVP, both paths** (the advisor's notes). The reference is U_rᵀ
     `hessian_to_internal(x, H_exact, g)` U_r u, with H_exact computed outside B0. For each surface
     there are three seeded unit u (`default_rng(0)`).
     - **The surfaces:**
       - **LEPS:** `GeodesicInternals(["H"]*3)` at the bent AC5 start (`test_ac5_leps.START`'s
         coordinates), with H_exact from the analytic calculator;
       - **Morse-7:** `GeodesicInternals(["H"]*7)` with a test-local, rotation-invariant
         pairwise-Morse calculator (D = 0.05 Eh, a = 1.5 Å⁻¹). r₀ comes from the reference geometry
         in P5 (`p5_hvp_internal.py`: `ref_pos` plus an atom at the origin), evaluated at
         reference + 0.15·`default_rng(5)`.standard_normal(21). H_exact is the central difference of
         its analytic gradient, h = 1e-5 Å;
       - **MB:** `CartesianCoordinates(1, project_rigid=False)` at (−0.5, 1.0, 0), with H_exact
         analytic.
     - (a1) **Internal path:** within 1e-5 relative of the reference (P5 maximum 1.7e-6), with
       path "internal" and exactly 2 gradient calls.
     - (a2) **Cartesian path** (called directly, or forced as in a4): within 1e-5 relative of the
       reference (P5 maximum 3.3e-7), with exactly 2 gradient calls.
     - (a3) **The two agree:** ‖A_int u − A_cart u‖ ≤ 1e-5·‖A_cart u‖. This is the stated tolerance,
       about 6× the measured worst case.
     - (a4) **Forced failure.** A test-local coordinate wrapper delegates everything to the
       wrapped system, except that `step_cartesian` returns `converged=False` on chosen calls.
       - **Both sides fail:** path "cartesian", A u equal (`array_equal`) to a direct Cartesian-path
         call, 2 gradient calls, and the fallback counted.
       - **Only the − side fails:** the same.
       - **No ε/2 retry:** the wrapper records exactly 2 `step_cartesian` calls per failed product.
     - (a5) **In a run.** B0 on MB from (−0.5, 1.0, 0) with a wrapper that fails every
       `step_cartesian` with |‖dq‖ − `HVP_EPSILON`| ≤ 1e-12. In `CartesianCoordinates(1, False)`
       the weights are 1 and U_r is orthonormal, so that is exactly the HVP displacements, never a
       macro-step:
       - `n_hvp_fallbacks` equals the total of `lanczos_iterations`, and every entry of every
         `hvp_paths` list is "cartesian";
       - it is `converged`, at the same saddle within 1e-6 as the unwrapped run.

       The unwrapped run on LEPS-bent or Morse-7 has every path "internal" and
       `n_hvp_fallbacks == 0`.
     - (a6) **F21.** A wrapper counting `build` calls shows none between a macro-step's build and
       its last HVP. In total, `build` is called once per evaluated point.
   - (b) **F2.** At one macro-step's state (exposed by a small private helper, or reconstructed
     in the test from the same formulas), v is an eigenvector of H_r′ with eigenvalue θ₁:
     ‖H_r′v − θ₁v‖ ≤ 1e-10.
   - (c) **F1 bath** (`missions/release-0.4.0/SPEC.md` §5.8). A test-local 7-atom calculator.
     - **Energy.** E = MB(x₀, y₀) + 500 z₀² + ½ yᵀK y + (c·y)(x₀² + y₀²), where y is the other 18
       components.
     - **Constants.** `rng = np.random.default_rng(0)`; A = rng.standard_normal((18, 18));
       K = AAᵀ/18 + 0.5 I; c = 0.05·rng.standard_normal(18).
     - **The runs.** Starts from `default_rng(2)`: 4 runs, alternating `MB_SADDLES[k % 2]`, x₀ and
       y₀ each + 0.05·N(0,1), z₀ = 0, the bath 0.05·N(0,1). Use
       `CartesianCoordinates(7, project_rigid=False)` and `fmax=FMAX_SURFACE`.
     - **Assert for each run:**
       - `converged`;
       - (x₀, y₀) within 1e-3 of an MB saddle;
       - `n_hess_calls == 0`;
       - `min(lanczos_iterations) < 21`;
       - `n_grad_calls ≤ (2·MAX_LANCZOS + 1)·n_steps + 2·21 + 1`.
   - (d) **US-004 bowl.** One atom, E = x² + y² + z², from the origin: `stop_reason ==
     "not_a_saddle"`, `converged` False, `n_steps == 0`.
   - (e) **F3 index 2.** One atom, E = −x² − 2y² + 5z², from the origin: `stop_reason ==
     "higher_order_saddle"`, `converged` False, `lambda_2[-1] < 0`.
     - **The eigenvalues must be distinct.** With a degenerate pair (−x² − y²), Krylov sees one
       copy, θ₂ = 10, and B0 would report `converged`. That is the documented limit (docstring),
       and a second, separate test pins it: E = −x² − y² + 5z² from the origin gives `converged`
       True and `lambda_2[-1] > 0`.
   - (f) **F10 rollback.** A guard is forced by monkeypatching `lanczos_lowest`, after a first
     negative estimate, to return a converged non-negative θ₁ once. Assert:
     - `n_rejected == 1`;
     - the run continues from the origin's x;
     - the next planned step's model equals the origin's (H_x restored; check through a spy on
       `bofill_update` call arguments, or on the step taken);
     - R halved below the rejected step length.

     A forced always-non-negative result after a negative origin gives `index_lost` after 8
     rejections.
   - (g) **Failures.** A calculator raising `CalculatorRunError` on its 5th call gives
     `calculator_error` with a finite last-good point. A `CoordinateError` (monkeypatched
     `step_cartesian`) gives `coordinate_error`.
   - (h) **Vocabulary.** Every result in (c)–(g) has `diagnostics["stop_reason"] in
     LANCZOS_STOP_REASONS`.
   - (i) **Determinism.** Two runs with `seed=0` give equal results. Validation errors raise
     `ValueError`.

## 3. Implementation Plan (Task List)

- [ ] `lanczos.py`: the docstring (Lanczos 1950, Paige 1972, Baker 1986, Bofill 1994), constants,
  `LanczosResult`, `lanczos_lowest`, the two-path HVP, `GeodesicLanczosRFO`.
- [ ] Exports.
- [ ] `tests/unit/test_lanczos.py` (a)–(e), and `tests/unit/test_lanczos_rfo.py` (a)–(i).
- [ ] Run the oracle, and report the new tests' time.

## 4. The Negative Space (Constraints)

- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference anything under
    `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
  - **DO NOT** read Sella's or ASE's source, or any Lanczos or dimer implementation. Build from the
    papers named.
- **No Hessian.**
  - **DO NOT** call `Objective.at(…, hessian=True)`, `objective.calculator` directly, or anything
    that forms a finite-difference Hessian.
  - **DO NOT** call a private method of a coordinate system. Use `hessian_to_internal(x, zeros,
    g)` for the curvature term.
- **Composed code.**
  - **DO NOT** edit `prfo.py`, `minimize.py`, `objective.py`, `types.py`, `coords/` or
    `calculators/`. Import `_prfo_step` and `bofill_update` unchanged.
  - **DO NOT** add values to `minimize.STOP_REASONS`.
- **The model.** **DO NOT** write the Lanczos correction back into H_x.
- **Files.** **DO NOT** edit files outside `src/eta_tsopt/opt/lanczos.py`,
  `src/eta_tsopt/opt/__init__.py`, the two new test files and (only if it pins `__all__`)
  `tests/unit/test_package.py`.

## Proof contract

- [ ] `tests/unit/test_lanczos.py` (a)–(e) and `tests/unit/test_lanczos_rfo.py` (a)–(i) pass.
- [ ] Slices 01–03's tests and all existing unit tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.2 Q3; §2.3 F1, F2, F3, F7, F9, F10, F14, F16,
  F17, F21; §2.4 R2; §4 US-001..US-004; §5.2, §5.3, §5.4, §5.8, §5.12 P3, P5.
- **Handoff.** `docs/handoff/v0.4.0.md` §2.1.
- **Code.**
  - `src/eta_tsopt/opt/prfo.py` (`_prfo_step`, `bofill_update`, the trust and ratio rules to
    mirror);
  - `src/eta_tsopt/opt/minimize.py` (`reduced_basis`, `base_diagnostics`, `TRUST_RADIUS_*`);
  - `src/eta_tsopt/coords/base.py` (`CoordinateSystem`).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p3_b0.py` (functions `lanczos`, `b0`,
  class `Bath`) and `p5_hvp_internal.py` (the three HVP variants; class `Morse`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (replan R2)

## Dependencies

- OPR.0.4.0.3 (03-ci-neb-b1): ordering only, because both edit `opt/__init__.py`.
