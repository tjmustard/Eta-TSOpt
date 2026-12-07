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

- replans: <filled by the lead at mission close>
- stories: <STORY ids proposed by the scribe, or none>
