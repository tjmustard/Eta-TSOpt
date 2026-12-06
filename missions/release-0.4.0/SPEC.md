---
id: OPR.0.4.0
mission: release-0.4.0
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope mission create)"
created: "2026-12-06"
intent: "Add the two blind literature baselines: GeodesicLanczosRFO (B0, a Hessian-free Lanczos lowest-mode P-RFO in the reduced delocalized internals) and IDPPInterpolator + ClimbingImageNEB (B1, an IDPP-seeded climbing-image NEB that hands its climbing image to GeodesicPRFOOptimizer and IRCVerifier), with three analytic acceptance tests."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: [ADR-0004, ADR-0006, ADR-0007, ADR-0008, ADR-0009, ADR-0011, ADR-0013, ADR-0016, ADR-0028, ADR-0029, ADR-0030, ADR-0031, ADR-0032, ADR-0033, ADR-0034, ADR-0035]
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.4.0, Blind Full-Space Geodesic Lanczos-RFO & IDPP CI-NEB Baselines

## Intent

Add the two blind literature baselines. **B0**, `GeodesicLanczosRFO`, is a Hessian-free Lanczos lowest-mode P-RFO in the reduced delocalized internals. **B1** is `IDPPInterpolator` + `ClimbingImageNEB` + `find_ts_b1`: an IDPP-seeded climbing-image NEB that hands its climbing image to the unchanged `GeodesicPRFOOptimizer` and `IRCVerifier`. Three analytic acceptance tests (Müller-Brown, a Diels-Alder geometry fixture, LEPS) are the release evidence.

> **How to read this mission.**
> - **Author.** Written by `spec-resolve@ts-hacf` (stage row `qitem-20261206194806-8c251565`,
>   model `claude-opus-5-5`) from the architect's draft and the red team's 21 findings.
> - **§5 is the design annex.** Every slice is compiled from it. A builder who finds a slice silent
>   on a point reads §5.
> - **Findings.** Each one's decision is in §2.3, keyed `F1`–`F21`.
> - **TJ's questions.** Q1, Q2 and Q3 are answered (Q1 A, Q2 A, Q3 C) and applied by replans R1 and R2 (§2.4). Q4 is OPEN and gates nothing.
>   §2.2 names the one slice each other answer would replan.
> - **Prototype.** Resolve's throwaway prototypes are in `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/`
>   (`EVIDENCE.md`), summarised in §5.12. The drafts are preserved beside it.
> - **The release gate.** It is in §5.11, verbatim. The lead runs it at release.

## 1. Introduction & Goals

**Problem.** Every TS search TS can run today needs a start someone chose. P-RFO needs a guess near
the saddle, the v0.2.0 scanner needs a coordinate to scan, and the v0.3.0 probe needs the active
atoms. A reaction with no template match and no active-coordinate list has nothing to start from.
`docs/handoff/v0.4.0.md` ("the handoff") §1:

> "These serve both as fair head-to-head competitors in the `v0.9.3` benchmark and as the
> **Tier 3 fallback** when a user provides a completely unknown reaction with no template match and
> no active-coordinate list."

**Solution.** Two published methods, built clean-room on TS's own coordinate and optimizer core,
in pure NumPy/SciPy:
- **B0, `GeodesicLanczosRFO`** (`src/eta_tsopt/opt/lanczos.py`). Single-ended.
  - At each macro-step it estimates the lowest Hessian eigenpair by Lanczos on finite-difference
    Hessian-vector products. It never forms or requests a Hessian.
  - It steps uphill along that mode with the partitioned RFO step, until the gradient is below
    `fmax`.
- **B1** (`src/eta_tsopt/opt/neb_idpp.py`). Double-ended.
  - From atom-mapped reactant and product, it seeds a path by IDPP and relaxes it as a
    climbing-image NEB.
  - It hands the climbing image to the existing `GeodesicPRFOOptimizer` and `IRCVerifier`.

**Audience.**
- Eta-RxnCat imports TS.
- The v0.9.3 benchmark runs B0 and B1 as baselines.
- The v0.6.0 router will call B0 as Tier 3. v0.4.0 does not wire it.

**Goals.** The handoff's three acceptance criteria (§8), on analytic surfaces and a geometry-only
fixture, with no Hessian request anywhere in B0.

## 2. Confidence Mandate

**Score: 9/10.** Every red-team finding has a decision (§2.3). The numbers the slices pin were
prototyped (§5.12):
- **AC3** passes from collinear minima with no P-RFO change, at 8 settings of K and spring.
- **AC2's fixture** (corrected by replan R1, §2.4): with all four CH2 pairs reversed, linear 0.441 Å
  and IDPP 1.722 Å, holding at 31/31 seeds. The first figures (0.444 / 1.768) came from a prototype
  with an inverted Kabsch.
- **B0 itself** on Müller-Brown: 90.75 % of 400 starts reach a saddle; the pinned AC1 sample gives
  35/40. On a 21- and a 39-dimensional bath it converges with partial Krylov spaces.

**What holds it below 10.**
- Q4 is OPEN with TJ and gates nothing. Q1–Q3 are answered and applied (§2.2, §2.4).
- The prototypes are not the shipped code.

Questions needed to reach 10: none open that gates a slice (Q4 gates nothing). Q1–Q3 are answered (§2.2).

### 2.1 The person's decisions (binding for this mission; quoted)

| # | Decision (verbatim) | Row | Compiled here as |
|---|---|---|---|
| Go | **"Go: build v0.4.0 (Rec)"** (12-06 ~19:20Z). The question it answered: TS plans, red-teams and builds v0.4.0 while TJ is away. The release-gate run and his verdict come on a page on 12-12, with **no push before his verdict**. | advisor `qitem-20261206192958-c0f83141d8da9bc0` (`~/.hacf/ts-hacf/inputs/v0.4.0/tj-go.md`) | this mission; scope = the handoff |

The standing rules in that row also bind:
- the clean room;
- science questions go to TJ and are not delegated;
- README changes beyond the status/Built lines go to TJ on a page first;
- host jobs go through the shared queue.

**Told, not asked** (`update-for-tj`, no answer needed): row `qitem-20261206200241-0be24cecdc43284e`. It covers:
- F3: what B0's `converged` proves;
- F4: AC3 needs no P-RFO change;
- F5: IDPP follows the handoff's per-image L-BFGS, not the paper's band;
- the B0 rates that bear on Q1;
- the seed-dependence that bears on Q2. **Withdrawn by R1:** that claim, and F5's "band fragile", came from the inverted-Kabsch prototype; corrected in `qitem-20261206202845-49170f33a3a65a57`.

### 2.2 TJ's open questions (compiled on the recommendation; none blocks the row)

Each row is relayed by `advisor-lead@kernel`. "Replans" names the only slice a non-recommended
answer reopens. The other slices stand under every answer.

| Q | Decision | Row | Compiled as | A non-Rec answer replans |
|---|---|---|---|---|
| Q1 | The AC1 Müller-Brown reading | `qitem-20261206193730-db451963f2980667` | **ANSWERED: "A: ≥75% any saddle (Rec)"** (TJ, 12-06 ~19:40Z; relay `qitem-20261206202521-1c55cc39`). It matches the compile: 20 seeded starts per saddle in a disk of **radius 0.4 (Müller-Brown is unitless: 0.4, not 0.4 Å, per the advisor's note)**. **Pass:** zero Hessian calls; no `converged=True` run away from both tabulated saddles; ≥ 75 % of the 40 runs reach a saddle; both saddles reached. The own-saddle rate is printed. | Settled. R2 (§2.4) changed only the radius wording in slice 05. A measured rate below 75 % goes back to TJ (F11). |
| Q2 | The AC2 Diels-Alder fixture | `qitem-20261206193732-cc66615dd9ac518a` | **ANSWERED: "A: swapped-H case (Rec)"** (TJ, 12-06 ~19:40Z; relay `qitem-20261206202523-a8e14e45`, with the advisor's caveat "AC2 proves no collision only"). <br>**Replan R1 (§2.4):** the figures he saw came from an inverted-Kabsch prototype. The swapped map is now all four CH2 pairs reversed, which is his question's wording, because C3 alone overlaps only at some seeds. Linear 0.441 Å, IDPP 1.722 Å. <br>The correction was sent as `update-for-tj` `qitem-20261206202845-49170f33a3a65a57`. | **B or C: slice 02 only.** Corrected fact for B: the nearest-H map's linear minimum is 1.151 Å (not 1.296), seed-independent. |
| Q3 | Where B0's HVP displaces | `qitem-20261206193733-a8c9515fea2648e0` | **ANSWERED: "C: B, fall back to A"** (TJ, 12-06 ~19:40Z; relay `qitem-20261206202525-1b5b575f`). Not the Rec; the red team advised against it (F14); his call stands. <br>**Replan R2 (§2.4, §5.3):** each product displaces in the weighted internals (ε = 1e-4), taking B⁺ at each displaced point. If either back-transformation fails, that product alone uses the Cartesian path (A). There is no ε/2 retry. Both paths are logged per product (`hvp_paths`, `n_hvp_fallbacks`), and both are tested, including a forced failure. They agree within 1e-5 relative (measured ≤ 1.8e-6, P5). | Settled. Slice 04 only, as compiled. |
| Q5 | B1's IDPP seed: paper's band or per-image (raised by R1) | `qitem-20261206203110-a1a94848929e1364` | **ANSWERED: "A: band + fallback (Rec)"** (TJ, 12-06 ~20:33Z; lead row `qitem-20261206203151-83051920`). <br>**Replan R3 (§2.4):** new slice 06 adds the band IDPP and `idpp_seed` (band by default, per-image on non-convergence, path logged). Slice 03's `find_ts_b1` uses it. The band's non-convergence rate is measured by a test (1/2 on the committed DA pair; prototype 8/36 over the P2r maps) and reported on the 12-12 page. | Settled. |
| Q4 | k_spring 0.1 Ha/Å² or eV/Å² | `qitem-20261206194431-eb007997566b0cdc` | **A (Rec):** `K_SPRING = 0.1` Eh/Å², a constructor argument. | **B: slice 03's default only** (one constant), plus an AC3 re-run. AC3 passes with either value (§5.12 P1: 2.51e-3 vs 2.66e-3 Å). C ships A. **Gates nothing.** |

**No new question for TJ.** F4 (AC3 vs the P-RFO's collinear weakness) is not his:
- the handoff's AC3 holds as written, from collinear minima, with no bent start and no P-RFO change
  (§5.12 P1);
- the weakness is pre-existing and outside this scope.

The update row tells him. The lead gets a note for v0.6.0.

### 2.3 Red-team findings: decision per finding

All 21 are decided: 20 **resolved** and 1 **out of scope** (F14's real-calculator tuning). None
is accepted as a standing risk. Part B (per-section analysis) is folded in where it raised a point.

| F | Sev | Decision | Where |
|---|---|---|---|
| F1 | high | **Resolved.** <br>• A mechanics test runs B0 on a test-local Müller-Brown + coupled harmonic bath, n = 21 (≥ 3·`MAX_LANCZOS`), with a calculator that raises on `hessian=True`. <br>• It asserts: <br>  – convergence; <br>  – (x, y) within 1e-3 of an MB saddle; <br>  – `n_hess_calls == 0`; <br>  – some macro-step's `lanczos_iterations < rank` (a partial Krylov space); <br>  – `n_grad_calls ≤ (2·MAX_LANCZOS + 1)·n_steps + 2·rank`. <br>• US-001 adds partial-Krylov cases. <br>• Prototype P3: converged in 21–53 steps, 3.3 calls per step. | US-003, slice 04 |
| F2 | high | **Resolved: projected replacement, re-derived each macro-step.** <br>• **Where the model lives.** It lives in Cartesian, H_x, and is updated only by Bofill on accepted steps. <br>• **The step model.** Each macro-step takes H_r = U_rᵀ hessian_to_internal(x, H_x, g) U_r, symmetrised, then H_r′ = P H_r P + λ_min v vᵀ with P = I − v vᵀ. <br>• **Never written back.** H_r′ never goes back to Cartesian, so no rigid block is ever defined. <br>• **Test.** v is an eigenvector of H_r′ with eigenvalue λ_min to 1e-10. | §5.3, US-003, slice 04 |
| F3 | high | **Resolved: (a) and (b).** <br>• **`converged=True`** means `gmax ≤ fmax` and the lowest Ritz value θ₁ < 0. A Ritz value bounds its eigenvalue from above, so this proves **at least one** negative mode, not exactly one. <br>• **Proven index ≥ 2.** At such a point a second Ritz value θ₂ < 0 proves λ₂ < 0 (Cauchy interlacing), and B0 stops `converged=False`, `higher_order_saddle`. θ₂ is reported. <br>• **The docstring** says the index is verified only by `IRCVerifier`. <br>• **Tests:** <br>  – index-2 at the origin of −x² − 2y² + 5z² gives `higher_order_saddle`; <br>  – a bowl gives `not_a_saddle`; <br>  – the degenerate −x² − y² + 5z² gives `converged` (Krylov sees one copy of a repeated eigenvalue), which pins the documented limit. <br>• **The wording.** No "never lies" or index claim is left in this spec. Q1's pass criterion ("never claims convergence at a non-saddle") stays true as AC1 asserts it on MB: 0 of 400 prototype runs converged elsewhere. TJ is told the general meaning (§2.1). | §5.4, US-004, slice 04 |
| F4 | high | **Resolved: AC3 can pass as drafted; no P-RFO change (§5.12 P1).** <br>• **Measured.** From the collinear minima the band converges and the climbing image lands 1.5e-3 to 7e-3 Å from the saddle, at K ∈ {4, 5, 8, 9, 10, 15} and both springs. That is inside the P-RFO's collinear basin (±0.05 Å). P-RFO converges to ≤ 3e-4 Å and IRC verifies. <br>• **(a)** AC3 also asserts `neb.converged`, the climbing image within 0.02 Å of the saddle, and `irc_verified`. A pass is not luck. <br>• **(b)** `find_ts_b1`'s `converged` is the P-RFO's flag (the package-wide meaning). The docstring says a B1 TS is verified only when `converged and irc_verified`. IRC runs only after a converged P-RFO. <br>• **(c)** The P-RFO's collinear weakness is pre-existing and out of scope. It is in §7 R6 and goes to the lead as a note for v0.6.0. <br>• **Not TJ's:** the handoff's AC3 holds unchanged, with no bent start. | §5.6, §5.8, US-009, slice 03 |
| F5 | high | **Resolved: (b), independent images, the handoff's per-image L-BFGS** (built and audited in slice 01). <br>• **R1 correction (§2.4, §5.12 P2r):** the first compile's "band failed in 8/18" and its continuity figures came from an inverted-Kabsch prototype. Re-measured: the paper's band converges on the nearest map at 3/3 seeds (ratio ≈ 1.5), and in 14/18 cases overall. All 4 failures are on swapped maps. <br>• **Independent images** clear every collision (≥ 1.72 Å, 31/31 seeds), but flip a CH2 hydrogen between two neighbouring images (ratio 7.4 nearest, 8.6 swapped). <br>• **AC2** asserts collision-free only, with ratio regression guards of 8.5 and 10.5, and no smoothness claim. <br>• Whether to move IDPP to the band is raised to the lead (R1). It would be a new slice; slice 01 is audited. | §5.5, US-006, US-007, slices 01, 02 |
| F6 | high | **Resolved: the ADR-0024 pattern.** <br>• Each image evaluation is a module-level task that builds its own `Objective` in the worker and returns `(energy, gradient, n_grad_calls)`. <br>• The band sums the returned counts. <br>• US-008 asserts equal `n_grad_calls` for serial, thread and process. | §5.6, slice 03 |
| F7 | medium | **Resolved: extend ADR-0008 explicitly, per method** (ADR-0030, PROPOSED; §5.13 T3). <br>• `LANCZOS_STOP_REASONS` and `NEB_STOP_REASONS` are exported constants, and every result is tested against them. <br>• B1's `TSResult` stop reason stays in ADR-0008's set: the P-RFO's reason, or `calculator_error` from the band. The band's own reason goes in `diagnostics["neb"]["stop_reason"]`. <br>• `minimize.STOP_REASONS` is unchanged. <br>• The draft's "None is contradicted" is corrected in §5.10. | §5.4, §5.6, §5.10 |
| F8 | medium | **Resolved.** <br>• One pool per `optimize()` call, `spawn` context, closed in `finally`. <br>• The process smoke test runs `max_iter=3`. <br>• **Budget:** the v0.4.0 tests add ≤ 30 s to `uv run pytest tests/unit` on this host. Each slice reports its tests' time. | §5.6, slice 03 |
| F9 | medium | **Resolved.** <br>• **First start:** a seeded random vector, `np.random.default_rng(seed)` (constructor `seed=0`), in the reduced space. It is deterministic and non-orthogonal to every mode almost surely. Later starts are the previous v_min carried through Cartesian. <br>• **At the cap:** the Ritz pair is used for the step, but it gives no verdict (`not_a_saddle`, rejection). <br>• **Breakdown** (β ≤ 1e-12·max(1, ‖T‖)): the Krylov space is invariant and the Ritz pair is exact (converged). <br>• **At a point meeting `fmax`:** Lanczos runs to convergence or the full dimension. <br>• **Degenerate λ_min:** v_min is arbitrary in the eigenspace; a `mode_overlap` jump is expected and documented. <br>• US-001 adds breakdown, degenerate and partial-Krylov cases. | §5.3, US-001, slice 04 |
| F10 | medium | **Resolved.** <br>• **A rejection** restores the origin's x, E, g, H_x (before the Bofill update) and v_min. <br>• It counts as a step (`n_steps`, `max_steps`) and in `n_rejected`. <br>• The radius becomes min(R, length)/2. <br>• After 8 consecutive rejections B0 stops `index_lost`. <br>• A rejection needs a converged estimate θ₁ ≥ 0 at the trial point, after θ₁ < 0 at the origin (an upper bound, so proof of a negative mode). | §5.4, slice 04 |
| F11 | medium | **Resolved.** <br>• **Measured on B0 itself** (§5.12 P3, P4): 90.75 % of 400 starts reach a saddle, and the pinned 40-run sample gives 35/40. <br>• **Durable.** Slice 05 adds a calibration test: 200 starts per saddle (rng 1), rates printed, ≥ 75 % asserted. <br>• **No goal-post move.** If the built B0 measures below TJ's threshold, that goes back to TJ, never to a seed change. The seeds are fixed in this spec. | §8 AC1, slice 05 |
| F12 | medium | **Resolved.** The full `find_ts_b1` signature and its defaults, the `converged` semantics, and `diagnostics["neb"]` as scalars and lists only (exact keys, §5.6). | §5.6, slice 03 |
| F13 | medium | **Resolved.** <br>• **Weight:** w = d⁻⁴ on the **current** distance, differentiated (Smidstrup's form). The analytic gradient is checked against central differences. <br>• **Near-coincident atoms:** a linear image with a pair < 1e-3 Å is perturbed by 1e-2 Å along a seeded direction before L-BFGS, and recorded in `perturbed_images`. <br>• **Identical endpoints** (aligned RMSD < 1e-8 Å) raise `ValueError`. <br>• **NEB tangent of zero length:** the central difference R_{i+1} − R_{i−1}, else the previous tangent. <br>• **Alignment:** a new public `kabsch_align` returns rotated coordinates. | §5.5, US-006, slice 01 |
| F14 | medium | **Resolved for v0.4.0 (parameters exposed); real-calculator tuning out of scope.** <br>• `hvp_epsilon` (1e-4, weighted internal), `hvp_epsilon_cartesian` (1e-4 Å, fallback) and `lanczos_tol_abs` (1e-4) are constructor arguments (R2). `lanczos_residual` is reported per step. <br>• The xtb noise floor (σ/ε ≈ 1e-2) is a documented known limit in §7 R4. <br>• Tuning on noisy calculators is the v0.9.3 benchmark's, because v0.4.0 runs analytic surfaces only. | §5.3, §7 R4 |
| F15 | low | **Resolved: the handoff's per-image 2-norm.** <br>• Climbing starts when max over interior images of ‖F⊥,i‖₂ < 0.15 eV/Å. <br>• The band's final test is the climbing image's largest component (the package's `fmax` convention). <br>• Prototype with the 2-norm: CI 2.4e-3 to 2.7e-3 Å from the saddle. | §5.6 |
| F16 | low | **Resolved.** §5 states each unit. <br>• The HVP step is 1e-4 in **weighted internal units**, the handoff's ε (TJ's Q3-C, R2). The per-product fallback is 1e-4 **Å Cartesian**. <br>• The Lanczos residual is in Eh per (weighted internal unit)². <br>• IDPP `gtol` is in Å⁻³. | §5.3, §5.5 |
| F17 | low | **Resolved.** The curvature term comes from the public `coords.hessian_to_internal(x, zeros, g)`, computed once per macro-step. Nothing in `lanczos.py` calls a private coordinate method. | §5.3 |
| F18 | low | **Resolved.** <br>• `generate.py` pins the recipe (§5.7): RDKit ETKDG seed 20261206, MMFF, and the placement. <br>• Each XYZ comment line records the RDKit version, the seed, the map and the swapped CH2s (C0,C3,C4,C5; R1). <br>• `bonds.json` holds both bond graphs, and a test re-derives them from the XYZ with RDKit. | §5.7, slice 02 |
| F19 | low | **Resolved.** `np.array_equal` on `path` and `energies_eh` for serial vs thread (US-008), and vs process in the smoke test. | slice 03 |
| F20 | low | **Resolved.** The prototypes live in `proto/`, and the AC2 figures are reproduced there (P2). Slice 02's builder regenerates the fixture and reports the figures. | §5.12, slice 02 |
| F21 | low | **Resolved.** Each constraint is in §6 and tested where observable: <br>• B0 tests use a calculator that **raises** on `hessian=True`; <br>• no primitive rebuild between a macro-step's build and its HVPs, which is live under Q3-C (R2). It is tested by a `build`-counting wrapper (slice 04, 9(a6)); <br>• NEB endpoints bit-identical; <br>• tests write only under `tmp_path`; <br>• no host markers in the new tests. | §6, slices 03, 04 |

### 2.4 Replans

| R | Slice | Trigger | Change | Evidence | Commit trailer |
|---|---|---|---|---|---|
| R1 | 02-ac2-diels-alder (OPR.0.4.0.2) | The builder's stop (`qitem-20261206202128-d083f009`): the figures did not reproduce (swapped C3 linear 1.446 Å; nearest ratio 7.40). Cause: resolve's P2 prototype `kabsch()` applied V D Uᵀ, the inverse rotation for row vectors. A second difference: it interpolated towards that misaligned product, not `kabsch_align` on all atoms. | <br>• **Fixture:** the swapped map is all four CH2 pairs reversed (TJ's "A", in his question's words). The C3-only swap overlaps only at some seeds (bimodal), so it is not principled. <br>• **AC2:** asserts collision-free only, and states the advisor's caveat in the test docstrings. The ratio bound ≤ 6 is replaced by regression guards at 1.1 × the 31-seed maximum, rounded up to 0.5 (nearest 8.5, swapped 10.5). <br>• **§5.7, §5.12, §7 R2/R8, §8 AC2** updated; §5.5 (slice 01, audited) left as is. <br>• **For the lead (not this slice):** §5.5's and ADR-0031's "band measured fragile" is withdrawn (P2r). The band converges on the nearest map (ratio ≈ 1.5), while the shipped independent images jump (ratio 7.4). Changing IDPP would be a new slice. <br>• **Other evidence:** P1 (AC3), P3 and P4 (B0/AC1) never used the faulty Kabsch and are unaffected. | `proto/EVIDENCE.md` P2r; `p2r_sweep.py`, `p2r_reversed_sweep.out`, `p2r_diagnose.out`, `p2r_band.out` | `HACF-Replan-Of: OPR.0.4.0.2` |
| R2 | 04-b0-lanczos (OPR.0.4.0.4); 05-ac1-mb (OPR.0.4.0.5), wording only | TJ's answers (12-06 ~19:40Z). Q3 = **"C: B, fall back to A"** (relay `qitem-20261206202525-1b5b575f`), not the Rec. Q1 = **"A: ≥75% any saddle (Rec)"** (relay `qitem-20261206202521-1c55cc39`), with the advisor's note to write the radius as 0.4, not 0.4 Å. Lead row `qitem-20261206202701-37c1e7e0`. | **Slice 04: the HVP.** <br>• Internal first, at ε = 1e-4 weighted, taking B⁺ at each displaced point. Both back-transforms run before any gradient. <br>• A per-product Cartesian fallback (the old A), with no ε/2 retry. <br>• `hvp_paths` and `n_hvp_fallbacks`; the constant `HVP_EPSILON_CARTESIAN` and the argument `hvp_epsilon_cartesian`. <br>• F21's no-rebuild rule specified and tested. <br>• US-002 tests both paths, their agreement within 1e-5 relative, and a forced failure (one side, both sides, in a run). <br>**Slice 05:** the radius is written as 0.4 (unitless). <br>**Unchanged:** the Lanczos, the model, the loop and the verdicts. <br>**Annex:** §2.2, §2.3 (F14, F16, F21), §5.1, §5.3, §5.4, §5.12 P5, §5.13 T1/T8, §7 R1/R3, §8 AC1 and US-002. ADR-0028 amended (PROPOSED). | `proto/p5_hvp_internal.py`, `.out`; `EVIDENCE.md` P5 | `HACF-Replan-Of: OPR.0.4.0.4` |
| R3 | new 06-idpp-band (OPR.0.4.0.6); 03-ci-neb-b1 (OPR.0.4.0.3) | TJ's Q5, **"A: band + fallback (Rec)"** (12-06 ~20:33Z; question `qitem-20261206203110-a1a94848929e1364`, lead row `qitem-20261206203151-83051920`), raised by R1's band finding. | **New slice 06** (after 01 and 02): `IDPPBandInterpolator` (Smidstrup band: improved tangent, springs, FIRE), `IDPPBandPath`, `IDPPSeed` and `idpp_seed` (band by default, per-image fallback on non-convergence, `method` logged), plus a test that measures and prints the band's non-convergence rate on the committed DA pair, pinned at the measured 1/2. <br>**Slice 03:** `find_ts_b1` seeds via `idpp_seed`; `diagnostics["idpp"]` records `method` and the band's outcome; it exports 06's names; AC3 asserts `method == "band"`; it now depends on 06. <br>**Unchanged:** slices 01 and 02. <br>**AC3** re-measured: on LEPS the band equals the linear path, so P1 stands. <br>**Build order:** 06 → 03 → 04 → 05, with the `__init__` edits sequential (03, then 04). <br>**Annex:** §2.2 Q5, §1, §5.1, §5.5, §5.6, §5.11 (the band-rate test and evidence lines), §5.12 P6, §5.13 T4, §5.14, §7 R8, §8, US-011. ADR-0031 amended (PROPOSED). <br>All EVIDENCE.md figures are labelled **prototype**. | `proto/p6_band.py`, `p6b_band_rate.py`, `.out`; `EVIDENCE.md` P6 | `HACF-Replan-Of: OPR.0.4.0.3` |

## 3. Scope

### 3.1 In scope
1. `lanczos_lowest` (a public function) and `GeodesicLanczosRFO` (B0) in `src/eta_tsopt/opt/lanczos.py`.
2. In `src/eta_tsopt/opt/neb_idpp.py`:
   - `kabsch_align`;
   - `IDPPInterpolator` and `IDPPPath` (per-image);
   - `IDPPBandInterpolator`, `IDPPBandPath`, `IDPPSeed` and `idpp_seed` (the band and its fallback;
     TJ's Q5-A, R3);
   - `ClimbingImageNEB` and `NEBResult`;
   - `find_ts_b1`.
3. Exports from `eta_tsopt.opt`, including `LANCZOS_STOP_REASONS` and `NEB_STOP_REASONS`.
4. The three ACs as unit tests, plus the mechanics tests (§4).
5. The Diels-Alder fixture under `tests/data/diels_alder/`: the committed generator and the files it
   writes.
6. At release (the scribe): the README status/Built lines, the CHANGELOG and the roadmap.

### 3.2 Out of scope
- **The router.** Nothing calls B0 automatically. Neither baseline imports `probe/` or `scan/`.
- **Any change to `prfo.py`, `irc.py`, `minimize.py`, `objective.py`, `probe/`, `scan/`,
  `coords/` or `calculators/`.** B0 imports `_prfo_step`, `bofill_update`, `reduced_basis` and the
  trust constants, as the v0.3.0 probe imports `_prfo_step`. There is no public alias.
- **The P-RFO's collinear weakness** (F4 c), which is pre-existing. It is a note to the lead for v0.6.0.
- **Other methods and variants:**
  - Davidson, dimer, string or growing-string methods;
  - a variable spring, re-meshing, or a NEB in internal coordinates;
  - the IDPP band (F5: measured fragile).
- **Any Hessian inside B0,** exact or finite-difference.
- **Atom mapping.** B1 takes reactant and product in one atom order.
- **Real chemistry and benchmarking:**
  - any real-chemistry acceptance (GFN2-xTB, UMA) and any host job;
  - noise tuning (F14) and benchmark timing. Those are v0.9.3's.
- **Licences and fixtures:**
  - Sella, ASE or any copyleft code or dependency;
  - any new dependency;
  - writing to `tests/fixtures/`.

## 4. User Stories (Atomic)

| ID | User Story | Acceptance Criteria | Priority | Slice |
|---|---|---|---|---|
| US-001 | Lanczos lowest pair | **`lanczos_lowest(matvec, v0, *, max_iter, tol_abs, tol_rel)`** returns a `LanczosResult` (§5.3). <br>• **Random symmetric matrices** (n ≤ 30, seeded, gapped): at full dimension, θ₁ matches `eigvalsh` to 1e-8 and \|v·v_exact\| > 1 − 1e-8. <br>• **An exact-eigenvector start** breaks down in 1 iteration (`converged`, residual 0). <br>• **A degenerate λ_min** still converges to it. <br>• **A partial space** (max_iter 4 < n = 30) gives θ₁ ≥ λ₁ − 1e-12 (an upper bound) and θ₂ ≥ λ₂ − 1e-12. <br>• A zero, non-finite or wrongly shaped `v0` raises `ValueError`. | must | 04 |
| US-002 | Hessian-free HVP | **The HVP (TJ's Q3-C, R2):** internal first, with a per-product Cartesian fallback. Both paths agree with `U_rᵀ hessian_to_internal(x, H_exact, g) U_r · u`, and with each other, to 1e-5 relative (P5: ≤ 1.7e-6). <br>• **Surfaces:** LEPS bent and a Morse-7 cluster (`GeodesicInternals`, rotation-invariant), and MB (`CartesianCoordinates(1, False)`). <br>• **Forced back-transform failure:** the Cartesian path, with no ε/2 retry. <br>• **Logged:** `hvp_paths` and `n_hvp_fallbacks`. <br>• **Cost:** exactly 2 gradient calls per product, and 0 Hessian calls. <br>• **F21:** no rebuild during a macro-step's HVPs. | must | 04 |
| US-003 | B0 search | **`GeodesicLanczosRFO(coords, …).optimize(objective, x0)`** returns a `TSResult`: <br>• `method_used="lanczos_rfo"`, `tier_used="none"`, `n_hess_calls == 0`; <br>• the §5.4 diagnostics; <br>• `stop_reason ∈ LANCZOS_STOP_REASONS`. <br>**Failures:** a calculator or coordinate failure never raises; it gives `converged=False` with its reason and the last good point. <br>**Tests:** F1 bath; F2 eigenvector; F10 rollback. | must | 04 |
| US-004 | Honest verdicts | **`converged=True`** iff `gmax ≤ fmax` and θ₁ < 0 at that point, with no proven index ≥ 2. <br>• A converged θ₁ ≥ 0 at `gmax ≤ fmax` gives `not_a_saddle`. <br>• θ₂ < 0 gives `higher_order_saddle`. <br>• **Tests:** bowl → `not_a_saddle`; index-2 origin → `higher_order_saddle`. | must | 04 |
| US-005 | AC1 | Müller-Brown random starts (§8 AC1; Q1-A), plus the 200-per-saddle calibration (F11). | must | 05 |
| US-006 | IDPP path | **`IDPPInterpolator(n_images=9).interpolate(x_r, x_p)`** returns an `IDPPPath` (§5.5). <br>• The reactant row is bit-identical to `x_r`, and the product row is `kabsch_align(x_p, x_r)`. <br>• Collinear H3 gives the straight line to 1e-6 Å. <br>• No calculator is involved. <br>• The gradient matches central differences to 1e-6 relative. <br>• Near-coincident and identical-endpoint cases (F13). <br>• Shape and atom-count errors raise `ValueError`. | must | 01 |
| US-011 | Band IDPP seed (R3) | **`IDPPBandInterpolator().interpolate(x_r, x_p)`** gives an `IDPPBandPath`, and **`idpp_seed`** gives an `IDPPSeed` (§5.5). <br>• Collinear LEPS: the band equals the linear path and converges at iteration 0. <br>• A forced non-convergence returns slice 01's per-image path `array_equal`. <br>• `method` is logged. <br>• The DA pair's non-convergence rate is measured and printed (slice 06 (f)). | must | 06 |
| US-007 | AC2 | Diels-Alder collision test (§8 AC2; Q2-A answered), collision-free only, with ratio regression guards (8.5 nearest, 10.5 swapped; F5, R1) and fixture provenance (F18). | must | 02 |
| US-008 | CI-NEB | **`ClimbingImageNEB(…).optimize(calculator, template, path)`** relaxes the interior images (§5.6). <br>• It switches once, on the 2-norm criterion; the climbing image is fixed thereafter. <br>• Endpoints are evaluated once and come back bit-identical. <br>• It returns an `NEBResult`. <br>• **Executors:** serial, thread and process give `array_equal` paths and energies and equal counts (F6, F19). <br>• **Errors:** a calculator error gives `calculator_error`. | must | 03 |
| US-009 | B1 and AC3 | **`find_ts_b1(…)`** (§5.6) runs IDPP → NEB → P-RFO (`initial_mode` = the climbing tangent) → IRC. <br>• It returns one `TSResult` whose counts sum the NEB and the P-RFO. <br>• AC3 (§8). | must | 03 |
| US-010 | Exports and docs | **Exports:** the new names come from `eta_tsopt.opt`. <br>**Docstrings:** each public function has a Google docstring naming its units and its published method. | must | 03, 04 |

## 5. Technical Specifications

### 5.0 Blast radius (measured at `6888fe5`)
- **Ledger.** `python3 .agents/scripts/hyper_ledger.py impact --nodes saddle_search` →
  `["probe", "saddle_search"]`.
- **With the planned files.** `--files src/eta_tsopt/opt/prfo.py,src/eta_tsopt/opt/__init__.py,src/eta_tsopt/opt/lanczos.py,src/eta_tsopt/opt/neb_idpp.py`
  gives `["calculators_core", "external_calculators", "minimizer", "probe", "saddle_search", "scanner"]`.
  `lanczos.py` and `neb_idpp.py` are unmapped.
- **Why so wide.** The wide set comes from `opt/__init__.py`, which is mapped to
  `calculators_core`.
- **What changes.** Only new code and new exports. `prfo.py` is not edited (§3.2), and no existing
  contract changes.
- **The ledger.** The slices name `saddle_search` (parent `eta_tsopt`). The two new modules and
  `tests/data/diels_alder/` are unmapped until the audit's reconcile.

### 5.1 Units and conventions
- **Units.** Everything is in Å, Hartree, Eh/Å and Eh/Å² (ADR-0006).
  - `HARTREE_EV` from `eta_tsopt.units` converts the handoff's eV thresholds once.
  - Müller-Brown is unitless: one particle, with lengths read as Å and energies as Eh by convention.
    The handoff's "0.4 Å" start radius is written **0.4** (TJ's Q1 relay, R2), and its
    `fmax` is `FMAX_SURFACE` (1e-4).
- **Constants** (module level, `Final`):
  - **`lanczos.py`:**
    - `HVP_EPSILON = 1e-4` weighted internal units, the primary step (Q3-C, R2);
    - `HVP_EPSILON_CARTESIAN = 1e-4` Å, the per-product fallback step;
    - `HVP_PATHS = ("internal", "cartesian")`;
    - `MAX_LANCZOS = 6` products per macro-step;
    - `LANCZOS_TOL_REL = 1e-2`;
    - `LANCZOS_TOL_ABS = 1e-4` Eh per (weighted internal unit)²;
    - `MAX_CONSECUTIVE_REJECTIONS = 8`.
  - **`neb_idpp.py`:**
    - `K_IMAGES = 9`;
    - `K_SPRING = 0.1` Eh/Å² (Q4-A);
    - `CI_SWITCH_FPERP = 0.15 / HARTREE_EV` Eh/Å;
    - `FMAX_CI = 0.05 / HARTREE_EV` Eh/Å;
    - `IDPP_GTOL = 1e-6` Å⁻³;
    - the band (R3): `BAND_K_SPRING = 1.0` Å⁻⁴, `BAND_FTOL = 1e-3` Å⁻³, `BAND_MAXITER = 2000`,
      `BAND_MAX_MOVE = 0.05` Å, the FIRE constants, and `IDPP_SEED_METHODS = ("band", "per_image")`;
    - `IDPP_MAXITER = 2000`.
  - **Test constant:** `MIN_NONBONDED_ANG = 1.2`.

### 5.2 How B0 and B1 meet existing code
- **B0 owns its loop in `lanczos.py`** and imports the P-RFO's pure pieces unchanged:
  - `_prfo_step` and `bofill_update` from `opt.prfo`;
  - `reduced_basis`, `TRUST_RADIUS_MAX`, `TRUST_RADIUS_MIN` and `base_diagnostics` from
    `opt.minimize`.

  The handoff's "Feed (λ_min, v_min) … into `GeodesicPRFOOptimizer`" is read as "use its step". The
  optimizer takes an exact Hessian at its start, which AC1 forbids (red team Part B: "the only
  reading compatible with AC1"). This goes on the 12-12 page.
- **B1 calls `GeodesicPRFOOptimizer` and `IRCVerifier` unchanged** and may use exact Hessians in its
  refinement, as the handoff hands off to them.
- **Labels.** `method_used="lanczos_rfo"` for B0 and `"idpp_ci_neb_prfo"` for B1. `tier_used="none"`
  for both.

### 5.3 B0: space, HVP, Lanczos, model, step (US-001..US-003; F2, F9, F14, F16, F17)
- **The space.** U_r from `reduced_basis(coords, x)` (σ > `SVD_CUTOFF`), the delocalized
  internals of ADR-0013.
  - `rank` = 3N − 6 for a non-linear molecule. On MB in `CartesianCoordinates(1,
    project_rigid=False)` it is 3.
  - **Basis notation.** b is the weighted B matrix, b⁺ = `basis.b_pinv`, and the Cartesian image of
    a reduced vector u is T u with T = b⁺ U_r.
- **Per macro-step at x** (after `coords.build(x)`):
  - g_r = U_rᵀ b⁺ᵀ g;
  - `gmax = max|bᵀ U_r g_r|`, the P-RFO's measure;
  - C_r = U_rᵀ `coords.hessian_to_internal(x, zeros(3N, 3N), g)` U_r, the curvature term through the
    public API (F17), once per macro-step.
- **The HVP (TJ's Q3-C: internal first, Cartesian fallback; replan R2).** For a reduced u (length
  `rank`), with n = ‖u‖ and û = u/n:
  - **The non-redundant projection.** The weighted internal direction is δ = U_r û, which lies in
    range(b) by construction. No full-length internal vector is displaced.
  - **The internal path** (the handoff's formula; ε = `hvp_epsilon`, weighted internal units):
    - r± = `coords.step_cartesian(x, ±ε δ / coords.weights)`, **both before any gradient call**;
    - if both converged, A u = n · U_rᵀ (b⁺(r₊.x)ᵀ g(r₊.x) − b⁺(r₋.x)ᵀ g(r₋.x)) / (2ε), with
      b⁺ = `coords.b_pinv` **at each displaced point**. That carries the curvature term, so no C_r is
      added.
  - **The fallback, for that product only,** when either side has `converged` False:
    - d = T u, h = ‖d‖, d̂ = d/h;
    - A u = U_rᵀ b⁺ᵀ [(g(x + ε_c d̂) − g(x − ε_c d̂)) · h/(2ε_c)] + C_r u, with ε_c =
      `hvp_epsilon_cartesian` (Å).
    - **No ε/2 retry.** The failed attempt spent no gradient calls, and it is counted in
      `n_hvp_fallbacks`.
  - **Every product** costs exactly 2 `objective.at` calls and never `hessian=True`. Its path is
    logged in `hvp_paths`.
  - **F21.** No `coords.build` happens between a macro-step's build and its last HVP.
  - **Accuracy** (P5, ε = 1e-4). Both paths equal U_rᵀ H_q U_r u, with H_q = b⁺ᵀ(H_x − K)b⁺
    (ADR-0007), to O(ε²): internal ≤ 1.7e-6 and Cartesian ≤ 3.3e-7 relative on rotation-invariant
    surfaces. The stated agreement tolerance is 1e-5.
    - **Rejected:** holding B⁺ at the base point. It misses K (0.40 and 0.052).
    - **Not a test surface for the internal path:** a non-rotation-invariant energy in internals
      (7–12 % floor).
- **`lanczos_lowest(matvec, v0, *, max_iter, tol_abs=LANCZOS_TOL_ABS, tol_rel=LANCZOS_TOL_REL)`.**
  - **The iteration.** Lanczos with full reorthogonalisation (classical Gram-Schmidt, twice) on
    q₁ = v0/‖v0‖. After product k it forms the tridiagonal T_k, θ = `eigh(T_k)`, and the Ritz
    vector v = Q_k s₁.
  - **The residual** is β_k |s₁[k]|.
  - **Stop, converged,** when the residual ≤ tol_rel·|θ₁| + tol_abs, or on breakdown
    β_k ≤ 1e-12·max(1, max|T_k|), or when k = n.
  - **Stop, unconverged,** when k = `max_iter`.
  - **Returns** a frozen `LanczosResult(theta1, vector, theta2 (nan if k = 1), residual, n_iter,
    n_matvec, converged)`.
  - **Raises** `ValueError` on a zero, non-finite or wrongly shaped `v0`, or `max_iter < 1`.
- **Start vectors (F9).**
  - **The first macro-step** uses `np.random.default_rng(seed).standard_normal(rank)`.
  - **Later macro-steps** carry v_min's Cartesian image c through U_rᵀ b c. If its norm is
    < 1e-8, they use the seeded random vector again.
  - **Products per step.** `max_iter = MAX_LANCZOS`, except that at a point with `gmax ≤ fmax` it is
    `rank` (decide on a converged estimate).
- **The model (F2).**
  - H_x starts at I (1 Eh/Å², ADR-0013 §3).
  - The step model is H_r = sym(U_rᵀ `hessian_to_internal(x, H_x, g)` U_r), then H_r′ = P H_r P +
    θ₁ v vᵀ with P = I − v vᵀ.
  - **Bofill (`bofill_update`)** updates H_x with (x_new − x, g_new − g) after each accepted step,
    and never with H_r′.
- **The step.**
  - **The mode.** values, vectors = `eigh(H_r′)`; `followed = argmax |vectorsᵀ v|`.
  - **The partitioned step.** step = `_prfo_step(values, vectors, g_r, followed)`.
  - **The trust radius** is on the Cartesian length ‖T step‖, R₀ = `trust_radius` (≤ 0.15 Å).
  - **The ratio rule** is the P-RFO's: halve outside [0.25, 1.75], double (cap 0.15) inside
    [0.75, 1.25], on predicted = g_r·s + ½ sᵀH_r′s.
  - **The move.** `coords.step_cartesian(x, U_r step / coords.weights)`, counting unconverged
    back-transformations in `backtransform_fallbacks`.
- **Noise (F14).** `hvp_epsilon`, `hvp_epsilon_cartesian` and `lanczos_tol_abs` are constructor arguments. The analytic
  surfaces need neither changed.

### 5.4 B0: verdicts, guard, results (US-003, US-004; F3, F7, F10)
- **The order at each point.** Evaluate, then Lanczos at that point, then the guard, then the
  verdict, then the step.
- **Verdicts at `gmax ≤ fmax`.**
  - θ₁ < 0 and (θ₂ ≥ 0 or nan): `converged`.
  - θ₂ < 0: `higher_order_saddle`.
  - a converged estimate θ₁ ≥ 0: `not_a_saddle`.
  - Lanczos at the full dimension is always converged.
- **The Lanczos-sign guard (F10).** If the origin's θ₁ < 0 (which proves a negative mode,
  converged or not), and the new point's estimate is converged with θ₁ ≥ 0:
  - **Reject.** Restore the origin's x, E, g, H_x (before its Bofill update) and v_min.
  - **Shrink.** R = min(R, length)/2.
  - **Count.** `n_rejected += 1`, and the rejection counts in `n_steps` and against `max_steps`.
  - **Then** stop `min_trust_radius` if R < `TRUST_RADIUS_MIN`, or `index_lost` after
    `MAX_CONSECUTIVE_REJECTIONS` in a row.
- **`LANCZOS_STOP_REASONS`** = (`converged`, `not_a_saddle`, `higher_order_saddle`, `index_lost`,
  `max_steps`, `min_trust_radius`, `calculator_error`, `coordinate_error`).
  - `CalculatorError` and `CoordinateError` are caught (ADR-0008), and the last point whose
    evaluation and coordinates both succeeded is returned.
  - `max_steps` defaults to 200.
- **Diagnostics.** `base_diagnostics(…)` (with `n_hessian_refreshes=0`) plus:
  - **Per macro-step lists:** `lambda_min` (θ₁), `lambda_2` (θ₂ or nan), `lanczos_iterations`,
    `lanczos_converged`, `lanczos_residual`, `n_hvp_gradient_calls`, `mode_overlap` (|c_k·c_{k−1}|
    in Cartesian; a jump at a degenerate λ is expected), `min_singular_value` and `hvp_paths` (each
    product's path, from `HVP_PATHS`).
  - **Scalars:** `n_rejected`, `n_hvp_fallbacks`, `initial_hessian="model"`, `hvp_epsilon`,
    `hvp_epsilon_cartesian` and `seed`.
- **`TSResult`.**
  - `converged = stop_reason == "converged"`, `irc_verified=False`, `imaginary_freq_cm1=None`.
  - The counts are deltas of the objective's counters.
- **The docstring** says `converged=True` proves at least one negative curvature direction, not
  exactly one, and that the caller verifies the index with `IRCVerifier.attach`.

### 5.5 IDPP (US-006, US-007; F5, F13, F16)
- **`kabsch_align(mobile, reference) -> ndarray (3N,)`** (Kabsch 1976). It rotates and translates
  `mobile` onto `reference`: unit weights, proper rotation only, centroid to the reference
  centroid.
- **`IDPPInterpolator(n_images=K_IMAGES, *, gtol=IDPP_GTOL, maxiter=IDPP_MAXITER, seed=0)`.**
  `.interpolate(x_r, x_p) -> IDPPPath`.
  1. **Validation.** The two must have equal shapes (3N,), N ≥ 2, and finite values, else
     `ValueError`. With x_p′ = `kabsch_align(x_p, x_r)`, an RMSD(x_r, x_p′) < 1e-8 Å also raises
     `ValueError`.
  2. **The targets.** For m = 1..K, ξ_m = m/(K + 1) and target r_ij^(m) = (1 − ξ_m) r_ij(x_r) +
     ξ_m r_ij(x_p′) over all pairs i < j.
  3. **The objective** (Smidstrup et al. 2014). For each image independently, minimise
     S_m(x) = Σ_{i<j} d_ij⁻⁴ (r_ij^(m) − d_ij)², d_ij the **current** distance.
     - **The gradient** is analytic and differentiates the weight.
     - **The solver** is SciPy `minimize(method="L-BFGS-B", jac=True, options={"gtol": gtol,
       "maxiter": maxiter})`, starting from the linear image (1 − ξ_m) x_r + ξ_m x_p′.
     - **Near-coincident start (F13).** If the linear image has a pair with d < 1e-3 Å, add
       1e-2 Å × a unit vector from `default_rng(seed + m)` before minimising, and record m in
       `perturbed_images`.
     - **Not converged.** A non-converged image is kept and reported, not raised.
  4. **`IDPPPath`** (frozen):
     - `path` (K + 2, 3N), read-only: row 0 is x_r bit-identical, row K + 1 is x_p′;
     - `converged` (a tuple of K bools), `n_iter` (a tuple of K ints), `perturbed_images` (a tuple);
     - `max_adjacent_rmsd_ratio` = max_k `kabsch_rmsd`(path_k, path_{k+1}) /
       (`kabsch_rmsd`(path_0, path_{K+1})/(K + 1)).
- **[resolve], F5; amended by R1 and R3.** Slice 01 built the handoff's per-image L-BFGS.
  - **R1 withdrew "band measured fragile"** (an inverted-Kabsch prototype).
  - **R3 (TJ's Q5: "A: band + fallback (Rec)")** adds the paper's band as B1's default seed (slice
    06):
    - **The method.** `IDPPBandInterpolator` relaxes the K images together on their own V_IDPP,
      with NEB forces (improved tangent on E_m = S_m(x_m), springs k = 1.0 Å⁻⁴) by FIRE
      (max 0.05 Å per atom per iteration).
    - **Convergence** is max |F| < 1e-3 Å⁻³, springs included, within 2000 iterations.
    - **The fallback.** `idpp_seed` returns the band when it converges, and slice 01's per-image
      path otherwise. `method` records which.
  - **What is measured, and where.** The band's non-convergence rate is measured by slice 06's
    test on the committed DA pair (prototype: 1/2, with the swapped map running off) and printed
    for the 12-12 page.
  - **AC2 stays on the per-image path** (slice 02, audited). The band is B1's seed.

### 5.6 CI-NEB and `find_ts_b1` (US-008, US-009; F4, F6, F8, F12, F15, F19)
- **`ClimbingImageNEB(*, k_spring=K_SPRING, ci_switch_fperp=CI_SWITCH_FPERP, fmax_ci=FMAX_CI,
  max_iter=1000, dt0=0.1, dt_max=1.0, max_atom_step=0.1, executor="serial", max_workers=None)`.**
  - **Validation.** The executor vocabulary is the probe's: `NEB_EXECUTORS = ("serial", "thread",
    "process")`. `max_workers` is required for thread and process. Bad values raise
    `ValueError` at construction.
  - **The call.** `.optimize(calculator, template, path) -> NEBResult`; `path` is (K + 2, 3N)
    with K ≥ 1.
- **Evaluation (F6).** A module-level task `_evaluate_image(calculator, template, x)`:
  - it builds `Objective(calculator, template)` inside the task and returns
    `(energy, gradient, n_grad_calls)`;
  - the band sums the returned counts;
  - thread and process use the same task;
  - **process** pickles the calculator and template once, up front, with a clear `ValueError` if
    either is not picklable;
  - **the pool (F8)** is one per `optimize()`, the `spawn` context for process, closed in `finally`;
  - **endpoints** are evaluated once, at the start, and never move.
- **Tangent.** The improved tangent (Henkelman & Jónsson 2000), from the energies of i − 1, i and
  i + 1. A zero-length tangent falls back to R_{i+1} − R_{i−1}, and then to the previous
  iteration's tangent.
- **Forces.**
  - **Interior image i:** F_i = −g⊥ + k(|R_{i+1} − R_i| − |R_i − R_{i−1}|) τ̂, with
    g⊥ = g − (g·τ̂)τ̂.
  - **The climbing image:** F = −g + 2(g·τ̂)τ̂, with no spring (Henkelman, Uberuaga & Jónsson 2000).
- **The climbing switch (F15).**
  - **When.** The first iteration at which max over interior i of ‖g⊥,i‖₂ < `ci_switch_fperp`.
  - **Which image.** i_max = the interior image with the highest energy at that iteration, fixed
    thereafter.
  - **Reset.** FIRE's velocity and parameters reset at the switch.
- **Iterations.** Each iteration evaluates every interior image once; the switch reuses those
  gradients, so `n_grad_calls = 2 + K·n_iter`.
- **FIRE** (Bitzek et al. 2006) on the concatenated interior forces:
  - N_min = 5, f_inc = 1.1, f_dec = 0.5, α₀ = 0.1, f_α = 0.99, Δt₀ = `dt0`, Δt_max = `dt_max`;
  - each image's step is scaled so that no atom moves more than `max_atom_step` Å.
- **Stop.**
  - `converged` when in climbing mode the climbing image's max |F component| < `fmax_ci`;
  - `max_iter`;
  - `calculator_error` on a `CalculatorError`, keeping the last fully evaluated band.
  - `NEB_STOP_REASONS = ("converged", "max_iter", "calculator_error")`.
- **`NEBResult`** (frozen):
  - `converged`, `stop_reason`;
  - `path` (K + 2, 3N) and `energies_eh` (K + 2,), both read-only;
  - `climbing_index` (int or None), `tangent` (3N,) at the climbing image (or at the highest
    interior image if climbing never started);
  - `n_iter`, `n_grad_calls`;
  - `max_perp_force` (a list, per iteration, of the switch quantity), `climb_started_at`
    (int or None).
- **`find_ts_b1(calculator, template, x_r, x_p, *, coords_factory, idpp=None, idpp_fallback=None,
  neb=None, prfo_kwargs=None, irc_mode="frequencies", masses=None, irc_fmax=FMAX_PHYSICAL)
  -> TSResult`.**
  1. **Validation.** `prfo_kwargs` containing `initial_mode` or `coords` raises `ValueError` before
     any evaluation. `neb` defaults to `ClimbingImageNEB()`.
  2. **The band.** `seed = idpp_seed(x_r, x_p, band=idpp, per_image=idpp_fallback)` (R3: band
     IDPP by default, per-image on non-convergence), then `band = neb.optimize(calculator,
     template, seed.path)`.
  3. **A band calculator error** returns `converged=False` with `stop_reason="calculator_error"`
     at the highest interior image of the last band, with no P-RFO.
  4. **The start.** The climbing image if there is one, else the highest-energy interior image.
     `initial_mode = band.tangent`.
  5. **The P-RFO.** `GeodesicPRFOOptimizer(coords_factory(), initial_mode=…, **prfo_kwargs)`, run
     on a fresh `Objective(calculator, template)` from that image. (The defaults are the P-RFO's:
     `fmax=FMAX_PHYSICAL`, 100 steps, 3 refreshes.)
  6. **The IRC.** Only if the P-RFO converged: `IRCVerifier(lambda:
     GeodesicMinimizer(coords_factory(), fmax=irc_fmax), mode=irc_mode, masses=masses).verify(…)`,
     then `IRCVerifier.attach`.
  7. **The result** is the P-RFO's `TSResult` with these changes:
     - `method_used="idpp_ci_neb_prfo"`;
     - `n_grad_calls` and `n_hess_calls` = NEB + P-RFO (the IRC's own counts stay in
       `diagnostics["irc"]`, as `attach` keeps them);
     - `diagnostics["idpp"]` = {`method` ("band" or "per_image"), `band_converged`,
       `band_n_iter`, `band_fmax`, `per_image_converged` (list or None), `perturbed_images` (list),
       `max_adjacent_rmsd_ratio`} (R3);
     - `diagnostics["neb"]` = {`converged`, `stop_reason`, `n_iter`, `n_grad_calls`,
       `climbing_index`, `climb_started_at`, `max_perp_force` (list), `energies_eh` (list),
       `climbing_coords` (list, the P-RFO's start)}: scalars and lists only (F12).
- **`converged` (F4 b).** The P-RFO's flag, as on every TS result. The docstring says the result is
  a verified TS only when `converged and irc_verified`. A non-converged band is still handed to the
  P-RFO, as the handoff says, and recorded in `diagnostics["neb"]`.

### 5.7 The Diels-Alder fixture (US-007; Q2-A answered; F18, F20; replan R1)
- **`tests/data/diels_alder/generate.py`.** It is committed, runs with `uv run python`, imports
  RDKit (BSD, a base dependency), and is not imported by any test. It writes `reactant.xyz`,
  `product_swapped.xyz`, `product_nearest.xyz` and `bonds.json`, in one atom order.
- **The recipe** (R1: re-measured as P2r with the audited `kabsch_align`):
  1. **The molecules.** Reactant `Chem.AddHs(Chem.MolFromSmiles("C=CC=C.C=C"))` and product
     `Chem.AddHs(Chem.MolFromSmiles("C1C=CCCC1"))`.
     - The heavy atoms are C0..C5 in both: diene C0=C1–C2=C3, ethylene C4=C5, and new bonds C0–C5
       and C3–C4.
     - The hydrogens follow their carbons in RDKit's order. The script asserts both symbol lists
       and the parent carbon of each H are identical.
  2. **The reactant.**
     - **Embed.** `AllChem.EmbedMolecule(…, randomSeed=20261206)`.
     - **First MMFF.** MMFF94 with torsion C0-C1-C2-C3 held at 0° and C0–C4 and C3–C5 held at
       8.0 Å, to separate the fragments.
     - **Place the ethylene** rigidly, with its plane parallel to the diene's plane. Its C4→C5 axis
       lies along the diene's C3→C0 axis, centred over the C0..C3 centroid at the height that gives
       C0–C5 = C3–C4 = 2.8 Å.
     - **Second MMFF.** MMFF with C0–C5 and C3–C4 held at 2.8 Å and the torsion at 0°.
     - **The restraints** are force constant 1e4 and `maxIts` 10000.
  3. **The product.** Embed with the same seed, MMFF, then the proper row-vector Kabsch fit onto the
     reactant on the six carbons (x ← (x − p̄)(U Vᵀ) + q̄, the `kabsch_align` convention; never V Uᵀ).
  4. **The maps.**
     - **Nearest.** For each CH2, the order of its two H that minimises their summed displacement
       from the reactant's.
     - **Swapped** (Q2-A, R1). The nearest map with the two H of **each** CH2 (C0, C3, C4, C5)
       exchanged.
  5. **The XYZ comment lines** record `rdkit=<version> seed=20261206 map=<nearest|swapped>
     swapped_ch2=C0,C3,C4,C5 generator=tests/data/diels_alder/generate.py`.
  6. **`bonds.json`** holds the reactant and product bond lists (sorted index pairs).
- **Non-bonded.** Pairs bonded in neither graph.
- **Expected values** (P2r at seed 20261206; the builder re-measures and reports them):

  | Map | Linear min | IDPP min | Continuity ratio | 31 seeds |
  |---|---|---|---|---|
  | swapped (all four CH2) | 0.441 Å | 1.722 Å | 8.56 | linear 0.437–0.543, ratio 8.55–9.53 |
  | nearest | 1.151 Å | 1.768 Å | 7.40 | linear 1.141–1.165, ratio 7.35–7.46 |

  The overlap is a CH2's two H passing through each other. IDPP clears it by flipping one H between
  two neighbouring images. AC2 claims collision-free only (the advisor's caveat).

  If the re-measured swapped linear minimum is not below 1.2 Å, the builder stops and reports.
  That is a Q2 matter, not a seed change.

### 5.8 Test surfaces and AC pins
- **AC1 (slice 05).**
  - **The set-up.** `MullerBrownCalculator()`, `CartesianCoordinates(1, project_rigid=False)`,
    `fmax=FMAX_SURFACE`, defaults otherwise (`seed=0`).
  - **The starts.** One `np.random.default_rng(20261206)`. For saddle 1 then saddle 2 (`MB_SADDLES`
    order), 20 draws each of r = 0.4·√U, θ = 2πU (U drawn r first, then θ), start (s + r cos θ,
    s_y + r sin θ, 0).
  - **"At a saddle"** means within 1e-3 of a tabulated saddle in (x, y).
  - **The calibration** is the same, with `default_rng(1)` and 200 per saddle.
- **AC2 (slice 02).** The fixture (§5.7), `IDPPInterpolator()`. The "linear path" is
  (1 − ξ_m) x_r + ξ_m `kabsch_align(x_p, x_r)` for m = 1..9.
- **AC3 (slice 03).**
  - **The surface.** `LEPSCalculator()` (ADR-0011), template `leps_state`, with
    `coords_factory=lambda: GeodesicInternals(["H"] * 3)`.
  - **The endpoints.** Each relaxed by `GeodesicMinimizer(GeodesicInternals(["H"]*3),
    fmax=FMAX_PHYSICAL)` from the collinear (r_AB, r_BC) = (0.742, 2.0) and (2.0, 0.742), atom A
    at the origin along +x. They relax to (0.7423, 2.5601) and the mirror.
  - **The run.** `find_ts_b1(…)` with defaults (K = 9, k = 0.1, serial).
- **B0 bath (slice 04, F1).** A test-local calculator for 7 atoms (n = 21):
  - **Energy.** E = MB(x₀, y₀) + ½k_z z₀² + ½ yᵀK y + (c·y)(x₀² + y₀²).
  - **Variables.** y holds the other 18 Cartesian components.
  - **Constants.** `rng = np.random.default_rng(0)`, A = rng.standard_normal((18, 18)),
    K = AAᵀ/18 + 0.5·I, c = 0.05·rng.standard_normal(18).
  - **Hessian.** `hessian=True` raises `RuntimeError`.
  - **The starts.** `default_rng(2)`, 4 runs alternating saddles. Each is the saddle plus 0.05·N(0,1)
    in x₀, y₀ and 0.05·N(0,1) on the bath.
  - **The coordinates.** `CartesianCoordinates(7, project_rigid=False)`, `fmax=FMAX_SURFACE`.
  - **Prototype:** all converged in 21–53 steps.

### 5.9 Executors and time
- **Process.** It needs a picklable calculator and template. The analytic calculators are
  picklable.
- **Process tests.** Only `ClimbingImageNEB` has an executor, and it runs one process smoke test at
  `max_iter=3`.
- **Budget (F8).** The new tests add ≤ 30 s to `uv run pytest tests/unit` on this host. The
  prototypes: AC1 + calibration ≈ 2.5 s, AC3 < 0.2 s, AC2 IDPP < 5 s.

### 5.10 Lore touched (all PROPOSED, working assumptions)
- **ADR-0006** (units) and **ADR-0007** (the Cartesian Hessian with the curvature term) are
  followed.
- **ADR-0008: extended, not contradicted silently.**
  - B0's `TSResult` uses `not_a_saddle`, `higher_order_saddle`, `index_lost` and
    `min_trust_radius`, outside ADR-0008's TSResult set.
  - ADR-0030 (PROPOSED, §5.13 T3) makes each method's vocabulary an exported constant, and asks TJ
    to approve that extension.
  - B1's `TSResult` stays inside ADR-0008 + the P-RFO's set.
- **ADR-0013** (U_r) gives B0's space. **ADR-0015**'s floor `TRUST_RADIUS_MIN` is reused.
- **ADR-0016** governs the P-RFO, unchanged. B0's Lanczos-sign guard is its own decision (T2).
- **ADR-0004** (v0.1.0's MB start set) stands; AC1 is a separate test.
- **ADR-0009** and **ADR-0011:** AC3 uses the IRC verdict and the pinned LEPS.
- **ADR-0024:** the NEB books counts per task, as the probe does.

### 5.11 The release gate, verbatim (all evidence is light unit tests)
All three ACs are ordinary unit tests in `tests/unit`, on analytic surfaces or committed geometry.
There is no host job, no external calculator and no `acceptance_xtb` test in v0.4.0. The v0.3.0
AC1 (GFN2) is not re-run: no v0.4.0 slice touches `probe/`.

**Run by:**
- each slice's builder and auditor (their slice's tests);
- **the lead at release**, from the project root at the release commit, before the release-verdict
  page.

**The commands:**
```sh
cd /home/tjmustard/PROJECTS/eta-tsopt
LOG="$HOME/.hacf/ts-hacf/release/v0.4.0/gate-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
{ uv run --frozen pytest tests/unit -v -rA -p no:cacheprovider; echo "pytest exit: $?"; uv run --frozen mypy; echo "mypy exit: $?"; uv run --frozen ruff check .; echo "ruff exit: $?"; uv run --frozen ruff format --check .; echo "format exit: $?"; } > "$LOG" 2>&1
grep -E "::test_ac[123]_|::test_band_nonconvergence_rate_diels_alder|^AC[123]|^IDPPband |passed|failed|skipped|exit:" "$LOG"
```
Plus the licence gate, as at v0.3.0:
```sh
B="$(mktemp -d)"; UV_PROJECT_ENVIRONMENT="$B/basevenv" uv sync --frozen --offline --no-dev && "$B/basevenv/bin/python" -I tools/licence_gate.py --profile base; echo "licence base exit: $?"
.venv/bin/python -I tools/licence_gate.py --profile dev; echo "licence dev exit: $?"
```

**A pass needs all of these:**
- **The AC test ids,** each `PASSED`:
  - `tests/unit/test_ac1_lanczos_mb.py::test_ac1_b0_muller_brown_random_starts`;
  - `tests/unit/test_ac1_lanczos_mb.py::test_ac1_calibration_200_per_saddle`;
  - `tests/unit/test_ac2_idpp_diels_alder.py::test_ac2_swapped_map_linear_overlaps_idpp_does_not`;
  - `tests/unit/test_ac2_idpp_diels_alder.py::test_ac2_nearest_map_idpp_collision_free`;
  - `tests/unit/test_ac3_b1_leps.py::test_ac3_b1_finds_leps_saddle_and_irc`;
  - plus, for the 12-12 page's band rate (R3, the advisor's requirement):
    `tests/unit/test_idpp_band.py::test_band_nonconvergence_rate_diels_alder`.
- **Each test's evidence line,** printed and shown by `-rA`:
  - `AC1 to_saddle=<k>/40 own=<j>/40 elsewhere=0 hess=0 both=True`;
  - `AC1cal saddle1=<a>/200 saddle2=<b>/200 rate=<r>`;
  - `AC2 map=swapped linear_min=<a> idpp_min=<b> ratio=<c>`, and `AC2 map=nearest …`;
  - `AC3 idpp=<method> neb=converged ci_dev=<d> ts_dev=<e> angle=<a> irc=True freq=<f> n_grad=<n> n_hess=<m>`;
  - `IDPPband map=<m> method=<…> band_converged=<b> band_iters=<n> min_nb=<d> ratio=<r>` per map,
    and `IDPPband not_converged=<k>/2`. The page labels this rate **audited**, and the 8/36 sweep
    **prototype**.
- **The pytest summary** with `failed` absent. A `skipped` count is allowed only for tests outside
  the five AC ids that were already skipped at v0.3.0 (the `acceptance_xtb` test is not collected
  from `tests/unit`).
- **The exit codes:** `pytest exit: 0`, `mypy exit: 0`, `ruff exit: 0`, `format exit: 0`,
  `licence base exit: 0`, `licence dev exit: 0`.

**Not a pass:** any AC id `SKIPPED`, `FAILED` or missing; any non-zero exit.

**Where it is recorded:**
- the lead quotes the six `PASSED` lines (the five ACs and the band-rate test), the `AC…` and
  `IDPPband …` lines, the summary line, the exit lines and the log path in the run record and on
  the 12-12 review page. The band rate is labelled audited, and the EVIDENCE.md figures prototype;
- slices 02, 03, 05 and 06 record their AC's (06: the band rate's) lines as their qa proof (`hyper_spec.py proof
  --artifact-type qa --verdict PASS --money-evidence "<the PASSED line>; <the AC line>"`).

### 5.12 Prototype evidence (throwaway, not shipped)
`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/EVIDENCE.md` has the scripts, outputs and full tables.
- **P1, AC3 (F4).**
  - **The band.** From the relaxed collinear minima, the improved-tangent CI-NEB with FIRE
    converges in 55–114 iterations at K ∈ {4, 5, 8, 9, 10, 15} and k ∈ {0.1, 0.00367}. The
    climbing image lands 1.55e-3 to 6.97e-3 Å from the saddle.
  - **The P-RFO** (`initial_mode` = tangent) converges 7e-6 to 3e-4 Å from it, and IRC verifies
    (−1580 cm⁻¹, ends (0.742, 2.568) and the mirror).
  - **The 2-norm switch** gives 2.4e-3 to 2.7e-3 Å.
- **P2, AC2: WITHDRAWN (R1).** Its `kabsch()` was the inverse rotation; the figures 0.444/1.296/
  3.71/1.65, the seed-dependence and "band 8/18 failed" are void.
- **P2r, AC2 corrected (F5, F18).** RDKit 2026.09.3, audited `kabsch_align`, 31 seeds.
  - **Nearest:** linear 1.141–1.165 Å, IDPP ≥ 1.768 Å, ratio 7.35–7.46.
  - **Swapped, all four CH2:** linear 0.437–0.543 Å, IDPP ≥ 1.722 Å, ratio 8.55–9.53.
  - **Single-CH2 swaps** are bimodal with the seed (e.g. C3: 1.446 or about 0.50 Å).
  - **The band** (corrected) converges in 14/18 cases, 3/3 on nearest (ratio ≈ 1.5).
- **P3, B0.**
  - **MB, 200 per saddle:** 165/200 and 198/200 reach a saddle (90.75 %), own 163 and 181, 0
    elsewhere, 0 Hessian calls, 2 s for 400 runs.
  - **The bath** at n = 21 and 39: all converged, 3.3–3.6 gradient calls per step.
- **P5, the Q3-C HVP (R2; `p5_hvp_internal.py`, `.out`).** The maximum relative error against the exact reduced
  product, at ε = 1e-4, internal / Cartesian:
  - MB 1.4e-7 / 1.4e-7;
  - MB + bath n = 21 (Cartesian) 2.5e-8 / 2.5e-8;
  - LEPS bent (geodesic) 1.7e-6 / 3.3e-7;
  - Morse-7 (geodesic, rank 15) 1.2e-6 / 2.1e-8.

  Both are O(ε²) over ε = 1e-3 to 1e-5. Back-transforms take 2–3 iterations, with 0 failures, at
  2 gradient calls per product. B⁺ held at the base is wrong (0.40 and 0.052).
- **P6, the band IDPP (R3; PROTOTYPE; `p6_band.py`, `p6b_band_rate.py`).** The pinned rule (`ftol` 1e-3, 2000 iterations):
  - **The committed DA fixture.** Nearest: converged at 187, min 1.694 Å, ratio 1.53. Swapped (all
    four): not converged, runs off, so the per-image fallback applies at 1.722 Å. That is **1/2**.
  - **The P2r recipe.** 6 maps × 6 RDKit seeds: **8/36** not converged (nearest 0/6, single swaps
    2/24, all four 6/6).
  - **LEPS AC3.** The band equals the linear path, so P1 stands.
  - **Not tuned to pass.** At `ftol` 1e-2 the swapped band would pass.
- **P4, the AC1 sample.** Seed 20261206: 35/40, both saddles reached, 0 elsewhere. Seeds 1–3:
  38, 38, 37.

### 5.13 Trade-off log
| R | Trade-off | Chosen | Lore |
|---|---|---|---|
| T1 | B0 placement, HVP space, model | own loop beside the P-RFO; TJ's Q3-C HVP: internal first (B⁺ at the displaced points), per-product Cartesian fallback, logged (R2); projected replacement on a Bofill Cartesian model, re-derived per step | ADR-0028 (F2, Q3) |
| T2 | B0 verdicts and guard | converged = gmax ≤ fmax ∧ θ₁ < 0; θ₂ < 0 → `higher_order_saddle`; `not_a_saddle` on a converged θ₁ ≥ 0 only; sign guard with full rollback, ≤ 8 consecutive | ADR-0029 (F3, F9, F10) |
| T3 | Stop vocabulary vs ADR-0008 | per-method exported constants extending ADR-0008 | ADR-0030 (F7) |
| T4 | IDPP: paper's band vs independent images | slice 01 per-image (audited; AC2's path). R1 withdrew "band fragile". **R3 (TJ's Q5-A):** the band is B1's default seed via `idpp_seed`, with a per-image fallback on non-convergence; the path is logged and the rate measured (slice 06) | ADR-0031 (F5, F13, Q5) |
| T5 | CI-NEB mechanics | Cartesian images, improved tangent, FIRE, 2-norm switch, CI fixed once, worker-built objectives, one pool per run | ADR-0032 (F6, F8, F15) |
| T6 | B1 contract and AC3 strictness | P-RFO unchanged; converged = P-RFO flag, verified TS = converged ∧ irc_verified; AC3 asserts band convergence and CI distance | ADR-0033 (F4, F12) |
| T7 | AC2 fixture | in-repo RDKit generator, seed 20261206; swapped = all four CH2 reversed (Q2-A answered; R1) | ADR-0034 (F18, Q2) |
| T8 | AC1 and the release gate | Q1-A (answered; radius 0.4, unitless) with fixed seeds and a 200-per-saddle calibration; all ACs are light unit tests; the gate in §5.11 | ADR-0035 (F11, Q1) |

### 5.14 Execution order (the slices)
1. **01-idpp** (OPR.0.4.0.1). `kabsch_align`, `IDPPInterpolator`, `IDPPPath`, and US-006. No open
   question.
2. **02-ac2-diels-alder** (OPR.0.4.0.2, after 01). The generator, the fixture and AC2. **Q2.**
3. **06-idpp-band** (OPR.0.4.0.6, after 01 and 02; R3). `IDPPBandInterpolator`, `IDPPBandPath`,
   `IDPPSeed`, `idpp_seed`, and the measured band rate. **Q5** answered. It does not touch
   `opt/__init__.py`.
4. **03-ci-neb-b1** (OPR.0.4.0.3, after 01 and 06). `ClimbingImageNEB`, `NEBResult`, executors,
   `find_ts_b1` seeded by `idpp_seed`, the B1 exports (06's names included) and AC3. **Q4** (a
   default only).
5. **04-b0-lanczos** (OPR.0.4.0.4, after 03). `lanczos_lowest`, `GeodesicLanczosRFO`, the B0
   exports, and US-001..US-004. **Q3.** It depends on 03 only because both edit
   `opt/__init__.py`'s exports; there is no code dependency.
6. **05-ac1-mb** (OPR.0.4.0.5, after 04). AC1 and its calibration. **Q1.**

The `opt/__init__.py` edits stay sequential: 03, then 04. Slice 06 adds no export.

### 5.15 Published methods (the clean-room sources)
- Lanczos, J. Res. Natl. Bur. Stand. 1950, 45, 255. Paige, J. Inst. Maths Applics 1972, 10, 373
  (reorthogonalisation and Ritz bounds).
- Baker, J. Comput. Chem. 1986, 7, 385 (P-RFO). Banerjee et al., J. Phys. Chem. 1985, 89, 52 (RFO).
- Bofill, J. Comput. Chem. 1994, 15, 1.
- Smidstrup, Pedersen, Stokbro, Jónsson, J. Chem. Phys. 2014, 140, 214106 (IDPP).
- Henkelman, Uberuaga, Jónsson, J. Chem. Phys. 2000, 113, 9901 (CI-NEB). Henkelman & Jónsson,
  J. Chem. Phys. 2000, 113, 9978 (improved tangent).
- Bitzek, Koskinen, Gähler, Moseley, Gumbsch, Phys. Rev. Lett. 2006, 97, 170201 (FIRE).
- Kabsch, Acta Cryst. 1976, A32, 922.

## 6. Negative Constraints
- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference anything under
    `~/Documents/GitHub/Eta_Scripts/`, nMAP, TJ's thesis code or `nPersistentOTS.py`, or ask a seat
    or tool to.
  - **DO NOT** read, search or reference Sella's or ASE's source (installed or online), or any NEB,
    IDPP or Lanczos implementation. Build from the papers in §5.15 only.
- **Dependencies.** **DO NOT** add a dependency of any kind. No copyleft anywhere: the licence
  gate is a release gate.
- **No Hessian in B0.**
  - **DO NOT** let B0 call `Objective.at(…, hessian=True)`, call `objective.calculator` directly,
    or form a finite-difference Hessian.
  - B0 tests use a calculator that raises on `hessian=True` (F21).
- **Existing modules.**
  - **DO NOT** edit `prfo.py`, `irc.py`, `minimize.py`, `objective.py`, `types.py`, or anything in
    `probe/`, `scan/`, `coords/` or `calculators/`.
  - **DO NOT** add values to `minimize.STOP_REASONS`.
- **Tests and data.**
  - **DO NOT** write to `tests/fixtures/`. The AC2 geometries live in `tests/data/diels_alder/`.
  - **DO NOT** let a test run RDKit to build geometry (only to re-derive bonds), or write outside
    `tmp_path`.
- **Hosts.** **DO NOT** run a host job or an external calculator, or mark a new test for a host.
- **AC pins.**
  - **DO NOT** change an AC seed, threshold or tolerance to make a test pass. A measured miss goes
    to the lead, and through the lead to TJ (F11).
  - **DO NOT** assert where the own-saddle rate lands. Print it.
- **Eta.** Eta is read-only.

## 7. Risks & Mitigation
- **R1, MB random starts** do not all reach their own saddle, for any method.
  - **Mitigation:** Q1-A's reading, measured on B0 (P3, P4) with fixed seeds and a calibration test.
  - **Settled:** TJ chose A (§2.2).
- **R2, AC2's premise depends on the atom map** (P2r: the all-CH2-reversed map overlaps at 0.44–0.54 Å
  at all 31 seeds; single-CH2 swaps are bimodal; the conformer is effectively seed-independent).
  - **Mitigation:** the pinned recipe and seed, the recorded provenance, and the builder's
    stop-and-report rule.
- **R3, two HVP paths for one quantity** (TJ's Q3-C). They agree only to O(ε²), about 2e-6, so a Lanczos run that mixes
  them sees a slightly inconsistent operator.
  - **Mitigation:** the path is logged per product, fallbacks are counted per run, and the agreement
    within 1e-5 is tested (slice 04, 9(a)).
- **R4, the HVP noise floor on real calculators (F14).** Gradient noise σ ≈ 1e-6 Eh/Å gives
  σ/ε ≈ 1e-2 in the HVP, above `LANCZOS_TOL_ABS`.
  - **Effect:** Lanczos would hit its cap each step and the θ₁ sign near an inflection would be
    noise.
  - **Status:** a known limit of v0.4.0. ε and the tolerance are arguments, and the tuning is the
    v0.9.3 benchmark's.
- **R5, k_spring 0.1 Eh/Å² may be a unit slip** (Q4).
  - **Impact:** AC3 passes with either value (P1), and the default is one constant.
- **R6, the P-RFO fails from some exactly collinear H3 starts** far from the saddle (red team
  F4 table).
  - **Pre-existing and out of scope.** B1 is safe because the converged climbing image lands
    ≤ 7e-3 Å from the saddle (P1), and AC3 asserts the band converged.
  - **Who is exposed:** a caller handing the P-RFO a far collinear start, such as v0.6.0's router.
    Noted to the lead.
- **R7, a non-converged band** is handed to the P-RFO, which may report `converged=True` at a
  minimum.
  - **Mitigation:** the IRC runs and gives `irc_verified=False`. The docstring says a verified TS
    needs both flags, and `diagnostics["neb"]` records the band's reason.
- **R8, the independent-image IDPP path flips a CH2 hydrogen** between two adjacent images (ratio
  7.40 nearest, 8.56 swapped; one gap of about 0.9 Å RMSD among gaps of about 0.09 Å; P2r).
  - **Guard:** 8.5 / 10.5 in AC2, as a regression guard only; the CI-NEB relaxes the band.
  - **Settled by R3 (TJ's Q5-A):** B1 seeds with the band, which is smooth where it converges
    (ratio 1.53 on the nearest fixture). The per-image path, with its flip, is used only on band
    non-convergence, and that is logged.
- **R9, B0 at saddle 1 of MB loses 16 % of starts to `min_trust_radius`** (P3). It is reported,
  not fixed. That is the trust rule's behaviour, shared with the P-RFO.

## 8. Success Metrics
1. **AC1 (B0, Müller-Brown; TJ's Q1-A).** In 40 seeded runs (§5.8), starting within radius 0.4 (unitless):
   - every run has `n_hess_calls == 0`;
   - no run reports `converged=True` farther than 1e-3 from both tabulated saddles;
   - ≥ 30 of 40 converge to a saddle;
   - both saddles are reached;
   - the own-saddle count is printed.

   The calibration (200 per saddle) asserts ≥ 75 % and 0 elsewhere.
2. **AC2 (IDPP, Diels-Alder; Q2-A).** On the committed fixture, K = 9:
   - **swapped map:** the linear path's minimum non-bonded distance is < 1.2 Å on some interior
     image, and every IDPP interior image has every non-bonded distance > 1.2 Å;
   - **nearest map:** every IDPP interior image is > 1.2 Å;
   - all IDPP images converged, and `max_adjacent_rmsd_ratio` ≤ 8.5 (nearest) and ≤ 10.5 (swapped),
     as regression guards, not a smoothness claim;
   - the swapped map is all four CH2 pairs reversed (R1). The test docstrings say AC2 proves no
     collision only, not that the path is chemically sensible or smooth;
   - zero calculator calls (no calculator exists in the call).
3. **AC3 (B1, LEPS).** From the two relaxed minima, `find_ts_b1` gives:
   - `diagnostics["neb"]["converged"]` and the climbing image within 0.02 Å of the saddle on both
     bonds;
   - `converged`, with both bonds within 5e-3 Å of `LEPS_SADDLE_R_ANG` and the angle > 178°;
   - `irc_verified`, with the two ends on opposite sides (one keeps A–B ≈ 0.742 Å with C > 1.5 Å
     away, the other the mirror);
   - an imaginary frequency in [−1700, −1450] cm⁻¹.
4. **The mechanics:** US-001..US-004, US-006, US-008 and US-011 pass. The band rate test prints its `IDPPband` lines.
5. **The release gate** (§5.11) passes at the release commit.

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.4.0.1 | slices/01-idpp | Create neb_idpp.py with kabsch_align and IDPPInterpolator: the Smidstrup 2014 IDPP objective minimised independently per image by L-BFGS-B with zero calculator calls, returning IDPPPath with per-image convergence and a continuity ratio, proven by mechanics tests. |
| OPR.0.4.0.2 | slices/02-ac2-diels-alder | Commit a seeded RDKit generator and its Diels-Alder fixture (nearest-H map, and the swapped map with all four CH2 pairs reversed) and prove AC2 (TJ: Q2-A): linear interpolation overlaps below 1.2 A on the swapped map while every IDPP image stays above 1.2 A on both maps; collision-free only, with a ratio regression guard (replan R1). |
| OPR.0.4.0.3 | slices/03-ci-neb-b1 | Add ClimbingImageNEB (improved tangent, FIRE, 2-norm climbing switch, worker-built objectives on serial/thread/process), NEBResult and find_ts_b1 (band IDPP seed with per-image fallback via idpp_seed, CI-NEB, unchanged P-RFO and IRC), export the B1 names, and prove AC3 on LEPS from the collinear minima. |
| OPR.0.4.0.4 | slices/04-b0-lanczos | Create lanczos.py with lanczos_lowest and GeodesicLanczosRFO (B0): Hessian-free Lanczos lowest pair from internal-first finite-difference HVPs with a per-product Cartesian fallback (TJ: Q3-C; replan R2), projected-replacement model, P-RFO step, honest verdicts and a Lanczos-sign guard with rollback, proven by Lanczos, HVP, bath and verdict tests. |
| OPR.0.4.0.5 | slices/05-ac1-mb | Add AC1 (TJ: Q1-A): B0 from 20 seeded random starts (radius 0.4, unitless) per Muller-Brown saddle with zero Hessian calls, no convergence away from a saddle, at least 30 of 40 reaching a saddle and both reached, plus a 200-per-saddle calibration test. |
| OPR.0.4.0.6 | slices/06-idpp-band | Add band IDPP (Smidstrup 2014: images relaxed together on V_IDPP with NEB forces, springs and FIRE) and idpp_seed (band default, per-image fallback on non-convergence, path logged) to neb_idpp.py, with a test that measures the band's non-convergence rate on the committed Diels-Alder pair (TJ: Q5-A; replan R3). |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
