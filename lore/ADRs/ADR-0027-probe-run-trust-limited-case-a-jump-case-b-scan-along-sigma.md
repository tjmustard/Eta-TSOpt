**Decision.** `Subspace2NProber.run()` acts on `probe()`'s decision.
- **Case A** takes the subspace P-RFO step (`_prfo_step` on λ, V, g0). It is applied by `step_cartesian` on the active rows and rescaled to a Cartesian norm ≤ 0.15 Å, at most 5 times, else `jump_failed`. Then `GeodesicPRFOOptimizer` runs with `initial_mode = pinv(B_A(x_jump))·v_min`.
- **Case B** scans with `BracketedBisectionScanner` along σ·v_min, with `k_eff = max(|λ_min|, 1e-3)`. σ comes from the sign of g0·v_min, else the product target, else +1. P-RFO then runs from the bracket's best point.
- **Otherwise,** for `higher_order` or a probe that did not converge, it returns the probe only.

**Why.** Handoff §2.5, red-team F9, and v0.2.0 Q5 ("the highest point going to the transition state search").
- **Prototype.** AC2 on LEPS reaches the saddle within 1.6e-3 Å.
- **Case B (OPEN, TJ Q4 row qitem-20261206002434-cf2661c06d1518e2).** On LEPS shoulder starts, Case B scans along the soft H–H stretch into the wall. It is built as the handoff says, its mechanics are tested, and its direction is left to TJ and the v0.9.2 benchmark.

**Alternatives.** Re-probe at the scan's best point (Q4 B); scan toward the product target (Q4 C); return the probe without P-RFO (leaves the router to chain it).

Source: mission release-0.3.0 §5.7, §2.2 Q4, §2.3 F9, US-009, US-010.
