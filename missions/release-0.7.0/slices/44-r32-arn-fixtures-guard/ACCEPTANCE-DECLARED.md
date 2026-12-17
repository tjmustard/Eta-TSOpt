# Declared before host job `ts-v070-slice44-donor` (OPR.0.7.0.44 item 3, R40)

Start: c84ce76. This file is committed before the job is submitted; the job's start is after this commit.

## The two donors, in run order

| # | donor | `BUILDERS["pd_re_arn"]` | product |
|---|---|---|---|
| 1 | pyrrol-1-yl | `lambda sub: build_pd_re("c2cccn2", 5, 4, sub)` | N-aryl-pyrrole |
| 2 | acetamidate | `lambda sub: build_pd_re("CC(=O)N", 4, 3, sub)` | acetanilide |

No other donor, placement or tilt. If pyrrolyl passes, acetamidate is not run.

## The pass rule (3a)

A donor passes when all 10 ends (5 substituents x `r_run`, `p_run`) satisfy all of:
1. The relax converges: `band_guess.py`'s relax, `GeodesicMinimizer`, `FMAX_PHYSICAL`, its own step cap (`max_steps` 200). An end that stops at the cap fails, even when its guard reads `ok`.
2. The C8 guard (`relax_graph_guard`) returns `None` (`GUARD ... ok`).
3. Acetamidate only: neither relaxed end has a Pd-O bond in `covalent_graph`.

Neither passes, or the wall cap is hit: stop for TJ; nothing tuned or retried; no generator, fixture or `TYPES` change is committed.

## The job (3b)

- Name `ts-v070-slice44-donor`, via `hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, run in a clean clone of the declaration commit.
- Budget: at most 20 relaxes, wall cap 2400 s (the job's own limit and checked in the script). No resubmit.
- Fixtures are generated into a scratch directory with the generator's own `build_pd_re` and `write`, never into `tests/data`.
- Script (outside the repository): `~/.hacf/ts-hacf/runs/v0.7.0/slice44r/donor_job.py`, sha256 `8c15b8b725dcafacc7d3d1a0c7591ce2deabe1b8adbec8292213c1164ff1af4b`.
- Inputs: `research/cores/v0.7.0/tools/band_guess.py`, `make_metal_fixtures.py` at the declaration commit (hashes below).

## Hashes (at Start c84ce76)
- `bd9bb208b323e913eb8896a2c0ca77899f12a15a1987b0992ea10ce45bce74cb` research/cores/v0.7.0/tools/band_guess.py
- `53db47436bd5be82107848aeb1e02aa1d7d797d33399c6257908260d48fb702c` research/cores/v0.7.0/tools/make_metal_fixtures.py
