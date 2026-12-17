# PROOF - OPR.0.7.0.10 Phase G, one verified GFN2 TS per family (stall point 1)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start `1a88893`. `<tools>` = `f8e7f25` (item 0, committed 2026-12-08T07:56:54Z). Record commit `219dcb7`.
**Result: 0/5 PASS, so stall point 1.** The `GATE` lines are in `research/cores/v0.7.0/GATE.md`.

- **Five host jobs**, all exit 0, none 75. Logs in `$HOME/.hacf/ts-hacf/runs/v0.7.0/`:
  - `gate-pd-20261208T075715Z.log`
  - `gate-ni-20261208T081702Z.log`
  - `gate-ptir-20261208T084506Z.log`
  - `gate-rh-20261208T084748Z.log`
  - `gate-ru-20261208T090047Z.log`
- `gate_report.py` exit 0: five `GATE` lines, Ni's three `SPIN` lines, totals.
- `test_v070_runs.py` (all six tests, `test_gate_grad_totals` included) and `test_band_guess.py`: 31 passed, exit 0.
- `git diff --exit-code 1a88893 -- src/ tools/ research/cores/v0.7.0/tools/spin_check.py`: exit 0.
- `git diff --exit-code f8e7f25 -- .../run_metal.py .../band_guess.py`: exit 0. `<tools>` precedes the first job log (07:57:15Z).
- Slice oracle, log `oracle-final-20261208T093553Z.log`: pytest 1544 passed, 2 skipped, exit 0; ruff check, ruff format --check and mypy exit 0.

**Reading, not a rule change (lead, 07:57Z):** item 3 says the `GATE` fields come "in `verdict.json`'s order", but
that file is key-sorted. The `GATE` lines use the `RUN` line's field order (slice 09 item 2, plus `relax_grad`).

## Artifacts

- proof/10-qa.md - qa PASS: Phase G record truthful: 5 host jobs once each after f8e7f25, GATE.md recomputed from committed files (0/5 PASS, stall point 1); oracle 1544 passed exit 0

## Residue / caveats

- The cause of the five FAILs was not investigated (SPEC Negative Space). The question goes to TJ.
- `gate_report.py` reads `run.json` (presence only), `verdict.json` and `spin.json`. Item 3 also lists `band.json`
  and `result.json` as inputs, but no output field needs them; the tests re-derive from them.
- No third-party code was read.
