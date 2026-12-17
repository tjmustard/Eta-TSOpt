---
id: OPR.0.7.0.47
slice: 47-r32-method-preview
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Add to the router and route CLI an only_stage option and a hard search-only budget max_grad_equiv (Hessian = 6N; refused by BudgetExhaustedError, a CalculatorError subclass the router re-labels budget_exhausted, keeping the partial result; the check outside the budget), then run each of 1.5, 2:direct, guess, scan and 3 alone on slice 46's 25 Pd bands at 8000 with local-only outputs, and commit records.json and a deterministic PREVIEW.md naming each run's limit and every cap (TJ's C4, C7; R32 F6, F13, F16)."
depends_on: [OPR.0.7.0.46]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/router/universal.py, src/eta_tsopt/errors.py, src/eta_tsopt/cli.py, research/cores/v0.7.0/tools/method_preview.py, research/cores/v0.7.0/preview/records.json, research/cores/v0.7.0/PREVIEW.md, tests/unit/test_route_preview.py, tests/unit/test_method_preview.py, tests/unit/test_cli.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Each TS method alone on the 25 Pd cases, and the v0.7.0 preview report (TJ #10; W10)

## Intent

TJ, decision 10: run each method alone on the same 25 cases, and report which method works for which Pd reaction type. This is ADR-0071's head-to-head on Pd, run as a measurement: it does not change the router's order (ADR-0071 puts that in v1.0.0).

TJ's settled answers:
- **C4 (Q4 + TQ4 "A + A (Rec)"):**
  - five methods: `1.5` (shown n/a, no prior), `2:direct`, `guess`, `scan`, and `3`, labelled `3 (from x0)`;
  - a hard budget of 8000 gradient-equivalents (a Hessian counts 6N) for the **search only**;
  - the check always runs, costed in its own column.
- **C7 (Q7 A):** the preview's frames are local-only, and its report is committed.

The red team's F6 and F16, as R32 rules them:
- the budget refusal is its own exception class, kept apart from the generic handler, and the stage keeps its partial result;
- `PREVIEW.md` names the limit that stopped each run and lists every cap in its header.

Mission §2.4 R32 (C4, C7, F6, F13, F16), R33, R35; the draft §5.8, read through R32.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The router already counts every call** through `_CountingCalculator` (`router/universal.py:105-119`). It already keeps per-stage counts (`:364-370`) and a soft gradient budget (`max_grad_calls`, ADR-0045, `:376-397`). This slice adds a stage filter and a hard, search-only budget beside them.
- **Why the refusal is a `CalculatorError` subclass.** `Objective.evaluate` wraps any non-`CalculatorError` into `CalculatorRunError` (`opt/objective.py:126-131`). P-RFO, Lanczos, the minimiser and the CI-NEB end cleanly on a `CalculatorError` with their partial result (`opt/prfo.py:264`, `opt/lanczos.py:527`, `opt/minimize.py:359`). So a refusal of its own class, under `CalculatorError`, ends the stage with what it reached. The router then re-labels it from the proxy's flag. A plain exception would surface as `calculator_error` or `exception:…` and hide the budget (F6a).
- **The check stays outside the budget** by pausing the budget during `_check`. The check's own cost is already in slice 39's record (`n_grad_calls`, `n_hess_calls`).
- **Same start for every method:** each reads slice 46's band outputs for its case. Those are the files the cascade read.
- **(R46) Four methods at once share nothing they write.** Each child writes only under its own method directory, and xtb runs every call in its own temporary directory (`calculators/xtb_cli.py:163-175`). The priors snapshot and slice 46's bands are read-only. So running `guess`, `scan`, `3` and `1.5` as four processes in one host job changes their wall times, not their results.
- **Below 10:** the preview's result is measured here. The internal caps bind long before 8000 (F6c), which the report makes visible rather than hides.

## Mini-requirements

1. **Router options** (`src/eta_tsopt/router/universal.py`). The constructor gains two keywords, both off by default.
   - **`only_stage: str | None = None`:** one of `_STAGES`. The route runs exactly that stage, if `_next_stage`'s condition for it holds on this input.
     - If it does not, the route runs nothing and returns an unconverged result at `molecule`, with `tier_used`/`method_used` of the requested stage, a NaN energy, `stages == []` and one escalation `{"from": None, "to": None, "reason": "stage_not_eligible", "detail": {"stage": <m>}}`.
     - With `only_stage`, no later stage starts, whatever the outcome.
   - **`max_grad_equiv: int | None = None`:** an int ≥ 1 (validated as `max_grad_calls` is). It is a **hard** budget on the search.
     - The proxy keeps `search_equiv = n_grad + 6 × n_atoms × n_hess`, counted only while no check is running.
     - Before forwarding a call, if `search_equiv >= max_grad_equiv`, the proxy sets `exhausted = True` and raises `BudgetExhaustedError`, a new class in `eta_tsopt.errors` that subclasses `CalculatorError`. Every later search call is refused the same way.
     - The overshoot is at most one call: a Hessian at 7999 still runs. The record states the spent figure.
   - **`_run_stage`:**
     - catches `BudgetExhaustedError` **before** its generic `(TSOptError, ValueError)` handler;
     - after the runner returns, checks `proxy.exhausted`;
     - in either case sets `outcome.reason = "budget_exhausted"` and `outcome.detail = {"max_grad_equiv": …, "spent_equiv": …}`, keeps `outcome.ts` as the optimizer returned it (its partial result), and does not run `_check`.
     - `"budget_exhausted"` joins the router's documented reasons, beside ADR-0030's.
   - **The check:** the proxy's budget is paused for the whole of `_check`, so the check always runs in full (TQ4 A). Its cost is the check record's own `n_grad_calls` and `n_hess_calls` (slice 39).
   - **`diagnostics["budget"]`** keeps its meaning for `max_grad_calls`. A new `diagnostics["budget_equiv"]` is `{"max_grad_equiv", "spent_equiv", "exhausted"}` when the option is set, else absent.
   - **Unchanged:** `max_grad_calls` (ADR-0045), the stage order, `TSResult`, `Molecule`, every `optimize` signature, and every existing reason string. With both options unset, a route is identical to today's (a parity test).

2. **CLI** (`src/eta_tsopt/cli.py`): `route` gains `--only-stage {1,2:projected,1.5,2:direct,guess,scan,3}` and `--max-grad-equiv INT`, passed through. The exit rule is unchanged: a route that does not succeed exits 1, `stage_not_eligible` included. `tests/unit/test_cli.py`'s listing test passes unedited.

3. **The driver: `research/cores/v0.7.0/tools/method_preview.py` (new).**
   - **`--method <m> (--rxn <rxn> --sub … | --all)`** runs one method on a type's cases, or (`--all`) on the 25, type by type in panel order. `m` is one of `1.5`, `2:direct`, `guess`, `scan`, `3`. The method's directory name is `1.5`, `2direct`, `guess`, `scan` or `3`.
     - **Inputs:** slice 46's committed `research/cores/v0.7.0/runs2/<rxn>/<sub>/band/{r_relaxed,p_relaxed,guess}.xyz`. A case whose band failed (no `guess.xyz`) is recorded `n/a (no band)` and not run.
     - **The route command:** `run_metal.py`'s route command, with `--only-stage <m> --max-grad-equiv 8000 --traj`, the pre-v0.7.0 priors snapshot (`run_metal.PRE_V070_SNAPSHOT`, the same file the cascade used) and `--no-cores`.
       - **(R44)** Build it with `run_metal._commands(..., traj=True)` and add `--only-stage <m> --max-grad-equiv 8000`, so `--traj` appears once. `_commands`'s default (`traj=False`) is attempt 2's recorded command, which `measure_r28.py` replays (slice 46 item 2a).
       - **Why the snapshot:** seeding `1.5` from the Pd priors slice 46 derived from these same runs would be circular. With the snapshot, every Pd case is `seed:no_prior`.
     - **The output root, local-only (F13):** `$HOME/.hacf/ts-hacf/runs/v0.7.0/preview/<method>/<rxn>/<sub>/`, holding `run.json`, `route/` and `verdict.json`. No part of the root is inside the repository.
     - **`run.json`** records the recorded command (written `<preview>/…`, never a home path), `OMP_NUM_THREADS`, `os.getloadavg()[0]` at the job's start, `eta_tsopt_version` and `xtb_version`.
     - **The verdict:** `run_metal.judge` with `band_failure=None`, so `soft_mode_along_active` included (slice 46).
     - **One attempt per case:** an existing `run.json` is refused, exit 2, as `run_metal.py` does.
   - **`--collect`** reads the local root and writes `research/cores/v0.7.0/preview/records.json`, the committed summary.
     - Per case: `method`, `rxn`, `sub`, `verdict` (`PASS`, `FAIL` or `n/a`), `reason`, `test_failed`, `limit`, the search's `grad`, `hess` and `geq`, the check's `check_grad`, `check_hess` and `check_geq`, `wall_s`, and **(R46)** `host_job`.
     - **(R46) `host_job`** is the name of the host job that ran the case's method, from a new constant in `method_preview.py`, in run order:
       ```python
       HOST_JOBS: Final = (
           ("ts-v070-preview-2direct", ("2:direct",)),
           ("ts-v070-preview-rest", ("guess", "scan", "3", "1.5")),
       )
       ```
       The host exports no job name to its child, and job 1's `run.json` files were written before this rule, so the grouping is declared here and checked against the host's log in the proof (item 4). `run.json` and `verdict.json` do not change.
     - Sorted by method order, then type, then substituent; `sort_keys=True, indent=1`, ending in `\n`.
     - **`limit`**, the first that applies:
       - `budget` (`budget_exhausted`);
       - `converged`;
       - else the stopping stage's own cap or stop, read from its record: `probe:<reason>` with the relaxation's `relax_stop_reason`; `prfo:<stop_reason>`; `scan:<stop_reason>` with its `relax_stop_reason`; `lanczos:<stop_reason>`;
       - `seed:no_prior` for `1.5`.
   - **`--report`** writes `research/cores/v0.7.0/PREVIEW.md` from `records.json` alone:
     - **The header:**
       - the budget (8000, search only, Hessian = 6N; the check outside it);
       - every internal cap with its value, read from the code at report time, not typed: the prober's `max_relax_steps`, P-RFO's `max_steps` and `ROUTE_PRFO_MAX_HESSIAN_REFRESHES`, Lanczos's `max_steps`, the scanner's `max_points` and `max_total_disp`;
       - **(R46, the advisor's condition 2; the audit checks it)** this sentence, exactly, replacing the earlier wall-time sentence:

         "Job 1 (`ts-v070-preview-2direct`) ran `2:direct` alone; job 2 (`ts-v070-preview-rest`) ran `guess`, `scan`, `3 (from x0)` and `1.5` together, as four processes at once. Wall times are not comparable across those two jobs, and within job 2 only between runs of the same method; gradients and Hessians are the primary cost."

         `--report` writes it as a constant only after checking `records.json`: the set of `(method, host_job)` pairs in the records must equal `HOST_JOBS`'s pairs, every record must have a `host_job`, and every method with a record must be in `HOST_JOBS`. Otherwise `--report` writes nothing and exits 2. So the sentence is written from the records, deterministically, and cannot sit over records it does not describe.
     - **One `METHOD` line per method and type:** `METHOD <label> rxn=<rxn> passed=<k>/<n> grad=<Σ> hess=<Σ> geq=<Σ> check_geq=<Σ> wall_s=<Σ> median_wall_s=<…>`. The label is `3 (from x0)` for `3`. For `1.5` with every case `seed:no_prior`, `passed=n/a (no prior)` (F16).
     - **One `PRUN` line per case:** `PRUN <label> <rxn>/<sub> verdict=<…> test_failed=<…> limit=<…> geq=<…> check_geq=<…> wall_s=<…>`.
     - **A method × type success table.**
     - It is deterministic and holds no home path.

4. **The runs (R46): two host jobs, one after the other.** Each method runs the five types in panel order. The host admits no second TS heavy job beside another holder until 2026-12-18T00:49:59Z (`hacf-host.py` rule R364), so the four remaining methods run as four processes inside one job, not as four jobs.
   - **Job 1, `ts-v070-preview-2direct` (`2:direct`), runs as it was started (15:50:41Z, 2026-12-16) and runs to the end.** It was declared `--ram-mb 1024`, not the 2048 this item first gave: the lead's brief sized it honestly (GFN2 reruns peak about 345 MB; about 290 MB RSS observed). It is not resubmitted or changed.
     ```sh
     python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-preview-2direct --ram-mb 1024 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/method_preview.py --method 2:direct --all
     ```
   - **Job 2, `ts-v070-preview-rest`, starts only after job 1 has exited.** It runs `guess`, `scan`, `3` and `1.5` concurrently, as four child processes of `method_preview.py --method <m> --all`, each with `OMP_NUM_THREADS=1` and the same `ETA_TSOPT_XTB`. It declares `--ram-mb 4096` (the advisor's condition 1: the memory of `scan` and `3` is unknown, and an overrun renews the R364 lock past 2026-12-18; tighten it in a later job, not this one).
     ```sh
     python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-preview-rest --ram-mb 4096 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb sh -c 'mkdir -p "$1" || exit 1; rc=0; pids=""; for m in guess scan 3 1.5; do uv run --frozen python -I research/cores/v0.7.0/tools/method_preview.py --method "$m" --all >"$1/rest-$m.log" 2>&1 & pids="$pids $m:$!"; done; for p in $pids; do if wait "${p#*:}"; then e=0; else e=$?; fi; echo "CHILD ${p%%:*} exit=$e"; [ "$e" -eq 0 ] || rc=1; done; exit $rc' sh "$HOME/.hacf/ts-hacf/runs/v0.7.0/preview"
     ```
     - Each child's output goes to `<preview>/rest-<m>.log`, local-only. Each child's exit is printed as `CHILD <m> exit=<e>` once all four are reaped, and the job exits nonzero if any child did.
     - The output directories are already per method, so the children write no shared file.
   - **One attempt per case.** A host `exit: 75` means the job did not start: submit it again. A child that fails is not re-run: its cases that hold `run.json` are spent (the one-attempt rule refuses them, exit 2), and the failure goes to the lead.
   - **The grant is unchanged:** TJ's "~5 methods x 25 runs" (decisions row), the same five methods, the same 25 cases, the same 8000 budget.
   - Then run `--collect` and `--report`, as before.
   - **The proof checks `HOST_JOBS` against the host:** the host's log shows job 1 under `ts-v070-preview-2direct` and job 2 under `ts-v070-preview-rest`, and job 2's start is after job 1's exit. Quote both lines.

5. **Tests:**
   - **`tests/unit/test_route_preview.py` (new),** on the router tests' surrogate:
     - `only_stage` runs one stage;
     - an ineligible stage gives `stage_not_eligible`;
     - a budget that runs out mid-P-RFO gives `budget_exhausted` with the partial `ts` kept, not `calculator_error` or `exception:` (F6a);
     - a check that would cross the budget still runs in full (TQ4 A);
     - Hessians count 6N;
     - both options unset give a route equal to today's (parity);
     - `BudgetExhaustedError` is a `CalculatorError`.
   - **`tests/unit/test_cli.py`:** the two flags pass through, and the listing test is unedited.
   - **`tests/unit/test_method_preview.py` (new):**
     - the `limit` rule on synthetic records;
     - `records.json` sorted and plain;
     - `PREVIEW.md` regenerates byte for byte from the committed `records.json`;
     - the `n/a (no prior)` and `3 (from x0)` labels;
     - no home path in either file;
     - **(R46)** every record carries the `host_job` `HOST_JOBS` gives its method; the header holds item 3's job sentence byte for byte; `--report` writes nothing and exits 2 on a record with no `host_job`, or a `host_job` other than its method's, or a method not in `HOST_JOBS`.
   - **(R46) Kept:** every existing test, the one-attempt rule, `run.json` and `verdict.json`. A test that asserted the earlier wall-time sentence asserts the new one.

6. **Committed, by explicit path:**
   - `universal.py`, `errors.py` and `cli.py`;
   - `method_preview.py`, `records.json` and `PREVIEW.md`;
   - the tests.

   The local root is never committed. Tools and tests go first, tagged `(OPR.0.7.0.47)`, then the records.

7. **Hand-back:** quote every `METHOD` line, the success table, the header's caps, and the count of runs per `limit`.

## 3. Implementation Plan (Task List)

- [x] Router options and `BudgetExhaustedError`; the preview tests, then the router, CLI and wiring tests unedited.
- [x] CLI flags. `method_preview.py` with `--collect` and `--report` against synthetic records.
- [x] Commit the code, tagged; run the oracle.
- [x] (R46) `host_job` and `HOST_JOBS` in `--collect`, the job sentence and its check in `--report`, with item 5's tests; commit tagged; oracle.
- [x] Job 1 (`2:direct`) to its exit; then job 2 (`guess`, `scan`, `3`, `1.5` at once); `--collect`, `--report`; commit the records.

## 4. The Negative Space (Constraints)

- **DO NOT** change the router's stage order, or reorder anything from the preview's result (ADR-0071: v1.0.0).
- **DO NOT** count the check against the budget, or skip the check on a method that converged.
- **DO NOT** let a budget refusal surface as `calculator_error` or `exception:…`.
- **DO NOT** seed `1.5` or Tier 1 from the Pd priors or cores slice 46 derived (circular). Use the pre-v0.7.0 snapshot and `--no-cores`.
- **DO NOT** write the preview's runs or frames inside the repository (F13). Commit only `records.json` and `PREVIEW.md`.
- **DO NOT** run GFN2 outside the host queue, retry a case after its verdict, or change the budget after seeing a result.
- **DO NOT** start job 2 before job 1 has exited, submit any TS heavy job beside either, or declare job 2 below 4096 MB (R46).
- **DO NOT** compare wall times between job 1 and job 2, or between methods inside job 2 (R46).
- **DO NOT** change `TSResult`, `Molecule`, any `optimize` signature or `max_grad_calls`'s meaning.
- **DO NOT** write an absolute or home path into a committed file. **DO NOT** stage another seat's file.

## Proof contract

- [ ] `tests/unit/test_route_preview.py` and `tests/unit/test_method_preview.py`: every test in item 5 PASSED, with the F6a and parity tests quoted by id.
- [ ] `tests/unit/test_cli.py`, `test_router.py`, `test_router_wiring.py`, `test_tier3_start.py` and `test_check_records.py` PASSED. The last four are unedited.
- [ ] Both host jobs' exits recorded, with job 2's four `CHILD <m> exit=<e>` lines, and the host-log lines that place job 2's start after job 1's exit (R46).
- [ ] `PREVIEW.md`'s header quoted with item 3's job sentence (R46; the audit checks it).
- [ ] `records.json` and `PREVIEW.md` committed. Their sha256 is quoted, and `PREVIEW.md` regenerates byte for byte.
- [ ] `git ls-files | grep -c 'hacf/ts-hacf/runs'` prints 0, and the local root's size is quoted.
- [ ] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (C4, C7, F6, F13, F16), R33, R35.
- `spec/active/Draft_PRD.md` §5.8 and `spec/active/RedTeam_Report.md` §5.8 (F6, F16), §5.10 (F14), as R32 rules them.
- `src/eta_tsopt/router/universal.py`, `opt/objective.py`, `errors.py`, `cli.py`; `research/cores/v0.7.0/tools/run_metal.py`.
- Slices 39 (the check record's cost), 40 (`--traj`), 42 (Tier 3 from `x0` when alone), 46 (the bands and `judge`).
- Lore: ADR-0030, ADR-0045, ADR-0071.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 2, R35)
- R44 (2026-12-16): slice 46 item 2a gives `run_metal._commands` a keyword `traj=False`, so this slice builds its route command with `traj=True`. Clause changed: item 3's route-command bullet (one sub-bullet). No held-out dependency: this slice reads `runs2/` bands and `run_metal.judge` only, and TJ's B (AC2[Pd] report-only) changes neither. `depends_on` and `hacf_touches` are unchanged.
- R46 (2026-12-16): item 4 replanned. Job 1 (`2:direct`, declared 1024 MB) runs as started; then one job runs `guess`, `scan`, `3` and `1.5` as four concurrent processes at 4096 MB, because R364 admits no second TS heavy job until 2026-12-18. Clauses changed: the Confidence Mandate (one bullet), item 3 (`--collect`'s `host_job`, `HOST_JOBS`, the header's job sentence and its check), item 4, item 5 (`test_method_preview.py`), the task list, the negative space, the proof contract and Status. `depends_on` and `hacf_touches` are unchanged. Scope is unchanged.

## Dependencies

- OPR.0.7.0.46 (46-r32-panel-rerun): the bands every method starts from, and `judge` with the R23 rule.
