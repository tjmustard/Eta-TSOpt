# PROOF - OPR.0.7.0.40 Every path saved and shown, by a passive recorder (TJ #4; W04)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start = `4e75d41`. Code commit `2411748` (21 files: the nine `src/` files, three tools, six tests, this slice's SPEC/PROGRESS, mission PROGRESS); then the audit-ready commit (this file, ticked SPEC, progress, notes, ledger).

- **Oracle** at `2411748`, host job `ts-v070-slice40-oracle2` (`~/.hacf/ts-hacf/runs/v0.7.0/slice40/oracle.sh`, a clean clone under that folder): `uv sync --frozen` 0; pytest **2044 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (702 files); `mypy` 0 (55 files); job exit 0. (Job `ts-v070-slice40-oracle` failed on `Disk quota exceeded` writing its clone into the 78%-full /tmp tmpfs: a setup failure, not a verdict.)
- **Item 8 tests, PASSED** (host job `ts-v070-slice40-proofids`, 21 passed): `test_traj.py::test_parity_route[False]`, `::test_parity_route[True]` (full route, equal counts, result and diagnostics once `traj` and `geometry` are removed), `::test_parity_each_optimizer[prfo|lanczos|minimize]`, `::test_passive_counting_calculator` (a counting calculator sees the same calls, route and optimizers), `::test_keys_of_every_stream`, `::test_c9_failed_relaxation_is_recorded_converged_is_not` (3 frames for the 3-step failure, none for a convergence), `::test_round_trip_plain_and_gzip`, plus 5 more; `test_traj_pack.py` 5 tests. `test_band_guess.py::test_band_streams` and `::test_failed_end_relax_is_recorded`, `test_cli.py::test_route_traj_writes_paths`, `test_v070_runs.py::test_traj_lines_and_run_md` and `::test_panel_text_carries_traj_lines` pass in the oracle.
- **The `:252` listing test:** `test_cli.py::test_route_no_stage` PASSED, unedited (`git diff 4e75d41 -- tests/unit/test_cli.py` only adds one test after it).
- **Two packs, equal sha256** (`test_pack_is_deterministic`, two copies of one synthetic run): `band/band/L0/band_final.xyz.gz` db9927528445e7aedca04fdc57c61deac942673c1927e0ea5e57b405ab624fef; `band/r.relax.xyz.gz` f9e51e43ddddd50f6803c6c09950c208172ed06d98505469e7c48037bebd974b; `route/traj/2_direct.prfo.xyz.gz` 9825217f1c05ae7ff27ef701c1b90004381af60ef378070835c1a74f0d3b5fcc; `route/traj/scan.points.xyz.gz` 06e08fae6d1fb1c75971e4a4a88a8937a99f700f1379473198619559f62222d9. Header name empty and mtime 0 asserted; repacking a packed run leaves every byte unchanged.
- **`git diff 4e75d41 -- src/` (reviewed list):** `traj.py` new (protocol, `XYZTrajectoryRecorder`, `ScopedRecorder`, `read_trajectory`, helpers); a `recorder` constructor keyword plus frame calls in `prfo.py`, `lanczos.py`, `minimize.py` (buffered, written only on failure), `neb_idpp.py` (`ClimbingImageNEB` only; `find_ts_b1` untouched), `subspace_2n.py`, `bisection.py` (base scanner); `universal.py`: `recorder` keyword, `_stage_kwargs`, `_record_check`, `diagnostics["traj"]`, check `geometry`; `cli.py`: `--traj`. No `optimize`/`minimize`/`scan`/`probe`/`route` signature, `TSResult` or `Molecule` changed.
- **R38:** `test_settings_cover_signatures` PASSED; `git diff 4e75d41 -- tests/unit/test_measure.py` changes only `_ADDED_AFTER` (six `recorder: None` entries). `git diff --name-only 4e75d41` over `measure/`, `measure-2r/`, `measure.py`, `measure_report.py`, `measure_2r.py`: 0 files.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library: written`; other files owned by saddle_search, minimizer, probe, scanner, router, skipped). `hypergraph_updater.py --from-diff 4e75d41 --apply --slice OPR.0.7.0.40` exit 0: `library`, `minimizer`, `probe`, `router`, `saddle_search`, `scanner` dirty; unmapped: mission/slice progress and spec files, `spec/**`; lore marked stale: ADR-0072, ADR-0073 (neither forbids anything built here). Progress `executed` recorded. The updater reported the code graph `stale_index`; the index at slice start did not print `index: ok` (it printed project info only).
- **Licence log (2026-12-14):** no third-party code, dataset or paper read. Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. **No `stream` keyword.** The spec says classes take "a `stream` name where it writes one", but R38 allows only `recorder` in `_ADDED_AFTER`. Classes write fixed stream names (`prfo`, `lanczos`, `relax`, `peak_per_iter`, `band_final`, `scan.points`, `scan.relax`) and callers prefix them with `ScopedRecorder` (`<stage>.prfo`, ...). Same file names as the spec's table.
2. **Stage names:** `2:direct` writes `2_direct.*` (no colon in a committed file name); `1.5` and `2:projected` likewise (`2_projected`).
3. **Spec ambiguity, band relax streams:** the table says `band/r.relax`, item 5 says `r.relax.xyz`. I followed item 5: `<out>/r.relax.xyz`, `<out>/p.relax.xyz`; band streams are `<out>/band/L0/*.xyz`. With `--out` = `<run>/band` the packer finds all of them.
4. **Frames are written per decision point,** not per evaluation: P-RFO and Lanczos write the point a step starts from, a rejected point (`accepted=False`), and the end point (`followed_eig`/`n_neg` null). Relax frames are the trial points of each step (so a 3-step failure gives 3 frames).
5. **Prober (fixed in round 1):** the stencil tasks' failed relaxations are now recorded. A task keeps the steps in a `FrameBuffer` that travels in its picklable `_TaskFailure`; the parent writes them to stream `relax` in task order, on every executor.
6. `check_ts` is written from the check's report geometry after `verify`; `geometry` entries are `None` for ends that did not run, and the key exists (all `None`) whenever recording and a check record exists.
7. `TRAJ` lines go in `PANEL.md` under each run's `RUN` line; `RUN.md` is written by `--rxn` for runs with a manifest.
8. **Process slips:** the first full pytest was started directly, outside the heavy-job scheduler; I stopped it at ~7% and ran everything after through `hacf-host.py job run`. `--event executing` was recorded after reading the code, before any edit.

## Fix round 1 (audit FAIL iteration 1)

- Fix commit `6f221a6` (Start still `4e75d41`). (1) Stencil-task relaxations recorded as above: `test_traj.py::test_stencil_relaxation_failure_is_recorded[serial|thread|process]` PASSED (frames present, keys of `relax`, last `stop_reason=max_steps`, result counts and `failed_task` equal with and without a recorder); they failed at `533782d` (no `relax.xyz`). (2) P-RFO frames its end point on a non-rejected `max_hessian_refreshes` stop: `test_prfo_end_frame_on_a_refresh_cap_stop` PASSED; it failed at `533782d` (last frame was the previous step's start, not the returned geometry).
- Oracle at `6f221a6`, host job `ts-v070-slice40-fix1-oracle` (clone under `~/.hacf/ts-hacf/runs/v0.7.0/slice40/`, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` 0; pytest **2048 passed, 2 skipped**, exit 0; ruff check 0; ruff format 0 (702 files); mypy 0 (55 files); job exit 0.
- Ledger re-run from `4e75d41` (exit codes below in the handoff); `--event executing` recorded before the fix, `executed` after.

## Artifacts

- proof/40-qa.md - qa PASS: oracle on b4cfc60: 2048 passed, 2 skipped; ruff, format, mypy 0; both iteration-1 items closed

## Residue / caveats

Nothing here runs GFN2 or a panel; no trajectory is committed (slice 46 packs and commits). The recorder's disk cost on a real run is unmeasured.
