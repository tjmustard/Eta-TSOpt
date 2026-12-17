# PROOF: OPR.0.7.0.22 pd-a2-relaxed-actives (item 2r)

- Builder: build-execute@ts-hacf, model claude-sonnet-5-5.
- Start: `8176cd0`. `<tools>`: `5f438e7`. Run record: `9755bf5`. Reading: `de2c94a`.
- A measurement, not a gate attempt. One attempt, nothing tuned, no `src/` edit.

## Result

`MEASURE 2r pd_oa_arcl exit=0 stop=max_hessian_refreshes outcome=not_verified:not_converged grad=1194 hess=4 fd_grad=504 wall_s=406.659`

- Host job `ts-v070-measure-2r-pd`: exit 0. Log: `~/.hacf/ts-hacf/runs/v0.7.0/measure-2r-pd_oa_arcl-20261209T015500Z.log`.
- Scan: `converged`, bracket 0.55 to 0.60, maximum at 0.575 (C1-Cl 2.2605, Pd-Cl 2.4327, Pd-C6 2.6738 Å).
- P-RFO: `max_hessian_refreshes`, 12 steps. Negative eigenvalues per entry: 2,2,2,2,2,2,2,2,2,1,1,1,2.
- IRC and reaction check: not run (P-RFO did not converge).

Scan records (displacement, energy Eh, outcome):

| disp | energy | outcome |
|---|---|---|
| 0.000 | -32.649279 | start |
| 0.100 | -32.646872 | uphill |
| 0.200 | -32.641334 | uphill |
| 0.300 | -32.634372 | uphill |
| 0.400 | -32.627508 | uphill |
| 0.500 | -32.622111 | uphill |
| 0.600 | -32.620560 | uphill |
| 0.700 | -32.624029 | downhill |
| 0.650 | -32.622145 | downhill |
| 0.575 | -32.620416 | uphill |
| 0.550 | -32.620661 | downhill |

Stages: scan 391.36 s, 1182 gradients, 0 Hessians; P-RFO 15.289 s, 12 gradients, 4 Hessians, 504 finite-difference gradient runs.

Saved geometries, under `research/cores/v0.7.0/measure-2r/pd_oa_arcl/`: `scan.xyz`, `prfo_start.xyz`, `ts.xyz`.

## Proof contract

| check | result |
|---|---|
| `<tools>` before the job's log | `5f438e7` committed, then the job submitted |
| `pytest tests/unit/test_measure_2r.py tests/unit/test_measure.py -v` | 33 passed |
| one host-job exit, not 75 or 4 | 0 |
| `measure_2r.py --report` | exit 0, prints the line above |
| `run.json` fields, distances, settings | `test_committed_run`, `test_settings_recorded` pass |
| `git diff --exit-code 8176cd0 -- <frozen paths>` | exit 0 |
| name-only `8176cd0..HEAD` | only the two tools files, `measure-2r/`, this slice's PROGRESS and PROOF |
| push guard, path and blob id | both exit 1, nothing printed |
| homescan | exit 1 |
| bytecode | 0 and 0 |
| slice oracle (host job `ts-v070-measure-oracle-s22`) | exit 0: 1586 passed, 2 skipped; ruff, format, mypy clean. Log `~/.hacf/ts-hacf/runs/v0.7.0/oracle-s22-20261209T021212Z.log` |

## Ledger and progress

- `hyper_ledger.py ensure-node --from-spec`: written; it skipped the `measure-2r/**` glob.
- `hypergraph_updater.py --from-diff 8176cd0 --apply --slice OPR.0.7.0.22`: exit 0; `library` dirty, `router` needs_review; code graph `stale_index`; no lore stale candidates. Unmapped: mission and slice progress files, `spec/archive/` and the ledger itself.
- The ledger, the mission PROGRESS and this SPEC are left uncommitted for the auditor.

## Deviations, for the auditor

1. Slice 22 started while slice 21 was open, by the lead's ruling ("two slices in flight on one seat, by TJ's order").
2. No full oracle before `<tools>`. Only the targeted tests, ruff, format and mypy ran there; the lead's row set one full oracle after the records.
3. The IRC stage has no single stop reason, so `stages.irc.stop_reason` is one per side. The IRC did not run here.
4. `history.json` rows carry an extra `fd_gradient_runs` field, so stage counts can be summed from the rows (SPEC item 0).
5. The `brackets` branch test uses a three-atom synthetic surface, not LEPS or the core surrogate: with three frozen actives the surrogate's point relaxation did not converge. The driver's `BONDS` and `ELEMENTS` are patched in that test.
6. `hyper_lore.py` was not run (the row forbids it), so no field note.
7. Slice 21's run directories and drafted `MEASURE.md` were untracked in the tree while the oracle ran.

## Artifacts

- proof/22-qa.md - qa PASS: item 2r record recomputed from the relaxed ends and agrees with MEASURE_2r.md; equal-weight mutant killed; oracle 1586 passed exit 0
