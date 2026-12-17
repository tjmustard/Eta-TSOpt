# PROOF - OPR.0.7.0.45 Raise the constrained relaxation's step cap from 200 to 500 (W01)

Start = `cdab604`. Code commit `e72c013` (items 1, 2, 3, 7). Ledger and declaration commit `c0a127b`. Then the audit-ready commit (this file, the declaration moved to `ACCEPTANCE-DECLARED.md` for lint, progress, ticked SPEC).

## Item 3's tests: failed at Start, pass at `e72c013`
- At Start (tests written first, `src/` untouched): `test_router_wiring.py::test_scan_record_carries_the_default_step_cap` FAILED `assert 200 == 500`; `test_bisection_scanner.py` and `test_subspace_2n.py` FAILED at collection, `ImportError: cannot import name 'MAX_RELAX_STEPS' from 'eta_tsopt.scan'`, so their new tests (value, signature defaults, `diagnostics["max_relax_steps"] == 500`, every probe relaxation gets the cap, explicit 7 passes 7) could not pass.
- At `e72c013`: the 10 targeted files (those three, `test_measure.py`, `test_measure_2r.py`, `test_measure_r14/r19/r21/r22/r23.py`) **403 passed**, exit 0. Before the commit, 25 `test_changed_only_by_r32_slices` cases failed (they read git history; the working tree was uncommitted); none after.

## src diff
`git diff cdab604 -- src/` touches `scan/bisection.py`, `scan/__init__.py`, `probe/subspace_2n.py` only. `grep -n MAX_RELAX_STEPS src/eta_tsopt -r`: the constant (`bisection.py:51`), its export (`scan/__init__.py:5`, `:28`), the two defaults (`bisection.py:117`, `subspace_2n.py:457`) and the prober's import (`:46`). `bisection.py`'s constant docstring is wrapped over three lines to pass E501 (same words).

## Item 7
`git diff --name-only cdab604 -- research/cores/v0.7.0/tools/` prints `measure.py` alone (the table and one line, as item 7 gives). `git diff --exit-code cdab604 -- research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r` exit 0. `test_measure.py` and `test_measure_2r.py` pass (inside the 403). Six pins moved as item 7 lists.

## Oracle
Host job `ts-v070-slice45-oracle`, clean clone of `e72c013` (`slice45/oracle.sh`, `TMPDIR=/var/tmp/ts-hacf`, log `~/.hacf/ts-hacf/runs/v0.7.0/slice45/oracle.log`): `uv sync --frozen` 0; pytest **2095 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (713 files); `mypy` 0 (55 files). `hyper_spec.py lint --mission missions/release-0.7.0 --min-confidence 9`: `lint: ok`.

## Item 5: GFN2 acceptance (declared in `ACCEPTANCE-DECLARED.md`, committed before the first job)
Inputs: `sha256sum -c ../inputs.sha256` from `diagnosis3/inputs/`: 15 files, 0 mismatches; capture sha256 values are in the declaration. `relaxfix.py` sha256 `7d74ae6e8ec57f04585473242a4cec1f621925be2c4571104dd873b79a021698`; `accept.sh` `a77b0b50e7c37ee734a0943314a708b9e9de53250366affc8d3d7e318fb1deeb`. Every job cloned and ran at `e72c013`, `python -I`, budget 8000 gradients / 0 Hessians; none tripped; no exit 75 in a job.

Jobs (host, `relaxfix/jobs.status`): `ts-v070-relaxfix-pd_oa_arcl-Me` exit 0, 2440 gradients, 0 Hessians; `-pd_oa_arbr-H` exit 0, 2582 / 0; `-pd_oa_ari-H` exit 0, 2501 / 0 (finished 15:31Z, 15:53Z, 16:20Z). Outputs `relaxfix/out/<run>/{A,B,summary}.json`. The cap was read from the shipped default objects: 500 for both, asserted equal to `MAX_RELAX_STEPS`.

**A (the six; cap 500):** all converge.

| run | probe n_steps (V1) | scan n_steps (V1) |
|---|---|---|
| pd_oa_arcl/Me | 283 (283) | 218 (227) |
| pd_oa_arbr/H | 254 (254) | 209 (209) |
| pd_oa_ari/H | 280 (277) | 279 (268) |

Four counts differ from V1 (arcl scan 218 vs 227, ari probe 280 vs 277, ari scan 279 vs 268); all converge well under 500, so reported, not failed. (The captured x0 runs through the shipped minimiser here; V1 ran slice 36's variant path.)

**B (defaults only, no `max_relax_steps` passed):**

| run | probe: result, gradients, relaxations, max n_steps | scan: stop_reason, records, bracket, gradients, relaxations, max n_steps |
|---|---|---|
| pd_oa_arcl/Me | converged, decision `scan`, 659, 5 all converged, 283 | `converged`, 9, [0.4743, 0.5492], 1278, 9 all converged, 233 |
| pd_oa_arbr/H | converged, decision `scan`, 666, 5 all converged, 254 | `converged`, 11, [0.4282, 0.4894], 1451, 11 all converged, 337 |
| pd_oa_ari/H | converged, decision `prfo_jump`, 973, 7 all converged, 269 | `converged`, 11, [0.2987, 0.3414], 967, 11 all converged, 130 |

No probe ended `relaxation_failed`, no scan stopped `relaxation_failed`, every relaxation `n_steps <= 500` (largest 337). The probe's decision and the scan's bracket are reported, not judged. The scan's `diagnostics["max_relax_steps"]` read 500 in each run.

## What the unit tests cannot show
The cap is used only in the stop test, so calculator-free tests show only that 500 reaches it (item 4). The GFN2 runs above are the effect.

## Deviations for the auditor
1. The declaration sits in the slice dir as `ACCEPTANCE-DECLARED.md` (moved by `git mv` from `proof/`, lead's note: `proof/` takes C1 proofs only).
2. `tests/unit/test_measure_r23.py` was also edited (FROZEN to R32_EDITABLE), as item 7's "r14/r19/r21/r22/r23" says; `test_measure_2r.py` dropped `measure.py` from its list.
3. The hacf_updater listed only spec/mission files as unmapped.

## Artifacts

- proof/45-qa.md - qa PASS: GFN2: all 6 captured + every default probe/scan relaxation on arcl/Me, arbr/H, ari/H converge <=500 steps (max 337); auditor oracle 2095 passed at 5c4ca69
