Planned: slice 02 (OPR.0.4.0.2) would test that the AC2 Diels-Alder IDPP path is collision-free against a generated RDKit fixture, with the continuity figures of the first compile.

What forced the replan: the builder halted because AC2's figures did not reproduce. Resolve's prototype had applied the inverse Kabsch rotation (V D U^T for row vectors) and interpolated toward a misaligned product, so the "band fragile" claim rested on it.

What changed (R1, commit 820d290): the fixture was re-derived with the audited kabsch_align over 31 RDKit seeds. The swapped map is all four CH2 pairs reversed, seed-independent (C3 alone overlaps only at some seeds). AC2 asserts collision-free only; the <= 6 continuity bound became measured regression guards (8.5 nearest, 10.5 swapped). The "band fragile" claim was withdrawn, and TJ was sent the corrected figures.
