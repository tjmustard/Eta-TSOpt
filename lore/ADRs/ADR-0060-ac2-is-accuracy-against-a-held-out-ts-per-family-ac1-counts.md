# AC2 is accuracy against a held-out TS per family, and AC1 counts one per key (Q3-C; relates ADR-0059)

TJ, Q3 (row qitem-20261207225731-3a0a5ae6): "C: accuracy vs held-out TS": predictions within 0.12 Å of a held-out verified TS per family, not in the panel, not a para-substituted twin. Q5 (row qitem-20261207230515-d3794274): eta's Martínez 2022 Ru TSs are committed as the Ru held-out only.

- **Held-out rule (F27, checked by script before any panel run):** the held-out's key geometry gives the same descriptor at every active atom as a panel member of the same type, and the multiset of descriptors within graph distance 2 of the active atoms differs from every panel member's. The choices are fixed in the mission: Pd 2-chloropyridine OA, Ni 2-chloropyridine OA, Pt/Ir HSiCl₃ OA at Pt(PH₃)₂, Rh the [5+2] RE from VCP + 2-butyne, Ru `TS_trans` and `TS_cis`. The first four are our own GFN2 runs (v0.6.0 success rule); Ru's are DFT (B3LYP-D3/LACVP**) and verified on the paper's word.
- **Ru panel matches the held-out (F21):** the Ru panel uses the held-out's own donor set, Ru 3-coordinate in the key geometry (`Ru_sd_cn3`), so its keys can hit.
- **The measure:** `inspect_reaction_priors(R_H, P_H)` at level 1; every active bond hits, and `|median − d_H| < 0.12 Å` per bond; the evidence line separates `miss` from `err` so a construction failure is not read as GFN2 error. Ru passes only if both TSs pass.
- **AC1 counts (F26):** organic = no context, every element C/H/N/O, n ≥ 10; organometallic/halide = a context or a non-CHNO element, n at or above its scheme's floor; one count per entry key; `comparisons` and gaps never count; metal cores per family (Pt and Ir one family). Hard: ≥ 150, ≥ 40, ≥ 15 across all five families. A shortfall is TJ's stall question, never a lowered target.

Source: release-0.7.0 replan R1, Q3-C, Q5-A, F21, F26, F27.
