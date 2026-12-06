---
id: OPR.0.3.0
mission: release-0.3.0
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope mission create)"
created: "2026-12-06"
intent: "Add Subspace2NProber, a parallel rigid (A3) and relaxed (A4) \u00b1\u03b4 central-difference probe over N active internal primitives that assembles the N\u00d7N active-subspace Hessian, guards against rotamer slip, and branches to a direct P-RFO jump or a v0.2.0 bracketed bisection scan along v_min."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: [ADR-0005, ADR-0006, ADR-0007, ADR-0008, ADR-0011, ADR-0013, ADR-0016, ADR-0017, ADR-0018, ADR-0019]
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.3.0, Parallel 2N Active-Subspace Hessian Probing

## Intent

Add `Subspace2NProber`, a parallel rigid (A3) and relaxed (A4) ±δ central-difference probe over N active internal primitives. It assembles the N×N active-subspace Hessian, guards against rotamer slip, and branches to a direct P-RFO jump or a v0.2.0 bracketed bisection scan along `v_min`. AC1 runs on GFN2-xTB as a release gate.

> **How to read this mission.**
> - **Author.** Written by `spec-resolve@ts-hacf` (stage row `qitem-20261206001640-4db2aedb`,
>   model `claude-opus-5-5`). It hardens the architect's draft against all 10 red-team findings.
> - **§5 is the design annex.** Every slice is compiled from it. A builder who finds a slice silent
>   on a point reads §5.
> - **Findings.** Each one's decision is in §2.3, keyed `F1`–`F10`.
> - **Prototype.** Resolve's throwaway prototype and its numbers are in
>   `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/` (`EVIDENCE.md`), summarised in §5.11. The drafts
>   are preserved beside it.
> - **The release gate.** AC1's release-gate step is in §5.10, verbatim. The lead runs it at release.

## 1. Introduction & Goals

**Problem.** A single-coordinate scan picks one bond and climbs along it. When the reaction
coordinate is a coupled motion, such as one bond forming while another breaks in an S_N2 reaction,
that scan climbs the wrong ridge or climbs the right one slowly. The v0.2.0 scanner already takes a
multi-primitive direction; something has to choose it. TJ (`~/.hacf/ts-hacf/inputs/v0.3.0/tj-probing-descriptions.md`):

> "do some calculations modulating the x, y, z coordinates of each atom in that transition state
> active atom set, and determining which direction moving every atom in increasing bond distance,
> decreasing bond distance, angle dihedral moves the structure uphill. So it could be a 2N
> calculation where n is the number of atoms or the number of bonds or the number of angles
> involved. It gets a little confusing on ringed transition states"

**Solution.** `Subspace2NProber` (`src/eta_tsopt/probe/subspace_2n.py`), following
`docs/handoff/v0.3.0.md` ("the handoff"):
1. **Stencil.** ±δ_i on each of the N active primitives gives 2N tasks, each seeded by `enforce` (§5.2).
2. **Evaluation.**
   - `rigid` (A3): one gradient per seed.
   - `relaxed` (A4): a `GeodesicMinimizer` with the active primitives frozen, to a δ-scaled `fmax`
     (§5.3), then one gradient at the relaxed point.
   - Either mode runs serially, on threads or on processes.
3. **Continuity guard** (`relaxed` only). A slipped pair is re-run from x0 at δ/2, at most 3 times (§5.5).
4. **Assembly.**
   - **Projection.** The relaxed mode fits the active rows, `g_A = (B_Aᵀ)⁺ g_x`, and the rigid mode
     takes the handoff's `[(B⁺)ᵀ g_x]_A` (§5.4).
   - **Hessian.** Central differences give the symmetrised `H_active`. `eigh` gives `λ`, `V` and
     `v_min`, the last with a tie-safe sign.
   - **Noise.** A noise bound and a decision margin are reported.
5. **Decision.** `prfo_jump` (Case A), `scan` (Case B) or `higher_order` (TJ Q3 A). `run()` acts on
   it (§5.6, §5.7).

**Audience.**
- v0.5.0 hands its projected seed to the prober.
- v0.6.0's router runs `probe()` as Tier 2 and decides `higher_order`.
- v0.9.0 reads the per-task call counts, and v0.9.2 benchmarks A3 against A4.
- eta-rxncat uses the prober as a library.

## 2. Confidence Mandate

**Score: 9/10.** Every red-team finding has a decision (§2.3). The numbers the slices pin were
prototyped (§5.11):
- the LEPS and chain value tests;
- the AC3 constants;
- AC2's two starts;
- AC1 on GFN2-xTB through the host queue: the pinned start, `v_min` within 1e-6° of (1, −1)/√2,
  and every relaxation converging at the δ-scaled `fmax`.

**What holds it below 10.**
- Q4 is answered (§2.2): TJ, 12-06 ~00:35Z: **"A: as handoff, known limit (Rec)"** (relay `qitem-20261206005741-d6a059a6`). Case B is built as the handoff says, and the LEPS shoulder
  limit is recorded for the v0.9.2 benchmark.
- The prototype is not the shipped code.

Questions needed to reach 10: none open.

### 2.1 The person's decisions (binding for this mission; quoted)

| # | Decision (verbatim) | Row | Compiled here as |
|---|---|---|---|
| Start | "Yes, tortillas I wanna start the 0.3.0 work now and continue to work on it while I'm away." ("tortillas" is a dictation slip) | advisor `qitem-20261205235510-00a8fb37f28a42ca` | this mission; scope = the handoff |
| Q1 | **"A: chosen coordinates (Rec)"**. The relay adds: "N = the active internal coordinates the caller picks, as in the handoff; the ring projection is per draft §5.4. Atom ±x/y/z is left out of v0.3.0." (The last two sentences are the advisor's relay text, not TJ's quote.) | relay `qitem-20261206000644-574fbda2` (question `qitem-20261206000102-9de0e2054bfe3a4a`) | §3, §5.2; projection §5.4 |
| Q2 | **"B: SN2 on GFN2 only"** (not the recommended option). The relay adds: "AC1 runs on Cl⁻ + CH₃Cl at GFN2-xTB … xtb must be present for the acceptance run. Keep the fast unit suite light by marking AC1 as its own test that the release gate requires. Run it through the host queue (tier 1, behind eta). If that conflicts with an existing rule … flag it back rather than quietly adding LEPS." | relay `qitem-20261206000645-dc7b28e6` (question `qitem-20261206000103-85e18665cf5938ce`) | US-011, §5.10 (F1); no LEPS in AC1 |
| Q3 | **"A: report, router decides (Rec)"** | relay `qitem-20261206000645-7dd57fed` (question `qitem-20261206000105-2d8940055820e686`) | US-007 `higher_order`; `run()` takes no branch |
| v0.2.0 Q1–Q7 | binding on the scanner Case B calls | `qitem-20261205151733-fe48c1ae` | composed, unchanged |

**No conflict to flag back on Q2.** AC1 sits outside `tests/unit`, so the light-unit-suite rule
holds. LEPS and a test-local chain carry the *mechanics and value* tests (§5.9). They are not AC1,
and AC1 stays GFN2 alone.

**Told, not asked.** Under F4, the handoff's relaxed-mode projection was replaced. TJ was told on
`update-for-tj` row `qitem-20261206002432-c140d5b7a2fc96bb` (no answer needed).

### 2.2 Questions raised at resolve

| Q | Decision | Row | Status | Gates |
|---|---|---|---|---|
| Q4 | Case B on LEPS scans along the shoulder's softest mode into the H–H wall (§5.11 P5). **A (Rec):** build Case B as the handoff says, test its mechanics, and leave the direction to the v0.9.2 benchmark. **B:** re-probe at the scan's best point and jump. **C:** scan toward the product target when given. | `qitem-20261206002434-cf2661c06d1518e2` (via `advisor-lead@kernel`) | **ANSWERED: A.** TJ, 12-06 ~00:35Z: **"A: as handoff, known limit (Rec)"** (relay `qitem-20261206005741-d6a059a6`). Test the mechanics; record the LEPS shoulder limit for v0.9.2. | Nothing. |

### 2.3 Red-team findings: decision per finding

All 10 are **resolved**. None is accepted as a standing risk, and none is out of scope. Part B
(per-section analysis) is folded in where it raised a point, as the last column shows.

| F | Sev | Decision | Where |
|---|---|---|---|
| F1 | high | **Resolved.** AC1 is `tests/acceptance/test_ac1_sn2_xtb.py`, marker `acceptance_xtb` (registered in `pyproject.toml`). <br>• With `ETA_TSOPT_REQUIRE_XTB=1`, a missing xtb is `pytest.fail`; without it, the test skips. <br>• xtb is found through `ETA_TSOPT_XTB`, which the gate command sets to the shared 6.8.0 install (read-only use). <br>• The gate is one host-queue command (§5.10). Its evidence is the pytest line `tests/acceptance/test_ac1_sn2_xtb.py::test_ac1_sn2_gfn2 PASSED`, the summary `1 passed` with no `skipped`, the `AC1 …` evidence line (xtb version and angle) and `exit: 0`. <br>• It is recorded twice: as slice 04's qa proof, and by the lead at release. <br>• Part B §6: "DO NOT report AC1 as passed from a run in which it skipped" is in §6. | US-011, §5.10, slice 04 |
| F2 | high | **Resolved: (a), (b), (c) and (d) all taken.** <br>• (d) The probe's relaxations default to `FMAX_PROBE = FMAX_SCAN / 10` (≈ 7.35e-6 Eh/Å), set by prototype (§5.11 P2, P6). <br>• (a) Each pair relaxes to `fmax · δ_i / δ_i⁰`, so a halved δ halves `fmax` and a retry row's noise does not grow. <br>• (b) `diagnostics["noise_estimate"]` and `diagnostics["decision_margin"] = |λ_min + t| / noise_estimate` are reported (§5.4). <br>• (c) Every branch test point has `decision_margin ≥ 10`. <br>• The draft's §7 claim is corrected. <br>TJ's 1e-3 and δ are unchanged. | §5.3, §5.4, US-003, US-006 |
| F3 | high | **Resolved.** Two shipped value tests (§5.9): <br>• LEPS at the asymmetric collinear point (0.95, 0.85), rigid, against the reference r-Hessian, max error ≤ 6e-3 at δ = 0.03 and an O(δ²) ratio check. <br>• The test-local 5-carbon chain, relaxed, against the exact Schur complement, max error ≤ 1e-4. <br>AC3's tolerance is pinned (0.02). Both run in `tests/unit` on cheap surfaces, so AC1 is untouched. | US-015, US-016 |
| F4 | medium | **Resolved: active rows are the relaxed default.** <br>• `relaxed` uses `(B_Aᵀ)⁺ g_x`, and `rigid` uses the handoff's `[(B⁺)ᵀ g_x]_A`. <br>• Every task records both values, with the field semantics fixed in §5.8. <br>• Measured: the handoff formula is 2.8e-2 Eh/Å² off the exact answer on the chain, and 13–17% low on AC1's GFN2 system. <br>• TJ was told on an update row (§2.1). | §5.4 |
| F5 | medium | **Resolved: re-evaluate.** Each relaxed endpoint, and the relaxed x0, gets one more gradient call, booked to that task (x0's to `diagnostics["x0_grad_calls"]`). <br>• Relaxed: `n_grad_calls = x0_grad_calls + Σ task.n_grad_calls`, with `task.n_grad_calls` = its relaxation's calls + 1, and `x0_grad_calls` = the pre-relax calls + 1 (1 when `pre_relax=False`). <br>• Rigid: exactly 2N + 1. <br>• `process` children return their counts in the task. | §5.3, US-002, US-003, US-014 |
| F6 | medium | **Resolved.** The handoff's literal `λ₂ > 0` stays. `diagnostics["lambda_2_within_threshold"]` is True when N ≥ 2 and −t < λ₂ ≤ 0, so the router can tell noise from a true higher-order region. | US-007 |
| F7 | medium | **Resolved.** <br>• (a) Each side's RMSD to x0 is a second trigger, alongside the pair RMSD. <br>• (c) AC3 now has 3 non-collinear active atoms, so it runs the Kabsch primary path; the fallback runs on LEPS. <br>• (b) The ring weakness is in §7, and its tuning is v0.9.x's. <br>• (d) AC1 reports `no_heavy_spectators`. <br>TJ's 0.25 Å is unchanged. | §5.5, US-005, US-013 |
| F8 | low | **Resolved.** The sign of `v_min` is fixed on the lowest index k with `|v_k| ≥ max|v| − 1e-8`, which is made positive. At AC1's symmetric point this gives (1, −1)/√2 exactly. | US-006 |
| F9 | low | **Resolved.** <br>• The jump is rescaled by `0.15 / disp` at most `MAX_JUMP_RESCALES = 5` times. If it is still above 0.15 Å × (1 + 1e-9), `run()` returns outcome `jump_failed` with no P-RFO. <br>• `initial_mode = pinv(B_A(x_jump)) · v_min`, from a fresh `GeodesicInternals` built at the jump point. | §5.7, US-009 |
| F10 | low | **Resolved.** <br>• `pre_relax=True` is labelled a [resolve] choice: the active-row projection equals λ only at a constrained minimum. <br>• The `process` executor uses the `spawn` context. <br>• `acceptance_xtb` is registered. <br>• US-003's stop on one unconverged relaxation is labelled (ADR-0008, ADR-0019). | §5.3, §5.10 |

### 2.4 Replan log

| R | Date | Change | Why |
|---|---|---|---|
| R1 | 2026-12-06 | Slice 02-slip-guard (OPR.0.3.0.2), US-005 "Fallback" and §5.5: collinear means rank ≤ 1. The fit set falls back to all atoms when there are fewer than 3 active atoms, or when the **second-largest** singular value of the active atoms' centred coordinates at x0 is < 1e-6 Å (was: the smallest). Planar, non-collinear active sets of any size ≥ 3 keep the active-atom Kabsch fit, which is well defined for a proper rotation. One proof case added (slice 02 mini-requirement 4d: a planar 4-atom active set keeps `"active_atoms"`, a collinear 3-atom set gives `"all_atoms"`). No pin or tolerance changes; slice 01 (audited) and slices 03–04 unchanged. | Builder question (row qitem-20261206015511-c3d944591f317325): three centred points always lie in a plane, so the smallest singular value is 0 for any 3 atoms (AC3's start: [1.732, 0.707, 0.0]). Read literally, every 3-atom active set fell back and AC3's `slip_alignment == "active_atoms"` could not pass. The spec's own word "(collinear)" is the intent. The lead's ruling A (row qitem-20261206015547-37e39e89; mechanical, not scope). A spec defect found in execute; slice 02 was not stopped. |
| R2 | 2026-12-06 | Slice 02-slip-guard (OPR.0.3.0.2), proof contract: "slice 01's `tests/unit/test_subspace_2n.py` still passes unchanged" is dropped. Slice 02 may make exactly three edits to that file and nothing else in it: in `test_record_rebuilds_the_hessian_and_is_read_only`, `spectator_rmsd == ((0.0,) * 3, (0.0,) * 3)` and `slip_alignment == "no_heavy_spectators"`; `test_without_pre_relax` passes `slip_rmsd=np.inf`. The file joins slice 02's `hacf_touches`. §5.3 and §7: with `pre_relax=False` the caller must pass a relaxed x0, or the guard stops the probe with `rotamer_slip_unresolved`. The guard is unchanged; no pin or tolerance changes; slices 03–04 unchanged. Slice 01 (audited) is not re-opened: its test file is edited under slice 02's touches. | Builder question (row qitem-20261206021151-adbfe7fed21387bb): slice 01's two asserts held the pre-guard placeholders (`(None, None)`, `"not_applicable"`), which US-005 and mini-requirement 4b contradict on relaxed LEPS. `test_without_pre_relax` uses an unrelaxed x0; + and − agree, but both sit 0.645 Å from x0, so the x0 trigger stops it. Not a slip, and halving δ cannot fix it. The lead's ruling A (row qitem-20261206021226-19fee5f1; mechanical). Option B, x0 triggers only when the probe pre-relaxed, is rejected: it weakens F7a for callers who pass their own relaxed x0. |

## 3. Scope

### 3.1 In scope
- **The package.** `src/eta_tsopt/probe/` holds `__init__.py` and `subspace_2n.py`; a private
  helper module is allowed. The ledger node is `probe` (Module, parent `eta_tsopt`). It composes
  `scanner`, `saddle_search`, `minimizer`, `coordinates`, `calculators_core` and `core_contract`,
  and changes none of them.
- **The classes.** `Subspace2NProber` with `mode="rigid"` (A3) and `mode="relaxed"` (A4), plus
  `ProbeTask`, `ProbeResult` and `ProbeRun` (§5.8).
- **Executors.** `serial`, `thread` and `process` (spawn context).
- **The rotamer-slip guard** (relaxed only).
- **Projection, assembly, spectrum, decision and noise diagnostics.**
- **The branch.** `run()` covers Case A (a jump, then `GeodesicPRFOOptimizer`) and Case B
  (`BracketedBisectionScanner`, then `GeodesicPRFOOptimizer`).
- **Tests.**
  - Unit tests in `tests/unit/test_subspace_2n*.py`, with test-local surfaces in
    `tests/unit/probe_surfaces.py`.
  - AC1 in `tests/acceptance/test_ac1_sn2_xtb.py`, with the `acceptance_xtb` marker in
    `pyproject.toml`.

### 3.2 Out of scope
- **Per-atom Cartesian probing** (Q1 A).
- **Choosing the active primitives,** the Tier 1 gate and the router (v0.5.0, v0.6.0).
- **Feeding `H_active` into P-RFO's Hessian** (v0.4.0). P-RFO takes only `initial_mode`.
- **Telemetry and the benchmark** (v0.9.0, v0.9.2), and tuning δ, 0.25 Å or 1e-3 (v0.9.x).
- **Mass-scaled δ** (§5.2).
- **Pool sizing for the host.** The caller passes `max_workers`.
- **UMA under `thread`.** It is not claimed.
- **Any change to the composed classes:** `GeodesicMinimizer`, `GeodesicPRFOOptimizer`,
  `GeodesicInternals`, `BracketedBisectionScanner`, `RidgeScan`, `compute_step_cutoff`,
  `Objective` and every calculator. A needed change there is a replan.
- **Linear-bend primitives as actives** (`ValueError`), and Müller-Brown (one atom, no internal
  primitive).
- **Changing Case B's direction rule** (TJ Q4: "A: as handoff, known limit (Rec)").
- **README, CHANGELOG and ROADMAP** (the scribe's, at release).

## 4. User Stories (Atomic)

| ID | Story | Acceptance criteria | Slice |
|---|---|---|---|
| US-001 | Stencil | 2N tasks, ordered i = 0..N−1, s = +1 then −1. δ_i defaults to 0.03 Å (bond) or 0.05 rad (angle, dihedral); a per-primitive override must be finite and > 0. Seeds are `enforce(x0, range(N), q0_A + s·δ_i·e_i)` on a `GeodesicInternals(symbols, active_primitives=active)` built at x0. Dihedral targets wrap into (−π, π]. An angle target outside (0°, 175°], an angle above 175° at q0, a linear bend, a duplicate primitive, a bad kind or atom index, or N = 0 raises `ValueError` before any evaluation. | 01 |
| US-002 | `rigid` (A3) | One gradient per seed plus one at x0, with no relaxation and no pre-relax: exactly 2N + 1 gradient calls and 0 Hessian calls. The projection is the handoff's (§5.4). | 01 |
| US-003 | `relaxed` (A4) | **Pre-relax.** With `pre_relax=True` (the default, a [resolve] choice), x0 is relaxed with the actives frozen to `fmax`. <br>**Tasks.** Each task runs `GeodesicMinimizer(coords, fmax=fmax·δ_i/δ_i⁰, max_steps=max_relax_steps, frozen_primitive_indices=range(N))` from its seed, on a `GeodesicInternals` of its own, then one gradient at the result (F5). <br>**Stops.** A relaxation that does not converge stops the probe with `relaxation_failed` (US-008). | 01 |
| US-004 | Executors | `executor` is one of `serial`, `thread` or `process`. `max_workers` is an int ≥ 1, and it is required for `thread` and `process`. <br>Each task gets its own `Objective(calculator, template)` and coordinates. Results are assembled by `(i, s, round)`. <br>On LEPS, `serial`, `thread` and `process` give a bit-identical `H_active`. `process` uses `multiprocessing.get_context("spawn")`. <br>An unpicklable calculator or template under `process` raises `ValueError` before any evaluation. | 01 |
| US-005 | Slip guard | Relaxed only (§5.5). Per pair, the trigger is `max(RMSD(x−, x+), RMSD(x+, x0), RMSD(x−, x0)) > slip_rmsd`. RMSD is taken over the heavy spectators after a proper Kabsch fit on the active atoms, with the all-atom fallback. <br>A slip sets `rotamer_slip_detected` and halves δ_i, which halves that pair's `fmax`. The pair re-runs from x0 in the next round. <br>If it still slips after `max_slip_halvings` (3), the probe stops with `converged=False`, `stop_reason="rotamer_slip_unresolved"`. Each pair's slip count, final δ_i and RMSDs are reported. | 02 |
| US-006 | Assembly | **Gradients.** `g0` = the active gradient at (relaxed) x0. <br>**Hessian.** `H_raw[i, :] = (g_A(x_i+) − g_A(x_i−)) / (2 δ_i)`, using the final round. `H_active = ½(H_raw + H_rawᵀ)`. `eigh` gives the ascending eigenvalues. <br>**Sign.** The sign of `v_min` follows F8. <br>**Reported.** `hessian_asymmetry` (Frobenius ratio), `noise_estimate` and `decision_margin` (§5.4). | 01 |
| US-007 | Decision | `decision` is one of `prfo_jump`, `scan` or `higher_order`. Case A: `λ_min < −t` and (N = 1 or `λ₂ > 0`). Case B: `λ_min ≥ −t`. Otherwise `higher_order`. t = `negative_curvature_threshold` (1e-3). `lambda_2_within_threshold` follows F6. A probe that did not converge has `decision=None`. | 01 |
| US-008 | Failures return | A `CalculatorError` gives `calculator_error`, a `CoordinateError` gives `coordinate_error`, a non-converged relaxation gives `relaxation_failed`, a non-finite gradient or energy gives `calculator_error`, and an unresolved slip gives `rotamer_slip_unresolved`. Each one returns `ProbeResult(converged=False, …)` with every finished task kept and `diagnostics["error"]` and `["failed_task"]` set. Bad arguments raise `ValueError`. Anything else propagates. | 01 (02 adds the slip reason) |
| US-009 | `run()`: Case A | **Step.** The subspace P-RFO step `_prfo_step(λ, V, g0, 0)` from `eta_tsopt.opt.prfo` is applied by `step_cartesian(x0, dq, mask=range(N))`. It is rescaled so the Cartesian displacement norm is ≤ 0.15 Å (F9). <br>**Search.** Then `GeodesicPRFOOptimizer(GeodesicInternals(symbols), initial_mode=pinv(B_A(x_jump))·v_min, **prfo_kwargs)` runs from x_jump. <br>**Result.** `ProbeRun.scan is None`, and `outcome="ts_search_ran"` (or `"jump_failed"`). | 03 |
| US-010 | `run()`: Case B | **Direction.** `σ·v_min` (§5.7). <br>**Scan.** `scanner.scan(Objective(…), probe.x0_coords, active, direction, masses=masses, k_eff=max(|λ_min|, 1e-3))`. <br>**Search.** When the scan converges, P-RFO runs from `best_coords` with `initial_mode = pinv(B_A(best))·direction`. Otherwise `ts is None` and `outcome="scan_not_converged"`. <br>Tested on its mechanics (Q4). | 03 |
| US-011 | AC1 (TJ Q2 B) | **Setup.** Cl⁻ + CH₃Cl, charge −1, singlet, `XTBCliCalculator()` (GFN2). `relaxed`, defaults, active bonds (C, Cl1) and (C, Cl2), from the pinned start (§5.9). <br>**Assert.** `converged`, `decision == "prfo_jump"`, and `v_min` within 5° of (1, −1)/√2 up to sign. <br>**Gate.** Outside `tests/unit`, marker `acceptance_xtb`. It fails, never skips, when `ETA_TSOPT_REQUIRE_XTB=1` and xtb is missing. It runs through the host queue at release (§5.10). | 04 |
| US-012 | AC2 | LEPS, relaxed, from (0.90, 0.93) and from (0.925613, 0.905613), both collinear. <br>**Assert.** `decision == "prfo_jump"`, `decision_margin ≥ 10` and `ProbeRun.scan is None`. P-RFO converges with both bonds within 0.02 Å of 0.915613 (ADR-0011). | 03 |
| US-013 | AC3 | On the AC3 surface (§5.9): <br>• in round 0, pair 1 slips (pair RMSD > 0.25 Å) and pair 0 does not; <br>• one halving clears it (`slip_counts == (0, 1)`, `deltas == (0.03, 0.015)`); <br>• `converged`, `rotamer_slip_detected` is True, and `diagnostics["slip_alignment"] == "active_atoms"`; <br>• `H_active` is within 0.02 (max abs) of the analytic Schur value. | 02 |
| US-014 | The record | `ProbeResult` carries §5.8. A caller can rebuild `H_active` from the tasks without re-running anything (tested). | 01 |
| US-015 | Value test, LEPS (F3) | At the collinear point (0.95, 0.85), rigid: <br>• max\|H_active − H_ref\| ≤ 6e-3 at δ = 0.03 (prototype 3.87e-3); <br>• the error at 0.03 over the error at 0.015 is in [3.0, 5.0] (prototype 4.0); <br>• the `v_min` angle to the reference is ≤ 0.5°. <br>H_ref is the central difference (h = 1e-6) of the analytic collinear gradient in (r_AB, r_BC). | 01 |
| US-016 | Value test, chain (F3, F4) | On the chain surface (§5.9), relaxed, defaults: <br>• max\|H_active − Schur\| ≤ 1e-4 (prototype 1.8e-6); <br>• the matrix built from `g_active_full_pinv` differs from Schur by ≥ 1e-2 (prototype 2.8e-2), which documents F4; <br>• the rigid mode differs from Schur by ≥ 1e-2 (prototype 2.5e-2). | 01 |

## 5. Technical Specifications

### 5.0 Blast radius (measured)
**The read.** `python3 .agents/scripts/hyper_ledger.py impact --nodes scanner,saddle_search,minimizer,coordinates`
gives `["coordinates","minimizer","saddle_search","scanner"]`. Adding `calculators_core,core_contract`
also gives `external_calculators` and `licence_gate`.

**The new node.** The prober is a new leaf, `probe`, created by resolve with
`hyper_ledger.py ensure-node --id probe --dimension Module --parent eta_tsopt`. Its edges and files
are the audit's to reconcile. No existing node changes.

```
probe/subspace_2n.py   constants, ProbeTask, ProbeResult, ProbeRun, Subspace2NProber
  ├─ coords   GeodesicInternals (enforce, step_cartesian, b_matrix, b_pinv, values, build)
  ├─ opt      GeodesicMinimizer, GeodesicPRFOOptimizer, _prfo_step, Objective, TRUST_RADIUS_MAX
  └─ scan     BracketedBisectionScanner, FMAX_SCAN
```

### 5.1 Units and conventions
- **Units.** Å, Eh and radians (ADR-0006).
- **Mixed active spaces.** 1 rad counts as 1 Å (v0.2.0 Q2, ADR-0017, provisional). The 1e-3
  threshold applies to the mixed spectrum as it is. `diagnostics["provisional_angle_rule"]` is True
  when an angle or dihedral is active.
- **Active rows.** The active primitives are rows 0..N−1 with weight 1 (ADR-0005/0014), so the
  weighted B's active rows are the raw ones.

### 5.2 The stencil (US-001)
- **Seeds.** A seed is `enforce` on the active rows from x0 [architect; red team C.2 sound]. It
  meets the targets to `ENFORCE_TOL`, so the nominal 2δ_i is the denominator. In rigid mode, A3
  therefore means "a minimal-norm active displacement" (docstring).
- **δ.** The defaults are 0.03 Å and 0.05 rad, not mass-scaled [architect]. The mass enters at Case B
  through the cutoff.
- **Seed failures.** A seed whose `enforce` raises `CoordinateError` stops the probe with
  `coordinate_error` (US-008).

### 5.3 Execution (US-002, US-003, US-004; F2, F5, F10)
- **Constants.** `FMAX_PROBE = FMAX_SCAN / 10` is the default `fmax`. Pair i relaxes to
  `fmax · δ_i / δ_i⁰`, where δ_i⁰ is the pair's starting δ (default or override). So round r of a
  retried pair uses `fmax / 2^r`.
  - Prototype: on xtb, relaxations converged down to 9.2e-7 Eh/Å at δ/8, in 26–27 calls.
  - A relaxation that cannot reach it ends `max_steps` and gives `relaxation_failed`, never a quiet
    H.
- **Pre-relax** (relaxed only; `pre_relax=True` by default, [resolve]). The active-row projection
  equals the adiabatic gradient only at a constrained minimum, so the default makes g0 meaningful.
  A caller with a pre-relaxed x0 may pass `False`. Under `pre_relax=False`, x0 is used as given, and
  `diagnostics["pre_relaxed"]` records which. The caller must pass a relaxed x0: the slip guard's
  x0 triggers (§5.5) still apply, and an unrelaxed x0 stops the probe with
  `rotamer_slip_unresolved` (replan R2).
- **Re-evaluation (F5).** After each relaxation, one `Objective.at(result.x)` call gives the
  gradient vector (`MinimizeResult` carries none). It is booked to the task, and x0's
  re-evaluation is booked to `x0_grad_calls`. Totals are as in F5. `n_hess_calls` is 0 in both
  modes.
- **Per-task ownership.** Each task builds its own `Objective(objective.calculator,
  objective.template)` and its own `GeodesicInternals`, and the calculator object is shared.
- **Process children.** A `process` child receives the calculator, template, symbols, active
  primitives, x0, targets and settings. It returns the finished `ProbeTask`, counts included.
- **Executors.**
  - The pool is created per round.
  - `thread`: `ThreadPoolExecutor(max_workers)`.
  - `process`: `ProcessPoolExecutor(max_workers, mp_context=multiprocessing.get_context("spawn"))`,
    with `pickle.dumps((objective.calculator, objective.template))` checked up front.
  - Results are keyed `(i, s, round)` and never by completion order.
- **Wall time.** The handoff's "equal to 1 constrained optimization" holds only under `thread`
  with ≥ 2N workers (docstring).
- **Failure in a round.** Under any executor, the probe stops at the first failed task in task
  order. Tasks already submitted finish, and every finished task is kept.

### 5.4 Projection, assembly and noise (US-006; F2, F4)
- **Projection.**
  - **`relaxed`:** `g_A = lstsq(B_A(x)ᵀ, g_x)`, where B_A = `coords.b_matrix(x)[:N]` on a
    `GeodesicInternals` built at x [F4].
  - **`rigid`:** the handoff's `(coords.b_pinv(x).T @ g_x)[:N]`.
  - **Recorded.** Both are recorded on every task, and on x0 (§5.8).
- **Assembly.** As in US-006, with the final round's δ_i in each row.
- **Noise.**
  - Relaxation term: `relax_noise = max_i (gmax(x_i+) + gmax(x_i−)) / (2 δ_i)`, where gmax is the
    relaxation's `gradient_max` (0 in rigid mode).
  - `asym_noise = max|H_raw − H_rawᵀ| / 2`.
  - `noise_estimate = max(relax_noise, asym_noise)`.
  - `decision_margin = |λ_min + t| / noise_estimate`, or `inf` when the noise is 0.
  - The prototype shows this bound is 4–50× above the measured error (§5.11 P2): conservative.
- **Not covered by the margin.** Truncation error is O(δ²) and deterministic: 4e-3 on stiff LEPS at
  δ = 0.03. It is a bias, not noise, and is not in the margin (§7).

### 5.5 The rotamer-slip guard (US-005; F7)
- **Atom sets.**
  - Active atoms: the union of the active primitives' atoms.
  - Spectators: every other atom.
  - Heavy: Z > 1, taken from the symbols.
- **Fit.** A proper Kabsch rotation (det +1) on the active atoms, centred on their centroid. The
  RMSD is over the heavy spectators, which are not refitted.
- **Fallback.** With fewer than 3 active atoms, or collinear ones (rank ≤ 1: the second-largest
  singular value of the centred active coordinates at x0 is < 1e-6 Å), the fit uses all atoms, and
  `diagnostics["slip_alignment"]="all_atoms"`. Otherwise it is `"active_atoms"`.
- **No heavy spectators.** The RMSD is 0, the guard passes, and `slip_alignment` is
  `"no_heavy_spectators"`.
- **Triggers.** Per pair: `RMSD(x−, x+)`, `RMSD(x+, x0)` and `RMSD(x−, x0)` (the last two catch
  a same-side slip, F7a). Any above `slip_rmsd` (0.25 Å) is a slip. All three are recorded.
- **Retry.**
  - A slipped pair re-runs both signs from x0 with fresh seeds at δ_i/2 and `fmax/2`, in round r + 1.
  - Pairs that did not slip are not re-run.
  - A slipped geometry never seeds a retry.
- **Cap.** At most `max_slip_halvings` (3) retries per pair. A pair still slipping after the last
  one stops the probe with `rotamer_slip_unresolved`.
- **Rigid mode:** no guard; `slip_alignment` is `"not_applicable"`.

### 5.6 The decision (US-007)
- **Rule.** Case A, Case B and `higher_order` are as in US-007, and the eigenvalues are ascending.
- **Where it lives.** `probe()` decides, and `run()` acts. Neither branches on a non-converged probe
  or on `higher_order` (Q3 A).

### 5.7 `run()` (US-009, US-010; F9)
- **Case A.**
  1. `dq = _prfo_step(λ, V, g0, 0)`; then `x_jump = step_cartesian(x0, pad(dq), mask=range(N)).x`,
     with `disp = ‖x_jump − x0‖₂`.
  2. While `disp > 0.15·(1 + 1e-9)` and there have been fewer than 5 rescales: `dq ← dq·0.15/disp`,
     step again.
  3. If it is still over, return `outcome="jump_failed"` with `detail` saying why. A
     `CoordinateError` is also `jump_failed`.
  4. Otherwise build a fresh `GeodesicInternals(symbols, active_primitives=active)` at `x_jump`,
     set `initial_mode = pinv(b_matrix(x_jump)[:N]) @ v_min`, and run
     `GeodesicPRFOOptimizer(GeodesicInternals(symbols), initial_mode=…, **prfo_kwargs)` on a fresh
     `Objective`.
- **Case B.**
  - `σ = sign(g0·v_min)` if `|g0·v_min| > 1e-4`. Otherwise `sign((q_A^product − q0_A)·v_min)`
    when `product_active_values` is given (dihedral differences wrapped), and +1 otherwise.
    The scanner's single restart with direction −1 (ADR-0018) covers a wrong guess.
  - `direction = σ·v_min`.
  - `scanner` defaults to `BracketedBisectionScanner()`. It scans from `probe.x0_coords` (the
    relaxed x0).
  - If the scan converged, P-RFO runs from `best_coords` with
    `initial_mode = pinv(B_A(best)) @ direction`. Otherwise `outcome="scan_not_converged"`.
- **No branch.** A non-converged probe gives `outcome="probe_not_converged"`, and `higher_order`
  gives `outcome="higher_order"`. Both return the probe only.
- **P-RFO after a branch** [architect; red team C.2 sound]. P-RFO runs after either branch.
  `prfo_kwargs` may not contain `initial_mode` or `coords` (`ValueError`). Its defaults are
  `GeodesicPRFOOptimizer`'s own.
- **Q4 (TJ: "A: as handoff, known limit (Rec)").** Case B is built as the handoff says, and its tests check mechanics, not the
  landing point.

### 5.8 Contracts

```python
DELTA_BOND_ANG = 0.03; DELTA_ANGULAR_RAD = 0.05; SLIP_RMSD_ANG = 0.25; MAX_SLIP_HALVINGS = 3
NEGATIVE_CURVATURE_THRESHOLD = 1e-3; ORIENTATION_TOL = 1e-4; MIN_K_EFF = 1e-3
FMAX_PROBE = FMAX_SCAN / 10; JUMP_TRUST_RADIUS_ANG = 0.15; MAX_JUMP_RESCALES = 5; V_MIN_TIE_TOL = 1e-8
PROBE_MODES = ("rigid", "relaxed"); PROBE_EXECUTORS = ("serial", "thread", "process")
PROBE_DECISIONS = ("prfo_jump", "scan", "higher_order")
PROBE_STOP_REASONS = ("converged", "relaxation_failed", "calculator_error", "coordinate_error",
                      "rotamer_slip_unresolved")
RUN_OUTCOMES = ("ts_search_ran", "jump_failed", "scan_not_converged", "higher_order",
                "probe_not_converged")

@dataclass(frozen=True)
class ProbeTask:
    index: int; sign: int; round: int; delta: float; fmax: float | None   # None in rigid mode
    target_active_values: tuple[float, ...]
    coords: NDArray[np.float64]                      # (3M,), read-only, the evaluated point
    energy_eh: float; gradient: NDArray[np.float64]  # Cartesian, Eh/Å
    g_active: NDArray[np.float64]                    # the one used in H (mode's projection)
    g_active_rows: NDArray[np.float64]               # (B_Aᵀ)⁺ g_x, always
    g_active_full_pinv: NDArray[np.float64]          # [(B⁺)ᵀ g_x]_A, always (the handoff's)
    relax_converged: bool | None; relax_gradient_max: float | None
    n_grad_calls: int; n_hess_calls: int

@dataclass(frozen=True)
class ProbeResult:
    converged: bool; stop_reason: str; mode: str; decision: str | None
    active_primitives: tuple[InternalPrimitive, ...]; q0_active_values: tuple[float, ...]
    x0_coords: NDArray[np.float64]; g0: NDArray[np.float64]          # g0 by the mode's projection
    h_active: NDArray[np.float64] | None; eigenvalues: NDArray[np.float64] | None
    eigenvectors: NDArray[np.float64] | None; v_min: NDArray[np.float64] | None
    deltas: tuple[float, ...]; rotamer_slip_detected: bool; slip_counts: tuple[int, ...]
    spectator_rmsd: tuple[tuple[float, float, float] | None, ...]   # per pair, final round: (pair, +/x0, −/x0)
    tasks: tuple[ProbeTask, ...]                                     # every round, in (round, i, s) order
    n_grad_calls: int; n_hess_calls: int; wall_time_sec: float
    diagnostics: dict[str, Any]

@dataclass(frozen=True)
class ProbeRun:
    probe: ProbeResult; outcome: str; detail: str | None
    scan: ScanResult | None; ts: TSResult | None; jump_coords: NDArray[np.float64] | None

Subspace2NProber(*, mode="relaxed", deltas=None, executor="serial", max_workers=None,
    pre_relax=True, fmax=FMAX_PROBE, max_relax_steps=200, slip_rmsd=0.25, max_slip_halvings=3,
    negative_curvature_threshold=1e-3)
  .probe(objective, x0, active_primitives, *, product_active_values=None) -> ProbeResult
  .run(objective, x0, active_primitives, *, product_active_values=None, masses=None,
       scanner=None, prfo_kwargs=None) -> ProbeRun
```
- **Diagnostics.**
  - Always: `mode`, `executor`, `max_workers`, `n_tasks`, `n_rounds`, `pre_relaxed`,
    `x0_grad_calls`, `slip_alignment`, `provisional_angle_rule`, `hessian_asymmetry`,
    `noise_estimate`, `decision_margin`, `lambda_2_within_threshold`, `fmax`, `ts_version`.
  - The last five are `None` when no H exists.
  - On failure: `error` and `failed_task` (`(i, s, round)`).
- **Exports.** `eta_tsopt.probe` exports the classes and constants. `product_active_values` is
  stored in `diagnostics` and used only by `run()`.

### 5.9 Test surfaces and AC pins
- **LEPS H3** (ADR-0011): `LEPSCalculator()`, `leps_state`, with active bonds (0, 1) and (1, 2).
  - Collinear `X(r1, r2) = [0,0,0, r1,0,0, r1+r2,0,0]`.
  - Mechanics, executor bit-identity, the US-015 value test, AC2, the Case B mechanics test (from
    v0.2.0's AC1 start, (0.80, 1.031226) at 150°, heavy masses (195.0, 35.45, 195.0)) and the
    guard's fallback path.
- **The chain** (`tests/unit/probe_surfaces.py`, test-local, never in `src/`). It has five C atoms,
  charge 0, singlet.
  - **Internals.** Nine `InternalPrimitive`s q = r01, r12, r23, r34, θ012, θ123, θ234, φ0123, φ1234.
    Their values and B rows come from a `GeodesicInternals(["C"]*5, active_primitives=q)` built at
    each x (rows 0..8, weight 1).
  - **Energy.** `E = ½ dᵀ K d`, with `d = q − q*` (dihedrals wrapped) and
    `q* = (1.5, 1.5, 1.5, 1.5, 109.5°, 109.5°, 109.5°, 1.0, −1.0)`.
  - **K.** `diag(0.30, 0.25, 0.30, 0.30, 0.10, 0.10, 0.10, 0.02, 0.02)` plus the symmetric
    couplings K[0,1] = 0.12, K[1,5] = 0.04, K[0,4] = 0.03, K[1,2] = 0.06, K[1,7] = 0.01,
    K[0,8] = 0.004.
  - **Gradient.** `B_qᵀ K d`. Forces are `−gradient × BOHR_ANGSTROM`, with `hessian=None`.
  - **x0.** A Z-matrix from q* with r23 + 0.05, θ123 + 0.1 and φ0123 + 0.3. Active r01, r12.
  - **Exact answer.** `Schur = K_AA − K_AS K_SS⁻¹ K_SA` = [[0.2902, 0.12], [0.12, 0.217]].
- **AC3** is the chain with the φ1234 row and column of K zeroed, plus
  `V0(u² − 1)² + c(r12 − 1.5)u`.
  - **Constants.** `u = (φ1234 − m)/w`, m = −0.5, w = 0.5 (wells at −1.0 and 0.0), V0 = 2e-4,
    c = 0.014.
  - **Start.** x0 is q* with φ1234 = −1.0. The actives are r01 and r12 (atoms 0, 1, 2, θ = 109.5°,
    so the primary Kabsch path runs), and the heavy spectators are atoms 3 and 4.
  - **Exact answer.** Schur on K′, which is K with the φ1234 row and column zeroed, then
    K′[8,8] = 8V0/w² and K′[1,8] = c/w.
  - **Prototype.** At δ = 0.03 pair 1 slips (1.169 Å); at 0.015 it clears (0.161 Å). After the
    halving, H = [[0.291, 0.12], [0.12, 0.0836]] against Schur [[0.291, 0.12], [0.12, 0.0945]].
- **AC1** (the pinned start, from §5.11 P6, as literals in the test).
  - **Atoms.** C (0, 0, 0), Cl (0, 0, −2.19), Cl (0, 0, 2.19), H (1.068604, 0, 0),
    H (−0.534302, 0.925438, 0), H (−0.534302, −0.925438, 0).
  - **System.** Charge −1, multiplicity 1, active bonds (0, 1) and (0, 2).
  - **Expected.** By symmetry `v_min` = ±(1, −1)/√2 (prototype 0.0°), λ = (−0.131, 0.322), so the
    decision is `prfo_jump`.
- **No xtb or UMA in `tests/unit`.**

### 5.10 The AC1 release gate (F1; TJ Q2 B), verbatim

**Run by:** the builder of slice 04 once, the auditor of slice 04 once (both recorded as proof), and
**the lead at release**, before the release verdict question. Run it from the project root, at the
release commit, on the feature branch or `main`:

```sh
cd /home/tjmustard/PROJECTS/eta-tsopt
LOG="$HOME/.hacf/ts-hacf/release/v0.3.0/ac1-gate-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
python3 /home/tjmustard/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v030-ac1-gfn2 --ram-mb 2048 --wait-s 21600 -- env ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=/home/tjmustard/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen pytest -m acceptance_xtb tests/acceptance/test_ac1_sn2_xtb.py -v -rA -p no:cacheprovider > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
grep -E "test_ac1_sn2_gfn2|AC1 |passed|skipped|failed|exit:" "$LOG"
```

- **How xtb is found.** `ETA_TSOPT_XTB` names the shared 6.8.0 binary, which `resolve_binary`
  checks first after the argument. It is used read-only, and nothing is written under
  `~/.local/share/eta-rxncat`.
- **A pass.** It needs all of these:
  - the line `tests/acceptance/test_ac1_sn2_xtb.py::test_ac1_sn2_gfn2 PASSED`;
  - a summary line containing `1 passed` and no `skipped` or `failed`;
  - the test's evidence line `AC1 xtb=<version> angle_deg=<a> eigenvalues=<λ1>,<λ2> decision=prfo_jump`;
  - `exit: 0`.
- **Not a pass.**
  - A `SKIPPED` line, or `skipped` in the summary, is **not a pass**. Neither is `exit: 75`, which
    means the host was busy and the job never ran: wait and re-run.
  - Under `ETA_TSOPT_REQUIRE_XTB=1` a missing binary is a **failure**.
- **Where it is recorded.**
  - Slice 04: the auditor's `hyper_spec.py proof --artifact-type qa --verdict PASS --money-evidence
    "<the PASSED line>; <the summary line>; <the AC1 line>"` with the log as `--file`.
  - Release: the lead quotes the four lines and the log path in the release-verdict question to TJ
    and in the run record. **No release verdict is asked while AC1 has not passed.**
- **Light suite.** `uv run pytest tests/unit` never collects `tests/acceptance`. A full `pytest`
  collects AC1 and skips it without the variable. That is expected, and it is never quoted as AC1
  evidence.

### 5.11 Prototype evidence (throwaway, not shipped)
`~/.hacf/ts-hacf/drafts/release-0.3.0/proto/EVIDENCE.md` has the scripts and full numbers:
- **P1, LEPS rigid at (0.95, 0.85).** Max error 3.87e-3, 9.67e-4 and 2.42e-4 at δ = 0.03, 0.015 and
  0.0075 (O(δ²)). The `v_min` angle is 0.06°. Rigid makes 5 calls and relaxed makes 10.
- **P2, chain against Schur.**
  - At `FMAX_SCAN`: 4.9e-4 at δ, but 5.2e-3 at δ/8 (the F2 inflation).
  - At `FMAX_SCAN/10`: 1.8e-6 at δ, and with δ-scaled `fmax` 1.7e-6 at δ/8.
  - The handoff formula is 2.8e-2 off at every `fmax`.
  - Calls are 70, then 109.
- **P3, AC3 constants** (§5.9).
- **P4, AC2.** (0.90, 0.93): λ = (−0.105, 0.645), jump 0.013 Å, P-RFO deviation 1.6e-3 Å.
  (0.925613, 0.905613): deviation 6.4e-4 Å.
- **P5, Case B** (the Q4 finding). From (0.80, 1.031226, 150°) and (0.81, 1.02), the scan along
  σ·v_min brackets at the H–H wall, and P-RFO ends 0.85–0.92 Å from the saddle.
- **P6, GFN2-xTB** (host job `ts-v030-resolve-ac1-proto`, exit 0, xtb 6.8.0 4b8c987).
  - Symmetric E(2.25, 2.30, 2.35) gives r* ≈ 2.195, pinned at 2.19.
  - Relaxed probe at δ = 0.03 and `FMAX_PROBE`: λ = (−0.13116, 0.32186), angle 0.0°, 26 calls,
    0.65 s.
  - δ-scaled `fmax` at δ/2 and δ/8 converged.
  - The handoff formula gives H 13–17% low.

### 5.12 Execution order (the slices)
1. **01-probe-core** (OPR.0.3.0.1). The package, contracts, stencil, both modes without the guard,
   executors, projection, assembly, decision, noise, failures and record, with US-015 and US-016.
2. **02-slip-guard** (OPR.0.3.0.2, after 01). The guard, retry rounds and AC3.
3. **03-run-branch** (OPR.0.3.0.3, after 02). `run()`, Case A and B, and AC2.
4. **04-ac1-gfn2** (OPR.0.3.0.4, after 02). AC1, the marker and the gate run.

All four touch only the probe package, its tests and (04) `pyproject.toml`'s pytest markers.

### 5.13 Trade-off log
| R | Trade-off | Chosen | Lore |
|---|---|---|---|
| T1 | Relaxed projection: handoff full-pinv vs active rows | active rows; rigid keeps the handoff's | ADR-0022 (F4) |
| T2 | Probe `fmax` and retry noise | `FMAX_SCAN/10`, δ-scaled, noise and margin reported | ADR-0023 (F2) |
| T3 | Endpoint gradients: wrap the objective vs re-evaluate | re-evaluate, one call per task | ADR-0024 (F5) |
| T4 | Slip guard coverage | pair + x0 triggers, Kabsch active/all-atom fallback, retry from x0 ≤ 3 | ADR-0025 (F7) |
| T5 | AC1 enforcement | `acceptance_xtb` test + `ETA_TSOPT_REQUIRE_XTB` + host-queue gate run by the lead | ADR-0026 (F1) |
| T6 | `run()` branch mechanics | rescaled jump ≤ 0.15 Å, mode at the jump point, P-RFO after both branches, Case B as the handoff (Q4 open) | ADR-0027 (F9, §5.7) |

## 6. Negative Constraints

- **Clean room.** **DO NOT** read, search or reference nMAP code, anything under
  `~/Documents/GitHub/Eta_Scripts/`, or TJ's thesis code, and do not ask any seat or tool to. A gap
  is a question for TJ through the advisor.
- **Composed classes.** **DO NOT** change `GeodesicMinimizer`, `GeodesicPRFOOptimizer` (and its
  `_prfo_step`), `GeodesicInternals`, `BracketedBisectionScanner`, `RidgeScan`,
  `compute_step_cutoff`, `Objective` or any calculator.
- **Concurrency and determinism.**
  - **DO NOT** share an `Objective` or a `GeodesicInternals` between tasks.
  - **DO NOT** let the result depend on the executor or on the order tasks finish.
  - **DO NOT** size a worker pool or read host tier rules inside the library.
- **Retries.**
  - **DO NOT** warm-start a slip retry from a slipped geometry.
  - **DO NOT** relax a retried pair at the original `fmax`.
- **Branching.** **DO NOT** take a branch from a probe that did not converge, or from
  `higher_order`.
- **AC1.**
  - **DO NOT** run xtb or UMA in `tests/unit`.
  - **DO NOT** add LEPS or any other surface to AC1.
  - **DO NOT** report AC1 as passed from a run in which it skipped.
  - **DO NOT** write into `~/.local/share/eta-rxncat/` (read-only xtb use).
- **Tests.**
  - **DO NOT** loosen a pinned tolerance (5°, 0.02 Å, 6e-3, 1e-4, 0.02), or swap a start or a
    surface, to make a test pass. A failing pin goes to the lead.
  - **DO NOT** put test surfaces in `src/`.
- **Dependencies.** **DO NOT** add a dependency, and nothing copyleft.
- **eta.** **DO NOT** write to, or run anything in, `~/PROJECTS/eta-rxncat`.

## 7. Risks & Mitigation

- **A decision inside the noise band will not reproduce across hosts or xtb builds.** Mitigation:
  `FMAX_PROBE` keeps the measured error near 1e-6 on the prototype surfaces, and `decision_margin`
  tells the router when a decision is within noise. The red team's correction holds: the draft's
  "active rows remove the residual" was wrong, and the fix is the tighter `fmax`, not the
  projection.
- **Truncation bias.** O(δ²) is about 4e-3 on stiff LEPS at δ = 0.03. It is deterministic and not
  in the margin. Tuning δ is v0.9.x's.
- **A tight `fmax` on large or noisy systems.** A relaxation that cannot reach `FMAX_PROBE`, or
  `FMAX_PROBE/8` on a retry, ends `max_steps` and gives `relaxation_failed`. The call cost is about
  1.5× `FMAX_SCAN` (prototype). xtb reached 9e-7 on S_N2, but that is not established for larger
  systems.
- **Weak slip guard on rings** (F7b; TJ's "confusing on ringed transition states"). When most heavy
  atoms are active, few spectators remain, and a pucker flip of active atoms is absorbed by the fit.
  The x0 trigger helps only with spectators. Tuning is v0.9.x's.
- **Case B direction (Q4, TJ: A, a known limit).** The shoulder's softest mode can miss the saddle (LEPS: the H–H
  wall). Built as the handoff says, by TJ's word. The limit goes to the v0.9.2 benchmark.
- **`pre_relax=False` with an unrelaxed x0** (replan R2). The slip guard compares each relaxed
  point with x0, so an x0 that is not at a constrained minimum reads as a slip that halving δ
  cannot cure, and the probe stops `rotamer_slip_unresolved` (chain: 0.645 Å). Mitigation: the
  default is `pre_relax=True`, and §5.3 requires a caller passing False to pass a relaxed x0. The
  guard is not weakened for that case (F7a), so a caller's own relaxed x0 (the later router) stays
  guarded.
- **UMA under `thread`.** Not established, and not claimed.
- **AC1 timing.** The gate waits behind eta on the host queue, which can delay the release verdict.
  Prototype: 0.65 s of xtb work.
- **AC1 is symmetric.** At the pinned start, `v_min` is fixed by symmetry. US-015 and US-016 carry
  the numerical check (F3).

## 8. Success Metrics

- `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy`
  pass at each slice.
- US-015 and US-016 hold their pinned tolerances, and AC2 and AC3 pass in the unit run.
- `serial`, `thread` and `process` give bit-identical `H_active` on LEPS.
- Rigid mode makes exactly 2N + 1 gradient calls, and relaxed counts follow F5's formula.
- The §5.10 gate shows `test_ac1_sn2_gfn2 PASSED`, `1 passed`, no `skipped` and `exit: 0`. That
  evidence is in slice 04's proof and in the lead's release verdict.
- The licence gate stays green (no new dependency).

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.3.0.1 | slices/01-probe-core | Create eta_tsopt.probe with Subspace2NProber.probe(): stencil, rigid and relaxed evaluation (no guard), three executors, the mode's projection, central-difference H_active, tie-safe v_min, decision and noise diagnostics, proven by mechanics tests and LEPS and chain value tests. |
| OPR.0.3.0.2 | slices/02-slip-guard | Add the relaxed-mode rotamer-slip guard (Kabsch on active atoms with an all-atom fallback, pair and x0 triggers, delta and fmax halving from x0 up to 3 retries) and prove it with AC3 on a tilted double-well chain. |
| OPR.0.3.0.3 | slices/03-run-branch | Add Subspace2NProber.run(): a trust-limited Case A P-RFO jump or a Case B bisection scan along the uphill v_min with k_eff, then GeodesicPRFOOptimizer, proven by AC2 on LEPS and Case B mechanics tests. |
| OPR.0.3.0.4 | slices/04-ac1-gfn2 | Add AC1 (TJ Q2 B): Cl- + CH3Cl on GFN2-xTB, relaxed probe from a pinned symmetric start, v_min within 5 degrees of (1,-1)/sqrt2, as an acceptance_xtb test that fails without xtb at the release gate and is run through the host queue. |
<!-- END HACF GENERATED: slices -->

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.3.0.1 | slices/01-probe-core | Create eta_tsopt.probe with Subspace2NProber.probe(): stencil, rigid and relaxed evaluation (no guard), three executors, the mode's projection, central-difference H_active, tie-safe v_min, decision and noise diagnostics, proven by mechanics tests and LEPS and chain value tests. |
| OPR.0.3.0.2 | slices/02-slip-guard | Add the relaxed-mode rotamer-slip guard (Kabsch on active atoms with an all-atom fallback, pair and x0 triggers, delta and fmax halving from x0 up to 3 retries) and prove it with AC3 on a tilted double-well chain. |
| OPR.0.3.0.3 | slices/03-run-branch | Add Subspace2NProber.run(): a trust-limited Case A P-RFO jump or a Case B bisection scan along the uphill v_min with k_eff, then GeodesicPRFOOptimizer, proven by AC2 on LEPS and Case B mechanics tests. |
| OPR.0.3.0.4 | slices/04-ac1-gfn2 | Add AC1 (TJ Q2 B): Cl- + CH3Cl on GFN2-xTB, relaxed probe from a pinned symmetric start, v_min within 5 degrees of (1,-1)/sqrt2, as an acceptance_xtb test that fails without xtb at the release gate and is run through the host queue. |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
