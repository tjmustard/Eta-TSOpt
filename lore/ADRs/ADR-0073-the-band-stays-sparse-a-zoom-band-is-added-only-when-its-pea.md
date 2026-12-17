**The band stays sparse; a zoom band is added only when its peak is ill-defined.**

TJ, verbatim (2026-12-14, decision 7): "More images only if the energy surface is too flat. If a peak is not easy to determine from a sparse NEB add more images."

**The test, at refinement level L,** on a converged band with K interior images:
- **Peak:** the highest interior image `p`.
- **Ill-defined** when either of these holds:
  - **edge:** `p` is the first or last interior image and the adjacent end is the original reactant or product. A zoom's window end that is a parent image is not an original end, and there the margin alone decides;
  - **margin:** `E[p] − max(E[p−1], E[p+1]) < ΔE_ill(L)`, with `ΔE_ill(L) = max(0.5 × (Δs_L / Δs_0)², 0.005)` kcal/mol. Δs is the level's mean arc-length spacing between adjacent images (Å, the band's own Cartesian rows), and Δs_0 is the first band's.
- TJ's answers: Q2 "A: 0.5 kcal/mol + edge (Rec)", Q3 + TQ3 "Zoom band + scaled", TQ6 "A" (floor 0.005 kcal/mol, at most 2 zooms).

**The zoom.** When the peak is ill-defined, a new CI-NEB runs only between the peak's two neighbouring images:
- the two neighbours are held fixed and not relaxed;
- K = 9 interior images are placed by arc length along p−1, p, p+1;
- the climbing image is on, at the driver's existing settings;
- at most `BAND_MAX_REFINEMENTS = 2` zooms run;
- an edge peak zooms between the band end and the peak's inner neighbour.

**The hand-off** is the climbing image of the last converged level, else its highest image. The profile, the barrier and `image_energies_eh` stay the first band's. A band still ill-defined after two zooms is recorded `peak_ill_defined: true`, not hidden.

**Why these numbers.**
- **0.5 kcal/mol** was measured on the 24 converged first-panel Pd bands. The three verified runs have peak-minus-neighbour 2.46, 0.74 and 0.76 kcal/mol, so 0.5 refines none of them. It flags arbr/F (0.29), ari/H (0.06), and arar/F and arar/H (edge peaks at 0.38 and 0.23).
- **The spacing scale:** near a smooth top the margin falls with the square of the image spacing. A fixed 0.5 would therefore fail every zoomed band by construction (red team F2, Appendix A1).
- **The floor, 0.005 kcal/mol** (about 8e-6 Eh, roughly 8× GFN2's SCC energy convergence at `--acc 1.0`), keeps a second zoom from calling a peak clear on energy noise (TQ6).
- **What it means:** a smooth, genuinely flat top fails at every level and ends `peak_ill_defined: true`, as TJ's "too flat" should. A one-image spike is not flagged.

**Stated limits.**
- The threshold was chosen on the same panel the re-run scores, so the 25 runs are in-sample for it. The Pd held-out, reported on its own line, is the out-of-sample evidence (red team F12).
- The zoom is local: a lower hump elsewhere on the band is never refined.

Source: mission release-0.7.0 §2.4 R32 (C2, C3, F2, F12, F17), R33, R35; slice OPR.0.7.0.43.
