# PROOF - OPR.0.7.0.46 The Pd panel re-run (W11, with W02 and W09) and R31's parked items

> **STATE: EXECUTED, oracle green.** Start `d7bccb2`. Commits: `354aa79` (item 2a), `9edf03a` (item 6/7 tools), `5989f71` (items 8-9 tests), `320021e` (records), `49c1bf0` (R45 item 9a).

## What this proves

**Item 1, preconditions (read at the start, all held):** `hyper_spec.py status --json` showed slices 37-45 and 48 `audited`; `hyper_lore.py list --json` showed ADR-0072..0075 CANON; `band_guess.py` line 71 `END_RELAX_MAX_STEPS = 500`; `git status --short -- research/cores/v0.7.0/ tests/data/metal/ src/eta_tsopt/library/data/` empty; `runs2/` and `heldout/` absent; `gate_report.py --attempt 2` exit 0 and one `GATE pd rxn=pd_oa_arcl verdict=PASS … item=PASS` line.

**Items 2, 3, 7 (code and tests), commit `0810b24`:** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_v070_runs.py tests/unit/test_band_guess.py` 58 passed (local, no GFN2); `ruff check .` clean; `mypy` clean. R42: `judge()` stays strict, `judge_slice09` serves the two gate tests, and `git diff c284ae2 -- tests/unit/test_band_guess.py` is the two R42 edits only (5 changed lines).

**Item 4, the runs.** Six host jobs through `hacf-host.py`, all in a clean clone at `0810b24` on tj-intel, `TMPDIR=/var/tmp/ts-hacf`, `--ram-mb 2048`, no `--max-grad-*`:

| job | start Z | end Z | job exit | panel |
|---|---|---|---|---|
| ts-v070-rerun-pd_oa_arcl | 12-14 21:28 | 12-15 00:10:00 | 0 | 3/5 |
| ts-v070-rerun-pd_oa_arbr | 12-15 02:15 | 12-15 04:12:31 | 0 | 5/5 |
| ts-v070-rerun-pd_oa_ari | 12-15 06:10 | 12-15 08:23:55 | 0 | 3/5 |
| ts-v070-rerun-pd_re_arar | 12-15 23:31 | 12-16 03:11:59 | 0 | 0/5 |
| ts-v070-rerun-pd_re_arn | 12-16 03:12 | 12-16 06:18:05 | 0 | 4/5 |
| ts-v070-rerun-heldout-pd | 12-16 06:18 | 12-16 06:37:39 | 0 | FAIL |

`PANEL.md` totals: arcl 3/5, arbr 5/5, ari 3/5, arar 0/5, arn 4/5. `SUMMARY.md`: `PANEL2 passed=15/25` and `HELDOUT pd verdict=FAIL reason=band:relax_graph_changed`. Failed runs: arcl Me, OMe; ari Me, F; arar all five (Me `band:calculator_error`, rest `route_exit_1`); arn Me. **No run failed `soft_mode_along_active`;** the highest `soft_mode_max_overlap` is 0.003408 (`pd_oa_arcl/H`). **End relaxes at the 501 cap (R41): none.** The highest `relax_grad` seen was 323 (`pd_re_arn/OMe`). `pd_oa_arbr/F` and `pd_oa_ari/F` `RECHECK` lines are in `runs2/SUMMARY.md`; `pd_oa_arbr/F` passed with guess `reaction_mismatch` then scan pass; `pd_oa_ari/F` failed (`guess:mode_count`, `scan:not_distinct`, `3:not_converged`).

**Item 5:** `traj_pack.py … runs2/pd_*/* heldout/pd` exit 0, no output; 26 `MANIFEST.json`, 252 `.gz`. `heldout/pd/traj/MANIFEST.json` sha256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`; the others are in the backup tarball.

**Item 6:** `check_heldout.py` exit 0 (Pd line `ok`). `derive_panel_priors.py`: `DERIVE runs=15 skipped=10 keys=10 entries=10 gaps=0`. `merge_priors.py`: `MERGE added=7 moved=3 gaps=0 refused=0`; the three `pd_oa_arcl` keys `MOVED … lit->comparisons`. **Cores: not built** (blockers below). Templates written for `pd_oa_arcl`, `pd_oa_arbr`, `pd_oa_ari` (core=8 each).
`STALL2 family=pd S=12 R=0 C=0 T=0 core=0 heldout=FAIL verdict=stop reason=S+R<40,C+T<15,core=0,heldout=FAIL` (exit 1). `core=0` is because the table was not built; `heldout=FAIL` stops it on its own.

**Item 11 hand-back lines not producible:** no `CORE` lines (no table built).

**Items 8, 9, 10 (test edits, 23 pins, record commits), the oracle, ledger and `executed` event: not done,** held by the lead's ruling because the oracle would go red on the `.gz` frames.

**Proof-contract lines that hold now:** `git diff --exit-code c284ae2 -- 'src/**/*.py' tools/ research/cores/v0.7.0/runs/` exit 0.

## Blockers (spec conflicts, found at item 6; nothing tuned)

1. `make_core_template.py --run runs2/pd_re_arn/H` (PASS) raises `ValueError: no fixed-point atom order` (`make_core_template.py:249`). Deviation (c) calls that an error, so no `pd_re_arn` template exists and `build_core_table.py --family pd` exits 2 (`pd_re_arn: PASS run without template.json`) and writes nothing.
2. `check_cores.py check` exits 1 with 61 `FAIL:home_path`, all on packed `.xyz.gz` frames under `runs2/` (and 2 gitignored `.pyc`). `_home_paths()` (`tools/check_cores.py:341`) reads every file under `research/cores` as text with `errors="replace"` and tests `_HOME_PARTS`, which includes `~/`; compressed bytes contain it by chance. A decompressed flagged file (`pd_re_arn/Me/route/traj/guess.prfo.xyz.gz`) has no `/home` text. Item 5 (pack) and item 6 (`check_cores` exit 0) conflict as written.

## Deviations for the auditor

- **R42 (lead):** `judge_slice09` and two `test_band_guess.py` edits.
- **Killed ari (lead, 05:43Z):** the first `pd_oa_ari` job was cut by a tj-intel reboot at about 05:18-05:27Z with `pd_oa_ari/H` band results and no verdict. Ruling A: partial moved to `~/.hacf/ts-hacf/runs/v0.7.0/slice46/killed-pd_oa_ari-H` (kept), resubmitted once unchanged (the slice 44 setup-crash precedent).
- **Withdrawn queue entry (lead, 05:43Z):** a queued `pd_oa_ari` (nothing had run) was withdrawn at 05:43Z and resubmitted at 06:10:30Z, after an eta suite.
- **Local targeted pytest:** two files (`test_v070_runs.py`, `test_band_guess.py`), no GFN2, `PYTHONDONTWRITEBYTECODE=1`.
- **Pause:** TJ paused TS 12-15 06:58Z to 23:30Z; the job running then (`pd_oa_ari`) finished, none started in between.
- **No-resubmit:** the other five jobs ended with a result and were not resubmitted.

## Licence checks

No third-party code or data read in this slice.

## Artifacts

None placed with `hyper_spec.py proof`: the slice stopped before the proof step. Evidence is the backup directory above and the job logs in it.
- proof/46-qa.md - qa PASS: audit oracle 2115 passed 2 skipped at 9c32102; shipped Pd priors, cores and sources re-derived byte-identical; STALL2 pd core=4 heldout=FAIL verdict=continue

## Residue / caveats

Needs TJ's decision on the stop (held-out FAIL `band:relax_graph_changed`) and a spec edit for the two blockers before items 6 (cores), 8, 9, 10 and the oracle can finish. The run records, `motif_priors.json` change, `STALL.md` and `runs2/SUMMARY.md` sit uncommitted in the tree; the backup holds them.


## R44 resume (2026-12-16)

- **Item 0:** slice 49 `audited`; `VERDICT REAL MINIMUM adopted=none`; held-out `verdict.json` FAIL `band:relax_graph_changed`; `heldout/pd/traj/MANIFEST.json` sha256 `37517e5f...0b570`; backup `SHA256SUMS` OK (3 files), preserved tree identical (`diff -rq` vs `untracked.tgz`, `git diff` == `tracked.patch`).
- **Item 2a:** `test_measure_r28.py` 40 passed; `test_measure_r28.py test_v070_runs.py test_band_guess.py` 98 passed; `git diff --exit-code d7bccb2 -- measure_r28.py test_measure_r28.py` exit 0.
- **Items 6-7:** `test_stall_verdict_rule`, `test_summary_lines` pass. `STALL2 family=pd S=12 R=0 C=4 T=0 core=4 heldout=FAIL verdict=continue reason=S+R<40,C+T<15,heldout=FAIL` (exit 0). `SUMMARY.md`: `PANEL2 passed=15/25`, `HELDOUT pd verdict=FAIL reason=band:relax_graph_changed`, R44 sentence present. Pd priors and cores have no out-of-sample test in v0.7.0. `check_heldout.py` Pd line `ok`; `check_priors.py` exit 0 (`PRIORS entries=280 ... failures=0`, 13 computed lines pass); `build_core_table.py --family pd` 4 cores + 1 gap (`pd_re_arar`); `check_cores.py check --table ...` exit 0 (`CORES entries=5 computed=5 gaps=3 failures=0`, no home_path); `pd_re_arn/H` `atom_map` `[0,1,16,21,25,2,6,12,15]`; three earlier templates byte-identical. `backfill_sources.py` write exit 0, `--check` `items=288 failures=0`; `library validate --categories/--commercial` exit 0; `SOURCES.md` regenerated.
- **Oracle** (host job `ts-v070-oracle-s46`, clean clone of `320021e`, 08:33Z): pytest `1 failed, 2114 passed, 2 skipped` exit 1; ruff check, ruff format, mypy exit 0.

## R45 item 9a and the final oracle

`test_shipped_cores_match_own_reactant` now checks the record's map as slice 49's `settle` result (matcher on the shipped template as the step), from the record's map and from the matcher's pick. `git diff d7bccb2 -- tests/unit/test_shipped_cores.py`: 1 file, 37 insertions, 1 deletion (item 9a only). `pytest tests/unit/test_shipped_cores.py`: 16 passed. The five CORE lines:

```
CORE diels_alder_c6_4plus2_v1 n_matches=4 fit_rmsd=0.067768 eligible=True reason=None
CORE pd0_pph3x2_arbr_oa_v1 n_matches=4 fit_rmsd=0.380215 eligible=True reason=None
CORE pd0_pph3x2_arcl_oa_v1 n_matches=4 fit_rmsd=0.590357 eligible=False reason=fit_rmsd
CORE pd0_pph3x2_ari_oa_v1 n_matches=4 fit_rmsd=0.292731 eligible=True reason=None
CORE pd2_pph3x2_arpyrrolyl_re_v1 n_matches=8 fit_rmsd=0.814840 eligible=False reason=fit_rmsd
```

Note (no change): `pd2_pph3x2_arpyrrolyl_re_v1` prints `eligible=False reason=fit_rmsd` (0.81 A) on its own reactant.

Oracle (host job `ts-v070-oracle-s46b`, clean clone of `49c1bf0`, 09:08Z, job exit 0): pytest `2115 passed, 2 skipped` exit 0; ruff check, ruff format --check, mypy exit 0. The earlier red run (`ts-v070-oracle-s46`, `320021e`: 1 failed) was this one test.

## Deviations for the auditor

- **R42 (lead):** `judge_slice09` and two `test_band_guess.py` edits.
- **Killed ari (lead, 05:43Z):** the first `pd_oa_ari` job was cut by a tj-intel reboot at about 05:18-05:27Z with `pd_oa_ari/H` band results and no verdict. Ruling A: partial moved to `~/.hacf/ts-hacf/runs/v0.7.0/slice46/killed-pd_oa_ari-H` (kept), resubmitted once unchanged (the slice 44 setup-crash precedent).
- **Withdrawn queue entry (lead, 05:43Z):** a queued `pd_oa_ari` (nothing had run) was withdrawn at 05:43Z and resubmitted at 06:10:30Z, after an eta suite.
- **Local targeted pytest:** two files (`test_v070_runs.py`, `test_band_guess.py`), no GFN2, `PYTHONDONTWRITEBYTECODE=1`.
- **Pause:** TJ paused TS 12-15 06:58Z to 23:30Z; the job running then (`pd_oa_ari`) finished, none started in between.
- **No-resubmit:** the other five jobs ended with a result and were not resubmitted.

## Licence checks

No third-party code or data read in this slice.

## Artifacts

None placed with `hyper_spec.py proof`: the slice stopped before the proof step. Evidence is the backup directory above and the job logs in it.

## Residue / caveats

Needs TJ's decision on the stop (held-out FAIL `band:relax_graph_changed`) and a spec edit for the two blockers before items 6 (cores), 8, 9, 10 and the oracle can finish. The run records, `motif_priors.json` change, `STALL.md` and `runs2/SUMMARY.md` sit uncommitted in the tree; the backup holds them.


## R44 resume (2026-12-16)

- **Item 0:** slice 49 `audited`; `VERDICT REAL MINIMUM adopted=none`; held-out `verdict.json` FAIL `band:relax_graph_changed`; `heldout/pd/traj/MANIFEST.json` sha256 `37517e5f...0b570`; backup `SHA256SUMS` OK (3 files), preserved tree identical (`diff -rq` vs `untracked.tgz`, `git diff` == `tracked.patch`).
- **Item 2a:** `test_measure_r28.py` 40 passed; `test_measure_r28.py test_v070_runs.py test_band_guess.py` 98 passed; `git diff --exit-code d7bccb2 -- measure_r28.py test_measure_r28.py` exit 0.
- **Items 6-7:** `test_stall_verdict_rule`, `test_summary_lines` pass. `STALL2 family=pd S=12 R=0 C=4 T=0 core=4 heldout=FAIL verdict=continue reason=S+R<40,C+T<15,heldout=FAIL` (exit 0). `SUMMARY.md`: `PANEL2 passed=15/25`, `HELDOUT pd verdict=FAIL reason=band:relax_graph_changed`, R44 sentence present. Pd priors and cores have no out-of-sample test in v0.7.0. `check_heldout.py` Pd line `ok`; `check_priors.py` exit 0 (`PRIORS entries=280 ... failures=0`, 13 computed lines pass); `build_core_table.py --family pd` 4 cores + 1 gap (`pd_re_arar`); `check_cores.py check --table ...` exit 0 (`CORES entries=5 computed=5 gaps=3 failures=0`, no home_path); `pd_re_arn/H` `atom_map` `[0,1,16,21,25,2,6,12,15]`; three earlier templates byte-identical. `backfill_sources.py` write exit 0, `--check` `items=288 failures=0`; `library validate --categories/--commercial` exit 0; `SOURCES.md` regenerated.
- **Oracle** (host job `ts-v070-oracle-s46`, clean clone of `320021e`, 08:33Z): pytest `1 failed, 2114 passed, 2 skipped` exit 1; ruff check, ruff format, mypy exit 0.

## BLOCKER (oracle red)

`tests/unit/test_shipped_cores.py::test_shipped_cores_match_own_reactant` fails for `pd2_pph3x2_arpyrrolyl_re_v1`: 8 matches tie in fit_rmsd; the matcher picks an order differing from slice 49's lexicographically-smallest tie rule at index 7 (15 vs 12). The file is not in `hacf_touches`, and `make_core_template.py` is frozen. Needs a resolve ruling (tie-aware test, or tie rule change).

## Deviations for the auditor

- Extra pins beyond item 9's list: `test_backfill_refuses_other_change` (snapshot env), `test_validate_counts_context`, `test_old_tables_load` entry count (all derived).
- `test_check_heldout_planted_and_rerun` also monkeypatches `COMMITTED` (else rerun finds the committed Pd held-out and starts a calculator).
- Untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`, `spec/active/`, `spec/archive/` are not mine; not staged.
