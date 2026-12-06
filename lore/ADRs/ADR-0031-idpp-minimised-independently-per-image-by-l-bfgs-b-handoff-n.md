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
