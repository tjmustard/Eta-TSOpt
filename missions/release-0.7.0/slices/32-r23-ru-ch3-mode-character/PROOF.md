# PROOF - OPR.0.7.0.32 R23 check: the character of the Ru CH3 product's soft mode at UMA (part of TJ's frequency check, not a new Ru run)

> Execute's evidence, by Proof-contract item. Start `945092b`. `<tools>` is `57c08de` and the run commit is `7480c3a`. The audit-ready commit adds `MEASURE_R23.md` (block and reading), this file, the progress files, the field note and the ledger. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **`<tools>` before the host job.** `57c08de` holds `research/cores/v0.7.0/tools/measure_r23.py` and `tests/unit/test_measure_r23.py` and nothing else. The host job's log, `~/.hacf/ts-hacf/runs/v0.7.0/r23-ru-ch3-mode-20261211T004916Z.log`, was opened after that commit.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r23.py tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`:
  - before `<tools>` (run directly): **365 passed**, exit 0;
  - at the end (`-v -p no:cacheprovider`, run directly): **365 passed**, `targeted exit: 0`. 47 are `test_measure_r23.py` ids.
  - Every item 8 test is there, plus `test_hessian_error` (item 8's "Hessian that raises" case, split out) and two extra input faults (`graph`, `reference`). Slices 08, 21, 22, 24, 29, 30 and 31's tests pass unchanged.
- **Venv.** No refresh: the job passed the install check (`eta_tsopt_tree_sha256` `7a83c872…`, slice 31's). Nothing was installed or removed.
- **The host job: one attempt, not 75 or 4.** `ts-v070-r23-ru-ch3-mode` (`--gpu --ram-mb 8192 --wait-s 21600`, the slice's command verbatim) ended `exit: 0`. Log: `~/.hacf/ts-hacf/runs/v0.7.0/r23-ru-ch3-mode-20261211T004916Z.log`.
- **The `MEASURE` line, verbatim:** `MEASURE me-mode ru_ins_ch3 exit=0 stop=completed outcome=PASS grad=0 hess=1 fd_grad=294 wall_s=38.279`
- **Report.** `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r23.py --report; echo $?` prints the line and `0`. A rerun after the reading kept the file byte for byte.
- **Run record.** `run.json` has `status: finished`, `calculator` equal to slice 31's (device `cuda`, checkpoint `b2673b85…d5ce`, fairchem-core 2.26.0, torch 2.13.0, `high-precision`), `reference`, `condition`, `freq`, `reproduction`, `character`, `checks` and `verdict`. `test_committed_run` checks this, and now runs non-vacuously.
- **The reading** has one mode-character line, for the one soft mode, in item 7's form.
- **Untouched.** The Proof contract's long `git diff --exit-code 945092b -- src/ tools/ tests/data/ … missions/release-0.7.0/slices/31-r22-ru-ch3-uma-check` gives `untouched exit: 0`. `test_frozen_tools_unchanged` (20 ids) and `test_frozen_records_unchanged` (measure-r21 and measure-r22) pass.
- **Push guard (§5.16 step 7, all five lines) over `945092b..HEAD`** (`git rev-list --objects HEAD ^945092b`; the snapshot-blob line also excludes `^origin/main`): `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`, `guard r22 blob exit: 1`, none with output. They were run before the audit-ready commit and again after it. The hand-back carries the second run.
- **Homescan:** `git grep -nIE '…' HEAD -- research/cores/v0.7.0/measure-r23 research/cores/v0.7.0/tools/measure_r23.py tests/unit/test_measure_r23.py` gave `homescan exit: 1` with no line at the run commit. It is run again after the audit-ready commit, with `MEASURE_R23.md`.
- **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r23 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- **Name-only** `945092b..HEAD` is checked after the commit and is in the hand-back.
- **Oracle** (`PYTHONDONTWRITEBYTECODE=1`, run directly, not through the host queue):
  - at `<tools>`: pytest **1856 passed, 2 skipped, exit 0**; `ruff check` 0; `ruff format --check` 0; `mypy` 0;
  - at the end (`-p no:cacheprovider`): pytest **1856 passed, 2 skipped**, `pytest exit: 0`; `ruff check` 0; `ruff format --check` 0 (633 files); `mypy` 0 (54 files).
- **Ledger.** `spec/compiled/architecture.yml` is tracked and staged with the audit-ready commit.
  - `ensure-node --from-spec` exited 0 and printed `skipped glob touch research/cores/v0.7.0/measure-r23/**`. `library`'s `files` went from 97 to 99: `measure_r23.py` and `tests/unit/test_measure_r23.py` were added, and none was dropped.
  - `hypergraph_updater.py --from-diff 945092b… --apply --slice OPR.0.7.0.32 --json` exited 0. Nodes: `library`. Radius: `library` and `router`. `lore_stale_candidates` was empty, and the code graph was `ok` (re-indexed to `7480c3a`).
  - `unmapped`: the slice and mission progress files, `SPEC.md`, the ledger itself, and the untracked `spec/archive/**` (names only, never read).
- **Code graph.** `hyper_codegraph.py index` printed `index: ok` at the start.
- **Licence checks.** No third-party code and no paper was read. The UMA venv's packages were used as installed. Their licences (fairchem-core 2.26.0 MIT; torch 2.13.0, under TJ's safe list) were read in slice 24, and item 1's version assertion held at run time.

## Results (item 10)

**Verdict: `PASS`.** All three checks are true: `finite_difference`, `reproduced` and `not_along_contact`.

- **Reproduction.** 141 modes, `n_imaginary` 0 and one soft mode, as in slice 31. The largest deviation over all modes is 0.0209 cm⁻¹, and the soft mode's own is 0.0015 cm⁻¹. The tolerance is 1.0.
- **Mode-character line:** soft mode −17.89 cm-1: overlap Ru6-H3 0.0019, Ru6-C0 0.0008 (threshold 0.30); top atoms 26 H 0.104, 24 H 0.086, 22 H 0.080, 21 H 0.065, 41 H 0.053; not along the agostic contact.
- **The groups.** H24 and H26 are on C15, the N14 methyl of the carbene (C16) bound to Ru6. H21 and H22 are on the carbene's C12–C13 backbone. H41 is on C30 of the N29–H40 ring. It reads as a carbene-ligand twist (N-methyl rotor with the backbone). Ru6, C0 and H3 carry 0.0083 of the squared amplitude.
- **Information only.** Cartesian: C0–H3 0.0007, Ru6–C1 0.0006, C0–C7 0.00008. Mass-weighted: Ru6–H3 0.0013, Ru6–C0 0.0017.
- **Calculator.** Equal to slice 31's record. Hessian 294 FD gradients in 21.1 s; run 38.3 s.

## Deviations for the auditor

1. **Inputs: four files, not five.** Item 0's header says `inputs` holds "the five files and their sha256". Item 1 names four (the geometry, the reference, `p_run` and `fixture.json`), and the driver reads and records those four. No fifth file is named anywhere in the slice, so none was invented.
2. **Records committed in two commits.** Item 9 commits `run.json`, `history.json` and `MEASURE_R23.md` after the job. `run.json` and `history.json` are in `7480c3a`, and `MEASURE_R23.md` (block and reading) is in the audit-ready commit, so the reading's tags can cite the run commit's sha. Slice 31 did the same (`a20e36b`, then the reading in `b29b948`).
3. **Fields the slice did not name.** `stop_reason` on success is `completed` (there is no relax to stop). `gradient_max` is recorded under a top-level `gradient` block beside slice 31's `relax.gradient_max`, so `freq` stays exactly `freq_record`'s. Each soft mode's judged overlaps are under `overlap` (`Ru6-H3`, `Ru6-C0`), and the information-only ones under `overlap_info`. `settings` also carries a `me-mode` block (the calculator and its why), as slice 31's `me-uma`.
4. **`not_along_contact` counts every soft mode.** It counts unjudged ones too: under `not_reproduced`, a mode along the contact would add `along_contact` to the reasons. The verdict is stricter, never looser. It did not arise here.

## Artifacts

- proof/32-qa.md - qa PASS: R23 soft mode -17.89 cm-1: overlap Ru6-H3 0.0019, Ru6-C0 0.0008 < 0.30; reproduced 0.0209 cm-1; oracle 1856 passed

## Residue / caveats

- The mode is described from its top-five atom shares and the graph. The vector itself is not committed (item 9), so the "twist" description is medium confidence, while the overlaps are exact.
