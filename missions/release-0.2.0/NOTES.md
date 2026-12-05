---
mission: OPR.0.2.0
name: release-0.2.0
created: "2026-12-05"
---

# Notes - release-0.2.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-05 - mission scaffolded.
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.2.0.1) Trajectory comment line has the key direction twice (run vector, then record +1/-1), as US-003 orders it; read_trajectory parses by position, and a plain key=value dict parser would lose the run vector. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.2.0.1) Pt-Cl cutoff 2.4/230.45 is 0.010414406595790845; the 0.0104145 quoted in mission 5.3 and the slice proof is off in the 7th decimal (no assertion depends on it). anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.2.0.2) RidgeScan: as US-004 is written, a NaN energy in valley_climb is downhill and so becomes the anchor (anchor_energy nan, the next point cannot be uphill); 04-scanners should not hand a NaN to observe_point as a normal point. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.2.0.4) compute_step_cutoff([24.0]) is 0.09999999999999999, not 0.1: an explicit initial_step=0.1 passes the "cutoff >= initial_step" check, and an explicit 0.2 needs one extra halving to reach step <= cutoff (the default 2*cutoff does not). anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.2.0.5) US-002 'no step smaller than initial_step before the first uphill' is asserted from record 1: record 0 is the start and has step_size 0.0 by definition. anchors: none

## Lore capture

- replans: 2
- replan commits: R1 e4bb1fb replans OPR.0.2.0.4 (pre-build amendment, the non-finite-energy guard; no build failed); R2 74dd7ee replans OPR.0.2.0.4 (the rounding-safe cutoff check, after the builder's halt).
- stories: STORY-0005, STORY-0006
