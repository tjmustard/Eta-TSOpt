# PROOF - OPR.0.7.0.33 The second Phase G, one recorded attempt (stall point 1)

> Execute's evidence, by Proof-contract item. Start `d8f7442`. `<tools>` is `7c683d4` and the run commit is `5ae5c2e`. The audit-ready commit adds this file, the slice and mission progress files, the ticked `SPEC.md`, the mission `NOTES.md` field notes and the ledger. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **Item 0's preconditions, before anything was written.**
  - `research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json` verdict `PASS`, and `research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json` verdict `PASS`.
  - Slices 23, 29, 30, 31 and 32 read `hacf_status: audited`.
  - `research/cores/v0.7.0/runs` did not exist: `ls` gave "No such file or directory".
  - Start (HEAD) = `d8f7442ece1c5a1227fa897874f4933d76a6a271`. `hyper_spec.py resolve` exited 0 with no warnings or errors, and `progress --event executing` exited 0 (detail: Start, `escape_tracking: v1`).
- **`<tools>` before the first job.** `7c683d4` was committed at 01:23:42Z. It holds `place_gate_fixtures.py`, the `gate_report.py` edit, `tests/unit/test_gate_fixtures.py`, the `test_v070_runs.py` additions (the synthetic tests), the ten fixture files and `GATE2_LIMITS.md`, and nothing else. The first job log, `gate2-pd-20261211T012353Z.log`, starts with `# started 20261211T012353Z at 7c683d4`.
- **`GATE2_LIMITS.md` matches item 3's table.** Every value holds. One line moved: `band_guess.py:68` is now `:70`, and the file is unchanged since `bbfbcea`. Slice 26's route table holds line for line: `git diff --exit-code bbfbcea d8f7442 --` over the eleven `src/` files it cites exits 0.
- **Placement (item 1).** `uv run --frozen python -I research/cores/v0.7.0/tools/place_gate_fixtures.py` exited 0 and printed `PLACED pt_oa_arh …` and `PLACED ru_ins_ch3 …`. The four `.xyz` files of each fixture are byte-identical to the measure fixture and to its `outputs` sha256s.
- **Five host jobs, one attempt each, none `75`.** Each is item 5's command verbatim, run through `hacf-host.py job run --job ts-v070-gate2-<family> --ram-mb 2048 --wait-s 21600`. Each wrapper printed `exit: 0`, the driver's own exit: every run was judged. Logs are under `~/.hacf/ts-hacf/runs/v0.7.0/`:
  - `gate2-pd-20261211T012353Z.log`: exit 0 at 01:55:34Z;
  - `gate2-ni-20261211T015538Z.log`: exit 0 at 02:09:55Z;
  - `gate2-ptir-20261211T020959Z.log`: exit 0 at 02:36:20Z;
  - `gate2-rh-20261211T023623Z.log`: exit 0 at 03:43:18Z;
  - `gate2-ru-20261211T034323Z.log`: exit 0 at 04:44:23Z. It waited in the host queue 03:43Z–04:30Z, because `ts-hacf` "runs alone" until 2026-12-18T00:49Z after slice 32's r23 job went over its RAM budget. It then ran; it did not exit 75.
- **The record.** `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2; echo $?` printed the five `GATE` lines with `expected=` and `item=`, Ni's three `SPIN` lines and the totals, then `exit: 0`. `--require-pass` exits 1.
- **`tests/unit/test_gate_fixtures.py`:** 4 PASSED (`test_placement_regenerates`, `test_placed_state`, `test_expected_diff_from_relaxed`, `test_placement_refuses_mismatch`).
- **`tests/unit/test_v070_runs.py`:** 12 PASSED.
  - The six slice 10 tests are unedited (`git diff d8f7442 HEAD -- tests/unit/test_v070_runs.py` is additions only).
  - The six new ones: `test_gate2_record_regenerates`, `test_gate2_items_follow_rule`, `test_gate2_run_records`, `test_gate2_grad_totals`, `test_gate2_require_pass` and `test_gate_attempt1_unchanged`.
  - Command: `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_gate_fixtures.py tests/unit/test_v070_runs.py -v`, 16 passed, exit 0.
- **Untouched since Start.** The Proof contract's `git diff --exit-code d8f7442 -- src/ tools/ research/cores/v0.7.0/GATE.md … tests/unit/test_metal_fixtures.py` gave `freeze-start exit: 0`.
- **Frozen since `<tools>`.** `git diff --exit-code 7c683d4 -- research/cores/v0.7.0/tools/gate_report.py research/cores/v0.7.0/tools/place_gate_fixtures.py tests/data/metal/pt_oa_arh tests/data/metal/ru_ins_ch3` gave `freeze-tools exit: 0`.
- **Oracle, run once at the end at `5ae5c2e`** (`PYTHONDONTWRITEBYTECODE=1`, run directly, not through the host queue):
  - `uv run pytest tests/unit tests/integration -q -p no:cacheprovider`: **1866 passed, 2 skipped**, exit 0;
  - `uv run ruff check .`: 0;
  - `uv run ruff format --check .`: 0 (642 files);
  - `uv run mypy`: 0 (54 files).
  - Targeted runs before `<tools>`: the two slice test files plus `test_metal_fixtures.py` and `test_shipped_cores.py`, 149 passed, exit 0.
- **Push guard (§5.16 step 7), all five lines over `d8f7442..HEAD`** (`git rev-list --objects HEAD ^d8f7442`; the snapshot-blob line also excludes `^origin/main`), at `5ae5c2e`. Each printed nothing and exited 1: `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`, `guard r22 blob exit: 1`.
- **Homescan.** `git grep -nIE '/home/…|/Users/…' HEAD --` over `runs/`, `GATE2*.md`, the two tools, the two test files and the two fixtures gave `homescan exit: 1`. `test_no_home_path_in_runs` covers every tracked file under `research/cores/v0.7.0` and passes.
- **Bytecode.** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research -name __pycache__` is empty after every job.
- **Ledger.** `spec/compiled/architecture.yml` is tracked and staged with the audit-ready commit.
  - `ensure-node --from-spec` exited 0 and skipped three glob touches: `tests/data/metal/pt_oa_arh/**`, `tests/data/metal/ru_ins_ch3/**` and `research/cores/v0.7.0/runs/**`. The node's existing globs `tests/data/metal/**` and `research/cores/v0.7.0/**` already cover all three, so `--files` was not used.
  - `library`'s `files` went from 99 to 104. Added: `GATE2.md`, `GATE2_LIMITS.md`, `GATE2_READING.md`, `place_gate_fixtures.py` and `tests/unit/test_gate_fixtures.py`. None was dropped.
  - `hypergraph_updater.py --from-diff d8f7442 --apply --slice OPR.0.7.0.33 --json` exited 0. Nodes: `library`. Radius: `library` and `router`. `lore_stale_candidates` was empty, and the code graph read `stale_index`.
  - `unmapped`: the slice and mission progress files, `SPEC.md`, the ledger itself, and the untracked `spec/archive/**` (names only, never read).
- **Code graph.** `hyper_codegraph.py index` ran at the start, but its output was cut to the last two lines (`components: []`), so whether it printed `index: ok` then is not recorded. Run again before the audit-ready commit, it printed `index: ok` (codebase-memory-mcp 0.12.1).
- **Licence checks.** No third-party code, dataset or paper was read. Only this project's own code and records were used.

## Results (item 9, stall point 1)

**1 of 5 items PASS. Branch: any FAIL. This was the waiver's one attempt.** The `GATE` lines, the `SPIN` lines and the totals, verbatim from `GATE2.md`:

```
GATE pd rxn=pd_oa_arcl verdict=PASS reason=ok band_converged=True band_grad=1784 relax_grad=129 band_wall_s=87.176 route_exit=0 route_grad=2036 route_hess=52 route_wall_s=811.891 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd expected=n/a item=PASS
GATE ni rxn=ni_oa_arcl verdict=FAIL reason=route_exit_1 band_converged=False band_grad=9002 relax_grad=158 band_wall_s=274.382 route_exit=1 route_grad=2589 route_hess=34 route_wall_s=581.04 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Ni,C_sp3_cn4--breaking:ring3--Ni_sd_cn5@Ni expected=n/a item=FAIL
GATE ptir rxn=pt_oa_arh verdict=FAIL reason=route_exit_1 band_converged=True band_grad=1838 relax_grad=80 band_wall_s=89.043 route_exit=1 route_grad=2866 route_hess=34 route_wall_s=760.77 tiers=1.5,2:direct,guess,scan,3 run_diff=H_s_cn1--forming:ring3--Pt_sd_cn4@Pt,C_sp3_cn4--breaking:ring3--H_s_cn1@Pt,C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt,C_sp3_cn4--Pt_sd_cn4--H_s_cn1@Pt expected=match item=FAIL
GATE rh rxn=rh_52_re verdict=FAIL reason=route_exit_1 band_converged=True band_grad=5186 relax_grad=259 band_wall_s=329.912 route_exit=1 route_grad=2745 route_hess=34 route_wall_s=1171.928 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--C_sp3_cn4@Rh,H_s_cn1--forming:ring3--Rh_sd_cn5@Rh,H_s_cn1--forming:ring3--Rh_sd_cn5@Rh,C_sp3_cn4--breaking:ring3--Rh_sd_cn5@Rh,C_sp3_cn4--Rh_sd_cn5--H_s_cn1@Rh,C_sp3_cn4--Rh_sd_cn5--H_s_cn1@Rh,H_s_cn1--Rh_sd_cn5--H_s_cn1@Rh expected=n/a item=FAIL
GATE ru rxn=ru_ins_ch3 verdict=FAIL reason=band:calculator_error band_converged=False band_grad=4241 relax_grad=318 band_wall_s=817.819 route_exit=None route_grad=None route_hess=None route_wall_s=0.0 tiers=none run_diff=C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru,H_s_cn1--forming:ring3--Ru_sd_cn5@Ru,C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru,C_sp3_cn4--Ru_sd_cn5--H_s_cn1@Ru expected=match item=FAIL
SPIN band/r_relaxed.xyz e1=-32.87886276 e3=-32.75051771 lower=1
SPIN band/p_relaxed.xyz e1=-32.85724658 e3=-32.76963482 lower=1
SPIN route/ts.xyz e1=-32.81562426 e3=-32.74124652 lower=1
GATE totals wall_s=4923.961 grad_calls=33231 hess_calls=154 passed=1/5
```

What the record shows, without explaining or tuning anything:

- **Expected diffs.** Pt and Ru both read `expected=match`: the relaxed run diff is the declared one.
- **Ru.** Its band stopped `calculator_error` after 4241 band gradients, with all 11 image energies finite. The job log has no calculator error text beyond that reason, and the route never ran. `ru_ins_ch3/H` has no `band/guess.xyz` and no `route/`.
- **The `route_exit_1` FAILs (Ni, Pt and Rh)** each reached tier 3.
- **`GATE2_READING.md`, information only.** The gate-2 relaxed ends replay slices 29 and 30 exactly: max per-atom displacement 0.000000 Å at both ends, for both Pt and Ru. Ru's N29–H40 is 1.012561 Å (r) and 1.014766 Å (p); there is no TS.

## Deviations for the auditor

1. **The four committed-run tests landed in the run commit, not in `<tools>`.** These are `test_gate2_record_regenerates`, `test_gate2_items_follow_rule`, `test_gate2_run_records` and `test_gate2_grad_totals`; they read `runs/` and `GATE2.md`, which did not exist at `<tools>`. Task 3 names only the synthetic tests for `<tools>`, and `test_v070_runs.py` is not in item 4's frozen list. `test_gate2_require_pass` and `test_gate_attempt1_unchanged` are in `<tools>`.
2. **`GATE2_READING.md` was written by a scratch script outside the repository.** The slice's touches name no reading tool, so none was added. The file states its method, which is easy to recompute: raw Cartesian per-atom distance with no alignment, the N29–H40 norm, and each `verdict.json` `tiers`.
3. **The placement command text.** Item 1 says the record's `command` is "replaced by the placement command" but gives no literal. It is `uv run python research/cores/v0.7.0/tools/place_gate_fixtures.py`, the builders' `GENERATOR` convention.
4. **One extra placement check.** The tool also refuses when the builder's `fixture.json` `rxn` is not the item's. It cannot fire on the audited builders.
5. **Push guard scope.** Run over `d8f7442..HEAD`, as slice 32 ran it over its own commits. The lead runs it on the pushed ref at release.
6. **Two commits after `<tools>`.** The run commit `5ae5c2e` holds the records and the tests. The audit-ready commit holds this file, the progress files, the ticked `SPEC.md`, `NOTES.md` and the ledger. Slices 31 and 32 did the same.

## Artifacts

- proof/33-qa.md - qa PASS: built and recorded as written: 5 gate runs one attempt each (host log), GATE2.md regenerates, 1/5 PASS = stall point 1; oracle 1866 passed

## Residue / caveats

- The cause of Ru's `calculator_error` is not recorded beyond `band.json` `failure`. Per the slice, it is not investigated here.
- Untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/` are not this slice's. They were left alone.
