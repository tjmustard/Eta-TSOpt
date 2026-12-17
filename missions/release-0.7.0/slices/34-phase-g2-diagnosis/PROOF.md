# PROOF - OPR.0.7.0.34 The second Phase G's four FAILs, read from the record (no calculator), and the band error record

> Execute's evidence, by Proof-contract item. Start `d57b3d8`. Commits: `8d10cd0` (record fix: tool and test); `18aebc3` (R26/R27 pin change in the five `test_measure_r*.py` files, and `DIAGNOSIS2.md`, see Deviation 5); the audit-ready commit (this file, the slice and mission progress files, the ticked `SPEC.md` and the ledger). Resolve's replans R26 `130fdb5` and R27 `be925ad` sit between them. Two halts preceded the finish: the first oracle failed the five `band_guess.py` frozen pins (R26), and R26's edit failed ten cross-pins between the test files (R27). Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **Start and resolve.** Start (HEAD) = `d57b3d84f2315035dbc39b5cbe186baaabdf591a` on `feature/v0.7.0-library-expansion`. `hyper_gates.py mode` printed `interactive`. `hyper_spec.py resolve … --json` exited 0 with no warnings or errors. `progress --event executing` exited 0 (detail: `Start: d57b3d8`, `escape_tracking: v1`). `hyper_codegraph.py index` printed `index: ok` (codebase-memory-mcp 0.12.1). `hyper_lore.py list --json` was read; `lore_refs` is empty.
- **Files changed (item 8).** `git diff --name-only d57b3d8..HEAD` lists `research/cores/v0.7.0/DIAGNOSIS2.md`, `research/cores/v0.7.0/tools/band_guess.py`, `tests/unit/test_band_guess.py` and `tests/unit/test_measure_r{14,19,21,22,23}.py`, plus `missions/release-0.7.0/SPEC.md` and the slice `SPEC.md`. The last two are from resolve's R26/R27 commits. The audit-ready commit adds the slice `PROGRESS.md` and `PROOF.md`, the mission `PROGRESS.md`, the ticked slice `SPEC.md` and `spec/compiled/architecture.yml`.
- **The five pins (item 8, R26/R27).** Resolve's `tests_r27.patch` was applied (`git apply --check` 0, then `git apply` 0) on top of my R26 edits. In each file, `band_guess.py` and (in r19–r23) the cross-pinned earlier test files leave `FROZEN` for `SLICE_34`, and the parametrized `test_changed_only_by_slice_34` makes the three checks. `git diff d57b3d8..HEAD -- tests/unit/test_measure_r23.py` shows only that. On the five files: `ruff check` 0 and `ruff format --check` 0. Before the commit, `pytest` on the five files gave 10 failed, 201 passed, all of them `test_changed_only_by_slice_34` (check 3, uncommitted). After `18aebc3`, `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest <five files> tests/unit/test_band_guess.py -q -p no:cacheprovider` gave 241 passed, exit 0.
- **Frozen since `3a3340e`.** The Proof contract's `git diff --exit-code 3a3340e -- src/ research/cores/v0.7.0/runs/ … tests/data/; echo $?` printed `0`.
- **Records regenerate.** The committed `GATE.md` and `GATE2.md` were copied to a scratch directory; `uv run --frozen python -I -B research/cores/v0.7.0/tools/gate_report.py --attempt 2` and `… gate_report.py` (attempt 1) each exited 0; `cmp` against the scratch copies printed nothing (`cmp2: 0`, `cmp1: 0`) and `git diff --exit-code` on both files exited 0.
- **Homescan.** `grep -nE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' research/cores/v0.7.0/DIAGNOSIS2.md research/cores/v0.7.0/tools/band_guess.py; echo $?` printed only `1`.
- **Shape.** `grep -n '^## ' research/cores/v0.7.0/DIAGNOSIS2.md` prints the eight headings in order (`Summary for TJ`, `Tier by tier`, `ni`, `ptir`, `rh`, `ru`, `Candidate changes`, `Reproduce`); `wc -l` prints 96 (rechecked at `18aebc3`). `## Tier by tier` has the four rows pd, ni, ptir, rh, transcribed from R1's `ESC` lines. `## ni`, `## ptir` and `## rh` each have `Recorded:`, `Cause:` and `Candidate change for a third attempt:`; `## ru` has those and `Not recorded:`. 44 `[confidence: …]` tags, 33 of them `high`.
- **The record fix (item 6), `8d10cd0`.** `band.json` always carries `band_error`, `band_failing_image` and `relax_error`. On a band calculator error, `failing_image.xyz` is written by the tool's `write_xyz`, comment `failing image=<row>`. Error texts pass through `scrub_home` (every `str(Path.home())` becomes `~`). Exit codes, `failure` values, the guess choice, relax and band settings and the other keys are unchanged. `run_metal.py`, `gate_report.py` and `src/` are untouched.
- **Tests (item 7).** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_band_guess.py -q -p no:cacheprovider`: 30 passed, exit 0. The four new tests, each beside `test_band_stops_calculator_error` (the patched-calculator precedent):
  - `test_band_error_recorded`: a band error at row 3 (the serial band's fifth call) writes `band_error` = `CalculatorRunError: <text>`, `band_failing_image` = 3 and `failing_image.xyz` whose coordinates equal what the calculator was sent to 1e-10 Å;
  - `test_relax_error_recorded`: an error in the product relax only writes `relax_error` `{"r": null, "p": <text>}`, null band keys and no `failing_image.xyz`;
  - `test_band_error_keys_null_without_error`: a clean run writes all three keys null and no `failing_image.xyz`;
  - `test_band_error_scrubs_home`: an error text holding `str(Path.home())` (relax and band) is written with `~`, and neither `band.json` contains the home path.
  - Existing tests extended for the new keys only: `test_band_outputs_deterministic` (three keys null) and `test_band_stops_calculator_error` (which key is set, and `failing_image.xyz` only for the band case).
  - Lint on the two files: `ruff check` 0, `ruff format --check` 0, `mypy` 0 (54 files).
- **Scratch analysis (item 4).** Run from the project root as `uv run --frozen python -I <script>`, all exit 0, in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis2/` with their outputs `r1.out`, `r2.out`, `r3.out`. No calculator is constructed or called.
  - `r1_route.py` sha256 `a9c0f430c1aefc3cb5e6ce1e4ea65154bf82f6a61974f017e312a380b4fb1972`
  - `r2_scan.py` sha256 `52f3989520e321782d1a2cbd6fa8b462cc2c6ac2a8f56cfc4124a04c16a3bf8b` (its first run hit an `IndexError` on Pt's 77/78-entry P-RFO lists; the guard was fixed and it was rerun, exit 0)
  - `r3_ru.py` sha256 `1281768ea2f1266a4c3e45c73049fb28dfbd4c0263cf161fc5dec00140ccadc5`
- **Licence log.** No third-party code, dataset or paper was read (2026-12-11). Only this project's own code, records and the five gate-2 logs; no xtb, Sella or ASE source; nothing under `spec/archive/`, `tests/candidate_outputs/` or `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`.
- **Host jobs.** Two oracle runs and nothing else since Start. Run 1, `ts-v070-s34-oracle` (log `~/.hacf/ts-hacf/runs/v0.7.0/s34-oracle-20261211T073651Z.log`), ran 08:58–09:02Z at `8d10cd0` and exited 1 with 5 failed, 1865 passed, 2 skipped. The five failures were the `band_guess.py` frozen pins, which led to the first halt and R26. Run 2, `ts-v070-s34-oracle2`, is below. No calculator was constructed outside a unit test's patched one.
- **Oracle, run 2,** host job `ts-v070-s34-oracle2` (`--ram-mb 4096 --wait-s 21600`). It queued 09:46Z, ran 10:11:39–10:15:36Z at `18aebc3` with `PYTHONDONTWRITEBYTECODE=1`, and wrote its log to `~/.hacf/ts-hacf/runs/v0.7.0/s34-oracle2-20261211T094606Z.log`:
  - `uv run pytest tests/unit tests/integration -q -p no:cacheprovider`: **1870 passed, 2 skipped**, exit 0;
  - `uv run ruff check .`: 0;
  - `uv run ruff format --check .`: 0 (647 files);
  - `uv run mypy`: 0 (54 files);
  - the job exited 0.
- **Push guard (§5.16 step 7), all five lines over `d57b3d8..HEAD`** (`git rev-list --objects HEAD ^d57b3d8`; the snapshot-blob line also excludes `^origin/main`). Each printed nothing and exited 1: `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`, `guard r22 blob exit: 1`. Run at `18aebc3` before the audit-ready commit, and again after it; the handback carries the second run.
- **Bytecode.** `find research -name __pycache__` is empty before and after the oracle.
- **Ledger.** `spec/compiled/architecture.yml` is tracked and staged with the audit-ready commit.
  - `ensure-node --from-spec` exited 0 (`ensure-node library: written`), no glob skipped. `library`'s `files` went from 104 to 105: added `research/cores/v0.7.0/DIAGNOSIS2.md`, none dropped. Rerun after R26/R27 added the five test files to the touches: exit 0, `ensure-node library: no change`, 105 files before and after.
  - `hypergraph_updater.py --from-diff d57b3d8 --apply --slice OPR.0.7.0.34 --json` exited 0, both before and after `18aebc3`. Nodes: `library`. Radius: `library`, `router`. `lore_stale_candidates` empty; code graph `stale_index`.
  - `unmapped`: the mission `SPEC.md` and `PROGRESS.md`; the slice `SPEC.md`, `PROGRESS.md` and `PROOF.md`; the ledger itself; and the untracked `spec/archive/**` (names only, never read).

## Deviations for the auditor

1. **`relax_error` is `null` when no relax failed, not `{"r": null, "p": null}`.** Item 6 gives the dict form and item 7 says "a run with no error writes the three keys as `null`"; read together, the key is null unless a relax hit `calculator_error`, and then it is the dict with null for the other end. The relax text is stored as `diagnostics["error"]` gives it (`str(exc)`, no type name), as item 6 says.
2. **`band_guess.py`'s docstring gained three lines** naming the new keys. Item 6's "nothing else changes" is read as behaviour; say if the docstring counts.
3. **Three commits, as the task list asks:** tool and test; the pin change; then the slice files. The rig's one-commit default yields to the slice.
4. **The oracle ran before the audit-ready commit,** at `18aebc3`. That commit adds only Markdown, YAML and the ledger.
5. **`DIAGNOSIS2.md` landed in `18aebc3`, the pin-change commit, not in the last one.** It had been staged since before the first oracle, and the commit took the whole index. Its subject names only the tests. The content is in the slice's touches and unchanged since; with no amend, it stays there.
6. **r14's `test_changed_only_by_slice_34` carries its own nested `git` helper.** r14 has no module-level `_git`, only the one nested in `test_frozen_tools_unchanged`. This is resolve's patch as given.
7. **The slice `SPEC.md` working copy was rebuilt from `HEAD` (`be925ad`) with only my four task ticks re-applied,** after resolve's warning that the old copy would revert R26/R27. The pin task was ticked after `18aebc3`.

## Fix round 1

Audit row `qitem-20261211104532-59f1edce` (iteration 1, FAIL): `DIAGNOSIS2.md` `## ru` Recorded line 1, tagged `high`, said "of the 1000 allowed" but none of its sources showed the limit.

- **Change:** that tag gains `src/eta_tsopt/opt/neb_idpp.py:734 @ 3a3340e` (`max_iter: int = 1000`) and `research/cores/v0.7.0/tools/band_guess.py:116 @ 3a3340e` (`ClimbingImageNEB()` called with its defaults). Nothing else in `DIAGNOSIS2.md` changed.
- **Re-read of the other 33 `high` tags for a number or limit their sources don't show:** none found. The limits checked: the 0.85 Å reach and `max_relax_steps` 200 are both in `diagnostics.scan.settings` of the cited `result.json`; the P-RFO's 100 steps are `n_steps`/`stop_reason` in the cited `diagnostics.guess.prfo`; 3600 s is `xtb_cli.py:104`; iteration 472 is printed by R3.
- **Oracle, fix run,** host job `ts-v070-s34-fix1-oracle` (`--ram-mb 4096 --wait-s 21600`), on `7ae96ef` plus this edit, with `PYTHONDONTWRITEBYTECODE=1`, log `~/.hacf/ts-hacf/runs/v0.7.0/s34-fix1-oracle-20261211T104656Z.log`: pytest 1870 passed, 2 skipped, exit 0; ruff check 0; ruff format --check 0 (647 files); mypy 0 (54 files); job exit 0. `find research -name __pycache__` empty afterwards.
- **Re-checked after the edit:** the frozen-path `git diff --exit-code 3a3340e -- …` prints 0; the home-path grep exits 1; `DIAGNOSIS2.md` is 96 lines.

## Artifacts

- proof/34-qa.md - qa PASS: diagnosis evidenced and faithful (all 34 high tags shown by their sources after fix 1), band error record per item 6; oracle 1870 passed at b94a7aa

## Residue / caveats

- Ru's cause stays undecided among the five code paths `DIAGNOSIS2.md#ru` lists; the record fix makes the next band error decidable, and whether to rerun is TJ's.
- Untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/` are not this slice's and were left alone.
