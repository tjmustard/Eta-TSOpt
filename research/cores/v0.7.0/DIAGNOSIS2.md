# Phase G attempt 2: why four of the five gate runs failed (v0.7.0)

Read from the committed run records under `research/cores/v0.7.0/runs/`, `GATE2*.md`, the five gate-2 logs and TS's code at `3a3340e`. No calculator was called and nothing was rerun. This report reuses `DIAGNOSIS.md` (attempt 1) and cites it rather than re-deriving it. "kcal" is kcal/mol relative to band image 0; "reach" is the scan's `max_total_disp`; "|Δq|" is the length of the active-bond change from the relaxed reactant to the relaxed product, in Å.

## Summary for TJ

1. 1 of 5 passed (Pd); Ni, Pt and Rh ran every route stage and failed after tier 3, and Ru's band stopped on a calculator error before the route (Tier by tier; ru). [confidence: high; source: research/cores/v0.7.0/GATE2.md:2-6 @ 3a3340e]
2. Ni: the scan from the relaxed reactant was still climbing when it hit its 0.85 Å reach, 77% of the way to the product's bond lengths (ni). [confidence: medium; source: cmd R2]
3. Rh: the same stop, at 33% of the way (rh). [confidence: medium; source: cmd R2]
4. Pt: the scan's constrained relax failed by 0.2 Å, after 3 points, and the record does not say why, so no change is supported (ptir). [confidence: high; source: cmd R1; src/eta_tsopt/scan/bisection.py:447-453 @ 3a3340e]
5. In all four routed runs the guess-stage P-RFO did not converge, and it never followed a negative-curvature mode at a point with exactly one negative eigenvalue (Tier by tier). [confidence: medium; source: cmd R1; cmd R2]
6. Candidate for Ni and Rh: let the scan reach the product's active bond lengths (Candidate changes). [confidence: medium; source: cmd R2]
7. Ru: the band failed in an interior image during iteration 472, and not on the 3600 s timeout; the error text, the image and its geometry were not kept (ru). [confidence: high; source: cmd R3; src/eta_tsopt/calculators/xtb_cli.py:104 @ 3a3340e]
8. Ru candidate: rerun its band under this slice's record fix, which now keeps all three (ru; Candidate changes). [confidence: high; source: research/cores/v0.7.0/tools/band_guess.py @ 8d10cd0]
9. Each candidate costs one host job per family, about 14–25 min each at attempt 2's walls (Candidate changes). [confidence: medium; source: research/cores/v0.7.0/GATE2.md:3-6 @ 3a3340e]

## Tier by tier

Stop reasons as written in each `route/result.json` `diagnostics.escalations` entry (`reason`, then `detail` in brackets). [confidence: high; source: cmd R1; research/cores/v0.7.0/runs/pd_oa_arcl/H/route/result.json#diagnostics.escalations @ 3a3340e; research/cores/v0.7.0/runs/ni_oa_arcl/H/route/result.json#diagnostics.escalations @ 3a3340e; research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#diagnostics.escalations @ 3a3340e; research/cores/v0.7.0/runs/rh_52_re/H/route/result.json#diagnostics.escalations @ 3a3340e]

| family | 1.5 | 2:direct | guess | scan | 3 | ended |
|---|---|---|---|---|---|---|
| pd | `seed:no_prior` | `probe:probe_not_converged (relaxation_failed)` | `not_converged (max_steps)` | converged | not run | stage `scan`, `method_used` `scan_prfo`, converged; 2036 gradients, 52 Hessians |
| ni | `seed:no_prior` | `probe:probe_not_converged (relaxation_failed)` | `not_converged (max_steps)` | `scan:displacement_limit` | `not_converged (max_steps)` | tier 3, `lanczos_rfo`, not converged; 2589 / 34 |
| ptir | `seed:no_prior` | `probe:probe_not_converged (relaxation_failed)` | `not_converged (max_hessian_refreshes)` | `scan:relaxation_failed` | `not_converged (max_steps)` | tier 3, `lanczos_rfo`, not converged; 2866 / 34 |
| rh | `seed:no_prior` | `probe:probe_not_converged (relaxation_failed)` | `not_converged (max_steps)` | `scan:displacement_limit` | `not_converged (max_steps)` | tier 3, `lanczos_rfo`, not converged; 2745 / 34 |

The "ended" column is each file's `tier_used`, `method_used`, `converged`, `n_grad_calls` and `n_hess_calls`. [confidence: high; source: cmd R1; research/cores/v0.7.0/runs/pd_oa_arcl/H/route/result.json#method_used @ 3a3340e; research/cores/v0.7.0/runs/ni_oa_arcl/H/route/result.json#tier_used @ 3a3340e; research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#tier_used @ 3a3340e; research/cores/v0.7.0/runs/rh_52_re/H/route/result.json#tier_used @ 3a3340e]

The guess-stage P-RFO's followed eigenvalue was positive at every step taken from a point with exactly one negative eigenvalue: pd 4 of 4 (its last four), ni none had exactly one, ptir 18 of 18 (a 19th such point, its last, took no step), rh 3 of 3. This pairs `followed_eigenvalue` and `n_negative_eigenvalues` entry by entry. [confidence: medium; source: cmd R2; research/cores/v0.7.0/runs/pd_oa_arcl/H/route/result.json#diagnostics.guess.prfo @ 3a3340e; research/cores/v0.7.0/runs/ni_oa_arcl/H/route/result.json#diagnostics.guess.prfo @ 3a3340e; research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#diagnostics.guess.prfo @ 3a3340e; research/cores/v0.7.0/runs/rh_52_re/H/route/result.json#diagnostics.guess.prfo @ 3a3340e]
That is what P-RFO recorded, not a diagnosis of P-RFO; the record does not show why it followed that mode. [confidence: high; source: src/eta_tsopt/opt/prfo.py:283-287 @ 3a3340e]

What changed since attempt 1 (`DIAGNOSIS.md` per-run table; slice 23 added the `guess` and `scan` stages, slices 29 and 30 built the new Pt and Ru items, which slice 33 placed) [confidence: high; source: missions/release-0.7.0/slices/23-route-wiring/SPEC.md:9 @ 3a3340e; missions/release-0.7.0/slices/29-r19-ru-chph-pt-arh/SPEC.md:9 @ 3a3340e; missions/release-0.7.0/slices/30-r21-ru-alkyl-insertion/SPEC.md:9 @ 3a3340e; missions/release-0.7.0/slices/33-phase-g-gate-2/PROOF.md:14 @ 3a3340e]:
- pd: same band (relax 65/64, band 1784 gradients, same profile); attempt 1 went 1.5, 2:direct, 3 and failed; now the new scan stage converged and passed. [confidence: high; source: DIAGNOSIS.md#per-run-table @ 3a3340e; DIAGNOSIS.md#reproduce @ 3a3340e; cmd R1]
- ni: same band (101/57, 9002, the identical kcal profile); the two new stages ran and failed, then tier 3 as before. [confidence: high; source: DIAGNOSIS.md#per-run-table @ 3a3340e; DIAGNOSIS.md#c-ci-neb-band-non-convergence @ 3a3340e; cmd R1]
- ptir: new item `pt_oa_arh`; attempt 1's `pt_oa_sih` stopped before the band, this one routed to tier 3. [confidence: high; source: DIAGNOSIS.md#per-run-table @ 3a3340e; research/cores/v0.7.0/GATE2.md:4 @ 3a3340e]
- rh: same band (132/127, 5186); the new stages ran and failed, then tier 3 as before. [confidence: high; source: DIAGNOSIS.md#per-run-table @ 3a3340e; cmd R1]
- ru: new item `ru_ins_ch3`; attempt 1's `ru_22_form` routed to tier 3, this one stopped in the band. [confidence: high; source: DIAGNOSIS.md#per-run-table @ 3a3340e; research/cores/v0.7.0/GATE2.md:6 @ 3a3340e]

## ni

- Recorded: the scan came closest. It starts from the relaxed reactant with actives Cl0–C1 (1.738 → 2.704 Å) and C2–Ni12 (2.323 → 2.869 Å), |Δq| 1.109 Å; it stopped `displacement_limit` after 9 points with bracket `[0.7, null]` and its highest point at 0.8 Å, the last one under the 0.85 Å reach, so no maximum was bracketed. [confidence: high; source: cmd R2; research/cores/v0.7.0/runs/ni_oa_arcl/H/route/result.json#diagnostics.scan @ 3a3340e; src/eta_tsopt/router/universal.py:739 @ 3a3340e; src/eta_tsopt/scan/ridge.py:145-148 @ 3a3340e]
  The guess P-RFO ran its 100 steps with 3 to 7 negative eigenvalues at every step, never one. [confidence: high; source: cmd R1; research/cores/v0.7.0/runs/ni_oa_arcl/H/route/result.json#diagnostics.guess.prfo @ 3a3340e]
  The band did not converge (9002 gradients) and its guess is broken again: P13–H14 2.211 Å and P17–H18 3.965 Å, against 1.385/1.385 Å (r) and 1.378/1.384 Å (p), as attempt 1 found. [confidence: high; source: cmd R3; research/cores/v0.7.0/runs/ni_oa_arcl/H/band/guess.xyz:1-23 @ 3a3340e; DIAGNOSIS.md#c-ci-neb-band-non-convergence @ 3a3340e]
- Cause: (medium) the scan, which does not use the broken guess, ran out of reach while still climbing: 0.85 Å covers 77% of the 1.109 Å change. [confidence: medium; source: cmd R2; src/eta_tsopt/scan/bisection.py:101 @ 3a3340e]
- Candidate change for a third attempt: the route scan's `max_total_disp`, the package default 0.85 Å now, to the run's |Δq|, 1.11 Å; evidence: the open bracket at the limit above; refuted if, with that reach, the scan still brackets no maximum or its P-RFO from the bracket does not converge. [confidence: medium; source: cmd R2; src/eta_tsopt/scan/bisection.py:101 @ 3a3340e]

## ptir

- Recorded: the guess P-RFO came closest. It stopped `max_hessian_refreshes` after 77 steps and 33 refreshes at a point with exactly one negative eigenvalue, where it took no step; its last followed eigenvalue was +0.00022 Eh/Å² with mode overlap 1.000. [confidence: high; source: cmd R1; cmd R2; research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#diagnostics.guess.prfo @ 3a3340e]
  The scan (|Δq| 1.952 Å over H6–Pt12 forming, C0–H6 and C1–Pt12 breaking) stopped `relaxation_failed` after 3 points, bracket `[0.0, 0.2]`, best 0.1 Å. [confidence: high; source: cmd R2; research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#diagnostics.scan @ 3a3340e]
  The band converged (1838); its guess has H6–Pt12 1.763 Å (r 2.743, p 1.522) and C0–H6 1.140 Å (r 1.090, p 2.390), and the profile falls from 15.9 kcal (image 3) to 2.8 kcal (image 4). [confidence: high; source: cmd R1; cmd R2; research/cores/v0.7.0/runs/pt_oa_arh/H/band/band.json#image_energies_eh @ 3a3340e]
- Cause: (low) undetermined. The scan's constrained relax did not converge at 0.2 Å, and `relaxation_failed` covers both the relax's 200-step limit and a trust-radius collapse (`min_trust_radius`); the scan record does not keep which. [confidence: high; source: src/eta_tsopt/scan/bisection.py:440-453 @ 3a3340e; src/eta_tsopt/opt/minimize.py:315 @ 3a3340e; src/eta_tsopt/opt/minimize.py:352 @ 3a3340e]
- Candidate change for a third attempt: none supported by the record, because the inner relax's stop reason is not recorded; recording it in the scan record (`scan/bisection.py:447-453`) is what would decide between raising `max_relax_steps` (200) and something else. [confidence: high; source: research/cores/v0.7.0/runs/pt_oa_arh/H/route/result.json#diagnostics.scan @ 3a3340e]

## rh

- Recorded: the scan came closest. Four actives (C0–C12 forming 3.552 → 1.510 Å, H13–Rh27 and H26–Rh27 forming, C1–Rh27 breaking), |Δq| 2.555 Å; it stopped `displacement_limit` after 9 points with bracket `[0.7, null]` and its highest point at 0.8 Å. [confidence: high; source: cmd R2; research/cores/v0.7.0/runs/rh_52_re/H/route/result.json#diagnostics.scan @ 3a3340e]
  The guess P-RFO ran 100 steps (`max_steps`, 33 refreshes), had exactly one negative eigenvalue only at three steps (0-based 3–5), and its followed eigenvalue read 17802.6 and 17686.7 Eh/Å² at two of its last five steps against 0.95–1.14 at the others. [confidence: high; source: cmd R2; research/cores/v0.7.0/runs/rh_52_re/H/route/result.json#diagnostics.guess.prfo @ 3a3340e]
  The band converged (5186) and falls 34.5 kcal from image 4, the highest interior image, to image 5, as in attempt 1. [confidence: high; source: cmd R1; DIAGNOSIS.md#c-ci-neb-band-non-convergence @ 3a3340e]
- Cause: (medium) the scan ran out of reach while still climbing: 0.85 Å covers 33% of the 2.555 Å change. [confidence: medium; source: cmd R2; src/eta_tsopt/scan/bisection.py:101 @ 3a3340e]
- Candidate change for a third attempt: the route scan's `max_total_disp`, 0.85 Å now, to the run's |Δq|, 2.56 Å; evidence: the open bracket at the limit; refuted if, with that reach, the scan still brackets no maximum or its P-RFO from the bracket does not converge. [confidence: medium; source: cmd R2; src/eta_tsopt/scan/bisection.py:101 @ 3a3340e]

## ru

- Recorded: `band.json` `failure` is `calculator_error`, `converged` false, `n_grad_calls` 4241 = 2 + 9 × 471, so 471 full iterations of the 1000 allowed. [confidence: high; source: cmd R3; research/cores/v0.7.0/runs/ru_ins_ch3/H/band/band.json#n_grad_calls @ 3a3340e; src/eta_tsopt/opt/neb_idpp.py:686 @ 3a3340e; src/eta_tsopt/opt/neb_idpp.py:734 @ 3a3340e; research/cores/v0.7.0/tools/band_guess.py:116 @ 3a3340e]
  All 11 image energies are finite: 0, 74.6, 177.0, 525.2, 97.7, 433.8, 125.1, 98.8, 53.3, 30.5, −3.3 kcal; the highest is image 3, +525.2 kcal above r and +528.5 above p. [confidence: high; source: cmd R3; research/cores/v0.7.0/runs/ru_ins_ch3/H/band/band.json#image_energies_eh @ 3a3340e]
  Both ends relaxed and converged (130 and 188 gradients), and the run diff equals the declared E diff (forming C0–C7 and H3–Ru6, breaking Ru6–C7). [confidence: high; source: cmd R3; research/cores/v0.7.0/runs/ru_ins_ch3/H/band/band.json#relax_converged @ 3a3340e; tests/data/metal/ru_ins_ch3/H/fixture.json#expected_run_diff @ 3a3340e]
  The log's last lines before the stop are host-queue waits; the band printed nothing, then come the `RUN` line and `# exit: 0`. [confidence: high; source: log gate2-ru-20261211T034323Z.log:49-51]
- Not recorded: the exception's type and text, the failing image's row and its geometry, because `band_guess.py` kept only `stop_reason` as `failure` and never wrote `NEBResult.error`, `failing_image` or `failing_coords`. [confidence: high; source: research/cores/v0.7.0/tools/band_guess.py:116-122 @ 3a3340e; src/eta_tsopt/opt/neb_idpp.py:692-699 @ 3a3340e]
- Cause: (high for what is excluded; unknown among the rest) the error came from an interior image (rows 1–9) in iteration 472, since the end-point round completed and 4241 − 2 divides by 9. [confidence: high; source: cmd R3; src/eta_tsopt/opt/neb_idpp.py:907-918 @ 3a3340e]
  It was not xtb's 3600 s timeout, because the whole band tool ran 817.8 s. [confidence: high; source: research/cores/v0.7.0/runs/ru_ins_ch3/H/band/band.json#wall_s @ 3a3340e; src/eta_tsopt/calculators/xtb_cli.py:104 @ 3a3340e; src/eta_tsopt/cli.py:67 @ 3a3340e]
  The candidates the code leaves are: xtb exited non-zero (`xtb_cli.py:191`), wrote no energy or gradient file (`:199`), wrote unparsable output (`:201`), returned a non-finite value (`:203`), or could not be launched (`:188`). Each is decided by the error text, which the record fix now writes. [confidence: high; source: src/eta_tsopt/calculators/xtb_cli.py:184-203 @ 3a3340e]
  Whether the +525 kcal images are related cannot be decided from the record. [confidence: high; source: cmd R3]
- Candidate change for a third attempt: rerun Ru's band under the record fix (`band_guess.py` at `8d10cd0`), a rerun and not a fix; evidence: the error is unrecorded; it is refuted as useless only if the rerun's `band_error` is null (no error) or its text does not name one of the candidates above. [confidence: high; source: research/cores/v0.7.0/tools/band_guess.py @ 8d10cd0]

## Candidate changes

Candidates for TJ, not decisions. No count, family or PASS rule is touched. Cost is one host job per family at attempt 2's walls (band + route seconds), and the pd, ni and rh bands of attempt 2 replayed attempt 1's band records, so a rerun spends the band wall again. [confidence: medium; source: research/cores/v0.7.0/GATE2.md:3-6 @ 3a3340e; cmd R1]

| family | change | evidence | refuted by | rough cost |
|---|---|---|---|---|
| ni | route scan `max_total_disp` 0.85 → 1.11 Å (the run's \|Δq\|) | ni: `displacement_limit`, bracket `[0.7, null]` | scan still brackets no maximum, or its P-RFO does not converge | 1 job, about 855 s (band 274 + route 581) plus the extra scan points |
| ptir | none supported by the record; record the scan relax's stop reason first | ptir: `relaxation_failed` is ambiguous | n/a | 0 jobs |
| rh | route scan `max_total_disp` 0.85 → 2.56 Å (the run's \|Δq\|) | rh: `displacement_limit`, bracket `[0.7, null]` | as for ni | 1 job, about 1502 s (330 + 1172) plus the extra scan points |
| ru | rerun the band under the record fix (`8d10cd0`); a rerun to record, not a fix | ru: cause unrecorded | `band_error` null or naming none of the candidates | 1 job, about 818 s of band, plus the route if the band completes |

## Reproduce

Scratch scripts live outside the repository in the run-log directory's `diagnosis2/`; their sha256 sums are in this slice's `PROOF.md`. Each is pure-Python reading of committed JSON and XYZ, run from the project root; no calculator is constructed or called.

R1: `uv run --frozen python -I diagnosis2/r1_route.py` — each routed run's escalations, per-stage calls, P-RFO and scan records, band profile in kcal and the route's final energy against the band.
R2: `uv run --frozen python -I diagnosis2/r2_scan.py` — the scan actives' lengths in r, guess and p, |Δq| against the reach, and the P-RFO steps with exactly one negative eigenvalue.
R3: `uv run --frozen python -I diagnosis2/r3_ru.py` — Ru's band record against its fixture (iteration count, kcal profile vs both ends, run diff vs declared diff) and the Ni guess's P–H bonds.

Licence log: no third-party code, dataset or paper was read; only this project's own code and records (`PROOF.md`).
