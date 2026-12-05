## Context

Slice 05 (OPR.0.1.0.5, audited PASS at 0688aba) left two limits in the geodesic internals. Dihedrals over angles > 175° are dropped and nothing replaces them, so allene (15 vs 12) and 2-butyne (24 vs 23) raise `CoordinateRankError`. The joining distance's Morse weight underflows the 1e-6 SVD cut-off, so two H₂ raise from about 6 Å. TJ decided "B: fix both now" (advisor row qitem-20261205045550-283c9e0c). The mission's replan is R3.

## Decision

- **Rank-completing rule: primitives, not Cartesian rows.**
  - Rule 5b adds dihedrals i–a₀–a_p–l across each maximal linear chain a₀…a_p.
  - Rule 5c adds one out-of-plane dihedral at each three-neighbour atom that no dihedral has as an inner atom.
  - Both are ordinary `dihedral` primitives (weight 0.25), so they are invariant to rigid motion, use the existing analytic B, and add no type.
- **Joining-weight floor.** A fragment-joining distance gets weight max(Morse, `JOIN_WEIGHT_FLOOR`). `JOIN_WEIGHT_FLOOR` = exp(−MORSE_ALPHA·(DISTANCE_CUTOFF_FACTOR − 1)) ≈ 0.0926, the weight a rule-2 distance has at its own cut-off, so a joining edge never counts for less than the weakest ordinary distance.
- **Honest rank.** The completeness check counts the rank of B·P, with the unit-mass rigid modes projected out. Linear-bend rows use fixed Cartesian axes and leak into rotations: on 1,3-dimethylallene the raw rank is 34 against 33 expected.

## Alternatives rejected

- **Cartesian fallback rows on a deficit.** They are not invariant to rigid motion, so they would mix rotations into the internal space and defeat the rank check.
- **A tiny floor (≈1e-5) that keeps slice 05's 5.0 Å weight.** It reaches rank but leaves σ ≈ 1e-5, so the B⁺ amplification along the joining direction is ~1e5.
- **No floor, documented limit (TJ's option A).** TJ chose B.

## Consequences

- **Measured gains (prototype, ~/.hacf/ts-hacf/drafts/release-0.1.0/r3/proto_r3.py).** Allene, 2-butyne, ketene, butatriene, 2,4-hexadiyne, 1,3-dimethylallene, formaldehyde and two H₂ at 6–20 Å all build, with σ_k(B·P) ≥ 0.092. AC2 and every geometry that already built are unchanged.
- **The weight at 5 Å rises.** The joining weight for two H₂ at 5.0 Å goes from 9.4e-6 to 0.0926. Slice 08 updates the one slice-05 test that pinned the old value.
- **Far fragments stay in the metric.** Their joining distance no longer decays below 0.0926. This is the cost of keeping them in rank.
- **One gap remains.** A three-neighbour atom whose three neighbour rotations all have a linear angle gets no out-of-plane dihedral; the rank check still reports it.
