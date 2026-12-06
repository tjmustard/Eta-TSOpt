**Context.** AC2 needs SN2 and Pd oxidative-addition R/P pairs with no third-party geometry; the 1.30 bond rule decides the answer near its threshold (red team F10). The Diels-Alder pair exists (ADR-0034).

**Decision (PROPOSED, resolve, release-0.5.0 §5.3).**
- SN2: CH3Cl by RDKit ETKDG seed 20261206 + MMFF, Cl- placed on the axis at 3.5 Å; the product is the Walden-inverted mirror.
- Pd: separated Pd(PH3)2 + PhCl -> cis-Pd(PH3)2(Ph)Cl. PhCl and PH3 by ETKDG seed 20261206 + MMFF; Pd–P, Pd–C and Pd–Cl are Pyykkö covalent-radius sums (a stated rule); Pd at 4.0 Å above C ipso in R; square-planar product.
- Diels-Alder: reactant + product_nearest, unchanged.
- Margins: every bonded pair <= 0.90 × its threshold and every other pair >= 1.10 ×, in R and P, tested.

**Consequences.** Fixtures are reproducible byte for byte from committed generators; PhCl was chosen because it is the Pd case with a cited TS geometry.
