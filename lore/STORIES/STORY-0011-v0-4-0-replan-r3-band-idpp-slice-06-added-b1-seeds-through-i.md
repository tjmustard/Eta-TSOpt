Planned: slice 03 (OPR.0.4.0.3) would seed CI-NEB with per-image IDPP. The first compile's band evidence had been withdrawn, so band versus per-image was an open question.

What forced the replan: R1 withdrew the "band fragile" claim, which left the seed choice open. TJ's Q5 answer was "A: band + fallback (Rec)" (12-06 ~20:33Z).

What changed (R3, commit 42f4064): a new slice 06 (band IDPP) was added, after slices 01 and 02. It adds IDPPBandInterpolator, IDPPBandPath, IDPPSeed and idpp_seed: the band by default, per-image on non-convergence, with the method logged. Slice 03's find_ts_b1 now seeds through idpp_seed, and AC3 asserts method == "band". The band's non-convergence rate is measured on the committed Diels-Alder pair (1/2) and reported.
