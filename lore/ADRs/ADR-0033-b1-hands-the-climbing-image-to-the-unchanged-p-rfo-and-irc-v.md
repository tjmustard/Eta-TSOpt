**Decision.** `find_ts_b1` runs IDPP → CI-NEB, then `GeodesicPRFOOptimizer` (unchanged, `initial_mode` = the climbing tangent) from the climbing image, then `IRCVerifier` (unchanged; only after a converged P-RFO) → `attach`.
- **`converged`** is the P-RFO's flag. A B1 result is a verified TS only when `converged and irc_verified`.
- **A non-converged band** is still handed off, and recorded in `diagnostics["neb"]` (scalars and lists only).
- **AC3 also asserts** the band converged and that the climbing image lies within 0.02 Å of the saddle.
- **The P-RFO's collinear weakness** (red team F4) is pre-existing and out of scope.

**Why (measured, proto P1).** From the collinear LEPS minima, the converged climbing image lands ≤ 7e-3 Å from the saddle, inside the P-RFO's collinear basin, at 8 settings of K and spring. The handoff's AC3 holds with no bent start and no P-RFO change.

**Alternatives.**
- Fix the P-RFO for collinear starts: a scope change, and it would alter AC5's module.
- Start AC3 bent: this changes the handoff's AC.

Source: mission release-0.4.0 §5.6, §8 AC3; F4, F12.
