---
id: OPR.0.1.0.7
slice: 07-saddle-search
mission: release-0.1.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Provide GeodesicPRFOOptimizer (mode-following P-RFO with trust radius, Bofill and bounded exact-Hessian refreshes) and IRCVerifier (imaginary-mode check, two-sided relaxation, distinctness), passing TJ's AC3 on Muller-Brown and AC5 on LEPS H3."
depends_on: [OPR.0.1.0.3, OPR.0.1.0.5, OPR.0.1.0.6, OPR.0.1.0.8]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/prfo.py, src/eta_tsopt/opt/irc.py, src/eta_tsopt/opt/__init__.py, src/eta_tsopt/opt/minimize.py, tests/unit/test_minimize.py, tests/unit/test_minimize_stall.py, tests/unit/test_prfo.py, tests/unit/test_irc.py, tests/unit/test_ac3_muller_brown.py, tests/unit/test_ac5_leps.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Saddle search: GeodesicPRFOOptimizer, IRCVerifier, AC3 and AC5

## Intent

Provide `GeodesicPRFOOptimizer` and `IRCVerifier`. The optimizer is a mode-following P-RFO with a trust radius, Bofill updates and bounded exact-Hessian refreshes. The verifier checks the imaginary mode, relaxes both downhill sides and judges them distinct. Together they pass TJ's AC3 (Müller-Brown, Cartesian) and AC5 (LEPS H₃, geodesic).

**Replan R4** (mission §2.4) adds US-010: a fix to slice 06's `GeodesicMinimizer`, which `IRCVerifier` uses to relax both sides. As audited, a rejected step leaves x, g and H unchanged, so the minimiser can re-evaluate the identical step, each time with a real calculator call. US-010 makes every rejection shrink the trust radius below the rejected step's own length, and stops the run once R falls below a floor.

**Replan R5** (mission §2.4) adds US-011, the index guard, to `GeodesicPRFOOptimizer`. As first specified, AC5 failed: in `GeodesicInternals`, a full 0.15 Å uphill step on a Bofill Hessian that underestimated the negative curvature (−0.017 against an exact −0.147 Eh/Å²) overshot the ridge. It landed at r = 0.937/0.795 Å, 175.7°, where the exact internal Hessian has no negative eigenvalue, and P-RFO then climbed a positive mode into the repulsive wall. US-011 rejects a step that turns a one-negative-eigenvalue point into one without exactly one, returns to that point, takes an exact Hessian there and halves the trust radius below the step's length.

**Ledger node:** `saddle_search` (Module, parent `eta_tsopt`; depends on `calculators_core`, `coordinates`, `minimizer`). Its files: `src/eta_tsopt/opt/prfo.py` and `src/eta_tsopt/opt/irc.py`. This slice also exports the new names from `src/eta_tsopt/opt/__init__.py`. US-010 changes `src/eta_tsopt/opt/minimize.py` (node `minimizer`), one assertion in its `tests/unit/test_minimize.py`, and adds `tests/unit/test_minimize_stall.py`.

## 1. The Confidence Mandate

**Score: 9/10.** The criteria are TJ's:
- AC3's start set (P3b "Both as written (Rec)", row `qitem-20261205015443-ecd63130`);
- the Cartesian mode on Müller-Brown and the geodesic test on LEPS (Q2 "Cartesian mode + LEPS test (Rec)", row `qitem-20261205014052-3210095b`).

The algorithm is mission §5.5 (P-RFO), §5.6 (caps, failure semantics) and §5.7 (the IRC rule), from red-team findings F4, F13, F17 and F25.

Resolve ran this slice's exact P-RFO and IRC rules in a throwaway Cartesian prototype on 2026-12-05 (not shipped), built on the audited slice 03 calculators:
- **AC3.** All 8 starts converged to their own saddle (within 4e-6) in 4, 5, 5, 6, 6, 7, 9 and 9 gradient calls plus 1 Hessian call. Each passed the eigenvalue IRC, with endpoints within 5e-7 of two different tabulated minima.
- **AC5, in Cartesian with rigid projection.** It converged in 12 gradient calls to r = 0.9152/0.9163 Å at 179.87°, with mode overlaps 0.94–1.00. The frequency IRC found one mode at −1583 cm⁻¹ and relaxed to H₂ + H on opposite sides (r = 0.7418 Å, the other pair 2.38 Å).

**US-010 (R4).** Resolve ran the US-010 rule on a throwaway copy of the audited slice 06 code on 2026-12-05 (`~/.hacf/ts-hacf/drafts/release-0.1.0/r4/`, not shipped). It used the six US-009 Müller-Brown starts (each tabulated minimum offset by (+0.10, +0.10, 0) and by (−0.10, −0.05, 0)). A repeat is an evaluation at an x bitwise equal to one already evaluated in the run.
- **Clean.** As audited and with US-010, all six converge within 4.0e-7 of their minimum, with the same step counts: 17, 9, 7, 8, 8 and 7 (9, 2, 0, 1, 0 and 1 rejected). The 16 displacements off the two saddles converge in 7–13 steps (worst 4.3e-7 from a minimum) with 0 repeats; as audited, they gave 1 repeat.
- **With a deterministic energy noise of 1e-6·sin(1e6·x + 7.3e5·y + 0.5).** As audited, three starts converge, and three run to `max_steps` (200 steps, 192–195 rejected, R down to 2.8e-10), with 528 repeats in total. With the auditor's halving rule alone (R ← min(R, ‖Δx_lin‖₂)/2, no floor), there were still 407 repeats: R collapsed to about 1e-17, below the floating-point resolution of x, so x + Δx = x. With US-010 (halving plus the floor), there were **0 repeats**. The same three converge identically, and the other three stop with `min_trust_radius` after 36, 23 and 19 steps.
- **With a gradient bias of 1e-2 on x.** As audited: 532 repeats. With US-010: **0 repeats**, and stops after 33, 22 and 19 steps.
- **Slice 06's own tests.** On the US-010 code, `tests/unit/test_minimize.py` and `test_minimize_surfaces.py` give 32 passed and 1 failed. The failure is `test_constants`, whose exact `STOP_REASONS` tuple US-010 extends.

**R5, the index guard (US-011).** The mission §7 risk came true: the builder's US-001 code (uncommitted at `28a25c2`) failed AC5, `max_hessian_refreshes` after 13 steps, min σ 2.5e-10. Resolve ran throwaway copies of that `prfo.py` on 2026-12-05 (`~/.hacf/ts-hacf/drafts/release-0.1.0/r5/`, not shipped):
- **Variants that fail AC5.** Exact Hessians at every step; refreshing at the first wrong count (streak 1); following the lowest mode; following only negative modes; trust caps of 0.12, 0.10 and 0.075 Å. A cap of 0.05 Å passes, but 0.075 fails, so it was rejected as a tuned number, not a rule. Returning to the previous point without an exact Hessian there also fails: the Bofill curvature stays near zero and every shorter step loses the index again.
- **AC5 with US-011.** Converged in 7 steps: 7 gradient calls and 2 Hessian calls, 1 rejection. The saddle is r = 0.9163/0.9166 Å at 179.73°, min σ 0.354. The frequency IRC verified it: one mode at −1596.8 cm⁻¹, with ends (r_AB, r_BC) = (2.576, 0.7419) and (0.7419, 2.578) Å.
- **AC3 with US-011.** All 8 starts converge to their own saddle, unchanged: 5, 6, 7, 9 and 5, 4, 9, 6 gradient calls, 1 Hessian call each, 0 rejections. These match the builder's AC3 run.
- **Not tuned to AC5's start.** On 20 LEPS starts (r_AB/r_BC of 0.80/1.10, 1.10/0.80, 0.85/1.00, 0.90/0.95 and 0.75/1.30 Å, each at 130°, 150°, 165° and 175°), the search and the frequency IRC both pass on 16 with US-011, against 10 on the code as first specified. The 4 that fail start from 0.75/1.30 Å, inside the H₂ + H valley, where no negative curvature exists for the guard to keep. In Cartesian (`project_rigid=True`), AC5 still converges (11 steps, 2 Hessian calls, 1 rejection) and its IRC passes.
- **The guard's own test.** On the test-local ridge in the Proof contract, the run converges to the origin with 1 rejection and 2 Hessian calls. With `max_hessian_refreshes=0` it stops `max_hessian_refreshes` at the point before the rejected step. The convex and quadratic-saddle tests in the Proof contract give the same numbers as without the guard.

The point below 10: the rest of the Proof contract (`test_prfo.py`, `test_irc.py`, `test_minimize_stall.py`) is not written yet, so its numbers are verified only in the prototypes above.

Questions to reach 10: none open. If AC3 or AC5 fails, stop and report it to the lead for a Replan of this slice. **Never loosen a criterion.**

## Mini-requirements

1. US-001 (`GeodesicPRFOOptimizer(coords, *, trust_radius=0.15, fmax=FMAX_PHYSICAL, max_steps=100, max_hessian_refreshes=3, initial_mode=None)`, `optimize(objective, x0) -> TSResult`):
   - **Arguments.**
     - `trust_radius` must be in (0, 0.15], else `ValueError`.
     - `initial_mode`, when given, is a Cartesian `(3N,)` vector with norm > 0, else `ValueError`.
     - `x0` is `(3N,)` in Å and is never mutated.
     - `FMAX_PHYSICAL`, `FMAX_SURFACE`, `reduced_basis`, `MinimizeResult` and the RFO helpers come from `eta_tsopt.opt.minimize` (slice 06).
   - **Step 0.** One exact Hessian: E, g_x, H_x = `objective.at(x0, hessian=True)`. H_x is Cartesian (Eh/Å²) from then on.
   - **Each iteration k = 0, 1, …**
     1. **The basis.** `coords.build(x)`, then the slice 06 `reduced_basis` (U_r, B⁺). Then g_r = U_rᵀ(B⁺)ᵀg_x and H_r = U_rᵀ·`coords.hessian_to_internal(x, H_x, g_x)`·U_r, symmetrised. Append `coords.min_singular_value(x)` to `diagnostics["min_singular_value"]`.
     2. **Convergence.** g_conv = Bᵀ U_r g_r. If max |g_conv| ≤ `fmax`, stop `converged`. If k = `max_steps`, stop `max_steps`.
     3. **Diagonalise.** H_r = V Λ Vᵀ (ascending), and n_neg = #(λ < −1e-6), appended to `diagnostics["n_negative_eigenvalues"]`. Then the index guard (US-011) checks the step that led here; when it rejects it, the iteration ends there and US-011 says what follows.
     4. **Refresh (US-002).** Check its two triggers. A refresh replaces H_x with `objective.at(x, hessian=True)` (and E, g_x with its values), resets R = 0.15 and the streak to 0, and redoes steps 1–3 at the same x. The redo does not append to the two lists or count toward the streak.
     5. **Choose the followed mode.** Each eigenvector's Cartesian image is c_i = B⁺U_r v_i / ‖B⁺U_r v_i‖.
        - At k = 0, the followed mode is the lowest (i = 0), or, with `initial_mode` m₀, argmax_i |c_iᵀ m₀/‖m₀‖|.
        - At k > 0, it is argmax_i |c_iᵀ c_prev|, where c_prev is the previous followed image.

        Append the chosen |overlap| to `diagnostics["mode_overlap"]` (at k = 0 only when `initial_mode` is given), and λ_k to `diagnostics["followed_eigenvalue"]`.
     6. **The P-RFO step** (Baker, J. Comput. Chem. 1986, 7, 385). In the eigenbasis g̃ = Vᵀg_r.
        - Along the followed mode: λ_p = ½λ_k + ½√(λ_k² + 4g̃_k²) and s̃_k = −g̃_k/(λ_k − λ_p).
        - Along the others: λ_n is the lowest eigenvalue of the augmented matrix [[diag(λ_{i≠k}), g̃_{i≠k}], [g̃_{i≠k}ᵀ, 0]], and s̃_i = −g̃_i/(λ_i − λ_n).
        - Then s_r = V s̃.
     7. **Trust.** Δx_lin = B⁺U_r s_r. If ‖Δx_lin‖₂ > R, scale s_r by R/‖Δx_lin‖₂. The predicted change is ΔE_pred = g_rᵀs_r + ½s_rᵀH_r s_r.
     8. **Step.** `bt = coords.step_cartesian(x, (U_r s_r)/w)` with w = `coords.weights` and mask None. A `bt.converged` of False increments `diagnostics["backtransform_fallbacks"]`. x_new = bt.x; evaluate E_new, g_new = `objective.at(x_new)`. The step is taken, and counts in `n_steps`, whatever E_new is. Only the index guard (US-011) can reject it, at the next iteration's step 3.
     9. **Update R.** If |ΔE_pred| > 1e-12, with ρ = (E_new − E)/ΔE_pred: R ← R/2 when ρ < 0.25 or ρ > 1.75, and R ← min(2R, 0.15) when 0.75 ≤ ρ ≤ 1.25. Otherwise R is unchanged.
     10. **Bofill update** of H_x (US-003) with d = x_new − x and y = g_new − g_x. Then x, E, g_x ← new, and k ← k + 1.
   - **The result.** `TSResult` with:
     - `method_used="prfo"`, `tier_used="none"`;
     - `ts_molecule = objective.template.with_coordinates(x)`, `energy_ha = E` (`nan` if no evaluation succeeded);
     - `imaginary_freq_cm1=None`, `irc_verified=False` (only `IRCVerifier.attach` sets them);
     - `n_grad_calls` and `n_hess_calls` as the **deltas** of the objective's counters over this call;
     - `wall_time_sec`.
2. US-002 (refresh, mission §5.5): a refresh triggers when R < 1e-3 Å, or when the streak of consecutive iterations with n_neg ≠ 1 reaches 3. The streak counts step 3 of each iteration, including k = 0, and resets on n_neg = 1.
   - If `max_hessian_refreshes` refreshes are already spent, stop with `stop_reason="max_hessian_refreshes"` and `converged=False`.
   - Otherwise refresh and count it in `diagnostics["n_hessian_refreshes"]`.
   - The index guard's exact Hessians (US-011) are refreshes too: they share the `max_hessian_refreshes` cap and the `n_hessian_refreshes` count. A run therefore makes at most 1 + `max_hessian_refreshes` Hessian calls.
3. US-003 (Bofill, J. Comput. Chem. 1994, 15, 1): with ξ = y − H d:
   - Skip the update when ‖ξ‖·‖d‖ < 1e-12 (mission §5.4).
   - Otherwise:
     - ΔH_PSB = (ξdᵀ + dξᵀ)/(dᵀd) − (ξᵀd)·ddᵀ/(dᵀd)²;
     - φ = (ξᵀd)²/((ξᵀξ)(dᵀd));
     - ΔH_MS = ξξᵀ/(ξᵀd), used only when |ξᵀd| > 1e-12 (otherwise φ = 0);
     - H ← H + φ·ΔH_MS + (1 − φ)·ΔH_PSB, symmetrised.
   - Public as `bofill_update(h, d, y)` in `prfo.py`.
4. US-004 (`diagnostics`): the slice 06 minimum key set, with `stop_reason` from `STOP_REASONS`, `initial_hessian="exact"` and `frozen_max_deviation=[]`. `n_rejected` is the number of steps the index guard rejected (US-011). Add `mode_overlap`, `followed_eigenvalue`, `n_negative_eigenvalues` and `min_singular_value` (lists, as in US-001 and US-011). `error` is present on the two error stops.
5. US-005 (failure semantics, mission §5.6): identical to slice 06's.
   - A `CalculatorError` gives `stop_reason="calculator_error"` and a `CoordinateError` gives `stop_reason="coordinate_error"`, each with `diagnostics["error"]`, `converged=False`, and the last good x and E.
   - Any other exception propagates.
   - `optimize` never raises for `max_steps` or `max_hessian_refreshes`.
6. US-006 (`IRCVerifier(minimizer_factory, *, mode, masses=None, rigid_modes="auto", displacement=0.15, imag_cutoff_cm1=-50.0, eig_cutoff=-1e-3, distinct_tol=0.1)`, `verify(objective, x_ts) -> IRCReport`, mission §5.7):
   - **Arguments.** `minimizer_factory` is a zero-argument callable returning a fresh `GeodesicMinimizer`; it is called once per side. `mode` is `"frequencies"` or `"eigenvalues"` (required, no default). `rigid_modes` is `"auto"` or `"none"`. Anything else raises `ValueError`.
   - **Masses.**
     - From the argument: amu, one per atom, all > 0, else `ValueError`; `masses_source="argument"`.
     - Otherwise: `rdkit.Chem.GetPeriodicTable().GetMostCommonIsotopeMass(symbol)` for each of `objective.template.symbols`, with `masses_source="rdkit-most-common-isotope"`. This follows eta `src/eta_rxncat/thermo/masses.py` @ `3b6d17b`; if code is copied from it, use the mission §5.10 port header.
     - Masses are resolved in both modes.
   - **The Hessian.** One call: E_ts, H = `objective.at(x_ts, hessian=True)`.
   - **Rigid modes** (public helper `rigid_mode_basis(x, masses, rigid_modes) -> NDArray (3N, k)`, orthonormal, in mass-weighted space):
     - `"none"`: k = 0.
     - `"auto"`, N = 1: the 3 translations.
     - `"auto"`, otherwise: the translations √m_i·ê_a, and the rotations √m_i·(â × (r_i − r_com)) about the principal axes of the mass-weighted inertia tensor. The molecule is linear (rotation about the smallest-moment axis dropped, k = 5) when the smallest principal moment is < 1e-4 × the largest; otherwise k = 6.
     - Orthonormalise with QR.
   - **`mode="frequencies"`.**
     - H_mw = M^{−½} H M^{−½}. D is an orthonormal basis of the complement of the rigid basis (3N × (3N − k)), and λ, W = eigh(Dᵀ H_mw D).
     - ν_i = sign(λ_i)·√|λ_i|·`CM1_PER_SQRT_EH_ANG2_AMU`, where `CM1_PER_SQRT_EH_ANG2_AMU = √(E_h/(1e-20·u))/(2πc)` with CODATA 2018 E_h = 4.3597447222071e-18 J, u = 1.66053906660e-27 kg and c = 2.99792458e10 cm/s (= 2720.2286…).
     - `mode_check` holds iff exactly one ν < `imag_cutoff_cm1`. `soft_imaginary_modes` = the ν with `imag_cutoff_cm1` ≤ ν < 0. `imaginary_freq_cm1` = ν₀ if ν₀ < 0, else None.
     - The direction is u = D W[:, 0] (unit, mass-weighted), and Δx = `displacement`·M^{−½}u (Å).
   - **`mode="eigenvalues"`.**
     - λ, V = eigh(H) (raw, working units, no projection).
     - `mode_check` holds iff exactly one λ < `eig_cutoff`. `imaginary_freq_cm1=None`.
     - Δx = `displacement`·V[:, 0].
   - **Sign.** The direction vector's largest-|component| entry (first such index) is made positive. The forward side is x_ts + Δx and the backward side is x_ts − Δx.
   - **Relaxation.** Only when `mode_check` holds: each side runs `minimizer_factory().minimize(objective, x_ts ± Δx)` (slice 06). Otherwise both relaxations are skipped (`forward = backward = None`), and the distinctness fields are `None`/False.
   - **Distinct.**
     - With `"auto"`: `kabsch_rmsd(a, b)` (public helper: unweighted centroids, the optimal proper rotation with the det(·) = −1 correction, RMSD over atoms).
     - With `"none"`: the unaligned RMSD ‖a − b‖₂/√N (for one atom, the Euclidean distance).
     - `distinct` holds iff rmsd(forward, backward) > `distinct_tol`, rmsd(forward, ts) > `distinct_tol` and rmsd(backward, ts) > `distinct_tol`.
     - `both_below_ts` holds iff both endpoint energies are < E_ts.
   - **Verdict.** `irc_verified = mode_check ∧ forward.converged ∧ backward.converged ∧ distinct ∧ both_below_ts`.
   - **Errors.** `verify` never raises for a `CalculatorError` or `CoordinateError`. A failure at the Hessian gives a report with `irc_verified=False` and `error` set. The relaxations already return `converged=False` with their own stop reasons.
7. US-007 (`IRCReport`, a frozen dataclass):
   - the verdict: `irc_verified`, `mode`, `mode_check`, `n_below_cutoff`, `imaginary_freq_cm1`;
   - the spectrum: `frequencies_cm1: tuple[float, ...] | None`, `eigenvalues: tuple[float, ...] | None`, `soft_imaginary_modes: tuple[float, ...]`;
   - the relaxations: `forward: MinimizeResult | None`, `backward: MinimizeResult | None`;
   - the comparison: `distinct: bool`, `rmsd_endpoints`, `rmsd_forward_ts`, `rmsd_backward_ts` (float | None), `both_below_ts: bool`, `energy_ts_eh` (float | None);
   - the bookkeeping: `masses_source`, `n_grad_calls`, `n_hess_calls` (counter deltas over `verify`), `error: str | None`.

   `IRCVerifier.attach(result: TSResult, report: IRCReport) -> TSResult` returns `result.model_copy(update=...)`:
   - `irc_verified` from the report;
   - `imaginary_freq_cm1` from the report (unchanged when the report has none);
   - a new `diagnostics` dict holding the old keys plus `masses_source` and `irc` (a dict of the report's scalar fields).

   The input `result` is not mutated.
8. US-008 (AC3, TJ Q2 + P3b A): for each saddle s of `MB_SADDLES`, and each offset of (±0.15, 0, 0) and (0, ±0.15, 0) (8 starts):
   - **The search.** `Objective(MullerBrownCalculator(), muller_brown_state(sx, sy))` and `GeodesicPRFOOptimizer(CartesianCoordinates(1, project_rigid=False), fmax=FMAX_SURFACE).optimize(objective, s + offset)`. The run converges, its (x, y) lands within 1e-3 of s, and `result.n_grad_calls < 15`.
   - **The verification.** `IRCVerifier(lambda: GeodesicMinimizer(CartesianCoordinates(1, project_rigid=False), fmax=FMAX_SURFACE), mode="eigenvalues", rigid_modes="none")` gives `irc_verified=True`.
   - **The endpoints.** Each endpoint's (x, y) lies within 1e-3 of a tabulated `MB_MINIMA` point, and the two are different minima. Saddle (−0.82200, 0.62431) connects minima (−0.558224, 1.441726) and (−0.050011, 0.466694). Saddle (0.21249, 0.29299) connects (−0.050011, 0.466694) and (0.623499, 0.028038).
   - **The record.** The test prints each run's `n_grad_calls`, `n_hess_calls` and endpoint minima (`-s` shows them) for the proof.
9. US-009 (AC5, TJ Q2): the start is A = (−0.80, 0, 0), B = (0, 0, 0), C = 1.10·(−cos 150°, sin 150°, 0) Å, with `Objective(LEPSCalculator(), leps_state(start))`.
   - **The search.** `GeodesicPRFOOptimizer(GeodesicInternals(["H","H","H"]), fmax=FMAX_PHYSICAL, max_steps=100).optimize(...)` converges. r_AB and r_BC are each within 5e-3 Å of 0.915613, the A–B–C angle is > 178°, and every entry of `diagnostics["min_singular_value"]` is ≥ 1e-3.
   - **The verification.** `IRCVerifier(lambda: GeodesicMinimizer(GeodesicInternals(["H","H","H"]), fmax=FMAX_PHYSICAL), mode="frequencies")` uses the default RDKit H masses and gives `irc_verified=True`.
     - Exactly one frequency is < −50 cm⁻¹, and `imaginary_freq_cm1` is in [−1700, −1450] (the prototype measured −1583).
     - The endpoints are H₂ + H on opposite sides. One endpoint has r_AB = 0.742 ± 5e-3 Å and r_BC > 1.5 Å; the other has r_BC = 0.742 ± 5e-3 Å and r_AB > 1.5 Å.
   - **The record.** The test prints the step count, `n_grad_calls`, `n_hess_calls`, `diagnostics["n_rejected"]`, the final r_AB, r_BC and angle, the minimum of `min_singular_value`, and the frequency (`-s`). The R5 prototype measured 7 steps, 7 gradient and 2 Hessian calls, 1 rejection, r = 0.9163/0.9166 Å at 179.73°, min σ 0.354 and −1596.8 cm⁻¹; these are a record, not assertions.
10. US-010 (the minimiser's rejected step, replan R4; changes `src/eta_tsopt/opt/minimize.py` only as written here):
    - **The constants.** Add `TRUST_RADIUS_MIN = 1e-10` (Å). Extend `STOP_REASONS` to `("converged", "max_steps", "max_hessian_refreshes", "min_trust_radius", "calculator_error", "coordinate_error")`, in that order. Change no other constant.
    - **The trust update** (replaces slice 06 US-005 step 7). Let L = ‖Δx_lin‖₂ of the step just taken, after the trust scaling. If ΔE > 0 (the step is rejected), R ← min(R, L)/2, whatever ρ is. Otherwise, if ρ < 0.25, R ← R/2; else if ρ > 0.75 and L ≥ 0.99·R, R ← min(2R, 0.15). ρ is computed as slice 06 US-005 step 6 says.
    - **The floor** (added to slice 06 US-005 step 8). After a rejection is counted, if R < `TRUST_RADIUS_MIN`, stop with `stop_reason="min_trust_radius"` and `converged=False`. The result carries the current x, E and gradient, which are the last accepted point. This is not an error stop, so there is no `diagnostics["error"]`.
    - **Why both rules.** Since the next step is computed from the same x, g and H, its direction is the same. Because R is now below L, it is scaled to a different length, so no two consecutive evaluations are at the same point. The floor stops the halving before the step falls below the floating-point resolution of x, where x + Δx = x would repeat the point anyway.
    - **Unchanged.** Every other slice 06 rule, the `diagnostics` keys, and `minimize`'s signature. `min_trust_radius` is a minimiser stop; `GeodesicPRFOOptimizer` never uses it.
11. US-011 (the index guard, replan R5; in `GeodesicPRFOOptimizer` only):
    - **The trigger.** At step 3 of an iteration k ≥ 1 that is not a redo, let n_prev be the count of the point the last step was taken from: its n_neg as finally used at that point, after any refresh or guard redo there. If n_prev = 1 and the new n_neg ≠ 1, the step is rejected. Step 2 comes first, so a point that meets `fmax` stops `converged` whatever its count.
    - **What stays recorded.** The rejected point's `min_singular_value` and `n_negative_eigenvalues` entries stay in their lists (one per evaluated point), and the rejected step stays in `n_steps`, because it made a gradient call. The rejection does not count toward the US-002 streak. Add 1 to `diagnostics["n_rejected"]`.
    - **The return.** x, E and g_x go back to the point the step was taken from. The step's Bofill update is discarded.
      - If `max_hessian_refreshes` refreshes are already spent, stop with `stop_reason="max_hessian_refreshes"` and `converged=False`. The result carries that point and its E.
      - Otherwise E, g_x, H_x ← `objective.at(x, hessian=True)`, counted as a refresh (US-002). Then R ← min(R, L)/2, where L is ‖Δx_lin‖₂ of the rejected step after the trust scaling, and R is the value after that step's step 9 update. R is **not** reset to 0.15, unlike a US-002 refresh. The streak resets to 0.
    - **The redo.** c_prev goes back to the value it had when that point chose its mode (none at k = 0, so the k = 0 rule applies again). Redo steps 1–3 at the point like a US-002 redo: no entries appended to `min_singular_value` or `n_negative_eigenvalues`, and no streak count; its n_neg becomes the point's n_prev. Then continue with step 5, which appends to `mode_overlap` and `followed_eigenvalue` as usual. The US-002 triggers are not checked in this redo.
    - **Why.** The step direction is unchanged when only R shrinks, so the exact Hessian is what changes the step. Returning without it failed in the R5 prototype.

## 3. Implementation Plan (Task List)

- [x] `opt/prfo.py`: `bofill_update`, and `GeodesicPRFOOptimizer` (US-001 to US-005), reusing slice 06's `reduced_basis`, constants and `diagnostics` helper.
- [x] `opt/irc.py`: `CM1_PER_SQRT_EH_ANG2_AMU`, `rigid_mode_basis`, `kabsch_rmsd`, `IRCReport`, and `IRCVerifier` with `verify` and `attach`.
- [x] `opt/__init__.py`: export `GeodesicPRFOOptimizer`, `IRCVerifier`, `IRCReport`.
- [x] `opt/minimize.py`: US-010 (`TRUST_RADIUS_MIN`, the extended `STOP_REASONS`, the rejected-step trust update and the floor). Build it first: `IRCVerifier` relaxes with this minimiser.
- [x] `opt/prfo.py`: US-011, the index guard (replan R5), on top of the US-001 code already in the tree.
- [x] Write the tests in the Proof contract, then run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to. P-RFO and the IRC check are built from this spec, the mission and the cited literature.
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`. Read it only via `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`. **DO NOT** import `eta_rxncat` or `ase`.
- **DO NOT** store or update a Hessian in internal space. **DO NOT** let R exceed 0.15 Å.
- **DO NOT** report `converged=True` unless max |g_conv| ≤ `fmax` at the returned x, or `irc_verified=True` without every US-006 check.
- **DO NOT** loosen AC3 or AC5 (the thresholds, the start set, the step and call caps, the frequency rule). A failure goes to the lead for a Replan.
- **DO NOT** build an eta `TransitionStateOptimizer` adapter (`find_saddle`, `TSSearchResult`), a full IRC integrator, or Hessians at IRC endpoints (mission §3.2).
- **DO NOT** change `minimize.py` beyond US-010. **DO NOT** change `objective.py`, any calculator or `coords/` module. A problem found there goes to the lead.
- **DO NOT** change slice 06's tests beyond the `STOP_REASONS` tuple in `test_constants` (US-010).
- **DO NOT** mutate the caller's `x0`, `x_ts`, `Molecule` or `TSResult`.

## Proof contract

- [ ] `tests/unit/test_prfo.py`:
  - `bofill_update` meets the secant condition (H_new·d = y to 1e-10), stays exactly symmetric on a seeded case (`default_rng(20261205)`), and returns H unchanged when ‖ξ‖·‖d‖ < 1e-12;
  - **the saddle.** On a test-local 1-atom quadratic V = ½(−x² + 2y² + 3z²) (Eh, Å) with `CartesianCoordinates(1, False)` and `fmax=1e-8`, from (0.1, 0.1, 0.1) the run converges to the origin within 1e-6 in ≤ 10 steps;
  - **mode following.** On V = ½(−2x² − y² + 3z²) from (0.05, 0.05, 0.05), `diagnostics["followed_eigenvalue"][0]` is −2 without `initial_mode`, and −1 with `initial_mode=(0, 1, 0)`;
  - **refreshes.** On the convex V = ½(x² + 2y² + 3z²) from (0.1, 0.1, 0.1):
    - with `max_hessian_refreshes=0`, the run stops with `max_hessian_refreshes` after `n_steps == 2`, `n_hess_calls == 1`;
    - with the default 3, it stops with `max_hessian_refreshes`, `n_hessian_refreshes == 3` and `n_hess_calls == 4`;
  - **the index guard (US-011).** A test-local 1-atom calculator returns V = 0.01·exp(−x²/(2·0.05²)) + ½(y² + z²) (Eh, Å) with its exact gradient and Hessian, and records each evaluated x and whether a Hessian was asked for. Its saddle is the origin, and its negative curvature lies only in |x| < 0.05 Å. With `CartesianCoordinates(1, False)` and `fmax=1e-8`, from (0.049, 0, 0):
    - with the defaults, `diagnostics["n_rejected"] == 1`, `n_hess_calls == 2`, `diagnostics["n_negative_eigenvalues"][:3] == [1, 1, 0]`, the 4th evaluation is a Hessian call at the 2nd evaluated x, and the run converges to the origin within 1e-6. The prototype measured 9 steps and x = −0.101 Å at the 2nd point;
    - with `max_hessian_refreshes=0`, it stops with `max_hessian_refreshes` after `n_steps == 2`, `n_rejected == 1` and `n_hess_calls == 1`, and the returned x equals the 2nd evaluated x;
  - **failure semantics.**
    - `calculator_error` from a fake calculator raising on its 3rd call;
    - `coordinate_error` from a coordinate system whose `build` raises `CoordinateRankError`;
    - a `TypeError` propagates;
    - `max_steps=1` gives `max_steps`;
    - argument validation (`trust_radius`, `initial_mode`);
  - US-004 (every key present on a converged run and on each failure stop);
  - the counter deltas on a reused `Objective`.
- [ ] `tests/unit/test_irc.py`:
  - `CM1_PER_SQRT_EH_ANG2_AMU` = 2720.23 ± 0.01;
  - `rigid_mode_basis` gives k = 3 / 5 / 6 / 0 for an H atom / CO₂ / water / `"none"`, orthonormal to 1e-12;
  - `kabsch_rmsd` of a rotated and translated copy is < 1e-12, and of a mirror image is > 0.1;
  - RDKit H mass = 1.007825 ± 1e-6 and `masses_source`, plus an explicit-masses run, and a wrong-length `masses` raises `ValueError`;
  - **mode check on a test-local calculator.** With two negative modes, `mode_check` is False, the relaxations are skipped and `irc_verified` is False; with one negative mode, it passes the mode check;
  - a calculator error at the Hessian gives a report with `error` set, not an exception;
  - `attach` sets `irc_verified`, `imaginary_freq_cm1`, `masses_source` and `irc`, and leaves the input unchanged.
- [ ] `tests/unit/test_ac3_muller_brown.py`: US-008 (AC3), all 8 starts.
- [ ] `tests/unit/test_minimize.py`: `test_constants` asserts the US-010 `STOP_REASONS` tuple and `TRUST_RADIUS_MIN == 1e-10`. Nothing else in the file changes, and every other test in it still passes.
- [ ] `tests/unit/test_minimize_stall.py` (US-010). A test-local calculator wraps `MullerBrownCalculator`, adds 1e-6·sin(1e6·x + 7.3e5·y + 0.5) to the energy (deterministic in x; the forces are MB's), and records each evaluated x as bytes. On `CartesianCoordinates(1, project_rigid=False)` with `fmax=FMAX_SURFACE`:
  - **No repeats.** From each of the six US-009 starts (each `MB_MINIMA` point offset by (+0.10, +0.10, 0) and by (−0.10, −0.05, 0)), no x is evaluated twice in a run.
  - **The floor.** From (−0.458224, 1.541726, 0), the first minimum offset by (+0.10, +0.10, 0), the run stops with `stop_reason="min_trust_radius"`, `converged=False`, `trust_radius_final < 1e-10`, `n_steps < 200` and no `error` key. Its x is within 1e-3 of (−0.558224, 1.441726, 0). The prototype measured 36 steps and 9.5e-6.
  - **A rejected step shrinks R below its length.** A test-local 1-atom calculator returns V = ½(x² + y² + z²) (Eh, Å) with its exact gradient and Hessian, except that on its 2nd call (the first trial step) it adds 1 Eh to the energy. With `initial_hessian="exact"`, `trust_radius=0.15` and `fmax=1e-8`, from (0.05, 0, 0): the first trial step is about 0.05 Å, shorter than R/2, so the audited rule (R ← 0.075) would repeat it exactly. With US-010, the 3rd evaluated x differs from the 2nd, `n_rejected == 1`, and the run converges to the origin within 1e-6.
- [ ] `tests/unit/test_ac5_leps.py`: US-009 (AC5).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md`:
  - §5.5: P-RFO;
  - §5.6: caps, failure semantics, `diagnostics`;
  - §5.7: the IRC rule;
  - §5.3: the AC5 conditioning record;
  - §5.2.1 and §5.2.3: the reference points;
  - §8: AC3 and AC5;
  - §2.3: F4, F13, F17, F25;
  - §7: the AC5 risk.
- Lore: ADR-0004 (the AC3 start set), ADR-0006 (units and the trust radius), ADR-0007 (Hessian in Cartesian space), ADR-0008 (failure semantics), ADR-0009 (the IRC verdict), ADR-0011 (LEPS pinned), ADR-0015 (R4: the minimiser's rejected-step rule and the `min_trust_radius` stop; PROPOSED), ADR-0016 (R5: the P-RFO index guard; PROPOSED).
- Slice 03 provides `Objective`, `MullerBrownCalculator`, `MB_SADDLES`, `MB_MINIMA`, `muller_brown_state`, `LEPSCalculator` and `leps_state`. Slice 05 provides `CartesianCoordinates` and `GeodesicInternals`. Slice 06 provides `GeodesicMinimizer`, `MinimizeResult`, `reduced_basis`, `FMAX_PHYSICAL` and `FMAX_SURFACE`.
- eta @ `3b6d17b`: `src/eta_rxncat/thermo/masses.py` (the mass lookup).
- Literature:
  - Baker, J. Comput. Chem. 1986, 7, 385 (P-RFO);
  - Bofill, J. Comput. Chem. 1994, 15, 1 (the Bofill update);
  - Kabsch, Acta Cryst. 1976, A32, 922;
  - CODATA 2018.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.3 (03-calculator-protocol)
- OPR.0.1.0.5 (05-coordinates)
- OPR.0.1.0.6 (06-minimizer)
- OPR.0.1.0.8 (08-geodesic-limits; replan R3: the coordinates this slice runs on)
- Replan R4 (mission §2.4): US-010 amends slice 06's `minimize.py`; slice 06's SPEC stays as audited.
