# Limits of the SN2 run (OPR.0.7.0.26, item 4)

Re-read at Start `bbfbcea` on 2026-12-09, before the host job. Every value in the slice's table
holds. "default" is the package default, unchanged; no flag of the command changes a limit, and
`--max-grad-calls` is not passed, so there is no gradient budget.

Lines that moved since the slice was written (the values did not):

| Slice cites | Now at |
|---|---|
| `cli.py:177` (`--no-cores`) | `cli.py:180` |
| `cli.py:181` (`irc_mode`) | `cli.py:184` |
| `cli.py:182` (`max_grad_calls`) | `cli.py:185` |
| `cli.py:334` (`--irc-mode` default `frequencies`) | `cli.py:354` |
| `cli.py:342` (`--out` new or empty) | `cli.py:157` (the check), `:362` (the flag) |
| `universal.py:521` (`2:projected`) | `universal.py:521`, `_STAGES` unchanged |
| `seed.py` | `src/eta_tsopt/library/seed.py` (not `router/`) |
| `neb_idpp.py` | `src/eta_tsopt/opt/neb_idpp.py` |
| `subspace_2n.py` | `src/eta_tsopt/probe/subspace_2n.py` |
| `bisection.py` | `src/eta_tsopt/scan/bisection.py` |

| Stage | Component | Limit | Value | Read at |
|---|---|---|---|---|
| 1, 2:projected | core projection | skipped (`--no-cores`) | empty core table | `cli.py:180` |
| 1.5 | `seed_tier15` | `max_fallback_level`; `fmax`; `max_steps`; `hammond_shift` | 1; `FMAX_PHYSICAL` = 0.02/HARTREE_EV = 7.350e-4 Eh/Å; 200; False when no ΔE | `seed.py:203-206`; `universal.py:639` |
| | seed `IDPPInterpolator` | `n_images`; `gtol`; `maxiter` | 1; 1e-6; 2000 | `seed.py:395`; `neb_idpp.py:49-52,158-159` |
| | seed `GeodesicMinimizer` | trust max / min; start Hessian | 0.15 / 1e-10 Å; identity | `minimize.py:36,39,225-227` |
| 1.5 and 2:direct | `Subspace2NProber` | `mode`; `fmax`; `max_relax_steps`; deltas; `slip_rmsd`; `max_slip_halvings`; curvature threshold | relaxed; `FMAX_PROBE` = `FMAX_SCAN`/10 = 7.350e-6; 200; 0.03 Å / 0.05 rad; 0.25 Å; 3; 1e-3 Eh/Å² | `universal.py:611`; `subspace_2n.py:51-72,435-442,920-923` |
| | probe jump | trust; rescales | 0.15 Å; 5 | `subspace_2n.py:75,78` |
| | probe Case B scanner | `BracketedBisectionScanner()` defaults | see `scan` | `subspace_2n.py:777` |
| | probe P-RFO | `trust_radius`; `fmax`; `max_steps`; `max_hessian_refreshes` | 0.15 Å; `FMAX_PHYSICAL`; 100; 3 (the route's 33 does not apply) | `prfo.py:90-93`; `universal.py:617` |
| `guess`, `scan` | route P-RFO | `max_hessian_refreshes`; `max_steps`; trust; `fmax`; refresh radius / streak / negative eigenvalue; `initial_mode` | 33 (set by route); 100; 0.15 Å; `FMAX_PHYSICAL`; 1e-3 Å / 3 / -1e-6; reaction direction | `universal.py:85,726`; `prfo.py:35-37,90-92` |
| `scan` | `BracketedBisectionScanner` | `initial_step`; `contraction`; `max_total_disp`; `max_points`; `uphill_tolerance`; `fmax`; `max_relax_steps`; wall / cleave | max(0.1, 2 x cutoff) (resolved value recorded in the run); 0.5; 0.85; 60; 1e-6 Eh; `FMAX_SCAN` = 7.350e-5; 200; 1.55 / 1.38 | `bisection.py:45-51,99-105,272-274`; `universal.py:746` |
| 3 | `GeodesicLanczosRFO` | `max_steps`; trust; `fmax`; `max_lanczos`; HVP epsilons; rejections | 200; 0.15 Å (min 1e-10); `FMAX_PHYSICAL`; 6; 1e-4 / 1e-4; 8 | `lanczos.py:40-58,301-308,476` |
| IRC check | `IRCVerifier` | mode; displacement; `imag_cutoff_cm1`; `distinct_tol`; end relax `fmax` / `max_steps` / trust | `frequencies`; 0.15 Å·√amu; -50.0; 0.1 Å; `FMAX_PHYSICAL` (set by route) / 200 / 0.15 Å | `cli.py:184,354`; `irc.py:183-188,248`; `universal.py:791`; `minimize.py:224-227` |
| every stage | `XTBCliCalculator()` | `timeout_s`; `--acc`; `--etemp`; finite-difference step | 3600 s per xtb call; 1.0; 300.0; 0.005 Bohr | `xtb_cli.py:37,104,141-144,230` |

No value differs from the slice's table.

Where this file sits: the slice asks for `<sn2>/LIMITS.md`, but `route --out` must be a new or empty
directory (`cli.py:157`) and item 4 also says `<sn2>` must not exist before the job. A file inside
`<sn2>` would make the run refuse its own output directory. This file sits beside it instead.
