---
mission: OPR.0.3.0
name: release-0.3.0
created: "2026-12-06"
---

# Notes - release-0.3.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-06 - mission scaffolded.
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.1) Chain rigid vs Schur measures 2.242e-2 with the full-pinv projection the spec requires; the quoted prototype 2.5e-2 is the active-rows projection (lead ruling A, qitem-20261206011309-3fa8d95fa2364a29). anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.1) For slice 02: probe() passes self._fmax to every task and n_rounds is fixed at 1; the guard must scale fmax by delta over the starting delta and count rounds. _assemble already takes the last round per (index, sign). anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.1) GeodesicMinimizer returns calculator and coordinate failures as stop reasons, not exceptions, so the probe maps them. Pool tasks return failures instead of raising (CoordinateRankError would not unpickle), and arrays unpickled from a child are writeable until rebuilt. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.2) The slip x0 trigger measures any motion from x0, so an unrelaxed x0 under pre_relax=False reads as a slip no halving cures; slices 03 and 04 must hand probe() a relaxed x0 or keep pre_relax=True. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.3) run(): P-RFO consumes initial_mode as a Cartesian vector, so the subspace mode goes through pinv(B_active) at the start point; step_cartesian is a class method, so patching it in tests also reaches P-RFO. AC2 deviations 5.1e-4/1.6e-3 A and 6.4e-4/1.9e-4 A. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.3.0.4) AC1 gate passed on xtb 6.8.0 via the host queue: angle 0.0000 deg, eigenvalues -0.131158,0.321859, decision prfo_jump, 34 grad calls (prototype counted 26; the shipped prober also pre-relaxes and runs +/- tasks). ensure-node skipped pyproject.toml (owned by core_contract), which is expected for the marker edit. anchors: none

## Lore capture

- replans: <filled by the lead at mission close>
- stories: <STORY ids proposed by the scribe, or none>
