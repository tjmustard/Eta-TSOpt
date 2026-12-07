**Context.** TJ's v0.6.0 Q1 answer: "A: own calc + open SI (Rec)" (row qitem-20261207115458-c6b1035d). He was told that A overturns ADR-0040's "no geometry shipped".

**Decision (amends ADR-0040; ADR-0040's node is not edited).**
- `conserved_cores.json` ships `core_coords`: a few active-core atoms per template, in the centroid frame. They are our own computation (`computed`) or open-licence SI (`lit`).
- The miner and `motif_priors.json` stay statistics-only.
- The learned loop (candidates file and `learned_priors.json`) stores scalars per key, never coordinates. A guard test enforces this.

**Source:** mission release-0.6.0 §5.3, §5.7.
