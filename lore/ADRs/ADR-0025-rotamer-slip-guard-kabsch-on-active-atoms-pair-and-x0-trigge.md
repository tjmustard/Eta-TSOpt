**Decision.** The relaxed-mode rotamer-slip guard works per pair.
- **Measure.** RMSD over heavy spectator atoms (Z > 1) after a proper Kabsch fit on the active atoms. It falls back to an all-atom fit with fewer than 3 active atoms, or collinear ones, and reports `no_heavy_spectators` when there are none.
- **Triggers.** `RMSD(x−, x+)`, `RMSD(x+, x0)` and `RMSD(x−, x0)`, each against 0.25 Å.
- **Retry.** A slipped pair re-runs both signs from x0 with fresh seeds at δ/2 and fmax/2, at most 3 times; then `rotamer_slip_unresolved`.

**Why.**
- Handoff §2.3, plus red-team F7. The x0 triggers catch a same-side slip, and AC3 is built with 3 non-collinear active atoms so that it exercises the primary path.
- The guard is weak on ring transition states, where few heavy spectators remain. That is recorded as a risk, and its tuning is v0.9.x's.
- AC3's constants were prototyped: at δ = 0.03 the RMSD is 1.17 Å, at 0.015 it is 0.16 Å.

**Alternatives.** The pair trigger alone (misses same-side slips); warm-starting a retry (inherits the slip).

Source: mission release-0.3.0 §5.5, §2.3 F7, US-005, US-013.
