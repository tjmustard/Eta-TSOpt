# Metal reactions: keys from separated end points; runs from the reactant side complexed and GFN2-relaxed (supersedes ADR-0055; amends ADR-0041)

- **Key geometry** (unchanged from ADR-0055): separated R and P, fragments 4.0 Å apart, as ADR-0041. Keys, panel observations' atom indices and the held-out comparison come from its diff. A prior keeps ADR-0041's meaning.
- **Run geometry (changed, F25):** only the reactant side is complexed. Where the key R has two fragments, the substrate is placed η² over the metal through the two atoms the type names, each contact at the covalent-radius sum (batch 1's construction rule). Where the key R is one complex (RE, cycloreversion), the run R is the key R. The run P is always the key P. The product is never complexed: batch 1's RE product complex stripped the metal from the run diff and seeded Pd/Ni RE runs from organic ωB97x rows (red team M3).
- **The Pd–Cl capture (stated, not tuned).** With the rule above, Pd–Cl in the Pd(PH₃)₂/PhCl pre-complex is 2.82 Å, inside 1.30 × 2.19 = 2.847 Å, so the constructed run R has no forming bond. The run end points are therefore **relaxed by GFN2** (the package's `GeodesicMinimizer` at its defaults) before the band, and the route's `--reactant/--product` are the relaxed minima, so the IRC reaction match (ADR-0050) is judged against minima and not against a constructed contact. The relaxed run diff is recorded; it must carry the metal token, and relaxed R and P with equal graphs is a FAIL (`endpoints_same_graph`). Neither is ever a source of keys.
- **A computed entry never fills a gap** (kept).

Source: release-0.7.0 replan R1, F3, F25; red team pass 2 §0 F3 (M2, M3).


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
