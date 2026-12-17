# PROOF: OPR.0.7.0.23 route-wiring

- Builder: build-execute@ts-hacf, model claude-sonnet-5-5. Start: `2b43dac`. No GFN2, no host Phase G.

## What this proves

| Proof contract item | Evidence |
|---|---|
| `pytest test_router_wiring.py test_ci_neb.py -v` | 14 + 15 passed |
| `test_router.py`, integration router, cli_exits, prfo, measure, measure_2r | all pass inside the full suite |
| full suite (host job `ts-slice23-full-suite-2`, `PYTHONDONTWRITEBYTECODE=1`) | exit 0: 1605 passed, 2 skipped |
| first full run (job `ts-slice23-full-suite`, no bytecode guard) | exit 1: `test_shipped_cores_table`, a stray `research/.../__pycache__/ru_heldout.cpython-312.pyc` (`FAIL:home_path`), environment, removed by the lead |
| `ROUTE_PRFO_MAX_HESSIAN_REFRESHES: Final = 33` grep / `max_hessian_refreshes: int = 3,` grep | one line each (universal.py:85, prfo.py:93) |
| frozen-path `git diff --exit-code 2b43dac` | exit 0 |
| `hyper_ledger.py impact` | `unmapped: []`; nodes router, saddle_search |
| push guard | `guard path exit: 1`, nothing printed |
| homescan (HEAD and work tree) | exit 1 |
| ruff check, ruff format --check, mypy | 0, 0, no issues in 50 files |
| bytecode under `research` | 0 |

## test_router.py edits (old -> new)

- `test_f1_active_mismatch_skips_tier1`: `_guess`/`_scan` monkeypatched to fail; stages `["1.5","3"]` -> `["1.5","guess","scan","3"]`.
- `test_f3_error_after_calls_is_recorded` (2 params): same patch; stages `["1","2:projected","1.5","3"]` -> `[...,"1.5","guess","scan","3"]`; reasons gain two `"patched"` before `"not_converged"`.
- `test_f3_every_stage_fails_without_raising`: stages `[...,"2:direct","3"]` -> `[...,"2:direct","guess","scan","3"]`; escalations 4 -> 6.
- `test_f5_reaction_mismatch_escalates`: no edit.

## Ledger and progress

- `ensure-node --from-spec`: router gained `tests/unit/test_router_wiring.py`; the two saddle_search files skipped (owned by it); nothing dropped.
- `hypergraph_updater.py --from-diff 2b43dac --apply --slice OPR.0.7.0.23`: exit 0; library, router, saddle_search dirty; unmapped are mission/slice progress, SPEC, `spec/archive/`, the ledger.

## Deviations, for the auditor

1. Tests written after the source, not first and seen failing.
2. The scan record's `settings` are the scanner's; P-RFO settings sit in `diagnostics["guess"]["settings"]` only.
3. The wall (NaN energy) record in `test_diagnostics_json_plain` comes from `initial_step=1.0, max_total_disp=3.0`, asserted in the test.
4. Scan tests pass `max_total_disp=2.0` (surrogate ridge at 1.4; default 0.85 stops short).
5. Targeted pytest runs during iteration were direct, not scheduled; both full runs were scheduled.
6. SPEC.md and `spec/compiled/architecture.yml` are in the commit though the name-only list omits them.
7. The proof-contract boxes in SPEC.md were ticked together with the task boxes.

## Artifacts

- proof/23-qa.md - qa PASS: own oracle at c1c3891: 1605 passed, 2 skipped; ruff/format/mypy 0; guess+scan stages and band error fields per items 1-6
