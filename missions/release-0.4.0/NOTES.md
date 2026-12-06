---
mission: OPR.0.4.0
name: release-0.4.0
created: "2026-12-06"
---

# Notes - release-0.4.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-06 - mission scaffolded.
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.4.0.1) IDPP: scipy has no stubs and none may be added, so the import carries type: ignore[import-untyped]; the objective floors d at 1e-12 so a line-search probe at a collision stays finite; the new tests take 0.27 s in all. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.4.0.2) AC2 fixture: with the proper row-vector Kabsch (U Vt) the generator reproduces the R1 figures exactly; swapped linear min 0.441 A is H14-H15 (C5 CH2) at image 5, so only the all-four-CH2 reversal gives a seed-stable overlap. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.4.0.6) Improved tangent can be zero when E is flat (V_IDPP=0 path); _improved_tangent falls back to the central difference t+ + t-, the spec is silent. Not triggered on the DA fixture; LEPS converges at iteration 0 either way. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.4.0.3) idpp_seed aligns the product onto the reactant (Kabsch), so on LEPS the band equals the linear path between the ALIGNED ends, not the raw minima; resolve P1 ran on the raw linear path. Same switch iteration (59) on that path, then 75 vs 69 iterations because the spec resets dt and the positive count at the switch and the prototype does not. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice 04-b0-lanczos) Spec test 8(a) needs tol_abs=0, tol_rel=0 to reach the exact lowest eigenpair at max_iter=n: with the defaults Lanczos stops at residual ~1e-2|theta| and theta1 is off by ~1e-3 (n=12, 30). anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.4.0.5) AC1 on slice 04 B0: sample 35/40 own 34/40 (matches prototype); calibration 166/200 + 198/200 = 0.9100 vs prototype 165 + 198 = 0.9075 (shipped B0 differs by one run); both clear the 0.75 bar, nothing tuned; two tests ~2.8 s. anchors: none

- 2026-12-06 [lead] TJ answered Q4 (CI-NEB spring units) at release, verbatim: "Ha, as written" (advisor row qitem-20261206215250-fe15ac56). K_SPRING stays 0.1 Eh/Å² as built; no re-run needed. TJ approved v0.4.0 ("I approve Eta-TSOpt v0.4.0 readme changes"; "A: push main (Rec)"), and main was pushed to ba209f0.

## Errata (lead, mission close; the audited specs are left as written)

- Resolve's prototype evidence P2/P2b/P2c (AC2 figures and "band fragile, 8/18") used an inverse Kabsch rotation and interpolated to a misaligned product. It is withdrawn and corrected by P2r in R1 (820d290). EVIDENCE.md marks it WRONG/WITHDRAWN. ADR-0031's original rationale ("band measured fragile") rested on it; R3 amended the body, and its standing is TJ's at the lore batch.
- ADR-0028's graph title still reads "Cartesian finite-difference HVP (Q3-A)". Its body records TJ's Q3-C (R2). The lore tool has no retitle verb, so this is for TJ's lore batch.
- Slice 03's prototype comparison: the AC3 ci_dev change against P1 (2.73e-3 → 1.52e-4 Å) comes from the aligned-end seed alone. The FIRE reset at the switch explains only the raw-path iteration count (75 vs 70; P1's "69" is a 0-based index). AC3's ts_dev equals ci_dev because the P-RFO took 0 steps (slice 03's audit).
- Slice 05, task 2, says to record the AC1 lines "in the slice progress". They are in the NOTES field note and the qa proof (slice 05's audit; accepted).
- Known gaps for later, not defects against the spec:
  - on a band calculator error, find_ts_b1 seeds the P-RFO from the climbing image where §4.3 says "the highest interior image" (an untested corner; slice 03's audit);
  - a non-converged B1 TSResult can carry energy_ha NaN, which eta's adapter must not assume is finite;
  - the P-RFO is weak from far collinear starts (mission §7 R6), which matters for the v0.6.0 router.

## Lore capture

- replans: 3
- replan commits: R1 820d290 replans OPR.0.4.0.2 (AC2 fixture figures did not reproduce; proto Kabsch inverted; fixture re-derived); R2 080eaf3 replans OPR.0.4.0.4 (TJ Q3 "C: B, fall back to A": internal-first HVP with per-product Cartesian fallback; slice 05 wording); R3 42f4064 replans OPR.0.4.0.3 (TJ Q5 "A: band + fallback (Rec)": new slice 06 band IDPP, B1 seeds from it).
- stories: STORY-0009, STORY-0010, STORY-0011
