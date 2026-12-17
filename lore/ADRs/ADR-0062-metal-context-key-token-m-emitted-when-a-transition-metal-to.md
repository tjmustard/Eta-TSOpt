# Metal-context key token: `@<M>[+<M>…]`, emitted when a transition metal touches an active bond (supersedes ADR-0054; amends ADR-0036)

**Grammar (batch 1's, kept).** A key may end in `@<ctx>`: one or more transition-metal symbols (`matcher._TRANSITION_Z`), sorted, unique, joined by `+`. `parse_key` strips the context at the last `@` first, then parses the rest exactly as today (descriptor regex, `A <= B`, `canonical_order`); reversal of an angle or dihedral never moves the context (F32). `ParsedKey.context` carries it; `without_ring()` and `element_cn()` keep it, so no lookup level crosses a context. Organic keys are byte-for-byte unchanged.

**Emission (changed, F25).** `diff_reactant_product` appends `@<ctx>` to every key it emits when `ctx` = the transition metals that are an atom of a forming or breaking bond **or bonded, in R or in P, to an atom of one**. So a run diff whose metal only touches the active atoms (an RE, a pre-complex) still carries the token, and a metal run can never seed from an organic row. The key used for a prior comes from the key geometry (separated end points, ADR-0041 meaning).

**Family.** A key's family is its context; Pt and Ir count as one family. The three shipped Pd `lit` keys and the Pd + CH3Cl gap are re-keyed to their `@Pd` form by a committed script; values and records unchanged.

Source: release-0.7.0 replan R1, F2, F25, F32; red team pass 2 §0 F2.


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
