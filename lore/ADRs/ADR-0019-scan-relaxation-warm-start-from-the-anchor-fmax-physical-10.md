**Decision.** Each scan point is a `GeodesicMinimizer` relaxation with the active primitives frozen, started warm from the anchor's relaxed geometry (the coordinate system is built there, then `enforce` sets the targets), at `FMAX_SCAN = FMAX_PHYSICAL / 10` and at most `max_relax_steps` (200). A relaxation that does not converge stops the scan with `relaxation_failed` (its record kept); `converged=True` never returns a best whose relaxation did not converge. Calculator and coordinate failures stop the scan with those reasons. Nothing raises.

**Why.** Red-team F6 (an under-relaxed point reads as uphill and can become best) and F7 (at FMAX_PHYSICAL the residual energy error, ~g²/2k, is at or above TJ's 1e-6 Eh margin on soft spectators). Warm start is the draft's choice: cheaper and follows the valley; its hysteresis risk is visible in the trajectory.

**Alternatives.** Use the non-converged energy, flagged (F6's risk); retry cold; keep FMAX_PHYSICAL (F7's noise).

Source: mission release-0.2.0 §5.1, §2.3 F6, F7, F12, F18.
