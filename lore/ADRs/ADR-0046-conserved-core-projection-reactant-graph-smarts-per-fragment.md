**Decision: conserved-core projection and the Tier 1 gate.**
- **The SMARTS** is `~`-only, written against the parent reactant's covalent graph (1.30 rule). It is matched on a connectivity-only RDKit mol (`uniquify=False`, maxMatches 10000, a truncation flag).
- **The fit and snap.** Each fragment holding matched atoms gets a proper-rotation Kabsch fit (a translation for fewer than 3 or collinear atoms). The matched atoms are then set to `core_coords`, and every other atom is translated with its graph-nearest matched atom (the anchor), so spectator bonds keep their length. A clash under 0.5 Å stops with `coordinate_error`.
  - The prototype on DA kept all spectator bonds, where the draft's whole-target snap tore one.
- **The relaxation:** every intra-core pair frozen (redundant; tolerated by `frozen_projector` and `enforce`), in `GeodesicMinimizer`.
- **The gate:** `gate_norm = ‖λ_A‖₂`, with λ the minimum-norm least-squares solution of `B_Fᵀλ = g_x` over the **whole** frozen set at the relaxed point, restricted to the active rows. It is compared with the handoff's 0.08, which is not tuned. v0.6.0 templates have bond-only actives, so the unit is Eh/Å.
- **`core_rmsd`** is Kabsch-aligned.

**Source:** mission release-0.6.0 §5.4, §5.5; F2, F7, F13, F14.
