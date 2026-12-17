# PROOF - OPR.0.7.0.30 R21 checks: the Ru gate item with C7 as an alkyl (CH3, CH2CH3, CH2Ph), 1,2-migratory insertion at charge +1, one GFN2 relax check each (no gate attempt)

> Execute's evidence, by Proof-contract item. Start `6fc76ea`. `<tools>` is `46d00b2` and the run commit is `fcbd0db`. The audit-ready commit adds the reading, this file and the progress files. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **`<tools>` before any job.** `46d00b2` holds `build_ru_alkyl.py`, `measure_r21.py`, `tests/unit/test_measure_r21.py` and each item's five `fixture/` files (18 paths), and nothing else. The first host-job log, `~/.hacf/ts-hacf/runs/v0.7.0/r21-ru-me-20261210T171821Z.log`, was opened after that commit.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, run through the host queue, gave **277 passed** at `<tools>` (exit 0) and **277 passed** at the end (`-v`). Every item 7 test is there, and slices 08, 21, 22, 24 and 29's tests are unchanged.
- **Builder regenerates.** `uv run --frozen python -I research/cores/v0.7.0/tools/build_ru_alkyl.py --out <tmp>`, then `diff -r <tmp>/ru-<x>/fixture research/cores/v0.7.0/measure-r21/ru-<x>/fixture`: `diff ch3 exit: 0`, `diff et exit: 0`, `diff bn exit: 0`.
- **The builder's measurements match the resolver's.** Smallest clearances: `me` 1.256/1.256/1.256; `et` 1.105/1.105/1.256; `bn` 1.105/1.105/1.239. Electrons: 232, 240 and 272. `bn` ring turn: φ = 1, 1 and 0. Start distances: Ru6–Hn 2.563 Å (R) and 4.496 Å (P); Ru6–H2/H3 2.892 Å (P); Ru6–C7 4.18 Å (P).
- **Charge and multiplicity.** Each `fixture.json` holds charge 1 and multiplicity 1, and each `run.json` holds `electronic_state` charge 1 and multiplicity 1. `test_electronic_state` and `test_committed_runs` check this, and `test_settings_and_charge` shows the calculator receives charge 1 and multiplicity 1.
- **Host jobs, one attempt each, none 75 or 4.** The job script ran them in order, retrying only on 75; none returned 75.
  - `ts-v070-r21-ru-me`: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r21-ru-me-20261210T171821Z.log`.
  - `ts-v070-r21-ru-et`: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r21-ru-et-20261210T184631Z.log`.
  - `ts-v070-r21-ru-bn`: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r21-ru-bn-20261210T194316Z.log`.
- **The three `MEASURE` lines, verbatim:**
  - `MEASURE me ru_ins_ch3 exit=0 stop=converged/converged outcome=FAIL:diff grad=318 hess=0 fd_grad=0 wall_s=555.013`
  - `MEASURE et ru_ins_c2h5 exit=0 stop=max_steps/max_steps outcome=FAIL:diff grad=402 hess=0 fd_grad=0 wall_s=773.843`
  - `MEASURE bn ru_ins_bn exit=0 stop=max_steps/max_steps outcome=FAIL:diff grad=402 hess=0 fd_grad=0 wall_s=990.66`
- **Report.** `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r21.py --report; echo $?` prints the three lines and `0`. Rerunning it after the reading was written kept the reading.
- **Run records.** Each `run.json` has `status: finished`, both relax records, `rc_rule`, `checks`, `verdict`, `contacts` and `reaction`. `test_committed_runs` checks this.
- **Untouched.** Item 0's long `git diff --exit-code 6fc76ea -- src/ tools/ tests/data/ … missions/release-0.7.0/closed` gives `untouched exit: 0`. `test_frozen_tools_unchanged` (16 ids) and `test_frozen_measure_dirs_unchanged` pass.
- **Push guard over `6fc76ea..HEAD`** (`git rev-list --objects HEAD ^6fc76ea`; the snapshot-blob line adds `^origin/main`): `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, `guard snapshot blob exit: 1`. All four printed nothing.
- **Homescan** over the slice's paths: `homescan exit: 1`, no line. It was run on the work tree before the audit-ready commit and with `git grep … HEAD` after it.
- **Bytecode.** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` printed 0, and `find research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` printed 0.
- **Oracle** (`PYTHONDONTWRITEBYTECODE=1`, through the host queue):
  - at `<tools>`: pytest **1768 passed, 2 skipped, exit 0**; `ruff check` 0; `ruff format --check` 0; `mypy` 0;
  - at the end: pytest **1768 passed, 2 skipped** (deviation 2); `ruff check` 0; `ruff format --check` 0 (619 files); `mypy` 0 (54 files).
- **Ledger.** `ensure-node --from-spec` exited 0 (`skipped glob touch research/cores/v0.7.0/measure-r21/**`).
  - `library`'s `files` went from 92 to 95: `build_ru_alkyl.py`, `measure_r21.py` and `tests/unit/test_measure_r21.py` were added and none was dropped.
  - `hypergraph_updater.py --from-diff 6fc76ea… --apply --slice OPR.0.7.0.30 --json` exited 0: nodes `library`, radius `library` and `router`, `lore_stale_candidates` empty, code graph `stale_index`.
  - `unmapped`: the lead's uncommitted `lore/MAP.md` and `lore_hypergraph.yml`, the untracked `spec/archive/**` (names only, never read), the slice and mission progress files, `SPEC.md` and the ledger itself.
- **Licence checks.** No third-party code and no paper was read.

## Results (item 9)

All three runs give **`FAIL:diff`**. The checks are `n29_h40_r` true, `n29_h40_p` true and `diff_exact` false. `rc_rule` (slice 24's metathesis rule) also reads `FAIL:diff`.

- **The same failure in each.** The relaxed P gains Ru6–C0 and Ru6–H3 and loses nothing. This is a β-agostic C0–H3 contact, not a β-H transfer: Ru6–H3 is 1.750, 1.729 and 1.773 Å and Ru6–C0 is 2.334, 2.325 and 2.354 Å. So the relaxed diff misses Ru6–C0 breaking and adds Ru6–H3 forming. C0–C7 forming and Ru6–C7 breaking are both there.
- **H40 stays on N29 in every end.** Its nearest heavy atom is N29 at 1.013–1.015 Å. Ru6–H40 is 2.98/2.73 Å (`me`), 2.94/2.72 Å (`et`) and 2.80/2.78 Å (`bn`), R/P.
- **R contacts.**
  - `me`: none (Ru6–Hn 2.427 Å).
  - `et`: α-agostic Hn (H51) at 2.209 Å.
  - `bn`: α-agostic Hn (H58) at 2.174 Å, with no η³-benzyl (C8, C48 and C52 not close).
  - No reactant end changed its graph.
- **Convergence.**
  - `me` converged at both ends: 129 and 187 steps.
  - `et` and `bn` stopped on `max_steps` at both ends. The last gradient max was 1.01e-3/9.88e-4 for `et` and 2.03e-3/2.14e-3 for `bn`, against `FMAX_PHYSICAL` 7.35e-4.
- **All three fail,** so per item 5 the slice stops: the lead rows the advisor with D (drop Ru).

## Deviations for the auditor to rule on

1. **Task order (as slices 24 and 29).** The run files were committed first (`fcbd0db`). The generated `MEASURE_R21.md` and its reading are committed with this file, so the reading can cite `@ fcbd0db`. The plan lists "write the reading" before the run-file commit.
2. **End-of-slice exit lines.** In the final host job the targeted and full pytest commands were piped through `tail -3`, so their echoed `exit: 0` is the pipe's status, not pytest's. The pytest summaries show 277 passed and 1768 passed with 2 skipped, with no failure or error, and the job exited 0. At `<tools>` the oracle ran without the pipe and pytest's own exit was 0. Both oracle runs added `-p no:cacheprovider`.
3. **`ru6_close` holds bonded carbons too.** By item 3's literal definition (every atom with an H within 2.30 Å or a C within 2.60 Å), Ru6's bonded carbons (C0, C1, C7 and C16 at the start) are listed. The reading names only the H contacts and the new Ru6–C0 as contacts, and calls the rest bonded.
4. **`test_verdicts` runs on `me`.** Item 7 does not say per item, and the other tests are parametrised over all three. The metathesis case uses `<H>/p_run.xyz`'s metallacycle atoms 2, 3, 7, 8 and 9, with Hn placed on C7 away from its four neighbours. The test asserts that its diff is exactly {C0–C7 forming, Ru6–C0 breaking}.
5. **Input-check order.** Elements, then charge and multiplicity, then the bonds, then the sha256. Each item 7 fault is built so that it reaches its own check: a bond fault rewrites the recorded sha256, and an element fault swaps the element in both starts.
6. **The `measure-r21/**` glob** was left off the node, as slices 24 and 29 left theirs.

## Residue / caveats

- The lead's uncommitted `lore/MAP.md` and `lore_hypergraph.yml`, and the untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/`, were left as found and not staged.
- `et` and `bn` are not converged minima. This is recorded, not acted on (no rerun).

## Artifacts

- proof/30-qa.md - qa PASS: auditor oracle 1768 passed exit 0; three FAIL:diff recorded per item 5; beta-agostic C0-H3 reading confirmed from committed geometries
