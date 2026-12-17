# PROOF - OPR.0.7.0.43 The sparse band zooms on an ill-defined peak (TJ #7; W07)

## What this proves

Start = `ee76f64`. Code commit `3990834` (`band_guess.py`, `panel_report.py`, new `tests/unit/test_band_zoom.py`, `tests/unit/test_v070_runs.py`). Ledger and progress commit `c1d189d`. Then the audit-ready commit (this file).

- **Oracle** at `c1d189d`, clean clone `~/.hacf/ts-hacf/runs/v0.7.0/slice43/clone` (`oracle.sh`, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` 0; pytest **2092 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (712 files); `mypy` 0 (55 files). Log `~/.hacf/ts-hacf/runs/v0.7.0/slice43/oracle.log`.
- **`tests/unit/test_band_zoom.py`** (12 PASSED, no calculator job; LEPS relax plus the IDPP seed, `ClimbingImageNEB.optimize` patched to scripted bands): `test_threshold_scales_with_spacing_squared` (0.5, 0.02, 0.005 to 1e-12), `test_arc_seed_ends_steps_and_peak`, `test_edge_rule` (original end at any margin; parent image by margin; tie to the lower row), `test_no_zoom_keeps_todays_record`, `test_one_zoom_resolves`, `test_cap_stops_at_two_zooms`, `test_failed_zoom_hands_on_l0`, `test_zoom_calculator_error_does_not_fail`, `test_l0_calculator_error_keeps_today`, `test_edge_window_zooms_on_row_0_and_2`, `test_unconverged_l0_has_no_zoom`, `test_constants_match_adr_0073` (reads `lore/ADRs/ADR-0073-*.md`).
- **`tests/unit/test_band_guess.py`:** 32 PASSED, unedited (`git diff ee76f64 -- tests/unit/test_band_guess.py` empty).
- **`tests/unit/test_v070_runs.py`:** PASSED, with `test_panel_band_line` (the `BAND` line after `RUN`, `levels=n/a` for an older record, no line without a `band.json`); `test_panel_records_regenerate` still passes (no committed `PANEL.md`).
- **ADR-0073:** `hyper_lore.py show ADR-0073` prints `status: CANON`.
- **`git diff --exit-code ee76f64 -- src/`** exits 0.
- **Frozen tools:** `measure*.py` and committed records untouched; `test_measure_r14.py::test_changed_only_by_r32_slices[band_guess.py]` passes once the commit subject ends `(OPR.0.7.0.43)` (it failed on the uncommitted tree, as slice 38 item 4 says).
- **Ledger:** `ensure-node --from-spec` exit 0 (`library` written); `hypergraph_updater.py --from-diff ee76f64 --apply --slice OPR.0.7.0.43` exit 0: `library` dirty, `router` needs_review; `unmapped`: mission and slice PROGRESS and SPEC, `spec/active`, `spec/archive`, `spec/compiled/architecture.yml`. `hyper_spec.py progress --event executing` and `--event executed` exit 0.
- **Licence log (2026-12-14):** no third-party code, data or paper read; nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. **Spacing and threshold on an unconverged level** are recorded (they need no peak); the peak fields, `edge` and `ill_defined` are `null`. A calculator-error level records `null` for all of them. The spec says only "the peak fields and `ill_defined`".
2. **`peak_ill_defined`** is the `ill_defined` of the last level that was tested (not null), so a zoom that ends `max_iter` leaves L0's `true`.
3. **A calculator error at L0** also writes an L0 `refinements` entry (`stop_reason: calculator_error`); today's keys, `failure`, `failing_image.xyz` and exit 1 are unchanged. A zoom's error writes no `failing_image.xyz`; its row is in its entry.
4. **`BAND` line** only when `band/band.json` exists (a run without one gets none), so an existing synthetic-run test is unedited. Margins and thresholds print `.4f`, `null` for none.
5. **An L0 peak tie's higher neighbour** also goes to the lower row (`d_peak_neighbour_ang`).

## Residue

No GFN2 run or host job. Whether a zoom flips a verdict on Pd is slice 46's. Slice 44's files were not touched.

## Artifacts

- proof/43-qa.md - qa PASS: oracle host job at b652058: 2092 passed, ruff/format/mypy 0; zoom checked on a real LEPS CI-NEB
