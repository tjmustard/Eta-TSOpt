**Context.** Replan R7 of mission release-0.6.0 (the lead's row qitem-20261207193854-34ddb27250045109, after the slice 05 builder halted). ADR-0046 fits each fragment of a core match on its own, so a symmetry twin that reverses one fragment (the DA diene) but not the other (the ethylene) fits exactly as well as the intended map. ADR-0045's F1 rule checked eligibility on the single lowest-fit match. Float noise therefore chose between the twins:
- **On DA's own parent,** `[0,1,2,3,4,5]` and `[3,2,1,0,4,5]` both fit at 0.067768 Å. The twin, whose mapped actives are not the R/P diff, was picked, so the core read `active_mismatch`.
- **On isoprene + ethylene,** the right map won by about 1e-6 Å.

**Decision.** This amends ADR-0045's Tier 1 eligibility bullet (F1); the rest of ADR-0045 and all of ADR-0046 stand. When the router has a required bond set (the R/P diff's forming ∪ breaking, or the caller's bond actives), each template's match is chosen **by the active rule first, then by fit**:
- among the enumerated matches, keep those whose mapped active bonds equal the required set;
- take the lowest `fit_rmsd`, and break exact ties by the lexicographically smallest map-ordered `atom_map`, the rule `match_core` already uses;
- if no match satisfies the active rule, the lowest-fit match overall is kept, and the reason stays `active_mismatch`;
- `CORE_FIT_RMSD_MAX_ANG` then applies unchanged to the chosen match.

**The projection** re-matches with the same required set, so Tier 1 projects the map that eligibility chose. Without a required set (a `molecule` alone), matching is unchanged and a twin tie stays possible; F1 has nothing to check there.

**What this changes, and what it doesn't.** No constant is added or tuned. A template that was eligible before is chosen identically, because its lowest-fit match already satisfied the rule. Only a template that read `active_mismatch` can now be eligible, or read `fit_rmsd` if its matching twin fits worse than 0.5 Å.

**Source:** mission release-0.6.0 §2.4 R7; slice 05 items 10–12.
