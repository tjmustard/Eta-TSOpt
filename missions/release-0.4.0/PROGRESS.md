# Progress - release-0.4.0

> Durable acceptance state for this mission. `hyper_spec.py progress` regenerates the slice
> table below; in-process steps belong in the working agent's todo tool.

## Acceptance

- [ ] Scope complete
- [ ] Implementation in progress
- [ ] QA / review pass
- [ ] Merge / ship

<!-- BEGIN HACF GENERATED: slice-table -->
| id | slice | hacf_status | depends_on | last event |
|---|---|---|---|---|
| OPR.0.4.0.1 | 01-idpp | audited |  | 2026-12-06T20:18:49+00:00 audited |
| OPR.0.4.0.2 | 02-ac2-diels-alder | audited | OPR.0.4.0.1 | 2026-12-06T20:35:20+00:00 audited |
| OPR.0.4.0.3 | 03-ci-neb-b1 | compiled | OPR.0.4.0.1, OPR.0.4.0.6 | 2026-12-06T20:07:21+00:00 compiled |
| OPR.0.4.0.4 | 04-b0-lanczos | compiled | OPR.0.4.0.3 | 2026-12-06T20:07:21+00:00 compiled |
| OPR.0.4.0.5 | 05-ac1-mb | compiled | OPR.0.4.0.4 | 2026-12-06T20:07:21+00:00 compiled |
| OPR.0.4.0.6 | 06-idpp-band | executed | OPR.0.4.0.1, OPR.0.4.0.2 | 2026-12-06T20:44:49+00:00 executed |
<!-- END HACF GENERATED: slice-table -->
