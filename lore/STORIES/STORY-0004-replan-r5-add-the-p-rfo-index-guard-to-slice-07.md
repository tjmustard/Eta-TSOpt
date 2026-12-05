Replan R5 (replans OPR.0.1.0.7, commit 33c9f59).

Planned: GeodesicPRFOOptimizer on GeodesicInternals, with AC5 as specified.

What forced the replan: the builder halted on AC5. The optimizer stopped at max_hessian_refreshes after 13 steps, with min sigma 2.5e-10. A full 0.15 Å uphill step on a Bofill Hessian crossed a ridge into a region where the exact internal Hessian has no negative eigenvalue. P-RFO then climbed into the repulsive wall.

What changed: US-011 added an index guard. A step that takes a point with exactly one negative eigenvalue to one without is rejected, and x, E and g go back. An exact Hessian is taken at that point, and R <- min(R, |dx_lin|)/2. AC5 was kept as specified. ADR-0016 is PROPOSED.
