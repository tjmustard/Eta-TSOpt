# PROOF - OPR.0.7.0.31 R22 check: UMA relax and frequency check of the β-agostic Ru CH3 insertion product at charge +1 (no gate attempt)

> Execute's evidence, by Proof-contract item. Start `9801e3a`. `<tools>` is `f92fc5b` and the run commit is `a20e36b`. The audit-ready commit adds the reading, this file, the progress files and the ledger. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **`<tools>` before the host job.** `f92fc5b` holds `research/cores/v0.7.0/tools/measure_r22.py` and `tests/unit/test_measure_r22.py`, and nothing else. The host job's log, `~/.hacf/ts-hacf/runs/v0.7.0/r22-ru-ch3-uma-20261210T231206Z.log`, was opened after that commit.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`:
  - at `<tools>` (run directly, not through the host queue): **318 passed**, exit 0;
  - at the end (`-v`, a host job): **318 passed**, `targeted exit: 0`.
  - Every item 7 test is there. Slices 08, 21, 22, 24, 29 and 30's tests pass unchanged.
- **Venv refresh.** `uv pip install --python "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" --reinstall --no-deps .`, run from the `<tools>` checkout, gave `venv refresh exit: 0`. It reinstalled `eta-tsopt==0.6.0` and nothing else. `git status` was unchanged afterwards. Before it, the venv held fairchem-core 2.26.0 and torch 2.13.0.
- **The host job: one attempt, not 75 or 4.** `ts-v070-r22-ru-ch3-uma` (`--gpu --ram-mb 8192 --wait-s 21600`, the slice's command verbatim) waited on the host lock, which an eta-rxncat audit job held, then ran. It ended `exit: 0`. Log: `~/.hacf/ts-hacf/runs/v0.7.0/r22-ru-ch3-uma-20261210T231206Z.log`.
- **The `MEASURE` line, verbatim:** `MEASURE me-uma ru_ins_ch3 exit=0 stop=converged outcome=PASS grad=83 hess=1 fd_grad=294 wall_s=169.253`
- **Report.** `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r22.py --report; echo $?` prints the line and `0`. Rerunning it after the reading was written kept the reading, and the block was unchanged.
- **Run record.** `run.json` has `status: finished`, `electronic_state` charge 1 and multiplicity 1, `calculator` with device `cuda`, `expected_product`, `relax`, `freq`, `checks` and `verdict`. `test_committed_run` checks this.
- **Untouched.** The Proof contract's long `git diff --exit-code 9801e3a -- src/ tools/ tests/data/ … missions/release-0.7.0/closed` gives `untouched exit: 0`. `test_frozen_tools_unchanged` (18 ids) and `test_frozen_r21_unchanged` pass.
- **Name-only, push guard, homescan, bytecode:** 
  - **Push guard over `9801e3a..HEAD`** (`git rev-list --objects HEAD ^9801e3a`; the snapshot-blob line also excludes `^origin/main`): `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`, none with output. They were run before the audit-ready commit and again after it, and the hand-back carries the second run.
  - **Homescan** over the slice's paths: `homescan exit: 1`, no line. It was run on the work tree before the commit and with `git grep … HEAD` after it.
  - **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r22 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
  - **Name-only** `9801e3a..HEAD` was checked after the commit and is in the hand-back.
- **Oracle** (`PYTHONDONTWRITEBYTECODE=1`):
  - at `<tools>` (run directly): pytest **1809 passed, 2 skipped, exit 0**; `ruff check` 0; `ruff format --check` 0; `mypy` 0;
  - at the end (a host job, `-p no:cacheprovider`): pytest **1809 passed, 2 skipped**, `pytest exit: 0`; `ruff check` 0; `ruff format --check` 0 (626 files); `mypy` 0 (54 files). The host job is `ts-v070-r22-oracle`, with `exit: 0`; its log is `~/.hacf/ts-hacf/runs/v0.7.0/r22-oracle-20261210T234540Z.log` (`.targeted` and `.full` beside it).
- **Ledger.** `spec/compiled/architecture.yml` is tracked and staged with this commit.
  - `ensure-node --from-spec` exited 0 and printed `skipped glob touch research/cores/v0.7.0/measure-r22/**`. `library`'s `files` went from 95 to 97: `measure_r22.py` and `tests/unit/test_measure_r22.py` were added, and none was dropped.
  - `hypergraph_updater.py --from-diff 9801e3a… --apply --slice OPR.0.7.0.31 --json` exited 0. Nodes: `library`. Radius: `library` and `router`. `lore_stale_candidates` was empty, and the code graph was `stale_index`.
  - `unmapped`: the lead's uncommitted `lore/MAP.md` and `lore_hypergraph.yml`; the untracked `spec/archive/**` (names only, never read); the slice and mission progress files; `SPEC.md`; and the ledger itself.
- **Code graph.** `hyper_codegraph.py index` printed `index: ok` at the start.
- **Licence checks.** No third-party code and no paper was read. The UMA venv's packages were used as installed. Their licences (fairchem-core 2.26.0 MIT; torch 2.13.0, under TJ's safe list) were read in slice 24, and item 2's version assertion held at run time.

## Results (item 9)

**Verdict: `PASS`.** All three checks are true: `converged`, `no_imaginary` and `graph_expected`.

- **Convergence.** The relax converged in 82 steps (1 rejected). The last gradient max was 6.70e-4 Eh/Å, below `FMAX_PHYSICAL` 7.35e-4. It took 83 gradients; the whole run took 169.3 s.
- **Relaxed distances (UMA), with GFN2's in brackets.** Ru6–H3 1.787 Å (1.750). Ru6–C0 2.303 Å (2.334). C0–H3 1.211 Å (1.194). C0–C7 1.521 Å (1.523). N29–H40 1.006 Å (1.015).
- **The graph against E.** Nothing was gained or lost, so the product stays β-agostic and there is no β-H transfer. `ru6_close`, relaxed: C0 2.303, C1 2.010, H3 1.787 and C16 1.933 Å.
- **Frequencies.** 141 modes, `n_imaginary` 0.
  - One soft negative mode: **−17.89 cm⁻¹**. It lies in [−50, 0), so it is not a failure under resolve's reading. TJ's confirmation of that cutoff is open on `qitem-20261210230253-02a1d229e51125f4`, and a stricter rule would read this run as `imaginary`. All 141 frequencies are in `run.json`.
  - Lowest seven: −17.89, 15.22, 24.34, 30.67, 35.60, 49.07 and 62.94 cm⁻¹.
- **Calculator.** `cuda`, `uma-s-1p2p1` / omol, `high-precision`, checkpoint sha256 `b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce`, fairchem-core 2.26.0, torch 2.13.0. `eta_tsopt_tree_sha256` is `7a83c872c7f305e700cc34a6e4a10dc06b9887fcc5ea7ed638a53ef5ef8ffa74`.
- **Next, per item 5:** the lead rows the advisor with the result. This slice places no fixture and starts no Phase G.

## Deviations for the auditor to rule on

1. **Task order (as slices 24, 29 and 30).** The run files and the generated `MEASURE_R22.md` block were committed first (`a20e36b`). The reading is committed with this file, so it can cite `@ a20e36b`. Item 8 lists `MEASURE_R22.md` among the run-commit files, and the reading is added to it in the audit-ready commit.
2. **The test run at `<tools>`** was run directly, not through the host queue. The end-of-slice runs went through the host queue.
3. **Two tests beyond item 7's list.**
   - `test_install_check_value` checks the tree sha256 formula.
   - `test_relax_error` is item 7's "a relax that raises a calculator error" case, split out of `test_verdicts`.
   - `test_verdicts` also has a `soft` case, a −40 cm⁻¹ mode that still gives PASS.
4. **An errored run has no `checks` or `verdict`.** If the relax or the Hessian errors, `run.json` holds `error` and the outcome. So `test_committed_run` requires `freq`, `checks` and `verdict` only on a non-error outcome.
   - A Hessian error is caught inside `measure_uma`, so the relax record is kept with it.
   - A relax that raises goes through `measure_r14._run`'s own handler.
5. **Extra fields and reasons.**
   - `gfn2_reference` also records its `source` path.
   - An atom-count failure reads `reason=atoms <n>`; item 2 names only `atom <i>`.
   - `sha256:<file>` uses the repo-relative path.
   - A missing fairchem-core or torch reads as `version:<pkg>`.
6. **Input-check test faults.** The `charge`, `multiplicity` and `start_graph` faults patch the module's `SHA256` literal with the changed file's new hash, so each fault reaches its own check rather than `sha256`.
7. **The `measure-r22/**` glob** was left off the node, as slices 24, 29 and 30 left theirs.

## Residue / caveats

- **The soft mode at −17.89 cm⁻¹** is recorded and named here. Whether it counts is TJ's call (`qitem-20261210230253-02a1d229e51125f4`). It can be re-read from `run.json` without a rerun.
- **Code graph.** The updater reported `stale_index` for the code graph. The blast radius came from the git diff and the node's `files`.

## Artifacts

- proof/31-qa.md - qa PASS: MEASURE me-uma ru_ins_ch3 outcome=PASS; graph=E, n_imaginary 0 (soft -17.89 cm-1 under -50 cutoff); auditor oracle 1809 passed exit 0
