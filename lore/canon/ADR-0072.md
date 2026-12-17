**Scan initial step scales inversely with the mass of the elements in the step.**

TJ, verbatim (2026-12-14, decision 5): "Initial step sizes need to be inversely proportional to mass of elements involved in the steps. Heavier elements (I and Br) need to start with smaller step sizes than lighter elements (Cl and F)."

**Rule.** With no caller `initial_step` and a direction over bonds only:

`s0 = min(max(0.1, 2 × step_cutoff), K_INIT / m_w)`

- `m_w = Σ u_i² (m_a + m_b)_i` over the active bonds, on ADR-0017's isotopic mass basis.
- `K_INIT = 5.8 Å·Da`. TJ: Q1 "A: yes (Rec)", TQ1 "A: smaller of the two (Rec)".
- On the first v0.7.0 Pd panel's relaxed run diffs this gives C–Cl OA 0.10 Å, C–Br 0.061 Å and C–I 0.043 Å.
- Every pair lighter than the Pd–Cl anchor keeps today's step.
- A direction with an angle or dihedral keeps today's default.

Amends ADR-0017's default initial step. ADR-0017's cutoff is unchanged.

**Why.** Every v0.7.0 Pd scan started at the 0.1 Å floor whatever the halide (all 23 records, `initial_step_resolved: 0.1`).

K_INIT is anchored, not fitted to outcomes: the C–Cl OA keeps the 0.10 Å where its verified runs started. It was chosen on this panel, so the panel re-run is in-sample for it. The Pd held-out is reported on its own line as the out-of-sample evidence.

Source: mission release-0.7.0 §2.4 R32 (C1, F3, F12, F15), R33, R34; slice OPR.0.7.0.41 item 4.
