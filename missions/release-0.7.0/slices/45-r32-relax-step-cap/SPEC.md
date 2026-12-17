---
id: OPR.0.7.0.45
slice: 45-r32-relax-step-cap
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Raise the constrained relaxation's default step cap from 200 to 500 through one named constant MAX_RELAX_STEPS shared by the scanners and Subspace2NProber (DIAGNOSIS3: the cap stops all six replayed Pd relaxations, which converge in 209-283 steps; ADR-0074), pinned by the value and by its wiring into the scan record, the route record and every probe relaxation, and accepted on GFN2 by the six captured relaxations and the probe and scan stages on pd_oa_arcl/Me, pd_oa_arbr/H and pd_oa_ari/H converging within 500 steps, with a failure a stop for TJ and nothing tuned."
depends_on: [OPR.0.7.0.36, OPR.0.7.0.39, OPR.0.7.0.40, OPR.0.7.0.41]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/bisection.py, src/eta_tsopt/scan/__init__.py, src/eta_tsopt/probe/subspace_2n.py, tests/unit/test_bisection_scanner.py, tests/unit/test_subspace_2n.py, tests/unit/test_router_wiring.py, research/cores/v0.7.0/tools/measure.py, tests/unit/test_measure.py, tests/unit/test_measure_2r.py, tests/unit/test_measure_r14.py, tests/unit/test_measure_r19.py, tests/unit/test_measure_r21.py, tests/unit/test_measure_r22.py, tests/unit/test_measure_r23.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Raise the constrained relaxation's step cap from 200 to 500 (W01, the relaxation fix from DIAGNOSIS3)

## Intent

TJ, decision 1, verbatim: **"Diagnose + fix in v0.7.0 (Rec)"** (advisor row `qitem-20261214024044-91302b3ae6a847c4`; mission §2.4 R31). Slice 36 did the diagnosis. Its `research/cores/v0.7.0/DIAGNOSIS3.md` was audited PASS at `dfff3c7` (`slices/36-r31-pd-relax-diagnosis/proof/36-qa.md`). This slice is the fix.

What the audited report found (read the report; this is a summary):
- **The cause is the cap.** All six failing relaxations it replayed (the `2:direct` probe and the A2 scan on `pd_oa_arcl/Me`, `pd_oa_arbr/H` and `pd_oa_ari/H`) stop on the 200-step `max_relax_steps` cap with gmax still above threshold.
- **A larger cap fixes all six.** With a 1000-step cap and nothing else changed, all six converge, in 283, 227, 254, 209, 277 and 268 steps (probe and scan per run, in that order: Cl, Br, I).
- **Nothing else fixes all six.** A looser threshold and an exact start Hessian do not, and dropping the constraint leaves the constrained surface.
- **The proposed fix:** the default goes from 200 to 500 at `Subspace2NProber.__init__` (`probe/subspace_2n.py:439`) and at the scanners' shared `_BracketedScanner.__init__` (`scan/bisection.py:106`).

The cap is used only in the minimiser's stop test and its diagnostics (`opt/minimize.py:314`, `:370`; the auditor verified this). So the change can only let a relaxation that fails today run longer. It cannot change one that converges in 200 steps.

Mission §2.4 R31, R32 (slice 45, batch 3), R36; ADR-0019.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The seam is two defaults**, both read at `self._max_relax_steps` and passed straight to `GeodesicMinimizer(max_steps=…)`: the prober at `subspace_2n.py:571` and `:603` (the task settings), the scanner at `bisection.py:441`.
  - No `src/` caller passes `max_relax_steps`. The router builds both objects from caller kwargs only (`router/universal.py:299`, `:611`). Case B's scanner and Tier 1.5's seed handoff use `BracketedBisectionScanner()` and `Subspace2NProber()` (`subspace_2n.py:777`, `library/seed.py:66`, `:224`).
  - So one constant reaches every default path. Every explicit override stays as it is: the tests' `max_relax_steps=1` and `0`, and `test_router_wiring.py:206`.
- **No test pins 200 on these two defaults** (grep of `tests/` for `200`/`201` at `d1b11f3`). `test_measure_r14.py:340` pins `GeodesicMinimizer`'s own `max_steps` (200), which this slice does not change.
- **But the frozen measure tool records 200 as the default** (R39). `research/cores/v0.7.0/tools/measure.py` passes `max_relax_steps=200` to the scanner and the prober and labels it `default`, so its `settings_record` raises at 500, and 12 tests fail. Item 7 is the fix, simulated by resolve: 2020 passed, 2 skipped.
- **The fix is measured, not guessed.** The six relaxations converged on GFN2 with the cap alone raised, and the replays matched the record. The acceptance below repeats that under the shipped default.
- **Below 10:**
  - The report replayed only the first failing relaxation of each stage. Displaced probe tasks and later scan points are untested until item 5's stage runs.
  - Slice 41's first step changes which scan points are relaxed (DIAGNOSIS3, Interaction). So item 5's scan runs a path no record holds, and that is the path slice 46 will run.

## Mini-requirements

1. **One named constant.** Add `MAX_RELAX_STEPS: Final = 500` to `src/eta_tsopt/scan/bisection.py`, beside `FMAX_SCAN`, with this docstring: "Step cap of each constrained relaxation in the scan and the probe (ADR-0074; DIAGNOSIS3: 200 stopped all six replayed Pd relaxations, which converge in 209-283)."
   - Export it from `eta_tsopt.scan` (`__init__.py` import and `__all__`).
   - **Why one constant:** the probe already imports `FMAX_SCAN` from `eta_tsopt.scan` (`subspace_2n.py:46`). Sharing one name keeps the two defaults from drifting, and the test reads it once.

2. **The two defaults.**
   - `_BracketedScanner.__init__` (`bisection.py:106`): `max_relax_steps: int = MAX_RELAX_STEPS`. Both scanners take it, because A1 (`CartesianSingleCoordScanner`) and A2 (`BracketedBisectionScanner`) share this constructor.
   - `Subspace2NProber.__init__` (`subspace_2n.py:439`): `max_relax_steps: int = MAX_RELAX_STEPS`, imported from `eta_tsopt.scan`.
   - Each docstring's `max_relax_steps:` line names the default: "Step cap of each relaxation; default `MAX_RELAX_STEPS` (500)."
   - The validation is unchanged (`>= 1`, and the prober's int check).

3. **Unit tests, the value pin and the wiring** (resolve's ruling on the value pin, R36 ruling 1):
   - **The value:** in `tests/unit/test_bisection_scanner.py`, assert `MAX_RELAX_STEPS == 500`. Through `inspect.signature`, assert that the `max_relax_steps` default of `BracketedBisectionScanner.__init__` and of `CartesianSingleCoordScanner.__init__` is `MAX_RELAX_STEPS`. In `tests/unit/test_subspace_2n.py`, assert the same for `Subspace2NProber.__init__`.
   - **The scanner's record:** a default `BracketedBisectionScanner()` scan on a surface the file already uses reports `diagnostics["max_relax_steps"] == 500`.
   - **The route's record:** in `tests/unit/test_router_wiring.py`, a router built with no `max_relax_steps` in `scanner_kwargs` has `settings["max_relax_steps"] == 500` in its scan record. If `SCAN_KWARGS` sets it, the test drops it for this case.
   - **The prober's relaxations:** in `tests/unit/test_subspace_2n.py`, a default `Subspace2NProber(mode="relaxed")` probe on a calculator the file already uses passes `500` to every relaxation. Show this by wrapping `eta_tsopt.probe.subspace_2n._relax` with `monkeypatch`, recording its last argument and calling through, so that the x0 pre-relaxation and every displaced task are checked. An explicit `max_relax_steps=7` passes 7.
   - Each test fails at Start: the value is 200 and the records read 200.

4. **What the unit tests cannot show** goes to item 5, and PROOF.md says so. The cap is used only in the stop test, so no calculator-free test can show more than that the value reaches the stop test. Slice 36's R6 found no clean case on the suite's soft-mode `ChainCalculator` that needs more than 200 steps. No new toy surface is required.

5. **The GFN2 acceptance** (DIAGNOSIS3's, on the committed fix). Three host jobs, one per run: `pd_oa_arcl/Me`, `pd_oa_arbr/H`, `pd_oa_ari/H`. Each runs through `bin/hacf-host.py` with `uv run --frozen python -I`, with a budget of 8000 gradients and 0 Hessians, on a clean clone of the fix commit.
   - **Inputs (checked first):** slice 36's pinned inputs under the host state root's `.hacf/ts-hacf/runs/v0.7.0/diagnosis3/inputs/`, with `sha256sum -c inputs.sha256` giving 0 mismatches, and its captures `out/<run>/capture_probe.npz` and `capture_scan.npz`. Record each capture's sha256 in PROOF.md before the jobs. A mismatch or a missing file is a stop, and no input is regenerated.
   - **The script:** in a scratch dir `relaxfix/` beside `diagnosis3/`, not committed. It may adapt slice 36's `diag3.py`, which this rig wrote. Its sha256 goes in PROOF.md.
   - **A (the six):** run each captured relaxation with its stage's frozen primitives and threshold. The cap is the one the shipped default object resolves, read from the object and not typed. Pass: all six converge with `n_steps <= 500`. Quote each count beside V1's (283, 227, 254, 209, 277, 268). An equal count is expected because the path is deterministic. A different count that still converges is reported, not failed.
   - **B (the stages):** build x0, the actives and the direction as slice 36's replay did, from the pinned inputs. Run the router's two stages with defaults only: `Subspace2NProber(mode="relaxed").probe(…)` and `BracketedBisectionScanner().scan(…)`, with no `max_relax_steps` passed. Pass:
     - the probe's x0 pre-relaxation and every displaced task converge, so the probe does not end in `relaxation_failed`;
     - the scan's `stop_reason` is not `relaxation_failed`;
     - every relaxation's `n_steps <= 500`.

     Quote per run: the probe's gradient count, its result's outcome and the largest `n_steps`; the scan's `stop_reason`, its records, its bracket and the largest `n_steps`. The probe's outcome and the scan's stop are reported, not judged, past the relaxation test.
   - **Refuted, and a stop:** a relaxation that does not converge, or one that needs more than 500 steps, in A or B. The hand-back carries the figures, and the lead takes them to TJ. Nothing is tuned: no larger cap, and no threshold, Hessian or constraint change.
   - A tripped budget is a setup failure. Resubmit that run as two jobs, one per stage, and say so in PROOF.md.

6. **Lore.** ADR-0074 (PROPOSED, filed by resolve with this slice, R36) is the decision. The builder files no lore.

7. **The frozen measure tool keeps its records (R39).** Slice 21's `research/cores/v0.7.0/tools/measure.py` passes `max_relax_steps=200` explicitly, to the scanner (item 2, and `measure_2r.py` through it) and to the prober (item 3). Its `settings_record` labels that value `default` and raises `ValueError` when a `default` value differs from the live signature default (`measure.py:352-353`). So at 500 the tool's items 2 and 3 and `measure_2r.py` cannot run, and 12 tests fail: 5 in `test_measure.py` and 7 in `test_measure_2r.py`. The runs themselves are unchanged, because the tool passes 200. Only the label check breaks.
   - **`measure.py`, the only change to it:** above `settings_record`, add

     ```python
     # Defaults the library changed after these runs were measured (R39; ADR-0074 raised the cap to
     # 500). The tool still passes each value explicitly; its label is checked against the default
     # it was measured under, so every committed record stays as it ran.
     _MEASURED_DEFAULTS: Final = {
         (BracketedBisectionScanner, "max_relax_steps"): 200,
         (Subspace2NProber, "max_relax_steps"): 200,
     }
     ```

     and in `settings_record`, on the line before `why = None`: `default = _MEASURED_DEFAULTS.get((target, key), default)`. The `SETTINGS` values, the record's keys and its labels are unchanged.
   - **`tests/unit/test_measure.py`:** below `_ADDED_AFTER`, add `_CHANGED_AFTER`, keyed by `target.__qualname__`, with `(measured default, live default)`: `{"BracketedBisectionScanner": {"max_relax_steps": (200, 500)}, "Subspace2NProber": {"max_relax_steps": (200, 500)}}`, and a comment naming R39. In `test_settings_cover_signatures`, for a listed key: assert the live default equals the second value and `tool._MEASURED_DEFAULTS[(target, key)]` equals the first, then label against the measured default.
   - **The pins (R27's search, repeated for `measure.py`: path literals and blob ids over `tests/`, `research/`, `tools/`, `src/`):** six pins and no others.
     - `test_measure_2r.py::test_slice21_tools_unchanged` drops `measure.py` from its list and keeps `measure_report.py`.
     - In `test_measure_r14/r19/r21/r22/r23.py`, `measure.py` leaves `FROZEN` and joins the end of `R32_EDITABLE`. Its blob at `83c772e` and at `d57b3d8` is the same, and this slice's subject ends `(OPR.0.7.0.45)`, one of `R32_TAGS`, so `test_changed_only_by_r32_slices` holds.
     - `measure_report.py` and `measure_2r.py` stay in `FROZEN`, and are not edited.
   - **The records:** every committed `run.json` stays byte-identical, and `test_committed_runs` and `test_committed_run` pass unedited. Their records read `max_relax_steps: 200, source: default`, which was true when they ran.

## 3. Implementation Plan (Task List)

- [x] Write item 3's tests, and watch them fail at Start (200).
- [x] Item 7 with items 1 and 2, in the same commit: the frozen tool fails the moment the default changes.
- [x] Items 1 and 2; run `test_bisection_scanner.py`, `test_subspace_2n.py`, `test_router_wiring.py` and the scan and probe suites.
- [x] Commit by explicit path as `(OPR.0.7.0.45)`, then run the oracle as a host job on the committed tree.
- [x] Check item 5's inputs, then run its three host jobs on the committed fix and quote A and B in PROOF.md.

## 4. The Negative Space (Constraints)

- **DO NOT** change `GeodesicMinimizer`'s default `max_steps`, `FMAX_SCAN`, `FMAX_PROBE`, `TRUST_RADIUS_MAX`, the start Hessian or the frozen constraint. The report rules each of them out.
- **DO NOT** pick a value other than 500, and **DO NOT** raise the cap after a failed acceptance (item 5: a stop for TJ).
- **DO NOT** pass `max_relax_steps` explicitly in the router, Case B or the seed handoff. The default is the fix.
- **DO NOT** add a probe diagnostics key or change any record's key set. The scan record already carries `max_relax_steps`.
- **DO NOT** run the panel or any `run_metal.py` run (slice 46), and **DO NOT** edit slice 36's report, captures or inputs.
- **DO NOT** edit `measure.py` beyond item 7's table and line, `measure_2r.py`, `measure_report.py` or any committed `run.json`; **DO NOT** pass `max_relax_steps` differently in a frozen tool.
- **DO NOT** file lore, and **DO NOT** stage another seat's file.

## Proof contract

- [x] Item 3's tests: each FAILED at Start and PASSED at the fix commit (quoted).
- [x] `git diff <Start> -- src/` touches only `scan/bisection.py`, `scan/__init__.py` and `probe/subspace_2n.py`, and `grep -n "MAX_RELAX_STEPS" src/eta_tsopt` shows the constant, its export and the two defaults.
- [x] Item 5: the input checks (0 mismatches, capture sha256 values), the script's sha256, the three jobs' names, exits and gradient counts, and A's six counts against V1's. B's per-run lines. Every relaxation converged, with `n_steps <= 500`.
- [x] Item 7: `git diff <Start> -- research/cores/v0.7.0/tools/` touches only `measure.py`, with item 7's table and line; `git diff --exit-code <Start> -- research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r` exits 0; `test_measure.py` and `test_measure_2r.py` PASSED (they had 12 failures with items 1 and 2 alone, R39).
- [x] The oracle exits 0 on the committed tree.

## Source material

- `research/cores/v0.7.0/DIAGNOSIS3.md` @ `dfff3c7` (Summary, Variants, Cause, Proposed fix); `slices/36-r31-pd-relax-diagnosis/proof/36-qa.md` (the accepted deviation and the fix reasoning); slice 36's `PROOF.md` (the inputs' sha256 list, the host jobs).
- Mission §2.4 R31, R32, R36, R38, R39; ADR-0019 (amended by ADR-0074), ADR-0023.
- `research/cores/v0.7.0/tools/measure.py` (`SETTINGS`, `settings_record`); `tests/unit/test_measure.py` (`_ADDED_AFTER`, `test_settings_cover_signatures`).
- `src/eta_tsopt/scan/bisection.py` (`_BracketedScanner.__init__`, `_make_point`, the diagnostics), `src/eta_tsopt/probe/subspace_2n.py` (`__init__`, `_relax`, the task settings), `src/eta_tsopt/router/universal.py` (`_scan`, the probe stage).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 3, R36); replanned R39 (item 7, the frozen measure tool; touches; task list; negative space; proof contract)

## Dependencies

- OPR.0.7.0.36 (36-r31-pd-relax-diagnosis): `DIAGNOSIS3.md`, the pinned inputs and the captures.
- OPR.0.7.0.39 (39-r32-check-records) and OPR.0.7.0.40 (40-r32-trajectories): R32's order, so that the acceptance runs on the code slice 46 ships.
- OPR.0.7.0.41 (41-r32-scan-first-step): item 5B's scan relaxes the points slice 41's first step chooses (R36 ruling 2).
