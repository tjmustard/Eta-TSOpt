---
intent: "Describe the project in one sentence."
hacf_schema: 1
hacf_type: SystemOfRecord
hacf_updated: "2026-12-05"
---

# Project - eta-tsopt

## Intent

Describe the project in one sentence.

## 1. Introduction & Goals

[Problem statement, solution overview and target audience]

## 2. Confidence Mandate

[What is settled and what is still open]

## 3. Scope

[In scope and out of scope]

## 4. User Stories (Atomic)

[US-NNN stories with their acceptance criteria]

## 5. Technical Specifications

[Architecture, system graph, API contracts and dependencies]

## 6. Negative Constraints

[The "Do NOTs"]

Set at install (2026-12-05, operator row qitem-20261205011928-5a4d580afdda9078 and HACF lead row
qitem-20261205012015-e84eb812). Keep them when the baseline fills this section:
- **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/` (clean room, hard).
- **DO NOT** write to `~/PROJECTS/eta-rxncat`. Eta is read-only: TS copies from it with
  attribution (the eta path and commit) and never writes there.
- **DO NOT** add a copyleft dependency (GPL, AGPL or LGPL, `ase` included). TS is MIT, matching eta,
  and an exact licence gate modelled on eta's `tools/licence_gate.py` is a release gate.

## 7. Risks & Mitigation

[Open risks and their mitigations]

## 8. Success Metrics

[How success is measured]

## Current Core Value Loop

[Baseline: the loop that delivers the product's value today]

## Existing Data Models

[Baseline: the data models in use]

## Established Patterns

[Baseline: the patterns the code follows]

## Identified Technical Debt

[Baseline: known debt and where it lives]

## Product Context

[What the product is, who it serves and how it is used]

TS is **Eta-RxnCat's sister project** (TJ, 2026-12-05). Eta-RxnCat imports it as a dependency, so
TS keeps its interfaces eta-compatible and may reuse eta's own MIT code with attribution
(`docs/Eta-TSOpt_Master_Handoff.md`).

<!-- BEGIN HACF GENERATED: missions-index -->
- release-0.1.0 (OPR.0.1.0)
- release-0.2.0 (OPR.0.2.0)
- release-0.3.0 (OPR.0.3.0)
- release-0.4.0 (OPR.0.4.0)
- release-0.5.0 (OPR.0.5.0)
- release-0.6.0 (OPR.0.6.0)
- release-0.7.0 (OPR.0.7.0)
<!-- END HACF GENERATED: missions-index -->
