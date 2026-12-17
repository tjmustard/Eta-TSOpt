# Progress - 36-r31-pd-relax-diagnosis

> Current state and retained outcomes for this slice. `hyper_spec.py progress` regenerates
> "Current state" and appends to "Outcomes"; never rewrite an Outcomes line.

## Current state

<!-- BEGIN HACF GENERATED: current-state -->
- hacf_status: audited
- status: done
- last event: 2026-12-14T05:57:46+00:00 audited
<!-- END HACF GENERATED: current-state -->

## Outcomes

- 2026-12-14T02:50:25+00:00 compiled - created by hyper_scope.py slice create
- 2026-12-14T05:49:52+00:00 executing - Start: 9eee820 (recorded late, after the work; see PROOF deviations); escape_tracking: v1
- 2026-12-14T05:49:52+00:00 executed
- 2026-12-14T05:54:00+00:00 audit_failed
- 2026-12-14T05:57:29+00:00 executing - Fix round for audit iteration 1 built at dfff3c7 (DIAGNOSIS3.md Trace top-5, proposed test, Reproduce); escape_tracking: v1
- 2026-12-14T05:57:29+00:00 executed
- 2026-12-14T05:57:46+00:00 audited

## Execute checkpoint (scratch dir: ~/.hacf/ts-hacf/runs/v0.7.0/diagnosis3/)

- 2026-12-14 03:2x Z: item 1 copies sha256-checked (`inputs.sha256`); item 3 reads from the lead's backup, extracted read-only to `panel1/` (lead-caused deviation); R1 record table written (`R1_record.md`: 23 untracked panel rows + held-out + committed arcl/H contrast).
- `diag3.py` dry-run on the suite's ChainCalculator (replay, variants, resume all exercised); sha256 in `diag3.py.sha256`.
- Host jobs (resumable per variant, never rerun a finished one): arcl/Me submitted, waiting on RAM; arbr/H, ari/H not submitted.
- Job 1 `pd_oa_arcl/Me`: done (attempt 1 exit 1 on a diag3.py bug, attempt 2 exit 0); outputs in `out/pd_oa_arcl_Me/`; do not rerun. Job 2 `pd_oa_arbr/H` submitted.
- Job 2 `pd_oa_arbr/H`: done exit 0, fidelity MATCH; out/pd_oa_arbr_H/; do not rerun. Job 3 `pd_oa_ari/H` submitted.
- Job 3 `pd_oa_ari/H`: done exit 0, fidelity MATCH; out/pd_oa_ari_H/. All host jobs done; next traces, DIAGNOSIS3.md, oracle (clean clone, host job), commit.
