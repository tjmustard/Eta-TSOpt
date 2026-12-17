# R17: a new Pt/Ir gate reaction, a proposal (paper only)

**What this is for.** TJ picked "B: new Pt/Ir reaction (Rec)" (advisor row `qitem-20261209210818-0c08d509`). This file lists the candidates so TJ can pick one. **Nothing is built or compiled until he picks.** The pick then gets the cheap GFN2 relax check (as slice 24's `rc`) before it counts as the gate's Pt/Ir item.

- **Asked by:** orch-lead, row `qitem-20261209210850-23971df4`, relaying the advisor's DO: "1–2 Pt or Ir oxidative additions, each with a documented reactant minimum and a real barrier … the paper, the level and the licence verdict, checked before you read any SI. NC/ND sources follow D3: facts only, start constraints."
- **Written by** spec-resolve, 2026-12-09, at HEAD `096397b`. Nothing was run.

## 0. Why `pt_oa_sih` failed, and what a replacement needs

- **The failure.** `pt_oa_sih` (Pt(PH₃)₂ + PhSiH₃) has no η²-silane well. GFN2 and UMA both slide from Si–H 1.70 Å to the product (2.69 and 2.58 Å; `measure/4-pt-frozen/pt_oa_sih/run.json`, `measure-r14/4u-pt-uma/pt_oa_sih/run.json` @ `ac1e13d`). The MP4 and DFT literature on Pt(PH₃)₂ + SiH₄ agrees: a van der Waals precursor and a reactant-like TS of about 1 kcal/mol (R14 part 1 §0).
- **What the gate needs** (mission §5.10, §5.12): a closed-shell reaction whose run reactant is a **complexed η² end point that is a minimum** and whose product is a minimum, so the relaxed ends keep distinct graphs. "Documented" here means a paper that located that precomplex as a minimum **and** a TS between it and the product.

## 1. Candidate 1 (recommended): Pt(0) + benzene C–H oxidative addition through an η²-arene minimum

- **Reaction:** Pt(H₂PCH₂CH₂PH₂) (Pt(dhpe)) + C₆H₆ → η²-C₆H₆ complex → cis-Pt(H)(C₆H₅)(dhpe).
- **The paper:** M. Reinhold, J. E. McGrady, R. N. Perutz, "A Comparison of C−F and C−H Bond Activation by Zerovalent Ni and Pt: A Density Functional Study", *J. Am. Chem. Soc.* **2004**, 126, 5268–5276, doi:[10.1021/ja0396908](https://doi.org/10.1021/ja0396908).
- **The level:** DFT (the abstract says "density functional theory"). The functional and basis are in the full text, which I could not open (ACS returned 403). They are therefore **not stated here**. [confidence: high that it is DFT; the exact level is unknown]
- **Evidence, from the abstract** (White Rose record eprints.whiterose.ac.uk/6909, and search abstracts):
  - **Reactant minimum:** oxidative addition of the C–H bond of C₆H₆ "proceeds via initial exothermic formation of an η²-coordinated arene complex" at M(dhpe), M = Ni, Pt. [confidence: high; abstract]
  - **Real barrier:** "two distinct transition states have been located on the potential energy surface between the η²-coordinated arene and the oxidative addition product". The lower one has an η³-arene. [confidence: high; abstract]
  - **Product:** C–H activation is exothermic only for Pt, not for Ni. So the Pt product is a minimum below the precomplex. [confidence: medium–high; abstract wording, values not read]
  - **No σ-C–H intermediate:** the paper says none exists on this surface, so the η²-arene is the only precomplex. [confidence: high; abstract]
  - **Not read:** the barrier heights and the geometries. The abstract gives no number.
- **Licence verdict (rule 9; TJ's D3 and D7):**

  | Source | Licence | Where read | Date |
  |---|---|---|---|
  | Reinhold 2004, JACS | **none stated.** The White Rose record shows no article licence, and "A full text copy of this item is not currently available"; ACS's page returned 403. ACS journal articles carry publisher copyright unless marked open, and none is marked. | eprints.whiterose.ac.uk/6909 (landing page only), 2026-12-09 | 2026-12-09 |

  - **Verdict: restricted (`none-stated`)** under §5.21. That means **facts only, start constraints** (D3-A).
  - **No SI was opened, and none will be.** Only the abstract was read.
  - **What TS takes:** the choice of reaction and the fact that the precomplex and the TS exist. No geometry, energy or number enters a table, a fixture or a start. The fixture is built by TS's own generator.
  - **Under §5.21's steering rule,** a run is flagged only by the DOIs of the priors it seeds from. This paper seeds nothing, so the Pt computed priors carry no restricted source. If TJ reads "chosen from a restricted paper" as steering, the item and its priors would be dropped from a commercial build; **that reading is TJ's call.**
- **How it fits the gate:**
  - **Same pattern as the Pd gate item.** This is a π pair over C_ipso–C_ortho, like `pd_oa_arcl`, with C–H in place of C–Cl. `make_metal_fixtures.py` already places π pairs (§5.10), so a `pt_oa_arh` builder is a small extension of the Pd one.
  - **Run diff:** C–H breaking, Pt–H forming, Pt–C_ortho breaking.
  - **Expected `@Pt` keys** (the shape only; the goldens are derived when built): `C_sp2_cn3--breaking:ring3--H_s_cn1@Pt`, `H_s_cn1--forming:ring3--Pt_sd_cn4@Pt`, and a C–Pt bond key.
  - **Size:** 25 atoms (Pt, dhpe 12, C₆H₆ 12), against `pt_oa_sih`'s 24. Charge 0, multiplicity 1 (Pt(0)→Pt(II), closed shell).
  - **Panel (slice 14):** the para substituent on the arene (C₆H₅X, X ∈ {H, Me, OMe, F, CF₃}), activating a C–H meta to X so every active atom keeps the same descriptor. **The Pt/Ir held-out** (§5.14, now `pt_oa_sih` + H–SiCl₃) would change too, for example to a heteroarene C–H. Both are R14 part 3 / slice 14 changes.
  - **The hard counts** (§5.14 AC1: organometallic ≥ 40 across all five families): the Pt item yields 3 bond keys, as `pt_oa_sih` did, so the count is unchanged.
  - **The ligand is dhpe, not PH₃.** That keeps the paper's model, and the chelate fixes the cis-P₂ bite that makes the 14-electron fragment bent. A PH₃ version would not be the documented system.
- **Cost at GFN2, an estimate:** 25 atoms ≈ `pt_oa_sih`'s 0.36 s per gradient (`pt_oa_sih/H/verdict.json`).
  - The relax check (≤ 402 gradients): **≈ 1–3 min.**
  - A full gate item at slice 23's limits: the same order as the Pt attempt, minutes typically and ≈ 3 h worst case.
- **Risk:** GFN2 may not keep the η²-arene as a minimum, or may put the Pt–H/C–H crossing in a different place. That is exactly what the relax check measures before the item counts.

## 2. Candidate 2: the same paper, C₆F₆ C–F oxidative addition at Pt(dhpe)

- **Reaction:** Pt(dhpe) + C₆F₆ → η²-C₆F₆ complex → cis-Pt(F)(C₆F₅)(dhpe). The paper, level, evidence and licence are Candidate 1's.
- **Evidence, from the abstract:** the same η²-arene precomplex and two located TSs. C–F addition "is exothermic for both metals, but the barrier is much higher for Pt", which the authors attribute to 5dπ–pπ repulsion. [confidence: high; abstract]
- **Why list it:** the higher barrier makes a reactant that holds in a relax more likely, and the product is also exothermic.
- **Why it is second:**
  - the panel's para-substituent rule fits poorly on C₆F₆ (it would need C₆F₅X);
  - a C–F key adds a halogen descriptor that only this item would use;
  - GFN2 on a perfluoroarene at Pt is less tested than on C–H.
- **Size, cost and fit:** 25 atoms, charge 0, multiplicity 1, the same cost as Candidate 1. The keys are C–F breaking, Pt–F forming and Pt–C breaking.

## 3. Considered for Ir and not proposed

| System | Why not | Source (licence: none stated; abstract or secondary only) |
|---|---|---|
| Vaska's complex + H₂, trans-IrCl(CO)(PH₃)₂ (also panel type `ir_oa_hh`) | A concerted addition from separated reactants, barrier 14.1 kcal/mol for X = Cl at the ab initio level. **No η²-H₂ precomplex minimum is documented** in what I could read, so the gate's complexed start is not a documented minimum. | Abu-Hasanayn, Krogh-Jespersen, Goldman, *Inorg. Chem.* **1993**, 32, 495 (an aggregator abstract; the citation is from a reference list, not verified at the publisher) [confidence: medium] |
| CpIr(PH₃) + CH₄ (also the shape of panel type `ir_oa_ch`) | A DFT study of the reverse reaction found **no σ-CH₄ minimum for Ir** (Rh has one). | Search abstract of a DFT study of [CpM(PH₃)(CH₃)(H)], M = Co, Rh, Ir; I did not identify the paper by DOI [confidence: medium–low] |
| [Cp*(PMe₃)Ir(CH₃)]⁺ + CH₄ (σ-complex, then Ir(V)–H) | A σ-methane complex exists, but **the OA product, the Ir(V)–H, is very shallow**, and trajectories skip it. For the related (acac)₂Ir(CH₃) + CH₄, the Ir–H intermediate is 0.1 kcal/mol above its TS on the electronic surface. A product end that falls through is the same failure as `pt_oa_sih`. It is also cationic. | Strout, Zarić, Niu, Hall, *JACS* **1996**, 118, 6068, doi:10.1021/ja961057h (record only); Carlsen, Jenkins, Ess, *Faraday Discuss.* **2019**, doi:10.1039/C9FD00035F (abstract via search; RSC page 403); Carlsen, Maley, Ess, NSF PAR accepted manuscript 10245290 (read, text only) [confidence: medium] |

**A note for slice 14, not changed here:** the panel types `ir_oa_hh` and `ir_oa_ch` carry the same "is the η² start a minimum?" risk as `pt_oa_sih`. The rows above are the evidence. It would be cheap to give each the same relax check before the Pt/Ir panel runs. This is the lead's call, for the pre-panel replan.

## 4. Recommendation [resolve's, for TJ through the advisor]

1. **Pick Candidate 1**, Pt(dhpe) + C₆H₆ C–H oxidative addition (`pt_oa_arh`):
   - it is the only candidate here whose precomplex minimum, TS and exothermic product are all stated in one paper's abstract;
   - it reuses the Pd item's π-pair construction;
   - it keeps the panel's para-substituent rule;
   - its relax check costs minutes.
2. **TJ's licence call:** the paper is `none-stated`. Under D3 that means facts only and no SI, which is all this needs: TS takes the reaction and nothing numeric. Confirm that choosing a reaction from a restricted paper does not count as steering under §5.21; otherwise the Pt priors would be dropped from a commercial build.
3. **After the pick:** one small slice like slice 24, which builds the fixture under `research/`, then runs the GFN2 relax check of both ends with slice 24's rule adapted: the η² bonds kept in R, and the diff exactly C–H breaking, Pt–H forming and Pt–C_ortho breaking. On a PASS, R14 part 3 places it as the gate's Pt/Ir item and recompiles slice 14's Pt member and held-out.

## 5. What was done, and what was not

- **Read:** the mission §5.10, §5.12, §5.14 and §5.21; slice 14's key list; `measure-r14/MEASURE_R14.md`; R14 part 1.
- **Web:** search abstracts, the White Rose landing page for Reinhold 2004, and the NSF PAR accepted-manuscript text of Carlsen, Maley and Ess (a paper, not code). No SI and no code were opened. ACS and RSC returned 403.
- **Not done:** no calculation, no fixture and no compile. The barrier values and DFT levels in the full texts were not read, so none is quoted.

**Sources:**
- [Reinhold, McGrady, Perutz 2004, White Rose record](https://eprints.whiterose.ac.uk/6909/) · [doi:10.1021/ja0396908](https://doi.org/10.1021/ja0396908)
- [Strout et al. 1996, record](https://cherry.chem.bg.ac.rs/handle/123456789/2242)
- [Carlsen, Jenkins, Ess 2019, Faraday Discuss.](https://pubs.rsc.org/en/Content/ArticleLanding/2019/FD/C9FD00035F)
- [Carlsen, Maley, Ess, NSF PAR 10245290](https://par.nsf.gov/servlets/purl/10245290)
- [Vaska-type H₂ addition abstract (aggregator)](https://data.zhenzhi.com/details/1/997656209)
