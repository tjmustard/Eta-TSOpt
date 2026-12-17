# PROOF - OPR.0.7.0.35 Three measurements after DIAGNOSIS2 (Ni/Rh scan reach, Ru band rerun) and the Pt scan-relax stop reason (not a gate attempt)

> Execute's evidence, by Proof-contract item. Start `c0039b1`. Commits: `2301129` (item 0, Pt record change and its tests); `91d5881` (`<tools>`: `measure_r28.py` and its test); `06f9c8b` (ni-reach); `6ca6161` (rh-reach); `133a49a` (ru-band); `f7e08cd` (`MEASURE_R28.md`); then the audit-ready commit (this file, progress, ticked SPEC, ledger).

## What this proves

- **Start and resolve.** Start (HEAD) = `c0039b1cb4ace50ebff60f952dc9977008cf538e` on `feature/v0.7.0-library-expansion`. `hyper_gates.py mode` printed `interactive`. `hyper_spec.py resolve … --json` exited 0 with no warnings or errors. `progress --event executing` exited 0 (detail `Start: c0039b1…`, `escape_tracking: v1`). `hyper_codegraph.py index` printed `index: ok`.
- **The three MEASURE lines** (TJ, "B: measure first"; one host job each, no retry):
  - `MEASURE ni-reach reach=1.11 scan=displacement_limit bracket=0.9999999999999999,none scan_prfo=none refuted=true route_exit=1 tier=3 grad=2736 hess=34 wall_s=618.133`
  - `MEASURE rh-reach reach=2.56 scan=converged bracket=1.25,1.2999999999999998 scan_prfo=max_hessian_refreshes refuted=true route_exit=1 tier=3 grad=3340 hess=68 wall_s=1681.046`
  - `MEASURE ru-band failure=calculator_error cause=exit_nonzero image=5 refuted=false grad=4241 wall_s=755.231`
- **Files changed (item 8).** `git diff --name-only c0039b1..f7e08cd` lists only `src/eta_tsopt/scan/bisection.py`, `src/eta_tsopt/router/universal.py`, `tests/unit/test_bisection_scanner.py`, `tests/unit/test_router_wiring.py`, `research/cores/v0.7.0/tools/measure_r28.py`, `tests/unit/test_measure_r28.py` and 12 files under `research/cores/v0.7.0/measure-r28/`; the audit-ready commit adds this slice's `SPEC.md`, `PROGRESS.md`, `PROOF.md`, the mission `PROGRESS.md`, `spec/compiled/architecture.yml` and the mission `NOTES.md` (one field note; Deviation 5).
- **Frozen.** The Proof contract's `git diff --exit-code c0039b1 -- research/cores/v0.7.0/runs/ … tests/data/; echo $?` printed `0`.
- **`src/` and the pin.** `git diff c0039b1..HEAD --stat -- src/ tests/unit/test_router_wiring.py`: `universal.py` +1 (`"relax_stop_reason"` in the scan record, right after `"error"`), `bisection.py` +6 (the `_Point` field, the local, its assignment from the minimiser's `stop_reason` when `not relaxed.converged` and a one-line comment, the constructor argument, and the always-present `diagnostics["relax_stop_reason"]`), `test_router_wiring.py` +20 (`SCAN_FIELDS` gains `"relax_stop_reason"`, and one new test). No other `src/` line, default, limit, flag or version changed. No other pin tripped.
- **Host jobs.** `~/.local/state/hacf/heavy-job.log` since Start shows, for ts-hacf, exactly: `ts-v070-r28-ni-reach` 15:38:18–15:48:37Z, `ts-v070-r28-rh-reach` 15:48:48–16:16:49Z, `ts-v070-r28-ru-band` 16:16:59–16:29:35Z, and the oracle `ts-v070-s35-oracle` 16:30:33–16:33:54Z; one acquire each, no `exit: 75`. (`ts-r28-check`'s release at 15:30:50Z is resolve's job, before Start.) Logs in `~/.hacf/ts-hacf/runs/v0.7.0/`: `r28-ni-reach-20261211T153818Z.log`, `r28-rh-reach-20261211T154848Z.log`, `r28-ru-band-20261211T161659Z.log`, each two lines, the `MEASURE` line then `exit: 0`.
- **Records.** Each `measure-r28/<item>/run.json` is `finished` with item 1's header (`item`, `command`, `status`, `inputs`, `source_run`, `head` `91d5881…`, `xtb_version` 6.8.0, `eta_tsopt_version`, the five `blobs`, `changed`, `electronic_state`). Ni's and Rh's `changed.now` are 1.11 and 2.56. Ru's `changed` is `band_guess.py` blob `1aa62bd…` (at `3a3340e`) → `762d0b2…`.
- **Scan settings.** `uv run --frozen python -I compare_scan_settings.py <repo>` exited 0: for both items `scan.settings.max_total_disp` equals `changed.now` (attempt 2's 0.85), and `contraction`, `fmax`, `initial_step`, `initial_step_resolved`, `max_points` (60), `max_relax_steps` (200) and `uphill_tolerance` equal attempt 2's `runs/<rxn>/H/route/result.json`; differing keys: none.
- **Report.** `measure_r28.py --report` exited 0; the file was copied, the report rerun, and `cmp` printed nothing (exit 0). The reading has `## ni-reach`, `## rh-reach`, `## ru-band`, `## For TJ` (5 lines) and is 29 lines below the block.
- **Homescan.** `grep -rnE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' research/cores/v0.7.0/measure-r28 research/cores/v0.7.0/tools/measure_r28.py; echo $?` printed only `1`.
- **Tests (item 7).** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest -q -p no:cacheprovider tests/unit/test_bisection_scanner.py tests/unit/test_router_wiring.py tests/unit/test_measure_r28.py tests/unit/test_snapshot_local.py`: 141 passed, exit 0 (at `f7e08cd`, with the three runs committed, so `test_committed_runs` checks them). New tests:
  - `test_bisection_scanner.py`: `test_an_unconverged_relaxation_stops_the_scan` (A1, A2) now also asserts `relax_stop_reason == "max_steps"`; `test_a_trust_radius_collapse_is_recorded_as_the_relax_stop_reason` (patched minimiser result); `test_a_converged_scan_records_no_relax_stop_reason`; `test_a_relaxation_calculator_error_records_its_relax_stop_reason` (`stop_reason` and `error` as before). Each for A1 and A2.
  - `test_router_wiring.py`: `test_scan_record_carries_relax_stop_reason`.
  - `test_measure_r28.py`: `test_refuses_existing`, `test_bad_argument_exits_2`, `test_input_check` (sha256, command, snapshot, xtb for each item; Ru has no snapshot check), `test_inputs_pass_unchanged`, `test_reach_constants`, `test_router_gets_cli_args_plus_reach`, `test_route_args_replace_only_priors_and_out`, `test_reach_refuted`, `test_reach_record_header`, `test_ru_band_command`, `test_ru_cause_class`, `test_ru_relax_error_is_classed`, `test_home_scrubbed`, `test_report_regenerates`, `test_committed_runs`. No `FROZEN` tuple and no blob pin.
- **Scratch scripts** (in this session's scratch directory, outside the repository):
  - `compare_scan_settings.py` sha256 `1d6d4180e757760eea6dc1bfddc7ed0707c08d08cc0123b1f94177eab0be513b`
  - `guard.sh` sha256 `c44fb2f1179e3a21893d3d5d3875f679bf94868558e6f3fa80e89c3c49a60c7b`
- **Licence log.** No third-party code, dataset or paper was read (2026-12-11). Only this project's own code and records; nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.
- **Oracle,** host job `ts-v070-s35-oracle` (`--ram-mb 4096 --wait-s 21600`, `PYTHONDONTWRITEBYTECODE=1`), ran 16:30:33–16:33:54Z at `f7e08cd`, log `~/.hacf/ts-hacf/runs/v0.7.0/s35-oracle-20261211T163033Z.log`:
  - `uv run pytest tests/unit tests/integration -q -p no:cacheprovider`: **1917 passed, 2 skipped**, exit 0;
  - `uv run ruff check .`: 0;
  - `uv run ruff format --check .`: 0 (654 files);
  - `uv run mypy`: 0 (54 files);
  - the job exited 0.
- **Push guard (§5.16 step 7), all five lines over `c0039b1..HEAD`** (`git rev-list --objects HEAD ^c0039b1`; the snapshot-blob line also excludes `^origin/main`). Each printed nothing and exited 1: `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`, `guard r22 blob exit: 1`. Run at `f7e08cd`, and again after the audit-ready commit (in the handback).
- **Bytecode.** `find research -name __pycache__` is empty before and after the oracle.
- **Ledger.** `spec/compiled/architecture.yml` is tracked and staged with the audit-ready commit.
  - `ensure-node --from-spec` exited 0 (`ensure-node library: written`). `library`'s `files` went from 105 to 107: added `research/cores/v0.7.0/tools/measure_r28.py` and `tests/unit/test_measure_r28.py`, none dropped. It skipped the glob `research/cores/v0.7.0/measure-r28/**` (already covered by the node's `research/cores/v0.7.0/**`, so no `--files` was needed) and the four `src/`/test paths owned by `scanner` and `router`.
  - `hypergraph_updater.py --from-diff c0039b1 --apply --slice OPR.0.7.0.35 --json` exited 0. Nodes: `library`, `router`, `scanner`. Radius: `library`, `probe`, `router`, `scanner`. `lore_stale_candidates` empty; code graph `ok`.
  - `unmapped`: the mission and slice `PROGRESS.md`, the slice `SPEC.md`, the ledger itself, and the untracked `spec/archive/**` (names only, never read).

## Deviations for the auditor

1. **Errors caught as exit 1.** Item 1 says exit 1 is "an uncaught calculator or coordinate error". The tool catches `CalculatorError`, `CoordinateError`, `ValueError` and `OSError` from the measurement, records `error` and exits 1; anything else propagates and leaves `run.json` `started` (item 5 step 3's case). No run hit either path.
2. **`scan` in `run.json`** keeps the keys item 3 lists (with `prfo` reduced to `stop_reason`/`n_steps`), not the whole route scan record; the whole record is in `route/result.json`.
3. **Extra recorded keys.** `ru-band/run.json` also has `band_json` (whether `band.json` was read) and `relax_cause_class` (item 4's "the same is done for each `relax_error` end"). A reach run with no scan record would record `refuted_by` `scan_no_bracket:not_run`; neither run hit it.
4. **The generated block** sits in a ```` ```text ```` fence between the markers, as in slice 31's report.
5. **`missions/release-0.7.0/NOTES.md`** is not in item 8's list. It carries the one execute field note (execute step 7's note verb) and is committed with the audit-ready commit, as slices 31–33 did.

## Artifacts

- proof/35-qa.md - qa PASS: Three R28 measurements ran once each as specified and read mechanically against DIAGNOSIS2 (Ni, Rh refuted; Ru exit_nonzero); Pt change records relax_stop_reason only; audit oracle 1917 passed

## Residue / caveats

- Pt: the record change has no run of its own; its first use is a later Pt run, if TJ authorizes one.
- Ru's band failed exactly as in attempt 2 (same 4241 gradients and image energies); whether the +434 kcal image 5, where xtb's SCC failed, says something about the band itself is not decided here.
- Untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/` are not this slice's and were left alone.
