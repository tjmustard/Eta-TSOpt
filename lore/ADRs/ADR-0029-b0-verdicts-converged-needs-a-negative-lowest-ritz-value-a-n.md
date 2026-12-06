**Decision.** B0's verdicts:
- **`converged`** iff gmax ≤ fmax and the lowest Ritz value θ₁ < 0, which proves at least one negative mode (a Ritz value is an upper bound).
- **`higher_order_saddle`** if the second Ritz value θ₂ < 0 at such a point (Cauchy interlacing proves λ₂ < 0).
- **`not_a_saddle`** only on a converged θ₁ ≥ 0.

At a point meeting fmax, Lanczos runs to the full dimension. The first start vector is seeded random (`seed=0`); later starts carry v_min through Cartesian.

**The guard.** A Lanczos-sign guard replaces ADR-0016's exact-Hessian guard. After an origin with θ₁ < 0, a converged θ₁ ≥ 0 rejects the step:
- it restores x, E, g, H_x and v_min;
- it sets R = min(R, length)/2;
- the rejection counts as a step;
- after 8 consecutive rejections, B0 stops `index_lost`.

**Why.**
- Lowest-mode Lanczos cannot certify index 1 (and misses a repeated negative eigenvalue). That is left to IRCVerifier, and no "never lies" claim is made.
- An unconverged θ₁ ≥ 0 proves nothing.
- Without a refresh, a rejected step's Bofill update would poison the model.

**Alternatives.** Narrow the wording only, with no θ₂ guard; or count rejections free.

Source: mission release-0.4.0 §5.4; F3, F9, F10.
