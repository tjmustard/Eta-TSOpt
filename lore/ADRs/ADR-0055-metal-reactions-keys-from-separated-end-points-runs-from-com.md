**Context.** release-0.7.0 F3. An η² pre-complex built at the covalent-radius sum is bonded under the 1.30 rule, so its graph changes the active bonds and the keys (aryl C goes to `C_sp3_cn4`, landing on the Pd + CH3Cl gap key). But a run from separated fragments cannot pass the IRC reaction match (ADR-0050) when the IRC's R-end is an η² complex, since it then holds a forming bond.

**Decision.** Two geometries per metal reaction, same atom order, made by one seeded in-repo generator:
- the **key geometry**: separated reactants and separated products (ADR-0041's pattern, unchanged meaning: a prior is the TS length of a bond that forms or breaks between separated R and P). Keys, the AC2 fixture and the panel's observations come from it;
- the **run geometry**: the complexed end points (η² pre-complex; for RE, the η² product complex), placed with every metal–contact distance at the covalent-radius sum (a stated construction rule, not a chemical value). It is the band's end points and the `route --reactant/--product`, so the IRC match is judged against the states the IRC reaches.
A computed entry never fills a gap (any gap).

**Consequences.** Amends ADR-0041 (which specifies separated reactants for fixtures; still true for keys). The science of what a prior means is unchanged, so this is mechanical. With run-geometry keys, Tier 1.5 finds no prior and the band guess drives Tier 2-direct and Tier 3.
