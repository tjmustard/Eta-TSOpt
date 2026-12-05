---
id: OPR.0.2.0
mission: release-0.2.0
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope mission create)"
created: "2026-12-05"
intent: "Add a clean-room, mass-aware two-phase bracketed bisection scanner (A1 pure-Cartesian single bond, A2 geodesic multi-coordinate) that brackets a relaxed-PES ridge to an inverse-mass cutoff, keeps its scan trajectory, and returns the highest point for the TS search."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: [ADR-0005, ADR-0006, ADR-0008, ADR-0009, ADR-0011, ADR-0013, ADR-0014, ADR-0015, ADR-0016]
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.2.0 — Clean-Room Persistent OTS Bracketed Bisection Scanner

## Intent

Add a clean-room, mass-aware two-phase bracketed bisection scanner (A1 pure-Cartesian single bond, A2 geodesic multi-coordinate) that brackets a relaxed-PES ridge to an inverse-mass cutoff, keeps its scan trajectory, and returns the top of the final bracket for the TS search.

> **How to read this mission.** Written by `spec-resolve@ts-hacf` (stage row
> `qitem-20261205152843-e57c6b19`, model `claude-opus-5-5`). It hardens the architect's draft against
> all 18 findings of the red-team report. **§5 is the design annex:** every slice is compiled from it,
> and a builder who finds a slice silent on a point reads §5. Each finding's decision is in §2.3, keyed
> `F1`–`F18`. The drafts are preserved at `~/.hacf/ts-hacf/drafts/release-0.2.0/`, with the
> throwaway prototype under `proto/` there.

## 1. Introduction & Goals

**Problem.** A TS optimizer needs a start inside the saddle's basin. From a reactant or product
shoulder (v0.3.0's Case B), P-RFO alone wanders. A relaxed coordinate scan that brackets the ridge and
bisects it to a resolution suited to the atoms involved gives `GeodesicPRFOOptimizer` a good enough
guess. A fixed step floor is wrong across the periodic table. TJ:

> "The problem is a fixed floor is incorrect [...] Heavier atoms will move less and the vibration
> displacement will be smaller relative to their mass"

**What the scanner is for, in TJ's words (Q5):**

> "It finds the lowest energy potential service point within the inverse mass cutoff so it will be
> within 0.1 for carbon carbon and something smaller for heavier atoms something bigger for lighter
> atoms. The output is the highest point going to the transition state search algorithm, but I
> preferred also keep this scan trajectory for later review"

Read as: every scan point is the lowest energy at its fixed coordinate (a constrained relaxation); the
scan brackets the ridge to its mass cutoff; the output is the top of that bracket, handed to the TS
search; the trajectory is kept (red-team Part B §1, reading 2).

**Solution.**
- `compute_step_cutoff`: the inverse-summed-mass (and, when supplied, curvature) step floor (§5.3).
- `RidgeScan`: the two-phase state machine (`valley_climb`, `peak_bracket`) as a pure object driven by
  energies, tested on scripted profiles (§5.1).
- `BracketedBisectionScanner` (A2): 1..N active geodesic primitives (bonds, angles, dihedrals) along a
  caller-given direction; each point a `GeodesicMinimizer` relaxation with the active primitives frozen.
- `CartesianDistanceCoordinates` + `CartesianSingleCoordScanner` (A1): one bond, relaxed in pure
  Cartesian coordinates; the v0.9.1 ablation baseline.
- Watchdogs: the active-bond wall (Q6) and the bystander cleavage halt (§5.4).
- `ScanRecord`, `ScanResult` and a multi-frame XYZ trajectory with a reader (§5.6).

**Audience.** v0.3.0 (`Subspace2NProber` Case B scans along `v_min`), v0.6.0's router (scanner →
`GeodesicPRFOOptimizer`), v0.9.1 (the A1 vs A2 benchmark), TJ reviewing trajectories, eta-rxncat as a
library user.

## 2. Confidence Mandate

**Score: 9/10.** Every finding has a decision (§2.3); none needed a new question for TJ, because each
either is mechanical or takes the red team's recommended reading, which stays inside TJ's own option
text (P1, P2; see F5, F8). The numerics the ACs rest on were prototyped (§5.9): AC1 light and heavy
both converge and P-RFO from each `best` lands within 7.1e-4 Å of the pinned saddle; AC2 and AC3 pass
under both A1 and A2; A1's coordinate set runs on `GeodesicMinimizer` unchanged. The point below 10:
the shipped state machine and watchdogs are new code, and the provisional angle/dihedral rule (Q2) and
the contraction ratio (Q3) are TJ's to tune in v0.9.x. Questions to reach 10: none open.

### 2.1 The person's decisions (binding for this mission; quoted)

TJ, 12-05 ~15:25Z, relay row `qitem-20261205151733-fe48c1ae`.

| # | Decision (verbatim) | Question row | Compiled here as |
|---|---|---|---|
| Start | "Start v0.2.0 now (Rec)" | `qitem-20261205150608-73afe90365e2fc0b` | this mission |
| Q1 | "k/(m1+m2), C–C=0.10 (Rec)"; relay: "So cutoff = 2.4 Å·Da ÷ (m1 + m2), clipped to [0.008, 0.12] Å." | `qitem-20261205151142-503774feced73f55` | §5.3; k = 2.4 Å·Da on the isotopic mass basis (F1) |
| Q2 | "Provisional rule" (option C): angles and dihedrals included; distance cutoff ÷ 1 Å as radians; masses chosen and flagged; tuned in v0.9.x | `qitem-20261205151145-03c35ba38ac6c1b8` | §5.3 end-atom masses, flagged provisional |
| Q3 | "This is where I'm not sure and maybe there's some tuning that is necessary to optimize. Let's start with my rule ratio 0.5 and then tunable from 1/3 to 1/2." (option A: "First downhill: back to the highest point, shrink, same direction. Every later downhill at that point: shrink and flip.") | `qitem-20261205151147-963fe8b96763a881` | §5.1 `peak_bracket` |
| Q4 | "> +1e-6 Hartree (Rec)": caller-adjustable; a tie counts as downhill | `qitem-20261205151148-8cf4cef3be35d12d` | §5.1 uphill test |
| Q5 | quoted in §1; option A (the scanner only brackets; P-RFO refines) plus "keep this scan trajectory" | `qitem-20261205151150-34978909230c50c4` | §3, US-002, US-003, AC1(c) |
| Q6 | "Only when lengthening (Rec)" (option B: "the wall applies only when a step *lengthens* an active bond past 1.55 × r_cov (or the motif bound when given). A wall point counts as a turnaround (like downhill): it never becomes the anchor or the best point, and the step shrinks back inward.") | `qitem-20261205151151-f7dc1e8bec15e99e` | §5.4, §5.1 (F4, F5) |
| Q7 | "Pure Cartesian (Rec)" | `qitem-20261205151153-061da780135a35a5` | §5.2 A1 |

Clean room (operator row `qitem-20261205011928-5a4d580afdda9078`): §6.

**Where the build departs from `docs/handoff/v0.2.0.md`, by TJ's word** (no later seat "corrects" it
back): the cutoff is k/(m1+m2), not 0.08·√(6.0055/μ) (Q1); the turnaround is TJ's alternating rule
(Q3); uphill needs a 1e-6 Eh margin (Q4); the wall applies only when a step lengthens an active bond
across its threshold, and a wall point is never anchor or best (Q6); AC1's 0.02 Å is checked after the
P-RFO hand-off (Q5); angles and dihedrals are in scope under a provisional rule (Q2); the trajectory is
kept and can be written (Q5).

### 2.2 Open questions

None. P1 and P2 (red team Part C) were settled by taking the red team's recommendation (F8, F5), so
they are not TJ's.

### 2.3 Red-team findings: decision per finding

All 18 are **resolved** or **out of scope**; none is accepted as a standing risk.

| F | Sev | Decision | Where |
|---|---|---|---|
| F1 | blocker | **Resolved.** k = 2.4 Å·Da exactly, anchored on the mass basis the `masses` default uses (RDKit most common isotope, C = 12.000), so C–C gives 0.100 Å under the defaults; this is also the relay's "2.4". `initial_step` defaults to `None` = `max(0.1, 2 × step_cutoff)`, so every pair gets at least one contraction (H–H 0.24, C–C 0.20, Pt–Cl 0.10). An explicit `initial_step` ≤ the cutoff raises `ValueError` (in the scanner, a value equal to the cutoff within rounding counts as equal: R2). | §5.3, US-001, US-004 |
| F2 | high | **Resolved.** The stopping rule stays TJ's (step ≤ cutoff). The ACs no longer assert "within `step_cutoff` of the peak"; they assert bracket properties: the true peak lies strictly inside `ScanResult.bracket`, the neighbours bounding it are lower or walls, and `final_step` ≤ `step_cutoff`. | US-004, US-010..012 |
| F3 | high | **Resolved.** AC1 is pinned: x0 = r_AB 0.80, r_BC 1.031226 Å (= 2 × 0.915613 − 0.80), angle 150°; direction (1, −1)/√2 over bonds (0,1), (1,2); masses light (1.0, 1.0, 1.0), heavy (195.0, 35.45, 195.0). All AC measures are in `s` (displacement along the unit direction). The relaxed profile's maximum is at s* = (0.915613 − 0.80)·√2. | US-010 |
| F4 | high | **Resolved** by Q6 option B's own words ("the step shrinks back inward"): a wall in `valley_climb` keeps the anchor, contracts the step, keeps the direction and stays in `valley_climb`; when that leaves the step ≤ the cutoff, the climb has run out of room (US-005: restart once with direction −1, else `no_barrier_found`). A wall never starts a bracket. AC3 is redefined on a surface that rises past the threshold. | §5.1, US-006, US-012 |
| F5 | high | **Resolved: crossing semantics** (red team's P2 recommendation). A trial is a wall when an active bond's target is above its threshold **and** its value at the anchor is at or below it. This is Q6 B's "lengthens … past" with B's stated reason (forming bonds can start long) kept intact, so it is not a question for TJ. | §5.4, US-006 |
| F6 | high | **Resolved.** A relaxation that ends `max_steps` or `min_trust_radius` stops the scan with the new reason `relaxation_failed`; its record is kept (`relax_converged=False`). `converged=True` never returns a `best` whose relaxation did not converge. | §5.1, US-009 |
| F7 | medium | **Resolved.** Scan points relax to `FMAX_SCAN = FMAX_PHYSICAL / 10` (≈ 7.35e-5 Eh/Å) by default, which puts the g²/2k residual near 2.7e-8 Eh at k = 0.1 and 2.7e-7 at k = 0.01, under Q4's margin. Q4's 1e-6 Eh margin is unchanged. The draft's §7 claim is corrected (§7). | §5.1, US-004 |
| F8 | high | **Resolved: `best` is the final anchor** (red team's P1 recommendation): the top of the final bracket, the "highest point" Q5 hands on. `diagnostics["peak_below_start"]` is `True` when `best_energy_eh < E0`; it does not change `converged`. | §5.1, US-004 |
| F9 | medium | **Resolved.** `max_total_disp` bounds both phases, checked before a trial is evaluated. In `valley_climb` it restarts once from q0 with direction −1, else `no_barrier_found` (US-005). In `peak_bracket` it stops with the new reason `displacement_limit`, `converged=False`. The prototype showed a restart from `peak_bracket` would throw away a barrier already climbed. | §5.1, US-005 |
| F10 | high | **Resolved.** AC1 is A2-only (A1 takes one bond and AC1 needs two). A1 runs AC2, AC3 and its own tests. Both `scan()` methods take `bystander_exempt` (pairs left out of the bystander set) so the v0.9.1 A1 baseline can name a reaction's other bond. | US-007, US-008, §8 |
| F11 | medium | **Resolved.** AC2 and AC3 run on a test-local C, C, H surface: E = f(r₀₁) + 0.25·(r₁₂ − 1.09)² Eh, with f given in closed form per AC (§5.8). Its relaxed profile is exactly f. Müller-Brown is not used. | §5.8, US-011, US-012 |
| F12 | medium | **Resolved.** Order per trial: displacement guard → wall test on the **targets** (no enforce, no relaxation) → `build` at the anchor → `enforce` → relax → relaxation check → bystander check → state machine. A wall point is never relaxed. | §5.1 |
| F13 | low | **Resolved.** A1's coordinate set is specified in full (§5.2) and was prototyped on `GeodesicMinimizer` unchanged; the draft's "may need a minimiser change" risk is lowered. | §5.2, slice 03 |
| F14 | medium | **Resolved.** The trajectory format is fixed, values are written with `repr` so a read-back is exact, `read_trajectory` is public, an existing file is overwritten, an `OSError` from `scan(trajectory_path=…)` goes to `diagnostics["trajectory_error"]` (never raised), and `ScanResult` and every frame carry the direction, the active primitives and q0's active values. | §5.6, US-003 |
| F15 | low | **Resolved.** Every AC measure is in `s`. `initial_step`, `max_total_disp` and the cutoff on angles and dihedrals are provisional under Q2 (1 rad ≙ 1 Å), noted in the docstrings. | §5.3, US-010 |
| F16 | low | **Out of scope.** A gradient or wall-time budget belongs to v0.6.0's router, which owns cost across tiers. Here cost is bounded by `max_points` (60) × `max_relax_steps` (200) relaxation steps, and `n_grad_calls` is reported. | §3.2 |
| F17 | low | **Resolved.** The architect's choices are labelled in §5. `k_eff == 0` means no curvature term (0.04/√0 = ∞), negative `k_eff` uses \|k_eff\|, non-finite raises. `masses`, `k_eff`, `motif_max_bound` and `bystander_exempt` are `scan()` arguments, not constructor ones (they belong to the molecule). §8's tautological `max_points` metric is dropped. | §5.6, US-001 |
| F18 | low | **Resolved.** The scanner builds its coordinates at the anchor before every `enforce`. An active angle above `LINEAR_ANGLE_DEG` (175°) at q0 raises `ValueError`; a trial whose active-angle target leaves (0°, 175°] stops the scan with `coordinate_error` before relaxing. | §5.1, US-004 |

Part B (per-section analysis) raised nothing beyond F1–F18; its constraint list is folded into §6.

### 2.4 Replan log

| R | Date | Change | Why |
|---|---|---|---|
| R1 | 2026-12-05 | Slice 04-scanners (OPR.0.2.0.4), US-005 step 4: a converged relaxation with a non-finite `energy_eh` stops `calculator_error` before `RidgeScan.observe_point` / `.start` (pre-relax included); the point is recorded `stopped`, the records are kept and `converged` is False. One proof case added (the minimiser patched to return NaN at a converged point). Slices 01–03 and 05 unchanged. | Slice 02's audit (row qitem-20261205164619-cbec517c) and NOTES (OPR.0.2.0.2 field note): `observe_point` counts a NaN as downhill (02 US-004, audited, unchanged), so a NaN anchor in `valley_climb` would silently lose the barrier. A pre-build amendment, not a failed build: no slice stopped. `Objective.at` already rejects non-finite calculator output, so the guard is defence in depth. The lead's call (mechanical robustness, not scope). |
| R2 | 2026-12-05 | Slice 04-scanners (OPR.0.2.0.4), US-002: the scanner rejects an explicit `initial_step` when `initial_step <= step_cutoff or math.isclose(initial_step, step_cutoff, rel_tol=1e-12, abs_tol=0.0)`. US-002 is the only step-to-cutoff comparison in 04. One proof case added (explicit 0.0999 with C–C masses raises); the existing "explicit 0.1 raises" case stays as written. Slices 01–03 and 05 unchanged; `compute_step_cutoff` is not rounded. The defaults (`max(0.1, 2 · step_cutoff)`) are at least twice the cutoff, so they are never rejected and §5.8/§5.9 are unaffected (probe: C–C default 0.19999999999999998, one contraction to stop; H–H 0.24; Pt–Cl 0.1; none rejected). Accepted side effect: an explicit 0.2 with C–C masses halves to 0.1, which `RidgeScan`'s `step <= step_cutoff` (slice 02, audited, unchanged) sees above 0.09999999999999999, so it takes one more contraction; a finer bracket, never a wrong one. | Build halt (row qitem-20261205172044-5da6ea25): `compute_step_cutoff([24.0])` = `2.4/24.0` = 0.09999999999999999, so the literal rule "cutoff ≥ initial_step" let an explicit 0.1 through, contradicting TJ's C–C = 0.10 (Q1) and the proof contract. The lead's ruling, option B (row qitem-20261205172124-615d1d85; mechanical, not scope). A slice stopped: 04 was recorded `blocked`. |

## 3. Scope

### 3.1 In scope
- `src/eta_tsopt/scan/` (new package, ledger node `scanner`): `__init__.py`, `cutoff.py`,
  `records.py`, `ridge.py`, `bisection.py`.
- `src/eta_tsopt/coords/cartesian_distance.py` (node `coordinates`): A1's coordinate set, exported from
  `eta_tsopt.coords`.
- Bond, angle and dihedral active primitives in A2 (angles and dihedrals under Q2's provisional rule).
- Unit tests for each module and the acceptance tests AC1–AC3, with their test-local surfaces under
  `tests/`.

### 3.2 Out of scope
- P-RFO inside the scanner (Q5). AC1's test chains it itself; the router is v0.6.0.
- Computing `k_eff` (v0.3.0 probe, v0.5.0 motif table); v0.2.0 only accepts it.
- Choosing the active coordinates or the direction (the caller; v0.3.0 later).
- Tuning the provisional angle rule and the contraction ratio (v0.9.x; TJ Q2, Q3).
- Linear-bend primitives as active coordinates (refused, `ValueError`).
- A first-principles bond-motion model (TJ's description §2: a later roadmap item).
- The v0.9.1 benchmark, xTB/UMA scan runs, parallel evaluation.
- Gradient or wall-time budgets (F16, v0.6.0's router).
- Any change to `GeodesicMinimizer`, `GeodesicPRFOOptimizer`, `IRCVerifier`, `GeodesicInternals`,
  `CartesianCoordinates` or `LEPSCalculator`. A needed change there is a replan.
- A Z-matrix coordinate system (Q7: "Pure Cartesian").
- README, CHANGELOG and ROADMAP edits (the scribe's, at release).

## 4. User Stories (Atomic)

| ID | Story | Acceptance criteria | Slice |
|---|---|---|---|
| US-001 | `compute_step_cutoff` sets a step floor that suits the atoms | §5.3. C–C (12.000 + 12.000) → 0.100 Å; H–H (1.0 + 1.0) → 0.12 (clipped); Pt–Cl (195.0 + 35.45) → 0.0104145; ratio H–H/Pt–Cl 11.52. Several primitives → the smallest. `k_eff` per F17. Bad masses raise `ValueError`. | 01 |
| US-002 | Every scan point is kept (TJ Q5; his description's "history … the energy at every step size, and the order of them, and the bond distance angular dihedral") | `ScanRecord` per point (§5.6) in `ScanResult.records`, in order, on every stop reason. | 01, 04 |
| US-003 | The trajectory on disk | `ScanResult.write_trajectory(path)` and `scan(trajectory_path=…)`; `read_trajectory` reproduces every record exactly (§5.6). Written on every stop reason. | 01, 04 |
| US-004 | `RidgeScan` and both scanners climb, bracket and bisect the relaxed ridge | §5.1. `best` = the final anchor; `bracket` and `final_step` reported. | 02, 04 |
| US-005 | The climb tries the other side when there is no barrier ahead | `valley_climb` out of room (displacement guard, or a wall that contracts the step to ≤ cutoff): restart once from q0 with direction −1; again → `no_barrier_found`. | 02 |
| US-006 | The dissociation wall (Q6) | §5.4: crossing semantics; tested on targets before relaxing; recorded `wall`; never anchor or `best`; a turnaround. | 02, 04 |
| US-007 | The bystander halt | §5.4: `bystander_bond_cleaved`, the pair in diagnostics; `bystander_exempt` honoured. | 04 |
| US-008 | A1 over one bond in pure Cartesian coordinates (Q7) | `CartesianSingleCoordScanner.scan(objective, x0, bond, …)`; relaxation on `CartesianDistanceCoordinates`; no `GeodesicInternals` built anywhere in A1. | 03, 04 |
| US-009 | Failures return, not raise (ADR-0008 pattern) | `converged=False` with a reason from `SCAN_STOP_REASONS` (§5.6); bad arguments raise `ValueError`. | 02, 04 |
| US-010 | AC1 (handoff, re-worded per Q5 and F2/F3) | On the pinned LEPS start (F3), A2: (a) cutoff light ÷ heavy > 3; (b) each run converges, s* lies strictly inside `bracket`, `final_step` ≤ `step_cutoff`; (c) `GeodesicPRFOOptimizer` from each `best_coords` converges with both bonds within 0.02 Å of 0.915613. | 05 |
| US-011 | AC2: a pre-reactive valley | §5.8 surface, A1 and A2: the first two records after the start are `downhill`, `valley_climb`, direction +1; converged; s* strictly inside `bracket`. | 05 |
| US-012 | AC3: the dissociation wall | §5.8 surface, A1 and A2: at least one `wall` record; no non-wall record has r₀₁ above 2.325 Å; converged with the wall probe bounding `bracket` from above. | 05 |

## 5. Technical Specifications

### 5.0 Module layout and dependency direction

`eta_tsopt.scan` is a new leaf (ledger node `scanner`, Module, parent `eta_tsopt`; depends on
`minimizer`, `coordinates`, `calculators_core`, `core_contract`). Nothing depends on it in v0.2.0.

```
scan/cutoff.py      compute_step_cutoff, mass_atoms, default_masses, constants      (no TS deps but types)
scan/records.py     ScanRecord, ScanResult, SCAN_STOP_REASONS, read_trajectory      (types, Molecule)
scan/ridge.py       RidgeScan, Trial, Stop                                          (pure; numpy-free)
scan/bisection.py   BracketedBisectionScanner (A2), CartesianSingleCoordScanner (A1),
                    FMAX_SCAN, watchdog helpers                                     (all of the above,
                                                                                     coords, opt)
coords/cartesian_distance.py   CartesianDistanceCoordinates                         (coords.base)
```

`scan/__init__.py` exports `compute_step_cutoff`, `mass_atoms`, `default_masses`, `ScanRecord`,
`ScanResult`, `SCAN_STOP_REASONS`, `read_trajectory`, `RidgeScan`, `BracketedBisectionScanner`,
`CartesianSingleCoordScanner`, `FMAX_SCAN`.

### 5.1 The state machine (`RidgeScan`) and how a point is made

**Units and the direction.** Å, Eh (ADR-0006); angles and dihedrals in radians. `s`, steps and
`max_total_disp` are along the unit direction in the active space, where 1 rad counts as 1 Å (Q2,
provisional). The direction is normalised; zero or non-finite raises `ValueError`. Targets of a trial
are `q0_active + s · direction` (dihedral targets wrapped into (−π, π]).

**Uphill** (Q4): `E_trial > E_anchor + uphill_tolerance` (default 1e-6 Eh, must be finite and ≥ 0).
Anything else, a tie included, is downhill. A wall is never compared by energy.

**Start.** The pre-relaxed point at s = 0 is record 0, phase `pre_relax`, outcome `start`. It is the
anchor; `direction = +1`; `step = initial_step`; phase `valley_climb`.

**Each proposal** (in this order):
1. If the scan has stopped, return the stop.
2. If the number of records has reached `max_points`, stop `max_points`.
3. `trial_s = anchor_s + direction · step`. If `|trial_s| > max_total_disp`: in `peak_bracket`, stop
   `displacement_limit`; in `valley_climb`, run out of room (below). Nothing is evaluated.
4. Otherwise propose the trial (displacement, step, direction, phase).

**Out of room** (`valley_climb` only): if no restart has happened, restart: anchor = record 0,
`direction = −1`, `step = initial_step`, downhill count 0, phase `valley_climb`; then propose again.
After a restart, stop `no_barrier_found`.

**`valley_climb`** (the handoff's pre-reactive push):
- uphill → the anchor moves there; phase `peak_bracket`; downhill count 0.
- downhill → the anchor moves there anyway: no reversal, no contraction.
- wall (F4, Q6 B "the step shrinks back inward") → the anchor stays; `step *= contraction`; same
  direction; still `valley_climb`. If now `step ≤ step_cutoff`, the climb is out of room.

**`peak_bracket`** (TJ Q3 option A):
- uphill → the anchor moves there; same direction, same step; downhill count 0.
- downhill or wall → the anchor stays; `step *= contraction`; downhill count += 1; if the count is ≥ 2,
  `direction = −direction`. Then if `step ≤ step_cutoff`, stop `converged`.

**Results of the machine.** `best` = the anchor when the scan stops (F8), on every stop reason (on
`max_points`, `displacement_limit` and `no_barrier_found` too, with `converged=False`). `final_step` =
the step at the stop. `restarted` = whether the restart happened.

**`contraction`** defaults to 0.5 and must satisfy 1/3 − 1e-12 ≤ c ≤ 0.5 (TJ Q3), else `ValueError`.
**`initial_step`**: `None` → `max(0.1, 2 · step_cutoff)` (F1, architect's floor 0.1 kept where legal);
an explicit value must be finite and > `step_cutoff`, else `ValueError`. `max_total_disp` (0.85) must
be > 0; `max_points` (60) must be ≥ 2.

**How one point is made (scanner, F12).** For a proposed trial:
1. **Wall test on the targets** (§5.4). A wall is recorded (energy `nan`, `relax_converged=False`,
   `coords` = the anchor's relaxed geometry, `active_values` = the targets) and handed to the machine.
2. **Angle limit (F18).** An active-angle target outside (0, 175°] stops `coordinate_error` (record
   kept as `stopped`, diagnostics `error`).
3. **Geometry.** Build the coordinate system at the anchor's relaxed geometry (warm start), then
   `enforce(x_anchor, active_indices, targets)`. A `CoordinateError` stops `coordinate_error`.
4. **Relax.** `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_relax_steps,
   frozen_primitive_indices=active_indices).minimize(objective, x_enforced)`. The minimiser holds frozen
   primitives at their starting values (ADR-0013), which is why step 3 sets them first. Minimiser
   `calculator_error` / `coordinate_error` → the same scan stop; `max_steps` / `min_trust_radius` →
   `relaxation_failed` (F6). The failing point is recorded with outcome `stopped`.
5. **Bystander check** on the relaxed geometry (§5.4). A cleave stops `bystander_bond_cleaved` (record
   kept as `stopped`).
6. Hand `(E)` to the machine; the record's outcome is what the machine classified.

The pre-relax at s = 0 runs steps 3–5 at x0 with targets = q0's active values.

### 5.2 A1 and A2

- **A2** (`BracketedBisectionScanner`): 1..N active primitives of kind `bond`, `angle` or `dihedral`,
  a direction of the same length, `GeodesicInternals(symbols, active_primitives=…)` (active primitives
  keep indices 0..k−1 across rebuilds, ADR-0005/ADR-0014), displacement by its `enforce`. Linear bends
  raise `ValueError`; duplicate primitives raise `ValueError`.
- **A1** (`CartesianSingleCoordScanner`): exactly one bond `(i, j)`, direction (+1,) implied.
  Relaxation on `CartesianDistanceCoordinates(n_atoms, i, j)` (Q7, architect's mechanism, F13):
  - `primitives = (InternalPrimitive(kind="bond", atoms=(i, j), weight=1.0),)`; weights `ones(3N+1)`;
  - `values(x) = [r_ij(x), x_0 … x_{3N−1}]`, shape (3N+1,);
  - `b_matrix(x)` = row 0 the unit-vector gradient of r_ij (+u at atom i, −u at atom j), rows 1..3N the
    identity; `b_pinv` by `svd_pinv`; `build` validates only;
  - `hessian_to_internal(x, H, g) = (B⁺)ᵀ (H − g_q[0] · ∂²r/∂x²) B⁺`, with g_q = (B⁺)ᵀ g and ∂²r/∂x²
    the 3N×3N matrix whose (i,i) and (j,j) 3×3 blocks are (I − uuᵀ)/r and (i,j), (j,i) blocks the
    negative of that;
  - `step_cartesian(x, dq, mask)` returns `x + dq[1:]` (the identity rows), `converged=True`,
    `iterations=1`, `residual` = |r_ij(x_new) − (r_ij(x) + dq[0])| (diagnostic only);
  - `enforce(x, [0], [t])` moves atoms i and j symmetrically along their bond to length t; `enforce(x,
    [], [])` returns a copy; any other index raises `CoordinateError`; t ≤ 0 raises `CoordinateError`;
  - `n_internal_dof(x) = 3N`.
  No `GeodesicInternals` object is built anywhere in A1 (a test asserts it).
- Both scanners share the cutoff, `RidgeScan`, the records, the trajectory and the watchdogs.

### 5.3 The cutoff (Q1, Q2, F1, F17)

```
k          = CUTOFF_K_ANG_DA = 2.4 Å·Da          (= 0.10 Å × 24.000 Da: C–C = 0.10 Å, TJ Q1; isotopic basis)
δ_mass(p)  = k / (m_a + m_b)                      (a, b = mass_atoms(p))
δ_mass     = min over active primitives
δ_curv     = 0.04 / √|k_eff|                      only when k_eff is given; k_eff = 0 → no term
δ_cutoff   = clip(min(δ_mass, δ_curv), 0.008, 0.12)   Å, or rad (1 rad ≙ 1 Å, provisional, Q2)
```

`mass_atoms` (architect's choice, flagged provisional per Q2): bond (i, j) → (i, j); angle (i, j, k)
→ (i, k); dihedral (i, j, k, l) → (i, l); linear bend → `ValueError`. Why the end atoms: TJ's rule
is "an inverse of the weight of the two atoms", and an angle or dihedral measures its end atoms'
motion about the centre.

`default_masses(symbols)` = RDKit `GetMostCommonIsotopeMass`, the same source as `IRCVerifier`
(ADR-0009); `diagnostics["masses_source"]` is `"argument"` or `"rdkit-most-common-isotope"`.
`compute_step_cutoff(mass_sums, k_eff=None)`: `mass_sums` non-empty, each finite and > 0, else
`ValueError`; `k_eff` `None` or finite, else `ValueError`.

| Pair | Sum (Da) | Cutoff (Å) |
|---|---|---|
| H–H, 1.0 each (AC1 light) | 2.0 | 1.2 → **0.12** |
| C–C, default 12.000 each | 24.000 | **0.100** |
| Pt–Cl (AC1 heavy) | 230.45 | **0.0104145** |
| ratio H–H / Pt–Cl | | 11.52 |

### 5.4 The watchdogs (Q6, F5, F12)

Distances are Cartesian in both A1 and A2; radii `COVALENT_RADII_ANG` (Pyykkö).
- **Active-bond wall.** For each active `bond` (i, j): threshold = `motif_max_bound[(min, max)]` when
  the caller gives one for that pair, else `1.55 × (r_i + r_j)`. A trial is a wall when, for any active
  bond, its target is above the threshold **and** its value at the anchor is ≤ the threshold. Angles and
  dihedrals are never walls. `motif_max_bound` keys must be active bonds and values finite > 0, else
  `ValueError`.
- **Bystander cleavage.** The bond set is the covalent graph at the caller's x0 (before the pre-relax):
  pairs with d ≤ `COVALENT_FACTOR` (1.30) × (r_i + r_j), minus the active bonds and minus
  `bystander_exempt` pairs (order-free; each must be a valid distinct atom pair, else `ValueError`). At
  every relaxed point (the pre-relax included), a pair above `1.38 × (r_i + r_j)` stops the scan with
  `bystander_bond_cleaved` and `diagnostics["bystander_pair"] = (i, j)`. A bond that forms during the
  scan is not watched (architect's choice).

LEPS H3 numbers: r_H + r_H = 0.64 Å; wall 0.992 Å; bystander 0.8832 Å; saddle bonds 0.915613 Å
(ADR-0011). That is why AC1 scans both bonds (with one active, the other is a bystander and cleaves at
the saddle).

### 5.5 Execution order (the slices)

1. `01-cutoff-records`: cutoff, records, trajectory writer/reader.
2. `02-ridge-state-machine`: `RidgeScan` on scripted energies.
3. `03-cartesian-distance-coords`: A1's coordinate set (independent of 01, 02).
4. `04-scanners`: both scanners, point generation, watchdogs, failure stops.
5. `05-acceptance`: AC1–AC3.

### 5.6 Contracts

```python
CUTOFF_K_ANG_DA = 2.4; CUTOFF_MIN_ANG = 0.008; CUTOFF_MAX_ANG = 0.12; CURVATURE_COEFF = 0.04
def compute_step_cutoff(mass_sums: Sequence[float], k_eff: float | None = None) -> float
def mass_atoms(primitive: InternalPrimitive) -> tuple[int, int]
def default_masses(symbols: Sequence[str]) -> tuple[float, ...]

SCAN_STOP_REASONS = ("converged", "no_barrier_found", "displacement_limit", "bystander_bond_cleaved",
                     "relaxation_failed", "max_points", "calculator_error", "coordinate_error")
SCAN_PHASES = ("pre_relax", "valley_climb", "peak_bracket")
SCAN_OUTCOMES = ("start", "uphill", "downhill", "wall", "stopped")

@dataclass(frozen=True)
class ScanRecord:
    step_idx: int; displacement: float; step_size: float; energy_eh: float; direction: int
    phase: str; active_values: tuple[float, ...]; outcome: str; relax_converged: bool
    coords: NDArray[np.float64]    # (3N,), Å, read-only

@dataclass(frozen=True)
class ScanResult:
    converged: bool; stop_reason: str
    best_coords: NDArray[np.float64]; best_molecule: Molecule; best_energy_eh: float
    best_displacement: float; best_index: int
    bracket: tuple[float | None, float | None]
    step_cutoff: float; final_step: float
    direction: tuple[float, ...]; active_primitives: tuple[InternalPrimitive, ...]
    q0_active_values: tuple[float, ...]; symbols: tuple[str, ...]
    records: tuple[ScanRecord, ...]
    n_grad_calls: int; n_hess_calls: int; wall_time_sec: float
    diagnostics: dict[str, Any]
    def write_trajectory(self, path: str | os.PathLike[str]) -> None
def read_trajectory(path) -> tuple[dict[str, str], tuple[ScanRecord, ...]]

FMAX_SCAN = FMAX_PHYSICAL / 10
BracketedBisectionScanner(*, initial_step: float | None = None, contraction=0.5, max_total_disp=0.85,
    max_points=60, uphill_tolerance=1e-6, fmax=FMAX_SCAN, max_relax_steps=200)
  .scan(objective, x0, active_primitives, direction, *, masses=None, k_eff=None,
        motif_max_bound=None, bystander_exempt=(), trajectory_path=None) -> ScanResult
CartesianSingleCoordScanner(same keywords)
  .scan(objective, x0, bond, *, masses=None, k_eff=None, motif_max_bound=None,
        bystander_exempt=(), trajectory_path=None) -> ScanResult
```

- `bracket` = (the largest record displacement < `best_displacement`, the smallest record
  displacement > it), over all records, `None` on a side with none (F2).
- **Trajectory (F14).** Multi-frame XYZ, one frame per record in order. Line 1: the atom count. Line 2:
  space-separated `key=value`, first the run fields `scanner`, `direction`, `active`, `q0_active`,
  `step_cutoff`, then every `ScanRecord` field but `coords`. Floats are `repr()` (`nan` as `nan`);
  tuples are comma-joined `repr()`s with no spaces; bools `True`/`False`; `active` is
  `kind:i-j[-k[-l]]` joined by `;`. Atom lines: symbol and the three coordinates as `repr()`.
  `read_trajectory` returns (the run fields of frame 1 as strings, the records), equal to the written
  ones field for field (floats bit-exact, `nan` matched as `nan`). An existing file is overwritten.
  `write_trajectory` raises `OSError` as Python does; `scan(trajectory_path=…)` writes after the scan
  ends, on every stop reason, and records an `OSError` as `diagnostics["trajectory_error"] = str(exc)`
  without raising.
- **Diagnostics** (every scan): `stop_reason`, `scanner` (`"A1"`/`"A2"`), `n_points`, `n_walls`,
  `restarted`, `peak_below_start`, `initial_step`, `contraction`, `max_total_disp`, `max_points`,
  `uphill_tolerance`, `fmax`, `max_relax_steps`, `masses_source`, `provisional_angle_rule` (True when
  an angle or dihedral is active), `ts_version`; conditional `error`, `bystander_pair`,
  `trajectory_error`.
- `n_grad_calls` / `n_hess_calls` are deltas of the objective's counters over the scan.
- Bad arguments raise `ValueError`; a scan never raises for a calculator, coordinate, relaxation or
  trajectory-I/O failure. Any other exception propagates.
- The best fields when the pre-relax itself failed: `best_coords` = x0, `best_energy_eh` = the
  minimiser's (may be `nan`), `best_displacement` 0.0, `best_index` 0.

### 5.7 Dependencies

None new: numpy and RDKit are runtime dependencies already; the XYZ I/O is standard library. The
licence gate is unaffected (zero copyleft). Test surfaces stay under `tests/`.

### 5.8 Test surfaces (F11)

Atoms C₀, C₁, H₂ (charge 0, spin multiplicity 2). x0 = C₀ (0, 0, 0), C₁ (R₀, 0, 0), H₂ = C₁ + 1.15 ·
(cos 70°, sin 70°, 0) Å. E = f(r₀₁) + 0.25·(r₁₂ − 1.09)² Eh with an analytic gradient. The spectator
relaxes to r₁₂ = 1.09 at every point, so the relaxed profile is f exactly. Active bond (0, 1);
threshold 1.55 × 1.50 = 2.325 Å; bystander C₁–H₂ at 1.38 × 1.07 = 1.4766 Å. Default masses (C–C
cutoff 0.100, initial step 0.20).
- **AC2:** f(r) = −0.03·exp(−((r − 1.90)/0.20)²) + 0.05·exp(−((r − 2.15)/0.08)²), R₀ = 1.50. The true
  peak r* = 2.1548418 Å (root of f′ in [2.05, 2.25]), s* = r* − 1.50.
- **AC3:** f(r) = 0.13·(1 − exp(−2.0·(r − 1.54)))² (a Morse that rises through the threshold), R₀ =
  1.70.
- **F9 demonstration:** the AC3 Morse with R₀ = 1.50 stops `displacement_limit`.

### 5.9 Prototype evidence (throwaway, not shipped)

`~/.hacf/ts-hacf/drafts/release-0.2.0/proto/` (`scan_proto.py`, `ac1.py`, `ac23.py`), run 12-05 on
`0c69fa7` with this section's rules and `FMAX_PHYSICAL/10`:
- **AC1 light** (cutoff 0.12, initial 0.24): 3 records (start; uphill at 0.24; wall at 0.48, r_AB
  1.139 > 0.992); converged, best 0.24, bracket (0, 0.48) ∋ s* 0.16350. P-RFO from best: converged,
  max bond deviation 2.9e-4 Å.
- **AC1 heavy** (cutoff 0.0104145, initial 0.10): 9 records, one wall; converged, best 0.1625,
  bracket (0.15, 0.175) ∋ s*, final step 0.00625. P-RFO: converged, 7.1e-4 Å.
- **AC2** (A2 and A1 identical): downhill at 0.2 and 0.4, uphill 0.6, downhill 0.8; converged, best
  0.6, bracket (0.4, 0.8) ∋ s* 0.65484.
- **AC3** (A2 and A1): uphill 0.2, 0.4, 0.6; wall at 0.8 (r 2.5); converged, best 0.6 (r 2.3),
  bracket (0.4, 0.8). With R₀ = 1.50: `displacement_limit` at best 0.8.
- **A1 coordinate set** relaxed the C–H spectator to 1.0900 ± 2e-4 Å under `GeodesicMinimizer`
  unchanged (F13).
- **Rejected alternatives the prototype tested:** `initial_step = 4·cutoff` (light AC1 jumps the
  barrier into the wall); restarting from `peak_bracket` at the displacement limit (discarded a
  climbed barrier on an earlier AC2 surface).

### 5.10 Trade-off log

| # | Trade-off | Chosen | Lore |
|---|---|---|---|
| T1 | k on the isotopic vs average mass basis | isotopic (matches the `masses` default and the relay's 2.4) | ADR-0017 |
| T2 | initial step fixed 0.1 vs derived from the cutoff | `max(0.1, 2·cutoff)` | ADR-0017 |
| T3 | wall: crossing vs above-and-lengthening | crossing | ADR-0018 |
| T4 | wall in `valley_climb`: start a bracket vs shrink inward | shrink inward (Q6 B) | ADR-0018 |
| T5 | `best`: global maximum vs final anchor | final anchor | ADR-0018 |
| T6 | displacement limit in `peak_bracket`: restart vs stop | stop `displacement_limit` | ADR-0018 |
| T7 | non-converged relaxation: use it vs stop | stop `relaxation_failed` | ADR-0019 |
| T8 | scan-point fmax: FMAX_PHYSICAL vs a tenth of it | a tenth | ADR-0019 |
| T9 | warm start from the anchor vs cold from q0 | warm (draft's choice, hysteresis risk §7) | ADR-0019 |
| T10 | trajectory: XYZ + key=value vs a second table format | XYZ, repr values, public reader | ADR-0020 |
| T11 | A1 relaxation: Cartesian + distance row vs Z-matrix | Cartesian + distance row 0 (Q7) | ADR-0021 |

## 6. Negative Constraints

- **DO NOT** read, search or reference nMAP code, anything under `~/Documents/GitHub/Eta_Scripts/`, or
  TJ's thesis code (`nPersistentOTS.py` included), or ask any seat or tool to. A gap is a question for
  TJ through the advisor.
- **DO NOT** "restore" the handoff's cutoff formula, flip condition or strict `>` (Q1, Q3, Q4).
- **DO NOT** change `GeodesicMinimizer`, `GeodesicPRFOOptimizer`, `IRCVerifier`, `GeodesicInternals`,
  `CartesianCoordinates` or `LEPSCalculator`; compose them.
- **DO NOT** build or use `GeodesicInternals` anywhere in A1 (Q7).
- **DO NOT** let a wall point, or a point whose relaxation did not converge, become the anchor or `best`
  (Q6, F6).
- **DO NOT** start a bracket on a wall in `valley_climb` (F4).
- **DO NOT** relax at a point the wall test on its targets rejects (F12).
- **DO NOT** let an AC assert a distance to the peak that the stopping rule does not guarantee (F2).
- **DO NOT** call P-RFO from inside the scanner (Q5).
- **DO NOT** drop records on a failed scan; **DO NOT** write files unless the caller passes a path;
  **DO NOT** raise from `scan()` for a calculator, coordinate, relaxation or trajectory-I/O failure.
- **DO NOT** add a dependency, and nothing copyleft. **DO NOT** put test surfaces in `src/`.
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`.

## 7. Risks & Mitigation

- **Hysteresis from the warm start** (T9): a spectator can flip between neighbouring points. The
  records carry geometry, so the trajectory shows it; v0.3.0's slip detector is the later fix.
- **Relaxation noise near the summit** (F7, corrected): at `FMAX_SCAN` the residual is ~1e-7 Eh or
  less for curvatures ≥ 0.01 Eh/Å², under Q4's margin. A caller who loosens `fmax` back to
  `FMAX_PHYSICAL` takes the draft's noise back.
- **A start past the summit** brackets the next rise (F8); `peak_below_start` flags the clear case for
  v0.6.0's router.
- **The provisional angle rule** mixes units in one direction (Q2); flagged, tuned in v0.9.x.
- **Cost:** at most `max_points` relaxations of at most `max_relax_steps` each (F16).
- **A1 vs A2 start geometry differs** (A1's symmetric two-atom move vs `enforce`): a recorded confound
  for v0.9.1.

## 8. Success Metrics

- AC1–AC3 pass as US-010..US-012 define them; AC2 and AC3 for both A1 and A2; AC1 for A2.
- The `RidgeScan` scripted sequences of slice 02 pass exactly.
- A written trajectory reads back to the same records, bit for bit.
- `uv run pytest tests/unit`, `ruff check`, `ruff format --check` and `mypy` (strict) pass; the licence
  gate stays green.

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.2.0.1 | slices/01-cutoff-records | Create the eta_tsopt.scan package with the mass-aware step cutoff, the frozen ScanRecord and ScanResult types, and a multi-frame XYZ trajectory writer and reader that round-trip every record exactly. |
| OPR.0.2.0.2 | slices/02-ridge-state-machine | Implement RidgeScan, the pure two-phase valley_climb/peak_bracket state machine with TJ alternating turnaround, the 1e-6 Eh uphill margin, the Q6 wall as an inward shrink, the displacement guard and the single restart, proven on scripted energy profiles. |
| OPR.0.2.0.3 | slices/03-cartesian-distance-coords | Add CartesianDistanceCoordinates, the 3N Cartesians plus one bond distance at row 0, so GeodesicMinimizer relaxes a molecule in pure Cartesian coordinates with that distance frozen, unchanged. |
| OPR.0.2.0.4 | slices/04-scanners | Build BracketedBisectionScanner (A2) and CartesianSingleCoordScanner (A1), which drive RidgeScan with frozen-primitive relaxations, apply the wall and bystander watchdogs, return a ScanResult on every outcome and write the trajectory when asked. |
| OPR.0.2.0.5 | slices/05-acceptance | Prove the scanner against AC1 (LEPS light vs Pt-Cl masses, A2, then P-RFO within 0.02 A of the pinned saddle), AC2 (pre-reactive valley) and AC3 (dissociation wall) under A1 and A2, as bracket properties. |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
