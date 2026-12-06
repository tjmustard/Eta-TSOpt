**Context.** AC3 needs a surface (Q5, open on Rec A). The surrogate makes collision-freedom close to a tautology (red team F8), and the gate must say which table it runs on (F1). The cited table must be checked mechanically at release.

**Decision (PROPOSED, resolve, release-0.5.0 §5.11, §5.12).**
- AC3 runs as light unit tests on an IDPP surrogate with a synthetic test table (mechanics), and as a GFN2 acceptance_xtb host job at release (chemistry) on the shipped table where it seeds, else the test table, printing which.
- Probe readiness on DA and Pd is proven with a calculator that raises: the prober checks its angle preconditions before its first evaluation.
- The release gate adds `tools/check_priors.py` (exit 0, no FAIL lines) to the v0.4.0 light gate and licence gate, plus the GFN2 job; nine AC ids must pass.

**Consequences.** The page reports how many AC reactions the shipped table seeds and labels figure-read values.
