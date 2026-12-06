**Decision.** IDPP (Smidstrup et al. 2014 objective, weight d⁻⁴ on the current distance, differentiated) is minimised independently for each of the K images, by SciPy L-BFGS-B from the linear interpolation, as the handoff says. It does not use the paper's band on the IDPP surface. The product is Kabsch-aligned onto the reactant first.
- **Continuity** is reported as `max_adjacent_rmsd_ratio` and bounded (≤ 6) in AC2.
- **Near-coincident linear images** (< 1e-3 Å) are perturbed by a seeded 1e-2 Å.
- **Identical endpoints** raise `ValueError`.

**Why (measured, proto P2).**
- The band failed to converge in 8 of 18 Diels-Alder cases: V_IDPP → 0 as all distances grow, so momentum runs off.
- Seeding the band from the independent images changes nothing.
- The independent images always converged at ≥ 1.74 Å.

TJ was told (update row qitem-20261206200241-0be24cecdc43284e).

**Alternatives.** The paper's band with FIRE: smoother (ratio about 2.2 vs 3.7), but fragile here.

Source: mission release-0.4.0 §5.5; F5, F13.

**Amendment (replan R3, PROPOSED).** TJ answered Q5 (qitem-20261206203110-a1a94848929e1364, 12-06 ~20:33Z), verbatim: "A: band + fallback (Rec)". The independent-image path above stays slice 01's (audited) and AC2's. B1's default seed becomes the paper's band (`IDPPBandInterpolator`, slice 06):
- **The method.** The images are relaxed together on their own V_IDPP, with improved-tangent NEB forces and springs (k = 1.0 Å⁻⁴), by FIRE.
- **Convergence.** max |F| < 1e-3 Å⁻³, springs included, within 2000 iterations.
- **The fallback.** `idpp_seed` falls back to the per-image path **only when the band does not converge**, and records `method`.
- **Why R1 changed the picture.** R1 withdrew the original "band fragile (8/18)" evidence, which came from an inverted-Kabsch prototype.
- **Measured (prototype P6).**
  - The band converges on the nearest DA map (ratio 1.53, against 7.40 for per-image).
  - It runs off on the all-CH2-reversed map, where the fallback applies.
  - It fails in 8/36 over the P2r maps.
  - On collinear LEPS it equals the linear path.
- **The rate is audited by a test.** Slice 06's test measures the rate on the committed pair (1/2) for the 12-12 page.
