Planned: slice 04 (OPR.0.4.0.4) would take B0's Hessian-vector product by displacing in Cartesian coordinates, and slice 05 would state its Muller-Brown radius in the older wording.

What forced the replan: TJ's Q3 answer was "C: B, fall back to A", not the recommendation (the red team had advised against it, F14). His call stands.

What changed (R2, commit 080eaf3): the HVP became internal-first. Each product displaces in the weighted internals (eps = 1e-4) and takes B+ at each displaced point; both back-transforms run before any gradient. If either fails, that product alone uses the Cartesian path, with no eps/2 retry. hvp_paths and n_hvp_fallbacks are logged. Holding B+ at the base point was measured wrong (0.40 on LEPS) and is forbidden. Slice 05 now states the radius as 0.4, unitless (Q1 A).
