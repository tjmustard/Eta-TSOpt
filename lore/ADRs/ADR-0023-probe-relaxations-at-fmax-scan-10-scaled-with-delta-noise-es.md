**Decision.**
- The probe's relaxations default to `FMAX_PROBE = FMAX_SCAN / 10` (≈ 7.35e-6 Eh/Å). Pair i relaxes to `fmax·δ_i/δ_i⁰`, so a slip retry at δ/2 also halves fmax.
- The probe reports `noise_estimate = max(max_i (gmax_i+ + gmax_i−)/(2δ_i), max|H_raw − H_rawᵀ|/2)` and `decision_margin = |λ_min + t| / noise_estimate`. The router decides what to do with a small margin.
- Branch tests sit at a margin ≥ 10.

TJ's 1e-3 threshold and δ are unchanged.

**Why.**
- Red-team F2: at FMAX_SCAN the central-difference noise (residual / 2δ) is the size of the 1e-3 threshold, and each δ halving doubles it.
- Prototype: on the chain, FMAX_SCAN gives 4.9e-4 error at δ and 5.2e-3 at δ/8; FMAX_SCAN/10 with δ-scaling gives 1.7e-6 at both.
- xtb reached 9.2e-7 Eh/Å on Cl⁻ + CH₃Cl in 26–27 calls.
- The cost is about 1.5× the calls.

**Alternatives.** Keep FMAX_SCAN (the decision reads noise); cap the halvings lower (loses the guard); tighten fmax without δ-scaling (retries still inflate).

Source: mission release-0.3.0 §5.3, §5.4, §2.3 F2.
