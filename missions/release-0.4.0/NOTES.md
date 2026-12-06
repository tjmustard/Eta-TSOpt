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

## Lore capture

- replans: <filled by the lead at mission close>
- stories: <STORY ids proposed by the scribe, or none>
