**Decision.** B0 (`GeodesicLanczosRFO`) owns its loop in `opt/lanczos.py`, beside the P-RFO. It imports the P-RFO's `_prfo_step` and `bofill_update`, and `minimize.reduced_basis`, all unchanged.
- **The space.** B0 works in the reduced basis U_r of ADR-0013.
- **The HVP: TJ's Q3-C, "C: B, fall back to A"** (12-06 ~19:40Z, relay qitem-20261206202525-1b5b575f; amended by replan R2).
  - **The internal path first.** Each product displaces ±ε along U_r û in the weighted internals (ε = 1e-4) by `step_cartesian`, both sides before any gradient. It takes g_q = B⁺ᵀg with B⁺ **at each displaced point**, which carries the curvature term.
  - **The fallback.** If either back-transform fails, that product alone uses the Cartesian central difference along d = B⁺U_r u (ε = 1e-4 Å) plus the curvature term from the public `hessian_to_internal(x, 0, g)`. There is no ε/2 retry.
  - **Logging.** The path of every product is logged (`hvp_paths`), and fallbacks are counted (`n_hvp_fallbacks`).
  - **Cost.** 2 gradient calls per product either way.
  - **No rebuild** happens during a macro-step's HVPs.
  - **Accuracy.** Measured: both paths are O(ε²); internal ≤ 1.7e-6 and Cartesian ≤ 3.3e-7 relative on rotation-invariant surfaces (proto P5).
- **The model.** A Cartesian H_x (identity start) updated only by Bofill on accepted steps. Each macro-step uses H_r′ = P H_r P + θ₁ v vᵀ (P = I − v vᵀ), which is never written back.

**Why.**
- `GeodesicPRFOOptimizer` takes an exact Hessian at its start, which AC1 forbids.
- A rank-one shift does not make v an eigenvector (red team F2), and writing the correction back would leave the rigid block of H_x undefined.

**Alternatives.**
- A Hessian-provider hook in the P-RFO: it changes a tested module.
- **Q3-A, Cartesian only** (the Rec, which TJ did not choose).
- **Q3-B, internal only:** no fallback.
- **B⁺ held at the base point** for the internal path: measured wrong, because it misses K (0.40 relative error on LEPS).

Source: mission release-0.4.0 §5.2, §5.3, §2.4 R2; F2, F14, F17, F21.
