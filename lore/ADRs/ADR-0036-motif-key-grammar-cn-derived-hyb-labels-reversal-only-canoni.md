**Context.** TJ's handoff (§2.1) fixes the bond key `{elem}_{hyb}_cn{cn}--{action}:{ring_tag}--{elem}_{hyb}_cn{cn}` but leaves `hyb` for non-carbon atoms, the angle and dihedral canonical form and the coupled set undefined (red team F9, F17).

**Decision (PROPOSED, resolve, release-0.5.0 §5.2).**
- `hyb` is a label derived from (element, reactant cn): H `s`; transition metals `sd`; otherwise cn 0 `none`, 1 `term`, 2 `sp`, 3 `sp2`, >= 4 `sp3`. It is a coordination proxy, not chemical hybridisation, and carries no information beyond element and cn.
- Bond keys order A <= B as strings. Angles and dihedrals are canonical under reversal only (the vertex never moves); ties go to the smaller atom-index tuple.
- The coupled set: angles between two active bonds sharing one atom unless the outer pair is bonded in R ∪ P (closed triangle); one ring dihedral across each forming bond in a 4–7+ ring.
- No per-atom charge in the key (not derivable from geometry; not in TJ's format). `concerted` is reserved and never emitted until TJ defines it.

**Consequences.** Golden literal keys are asserted on the SN2, DA and Pd fixtures. Cl- cn0 and a Cl radical share a key (a known limit).
