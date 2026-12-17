# Declared before host job `ts-v070-slice49-diag` (OPR.0.7.0.49 items 2-3, R43)

Start: 16a4849. This file is the slice's first commit. It is committed before any GFN2 job is submitted; the job's start is after this commit. Every figure below is computed by `diag_report.py declare` (no calculator).

## The declared graph facts (C8 `scoped_graph`)

- `r_run`: 20 scoped edges; edges at Pd: Cl0-Pd11, Pd11-P12, Pd11-P16; Pd-N edge: none
- `r_key`: 19 scoped edges; edges at Pd: Pd11-P12, Pd11-P16; Pd-N edge: none
- `p_run`: 19 scoped edges; edges at Pd: Cl0-Pd11, Pd11-P12, Pd11-P16; Pd-N edge: none
- `p_key`: 19 scoped edges; edges at Pd: Cl0-Pd11, Pd11-P12, Pd11-P16; Pd-N edge: none

`fixture.json`: `active_atoms` [0, 1, 11], `eta2_atoms` [1, 6]. Atom indices: Cl 0, C1 1, N 2, C6 6, Pd 11. So N is not meant to coordinate in the declared reaction.

## The start facts (angstrom)

| geometry | Pd-N | Pd-C1 | Pd-C6 | Pd-Cl | C1-Cl |
|---|---|---|---|---|---|
| `r_run.xyz` | 2.584 | 1.950 | 1.950 | 2.822 | 1.715 |
| slice 46 `band/r_relaxed.xyz` | 2.377 | 2.217 | 3.115 | 2.545 | 1.745 |
| `p_run.xyz` | 2.829 | 1.950 | 2.882 | 2.190 | 2.932 |
| slice 46 `band/p_relaxed.xyz` | 2.614 | 1.977 | 3.098 | 2.275 | 2.915 |

The Pd-N graph threshold is 1.30 x (1.20 + 0.71) = 2.483 A.

## The candidates

Each is the generated `r_run` with its metal fragment (atoms 11-19: Pd and both PH3) turned rigidly about the axis through C1 (atom 1) and C6 (atom 6) by theta. theta takes the sign that increases d(Pd, N) at the first magnitude, which is **-**; the magnitudes are 15, 25 and 35 degrees, in that order. The turn is `turn_fragment` in the job script (written once); the files use the generator's own `xyz_text` (`.8f`).

| case | theta (deg) | Pd-N | Pd-Cl | Pd-C1 | Pd-C6 | `r_run` sha256 | precheck |
|---|---|---|---|---|---|---|---|
| t15 | -15 | 2.780 | 2.563 | 1.950000 | 1.950000 | `6efc1b742e82771945510a151153c948da9e0a0846abbe795f4a8514925f8147` | kept |
| t25 | -25 | 2.897 | 2.386 | 1.950000 | 1.950000 | `2339fbcbf9740cb62e5f6065c1f985067e1e97198d4c86fa881c15a3faa93dd4` | kept |
| t35 | -35 | 3.001 | 2.209 | 1.950000 | 1.950000 | `365e9aeeba7750d07ba08f99c4268aa9a1ffa9f0cf641652643778b49c7519ac` | DROPPED: scoped_graph differs from today's r_run |

**The precheck** (a candidate whose `scoped_graph` differs from today's `r_run`'s is dropped, named, and not relaxed) leaves **t15, t25**; dropped: t35. Two candidates remain, so REAL MINIMUM stays reachable.

## The control

Today's `r_run` is relaxed as `run_band` relaxes it. It must give 89 gradient calls, coordinates within 1e-6 A (largest absolute difference) of slice 46's `heldout/pd/band/r_relaxed.xyz` (the preserved copy; sha256 below, equal to the backup's), and `relax_graph_guard` `formed` `[[2, 11]]`.

## The relax

`GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=END_RELAX_MAX_STEPS)`, both names read from `band_guess.py` (loaded by path); the job asserts `END_RELAX_MAX_STEPS == 500` before any relax. The guard is `band_guess.relax_graph_guard(symbols, start, relaxed)`. Charge 0, multiplicity 1, GFN2 (xtb 6.8.0).

## The verdict rule

Converged means `relax_converged` true and below 501 gradient calls.

- **BUILD ERROR:** the control reproduces, and at least one candidate converges with `relax_graph_guard` `None`. The first such candidate in the declared order is adopted.
- **REAL MINIMUM:** the control reproduces, at least two candidates were relaxed, and every relaxed candidate converged with `formed` holding the pair `[2, 11]` (`N-Pd`). A stop for TJ; no fix is made.
- **OTHER:** anything else is a stop and the record goes back to the lead: a control mismatch, a capped relax, another bond change, a calculator error, fewer than two candidates after the precheck, or the 1200 s wall cap.

What follows: BUILD ERROR -> item 4 (generator fix, one held-out re-run). REAL MINIMUM and OTHER -> blocked, hand back; items 4-5 are not done.

## Budget

At most 4 relaxes (the control and up to 3 candidates; here at most 3 after the precheck), wall cap 1200 s (the job's limit and a check in the script before each relax). Nothing is resubmitted after a result; a crash before the first relax that comes from the builder's own setup may be resubmitted once unchanged and is named a deviation. Latest start 14:10Z on 2026-12-16 (host reboot 15:00Z).

## sha256 of the inputs

- `d2c12508cd5cf58f318cc502c1fc607ad91fbf246dd25ef7eb6f007202befbce` research/cores/v0.7.0/tools/band_guess.py
- `d51d84fbb39c7508e9546751179ce3f63323a24a07c314d9959a508b9fb0a08b` research/cores/v0.7.0/tools/make_metal_fixtures.py
- `4c1e415a2bdf6d0009d6409561f98bee9b938d07660caa27c794a7a8ff56358e` diag_job.py (`~/.hacf/ts-hacf/runs/v0.7.0/slice49/`)
- `04cee4dacc2b036155ed320fbaa8deed76b2ae3327feccbd57e7993779b58c94` diag_report.py (same directory)
- `417ae91356fc92f1b01ec7b87558ffce784b9a97e331225f9a5bc91b3c1bd304` control reference: slice 46 `heldout/pd/band/r_relaxed.xyz` (preserved copy = backup)
