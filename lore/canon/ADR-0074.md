**A constrained relaxation in the probe and the scan may take 500 steps, not 200.**

TJ, verbatim (2026-12-14, decision 1): "Diagnose + fix in v0.7.0 (Rec)".

**Rule.** The step cap of each constrained relaxation (the active primitives frozen) is a single named constant, `MAX_RELAX_STEPS = 500` in `eta_tsopt.scan.bisection` and exported from `eta_tsopt.scan`.

- It is the default `max_relax_steps` of the scanners (`_BracketedScanner.__init__`, so both A1 and A2) and of `Subspace2NProber.__init__`. Its every default caller takes it: the router's `2:direct` and `scan` stages, Case B's default scanner and Tier 1.5's seed handoff.
- A caller's explicit `max_relax_steps` still wins.
- `GeodesicMinimizer`'s own default `max_steps` (200) is unchanged, as are the thresholds (`FMAX_SCAN`, `FMAX_PROBE`), the trust radius, the identity start Hessian and the frozen constraint.

Amends ADR-0019's "at most `max_relax_steps` (200)" to 500. Everything else in ADR-0019 is unchanged, and a relaxation that hits the cap still stops the scan with `relaxation_failed`.

**Why.** `DIAGNOSIS3.md` (slice 36, audited PASS at `dfff3c7`) replayed the first failing relaxation of the probe and of the scan on `pd_oa_arcl/Me`, `pd_oa_arbr/H` and `pd_oa_ari/H`, and every figure matched the record.

- All six stop on the 200-step cap (`max_steps`) with gmax still above threshold.
- With a 1000-step cap and nothing else changed, all six converge, in 209 to 283 steps, on the same path for the first 200 steps.
- Raising the threshold or starting from an exact Hessian does not fix all six.
- Dropping the constraint converges them too, but leaves the constrained surface (1e-3 to 2.5e-2 Eh lower), so the constraint is kept.
- 500 is above the largest count seen (283) with room for displaced probe tasks and later scan points, which were not replayed.

**Cost.** A relaxation that still fails now spends up to 501 gradients instead of 201.

**Refuted if** a relaxation on the v0.7.0 Pd panel re-run (slice 46) needs more than 500 steps or does not converge. That is a question for TJ. The cap is not raised again without his decision.

Source: mission release-0.7.0 §2.4 R31, R32 (slice 45, W01), R36; slice OPR.0.7.0.45; `research/cores/v0.7.0/DIAGNOSIS3.md` @ `dfff3c7`.
