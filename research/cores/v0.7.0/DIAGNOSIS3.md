# Why the constrained relaxation fails on Pd (2:direct and the scan), measured on three runs (v0.7.0, slice 36)

Read from the stored Pd records and from three small GFN2 host jobs on `pd_oa_arcl/Me`, `pd_oa_arbr/H` and `pd_oa_ari/H`. Form and claim rule follow `DIAGNOSIS.md` and `DIAGNOSIS2.md`, which are not re-derived. "gmax" is the largest projected Cartesian gradient component, Eh/Å, as `GeodesicMinimizer` computes it. No `src/` change.

## Summary for TJ

1. The limit hit is the minimiser's 200-step cap (`max_steps`), in all six failing relaxations (the 2:direct probe and the scan on each run), with gmax still above its threshold (Replays; Trace). [confidence: high; source: R3, R4]
2. Probe: gmax is 55-700 times its 7.35e-6 threshold at step 200, and it converges in 254-283 steps once the cap is 1000 (Variants). [confidence: high; source: R3]
3. Scan: gmax stalls 3.6-12.6 times above its 7.35e-5 threshold and converges in 209-268 steps with a 1000-step cap (Variants). [confidence: high; source: R3]
4. The gradient sits on free coordinates, none of them a frozen primitive: PH3 P-H bonds and H-P-H angles, aryl C-H bonds, and torsions through the frozen atoms (Pd, C1); each of the six top-5 lists holds such a torsion (Trace). [confidence: high; source: R2]
5. The frozen constraint is not the cause: with it kept, a 1000-step cap converges all six, and dropping it moves the energy by 1e-3 to 2.5e-2 Eh (Cause). [confidence: high; source: R3]
6. Raising the threshold or starting from an exact Hessian does not fix all six (Cause). [confidence: high; source: R3]
7. Proposed fix: `max_relax_steps` 200 -> 500, in the prober and the scanner; test and refutation in Proposed fix. [confidence: medium; source: R3]
8. Other facts: the guess's C-X is product-like; the second OA active is C-Pd breaking; `pd_re_arn` has an N-P active (Also seen). [confidence: high; source: R1]

## The record

Scan stop / `relax_stop_reason` / records / bracket; actives as atoms, `b` breaking or `f` forming, lengths in the reactant, guess and product. "x0" means the probe failed at its first pre-relaxation (1 + 200 gradients), "task" in a displaced task. The first 24 rows are the Pd panel with the committed `pd_oa_arcl/H` contrast last of them; then the held-out (a TS search ran) and the committed gate-2 and `measure-r28` routes (Ni, Pt, Rh). [confidence: high; source: R1; research/cores/v0.7.0/runs/pd_oa_arcl/H/route/result.json @ 9eee820; the other Pd runs: backup archive sha256 ecfbcb204fc0 (run records read from it)]

| run | 2:direct grad | scan stop / relax / rec / bracket | actives r/guess/p (Å) |
|---|---|---|---|
| pd_oa_arbr/CF3 | 201 x0 | not run | 0-1 b 1.93/2.84/3.02;2-15 b 2.42/2.64/2.95 |
| pd_oa_arbr/F | 201 x0 | relax_failed / max_steps / 6 / [0.3, 0.5] | 0-1 b 1.93/3.11/3.04;7-12 b 2.44/2.92/2.94 |
| pd_oa_arbr/H | 201 x0 | relax_failed / max_steps / 9 / [0.4, 0.475] | 0-1 b 1.94/3.16/3.05;6-12 b 2.47/2.75/2.93 |
| pd_oa_arbr/Me | 201 x0 | relax_failed / max_steps / 6 / [0.3, 0.5] | 0-1 b 1.94/3.18/3.05;7-15 b 2.46/2.74/2.94 |
| pd_oa_arbr/OMe | 201 x0 | relax_failed / max_steps / 6 / [0.3, 0.5] | 0-1 b 1.93/3.08/3.06;8-16 b 2.47/2.89/2.94 |
| pd_oa_arcl/CF3 | 201 x0 | relax_failed / max_steps / 6 / [0.3, 0.5] | 0-1 b 1.73/2.94/2.94;10-15 b 2.45/2.93/2.96 |
| pd_oa_arcl/F | 201 x0 | converged / None / 9 / [0.475, 0.55] | 0-1 b 1.74/3.04/2.94;7-12 b 2.43/2.80/2.96 |
| pd_oa_arcl/Me | 201 x0 | relax_failed / max_steps / 7 / [0.4, 0.6] | 0-1 b 1.74/3.05/2.95;7-15 b 2.44/2.65/2.96 |
| pd_oa_arcl/OMe | 201 x0 | relax_failed / max_steps / 7 / [0.4, 0.6] | 0-1 b 1.74/3.05/2.95;8-16 b 2.44/2.64/2.96 |
| pd_oa_ari/CF3 | 201 x0 | relax_failed / max_steps / 1 / [None, None] | 0-1 b 2.16/3.40/3.18;10-15 b 2.37/2.76/2.94 |
| pd_oa_ari/F | 201 x0 | relax_failed / max_steps / 5 / [0.2, 0.4] | 0-1 b 2.17/3.05/3.19;7-12 b 2.47/2.95/2.94 |
| pd_oa_ari/H | 558 task | relax_failed / max_steps / 5 / [0.2, 0.4] | 0-1 b 2.18/3.35/3.20;6-12 b 2.52/2.82/2.93 |
| pd_oa_ari/Me | 201 x0 | relax_failed / max_steps / 5 / [0.2, 0.4] | 0-1 b 2.17/3.42/3.20;7-15 b 2.45/2.75/2.94 |
| pd_oa_ari/OMe | 354 task | relax_failed / max_steps / 5 / [0.2, 0.4] | 0-1 b 2.17/3.44/3.22;8-16 b 2.53/2.83/2.94 |
| pd_re_arar/CF3 | 201 x0 | converged / None / 9 / [0.4, 0.475] | 0-10 f 2.91/2.96/2.44;1-20 f 2.52/2.79/1.48;0-20 b 2.01/2.00/2.71 |
| pd_re_arar/F | 201 x0 | converged / None / 9 / [0.4, 0.475] | 0-2 f 3.04/3.01/2.48;1-17 f 2.52/2.61/1.49;0-17 b 2.01/2.00/2.64 |
| pd_re_arar/H | 201 x0 | converged / None / 9 / [0.4, 0.475] | 0-2 f 3.06/3.01/2.49;1-17 f 2.54/2.61/1.49;0-17 b 2.01/2.01/2.64 |
| pd_re_arar/OMe | 201 x0 | relax_failed / max_steps / 7 / [0.4, 0.6] | 0-2 f 2.94/2.90/2.47;1-21 f 2.56/2.66/1.48;0-21 b 2.01/2.00/2.74 |
| pd_re_arn/CF3 | 201 x0 | disp_limit / None / 9 / [0.7, None] | 0-2 f 2.89/3.01/2.51;1-15 f 2.96/2.76/1.38;0-15 b 2.03/2.02/3.18;15-18 b 2.26/3.11/3.48 |
| pd_re_arn/F | 201 x0 | relax_failed / max_steps / 1 / [None, None] | 0-2 f 2.99/3.00/2.46;1-12 f 2.76/2.93/1.39;0-12 b 2.03/2.05/3.16 |
| pd_re_arn/H | 201 x0 | disp_limit / None / 9 / [0.7, None] | 1-12 f 2.98/3.15/1.39;0-12 b 2.05/2.07/3.19;12-15 b 2.14/2.09/3.50 |
| pd_re_arn/Me | 372 task | disp_limit / None / 9 / [0.7, None] | 1-15 f 2.99/2.12/1.39;0-15 b 2.05/2.00/3.20;15-18 b 2.14/3.08/2.96 |
| pd_re_arn/OMe | 201 x0 | relax_failed / max_steps / 1 / [None, None] | 1-16 f 3.01/1.16/1.39;0-16 b 2.05/2.50/3.23;16-19 b 2.14/3.49/3.54 |
| pd_oa_arcl/H (contrast) | 644 task | converged / None / 9 / [0.475, 0.55] | 0-1 b 1.74/3.01/2.95;6-12 b 2.46/2.84/2.96 |
| heldout/pd | 626 task | not run | 0-1 b 1.74/2.17/2.92;2-11 b 2.38/2.88/2.61 |
| ni_oa_arcl/H | 201 x0 | disp_limit / None / 9 / [0.7, None] | 0-1 b 1.74/1.72/2.70;2-12 b 2.32/3.45/2.87 |
| pt_oa_arh/H | 201 x0 | relax_failed / None / 3 / [0.0, 0.2] | 6-12 f 2.74/1.76/1.52;0-6 b 1.09/1.14/2.39;1-12 b 2.14/2.94/2.94 |
| rh_52_re/H | 201 x0 | disp_limit / None / 9 / [0.7, None] | 0-12 f 3.55/2.61/1.51;13-27 f 2.61/2.53/1.84;26-27 f 2.41/2.06/1.68;1-27 b 2.54/3.22/3.66 |
| measure-r28/ni-reach | 201 x0 | disp_limit / None / 12 / [0.9999999999999999, None] | n/a |
| measure-r28/rh-reach | 201 x0 | converged / None / 18 / [1.25, 1.2999999999999998] | n/a |

Outside Pd the same 2:direct signature (201 gradients, probe stopped at x0) appears in all three committed gate-2 routes (Ni, Pt, Rh) and both `measure-r28` routes. The scan stops `relaxation_failed` only for Pt (3 records, bracket [0, 0.2], recorded before slice 35 added `relax_stop_reason`); Ni and Rh stop `displacement_limit` or converge. [confidence: high; source: R1]

## Replays

Each replay called the public constructors as the router did; every figure equals the record. [confidence: high; source: R3, R4]
- `pd_oa_arcl/Me`: probe 201 gradients, `probe_not_converged` (failed at x0); scan 953 gradients, `relaxation_failed`/`max_steps`, 7 records, bracket [0.4, 0.6]. MATCH. Attempt 1 exited 1 on a scratch-script bug after the probe replay; attempt 2 resumed.
- `pd_oa_arbr/H`: probe 201, failed at x0; scan 1128 gradients, `max_steps`, 9 records, [0.4, 0.475]. MATCH.
- `pd_oa_ari/H`: probe 558 gradients, failed in relaxation call index 3 (the third displaced task, after the x0 pre-relaxation); scan 610 gradients, `max_steps`, 5 records, [0.2, 0.4]. MATCH.

## Trace

V0 of each failing relaxation, from the stored evaluations; the trust radius and rejected count re-derived from them equal the recorded ones in all six. Ratio is gmax at trial 200 over trial 100 (below 0.5 falling, 0.5-2 stalled, above 2 rising). The top primitive is the free projected internal gradient (`u_r @ free @ g_free`) with the largest magnitude; no top-5 primitive is a frozen one. [confidence: high; source: R2]

| relaxation | first | min @trial | last | g200/g100 | reading | atom at gmax | top primitive (value Eh/Å) |
|---|---|---|---|---|---|---|---|
| pd_oa_arcl/Me probe | 4.39e-03 | 3.45e-04 @199 | 4.01e-04 | 0.08 | still falling | H22 PH3-H | bond 20-22 (4.7e-04) |
| pd_oa_arcl/Me scan | 3.28e-02 | 7.77e-05 @176 | 2.62e-04 | 0.97 | stalled | H18 PH3-H | angle 18-16-19 (-3.9e-04) |
| pd_oa_arbr/H probe | 5.10e-03 | 8.32e-04 @192 | 9.29e-04 | 0.18 | still falling | H15 PH3-H | dihedral 1-2-3-8 (-1.2e-03) |
| pd_oa_arbr/H scan | 7.41e-03 | 9.58e-05 @110 | 2.82e-04 | 0.80 | stalled | C4 substrate/substituent | bond 3-8 (-2.5e-04) |
| pd_oa_ari/H probe | 1.62e-02 | 3.33e-05 @105 | 5.14e-03 | 135.49 | rising | C3 substrate/substituent | bond 5-10 (2.6e-03) |
| pd_oa_ari/H scan | 2.93e-02 | 3.14e-04 @127 | 9.28e-04 | 1.06 | stalled | H16 PH3-H | bond 13-16 (-8.9e-04) |

Top-5 free projected internal gradients per relaxation, largest first: type, atoms, value (Eh/Å), then flags F = involves a frozen atom (an active's atom, so a torsion through Pd or C1), H = a PH3 hydrogen, S = a substrate or substituent atom (Pd, P and PH3 H excluded). [confidence: high; source: R2]
- pd_oa_arcl_Me probe: bond 20-22 (+4.7e-04; H); dihedral 15-1-2-3 (-3.5e-04; FS); dihedral 7-1-15-20 (-2.8e-04; FS); dihedral 15-1-7-6 (+2.5e-04; FS); dihedral 15-1-2-8 (-2.4e-04; FS)
- pd_oa_arcl_Me scan: angle 18-16-19 (-3.9e-04; H); angle 17-16-18 (+3.6e-04; H); dihedral 0-15-16-18 (+2.2e-04; FHS); bond 16-17 (+1.9e-04; H); bond 2-8 (+1.8e-04; S)
- pd_oa_arbr_H probe: dihedral 1-2-3-8 (-1.2e-03; FS); bond 6-11 (+1.1e-03; FS); bond 2-7 (-9.0e-04; S); angle 6-5-10 (-8.4e-04; FS); angle 15-13-16 (-8.2e-04; H)
- pd_oa_arbr_H scan: bond 3-8 (-2.5e-04; S); bond 17-19 (-2.1e-04; H); bond 3-4 (-1.5e-04; S); dihedral 1-2-3-8 (-1.3e-04; FS); bond 2-3 (+1.2e-04; S)
- pd_oa_ari_H probe: bond 5-10 (+2.6e-03; S); bond 3-8 (+2.6e-03; S); dihedral 10-5-6-1 (-2.6e-03; FS); bond 6-11 (-2.5e-03; FS); dihedral 12-1-6-5 (+2.4e-03; FS)
- pd_oa_ari_H scan: bond 13-16 (-8.9e-04; H); bond 17-19 (+5.4e-04; H); dihedral 13-12-17-19 (-4.3e-04; FH); dihedral 0-12-17-19 (-3.9e-04; FHS); bond 13-14 (+3.3e-04; H)
- Every one of the six lists holds at least one torsion through a frozen atom (1-4 of its five); none holds a frozen primitive, which the projection removes by construction. [confidence: high; source: R2]

- The 2:direct probe on `pd_oa_ari/H` is "rising" because its last accepted step lands on a spike (gmax 3.3e-5 at trial 105, 5.1e-3 at 200, with 10 backtransform fallbacks); it still converges in 277 steps under a 1000 cap. [confidence: high; source: R2, R3]
- The atom holding gmax is a PH3 hydrogen in 4 of 6 relaxations and a ring carbon in the other 2; the top primitive is a PH3 P-H bond or H-P-H angle for the Cl probe, Cl scan and I scan, and an aryl C-H bond or ring dihedral for the Br probe, Br scan and I probe. [confidence: medium; source: R2]

## Variants

V0 as shipped; V1 `max_steps` 1000; V2 `fmax` x10 (probe 7.35e-5, scan 7.35e-4); V3 probe `fmax` 7.35e-4; V4 `initial_hessian="exact"` (one Hessian); V5 no frozen primitives, `max_steps` 1000. Every other limit is V0's: trust 0.15 and floor 1e-10 Å, identity Hessian with BFGS updates. dE is the final energy minus V0's. No V6 was run. The three jobs spent 3035, 2976 and 2554 gradients and 2 Hessians each (budget 8000 / 7). [confidence: high; source: R3, R4]

| relaxation | var | outcome | steps | grad | gmax | dE vs V0 (Eh) | rej | trust | fallb | frozen dev |
|---|---|---|---|---|---|---|---|---|---|---|
| pd_oa_arcl/Me probe | V0 | max_steps | 200 | 201 | 4.0e-04 | 0 | 0 | 0.075 | 5 | 9e-16 |
| pd_oa_arcl/Me probe | V1 | converged | 283 | 284+0H | 6.4e-06 | -3.5e-05 | 7 | 0.00886 | 5 | 9e-09 |
| pd_oa_arcl/Me probe | V2 | max_steps | 200 | 201+0H | 4.0e-04 | 0.0e+00 | 0 | 0.075 | 5 | 9e-16 |
| pd_oa_arcl/Me probe | V3 | converged | 172 | 173+0H | 7.1e-04 | 1.3e-04 | 0 | 0.15 | 5 | 9e-16 |
| pd_oa_arcl/Me probe | V4 | max_steps | 200 | 200+1H | 2.7e-04 | -3.3e-05 | 11 | 0.15 | 0 | 7e-09 |
| pd_oa_arcl/Me probe | V5 | converged | 380 | 381+0H | 5.8e-06 | -3.0e-03 | 8 | 0.00964 | 34 | 0e+00 |
| pd_oa_arcl/Me scan | V0 | max_steps | 200 | 201 | 2.6e-04 | 0 | 3 | 0.15 | 0 | 1e-08 |
| pd_oa_arcl/Me scan | V1 | converged | 227 | 228+0H | 6.4e-05 | -2.6e-05 | 7 | 0.0134 | 0 | 1e-08 |
| pd_oa_arcl/Me scan | V2 | converged | 94 | 95+0H | 7.2e-04 | 3.0e-04 | 1 | 0.15 | 0 | 9e-16 |
| pd_oa_arcl/Me scan | V4 | converged | 137 | 137+1H | 6.5e-05 | 3.2e-05 | 15 | 0.075 | 0 | 9e-09 |
| pd_oa_arcl/Me scan | V5 | converged | 181 | 182+0H | 4.2e-05 | -2.5e-02 | 3 | 0.0125 | 0 | 0e+00 |
| pd_oa_arbr/H probe | V0 | max_steps | 200 | 201 | 9.3e-04 | 0 | 1 | 0.15 | 0 | 9e-16 |
| pd_oa_arbr/H probe | V1 | converged | 254 | 255+0H | 4.9e-06 | -1.2e-04 | 1 | 0.15 | 0 | 1e-08 |
| pd_oa_arbr/H probe | V2 | max_steps | 200 | 201+0H | 9.3e-04 | 0.0e+00 | 1 | 0.15 | 0 | 9e-16 |
| pd_oa_arbr/H probe | V3 | max_steps | 200 | 201+0H | 9.3e-04 | 0.0e+00 | 1 | 0.15 | 0 | 9e-16 |
| pd_oa_arbr/H probe | V4 | max_steps | 200 | 200+1H | 1.2e-03 | -3.4e-05 | 18 | 0.15 | 0 | 4e-09 |
| pd_oa_arbr/H probe | V5 | converged | 262 | 263+0H | 3.5e-06 | -1.2e-03 | 0 | 0.15 | 0 | 0e+00 |
| pd_oa_arbr/H scan | V0 | max_steps | 200 | 201 | 2.8e-04 | 0 | 9 | 0.075 | 0 | 1e-08 |
| pd_oa_arbr/H scan | V1 | converged | 209 | 210+0H | 6.2e-05 | -3.6e-06 | 9 | 0.075 | 0 | 1e-08 |
| pd_oa_arbr/H scan | V2 | converged | 10 | 11+0H | 6.6e-04 | 4.9e-04 | 1 | 0.0129 | 0 | 4e-16 |
| pd_oa_arbr/H scan | V4 | converged | 123 | 123+1H | 6.2e-05 | -7.1e-06 | 17 | 0.0148 | 0 | 4e-16 |
| pd_oa_arbr/H scan | V5 | converged | 182 | 183+0H | 6.5e-05 | -1.9e-02 | 1 | 0.15 | 0 | 0e+00 |
| pd_oa_ari/H probe | V0 | max_steps | 200 | 201 | 5.1e-03 | 0 | 1 | 0.15 | 10 | 9e-09 |
| pd_oa_ari/H probe | V1 | converged | 277 | 278+0H | 5.2e-06 | -3.1e-04 | 1 | 0.15 | 12 | 1e-08 |
| pd_oa_ari/H probe | V2 | converged | 79 | 80+0H | 6.4e-05 | 1.7e-02 | 1 | 0.0478 | 0 | 9e-09 |
| pd_oa_ari/H probe | V3 | converged | 12 | 13+0H | 7.0e-04 | 1.7e-02 | 1 | 0.0239 | 0 | 9e-16 |
| pd_oa_ari/H probe | V4 | max_steps | 200 | 200+1H | 1.4e-02 | 1.3e-02 | 5 | 0.00469 | 6 | 5e-09 |
| pd_oa_ari/H probe | V5 | converged | 207 | 208+0H | 3.4e-06 | -1.1e-03 | 2 | 0.15 | 0 | 0e+00 |
| pd_oa_ari/H scan | V0 | max_steps | 200 | 201 | 9.3e-04 | 0 | 5 | 0.15 | 0 | 9e-16 |
| pd_oa_ari/H scan | V1 | converged | 268 | 269+0H | 6.7e-05 | -1.4e-04 | 14 | 0.0789 | 0 | 9e-16 |
| pd_oa_ari/H scan | V2 | converged | 42 | 43+0H | 6.0e-04 | 9.5e-04 | 1 | 0.0495 | 0 | 9e-16 |
| pd_oa_ari/H scan | V4 | converged | 123 | 123+1H | 7.1e-05 | -1.4e-04 | 8 | 0.116 | 0 | 9e-16 |
| pd_oa_ari/H scan | V5 | converged | 171 | 172+0H | 7.1e-05 | -2.0e-02 | 2 | 0.128 | 0 | 0e+00 |

## Cause

- **Probe:** the 200-step cap. V1 converges all three (283, 254, 277 steps) on the same path as V0 for its first 200 steps; V2, V3 and V4 do not converge Cl and Br in 200 (V3 converges Cl at gmax 7.1e-4, 97 times the shipped threshold). [confidence: high; source: R3]
- **Scan:** the same cap. V1 converges all three (227, 209, 268 steps); V2, V4 and V5 also converge them. [confidence: high; source: R3]
- **Constraint:** not the cause, since V1 converges with the constraint on; V5 converges too but moves the energy by 1e-3 to 2.5e-2 Eh below V0, off the constrained surface. [confidence: high; source: R3]
- **Halides differ:** I's probe has backtransform fallbacks and converges under V2 and V3 (79 and 12 steps) where Cl and Br do not; V4 (exact Hessian) fails every probe. Only the first failing relaxation of each stage was varied. [confidence: medium; source: R2, R3]

## Proposed fix

One setting, in the two places that carry it: `max_relax_steps` default 200 -> 500 in `Subspace2NProber.__init__` (src/eta_tsopt/probe/subspace_2n.py:439) and `BracketedBisectionScanner.__init__` (src/eta_tsopt/scan/bisection.py:106). The most any of the six needed was 283 steps. The path is deterministic, so a cap of 500 converges the same six as V1. [confidence: high; source: R3; src/eta_tsopt/probe/subspace_2n.py:439 @ 9eee820; src/eta_tsopt/scan/bisection.py:106 @ 9eee820]
- **Test (fails at `30dbd2b`, passes with the fix):** a unit test in `test_subspace_2n.py` and `test_bisection_scanner.py` asserting `inspect.signature(Subspace2NProber.__init__).parameters["max_relax_steps"].default == 500` and the same for `BracketedBisectionScanner.__init__`. It needs no calculator and no diagnostics key (the probe's diagnostics have none), so the fix is the two defaults only. It pins the value and cannot prove convergence: a soft-mode `ChainCalculator` (`tests/unit/probe_surfaces.py`) gave no clean >200-step case (R6). [confidence: high; source: R6; src/eta_tsopt/probe/subspace_2n.py:439 @ 9eee820; src/eta_tsopt/scan/bisection.py:106 @ 9eee820]
- **GFN2 acceptance for the fix slice:** the six relaxations converge in a replay under the fix, and on the three runs 2:direct passes x0 and its tasks and the scan does not stop `relaxation_failed`. [confidence: high; source: R3]
- **Refuted if:** any of the six does not converge under the fix, or a displaced probe task or a later scan point needs more than 500 steps; only the first failing relaxation per stage was replayed, so those are untested. [confidence: low; source: R3]
- **Interaction:** TJ's decision 5 (initial scan step by mass) changes which points the scan relaxes; decision 7 (adaptive band images) changes the guess, hence the x0 of 2:direct; decision 6 touches neither. Named only. [confidence: low; source: R1]

## Also seen

- The guess's C-X is product-like: Cl 3.05 against 2.95 Å in the product, Br 3.16 against 3.05, I 3.35 against 3.20 (`pd_oa_arcl/Me`, `arbr/H`, `ari/H`). [confidence: high; source: R1]
- The second OA active is C(ortho)-Pd breaking (e.g. atoms 7-15 in `arcl/Me`, 2.44 Å in the reactant, 2.96 in the product), not the slice-12 golden C-Pd forming and X-Pd forming. [confidence: high; source: R1, R2]
- `pd_re_arn` carries an N-P active (`pd_re_arn/H` 12-15 breaking, 2.14 -> 3.50 Å; TJ's decision 8). [confidence: high; source: R1]
- The 2:direct probe fails at x0 with exactly 201 gradients in 20 of 24 Pd runs and in every committed gate-2 route. [confidence: high; source: R1]

## Reproduce

Scratch scripts live in the host scratch directory `diagnosis3/` and are not committed. Each reader runs with `uv run --frozen python -I`, no calculator (`read_record.py` takes the project root as its one argument); only R4 calls GFN2.
- **R1** `read_record.py` (264d6db08a68): `R1_record.md`. **R2** `read_trace.py` (a24a86f59083), per run and stage: `R2_*.json`. **R3** `read_variants.py` (f10f763bcfb2): `R3_*.md`. **R6** `feas.py` (f80f26607eb5). **R7** `make_tables.py` (204213efaa1e); **R8** `build_report.py`, which assembled this file.
- **R4** `diag3.py` (2d3bf8260c02), host jobs `ts-v070-diag3-pd_oa_arcl-Me` (exit 1, then 0), `ts-v070-diag3-pd_oa_arbr-H` (0), `ts-v070-diag3-pd_oa_ari-H` (0); inputs pinned by sha256 in `inputs.sha256`.
- **Licence log:** no third-party source was read; GFN2 ran as the xtb 6.8.0 binary, and numpy and the project's own package were imported, not read (2026-12-14).
