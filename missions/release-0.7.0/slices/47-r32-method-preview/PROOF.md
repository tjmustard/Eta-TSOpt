# PROOF - OPR.0.7.0.47 Each TS method alone on the 25 Pd cases (R32, R46)

> **STATE: EXECUTED, oracle green.** Start `fc5802a`. Commits: `97196ba` (router, CLI, driver, tests), `c43b44f` (home-path wording), `5523321` (R46: `host_job`, `HOST_JOBS`, job sentence and check), `339ef22` (records).

## Oracle (final commit `339ef22`)
Host job `ts-v070-oracle-s47-final` in a clean clone (`oracle.sh`): `uv sync` 0; `pytest tests/unit tests/integration` **2154 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0; `mypy` 0 (55 files); clone `git status` clean. Earlier oracle on `c43b44f` (before R46): 2151 passed, 3 skipped, all 0.

## Host jobs (`~/.local/state/hacf/heavy-job.log`)
```
2026-12-16T15:50:41Z acquire pid=100364 job=ts-v070-preview-2direct waited=0.0s needs=1024/0
2026-12-16T21:17:20Z release pid=100364 job=ts-v070-preview-2direct held=19598.8s needs=1024/0 peak_mb=341 exit=0
2026-12-16T21:31:33Z acquire pid=3524802 job=ts-v070-preview-rest waited=843.3s needs=4096/0
2026-12-17T03:05:46Z release pid=3524802 job=ts-v070-preview-rest held=20052.4s needs=4096/0 peak_mb=1239 exit=0
```
Job 2's start (21:31:33Z) is after job 1's exit (21:17:20Z). Job 2's four lines: `CHILD guess exit=0`, `CHILD scan exit=0`, `CHILD 3 exit=0`, `CHILD 1.5 exit=0`. Job 1: `--ram-mb 1024`, single process, peak 341 MB. Job 2: `--ram-mb 4096`, four processes, peak 1239 MB (about 310 MB each; the 4096 is R46's declared figure, not tightened). Job 1 and 2 are not wall-comparable (PREVIEW.md header says so). No `exit: 75`; every case ran once. 125 `verdict.json` (5 methods x 25; one case per method is `n/a (no band)`).

## Contract lines
- Local root size: 25 MB (`du -sh ~/.hacf/ts-hacf/runs/v0.7.0/preview`). `git ls-files | grep -c 'hacf/ts-hacf/runs'` prints 0. `grep -c /home/` on `PREVIEW.md` and `records.json`: 0 and 0.
- sha256 `records.json` `05f4e63059b54450aec2203c2b5db948d1c5e5970c339be28b553804dd89ae3f`; `PREVIEW.md` `97fb3997538158fc838abaa9364f6b530efe95fa1928afa07b6ed673b5ecbc3f`. `test_committed_report_regenerates_byte_for_byte` ran (not skipped) in the oracle.
- Ledger: `ensure-node` wrote `library`; `hypergraph_updater --from-diff fc5802a` marked core_contract, library, router dirty; `unmapped` held only mission files and the untracked `spec/active`, `spec/archive`, `spec/compiled/architecture.yml`. ADR-0012 marked stale by the updater.

## Hand-back figures
Runs per `limit`: `converged` 32 (2:direct 3, guess 7, scan 22); `seed:no_prior` 24 (1.5); `lanczos:max_steps` 24 (3); `prfo:max_hessian_refreshes` 15 (2:direct 7, guess 7, scan 1); `prfo:max_steps` 10 (guess); `probe:scan_not_converged` 12 and `probe:probe_not_converged` 2 (2:direct); `scan:relaxation_failed/min_trust_radius` 1 (scan); `n/a` 5 (no band). **`budget`: 0** (the 8000 budget never bound; internal caps did, F6c).
Success table (passed/ran): 1.5 n/a (no prior) all; 2:direct 0/5 0/5 0/5 0/4 2/5; guess 0/5 1/5 0/5 0/4 2/5; scan 3/5 5/5 3/5 0/4 3/5; 3 (from x0) 0 everywhere. Column order arcl, arbr, ari, re_arar, re_arn. The 25 METHOD lines and the caps header are in `research/cores/v0.7.0/PREVIEW.md`. Caps: prober max_relax_steps 500, P-RFO max_steps 100, max_hessian_refreshes 33 (guess, scan), Lanczos max_steps 200, scanner max_points 60, max_total_disp 0.85.

## For the auditor
- `2:direct` has 3 `limit=converged` runs but 2 PASS (a converged route judged FAIL by `judge`).
- `host_job`, `records.json` skip (n/a no-band records), `probe:<outcome>` limits, `_eligible` parity: carried from the earlier round, checked by the tests named in item 5.
- Deviations: (1) a local `pytest tests/unit/test_method_preview.py` (22 passed, 1 skipped) before the R46 commit, off the host queue, no GFN2; (2) earlier round: a local shell pytest and a first oracle submit that failed in 0 s, resubmitted; (3) I did not read the weekly usage meter before submitting job 2 (no command known to me); the lead's 85% check is unverified by me.
- `ts-v070-preview-rest` waited 843 s for the lane; `ts-v070-oracle-s47-final` waited 713 s.

## Artifacts

- proof/47-qa.md - qa PASS: oracle 2154 passed exit 0; PREVIEW.md and records.json regenerate byte for byte; job 2 after job 1 in host log
