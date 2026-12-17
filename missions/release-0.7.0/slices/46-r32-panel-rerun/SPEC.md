---
id: OPR.0.7.0.46
slice: 46-r32-panel-rerun
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "After the relaxation fix (slice 45) and the workflow slices, re-run the 25 Pd panel runs and the Pd held-out through run_metal.py under research/cores/v0.7.0/runs2 with --traj, judge them with TJ's R23 rule as soft_mode_along_active (overlap >= 0.30), pack and commit their trajectories, ship the Pd priors and cores and the stall point 2 line as slice 12 specified, report arbr/F and ari/F by name and Ar-Ar as a search problem with the held-out as the only out-of-sample line, and re-express the 23 data pins and slice 12's test edits with R31's deviation rulings, superseding slice 12."
depends_on: [OPR.0.7.0.37, OPR.0.7.0.38, OPR.0.7.0.41, OPR.0.7.0.42, OPR.0.7.0.43, OPR.0.7.0.44, OPR.0.7.0.45, OPR.0.7.0.48, OPR.0.7.0.49]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/run_metal.py, research/cores/v0.7.0/tools/panel_report.py, research/cores/v0.7.0/tools/build_core_table.py, "research/cores/v0.7.0/runs2/**", "research/cores/v0.7.0/heldout/pd/**", research/cores/v0.7.0/STALL.md, src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, src/eta_tsopt/library/data/sources.json, SOURCES.md, tests/unit/test_v070_runs.py, tests/unit/test_band_guess.py, tests/unit/test_computed_priors.py, tests/unit/test_shipped_priors.py, tests/unit/test_core_schema.py, tests/unit/test_priors_snapshot.py, tests/unit/test_sources.py, tests/unit/test_heldout.py, tests/unit/test_library_tools.py, tests/unit/test_shipped_cores.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The Pd panel re-run (W11, with W02 and W09) and R31's parked items

## Intent

Re-run the Pd panel after the workflow fixes, under a new root, and ship what it verifies. This slice supersedes slice 12 (closed by R35). It carries:
- **W11:** the 25 Pd runs (five types × `H, Me, OMe, F, CF3`) and the Pd held-out, through `run_metal.py`, under `research/cores/v0.7.0/runs2/` (the draft's R3; R32). The first panel's results are superseded and were never committed (R32 F7).
- **W02 (TJ #2):** `pd_oa_arbr/F` and `pd_oa_ari/F` are re-checked here, not before the relaxation fix, and quoted by name with their full check records.
- **W09 (TJ #9):** each `pd_re_arar` run is reported as a search problem, PASS or FAIL with reasons. There is no "no barrier" category.
- **C7 (Q7 A):** the re-run's trajectories are committed, packed by slice 40's `traj_pack.py`.
- **F12:** the 25 runs are in-sample for K_INIT (ADR-0072) and ΔE_ill (ADR-0073). The report says so in words, and the Pd held-out stands on its own line as the only out-of-sample evidence.
- **R31's parked items** (R32):
  - slice 12's priors, cores, held-out and stall point 2, now from `runs2`;
  - the 23 data pins;
  - licence Option A, landed by slice 37;
  - TJ's R23 rule on Pd as the new fail `soft_mode_along_active`;
  - the builder's deviations (a)–(c) as R31's stop ruled them.

Mission §2.4 R31, R32 (F7, F12, C7), R33, R35; slice 12's spec (closed) for the panel's mechanics, restated here where they bind.

**(R43) The stop and the resume.** This slice stopped at item 6 (2026-12-16, PROOF.md):
- the held-out FAILed `band:relax_graph_changed`, with N–Pd formed in the reactant relax;
- `make_core_template.py` raised on `pd_re_arn/H`;
- `check_cores.py` misread the packed frames.

TJ chose "A" (advisor row `qitem-20261216064244-46a5c53b`): slice 49 diagnoses the held-out by a rule it declares first, fixes the start and re-runs only the held-out on a build error, and fixes both tools.

This slice then **resumes at item 6 from the preserved tree.** Items 1–5 are done and are not repeated. The 25 panel runs are never re-run.

**(R44) TJ's B.** Slice 49 recorded `VERDICT REAL MINIMUM adopted=none`: the N–Pd bond forms in GFN2 from three starts. TJ answered **"TS: B"** (advisor row `qitem-20261216071816-d5d5e3bb`, answering `qitem-20261216070218-76bdbfcb`):
- the held-out stays FAIL as recorded, and nothing is re-run;
- AC2[Pd] is report-only (slice 17);
- a held-out FAIL no longer stops stall point 2 in v0.7.0, while `core` ≥ 1 still binds;
- v0.7.0 ships the Pd cores and priors from the panel runs that passed.

The resume also carries one fix (item 2a). `0810b24` broke `tests/unit/test_measure_r28.py` (15 failures), and item 2a repairs it in `run_metal.py`.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The mechanics are slice 12's, already specified and partly built.**
  - Slice 38 restores the generator's Pd types, the 20 fixtures, `make_core_template.py`, `build_core_table.py`, `panel_report.py` and their tests.
  - Slice 12 items 4–7 fix the held-out check, the priors derivation and merge, the core tools and the stall line.
  - `run_metal.py` writes, runs and judges one run, and refuses an existing run directory (`run_metal.py:1-8`).
- **The pins are listed and their re-expression ruled** (R31's stop row `qitem-20261213132355-b1f0257a`). Each is a test that counted the shipped tables before a Pd core or prior shipped. Each is re-expressed to derive its number from the tables, not typed (item 9).
- **The rule changes are fixed:**
  - `soft_mode_along_active` is R32's wording on slice 39's overlap: |d·b| ≥ 0.30, at a verified saddle, for a mode in [−50, 0);
  - the run root is R3's;
  - the packing is slice 40's.
- **Below 10:** the yield, the held-out verdict and stall point 2 are measured here. A stop at stall point 2 (no core, or a held-out FAIL) goes to TJ.
- **(R43) The resume rests on measured facts.** Items 1–5 are done; their record is in PROOF.md and the backup `~/.hacf/ts-hacf/backups/slice46-stop-20261216/`. Slice 49 fixes both blockers from the code:
  - `pd_re_arn/H`'s two orders tie in `fit_rmsd` to 1e-16 Å;
  - the 61 `home_path` hits are gzip bytes.

  (R44) The held-out is not re-run: under TJ's B its FAIL stands as recorded, and slice 49's REAL MINIMUM is the reason. The `test_measure_r28` regression's cause is read from the code (item 2a), and its fix was proved by resolve in a scratch clone (98 passed).

  (R45) The last oracle failure (`test_shipped_cores_match_own_reactant`, pyrrolyl) is measured, not assumed: on the shipped template the matcher's pick fits 0.8148 Å and the record's map 0.8312 Å, which is not a tie. Item 9a's check was proved by resolve on the committed tree (all five shipped cores pass, a record stored at the cycle's other order fails).

## Mini-requirements

0. **(R43) Resume preconditions** (they replace item 1 at the resume; item 1 held at the Start `c284ae2` and is quoted in PROOF.md). If any fails, stop and hand back.
   - **Slice 49:** OPR.0.7.0.49 reads `audited` in `hyper_spec.py status` (its tool fixes, `b28df1b`), and `research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md` reads `VERDICT REAL MINIMUM adopted=none` (R44: TJ's B on that verdict).
   - **(R44) The held-out run is the first one, unchanged:** `research/cores/v0.7.0/heldout/pd/verdict.json` reads `FAIL`, `band:relax_graph_changed`, and `heldout/pd/traj/MANIFEST.json`'s sha256 is `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` (PROOF.md, item 5). It is covered by the backup check below.
   - **The preserved tree:** `runs2/`, `motif_priors.json`, `STALL.md` and the three `template.json` files are byte-identical to the backup's `untracked.tgz` and `tracked.patch`, checked against `SHA256SUMS` in that backup.
     - `runs2/` gains nothing.
     - Items 6–7 regenerate `STALL.md`, `PANEL.md` and `SUMMARY.md`.
   - **Work items:** item 2a, then item 6, then items 7–11, with `PYTHONDONTWRITEBYTECODE=1` for every local tool run.
     - **(R44)** Item 2a needs nothing from slice 49, so it may be built and committed before this item holds. Landing it first turns slice 49's oracle green.
1. **Preconditions.** If any fails, stop before any run and hand back.
   - **Slices:** 37, 38, 39, 40, 41, 42, 43, 44 and **45** read `audited` in `python3 .agents/scripts/hyper_spec.py status --mission missions/release-0.7.0`.
     - Slice 45 is the relaxation fix (W01), designed from slice 36's `DIAGNOSIS3.md`: the constrained relaxation's default cap goes from 200 to 500 (ADR-0074). It compiled in batch 3 (R36), and the DAG now holds the edge as well.
     - **Why 45 gates the re-run:** while the constrained relaxation fails, `2:direct` and most scans die in `relaxation_failed`. A re-run before it would measure the known failure again (F14; TJ #2: "not before the fix").
   - **Lore (F12):** `python3 .agents/scripts/hyper_lore.py list --json` shows ADR-0072 (ADR-W05) and ADR-0073 (ADR-W07) CANON (TJ's approval, `d1b11f3`), ADR-0074 (ADR-W01, slice 45's cap) PROPOSED or CANON, and ADR-0075 (slice 44's end-relax cap, R41) PROPOSED or CANON. `research/cores/v0.7.0/tools/band_guess.py` holds `END_RELAX_MAX_STEPS = 500`. Slice 41's and slice 43's constant tests pass, so the code's K_INIT, ΔE_ill, floor and zoom cap equal the ADR text. Nothing is changed after this point.
   - **The tree:** `research/cores/v0.7.0/runs2/` and `research/cores/v0.7.0/heldout/pd/` do not exist. `git status --short -- research/cores/v0.7.0/ tests/data/metal/ src/eta_tsopt/library/data/` is empty.
   - **The gate:** slice 12 item 1's two commands still give `gate exit: 0` and a count of `1` (Pd's second-gate `item=PASS`, TJ's Pd waiver, R29).

2. **`run_metal.py` changes,** each one tested in `tests/unit/test_v070_runs.py`:
   - **The route command** gains `--traj` (slice 40), in both the recorded and the actual command.
   - **`judge` gains `soft_mode_along_active`,** after the `n_below_cutoff` test and before the spin test. This is TJ's R23 rule applied to Pd (R31, R32).
     - Find the check record of the returned stage: the last record in `diagnostics.checks` whose `test_failed` is `null`.
     - If any `soft_mode_overlaps[*].active[*][2] >= SOFT_MODE_OVERLAP_MAX`, the run fails with that reason. `SOFT_MODE_OVERLAP_MAX = 0.30` is a module constant.
     - A verified result with no record is a FAIL `check_record_missing`: the rule must be able to read its input.
     - **(R42) `judge()` has no legacy path.** A result with no check record is never judged by the old rule inside `judge()`, because that would pass a new run that lost its record.
       - `run_metal.py` gains `judge_slice09`: slice 09's PASS rule (with R8), the rule every committed gate verdict was written by. It is `judge()` without `check_record_missing` and `soft_mode_along_active`, with the same signature and order.
       - `_run_one` calls only `judge()`. Neither function takes a flag that turns the other's tests on or off.
       - A new test proves the strict rule on real data: for every committed gate run (attempts 1 and 2) whose `judge_slice09` reason is `ok`, `judge()` returns `check_record_missing`. The set is derived from the committed files.
   - **(R42) `tests/unit/test_band_guess.py`,** two edits only:
     - `_passing_result` gains `diagnostics.checks` with one record, `{"stage": "tier2", "test_failed": null, "soft_mode_overlaps": []}`, so it is a passing result under the new rule;
     - `test_run_metal_record_and_command`'s `endswith` literal gains item 2's two new `RUN` fields as they print for that result.
   - **`verdict.json` and the `RUN` line** gain `soft_mode_max_overlap` (the largest such overlap, or `null`) and `checks` (`<stage>:<test_failed|pass>` joined by `,`).
   - `run_metal.py` is in `R32_EDITABLE` (slice 38), so the commit subject ends `(OPR.0.7.0.46)`.

2a. **(R44) The `test_measure_r28` regression from `0810b24`.**
   - **The failure:** the full oracle is red with 15 failures, all in `tests/unit/test_measure_r28.py`. In clean clones that file gives 40 passed at `c284ae2` and 15 failed at `0810b24` (lead-verified).
   - **The cause:** `measure_r28.check_inputs` (slice 35, audited; `measure_r28.py:157-182`) compares each attempt-2 source run's recorded `route_command` with `run_metal._commands(...)`, rebuilt.
     - Item 2 put `--traj` into `_commands`'s route command unconditionally, so the rebuilt command no longer equals the one attempt 2 recorded.
     - `ni-reach` and `rh-reach` therefore stop at `InputError("command")` (`MEASURE ni-reach INPUT reason=command`, exit 4) before every later step. `ru-band` compares the band command, which is unchanged.
   - **The fix, in `run_metal.py` only:**
     - `_commands` gains a keyword-only `traj: bool = False`. The route command carries `--traj` only when it is true.
     - The default builds the command attempt 2 recorded, which `measure_r28` replays.
     - `_run_one` passes `traj=True` to the recorded and the actual command. Item 2's rule ("in both the recorded and the actual command") holds for every run this slice makes, and `runs2/`'s `run.json` files keep their bytes.
   - **The test:** `tests/unit/test_v070_runs.py::test_verdict_checks_and_traj_command` calls `tool._commands("fx", "run", 0, 1, traj=True)` for its existing assertion. It gains one assertion: the default route command has no `--traj`. Nothing else in it changes.
   - **Not changed:** `measure_r28.py` and `tests/unit/test_measure_r28.py`. They are slice 35's and audited, and attempt 2's commands are history, so the test is not loosened. This is not R42's barred flag either: `traj` picks which command is built, and it does not switch a test of `judge`.
   - **Proved by resolve** (scratch clone of `ca8f129` with this fix, no calculator): `pytest tests/unit/test_measure_r28.py tests/unit/test_v070_runs.py tests/unit/test_band_guess.py` 98 passed. Run `ruff format` on the file: the new signature wraps.
   - **Commit:** `run_metal.py` and `test_v070_runs.py` together, the subject ending `(OPR.0.7.0.46)`, before any record commit.

3. **The report root (R3).** In `panel_report.py` and `build_core_table.py`, the runs constant becomes `research/cores/v0.7.0/runs2`. `make_core_template.py` takes its `--run` directory as given.
   - `research/cores/v0.7.0/runs/` keeps only the committed gate-2 runs, and no tool of this slice writes there.
   - The restored tests that read the committed `runs/pd_oa_arcl/H` run pass their path explicitly, and stay as they are, with one exception (R42).
   - **(R42)** `test_gate_verdicts_follow_rule` and `test_gate2_items_follow_rule` re-judge committed runs made before slice 39, which have no check record. They keep their paths, runs and assertions and call `run_metal.judge_slice09` in place of `judge`. That one name is their only edit.

4. **The runs.** One host job per type, from the project root, in this order: `pd_oa_arcl`, `pd_oa_arbr`, `pd_oa_ari`, `pd_re_arar`, `pd_re_arn`. **All five substituents each.** `pd_oa_arcl/H` is run again: the gate-2 run predates every fix.
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-rerun-<rxn> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/run_metal.py --rxn <rxn> --sub H --sub Me --sub OMe --sub F --sub CF3 --root research/cores/v0.7.0/runs2
   ```
   - **Then the held-out:** `--job ts-v070-rerun-heldout-pd … run_metal.py --heldout pd`, with no `--root`. Held-outs keep the default root, `research/cores/v0.7.0/heldout/pd`, which is empty at HEAD.
     - **(R43, R44)** That run (FAIL `band:relax_graph_changed`) stands. Slice 49's verdict was REAL MINIMUM, so there is no re-run, and under TJ's B no new host work.
   - **One attempt per run.** `exit: 75` means submit again. Logs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
   - **(R41) `pd_re_arn` follows slice 44's outcome.** If slice 44 adopted pyrrolyl, its fixtures are the pyrrolyl ones. If slice 44 took TJ's B (NH₂ and the guard kept), H, Me, OMe and CF3 are expected to end `band:relax_graph_changed`. They are reported as they read and are not a stop.
   - **(R41) End relaxes at the cap.** Every end whose `band.json` reads `relax_converged` `false` with `relax_grad_calls` 501 (`END_RELAX_MAX_STEPS`) is named in `PROOF.md`. That is ADR-0075's refutation test: the lead takes it to TJ, and nothing is re-run and no cap is raised.

5. **Pack the frames (C7).** Run `uv run --frozen python -I research/cores/v0.7.0/tools/traj_pack.py research/cores/v0.7.0/runs2/pd_*/* research/cores/v0.7.0/heldout/pd`.
   - On a `TRAJ_CAP` line (exit 1), stop. Commit no frames, and hand back with the run and its size. The cap is a named constant (slice 40 item 6), and changing it is a spec-only edit through the lead.

6. **Held-out, priors, cores and stall point 2:** slice 12 items 4–7, with `runs2` for `runs`.
   - **Held-out:** `check_heldout.py` prints the Pd line `ok`. The held-out's `verdict.json` is recorded as it is, `soft_mode_along_active` included.
     - **(R44)** The held-out is the first run, recorded `FAIL` `band:relax_graph_changed`, and its `verdict.json` is not edited. `check_heldout.py` compares descriptors, not verdicts, so its Pd line still reads `ok`.
   - **Priors:** `derive_panel_priors.py --runs 'research/cores/v0.7.0/runs2/pd_*/*/run.json'`, then `merge_priors.py`, as slice 12 item 5. The `MERGE` and `MOVED` lines are quoted as they read.
   - **Cores:** for each verified H run, `make_core_template.py`, then `build_core_table.py --family pd`, then `check_cores.py check` (exit 0). **Deviation (c):** the template rule includes the tool's tie-break for atoms the rule leaves symmetric (the two ortho carbons, the two PH3): the order is moved to the placement the router's matcher picks on the run's relaxed reactant, repeated to a fixed point, and a run with no fixed point is an error. That is the rule as `make_core_template.py` states it at slice 38's sha256.
     - **(R43, slice 49)** One case is added: a cycle whose matches tie in `fit_rmsd` (to `TIE_RMSD_ANG = 1e-9`) takes the cycle's lexicographically smallest order. `pd_re_arn/H` gets its template that way (`atom_map` `[0, 1, 16, 21, 25, 2, 6, 12, 15]`). A cycle with unequal fits is still an error.
     - The three `template.json` files already written (`pd_oa_arcl`, `pd_oa_arbr`, `pd_oa_ari`) are regenerated, and they must be byte-identical.
     - **(R43, slice 49)** `check_cores.py check` reads `.gz` frames decompressed and skips `__pycache__/`. It must exit 0 with no `FAIL:home_path`.
   - **Stall point 2:** `panel_report.py --stall --family pd` writes `research/cores/v0.7.0/STALL.md`. Its stop rule is slice 12 item 6's under R30, and under R44.
     - **(R44)** `panel_report.py` gains `V070_HELDOUT_GATE: Final = False` beside `V070_COUNTS_GATE`, with a docstring naming R44 and TJ's "TS: B".
     - `stall_verdict` gains `heldout_gate: bool | None = None` (after `counts_gate`), read the way `counts_gate` is read. The result is: stop iff `core == 0`, or (`heldout_gate` and the held-out is `FAIL`), or (the counts gate and a count inequality). `reason` still names every inequality that holds, `heldout=FAIL` included.
     - `test_stall_verdict_rule` passes `heldout_gate=True` to its existing `heldout=FAIL` assertion, which keeps `(True, "heldout=FAIL")`. It adds three assertions: the same figures with the default give `(False, "heldout=FAIL")`; `core=0` with a FAIL held-out still stops; and `V070_HELDOUT_GATE is False`.
     - The old rule stays tested under `heldout_gate=True`. The default changed by TJ's decision; the test is not loosened.
     - **Expected:** `heldout=FAIL verdict=continue`, `core` ≥ 1, exit 0. On `stop` (`core=0`), commit the records and hand back for TJ.

7. **The report.** `panel_report.py --rxn <rxn>` writes `research/cores/v0.7.0/runs2/<rxn>/PANEL.md` with:
   - slice 12's `RUN` and totals lines;
   - slice 40's `TRAJ` lines and `RUN.md`;
   - slice 43's `BAND` lines;
   - one line per run: `CHECKS <rxn>/<sub> <stage>:<test_failed|pass>,…  tier3_start=<source_stage[:step]|none>`.

   A new `panel_report.py --summary` writes `research/cores/v0.7.0/runs2/SUMMARY.md`:
   - **`PANEL2 passed=<k>/25`,** and, as a stated line, `first panel (slice 12, uncommitted, R31): 3/25`;
   - **`HELDOUT pd verdict=<…> reason=<…>`** on its own line, followed by the sentence: "The Pd held-out is the only out-of-sample evidence for K_INIT (ADR-0072) and ΔE_ill (ADR-0073); the 25 panel runs are in-sample for both, because both were chosen on the first panel." (F12). **(R44)** When the held-out's verdict is `FAIL`, one more sentence follows: "The Pd held-out run failed (reason above), so in v0.7.0 K_INIT and ΔE_ill have no out-of-sample evidence (R44)." `test_summary_lines` asserts it for a FAIL held-out and its absence for a PASS one;
   - **W02:** for `pd_oa_arbr/F` and `pd_oa_ari/F`, one `RECHECK <rxn>/F` line per check record: `stage`, `test_failed`, `n_below_cutoff`, `imaginary_cm1`, `soft_imaginary_cm1`, `forward`/`backward` `ran`/`stop_reason`, `reaction_match`;
   - **W09:** for each `pd_re_arar/<sub>`, an `ARAR <sub>` block with its verdict and reason, the `BAND` line, every `CHECKS` entry, `tier3_start`, and the lowest six frequencies of the returned stage's check record. Its vocabulary is PASS or FAIL with `test_failed` and the `run_metal` reason. No other category exists (TJ #9; C5).

   Every report is deterministic, holds no home path, and is covered by `test_panel_records_regenerate`, which extends to `SUMMARY.md`.

8. **Slice 12 item 8's test edits,** with R31's rulings:
   - **`test_computed_priors.py`:** `COMPUTED_BY` and `test_shipped_computed_entries` as slice 12 item 8. **Deviation (b):** `test_comparisons_round_trip` is in this slice's touches, because it is F28's direct consequence.
   - **`test_shipped_priors.py::test_shipped_keys_match_fixtures`:** the `lit` loop runs over `(*table.entries, *table.comparisons)`. **Deviation (a):** slice 26 already turned 3 of the 6 `lit` records into `computed_ts`, so the count is 3, not slice 12's 6 (R31). The test derives it from the tables; it is not typed. Lines 81-82 are untouched.
   - **`test_core_schema.py::test_shipped_table_cores_and_gaps`:** slice 12 item 8's two assertions.
   - The backup's hunks for these three files (`~/.hacf/ts-hacf/backups/slice12-halt-20261214/tracked.patch`) may be read as a starting point. Every value they pin is re-read from this slice's own records.

9. **The 23 data pins** (R31's stop row; each derives from the tables and never types a new number):
   - **`tests/unit/test_priors_snapshot.py` (18):** the `repo` fixture writes `table.json` with `templates` filtered to `DA_ID`. Nothing else in the file changes.
   - **`tests/unit/test_sources.py` (3):**
     - `test_old_tables_load`: `templates == len(CoreTable.load_shipped().templates)`;
     - `test_shipped_sources_derived`: run `tools/backfill_sources.py` in write mode over the three shipped files, so the `sources.json` ledger is current. The test's counts follow the ledger. After slice 48, a comparison is an item: `items=` and the `source_counts` the test compares with `taken` cover `(*entries, *comparisons, *templates)`, so the three Pd `lit` comparisons are counted (R37);
     - `test_sources_md_current`: regenerate `SOURCES.md` with `python -m eta_tsopt library sources`, never by hand.
   - **`tests/unit/test_heldout.py::test_check_heldout_planted_and_rerun`:** the rerun points at a tmp root, so the committed Pd held-out run is not found. It expects `FAIL:no_run` as it did.
   - **`tests/unit/test_library_tools.py::test_inspect_levels_and_misses`:** the core-id list is the shipped table's ids, derived.
   - **The two commercial tests** (`test_commercial_filter_shipped`, `test_cli_commercial_and_sources_exits`) pass after slice 37 (Option A). Their kept counts follow the tables, derived. The four `COMMERCIAL drop` lines stay exactly as they are.

9a. **(R45) `test_shipped_cores_match_own_reactant` checks the record's map by slice 49's rule.**
   - **The failure (oracle `ts-v070-oracle-s46`, `320021e`):** for `pd2_pph3x2_arpyrrolyl_re_v1`, `match.atom_map` is `[0,1,16,21,25,2,6,15,12]` and the record's `atom_map` is `[0,1,16,21,25,2,6,12,15]`.
   - **Measured by resolve (no calculator, the committed tree):** `n_matches=8` counts every match, not ties. On the shipped template the pick fits `0.8148397513189838` Å and the record's map `0.8311964132623236` Å. The matcher's choice is strict, so a tie-aware test within `TIE_RMSD_ANG` on the shipped template would still fail, and the matcher's tie rule is not involved.
   - **The cause:** `make_core_template.refine` rebuilds the template's coordinates from `ts.xyz` at each order. Swapping the two pyrrolyl alpha-carbons in both the map and the core gives the same fit, so `pd_re_arn/H` is a 2-cycle: `A → P` at `0.8148397513189838` and `P → A` at `0.8148397513189837`. `settle` returns the smaller order, `A`, and the template keeps `ts[A]`'s coordinates. On those coordinates the matcher prefers `P`. No order is a fixed point, so the old assertion cannot hold for this core under slice 49's rule.
   - **The check:** the record's `atom_map` must be what `settle` returns from it, with the matcher on the shipped template as the step.
     - Load `research/cores/v0.7.0/tools/make_core_template.py` with `importlib`, as `test_r43_tools.py` does, and call its `settle`. Its body and `TIE_RMSD_ANG` are not copied.
     - `step(order)`:
       - asserts `sorted(order) == sorted(record["atom_map"])`;
       - builds the shipped template with `core_coords` and `core_symbols` re-indexed to `order` through the record's map (`template.model_copy(update=...)`), keeping the pattern and the active primitives, as `refine` does;
       - returns `match_core(symbols, x_r, that, required_bonds=required)`'s `(matched, atom_map, fit_rmsd)`, with `required` from `diff_reactant_product` exactly as `_eligibility` builds it.
       - The shipped coordinates are `ts[A]` centred, so re-indexing gives `refine`'s template for `order` without reading `ts.xyz`.
     - `assert settle(record["atom_map"], step) == record["atom_map"]`, and `assert settle(list(match.atom_map), step) == record["atom_map"]`, so the record is the cycle's canonical member from either start.
     - The `CORE` print line is unchanged, with `match` still `_eligibility`'s.
     - For a fixed-point core the first step returns the record, so the check is the old one. It fails on a map off the cycle, on an unequal-fit cycle (`settle` raises), on a pick outside the record's atoms, and on a record stored at a cycle's larger order.
   - **Proved by resolve (scratch script, committed tree `e4b8728`):** `settle` reproduces the record on all five shipped cores. With the pyrrolyl record planted as `P` (coordinates `ts[P]`), it returns `A`, so the planted record fails.
   - **Not changed:** `make_core_template.py`, `projection.py`, `conserved_cores.json` and every record. No run moves.
   - **Commit:** `tests/unit/test_shipped_cores.py` alone, subject ending `(OPR.0.7.0.46)`. It does not need the records.

10. **Committed, by explicit path:**
    - every run directory under `runs2/` and `heldout/pd/`, packed (item 5), with `MANIFEST.json`;
    - each `template.json`, `PANEL.md`, `RUN.md`, `SUMMARY.md` and `STALL.md`;
    - the two shipped tables, `sources.json` and `SOURCES.md`;
    - `run_metal.py`, `panel_report.py`, `build_core_table.py`;
    - the tests of items 2, 7, 8 and 9, `tests/unit/test_band_guess.py` (item 2, R42) included.

    Commit the tools and tests first, tagged `(OPR.0.7.0.46)`, then the records. Never stage another seat's file.
    - **(R44)** `heldout/pd/` is the first held-out run (FAIL), committed here with the panel.
    - Slice 49 committed `make_core_template.py` and `tools/check_cores.py` (`b28df1b`). This slice does not stage them or any held-out fixture.
    - **(R44)** Item 2a's commit comes first, then item 6's `panel_report.py` change with its test, then the records.

11. **Hand-back:** quote the `STALL2 family=pd` line, `SUMMARY.md`'s `PANEL2` and `HELDOUT` lines, the W02 `RECHECK` lines, the five `PANEL.md` totals, the `MERGE` and `CORE` lines, and every run that failed `soft_mode_along_active`, with its overlap.
    - **Expected under R30 and R44:** `heldout=FAIL verdict=continue` with `core` ≥ 1. Slice 47 (the preview) then reads this slice's bands, and slice 17 follows it.
    - **(R44)** Also quote slice 49's `VERDICT REAL MINIMUM adopted=none` line and `SUMMARY.md`'s R44 sentence. Say that the Pd priors and cores have no out-of-sample test in v0.7.0. Quote item 2a's `test_measure_r28.py` result (40 passed).

## 3. Implementation Plan (Task List)

- [x] Items 1–5 (done before the R43 stop; PROOF.md).
- [x] (R44) Item 2a (the `_commands` fix and its test); commit; `test_measure_r28.py` 40 passed.
- [x] (R43, R44) Item 0's resume preconditions, quoted.
- [x] (R44) Item 6's `V070_HELDOUT_GATE` and item 7's sentence, with their tests; commit the tools, tagged.
- [x] Item 1's preconditions, quoted.
- [x] Items 2–3 (`run_metal.py`, the root constant) and their tests; commit the tools, tagged; run the oracle.
- [x] Item 4: five type jobs, then the held-out job, one at a time.
- [x] Item 5: pack. Item 6: held-out check, priors, cores, stall line. Item 7: the reports.
- [x] Items 8–9: the test edits and the pins. Then the oracle once on the committed tree.
- [x] (R45) Item 9a: commit `test_shipped_cores.py`, then the oracle once more on the committed tree (host job ending by 14:30Z on 2026-12-16, or after the advisor's all-clear).

## 4. The Negative Space (Constraints)

- **DO NOT** start before item 1 holds, and in particular before slice 45 is audited.
- **DO NOT** retry, resume, delete or re-run a run, or change a fixture, setting, constant or rule after a verdict (F12: no tuning after).
  - **(R44)** Under TJ's B nothing is re-run, the held-out included, and its `verdict.json` is never edited. No host job is submitted, except an oracle run that ends by 14:30Z on 2026-12-16 (the tj-intel reboot is 15:00–17:00Z). Otherwise wait for the advisor's all-clear.
  - It does not edit `make_core_template.py`, `tools/check_cores.py`, the held-out fixture, `measure_r28.py` or `tests/unit/test_measure_r28.py`.
- **DO NOT** pass `--max-grad-calls` or `--max-grad-equiv`. The cascade runs at its own caps.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** write under `research/cores/v0.7.0/runs/`, or read the first panel's backup as a result.
- **DO NOT** add a third verdict, a "no barrier" category, or change ADR-0009's −50 cm⁻¹ cutoff (TJ #9; C5).
- **DO NOT** put a held-out run in the panel glob, a shipped table or `comparisons`.
- **DO NOT** type a pinned count, a value or a coordinate by hand: every pin of item 9 derives from the tables.
- **DO NOT** edit `src/` code (`*.py`). Only the shipped data tables and `sources.json` change under `src/`.
- **DO NOT** set `approved=True`, lower a count, or work around a stall.
- **DO NOT** commit unpacked frames, or a run over the cap.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] Item 1's preconditions quoted in `PROOF.md`, including slice 45's `audited`, ADR-0072 and ADR-0073 `CANON`, and ADR-0074's status.
- [ ] (R43, R44) Item 0's resume preconditions quoted: slice 49 `audited`, its `VERDICT REAL MINIMUM adopted=none` line, the held-out's `verdict.json` (`FAIL`, `band:relax_graph_changed`), `heldout/pd/traj/MANIFEST.json`'s sha256 (`37517e5f…`), and the preserved tree's sha256 check against the backup.
- [ ] Six host-job exits recorded (five types and the held-out). (R44) No seventh job.
- [ ] (R44) Item 2a: `tests/unit/test_measure_r28.py` 40 passed, `test_verdict_checks_and_traj_command` PASSED, and `git diff --exit-code <Start> -- research/cores/v0.7.0/tools/measure_r28.py tests/unit/test_measure_r28.py` exits 0.
- [ ] (R44) `test_stall_verdict_rule` and `test_summary_lines` PASSED, and the `STALL2 family=pd … heldout=FAIL verdict=continue` line quoted.
- [ ] (R41) The end relaxes that stopped at `END_RELAX_MAX_STEPS` are named, or `none` is stated.
- [ ] `traj_pack.py` exit 0, and the sha256 of every `MANIFEST.json` quoted.
- [ ] `tests/unit/test_v070_runs.py` PASSED, with the `soft_mode_along_active` judge test, `test_panel_records_regenerate` (with `SUMMARY.md`) and `test_core_template_rule` named.
- [ ] (R42) The strict-rule test on the committed gate runs PASSED, the two gate tests PASSED calling `judge_slice09`, and `tests/unit/test_band_guess.py` PASSED. `git diff <Start> -- tests/unit/test_band_guess.py` shows only R42's two edits.
- [ ] `tests/unit/test_computed_priors.py`, `test_shipped_priors.py`, `test_core_schema.py`, `test_shipped_cores.py`, `test_priors_snapshot.py`, `test_sources.py`, `test_heldout.py` and `test_library_tools.py` PASSED.
- [ ] (R45) `test_shipped_cores_match_own_reactant` PASSED, with its five `CORE` lines quoted. `git diff <Start> -- tests/unit/test_shipped_cores.py` shows only item 9a's edit.
- [ ] `check_priors.py`, `check_cores.py check` and `check_heldout.py` exit 0, with their Pd lines quoted.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories` and `library validate --commercial` exit 0, and `tools/backfill_sources.py --check` exits 0 (mission §5.16 step 1, R31).
- [ ] `panel_report.py --stall --family pd` prints the `STALL2 family=pd` line. Its exit, 0 or 1, is reported as the stall verdict, not as a slice failure.
- [ ] (R43) `git diff --exit-code <Start> -- 'src/**/*.py' tools/ ':!tools/check_cores.py' research/cores/v0.7.0/runs/` exits 0.
  - `tools/check_cores.py` and `research/cores/v0.7.0/tools/make_core_template.py` change only in slice 49's commits: `git log --format=%s <Start>..HEAD -- <file>` lists only subjects ending `(OPR.0.7.0.49)`.
- [ ] The slice oracle exits 0.

## Source material

- Mission §2.4 R29, R30, R31 (and its stop row `qitem-20261213132355-b1f0257a`: the pins and deviations), R32 (W02, W09, W11, C5, C7, F7, F12, the parked items), R33, R35; §5.10–§5.14, §5.16, §5.21.
- Slice 12's spec (`missions/release-0.7.0/closed/12-pd-panel/SPEC.md`, superseded): items 4–8 restated above.
- Slices 37 (Option A), 38 (the tooling, `R32_EDITABLE`), 39 (check records, overlaps), 40 (`--traj`, `traj_pack.py`, `TRAJ`/`RUN.md`), 41 (ADR-0072), 42 (`tier3_start`), 43 (`BAND`, ADR-0073), 44 (the guard, the `pd_re_arn` fix), 45 (the relaxation fix; batch 3).
- `spec/active/Draft_PRD.md` §5.9 and `spec/active/RedTeam_Report.md` §5.9 (F12).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 2, R35). Supersedes slice 12.
- R45 (2026-12-16, the oracle's last failure, `test_shipped_cores_match_own_reactant` for `pd2_pph3x2_arpyrrolyl_re_v1`; stage row `qitem-20261216083353-67bea947`):
  - **Ruling:** neither (a) nor (b). The matcher does not see a tie on the shipped template: the fits are 0.8148 and 0.8312 Å. The core is a 2-cycle of slice 49's `settle`, so no map is a fixed point. The test checks the record's map as `settle`'s result, with the shipped template as the step (item 9a).
  - **Clauses changed:** `hacf_touches` gains `tests/unit/test_shipped_cores.py`; the Confidence Mandate (one paragraph); item 9a, new; the task list; the proof contract (one line).
  - `depends_on` is unchanged, and so are the records and the tools.
- R44 (2026-12-16, TJ's "TS: B" on slice 49's `VERDICT REAL MINIMUM`, plus the `0810b24` regression):
  - **Ruling:** the held-out stays FAIL as recorded and nothing is re-run; a held-out FAIL is no longer a stop at stall point 2 (`V070_HELDOUT_GATE = False`; `core` ≥ 1 binds); `SUMMARY.md` states that there is no out-of-sample evidence; `run_metal._commands` gains `traj=False` and `_run_one` passes `True`, which fixes the 15 `test_measure_r28.py` failures without touching that test.
  - **Clauses changed:** the Intent (the R44 paragraph); the Confidence Mandate (the R43 bullet's tail); item 0 (slice 49's verdict, the held-out unchanged, item 2a first); item 2a, new; items 4, 6 (held-out, stall point 2), 7 (the R44 sentence), 10 and 11; the task list; the negative space; the proof contract (item 0's line, the host-job line, two new lines); Dependencies.
  - `depends_on` and `hacf_touches` are unchanged.
- R43 (2026-12-16, after the item 6 stop):
  - **Trigger:** held-out FAIL `band:relax_graph_changed` (N–Pd), `make_core_template.py` raised on `pd_re_arn/H`, and `check_cores.py` misread the `.gz` frames.
  - **TJ's "A":** slice 49 diagnoses the held-out by a rule it declares first, re-runs only the held-out on BUILD ERROR, and fixes both tools.
  - **Clauses changed:** `depends_on` gains OPR.0.7.0.49; the Intent (the resume); the Confidence Mandate (one bullet); item 0, new (the resume preconditions); items 4, 6, 10 and 11 (one sub-bullet each); the task list; the negative space (the exception); and the proof contract (item 0's line, the held-out job, and the `git diff` line, which now excludes `tools/check_cores.py`).
  - `hacf_touches` is unchanged. Slices 47 and 17 are not affected.
- R42 (2026-12-14, mid-build): item 2's `check_record_missing` breaks the gate tests that re-judge pre-slice-39 runs, and `test_band_guess.py`'s `_passing_result`. Ruling: `judge()` stays strict with no legacy path; `run_metal.py` gains `judge_slice09`, which only the two gate tests call; a strict-rule test on the committed gate runs; `_passing_result` gains one check record and the `RUN` literal its two new fields. Clauses changed: `hacf_touches` gains `tests/unit/test_band_guess.py`; items 2, 3 and 10; one proof line. `depends_on` is unchanged. Slices 47 and 17 are not affected.
- R41 (2026-12-14): slice 44 raises `band_guess.py`'s end-relax cap to 500 and re-runs pyrrolyl; on a fail NH₂ and the guard stay (TJ's B). Clauses changed: item 1's lore line (ADR-0075, `END_RELAX_MAX_STEPS`); item 4 (`pd_re_arn` by slice 44's outcome; end relaxes at the cap named); the proof contract (one line); Dependencies (44). `depends_on` is unchanged. Nothing else changes.
- R37 (2026-12-14): `depends_on` gains OPR.0.7.0.48 (`backfill_sources.py` covers comparisons; without it, item 9's write mode refuses the table once the Pd `lit` values are in `comparisons`); item 9's `test_shipped_sources_derived` line; Dependencies. Nothing else changes.
- R36 (2026-12-14, R32 batch 3): slice 45 compiled. Clauses changed: `depends_on` gains OPR.0.7.0.45; item 1's slice-45 bullet; item 1's lore line and the proof contract's precondition line (ADR-0072 and ADR-0073 are CANON since `d1b11f3`; ADR-0074 added); Dependencies. Nothing else changes.

## Dependencies

- OPR.0.7.0.37 (37-r31-commercial-unsteered): licence Option A, so the computed Pd items pass `--commercial`.
- OPR.0.7.0.38 (38-r32-panel-tooling): the tools, the fixtures and `R32_EDITABLE`.
- OPR.0.7.0.41 (41-r32-scan-first-step): the first scan step and ADR-0072.
- OPR.0.7.0.42 (42-r32-tier3-start): the Tier 3 start. Through 42, slices 39 and 40.
- OPR.0.7.0.43 (43-r32-zoom-band): the zoom band and ADR-0073.
- OPR.0.7.0.44 (44-r32-arn-fixtures-guard): the relax-graph guard, the end-relax cap (`END_RELAX_MAX_STEPS = 500`, ADR-0075), and the `pd_re_arn` fixtures, pyrrolyl or, under B, NH₂ as they are.
- OPR.0.7.0.45 (45-r32-relax-step-cap): the relaxation fix, `MAX_RELAX_STEPS = 500` (ADR-0074), accepted on GFN2 on three Pd runs.
- OPR.0.7.0.49 (49-r43-heldout-diag-tools): the held-out diagnosis (R44: `VERDICT REAL MINIMUM`, so the first held-out run stands), `make_core_template.py`'s equal-fit tie, and `check_cores.py`'s `.gz` read (R43).
- OPR.0.7.0.48 (48-r37-backfill-comparisons): `backfill_sources.py` writes and checks the `source` records of comparisons, so item 9's write mode keeps the Pd comparisons and `--check` proves them (Option A's backstop).
