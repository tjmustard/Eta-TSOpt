# Progress - release-0.7.0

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
| OPR.0.7.0.1 | 01-library-validate-inspect | audited |  | 2026-12-08T00:14:12+00:00 audited |
| OPR.0.7.0.2 | 02-library-cli | audited | OPR.0.7.0.1 | 2026-12-08T00:28:33+00:00 audited |
| OPR.0.7.0.4 | 04-library-signoff | audited | OPR.0.7.0.1, OPR.0.7.0.2 | 2026-12-08T00:48:09+00:00 audited |
| OPR.0.7.0.6 | 06-priors-snapshot-pin | audited |  | 2026-12-08T01:38:45+00:00 audited |
| OPR.0.7.0.7 | 07-metal-context-keys | audited | OPR.0.7.0.6, OPR.0.7.0.1 | 2026-12-08T02:57:47+00:00 audited |
| OPR.0.7.0.8 | 08-metal-fixtures-heldouts | audited | OPR.0.7.0.7 | 2026-12-08T04:36:22+00:00 audited |
| OPR.0.7.0.9 | 09-band-driver-tools | audited | OPR.0.7.0.6, OPR.0.7.0.8, OPR.0.7.0.18 | 2026-12-08T07:34:14+00:00 audited |
| OPR.0.7.0.10 | 10-phase-g-gate | audited | OPR.0.7.0.9 | 2026-12-08T11:57:10+00:00 audited |
| OPR.0.7.0.11 | 11-computed-scheme-comparisons | audited | OPR.0.7.0.7, OPR.0.7.0.4, OPR.0.7.0.25, OPR.0.7.0.26 | 2026-12-09T21:17:50+00:00 audited |
| OPR.0.7.0.17 | 17-release-acs | audited | OPR.0.7.0.46, OPR.0.7.0.47, OPR.0.7.0.20 | 2026-12-17T04:30:46+00:00 audited |
| OPR.0.7.0.18 | 18-derive-rerun-tokens | audited | OPR.0.7.0.7 | 2026-12-08T07:09:06+00:00 audited |
| OPR.0.7.0.19 | 19-phase-g-diagnosis | audited | OPR.0.7.0.10 | 2026-12-08T15:45:48+00:00 audited |
| OPR.0.7.0.20 | 20-ru-heldout-local | audited | OPR.0.7.0.8, OPR.0.7.0.9 | 2026-12-08T16:45:27+00:00 audited |
| OPR.0.7.0.21 | 21-phase-g-measurements | audited | OPR.0.7.0.19, OPR.0.7.0.20 | 2026-12-09T03:04:01+00:00 audited |
| OPR.0.7.0.22 | 22-pd-a2-relaxed-actives | audited | OPR.0.7.0.21 | 2026-12-09T02:56:18+00:00 audited |
| OPR.0.7.0.23 | 23-route-wiring | audited | OPR.0.7.0.21, OPR.0.7.0.22 | 2026-12-09T08:57:46+00:00 audited |
| OPR.0.7.0.24 | 24-r14-ru-c7me-pt-uma | audited | OPR.0.7.0.21, OPR.0.7.0.23 | 2026-12-09T18:30:36+00:00 audited |
| OPR.0.7.0.25 | 25-library-provenance | audited | OPR.0.7.0.2, OPR.0.7.0.6, OPR.0.7.0.24 | 2026-12-09T19:49:27+00:00 audited |
| OPR.0.7.0.26 | 26-own-ts-replacements | audited | OPR.0.7.0.25, OPR.0.7.0.6, OPR.0.7.0.23 | 2026-12-09T20:42:13+00:00 audited |
| OPR.0.7.0.28 | 28-r18-snapshot-local | audited | OPR.0.7.0.26, OPR.0.7.0.11 | 2026-12-10T00:05:21+00:00 audited |
| OPR.0.7.0.29 | 29-r19-ru-chph-pt-arh | audited | OPR.0.7.0.24, OPR.0.7.0.28 | 2026-12-10T01:45:02+00:00 audited |
| OPR.0.7.0.30 | 30-r21-ru-alkyl-insertion | audited | OPR.0.7.0.24, OPR.0.7.0.29 | 2026-12-10T21:08:22+00:00 audited |
| OPR.0.7.0.31 | 31-r22-ru-ch3-uma-check | audited | OPR.0.7.0.30, OPR.0.7.0.24 | 2026-12-11T00:31:24+00:00 audited |
| OPR.0.7.0.32 | 32-r23-ru-ch3-mode-character | audited | OPR.0.7.0.31 | 2026-12-11T01:03:08+00:00 audited |
| OPR.0.7.0.33 | 33-phase-g-gate-2 | audited | OPR.0.7.0.23, OPR.0.7.0.29, OPR.0.7.0.30, OPR.0.7.0.31, OPR.0.7.0.32 | 2026-12-11T05:03:37+00:00 audited |
| OPR.0.7.0.34 | 34-phase-g2-diagnosis | audited | OPR.0.7.0.33 | 2026-12-11T10:56:31+00:00 audited |
| OPR.0.7.0.35 | 35-phase-g2-measure | audited | OPR.0.7.0.34 | 2026-12-11T16:41:34+00:00 audited |
| OPR.0.7.0.36 | 36-r31-pd-relax-diagnosis | audited | OPR.0.7.0.35, OPR.0.7.0.33 | 2026-12-14T05:57:46+00:00 audited |
| OPR.0.7.0.37 | 37-r31-commercial-unsteered | audited | OPR.0.7.0.25, OPR.0.7.0.11, OPR.0.7.0.35 | 2026-12-14T07:54:30+00:00 audited |
| OPR.0.7.0.38 | 38-r32-panel-tooling | audited | OPR.0.7.0.35 | 2026-12-14T09:58:37+00:00 audited |
| OPR.0.7.0.39 | 39-r32-check-records | audited | OPR.0.7.0.38 | 2026-12-14T12:21:21+00:00 audited |
| OPR.0.7.0.40 | 40-r32-trajectories | audited | OPR.0.7.0.39 | 2026-12-14T13:29:26+00:00 audited |
| OPR.0.7.0.41 | 41-r32-scan-first-step | audited | OPR.0.7.0.38 | 2026-12-14T13:45:39+00:00 audited |
| OPR.0.7.0.42 | 42-r32-tier3-start | audited | OPR.0.7.0.40 | 2026-12-14T14:41:51+00:00 audited |
| OPR.0.7.0.43 | 43-r32-zoom-band | audited | OPR.0.7.0.40 | 2026-12-14T14:59:08+00:00 audited |
| OPR.0.7.0.44 | 44-r32-arn-fixtures-guard | audited | OPR.0.7.0.38 | 2026-12-14T21:23:45+00:00 audited |
| OPR.0.7.0.45 | 45-r32-relax-step-cap | audited | OPR.0.7.0.36, OPR.0.7.0.39, OPR.0.7.0.40, OPR.0.7.0.41 | 2026-12-14T17:05:40+00:00 audited |
| OPR.0.7.0.46 | 46-r32-panel-rerun | audited | OPR.0.7.0.37, OPR.0.7.0.38, OPR.0.7.0.41, OPR.0.7.0.42, OPR.0.7.0.43, OPR.0.7.0.44, OPR.0.7.0.45, OPR.0.7.0.48, OPR.0.7.0.49 | 2026-12-16T09:32:13+00:00 audited |
| OPR.0.7.0.47 | 47-r32-method-preview | audited | OPR.0.7.0.46 | 2026-12-17T03:55:00+00:00 audited |
| OPR.0.7.0.48 | 48-r37-backfill-comparisons | audited | OPR.0.7.0.37, OPR.0.7.0.38 | 2026-12-14T19:42:02+00:00 audited |
| OPR.0.7.0.49 | 49-r43-heldout-diag-tools | audited | OPR.0.7.0.38, OPR.0.7.0.44 | 2026-12-16T07:35:48+00:00 audited |
| OPR.0.7.0.50 | 50-r47-homescan-fixtures | audited | OPR.0.7.0.49 | 2026-12-17T06:25:11+00:00 audited |
| OPR.0.7.0.51 | 51-r48-version-pin | audited | OPR.0.7.0.50 | 2026-12-17T08:38:50+00:00 audited |
| OPR.0.7.0.3 | 03-priors-footprint-pin | superseded |  | 2026-12-07T22:53:03+00:00 compiled |
| OPR.0.7.0.5 | 05-metal-gate | superseded | OPR.0.7.0.3 | 2026-12-07T22:53:04+00:00 compiled |
| OPR.0.7.0.12 | 12-pd-panel | superseded | OPR.0.7.0.10, OPR.0.7.0.11, OPR.0.7.0.31, OPR.0.7.0.32, OPR.0.7.0.33 | 2026-12-07T23:50:34+00:00 compiled |
| OPR.0.7.0.13 | 13-ni-panel | superseded | OPR.0.7.0.12 | 2026-12-07T23:50:34+00:00 compiled |
| OPR.0.7.0.14 | 14-ptir-panel | superseded | OPR.0.7.0.13 | 2026-12-07T23:57:47+00:00 compiled |
| OPR.0.7.0.15 | 15-rh-panel | superseded | OPR.0.7.0.14 | 2026-12-07T23:57:48+00:00 compiled |
| OPR.0.7.0.16 | 16-ru-panel | superseded | OPR.0.7.0.15, OPR.0.7.0.20, OPR.0.7.0.33 | 2026-12-07T23:57:48+00:00 compiled |
| OPR.0.7.0.27 | 27-r17-ru-c7me-rotated | superseded | OPR.0.7.0.24 | 2026-12-09T21:19:47+00:00 compiled |
<!-- END HACF GENERATED: slice-table -->

## Gate outcomes

- 2026-12-08 Phase G (slice 10, record 219dcb7, audited PASS on the record): **0/5 PASS: stall point 1.** pd, ni, rh and ru FAIL `route_exit_1`; ptir FAIL `band:endpoints_same_graph`. Totals: wall_s=3795.908, grad_calls=33794, hess_calls=0 (`research/cores/v0.7.0/GATE.md`). No panel starts until TJ answers row qitem-20261208115134-22798aa99d5e9bba.
