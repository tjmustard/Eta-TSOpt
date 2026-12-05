---
id: OPR.0.2.0.5
slice: 05-acceptance
mission: release-0.2.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Prove the scanner against AC1 (LEPS light vs Pt-Cl masses, A2, then P-RFO within 0.02 A of the pinned saddle), AC2 (pre-reactive valley) and AC3 (dissociation wall) under A1 and A2, as bracket properties."
depends_on: [OPR.0.2.0.4]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: scanner
parent: eta_tsopt
hacf_touches: [tests/unit/test_scan_acceptance.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Acceptance tests AC1–AC3

## Intent

Prove the scanner against the handoff's three acceptance criteria as TJ re-worded them: AC1 on LEPS H3 with light and Pt–Cl masses (A2, then P-RFO to within 0.02 Å of the pinned saddle), AC2 on a pre-reactive valley and AC3 on a dissociation wall (both under A1 and A2), each asserted as bracket properties the stopping rule guarantees.

**Ledger node:** `scanner`. This slice adds `tests/unit/test_scan_acceptance.py` only. It changes no file in `src/`: if an AC fails, the fault is in slices 01–04 or in this plan, and it goes to the lead as a replan.

## 1. The Confidence Mandate

**Score: 9/10.** Every start, mass, direction and surface is pinned (red-team F3, F11), and every assertion is a bracket property (F2). Resolve's throwaway prototype of mission §5.1 (`~/.hacf/ts-hacf/drafts/release-0.2.0/proto/ac1.py`, `ac23.py`, 12-05 on `0c69fa7`) passed each AC with the values in the Proof contract. The point below 10: the prototype is not the shipped code, so record counts may differ if slice 04 is right and the prototype was wrong. The assertions below therefore avoid record counts except where the rules fix them. Questions to reach 10: none.

## Mini-requirements

1. US-001 AC1 (A2 only; red-team F10: A1 takes one bond and AC1 needs two). LEPS H3 (`LEPSCalculator`, `leps_state`), x0 = A (−0.80, 0, 0), B (0, 0, 0), C at 1.031226 Å from B at 150° (C = (−1.031226·cos 150°, 1.031226·sin 150°, 0)), so r_AB + r_BC = 2 × 0.915613 (red-team F3). Active bonds (0, 1), (1, 2); direction (1, −1) (normalised by the scanner); default scanner settings. s* = (0.915613 − 0.80)·√2 ≈ 0.163503.
   - (a) light `masses=(1.0, 1.0, 1.0)` and heavy `masses=(195.0, 35.45, 195.0)`: `step_cutoff` light ÷ heavy > 3 (expected 0.12 / 0.0104145 = 11.52).
   - (b) each run: `converged`; `bracket[0] < s* < bracket[1]` (both not `None`); `final_step ≤ step_cutoff`; every record whose outcome is not `"wall"` has `relax_converged` True.
   - (c) `GeodesicPRFOOptimizer(GeodesicInternals(["H", "H", "H"]), fmax=FMAX_PHYSICAL, max_steps=100).optimize(Objective(LEPSCalculator(), leps_state(best_coords)), best_coords)` converges for each run, with both of its bond lengths within 0.02 Å of 0.915613 (TJ Q5: the 0.02 Å check runs after the P-RFO hand-off).
2. US-002 AC2 (A1 and A2): the C, C, H surface of mission §5.8 with f(r) = −0.03·exp(−((r − 1.90)/0.20)²) + 0.05·exp(−((r − 2.15)/0.08)²), R₀ = 1.50, active bond (0, 1), direction (1.0,) for A2, default masses and settings (cutoff 0.100, initial step 0.20). s* = r* − 1.50, where r* is the root of f′ in [2.05, 2.25] (computed in the test by bisection on the analytic f′ to 1e-12, no new import; r* ≈ 2.1548418).
   - Records 1 and 2 are `"downhill"`, phase `"valley_climb"`, direction +1 (the handoff: "steps 1–2 go downhill"); no record before the first `"uphill"` has direction −1 or a step smaller than `initial_step` (no false turnaround);
   - `converged`; `bracket[0] < s* < bracket[1]`; `final_step ≤ step_cutoff`.
3. US-003 AC3 (A1 and A2): the same surface with f(r) = 0.13·(1 − exp(−2.0·(r − 1.54)))², R₀ = 1.70 (the relaxed profile rises through the 2.325 Å threshold; the handoff: "brackets back to the TS rather than dissociating").
   - At least one record has outcome `"wall"`, and each wall record's r₀₁ target (`active_values[0]`) is > 2.325;
   - every record that is not a wall has `active_values[0]` ≤ 2.325, and so does the best record;
   - `converged`; `bracket[1]` is the displacement of a wall record; `final_step ≤ step_cutoff`.
4. US-004 the displacement limit (red-team F9), A2: the AC3 surface from R₀ = 1.50 stops with `stop_reason == "displacement_limit"`, `converged` False, and `best_displacement` ≤ 0.85.
5. US-005 the test-local C, C, H surface: a class in the test file with `evaluate(state, *, forces=True, hessian=False)` returning an object with `energy_hartree`, `forces_hartree_per_bohr` (analytic: −∇E × `BOHR_ANGSTROM`) and `hessian_hartree_per_bohr2=None`, as `tests/unit/test_minimize_surfaces.py`'s `SpringWater` does. Template `Molecule(symbols=["C", "C", "H"], …, charge=0, spin_multiplicity=2)`. x0 per mission §5.8: C₀ (0, 0, 0), C₁ (R₀, 0, 0), H₂ = C₁ + 1.15·(cos 70°, sin 70°, 0).

## 3. Implementation Plan (Task List)

- [x] `tests/unit/test_scan_acceptance.py`: the surface class, AC1 (parametrised light/heavy), AC2 and AC3 (parametrised over the two scanners), US-004.
- [x] Print one summary line per scan (stop reason, best, bracket, cutoff, final step, n records, n_grad_calls) for the audit to quote.
- [x] Run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **DO NOT** change anything in `src/`. A failing AC is reported to the lead with the summary lines.
- **DO NOT** assert `|best_displacement − s*| ≤ step_cutoff` or any distance to the peak the stopping rule does not guarantee (red-team F2).
- **DO NOT** loosen an AC threshold (0.02 Å, > 3, the bracket) or swap in a different start or surface to make it pass.
- **DO NOT** use Müller-Brown (one atom: nothing to scan, red-team F11).
- **DO NOT** run AC1 under A1.

## Proof contract

- [ ] `tests/unit/test_scan_acceptance.py` passes. The prototype, for the audit to compare (not asserted): AC1 light — converged, best 0.24, bracket (0.0, 0.48), the 0.48 record a wall, P-RFO deviation 2.9e-4 Å; AC1 heavy — converged, best 0.1625, bracket (0.15, 0.175), final step 0.00625, P-RFO deviation 7.1e-4 Å; AC2 — converged, best 0.6, bracket (0.4, 0.8), identical under A1 and A2; AC3 — converged, best 0.6 (r 2.3), wall at 0.8 (r 2.5), bracket (0.4, 0.8), identical under A1 and A2; US-004 — `displacement_limit` at best 0.8.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.2.0/SPEC.md`: §4 US-010..US-012, §5.8 (surfaces), §5.9 (prototype evidence), §2.3 F2, F3, F9, F10, F11, F15.
- `docs/handoff/v0.2.0.md` §4 (AC1–AC3 as written; AC1 re-worded by TJ Q5).
- TJ Q5 (row `qitem-20261205151150-34978909230c50c4`), option A: "the scanner only brackets and returns best_coords. The AC1 test hands them to the existing GeodesicPRFOOptimizer and checks that the light run and the heavy run each end within 0.02 Å of the pinned saddle."
- Code: `src/eta_tsopt/calculators/analytical.py` (`LEPSCalculator`, `leps_state`, `LEPS_SADDLE_R_ANG`), `tests/unit/test_ac5_leps.py` (the P-RFO call pattern), `tests/unit/test_minimize_surfaces.py` (the test-local calculator pattern).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.2.0.4 (04-scanners)
