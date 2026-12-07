---
mission: OPR.0.6.0
name: release-0.6.0
created: "2026-12-07"
---

# Notes - release-0.6.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-07 - mission scaffolded.
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.6.0.1) GeodesicMinimizer turns a CalculatorError into a result, so a caller that must propagate it has to keep the exception itself; the core surrogate P-RFO is start-sensitive (soft shear and spectator modes). anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.6.0.2) GeodesicInternals(symbols, prims).values(x) needs build(x) first (CoordinateError otherwise). The surrogate IRC R-end (fragments about 7 A apart, tilted) is not Tier 1 eligible (fit over 0.5 A), so AC1/AC2 use surrogate.reactant() as R. The F5 match rule ignores extra bonds, and with no forming bond its R-end test can never hold. anchors: none
  - (agent:hyper-audit, 2026-12-07) The last sentence describes the pre-R2 rule and is superseded: replan R2 (3f20cd5, ADR-0050) amended F5, and 90e75d7 applies it as `_ends_match`, audited PASS.
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.6.0.2) Context checkpoint (builder): all slice 02 tasks and the R2 fix are done and handed off (row qitem-20261207133840-81dc2bad); no next build task. base 45d48ee, fix 90e75d7. Files: router/__init__.py, router/universal.py, tests/unit/test_router.py, tests/integration/test_universal_router.py, ledger and progress files. anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.6.0.4) route --max-grad-calls only stops later stages, so a route that succeeds in its first stage still exits 0 however small the budget. anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.6.0.5) RDKit MMFF drops inter-fragment terms by default, so a two-fragment constrained placement can swing one fragment into the other; pass ignoreInterfragInteractions=False. anchors: none

## Lore capture

- replans: 8
  - R1 45d48ee (replans OPR.0.6.0.6): slice 01 audit gaps; computed-record inputs/env path rules, template_id fullmatch, truthful relax_converged, landed in slice 06.
  - R2 3f20cd5 (replans OPR.0.6.0.2): the F5 reaction-match rule amended (ADR-0050).
  - R3 4a1d254 (replans OPR.0.6.0.3): unique candidate id `<run_id>:<n>:<key>` and three silences.
  - R4 7e2c9a2 (replans OPR.0.6.0.4): slice 03 audit gaps (a theory path refused when staging) land in slice 04.
  - R5 f2cfc59 (replans OPR.0.6.0.6): slice 04 audit CLI exit rules (ADR-0051) land in slice 06.
  - R6 7ae81e4 (replans OPR.0.6.0.6): three named audited-test edits after the builder halted.
  - R7 f799973 (replans OPR.0.6.0.5): Tier 1 picks core matches by the active rule first (ADR-0052); the DA diene-reversed twin tied on fit.
  - R8 6e16fb4 (replans OPR.0.6.0.5; adds slice 07): the release bump broke test_shipped_priors_r5.py:62, which pinned mined records to the current version; slice 07 pins the mining release (MINED_BY). Includes the one mission.yaml swap TJ allowed (row qitem-20261207210125-2ccaee7a).
- stories: none
  - none proposed: 8 replans; 7 story drafts for R1-R7 sit outside the repo, because the lore gate needs a non-bypass session (TJ's call).

## Errata

- Slice 05 item 1 named the isoprene + ethylene product 4-methylcyclohexene; it is 1-methylcyclohexene (the methyl sits on the new ring alkene carbon). The item's structural rules already fixed the product; R7 corrected the name.
- Slice 06 proof line 3 anchored "unchanged" at 92ed3fa, although audited slices 03 and 04 changed overlay.py and `__init__.py` after it. The intended reading (only items 1-5 changed in this range) held; the auditor ruled it a wording defect.
- The first GFN2 AC1 pass (slice 05, before R7) picked the right DA map on isoprene by about 1e-6 A over its diene-reversed twin. After R7 the pass rests on the active rule.
