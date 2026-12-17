# Declared before host job `ts-v070-slice44-cap500` (OPR.0.7.0.44 item 3, R41)

Start: 93217a3 (HEAD of the slice 44 round before 3a). 3a (the cap and `test_end_relax_cap`) is committed at ce748de. This file is committed before the job is submitted; the job's start is after this commit.

## The job (3b)

- Name `ts-v070-slice44-cap500`, via `hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, `ETA_TSOPT_XTB` set to eta's xtb 6.8.0, run in a clean clone of the declaration commit.
- Donor: pyrrol-1-yl only, `build_pd_re("c2cccn2", 5, 4, sub)`, for H, Me, OMe, F, CF3. Fixtures generated with the generator's own `build_pd_re` and `write` into a scratch directory, never into `tests/data`.
- Relax: `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=band_guess.END_RELAX_MAX_STEPS)`; the script loads `band_guess.py` by path and asserts the constant is 500 before any relax.
- Budget: at most 10 relaxes, wall cap 2400 s (checked in the script before each relax). Hitting the cap is a fail (B). Nothing is resubmitted after a result; a crash before the first relax caused by my own setup may be resubmitted once, unchanged, and is named as a deviation.

## The pass rule (A), copied from 3b

Pyrrolyl passes when all hold:
1. All 10 ends converge (an end stopped at 501 gradient calls fails, even with guard `ok`).
2. The C8 guard (`relax_graph_guard`) returns `None` at all 10 ends.
3. OMe p and F p converge and `scoped_graph(p_relaxed)` equals `scoped_graph(p_run)` of that substituent (the declared product graph: formed aryl C-N, no Pd-N). The record quotes, for each, the gradient count, the C(ipso)-N distance and the shortest Pd-N distance.

**The unaffected check (not part of the pass rule).** The 8 ends that converged under 200 in the R40 job (H r/p, Me r/p, OMe r, F r, CF3 r/p) must give the gradient count in `ARN_FIX.md`'s "Donor pyrrolyl" table (68, 125, 137, 183, 109, 81, 133, 172) and coordinates within 1e-6 A (largest absolute difference) of `arn-fix/pyrrolyl/<sub>/<end>_relaxed.xyz`.

## What follows each outcome

- **A (pass):** item 3d: `BUILDERS["pd_re_arn"]` and the `make_core_template.py` `TYPES` row change as 3d words, the five fixtures are regenerated with the generator, no hand edit.
- **B (fail of check 1, 2 or 3, or the wall cap):** item 3e: NH2 and the guard stay, the cap stays, only the record is committed, nothing is retried or tuned, the slice goes to audit as `executed`.
- **Mismatch (unaffected check):** neither A nor B. Adopt nothing, commit the record, progress `blocked`, hand back to the lead with the numbers (TJ's call).

## Hashes (sha256, at the declaration commit)

- `d2c12508cd5cf58f318cc502c1fc607ad91fbf246dd25ef7eb6f007202befbce` research/cores/v0.7.0/tools/band_guess.py (after 3a)
- `53db47436bd5be82107848aeb1e02aa1d7d797d33399c6257908260d48fb702c` research/cores/v0.7.0/tools/make_metal_fixtures.py (unchanged since c84ce76; R40 declared 53db4743...)
- `4e20bcaebd6e5f703b3cef9b1f6671cc6b5fe7d16a02c2f83e4ea16951770f09` ~/.hacf/ts-hacf/runs/v0.7.0/slice44c/cap500_job.py
- `363100a5087e951f1ef88782ef8f1925fd298dcc5966e6668fdf1db7b3f6e429` ~/.hacf/ts-hacf/runs/v0.7.0/slice44c/cap500_report.py

The 8 reference ends:

- `arn-fix/pyrrolyl/H/r_relaxed.xyz` `f60b5c22448d988e9218f2918248daf5774a3039b4144a87d78cfe7db27f4456`
- `arn-fix/pyrrolyl/H/p_relaxed.xyz` `74143a57925acf7918fd06f5f0be067468a051ba1910b080ba1383966675ff30`
- `arn-fix/pyrrolyl/Me/r_relaxed.xyz` `bb396deb90c00b8e58da0ed4b4a93a69aff5355aba2ecb4f88838313af04eef4`
- `arn-fix/pyrrolyl/Me/p_relaxed.xyz` `b8eda25927ad8038f4749bcd983655b99d919e7745a64f143402abfa30812560`
- `arn-fix/pyrrolyl/OMe/r_relaxed.xyz` `a52d9e967234b5c1f43807633680b1e45554dd538dfb62653d6cd5b86330cdc4`
- `arn-fix/pyrrolyl/F/r_relaxed.xyz` `47621cefa78b8517a3d6c2df3f5bc8e9a511817e7471952d316c6702c7383aeb`
- `arn-fix/pyrrolyl/CF3/r_relaxed.xyz` `179d063c6de98018ab138f44cdff72aaa48befcd2eee83dbf3a8029d905a12c7`
- `arn-fix/pyrrolyl/CF3/p_relaxed.xyz` `3e4e9cc9ed6402f64887f13b41286e311a1287ae2fc073cebacb2a2ce3871c19`
