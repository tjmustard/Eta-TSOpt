**Decision.** The scan's step floor is k/(m_a + m_b) with k = 2.4 Å·Da exactly (TJ Q1: "k/(m1+m2), C–C=0.10 (Rec)"; relay: "cutoff = 2.4 Å·Da ÷ (m1 + m2), clipped to [0.008, 0.12] Å"), anchored on the isotopic mass basis the `masses` default uses (RDKit most common isotope, C = 12.000), so C–C gives 0.100 Å under the defaults. Several active primitives take the smallest cutoff. `k_eff` adds 0.04/√|k_eff| when given and non-zero. Angles and dihedrals use their end atoms' masses and 1 rad ≙ 1 Å (TJ Q2 "Provisional rule", tuned in v0.9.x). The default initial step is max(0.1, 2 × cutoff), so every pair gets at least one contraction; an explicit initial step ≤ the cutoff is refused.

**Why.** Red-team F1 (blocker): anchoring k on 12.011 made C–C's cutoff 0.10009 under the default masses, and a fixed 0.1 initial step raised on every H bond and on C–C. The prototype rejected 4 × cutoff (AC1 light jumps the barrier into the wall).

**Alternatives.** Average atomic masses for k (contradicts the masses default); a fixed 0.1 initial step (no bisection for light atoms); 4 × cutoff.

Source: mission release-0.2.0 §5.3, §2.3 F1, F15, F17.
