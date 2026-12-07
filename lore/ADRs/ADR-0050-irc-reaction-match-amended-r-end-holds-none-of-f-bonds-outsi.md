**Context.** Replan R2 of mission release-0.6.0 (the lead's row qitem-20261207132240-004510a6fd283885). The builder of slice 02 found two defects in the match rule that ADR-0047 states:
- **An empty F never matched.** The R-end test "not every bond of F is present" is false when F is empty, so a pure bond breaking always failed.
- **A larger exchange matched.** Bonds outside F ∪ B were ignored, so with F={AC} and B={AB,CD}, IRC ends AB+CD and AC+BD passed.

**Decision.** This replaces ADR-0047's paragraph on the match rule. The rest of ADR-0047 stands: success means converged, IRC-verified and reaction-matched, and a mismatch escalates.

The rule works over the R/P diff's forming set F and breaking set B, which are never both empty, using the covalent graphs of the two IRC ends. The ends may be either way round, and all three conditions must hold:
1. one end is the P-end: every bond of F is present and no bond of B is present;
2. the other is the R-end: every bond of B is present and no bond of F is present;
3. the bonds outside F ∪ B are the same set at both ends.

**What follows from the rule:**
- An empty F or B needs no special case.
- Rule 3 compares the IRC ends with each other, not with the caller's R. A pre-complex is therefore ignored, as ADR-0047 intended, but a bond that changes along the IRC outside the diff is a mismatch.
- An end that holds only part of F (a stepwise intermediate) is a mismatch: success needs the elementary step that turns the caller's R into P.

**Prototype (throwaway):** on the core surrogate, the AC1 and AC2 ends match under both rules, and the test (g) case mismatches under both. On edge sets, the amended rule:
- accepts the pure breaking (the old rule refused it);
- refuses the AC+BD exchange, a spectator that forms along the IRC, and a partial-F end (the old rule accepted all three);
- accepts a pre-complex present at both ends.

**Source:** mission release-0.6.0 §2.3 F5, §2.4 R2; slice 02 items 6 and 13.
