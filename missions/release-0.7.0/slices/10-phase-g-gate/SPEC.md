---
id: OPR.0.7.0.10
slice: 10-phase-g-gate
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Run Phase G: the H member of each family's gate type (pd_oa_arcl, ni_oa_arcl, pt_oa_sih, rh_52_re, ru_22_form) as one host job each through run_metal.py, one attempt and no retry, record the five verdicts in GATE.md with a deterministic reporter and commit the runs, so that all five PASS opens the panels and any FAIL stops the release and goes to TJ (stall point 1)."
depends_on: [OPR.0.7.0.9]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/band_guess.py, research/cores/v0.7.0/tools/run_metal.py, tests/unit/test_band_guess.py, research/cores/v0.7.0/tools/gate_report.py, research/cores/v0.7.0/GATE.md, "research/cores/v0.7.0/pd_oa_arcl/H/**", "research/cores/v0.7.0/ni_oa_arcl/H/**", "research/cores/v0.7.0/pt_oa_sih/H/**", "research/cores/v0.7.0/rh_52_re/H/**", "research/cores/v0.7.0/ru_22_form/H/**", tests/unit/test_v070_runs.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Phase G, one verified GFN2 TS per family (stall point 1)

## Intent

Run TJ's precondition: **"Prove one verified GFN2 TS per family before building any panel"** (Q1-A, row `qitem-20261207225731-3a0a5ae6`). That means five named reactions, the H member of each family's gate type, one host job each, with one attempt each and no retry.

Each run is judged by slice 09's PASS rule. The five verdicts are recorded in `research/cores/v0.7.0/GATE.md` by a deterministic reporter, and the five run directories are committed.

The verdicts decide what happens next:
- **All five PASS:** the panels (slices 12–16) may start.
- **Any FAIL:** this is stall point 1. The release stops, and the builder hands back the five `GATE` lines for TJ. Nothing is tuned.

Mission `release-0.7.0` §5.12; findings F4, F10, F16, F22; ADR-0064. Replan R1, batch 2; replan R8 (item 0: the end-point relaxes' gradient calls are recorded and counted, before any GFN2 run).

## 1. The Confidence Mandate

**Score: 9/10.**
- The gate is fixed in advance:
  - the five reactions and why each was chosen (mission §5.12 table);
  - the PASS rule (slice 09 item 3, mission §5.8);
  - the Ni spin rule;
  - one attempt each, all five run in order whatever an earlier one gave;
  - the record format.
- The slice's own proof is **verdict-independent**: it passes when the five runs happened and are recorded truthfully, whatever they gave. The chemistry's outcome is the stall rule's input, not this slice's pass condition.
- Below 10: the verdicts themselves are unknown until the runs finish. That is the point of the gate.

## Mini-requirements

0. **(R8) Record the relax gradient calls, before any host job.** Slice 09's `band.json` `n_grad_calls` and the RUN line's `band_grad` count the CI-NEB only; the two end-point relaxes' gradient calls are recorded nowhere, and under "one attempt each" a gate run can never be repeated to recover them. This item is the only change to slice 09's tools in this slice. It is built, tested and committed on its own **before the first gate job**; its sha is `<tools>` in `PROOF.md`, and from then on `band_guess.py` and `run_metal.py` are frozen.
   - **`research/cores/v0.7.0/tools/band_guess.py`:**
     - `band.json` gains `relax_grad_calls: {"r": <n>, "p": <n>}`. Each `<n>` is that relax's `MinimizeResult.n_grad_calls` (`src/eta_tsopt/opt/minimize.py`, the dataclass field `n_grad_calls: int`, "Gradient evaluations spent by this run", the objective's count over that one `minimize` call).
     - The counts are taken in the relax loop, so every `band.json` written carries them: on success and on every stop (`calculator_error`, `endpoints_same_graph`, `no_context`). Both relaxes run before any stop is checked (the loop does not break on a relax's calculator error), so today both counts are always integers. The rule for a relax that did not run is `null`; never write a number for one.
     - `n_grad_calls` keeps its meaning: the CI-NEB's count only, `0` when the band did not run.
   - **`research/cores/v0.7.0/tools/run_metal.py`:**
     - The verdict's fields gain `relax_grad` right after `band_grad`: `r + p` when `band.json` holds both counts as integers, else `None`. `None` arises when `band_guess.py` exited without `band.json` (the `band:exit_<code>` case), or a count is `null`.
     - So the RUN line reads `RUN <rxn>/<sub> verdict=… reason=… band_converged=<b> band_grad=<n> relax_grad=<n> band_wall_s=<s> route_exit=…` and `verdict.json` gains `"relax_grad"` (`null` for `None`), following slice 09's RUN token rules (`None` printed as `None`). No other field, order or rule changes.
   - **`tests/unit/test_band_guess.py`,** exactly these edits:
     - (a) `_Fake`'s band stub (`band = {"failure": …, "converged": True, "n_grad_calls": 7}`, ~line 194) gains `"relax_grad_calls": {"r": 5, "p": 6}`;
     - (b) the RUN-line literal in `test_run_metal_record_and_command` (~line 272) becomes `"… band_converged=True band_grad=7 relax_grad=11 band_wall_s=1.0 "`;
     - (c) `test_band_outputs_deterministic` (~line 69) asserts the LEPS band's `relax_grad_calls` has exactly the keys `r` and `p`, both integers `> 0`;
     - (d) `test_band_stops_calculator_error` (both parametrisations, ~line 150) asserts the stop's `band.json` holds `relax_grad_calls` with both counts integers `>= 0` (the stop records the counts that exist);
     - (e) `test_failed_band_runs_no_route` (~line 333) asserts `verdict["relax_grad"] is None` when `exit_code` is set (no `band.json`: the `null` case) and `verdict["relax_grad"] == 11` when the stub wrote a `band.json` with a failure.
     - Nothing else in the file changes. Line ~149's `good` arithmetic reads the CI-NEB's `n_grad_calls`, whose meaning stays; `_passing_result`, `test_pass_rule`, `test_spin_check` and `test_heldout_rerun_mode` read no band count; the determinism comparison drops only `wall_s`, and the counts are deterministic.
   - **Other consumers (checked, R8):** `check_heldout.py` reads only `verdict.json`'s `verdict`; slices 11, 14, 15 and 17 read `verdict`, not the counts; slice 17 copies the `GATE totals` line as written. Slice 12's `panel_report.py` call totals are defined the same way as item 3's (slice 12 item text, R8).

1. **The five gate runs**, in this order. Each is one host job, run from the project root, with `ETA_TSOPT_XTB` set to the xtb 6.8.0 binary the release gate names (mission §5.16 step 3):
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-gate-<family> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/run_metal.py --rxn <rxn> --sub H
   ```

   | `<family>` | `<rxn>` | Why |
   |---|---|---|
   | `pd` | `pd_oa_arcl` | the v0.6.0 failure's reaction; its held-out type |
   | `ni` | `ni_oa_arcl` | its held-out type; the spin rule runs inside `run_metal.py` |
   | `ptir` | `pt_oa_sih` | the hydrosilylation OA; its held-out type |
   | `rh` | `rh_52_re` | the [5+2] core named in the handoff; its held-out type |
   | `ru` | `ru_22_form` | the only type the Ru held-out tests |

   - **Exit codes.** `exit: 75` means the host is busy: wait and run the same command again. That is not a retry, because nothing ran. Any other exit is the run's own result and is recorded.
   - **The job log** goes outside the repository, at `$HOME/.hacf/ts-hacf/runs/v0.7.0/gate-<family>-<UTC stamp>.log`.
2. **One attempt each.** A run directory, once written, is never deleted, edited or re-run (`run_metal.py` refuses, slice 09).
   - No second type is tried for a family, and no setting, fixture or default is changed after any verdict.
   - All five run, whatever an earlier one gave.
3. **`research/cores/v0.7.0/tools/gate_report.py [--require-pass]`:**
   - **Input.** It reads the five run directories' `run.json`, `verdict.json`, `band/band.json`, `route/result.json` and, for Ni, `spin.json`.
   - **`GATE.md`.** It writes `research/cores/v0.7.0/GATE.md`, byte-deterministic, with no home path:
     - first, this exact line, which says what the totals cover: `# GATE totals: grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess; spin single points take no gradients and are not counted.`;
     - one `GATE <family> rxn=<rxn> verdict=<PASS|FAIL> reason=<…> …` line per family, in the table's order, carrying every `RUN` field of slice 09 item 2 plus item 0's `relax_grad`, in `verdict.json`'s order;
     - Ni's three `SPIN` lines;
     - a `GATE totals wall_s=<sum> grad_calls=<sum> hess_calls=<sum> passed=<k>/5` line. **(R8)** `grad_calls` = Σ over the runs present of (`relax_grad` + `band_grad` + `route_grad`): the two end-point relaxes, the CI-NEB and the route. A `None` field adds 0 (that step did not run, or `band.json` was not written; the family's own `GATE` line shows the `None`). `hess_calls` = Σ `route_hess`. `wall_s` = Σ (`band_wall_s` + `route_wall_s`);
     - a `GATE missing <family>` line for any absent run.
   - **Exit.** 0 when all five runs are present and recorded. With `--require-pass`, exit 0 only when all five are `PASS` (the panels' precondition), else 1.
4. **Committed:** `GATE.md` and, per run, `run.json`, `verdict.json`, `band/{band.json,r_relaxed.xyz,p_relaxed.xyz,guess.xyz}`, `route/{result.json,ts.xyz}` and Ni's `spin.json`, each staged by explicit path. Nothing else the route wrote is committed.
5. **Tests: `tests/unit/test_v070_runs.py`,** with `no_network`, `guard_home` and `tmp_path`:
   - `gate_report.py` regenerated from the committed run directories is byte-identical to the committed `GATE.md`;
   - every `GATE` verdict equals slice 09's PASS rule re-applied to that run's committed `result.json`, `band.json` and `spin.json`;
   - each run's `run.json` charge and multiplicity equal mission §5.10's table, and its route command carries the `PRE_V070_SNAPSHOT` `--priors` path and no `--max-grad-calls`;
   - no committed file under `research/cores/v0.7.0/` holds a home path;
   - `--require-pass` on synthetic run directories: exit 0 with five PASS, exit 1 with one FAIL;
   - **(R8)** every committed `band/band.json` has `relax_grad_calls` with integer `r` and `p`; each `verdict.json`'s `relax_grad` equals their sum; and the `GATE totals` `grad_calls` equals Σ (`relax_grad_calls.r` + `relax_grad_calls.p` + `band.json` `n_grad_calls` + `route/result.json` `n_grad_calls`) recomputed in the test from those committed files (a run with no `result.json` adds 0 for the route).
6. **Hand-back (stall point 1).**
   - **Any FAIL:** commit the record and tests as above, then hand the row back to the lead with the five `GATE` lines, the `SPIN` lines and the totals. The lead files TJ's question. Slices 01–09 stay committed.
   - **All PASS:** hand back the same lines; the lead dispatches slice 11 and then the panels.

## 3. Implementation Plan (Task List)

- [x] **Item 0 first (R8):** make the `band_guess.py`, `run_metal.py` and `test_band_guess.py` edits, run `uv run pytest tests/unit/test_band_guess.py`, and commit those three files alone by explicit path. Record that sha as `<tools>` in `PROOF.md`. No host job before this commit.
- [x] Confirm slice 09's tools are on the branch and `research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json` exists. Write `gate_report.py` and the tests first, against synthetic run directories.
- [x] Submit the five host jobs in the table's order, one at a time, and log each exit.
- [x] Run `gate_report.py`. Commit the run files and `GATE.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** retry, resume or delete a run, try a second type for a family, or change any fixture, default, band setting, gradient cap or rule after a verdict (mission §6 Phase G, Tuning).
- **DO NOT** pass `--max-grad-calls`.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** start a panel run, derive a prior or a core, or write a shipped table in this slice.
- **DO NOT** explain, tune or work around a FAIL. Record it and stop at the hand-back.
- **DO NOT** write an absolute or home path into a committed file.
- **DO NOT** edit `src/`, `tools/` or slice 09's tools, except item 0's change to `band_guess.py` and `run_metal.py` (R8), committed before the first host job. After that commit both are frozen. `spin_check.py` is never edited.
- **DO NOT** change what `n_grad_calls` or `band_grad` count (the CI-NEB only).

## Proof contract

- [ ] Five host-job exits recorded (log paths in `PROOF.md`), none `75` at the end.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py; echo $?` prints five `GATE` lines, Ni's `SPIN` lines and the totals, and 0.
- [ ] `tests/unit/test_v070_runs.py::test_gate_record_regenerates` PASSED.
- [ ] `::test_gate_verdicts_follow_rule` PASSED.
- [ ] `::test_gate_run_records` PASSED (charge and multiplicity, snapshot, no gradient cap).
- [ ] `::test_no_home_path_in_runs` PASSED.
- [ ] `::test_gate_require_pass` PASSED.
- [ ] `git diff --exit-code <start> -- src/ tools/ research/cores/v0.7.0/tools/spin_check.py` exits 0.
- [ ] **(R8)** `git diff --exit-code <tools> -- research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py` exits 0, and `<tools>`'s commit time precedes the first gate job's log.
- [ ] **(R8)** `uv run pytest tests/unit/test_band_guess.py` PASSED with item 0's edits (a)–(e): `::test_band_outputs_deterministic`, `::test_band_stops_calculator_error`, `::test_run_metal_record_and_command`, `::test_failed_band_runs_no_route`.
- [ ] **(R8)** `tests/unit/test_v070_runs.py::test_gate_grad_totals` PASSED: every committed `band.json` has integer `relax_grad_calls`, and the `GATE totals` `grad_calls` equals the three-way sum recomputed from the committed files.
- [ ] The slice oracle exits 0.
- [ ] The hand-back quotes all five `GATE` lines verbatim, and says which stall-rule branch applies (all PASS, or stall point 1).

## Source material

- Mission §5.8, §5.10, §5.12 (gate table, PASS, spin rule, one attempt, record, stall point 1), §5.16 step 3 (the xtb path), §6.
- TJ Q1-A (row `qitem-20261207225731-3a0a5ae6`).
- Red team pass 2: F22; pass 1: F4, F10, F16.
- Lore: ADR-0064.
- Replan R8 (mission §2.4; lead's stage row `qitem-20261208073554-fa6a76b5`, from slice 09's audit row `qitem-20261208073453-9cffe78d`, Rulings point 2).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 2)
- replanned (R8, spec-only, before any GFN2 run): item 0 records the end-point relaxes' gradient calls (`band.json` `relax_grad_calls`, RUN/`verdict.json` `relax_grad`) with its named test edits; item 3 defines `grad_calls` as the three-way sum and GATE.md states it; item 5, the Implementation Plan, the Negative Space and the proof contract gain the matching lines; `hacf_touches` gains the two tools and `test_band_guess.py`.

## Dependencies

- OPR.0.7.0.9 (09-band-driver-tools): `run_metal.py`, `band_guess.py`, `spin_check.py` and the PASS rule.
