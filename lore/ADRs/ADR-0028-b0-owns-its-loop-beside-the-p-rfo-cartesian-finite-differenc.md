**Decision.** B0 (`GeodesicLanczosRFO`) owns its loop in `opt/lanczos.py`, beside the P-RFO. It imports the P-RFO's `_prfo_step` and `bofill_update`, and `minimize.reduced_basis`, all unchanged.
- **The space.** B0 works in the reduced basis U_r of ADR-0013.
- **The HVP (Q3-A, OPEN with TJ).** A Cartesian central difference along d = B⁺U_r u, with ε = 1e-4 Å, mapped back with the curvature term from the public `hessian_to_internal(x, 0, g)`. It costs 2 gradient calls per product and needs no back-transformation.
- **The model.** A Cartesian H_x (identity start) updated only by Bofill on accepted steps. Each macro-step uses H_r′ = P H_r P + θ₁ v vᵀ (P = I − v vᵀ), which is never written back.

**Why.**
- `GeodesicPRFOOptimizer` takes an exact Hessian at its start, which AC1 forbids.
- A rank-one shift does not make v an eigenvector (red team F2), and writing the correction back would leave the rigid block of H_x undefined.

**Alternatives.**
- A Hessian-provider hook in the P-RFO: it changes a tested module.
- The handoff's literal q-space HVP: Q3 B and C.

Source: mission release-0.4.0 §5.2, §5.3; F2, F17.
