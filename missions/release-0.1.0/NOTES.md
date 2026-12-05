---
mission: OPR.0.1.0
name: release-0.1.0
created: "2026-12-05"
---

# Notes - release-0.1.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-05 - mission scaffolded.
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.1) ruff check and format run from the repo root also scan .agents/ and docs/, which fail; pyproject now has a tool.ruff extend-exclude for both. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.1) .gitignore has no __pycache__ rule for src/ or tests/ (only .agents/), so stage explicit paths until a rule is added. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.1) mypy, a spec-required dev dependency, locks pathspec 1.1.1 (MPL-2.0); the slice 02 licence gate will meet it on the dev profile. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.3) Muller-Brown references rounded to 4 decimals are not stationary to 1e-2: curvatures of about 1e3 give gradient norms up to 0.14 at the rounded minima although the true roots lie within 4e-5; assert gradients at the refined root, not at the rounded point. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.3) .gitignore ignores __pycache__ only under .agents/, so src/ and tests/ bytecode shows as untracked and fills the updater unmapped list; stage explicit files, never directories. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.4) resources.files() on a fake fairchem.core needs a spec built with spec_from_file_location and submodule_search_locations; a bare ModuleType in sys.modules has no resource reader anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.4) tests/unit/conftest.py ase guard is session-wide once loaded, so a combined unit+integration run on a host with fairchem could fail if the UMA smoke loads ase in-process anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.5) Dropping dihedrals over a > 175 deg angle leaves cumulenes and internal alkynes rank deficient: allene gives CoordinateRankError (expected 15, got 12) and 2-butyne (24, got 23); propyne, CO2 and acetylene build. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.5) The Morse weight puts a joining distance below SVD_CUTOFF for far fragments: two H2 build at 5.5 A and raise CoordinateRankError at 6.0 A. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.5) networkx ships no type stubs; coords/geodesic.py imports it with a type-ignore comment rather than adding a types-networkx dependency. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.2) A test that loads a tools/ script by file path must put the module in sys.modules before exec_module, or its dataclasses fail to build anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.2) The gate resolves rdkit from its License field and scipy from the bare BSD classifier, so both depend on the names and classifiers tables staying exact anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.8) Back-transform iteration counts depend on the random displacement: a prototype that shares one rng across cases gives butatriene 4, a fresh default_rng(20261205) per case gives 3. anchors: none
- 2026-12-05 [field-note] (agent:hyper-execute, slice OPR.0.1.0.6) Spec step rule: when |dE_pred| <= 1e-12 and dE > 0 the step is rejected with rho = 1, so R does not shrink and the same step repeats to max_steps; likewise a rejected unscaled step shorter than R/2 would be re-evaluated unchanged. Neither was seen in the slice 06 test surfaces. anchors: none

## Lore capture

- replans: 4
- replan commits: R1 84fa0e2 replans OPR.0.1.0.3; R3 fbc9ce8 replans OPR.0.1.0.5 and adds 08; R4 28a25c2 replans OPR.0.1.0.6 into 07; R5 33c9f59 replans OPR.0.1.0.7. R2 was not an R14 replan.
- stories: STORY-0001, STORY-0002, STORY-0003, STORY-0004
