Replan R4 (replans OPR.0.1.0.6, commit 28a25c2).

Planned: slice 06 (minimizer) passed its audit as written.

What forced the replan: the audit ruled US-005 steps 6-8 a low-severity spec defect. A rejected step kept x, g and H, so the identical step was re-evaluated until the trust radius fell below it, or for ever when |dE_pred| <= 1e-12. IRCVerifier in slice 07 relaxes with this minimizer on noisy xTB and UMA.

What changed: US-010 was folded into slice 07. On a rejected step R <- min(R, |dx_lin|)/2. A rejection that takes R below TRUST_RADIUS_MIN = 1e-10 Å stops the run with the stop reason min_trust_radius. Slice 06's SPEC is unchanged. ADR-0015 is PROPOSED.
