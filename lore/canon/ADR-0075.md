**The band's end-point relaxation may take 500 steps, not 200 (amends ADR-0074's scope).**

TJ, verbatim (2026-12-14, advisor row `qitem-20261214190343-64d03a9a`): "A: Pyrrolyl, cap 500 (Rec)".

**Rule.** The step cap of each end-point relaxation in `research/cores/v0.7.0/tools/band_guess.py` (`run_band`, the reactant and the product relax before the band) is a single named constant, `END_RELAX_MAX_STEPS = 500`, in that file, passed as `max_steps=` to those two `GeodesicMinimizer`s.

- It is a research tool's setting. The package (`src/eta_tsopt`, the only thing the wheel ships) is unchanged, so no library or eta caller sees it.
- `GeodesicMinimizer`'s own default `max_steps` (200) is unchanged, as are `FMAX_PHYSICAL`, the trust radius, the start Hessian and every other caller.
- `MAX_RELAX_STEPS` (ADR-0074, the constrained relaxation in the probe and the scan) stays a separate constant. The two are equal today; a change to one does not move the other.

Amends ADR-0074, whose rule covered the probe and the scan only and kept every other relaxation at 200. Everything else in ADR-0074 is unchanged. An end relaxation that still hits the cap is recorded as today (`relax_converged: false`, its path in `r.relax.xyz` or `p.relax.xyz`); the band still runs.

**Why.** Slice 44's donor job (`ts-v070-slice44-donor`, `research/cores/v0.7.0/arn-fix/ARN_FIX.md`, section "Donor pyrrolyl") kept the pyrrolyl N off the cis P on all 10 `pd_re_arn` ends (C8 guard `ok`), but OMe p and F p stopped at 201 gradient calls, the 200-step cap. The same cap stopped the constrained relaxations ADR-0074 fixed, and those converged in 209–283 steps. TJ chose to re-run pyrrolyl with the end relax at 500.

**What it does not change.** `max_steps` is tested only after the convergence test (`src/eta_tsopt/opt/minimize.py`, the step loop), and appears in no frame and no `band.json` key. An end that converged within 200 steps takes the same path and writes the same files. Slice 44 checks this with no calculator (a unit test, cap 200 against 500) and in its GFN2 job (the 8 pyrrolyl ends that converged under 200 reproduce their gradient counts and coordinates).

**Cost.** An end relaxation that still fails now spends up to 501 gradients instead of 201. Of the 11 tracked `band.json` records, only `ru_22_form/H` (a closed Ru record, both ends at 201) hit the old cap.

**Refuted if** an end relaxation on the v0.7.0 Pd panel re-run (slice 46) stops at 500. Slice 46 names each such end; it is a question for TJ, and the cap is not raised again without his decision.

Source: mission release-0.7.0 §2.4 R41; slice OPR.0.7.0.44 (items 3–6, R41); `research/cores/v0.7.0/arn-fix/ARN_FIX.md` @ `c38b6ca`.
