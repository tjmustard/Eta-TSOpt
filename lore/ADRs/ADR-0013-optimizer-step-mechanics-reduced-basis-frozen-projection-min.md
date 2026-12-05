## Decision

The optimizers (slices 06 and 07 of OPR.0.1.0) pin five points that mission §5.5–5.7 left to the builder:

1. **Reduced step basis.** Every step is taken in U_r, the columns of the SVD of the weighted B with σ > 1e-6, using the same SVD's B⁺. Redundant internals then add no zero eigenvalues to mode selection or the negative-eigenvalue count. Weighted steps reach `step_cartesian` as raw dq = s_q / w.
2. **Frozen primitives** are projected out through the null space of their rows in U_r and re-imposed with `enforce` after each step. Only stable (active) primitive indices may be frozen, and a frozen primitive that changes on rebuild is a `coordinate_error`.
3. **Minimiser step rule.** RFO on a Cartesian BFGS Hessian whose initial value is 1.0·I Eh/Å² (or `"exact"`). An uphill step is rejected and R is halved. R doubles only on a boundary step with ρ > 0.75. P-RFO steps are always accepted (mission §5.5).
4. **`MinimizeResult`** is a dataclass separate from `TSResult`, because a minimum is not a transition state. Counters on both are deltas over the call.
5. **IRC** skips both relaxations when the mode check fails. `IRCVerifier.attach` is the only path that sets `irc_verified` and `imaginary_freq_cm1` on a `TSResult`.

## Why

These points make the slices unambiguous for a builder who sees only the slice. A Cartesian prototype on 2026-12-05 ran exactly these rules. AC3: 8 of 8 starts converged in ≤ 9 gradient calls, and each IRC passed. AC5 in Cartesian: converged in 12 calls, with ν = −1583 cm⁻¹ and H₂ + H endpoints.

## Alternatives rejected

- Redundant-space diagonalisation: its zero eigenvalues can be picked as the "lowest" mode.
- Always-accept minimisation: an IRC relaxation can then climb.
- Reusing `TSResult` for minima.
