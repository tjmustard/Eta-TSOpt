## Decision

`GeodesicMinimizer` never evaluates the same rejected step twice. A rejected step (ΔE > 0) sets R ← min(R, ‖Δx_lin‖₂)/2, whatever ρ is, so the next step from the same x, g and H has a different length. When a rejection takes R below `TRUST_RADIUS_MIN` = 1e-10 Å, the run stops with a new stop reason, `min_trust_radius` (`converged=False`, no `error`). `STOP_REASONS` becomes ("converged", "max_steps", "max_hessian_refreshes", "min_trust_radius", "calculator_error", "coordinate_error"). This amends the minimiser step rule in ADR-0013 and the stop-reason set in ADR-0008.

## Why

Slice 06's audit (OPR.0.1.0.6, PASS) ruled the step rule a low-severity spec defect. A rejected step kept x, g and H and so re-ran the identical step, each time with a real calculator call: until R/2 fell below the step, or for ever when |ΔE_pred| ≤ 1e-12. `IRCVerifier` relaxes both sides with this minimiser on xTB and UMA, which carry SCF noise.

## The options weighed

- **Halving alone (the audit's suggestion).** In resolve's prototype, on the six US-009 Müller-Brown starts with 1e-6 energy noise, it still repeated 407 evaluations (528 as audited): R fell to about 1e-17, below the floating-point resolution of x, so x + Δx = x.
- **Halving with a floor and a stop (chosen).** 0 repeats. The noisy runs stop in 19–36 steps instead of 200, and the clean runs are unchanged (the same results and step counts).
- **A floor without a stop.** Rejected: a rejected step at the floor is the same step again.

## Where

Mission release-0.1.0 §2.4 R4 and §5.6; slice 07 (OPR.0.1.0.7) US-010. Slice 06's spec stays as audited.
