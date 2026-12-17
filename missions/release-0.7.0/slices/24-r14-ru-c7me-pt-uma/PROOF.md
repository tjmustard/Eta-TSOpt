# PROOF - OPR.0.7.0.24 R14 checks: the Ru gate item with a C7 methyl (GFN2 relax check) and Pt item 4 at UMA (no gate attempt)

> Execute's evidence, by Proof-contract item. Start `05fa6731e4c7d0d0a9359ae0dc0e46020aaeb405`; `<tools>` `9c95f75aa1fb31c899a9afc470549304324569ef`; results `ac1e13d47833c37ee485a9d6dfeedc4122c82d96`. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **`<tools>` committed before either log was opened.** `9c95f75`: `build_ru_c7me.py`, `measure_r14.py`, `test_measure_r14.py` and `<c7me>`'s five files. Both host jobs were submitted after it.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -q` at `<tools>`: 185 passed, exit 0. After the homescan fix to the test file: `test_measure_r14.py` 31 passed.
- **Builder regenerates.** `build_ru_c7me.py --out <tmp>` then `diff -r <tmp> research/cores/v0.7.0/measure-r14/ru-c7me/fixture`: exit 0.
- **Host jobs.** rc: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r14-ru-relax-*.log`. 4u: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r14-pt-uma-*.log`. Neither exit was 75 or 4.
- **MEASURE lines (verbatim).**
  - `MEASURE rc ru_22_form_c7me exit=0 stop=max_steps/converged outcome=FAIL:proton_moved_r+proton_moved_p+diff grad=378 hess=0 fd_grad=0 wall_s=769.468`
  - `MEASURE 4u pt_oa_sih exit=0 stop=converged outcome=falls_to_product grad=98 hess=0 fd_grad=0 wall_s=80.552`
- **Report.** `measure_r14.py --report` prints both lines, exit 0. `run.json` of each is `status: finished`; `::test_committed_runs` and `::test_4u_settings` pass.
- **Frozen files.** `git diff --exit-code 05fa673 -- <the Proof-contract list>`: exit 0.
- **Name-only.** `git diff --name-only 05fa673..HEAD` lists only the three tools and paths under `measure-r14/` (plus this slice's PROGRESS, PROOF and SPEC ticks and the mission PROGRESS, committed after this note).
- **Push guard.** path line: no output, `exit: 1`. Blob line: no output, `exit: 1`.
- **Homescan.** See the hand-back (`exit: 1` after the fix below).
- **Bytecode.** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0; `find ... -name '*.pyc' | wc -l` prints 0.
- **Full oracle once.** At `<tools>`: `pytest tests/unit tests/integration` 1636 passed, 2 skipped, exit 0 (host job `ts-v070-s24-fullcheck`); `ruff check .` clean; `ruff format --check .` 568 files formatted; `mypy` 50 files clean.

## Licence checks (rule 9, read 2026-12-09 from `~/.hacf/ts-hacf/venvs/uma/lib/python3.12/site-packages/<pkg>.dist-info/METADATA`, the License and classifier fields only)

| package | version | licence field | verdict |
|---|---|---|---|
| fairchem-core | 2.26.0 | `License: MIT License` | MIT, safe |
| torch | 2.13.0+cu130 | `License-Expression: Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND MIT` | not the single BSD-3-Clause the slice names. Lead row `qitem-20261209170245-d39861e046da7a1d`; TJ, "Add to safe list (Rec)" (advisor `qitem-20261209172856-476604ec`, lead's answer row `qitem-20261209172919-9eeb8885`): BSL-1.0 is safe. 4u ran only after that. |

Other packages in the venv were installed and used, never read.

## Artifacts

- proof/24-qa.md - qa PASS: auditor oracle 1636 passed/2 skipped exit 0 at fe5b8ce; rc FAIL and 4u falls_to_product recorded as measurements, stop rules honoured

## Residue / caveats

- `<c7me>` has five files, not the six item 8 says: four `.xyz` and `fixture.json`.
- The venv install was split in two (fairchem-core, then TS's `.` after `<tools>`), with the same packages as the spec's one command.
- A proton that moves in only one end also puts a bond into the relaxed diff, so such a verdict reads `FAIL:proton_moved_r+diff`, not the spec's `FAIL:proton_moved_r`. The tests assert the rule as written (conditions joined by `+`).
- `tests/unit/test_measure_r14.py` was edited once after `<tools>` (its `HOME_PATH` regex was built from parts so the file does not match its own homescan). The tools themselves are unchanged since `9c95f75`.
- Full oracle ran at `<tools>`, before the results commit and this record; the targeted tests ran again after the test edit.
