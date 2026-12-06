# Progress - 02-ac2-diels-alder

> Current state and retained outcomes for this slice. `hyper_spec.py progress` regenerates
> "Current state" and appends to "Outcomes"; never rewrite an Outcomes line.

## Current state

<!-- BEGIN HACF GENERATED: current-state -->
- hacf_status: audited
- status: done
- last event: 2026-12-06T20:35:20+00:00 audited
<!-- END HACF GENERATED: current-state -->

## Outcomes

- 2026-12-06T20:07:20+00:00 compiled - created by hyper_scope.py slice create
- 2026-12-06T20:21:11+00:00 executing - escape_tracking: v1 - executing OPR.0.4.0.2 from 6d0a76e
- 2026-12-06T20:21:14+00:00 blocked - Spec figures do not reproduce: generate.py per spec gives swapped linear_min=1.446 (spec <1.2, proto 0.444), nearest ratio=7.40 (spec <=6.0, proto 1.65). Prototype p2 reruns to its recorded numbers; it aligns the product with a transposed Kabsch rotation (V D U^T, not U V^T).
- 2026-12-06T20:31:03+00:00 executing - escape_tracking: v1 - resuming OPR.0.4.0.2 on R1 820d290, start 6d0a76e
- 2026-12-06T20:32:25+00:00 executed - built on R1 820d290. Figures (generate.py, RDKit 2026.09.3, seed 20261206): swapped linear_min=0.441 (pair 14-15, image 5) idpp_min=1.722 ratio=8.56; nearest linear_min=1.151 (pair 10-11, image 5) idpp_min=1.768 ratio=7.40; all converged. Match spec table. Oracle: pytest tests/unit 759 passed, ruff check/format, mypy exit 0.
- 2026-12-06T20:35:20+00:00 audited
