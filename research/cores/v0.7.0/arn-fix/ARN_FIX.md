# ARN_FIX - the pd_re_arn placement and the relax-graph guard (OPR.0.7.0.44)

Shortest N-P distance (A) per candidate and substituent, in the run end points and after the GFN2 relax
(`GeodesicMinimizer`, `FMAX_PHYSICAL`; `band_guess`'s relax). Guard: C8 scope.

## Candidate 1 (n_tilt 15 deg, p_tilt 0 deg)

| sub | r_run | r_relaxed | p_run | p_relaxed | guard r | guard p | grads r/p |
|---|---|---|---|---|---|---|---|
| H | 3.36 | 2.14 | 4.42 | 3.50 | changed | ok | 129/61 |
| Me | 3.36 | 2.15 | 4.21 | 2.96 | changed | ok | 104/91 |
| OMe | 3.36 | 2.22 | 4.42 | 3.54 | changed | ok | 201/72 |
| F | 3.36 | 2.97 | 4.21 | 3.13 | ok | ok | 53/103 |
| CF3 | 3.36 | 2.15 | 4.21 | 3.48 | changed | ok | 139/86 |

GUARD pd_re_arn/H end=r changed formed=12-15:N-P broken=-
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r changed formed=16-19:N-P broken=-
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r ok
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/CF3 end=p ok

Candidate 1: not all ends ok.

## Candidate 2 (n_tilt 20 deg, p_tilt 10 deg)

| sub | r_run | r_relaxed | p_run | p_relaxed | guard r | guard p | grads r/p |
|---|---|---|---|---|---|---|---|
| H | 3.66 | 2.14 | 4.42 | 3.50 | changed | ok | 146/61 |
| Me | 3.66 | 2.15 | 4.21 | 2.96 | changed | ok | 114/91 |
| OMe | 3.66 | 2.14 | 4.42 | 3.54 | changed | ok | 151/72 |
| F | 3.66 | 2.14 | 4.21 | 3.13 | changed | ok | 115/103 |
| CF3 | 3.66 | 2.15 | 4.21 | 3.48 | changed | ok | 122/86 |

GUARD pd_re_arn/H end=r changed formed=12-15:N-P broken=-
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r changed formed=16-19:N-P broken=-
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r changed formed=12-15:N-P broken=-
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/CF3 end=p ok

Candidate 2: not all ends ok.

## Candidate 3 (n_tilt 22 deg, p_tilt 10 deg)

| sub | r_run | r_relaxed | p_run | p_relaxed | guard r | guard p | grads r/p |
|---|---|---|---|---|---|---|---|
| H | 3.70 | 2.14 | 4.42 | 3.50 | changed | ok | 126/61 |
| Me | 3.70 | 2.16 | 4.21 | 2.96 | changed | ok | 100/91 |
| OMe | 3.70 | 2.99 | 4.42 | 3.54 | ok | ok | 201/72 |
| F | 3.70 | 2.95 | 4.21 | 3.13 | ok | ok | 64/103 |
| CF3 | 3.70 | 2.15 | 4.21 | 3.48 | changed | ok | 134/86 |

GUARD pd_re_arn/H end=r changed formed=12-15:N-P broken=-
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r ok
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r ok
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r changed formed=15-18:N-P broken=-
GUARD pd_re_arn/CF3 end=p ok

Candidate 3: not all ends ok.

## Result

The candidate placements were generator parameters (`n_tilt`: the N-Pd direction turned toward Ar in the coordination plane; `p_tilt`: the cis PH3 turned away from N). They are not committed, because no candidate passed. Candidate 1 and 3 each left `OMe` `r` unconverged at the 201-gradient cap (candidate 3's guard line for it is `ok`, N-P 2.99 A, from an unconverged end).

No candidate passed: nothing of item 3 is committed.

Host job `ts-v070-slice44-arn`: wall 1232 s; gradient calls are in the tables (r/p per substituent).

# R40: the donor job (pyrrol-1-yl, then acetamidate)

Declared in `missions/release-0.7.0/slices/44-r32-arn-fixtures-guard/ACCEPTANCE-DECLARED.md` before the job.
Shortest N-P distance (A) in the run end points and after the GFN2 relax (`GeodesicMinimizer`, `FMAX_PHYSICAL`, step cap 200,
so 201 gradient calls is the cap). `conv r/p`: `yes` converged, `cap` stopped at the cap. Guard: C8 scope.

## Donor pyrrolyl

| sub | N-P r_run | N-P r_relaxed | N-P p_run | N-P p_relaxed | guard r | guard p | conv r/p | grads r/p |
|---|---|---|---|---|---|---|---|---|
| H | 3.00 | 3.22 | 4.31 | 3.51 | ok | ok | yes/yes | 68/125 |
| Me | 3.00 | 2.87 | 4.31 | 3.74 | ok | ok | yes/yes | 137/183 |
| OMe | 3.00 | 2.80 | 4.31 | 3.73 | ok | ok | yes/cap | 109/201 |
| F | 3.00 | 3.22 | 4.31 | 3.62 | ok | ok | yes/cap | 81/201 |
| CF3 | 3.00 | 2.87 | 4.31 | 3.63 | ok | ok | yes/yes | 133/172 |

GUARD pd_re_arn/H end=r ok
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r ok
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r ok
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r ok
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r ok
GUARD pd_re_arn/CF3 end=p ok

Verdict pyrrolyl (3a):
1. converges: FAIL at the cap: OMe:p, F:p
2. C8 guard: pass
pyrrolyl: does not pass.

## Donor acetamidate

| sub | N-P r_run | N-P r_relaxed | N-P p_run | N-P p_relaxed | guard r | guard p | conv r/p | grads r/p | Pd-O r/p |
|---|---|---|---|---|---|---|---|---|---|
| H | 3.00 | 3.14 | 4.31 | 4.43 | changed | ok | yes/cap | 80/201 | 3.07 (no bond) / 2.55 (no bond) |
| Me | 3.00 | 3.13 | 4.31 | 4.20 | changed | ok | cap/cap | 201/201 | 3.01 (no bond) / 2.54 (no bond) |
| OMe | 3.00 | 3.08 | 4.31 | 3.81 | changed | ok | cap/yes | 201/140 | 2.77 (no bond) / 2.54 (no bond) |
| F | 3.00 | 3.13 | 4.31 | 3.85 | changed | ok | yes/yes | 172/158 | 3.07 (no bond) / 2.54 (no bond) |
| CF3 | 3.00 | 3.08 | 4.31 | 4.18 | ok | ok | yes/yes | 75/151 | 2.72 (no bond) / 2.53 (no bond) |

GUARD pd_re_arn/H end=r changed formed=14-20:O-P broken=-
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r changed formed=17-23:O-P broken=-
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r changed formed=18-24:O-P broken=-
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r changed formed=14-20:O-P broken=-
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r ok
GUARD pd_re_arn/CF3 end=p ok

Verdict acetamidate (3a):
1. converges: FAIL at the cap: H:p, Me:r, Me:p, OMe:r
2. C8 guard: FAIL changed: H:r, Me:r, OMe:r, F:r
3. no Pd-O bond: pass
acetamidate: does not pass.

## Result of the donor job

Adopted donor: none: stop for TJ.

Minimiser step cap: `max_steps=200` (the `GeodesicMinimizer` default `band_guess.py` uses), so 201 gradient calls is a stop at the cap.

Host job `ts-v070-slice44-donor`: wall 1815.7 s (cap 2400 s), 20 relaxes (cap 20); gradient calls per end are in the tables.

# R41: pyrrolyl, end-relax cap 500

Declared in `missions/release-0.7.0/slices/44-r32-arn-fixtures-guard/ACCEPTANCE-DECLARED-R41.md` before the job.
End relax: `GeodesicMinimizer`, `FMAX_PHYSICAL`, `max_steps=END_RELAX_MAX_STEPS` (500),
so 501 gradient calls is the cap. `conv r/p`: `yes` converged, `cap` stopped at the cap. Guard: C8 scope.

## Donor pyrrolyl, end-relax cap 500 (R41)

| sub | N-P r_run | N-P r_relaxed | N-P p_run | N-P p_relaxed | guard r | guard p | conv r/p | grads r/p |
|---|---|---|---|---|---|---|---|---|
| H | 3.00 | 3.22 | 4.31 | 3.51 | ok | ok | yes/yes | 68/125 |
| Me | 3.00 | 2.87 | 4.31 | 3.74 | ok | ok | yes/yes | 137/183 |
| OMe | 3.00 | 2.80 | 4.31 | 3.74 | ok | ok | yes/yes | 109/214 |
| F | 3.00 | 3.22 | 4.31 | 3.61 | ok | ok | yes/yes | 81/204 |
| CF3 | 3.00 | 2.87 | 4.31 | 3.63 | ok | ok | yes/yes | 133/172 |

GUARD pd_re_arn/H end=r ok
GUARD pd_re_arn/H end=p ok
GUARD pd_re_arn/Me end=r ok
GUARD pd_re_arn/Me end=p ok
GUARD pd_re_arn/OMe end=r ok
GUARD pd_re_arn/OMe end=p ok
GUARD pd_re_arn/F end=r ok
GUARD pd_re_arn/F end=p ok
GUARD pd_re_arn/CF3 end=r ok
GUARD pd_re_arn/CF3 end=p ok

Verdict (3b):
1. all 10 ends converge: pass
2. C8 guard ok at all 10 ends: pass
3. OMe p and F p reach the declared product graph: pass

- OMe p: 214 gradient calls, converged yes, declared product graph reached, C(ipso)-N 1.415 A, shortest Pd-N 2.783 A.
- F p: 204 gradient calls, converged yes, declared product graph reached, C(ipso)-N 1.412 A, shortest Pd-N 2.743 A.

Unaffected check (the 8 ends that converged under 200 in the R40 job; not part of the pass rule):

| end | grads R40 | grads now | max abs coordinate diff (A) |
|---|---|---|---|
| H r | 68 | 68 | 0.00e+00 |
| H p | 125 | 125 | 0.00e+00 |
| Me r | 137 | 137 | 0.00e+00 |
| Me p | 183 | 183 | 0.00e+00 |
| OMe r | 109 | 109 | 0.00e+00 |
| F r | 81 | 81 | 0.00e+00 |
| CF3 r | 133 | 133 | 0.00e+00 |
| CF3 p | 172 | 172 | 0.00e+00 |

Unaffected check: match (gradient counts equal, coordinates within 1e-6 A).

Adopted donor: pyrrolyl (end-relax cap 500)

`END_RELAX_MAX_STEPS` = 500.

Host job `ts-v070-slice44-cap500`: wall 1081.8 s (cap 2400 s), 10 relaxes (cap 10). Gradient calls per end are in the table.

sha256 of each job input:

- `CF3/p_run.xyz` a3ab3690760e92cd343c926179f6f78a700412dec2fdf8bcbdfab31461525ea1
- `CF3/r_run.xyz` 95e6cfe8fd74064b19be57234fa650e668ef1a5761f67698de6af036e1884dd5
- `F/p_run.xyz` 7cb8466e18bc2085ae654aa17e6c71d5acb01362ef5f428bb915fa8ad23704e4
- `F/r_run.xyz` 5ed760e155664582fee5834940e6196536ce297babed9a782240be1909cb7640
- `H/p_run.xyz` 58d5dff64a06efccbc82b7d21e56d2d2440cc59ba8e4a28f1497a18cde724bfe
- `H/r_run.xyz` 47f652d139c334c58c38d709a1346f0f6059dff0f531a5a5ee1cb00826397fb1
- `Me/p_run.xyz` e1a2c2e29543c2bd91b3c3c154d83208021a211a6bc179be9e7a4c97de4e4a43
- `Me/r_run.xyz` 2400ed7388661a9f6829556d42d9cd41a211b78469251240eb6ea0ffd963e238
- `OMe/p_run.xyz` 59b5a576eae23ab509744d90f3f8930c6aaadf3e4c34e3751d68cb90b9a714a9
- `OMe/r_run.xyz` 43e58ea33ef5e8f42e300431496aab09f0b29ab9414821948cf0d6cb125b0586
