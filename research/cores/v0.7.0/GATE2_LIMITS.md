# Limits of the second Phase G (OPR.0.7.0.33, item 3)

Re-read at Start `d8f7442` on 2026-12-11, before the first host job. Every value in the slice's
table holds. "default" is the package default, unchanged; no flag of the commands changes a
limit, and `--max-grad-calls` is not passed, so there is no gradient budget.

## The band (item 3's table)

| Stage | Component | Limit | Value | Read at |
|---|---|---|---|---|
| band, end-point relax (×2) | `GeodesicMinimizer` | `fmax`; `max_steps`; trust initial/max/min; start Hessian | `FMAX_PHYSICAL` = 0.02/HARTREE_EV (set by `band_guess.py`); 200; 0.15 / 0.15 / 1e-10 Å; identity | `band_guess.py:70`; `minimize.py:30,36,39,224-227` |
| band, seed | `idpp_seed` | interior images; `IDPPBandInterpolator` / `IDPPInterpolator` settings | `K_IMAGES` = 9; defaults | `neb_idpp.py:46,527-533` |
| band | `ClimbingImageNEB()` | `k_spring`; `ci_switch_fperp`; `fmax_ci`; `max_iter`; `dt0`; `dt_max`; `max_atom_step`; executor | `K_SPRING` 0.1; 0.15 eV/Å; 0.05 eV/Å; 1000; 0.1; 1.0; 0.1; serial | `neb_idpp.py:583-590,728-739` |
| route | `--guess` | the band's climbing image (else its highest interior image) | — | `band_guess.py` |
| spin (Ni) | `spin_check.py` | GFN2 single points at multiplicity 1 and 3 | 3 points × 2 | slice 09 |

Lines that moved since the slice was written (the values did not):

| Slice cites | Now at |
|---|---|
| `band_guess.py:68` (`GeodesicMinimizer(..., fmax=FMAX_PHYSICAL)`) | `band_guess.py:70`; the file is unchanged since `bbfbcea` (`git diff --exit-code bbfbcea d8f7442 -- research/cores/v0.7.0/tools/band_guess.py` exits 0) |

## The route (slice 26 item 4's table)

The route's stages and limits are the table in `research/priors/own/LIMITS_sn2_cl_ch3cl.md`, re-read
at `bbfbcea`: tiers 1 and 2:projected (skipped, `--no-cores`), 1.5, 2:direct, `guess`, `scan`, 3,
the IRC check and `XTBCliCalculator`. Every file it cites is byte-identical at `d8f7442`:

```
git diff --exit-code --stat bbfbcea d8f7442 -- src/eta_tsopt/cli.py src/eta_tsopt/router/universal.py \
  src/eta_tsopt/library/seed.py src/eta_tsopt/opt/neb_idpp.py src/eta_tsopt/probe/subspace_2n.py \
  src/eta_tsopt/scan/bisection.py src/eta_tsopt/opt/prfo.py src/eta_tsopt/opt/lanczos.py \
  src/eta_tsopt/opt/irc.py src/eta_tsopt/opt/minimize.py src/eta_tsopt/calculators/xtb_cli.py
```

exits 0, so every line it cites, and its "Lines that moved" table, hold unchanged. The `src/`
changes since `bbfbcea` touch only `library/{__init__,schema,snapshots,sources,tools}.py` and
`library/data/`, none of which that table cites.

No value differs from the slice's tables.
