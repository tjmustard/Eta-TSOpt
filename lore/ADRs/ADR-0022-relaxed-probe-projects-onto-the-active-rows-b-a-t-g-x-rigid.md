**Decision.** `Subspace2NProber` in `relaxed` mode projects each converged Cartesian gradient onto the active subspace by a least-squares fit on the N active rows of B, `g_A = (B_Aᵀ)⁺ g_x`. `rigid` mode keeps the handoff's `[(B⁺)ᵀ g_x]_A`. Every task records both, plus the one used in H.

**Why.** At a constrained minimum `g_x = B_Aᵀ λ`, and λ = dE_adiabatic/dq_A (envelope theorem), so the active-row fit is exactly the adiabatic subspace gradient that handoff §2.4 names. The full-pinv formula spreads λ onto spectators coupled to the actives, at an amount set by the Morse weights and the regenerated spectator set. Measured (resolve, release-0.3.0 §5.11):
- 5-carbon chain: 2.8e-2 Eh/Å² off the Schur complement at every fmax; active rows 1.8e-6.
- Cl⁻ + CH₃Cl, GFN2: 13–17% low.
- Cyclopropane: 25% low (red team).

TJ was told on update row qitem-20261206002432-c140d5b7a2fc96bb.

**Alternatives.** The handoff's formula (biased on redundant sets, worst on rings); leaving the default open (unbuildable).

Source: mission release-0.3.0 §5.4, §2.3 F4.
