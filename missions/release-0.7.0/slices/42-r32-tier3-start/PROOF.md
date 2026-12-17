# PROOF - OPR.0.7.0.42 Tier 3 starts from the best point the route has reached (TJ #6; W06)

## What this proves

Start = `19a9978`. Code commit `6bd98ae` (src: `router/universal.py`; tests: new `tests/unit/test_tier3_start.py`; SPEC/PROGRESS; ledger). Then the audit-ready commit (this file, notes).

- **Oracle** at `6bd98ae`, clean clone `~/.hacf/ts-hacf/runs/v0.7.0/slice42/clone` (`oracle.sh`, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` 0; pytest **2079 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (710 files); `mypy` 0 (55 files). Log `~/.hacf/ts-hacf/runs/v0.7.0/slice42/oracle.log`.
- **New tests** (`tests/unit/test_tier3_start.py`, 12 PASSED, no GFN2): `test_the_pick_after_a_refused_stage` (guess refused `mode_count`, start = scan frame of smallest fmax, `excluded_stages == ["guess"]`, runner-up = scan's second best), `test_the_exclusion_is_by_stage_not_by_radius`, `test_every_named_refusal_excludes[not_distinct|not_below_ts]`, `test_a_stage_not_refused_keeps_its_candidates` (`not_converged`), `test_no_candidate_starts_at_x0`, `test_the_tie_goes_to_the_earlier_frame`, `test_lanczos_frames_of_a_stage_count`, **`test_route_result_does_not_depend_on_a_recorder`** (F4 parity: XYZ recorder vs none, equal `tier3_start`, TSResult fields, call counts, and equal `diagnostics` once `traj` and check `geometry` are removed), `test_no_tier3_no_record`, **`test_attached_candidates_are_passive[False|True]`** (P-RFO and Lanczos on the surrogate: same grad/hess calls, steps and geometry with `_Candidates` as with a recorder that drops every frame).
- **Unedited tests:** `git diff --exit-code 19a9978 -- tests/unit/test_router.py tests/unit/test_router_wiring.py tests/unit/test_traj.py tests/unit/test_check_records.py` exit 0. All four PASSED (92 passed with the router, wiring, traj and check-record files, run before the commit). No existing test pinned Tier 3's start at `x0` on a route with an eligible candidate.
- **Same point (item 1), slice 40's frame code.** Each frame's `x`, `energy_eh`, `fmax_eh_per_ang` and `n_neg` are the values of one evaluated point:
  - P-RFO, `opt/prfo.py` (the accepted frame): `self._frame(x, gradient, energy, n_steps, float(values[followed]), n_negative, True, radius)`. `n_negative` is `sum(values < _NEGATIVE_EIGENVALUE)` of `h_r`, built from `hessian` at `x` (`coords.hessian_to_internal(x, hessian, gradient)`); `gradient` and `energy` are those of `x`. `_frame` takes `fmax` from `gradient_norms(gradient)`. The rejected frame (`..., n_negative, False, radius)`) is `accepted=False`, so never a candidate; the end frames (`..., None, None, True, radius)` and the refresh-limit stop) carry `n_neg=None` or are not the stepping point, and `n_neg != 1` excludes the former.
  - Lanczos, `opt/lanczos.py`: `self._frame(x, gradient, energy, n_steps, lanczos, True)`, `n_neg = int(theta1 < 0) + int(theta1 < 0 and theta2 < 0)` from the Ritz values of the Lanczos run **at this `x`**. The rejected frame is `..., lanczos, False)`.
  - **Stated limit (R32 F5's question):** P-RFO's `n_neg` counts eigenvalues of the **Bofill-updated** Hessian (approximate between refreshes); Lanczos's is 0, 1 or 2 from two Ritz values. They are not the same quantity. Both are at the frame's own point, so both are candidate sources, and the limit is stated here and in `_Candidates`'s docstring.
- **`git diff 19a9978 -- src/` touches only `src/eta_tsopt/router/universal.py`** (+159 -11): `_Candidate`, `_Candidates`, `_Tee`, `_REFUSED_TESTS`; `_Route` gets `candidates` and `recorder`; `route()` builds the route's recorder; `_stage_kwargs(kwargs, run, stage)` always adds the recorder; `_run_stage` marks a refused stage after its check is appended; `_tier3` picks the start and writes `tier3_start`.
- **R39 / frozen tools:** no file under `research/` or any `measure*.py` touched (diff name-only above: six paths, none of them).
- **Ledger:** `ensure-node --from-spec` exit 0 (`library` written; `router/universal.py` skipped: owned by `router`). `hypergraph_updater.py --from-diff 19a9978 --apply --slice OPR.0.7.0.42` exit 0: `library`, `router` dirty. `unmapped`: mission/slice PROGRESS and SPEC, `spec/active`, `spec/archive`, `spec/compiled/architecture.yml`. `hyper_spec.py progress --event executing` and `--event executed` both exit 0.
- **Licence log (2026-12-14):** no third-party code, data or paper read; nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. **`n_candidates` means every candidate kept** (before exclusion); `n_excluded` is how many of them a refused stage removed, so eligible = `n_candidates - n_excluded`. The spec does not say which; I chose the one that makes `n_excluded` a subset.
2. **`order` is the arrival index among every frame the route's recorder received** (kept or not), not among kept candidates. Deterministic, and equal with or without a caller recorder (the tee forwards every frame).
3. **The router now always passes a recorder to every stage** (`_stage_kwargs` no longer returns without one). The prober's `record=` flag is therefore always on, so its tasks buffer relaxation frames; they go nowhere without a caller recorder. The scanner is still built in `__init__` with the caller's recorder only (it frames no `.prfo` or `3.lanczos` stream), so `test_router_wiring.py:424` (`_scanner` type) passes unedited.
4. **`_stage_kwargs` gained a `run` argument** (private; every call site updated).
5. Stage of a candidate comes from its stream prefix (`guess.prfo` -> `guess`, `1.5.prfo` -> `1.5`, `2_direct.prfo` -> `2:direct`, `3.lanczos` -> `3`); an unknown prefix is ignored.

## Residue

No scan, GFN2 or panel run. Whether the new start helps is judged in slice 46 after slice 45 (F14). Slice 44's files were not touched.

## Artifacts

- proof/42-qa.md - qa PASS: Auditor oracle 2079 passed; no-recorder routes byte-equal to Start with x0 forced (6 routes); F4 parity unstubbed
