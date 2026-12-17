---
id: OPR.0.7.0.36
slice: 36-r31-pd-relax-diagnosis
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Find why the frozen-primitive constrained relaxation fails in Pd's 2:direct probe and A2 scan (relaxation_failed in every Pd run) from the stored record and small GFN2 host jobs on pd_oa_arcl/Me, pd_oa_arbr/H and pd_oa_ari/H (replays anchored to the record, then named variants of step cap, threshold, start Hessian and constraint), and write research/cores/v0.7.0/DIAGNOSIS3.md naming the limit hit, the coordinates holding the gradient, the cause and one proposed fix with its test, with no src change and slice 12's uncommitted tree untouched."
depends_on: [OPR.0.7.0.35, OPR.0.7.0.33]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/DIAGNOSIS3.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Why the constrained relaxation fails on Pd (2:direct and the scan), measured on three runs

## Intent

The Pd panel (slice 12, halted uncommitted at `30dbd2b`) shows one failure across the whole family:
- **2:direct** stopped `probe:probe_not_converged (relaxation_failed)` in **every** Pd panel run;
- the **scan** stopped `scan:relaxation_failed` in 17 of the 24 routed runs, Cl as well as Br and I.

Both stages use the same tool, `GeodesicMinimizer` with the active primitives frozen:
- the prober in relaxed mode (`probe/subspace_2n.py:_relax`, `fmax=FMAX_PROBE`, `max_relax_steps=200`);
- the A2 scanner (`scan/bisection.py:_make_point`, `fmax=FMAX_SCAN`, `max_relax_steps=200`).

TJ, verbatim: **"Diagnose + fix in v0.7.0 (Rec)"** (decision 1, advisor row `qitem-20261214024044-91302b3ae6a847c4`; mission §2.4 R31).

This slice is the diagnosis only. It writes `research/cores/v0.7.0/DIAGNOSIS3.md`, which names, from the stored record and from small GFN2 host jobs on three Pd runs:
- which limit the failing relaxations hit;
- which coordinates hold the residual gradient;
- what changes the outcome;
- the cause, and one proposed fix with the test that would prove it.

**No `src/` change.** The fix is a later slice, designed together with TJ's decisions 2–10.

Slices 19 (`DIAGNOSIS.md`) and 34 (`DIAGNOSIS2.md`) are the precedent for form. This report reuses their claim rule and cites them; it does not re-derive what they established.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The limit is already in the record** (read by resolve on the run directories on disk, 2026-12-14):
  - In 20 of 24 Pd panel runs, 2:direct spent exactly **201** gradient calls (`diagnostics.per_stage["2:direct"]`). That is one evaluation at `x0` plus the 200 steps of the prober's pre-relaxation, which stops the probe at `x0` (`subspace_2n.py:569-573`). The other four (`pd_oa_arcl/H` 644, `pd_oa_ari/H` 558, `pd_oa_ari/OMe` 354, `pd_re_arn/Me` 372) passed `x0` and failed in a displaced task.
  - Every scan `relaxation_failed` carries `relax_stop_reason: max_steps` (slice 35's key), with `fmax` 7.35e-5 Eh/Å and `max_relax_steps` 200 in its recorded settings.
- **What the record cannot show:**
  - which coordinates hold the gradient when the cap is hit;
  - whether the gradient was still falling (a budget problem) or had stalled (a structural one);
  - whether the frozen constraint is what stalls it.

  No per-step history is stored. Small replays answer these three questions, and the variants are settings the constructors already take (`fmax`, `max_steps`, `initial_hessian`, `frozen_primitive_indices`), so no code is written to run them.
- **The molecules are small** (21–24 atoms: Pd(PH3)2 + ArX). Gradient cost on the panel was ~0.4 s per call (`pd_oa_arcl/H`: 2036 route gradients in 812 s, `PANEL.md`), so each job's budget (item 5) is well under an hour.
- **Below 10:** the replays must reproduce the recorded counts (item 4). If a replay does not reproduce, the variants on that run are reported as unanchored and labelled so.

## Mini-requirements

1. **The three runs, and the record-only contrast.**

   | run | halide | 2:direct (record) | scan (record) |
   |---|---|---|---|
   | `pd_oa_arcl/Me` | Cl | 201 grad, fails at `x0` | `relaxation_failed`, `relax_stop_reason` `max_steps`, 7 records, bracket [0.4, 0.6] |
   | `pd_oa_arbr/H` | Br | 201 grad, fails at `x0` | `relaxation_failed`, `max_steps`, 9 records, bracket [0.4, 0.475] |
   | `pd_oa_ari/H` | I | 558 grad, fails in a displaced task | `relaxation_failed`, `max_steps`, 5 records, bracket [0.2, 0.4] |

   - **Contrast:** `pd_oa_arcl/H` (committed at `30dbd2b`, slice 33's gate run) is read from the record only, with no job. Its scan converged and 2:direct failed in a task (644).
   - **Inputs are pinned before any job.** The three run directories are slice 12's uncommitted output on disk. Before the first job, copy each run's `run.json`, `band/{guess,r_relaxed,p_relaxed}.xyz` and `route/result.json` to `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis3/inputs/<rxn>/<sub>/`, and record each file's sha256 in `PROOF.md`. Every job reads only those copies. If a run directory is missing or a copy's sha256 later differs, stop and hand back. This slice never reads, edits, stages or depends on any other uncommitted file of slice 12.

2. **Inputs, and only these:**
   - item 1's copies;
   - the Pd run directories on disk, read-only, for item 3's table;
   - the committed records of slices 33–35 (`GATE2*.md`, `DIAGNOSIS*.md`, `measure-r28/`);
   - TS's own code (`src/`, `research/cores/v0.7.0/tools/`, `tests/`);
   - the mission's and slices' specs and proofs;
   - the slice-12 panel logs in `$HOME/.hacf/ts-hacf/runs/v0.7.0/` (`panel-*-20261213T*.log`);
   - xtb's documentation only.

   **Not allowed:** xtb's, Sella's or ASE's source; anything the clean room forbids (TS rule 1), and any listing or search of `~` or `~/Documents`; `spec/archive/`, `tests/candidate_outputs/`; any third-party code before its licence is read and found safe (TS rule 9).

3. **The record table** (no calculator). Write one row per Pd panel run (24) plus the Pd held-out:
   - 2:direct gradient calls, and whether the probe failed at `x0` (= 1 + `max_relax_steps`) or in a task;
   - the scan's `stop_reason`, `relax_stop_reason` and `n_records`;
   - for each route active, its length in `band/r_relaxed.xyz`, `band/guess.xyz` and `band/p_relaxed.xyz`, with its action.

   Then add one line each for the committed gate-2 Ni, Pt and Rh routes (2:direct count and scan stop) and for slice 35's `measure-r28` scan records, to say whether the same signature appears outside Pd.

4. **Replays, to anchor the variants.** One GFN2 host job per run (item 5). Each job first replays the two stages exactly as the router ran them, through the package's public constructors with the router's arguments and package defaults:
   - **2:direct:** `Subspace2NProber(mode="relaxed").run(objective, x0=guess, actives, product_active_values=<actives' values in p_relaxed>, prfo_kwargs={})`;
   - **scan:** `BracketedBisectionScanner().scan(objective, r_relaxed, actives, direction_unit)`.

   The inputs come from the copies:
   - `actives` are bond primitives from `result.json`'s `diagnostics.scan.actives` atoms, in that order;
   - `direction_unit` is the recorded one;
   - the calculator is xtb GFN2, charge 0, multiplicity 1, built as the route CLI builds it for `--calc xtb`.

   **Fidelity:** the replay must reproduce the record:
   - the 2:direct gradient-call count and the probe outcome;
   - the scan's `stop_reason`, `relax_stop_reason`, `n_records` and `bracket`.

   If it does not, the report says so on that run's line, and its variants are labelled `unanchored`.

   **Capture:** for this, and only in the job's process, `GeodesicMinimizer.minimize` in `eta_tsopt.probe.subspace_2n` and `eta_tsopt.scan.bisection` is wrapped by a scratch recorder. The recorder writes, per call:
   - the start geometry, frozen indices and targets, and settings;
   - every evaluation (geometry, energy, Cartesian gradient);
   - the result's `diagnostics`.

   The **failing relaxation** of a stage is its first call that did not converge. Nothing in `src/` changes.

5. **Variants on each failing relaxation** (six in all: probe and scan × three runs), each from the captured start, frozen indices and targets. Every limit is named here (TJ, R11), with each value marked as the package default or set for this run:
   - **V0, as shipped (replayed in item 4):**

     | limit | probe | scan |
     |---|---|---|
     | `fmax` (Eh/Å, default) | `FMAX_PROBE` = 7.35e-6 | `FMAX_SCAN` = 7.35e-5 |
     | `max_steps` | 200 (default) | 200 (default) |
     | initial trust radius (Å, default) | 0.15 | 0.15 |
     | minimum trust radius (Å, default) | 1e-10 | 1e-10 |
     | `initial_hessian` (default) | `identity` | `identity` |
     | Hessian | BFGS updates, no refresh | BFGS updates, no refresh |
     | frozen | the active primitives, rows 0…N−1 | the active primitives, rows 0…N−1 |

   - **V1:** `max_steps` 1000 (set), the rest V0. *Step cap:* converges here and not in V0.
   - **V2:** `fmax` ×10 of V0 (set: probe 7.35e-5, scan 7.35e-4 Eh/Å = `FMAX_PHYSICAL`), the rest V0. *Threshold.*
   - **V3:** probe only, `fmax` = `FMAX_PHYSICAL` 7.35e-4 (set), the rest V0.
   - **V4:** `initial_hessian="exact"` (set; one GFN2 Hessian), the rest V0. *Start curvature.*
   - **V5:** no frozen primitives (`GeodesicInternals(symbols)`, `frozen_primitive_indices=()`; set), `max_steps` 1000 (set), the rest V0. *Constraint:* V5 converges where V1 does not.
   - **V6 (optional, at most one per relaxation):** a scratch-only prototype of a code-level cause, if V0–V5 point at one. It is a subclass in the job script, never in `src/`, `max_steps` ≤ 1000, named and labelled `prototype` in the report.
   - **Per relaxation, record:**
     - converged or the stop reason;
     - steps and gradient calls;
     - final `gmax`;
     - final energy minus V0's;
     - `n_rejected` and the final trust radius;
     - `backtransform_fallbacks`;
     - the largest `frozen_max_deviation`.
   - **Budget:** each job at most **8000 gradient calls and 7 Hessians**, counted from the objectives. A job that would pass that stops and records where.
   - **Host jobs:** one per run, in the order of item 1's table:
     ```sh
     python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-diag3-<rxn>-<sub> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I $HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis3/diag3.py --run <rxn>/<sub>
     ```
     One attempt per job; `exit: 75` means submit again. Logs and outputs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis3/`. The job script is resumable per variant: a variant whose output file exists is not rerun.

6. **The trace, per failing relaxation (V0).** From the recorded evaluations, at each accepted step:
   - `gmax` (the same projection as `GeodesicMinimizer`: `reduced_basis`, `frozen_projector`, `minimize.py:103`, `:118`);
   - energy;
   - trust radius.

   The report gives:
   - the first, minimum and last `gmax`, and the step of the minimum;
   - the ratio of `gmax` at step 200 to step 100 (*still falling* below 0.5, *stalled* from 0.5 to 2, *rising* above 2);
   - at the last accepted point, the atom holding `gmax` (index and element);
   - the five `GeodesicInternals` primitives with the largest free projected internal gradient (`basis.u_r @ free @ g_free`, per primitive), each with its type, atoms and value, and whether it involves a frozen atom, a PH3 hydrogen or a substituent atom.

   That last list is what "which coordinate" means here.

7. **`research/cores/v0.7.0/DIAGNOSIS3.md`,** with exactly these `##` headings in this order:
   1. `## Summary for TJ`: at most 10 lines, in plain words. It gives:
      - the limit hit;
      - the coordinates;
      - the cause;
      - the proposed fix and its test;
      - the other facts of item 7.6.

      Each line points to its section.
   2. `## The record`: item 3's table and lines.
   3. `## Replays`: per run, the fidelity line (replay vs record, each figure).
   4. `## Trace`: item 6, one block per failing relaxation.
   5. `## Variants`: one table, a row per relaxation × variant, item 5's fields.
   6. `## Cause`: one line per stage (probe, scan), the variants that change the outcome on all three runs, labelled with confidence. If the stages differ, or the runs differ by halide, say so with the rows that show it.
   7. `## Proposed fix`: one change, with:
      - the file, function and setting or code, its value now and proposed, and the evidence row;
      - **the test**, which fails at `30dbd2b` and passes with the fix: a unit test on a calculator the suite already uses (named), plus the GFN2 acceptance for the fix slice. That acceptance is: the six failing relaxations converge in a replay under the fix, and on the three runs 2:direct passes `x0` and its tasks and the scan does not stop `relaxation_failed`;
      - what result would refute it;
      - its interaction, if any, with TJ's decisions 5 (initial scan step by mass), 6 (tier 3 from the best point) and 7 (adaptive band images), named only.

      If no single change converges all six, say so, propose the smallest set, and say what is still unexplained.
   8. `## Also seen`: facts only, no proposals. Each fact gets one line with its evidence:
      - the guess's active lengths against the two ends (item 3; e.g. C–X at the guess is product-like: Cl 3.05 vs 2.95, Br 3.16 vs 3.05, I 3.35 vs 3.20 Å, resolve's reading);
      - the second OA active being `C(ortho)–Pd breaking` rather than the slice-12 golden `C–Pd forming` and `X–Pd forming`;
      - `pd_re_arn`'s N–P active (2.14 → 3.50 Å; TJ's decision 8).
   9. `## Reproduce`: every scratch command whose output the report quotes, numbered `R<n>`, each script's name and sha256, the host job ids and exits, and the licence log's one-line summary.

8. **The claim rule** is slice 19's item 3 and slice 34's: every factual claim ends with `[confidence: high|medium|low; source: …]`.
   - A committed source is cited by path and sha.
   - An uncommitted input is cited by its item-1 copy and sha256 prefix (12 hex).
   - A scratch output is cited by `R<n>`.

   There is no absolute or home path anywhere in the file. The file is at most **180 lines** (`wc -l`).

9. **Scratch, not committed.** The job script, the recorder and the readers live in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis3/`. `PROOF.md` gives each script's sha256. They import the package; they never edit it.

10. **Nothing else changes.** The slice adds only:
    - `research/cores/v0.7.0/DIAGNOSIS3.md`;
    - this slice's `PROGRESS.md`, `PROOF.md` and `proof/` files;
    - the mission's generated `PROGRESS.md` row;
    - the ledger, through the audit's scripts only.

    No `src/` file, tool, test, fixture, run directory, shipped table, gate record or setting changes. There is no panel run and no gate attempt.

11. **Committing beside slice 12's halted tree.** The live working tree holds slice 12's uncommitted work (backup `$HOME/.hacf/ts-hacf/backups/slice12-halt-20261214/`), and it must survive.
    - Commit this slice's files through a temporary index (`GIT_INDEX_FILE`, `read-tree HEAD`, add only this slice's paths, `commit-tree`, `update-ref`). Then bring the real index up to date for those paths only.
    - Never stash, checkout, reset, `git add -A` or `git commit -a`.
    - The mission `PROGRESS.md` carries slice 12's uncommitted edits: commit HEAD's version plus this slice's row only, and put the same row into the live file.

12. **Hand-back.** Hand back to the lead with:
    - the commit sha;
    - `## Summary for TJ` verbatim;
    - the `## Proposed fix` section.

    The lead takes it into the fix slice with TJ's decisions 2–10.

## 3. Implementation Plan (Task List)

- [x] Copy and hash item 1's inputs. Write item 3's record table with a no-calculator reader.
- [x] Write the job script: replay, recorder, variants and budget guard. Dry-run it on a cheap calculator the suite already uses to check its outputs and resumability; this is not a host job.
- [x] Submit the three host jobs, one at a time; check each replay's fidelity before reading its variants.
- [x] Write the trace and variant readers. Fill `## Trace`, `## Variants`, `## Cause`, `## Proposed fix` and `## Also seen`, then the summary.
- [x] Run the proof contract's checks, then the oracle once in a clean clone of the commit (host job). Commit by item 11.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, any tool or test, any fixture, run directory, shipped table or gate record, or `docs/ROADMAP.md`, `lore/` or `CHANGELOG.md`.
- **DO NOT** read, stage, edit or depend on slice 12's uncommitted files beyond item 1's read-only copies, and **DO NOT** stash, checkout or reset.
- **DO NOT** run a panel, gate, band or route stage beyond item 4's two replays, or anything outside the host queue.
- **DO NOT** exceed item 5's budget, retry a finished job, or change a variant's settings after seeing its result.
- **DO NOT** propose lowering a count, changing a PASS rule or skipping a stage as the fix.
- **DO NOT** write an absolute or home path into a committed file, or commit a scratch script or its output.
- **DO NOT** read anything item 2 forbids.

## Proof contract

- [x] `PROOF.md` lists item 1's copied inputs with sha256, and the licence log (expected: no third-party code read).
- [x] Three host-job exits recorded, each with its gradient and Hessian totals within item 5's budget.
- [x] Each run's fidelity line: every figure in item 4 matches the record, or the mismatch is named and that run's variants are labelled `unanchored`.
- [x] `grep -n '^## ' research/cores/v0.7.0/DIAGNOSIS3.md` shows item 7's nine headings in order, and `wc -l` prints at most 180.
- [x] `## The record` has 25 Pd rows, plus the Ni, Pt, Rh and measure-r28 lines.
- [x] `## Variants` has 6 relaxations × V0–V5 rows (V3 for the probe only, so 33 rows), plus any V6.
- [x] Every factual claim carries a `[confidence: …; source: …]` tag. **The auditor re-runs one `R<n>` reader on the scratch outputs**, re-checks every `high` claim's source, and samples a third of the rest.
- [x] `## Proposed fix` names its test and the GFN2 acceptance, and what refutes it.
- [x] `git diff --name-only 30dbd2b..HEAD` lists only item 10's paths and this slice's spec files. `git status --porcelain` shows slice 12's files exactly as before (compared with a listing taken at Start).
- [x] The slice oracle exits 0 in a clean clone of the slice's commit (`git clone` of the repository, `uv sync --frozen`, the four oracle commands), run as one host job.

## Source material

- TJ's decisions (advisor row `qitem-20261214024044-91302b3ae6a847c4`, decision 1) and the advisor's findings (`qitem-20261214022545-898035422b1ae9a2`).
- `src/eta_tsopt/opt/minimize.py` (`GeodesicMinimizer`, `FMAX_PHYSICAL`, `reduced_basis`, `frozen_projector`), `src/eta_tsopt/probe/subspace_2n.py` (`FMAX_PROBE`, `_relax`, `Subspace2NProber.run`), `src/eta_tsopt/scan/bisection.py` (`FMAX_SCAN`, `_make_point`), and `src/eta_tsopt/router/universal.py` (`_probe`, `_scan`).
- `DIAGNOSIS.md` and `DIAGNOSIS2.md` (form and claim rule), `measure-r28/` (`relax_stop_reason`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R31)

## Dependencies

- OPR.0.7.0.35 (35-phase-g2-measure): the scan's `relax_stop_reason` record, which item 3 reads.
- OPR.0.7.0.33 (33-phase-g-gate-2): the committed `pd_oa_arcl/H` contrast run and the gate-2 Ni, Pt and Rh records.
- Not OPR.0.7.0.12: this slice reads slice 12's run directories as pinned copies only (item 1), and slice 12 stays blocked.
