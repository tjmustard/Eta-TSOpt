# R14 part 1: a level of theory for the Pt/Ir gate item (`pt_oa_sih`), a proposal

**What this is for.** It is the written proposal the advisor asked for, so TJ can pick the level for the Pt/Ir gate item. It is **not a compiled replan.** R14 compiles only after TJ's pick of level and his Ru decision are both relayed. No slice, gate rule or fixture changes here, and nothing was run.

- **Asked by:** orch-lead, row `qitem-20261209140143-7095e592`, relaying advisor row `qitem-20261209140053-d3663380e1eea518`.
- **TJ, verbatim:** **"Change the model"**.
- **The advisor's DO:**
  - keep the Pt/Ir gate reaction as defined;
  - propose one or two levels for that item only, each with its evidence, licence, cost and gate entry;
  - re-run the item-4 check (Si–H frozen, then released) at the new level before the item counts.
- **Written by** spec-resolve, 2026-12-09, at HEAD `501d687`.

## 0. Read this first: what the literature says about the reactant

The advisor asked for evidence that a level holds an η²-silane (σ-Si–H) Pt complex as a minimum. For this model system the published evidence is **against such a minimum**, and that holds at correlated and DFT levels, not only at GFN2:

- **Sakaki & Ieki, J. Am. Chem. Soc. 1993, 115, 2373–2381** ("Oxidative addition reactions of saturated Si–X bonds (X = H, F, C, or Si) to Pt(PH₃)₂. An ab initio MO/MP4 study"). Secondary sources quote these points:
  - Si–H addition of SiH₄ to Pt(PH₃)₂ has a very low barrier (ΔH‡ ≈ 2.9 kJ/mol);
  - the precursor complex "can be considered as a van der Waals complex";
  - the transition state is early, "the Si–H bond has only lengthened slightly compared to free SiH₄".

  I read the secondary sources, not the paper, so these values are **unverified against the original**. [confidence: medium]
- **Giorgi, De Angelis, Re & Sgamellotti, Chem. Phys. Lett. 2002, 364, 87–92** ("Oxidative addition of SiH₄ to Pt(PH₃)₂: a dynamical density functional study"). They ran static and dynamic DFT. From the abstract:
  - the addition "takes place via a reactant-like transition state leading directly to the more thermodynamically stable cis-[PtH(PH₃)₂SiH₃] square-planar product";
  - the reaction is exothermic by 22.2 kcal/mol, with a barrier of about 1.1 kcal/mol.

  I read the abstract only. [confidence: medium–high]
- **Experiment agrees.** Pt(0) bis-phosphine complexes react with primary silanes by oxidative addition to Pt(II) hydrido-silyl products. No σ-silane complex is seen (Inorganics 2017, 5, 72, doi:10.3390/inorganics5040072). The isolated Pt σ-silane complexes are **cationic Pt(II)** with carbene-type ligands, stable only below 0 °C (Ríos et al., Angew. Chem. Int. Ed. 2018, doi:10.1002/anie.201712791). [confidence: medium; abstracts]

**What it means for our item.** `pt_oa_sih` is Pt(PH₃)₂ + PhSiH₃, 24 atoms (`tests/data/metal/pt_oa_sih/H/r_run.xyz`), and its fixture starts deep in the addition. The fixture places Pt–H at 1.513 Å, Pt–Si at 2.390 Å and Si–H at 1.700 Å (`measure/4-pt-frozen/pt_oa_sih/run.json`, `distances.set`). Free Si–H is about 1.48 Å, and the published transition state is reactant-like, with Si–H barely stretched. The item-4 check starts at Si–H = 1.700 Å, so at a DFT-quality level it most likely starts **past** the transition state and again releases to the product (`falls_to_product`), as GFN2 did (Si–H → 2.69 Å). [confidence: medium; inference from the two papers above, not measured]

**So a level change alone is unlikely to rescue the item as defined.** Neither candidate below has evidence that it holds the η² reactant, and the evidence for this system points the other way. I propose them because the row asks for them, each with a cheap discriminating first step, and I flag two things for TJ:

1. **What "model" meant.** In this mission, "the models" are the chemical reaction models (§5.10; slice 14: "The models are fixed in mission §5.10"). The advisor read TJ's "Change the model" as the level of theory. If TJ meant the reaction model, the literature points to changes that make a σ-silane reactant more plausible:
   - an electron-poor or cationic Pt(II) centre;
   - a precursor or separated-reactant end point, in place of the η² complex.

   That is a different, TJ-level decision. **This is ambiguous in the relay, and only TJ can settle it.**
2. **The gate's PASS needs a reactant–product bond change.** If the new level also has no η² minimum, the relaxed ends again share a graph and `route` refuses them (`band:endpoints_same_graph`), whatever the level.

## 1. Candidate A: UMA `uma-s-1p2p1`, `omol` task (fairchem-core, user-installed)

- **Evidence for an η² minimum: none specific.** I found no paper, and we have no measurement. UMA's `omol` task is trained on OMol25 (ωB97M-V/def2-TZVPD), so at best it reproduces DFT, and DFT gives the reactant-like transition state above. **Expected item-4 outcome: `falls_to_product`.** [confidence: medium]
- **Why it is still a candidate:**
  - it is the only non-GFN2 level already wired into TS (`src/eta_tsopt/calculators/uma_runtime.py`, ported from eta at `3b6d17b`, MIT);
  - its weights are already on this host (`~/.cache/fairchem/models--facebook--UMA/…/uma-s-1p2p1.pt`);
  - it is cheap, so the item-4 check settles the question in minutes.
- **Licence (TS rule 9 record):**

  | Package | Version | Licence | Where read | Date |
  |---|---|---|---|---|
  | fairchem-core | 2.26.0 | MIT (`License: MIT License`) | `METADATA` in eta's `.venv/…/fairchem_core-2.26.0.dist-info` (read-only) | 2026-12-09 |
  | UMA weights `uma-s-1p2p1` | registry name | **FAIR Chemistry License v1** (custom; HF `license: other`; gated) | eta `docs/licence-inventory.md` @ `7f7332b` (TJ's own record; the HF cache holds no LICENSE file, so not read at the source) | 2026-12-09 |
  | fairchem-core's transitive deps | — | include MPL-2.0 and LGPL-2.1 packages (eta's gate exempts them for `mlip-uma`) | eta `pyproject.toml` @ `7f7332b`, `[tool.eta-rxncat.licence-gate.exempt]` | 2026-12-09 |

  **The verdict under rule 9:**
  - fairchem-core is safe;
  - the **weights' licence is neither safe nor copyleft-listed, so it is not safe until TJ says otherwise**;
  - TS's release licence gate is unaffected: ADR-0002 (TJ, "No extra; copyleft-free") keeps fairchem out of TS's dependencies. Users install it, as README.md:122 says.

  **Using UMA in a gate run is TJ's licence call.** TS already ships the adapter, so the open question is only its use as a gate level.
- **Cost per run on this host** (an estimate; nothing was timed):

  | Item | Value |
  |---|---|
  | Host | Intel Core Ultra 7 265 (20 CPUs), RTX 5060 Ti 8 GB |
  | Per gradient, 24 atoms | ≈ 0.05–0.3 s on the GPU; ≈ 0.5–2 s on one CPU thread (estimate from model size, unmeasured) |
  | Model load | ≈ 10–30 s per process |
  | FD Hessian | 6N = 144 gradients, ≈ 10–45 s on the GPU |
  | GFN2 reference, Pt run | 127 relax gradients in 45.45 s ≈ 0.36 s per gradient (`pt_oa_sih/H/verdict.json`) |

  - **The item-4 check** (117 gradients at GFN2): **≈ 1–5 min**.
  - **A full gate item, worst case,** at slice 23's limits (`slices/23-route-wiring/SPEC.md` "Bound on calculator work"), about 32k gradients:
    - relaxes ≈ 130;
    - band ≤ 9002;
    - `guess` ≤ 101 + 34 × 144 + IRC ≈ 5.5k;
    - `scan` ≤ 12,060 + the same ≈ 17.6k.

    That is ≈ 0.5–3 h on the GPU, or ≈ 5–18 h on one CPU thread. A typical run, nearer Pd's 4.6k gradients, takes minutes.
  - **Host:** a GPU job shares the card with eta's jobs. The host job needs whatever GPU tag `host.yml` uses (not checked).

## 2. Candidate B: DFT through PySCF, B97M-V/def2-SVP with the def2 ECP on Pt, density-fitted

- **Evidence for an η² minimum: none, and the literature says DFT gives none for Pt(PH₃)₂ + SiH₄** (Giorgi et al. 2002, a reactant-like transition state, about 1.1 kcal/mol). **Expected item-4 outcome: `falls_to_product`.** [confidence: medium]
- **Why the candidate is still useful:** it is the reference level that UMA approximates. It is also the level a paper would accept, and it is a cross-check if TJ changes the reaction model (§0 point 1).
  - **The functional:** B97M-V, chosen because its VV10 dispersion is computed inside PySCF. PySCF's RKS gradient includes the NLC term (`pyscf/grad/rks.py:54-63`, read after the licence check). No D3/D4 package is needed: simple-dftd3 and dftd4 are LGPL-3.0, so not safe.
  - **The adapter:** eta's own MIT engine `src/eta_rxncat/engines/pyscf_gpu_cpu/engine.py` (eta `7f7332b`) already applies the def2 ECP rule (Z > 36) and density fitting. TS would port it with attribution.
- **Licence (TS rule 9 record):**

  | Package | Version | Licence | Where read | Date |
  |---|---|---|---|---|
  | pyscf | 2.15.1 | Apache-2.0 (`License: Apache-2.0`, classifier, `licenses/LICENSE`, `NOTICE`) | eta's `.venv/…/pyscf-2.15.1.dist-info` (read-only) | 2026-12-09 |
  | libxc, xcfun (bundled in that wheel as `pyscf/lib/deps/lib/libxc.so`, `lib64/libxcfun.so`) | as bundled | **not stated in the wheel: no licence file ships for them, and NOTICE does not name them** | the same wheel | 2026-12-09 |

  **The verdict under rule 9:**
  - pyscf itself is safe;
  - **the bundled libxc and xcfun are "unknown", so not safe until TJ says otherwise.** Their upstream projects are commonly cited as MPL-2.0, which is not on the safe list. I did not read their licence at the source.
  - eta's licence gate passes pyscf on wheel metadata alone (`7f7332b`, no exemption). It never looks at bundled shared libraries.
  - In TS, pyscf would be user-installed like fairchem (ADR-0002), so TS's own gate is untouched. **Its use as a gate level is TJ's licence call.**
- **Cost per run on this host** (an estimate; nothing was timed):
  - **The basis:** def2-SVP on 24 atoms is ≈ 245 basis functions (H 14 × 5, C 6 × 14, Si 18, P 2 × 18, Pt ≈ 35 with the ECP). Density-fitted meta-GGA + VV10.
  - **Per gradient:** ≈ 1–3 min on one thread, ≈ 10–30 s on 20 threads.
  - **The item-4 check** (≈ 117 gradients): **≈ 2–6 h on one thread**, or ≈ 20–60 min on 20 threads.
  - **A full gate item is not feasible:**
    - one FD Hessian is 144 gradients, ≈ 2.5–7 h;
    - Pd's measured band of 1784 gradients scales to ≈ 30–90 h;
    - the `guess`/`scan` worst case (≈ 23k gradients) runs to weeks.

    Using DFT for the whole item would need fewer band images, analytic Hessians or threads. Those are changes to gate limits, and TJ's.
  - **The GPU path is excluded.** gpu4pyscf's dependency chain carries a "BSD 3-clause Non-AI" package that eta exempts by TJ's decision (eta `pyproject.toml`). For TS that is not safe until TJ says otherwise.

## 3. How a new level enters the gate, for `pt_oa_sih` only

**Calculator selection.**
- **Today:** `run_metal.py` passes `--calc xtb` to `band_guess.py` and to `route` (`run_metal.py:98-99, 115-116`), and records `xtb_version`. `cli.py` `CALCULATORS` has only `xtb` and `leps` (`cli.py:63-66`).
- **What the gate slice would need:**
  - a `uma` backend in `CALCULATORS` (factory `UMARuntimeCalculator`, theory string `"UMA uma-s-1p2p1 (omol)"`), a `src/` change;
  - a per-reaction calculator map in `run_metal.py` (`pt_oa_sih → uma`, every other → `xtb`, as a literal table);
  - recording the model name and the checkpoint sha256 in `run.json` beside or in place of `xtb_version`.
- **The other four items** keep `--calc xtb` and GFN2, byte for byte. A test asserts the map's other four rows are `xtb`.
- For B, a ported `pyscf` backend would replace `uma` in this list.

**Keys.** The three `pt_oa_sih` `@Pt` keys come from bond graphs (slice 14 item 2 lists them), not from the level. The fixture is unchanged. Only the relaxed geometries, and with them `run_diff`, depend on the level.

**Priors: a real consequence, beyond "this item only".**
- **The record:** `computed` priors pin `theory "GFN2-xTB"`, `calculator "xtb"` and `xtb_version` (§5.11, `schema.py` `_REQUIRED["computed"]`).
- **The reuse:** slice 14 reuses the gate's H run as the `pt_oa_sih` panel member, beside the Me/OMe/F/CF3 runs and the H–SiCl₃ held-out.
- **The conflict:** if the H member runs at UMA and the rest at GFN2, `derive_panel_priors` mixes two levels in one key. `merge_priors` refuses one value from two sources, and the record cannot state a single theory.
- **The options, TJ's to decide:**
  - **(i)** run every `pt_oa_sih` panel member and the Pt held-out at the new level, and add that level's record fields to the `computed` schema, a slice 11/14 change;
  - **(ii)** do not reuse the gate's Pt run in the panel.

  I recommend (i) if the level changes. GFN2 cannot supply the H member it fails.

**Re-running item 4 at the new level (DO point 3).**
- **The setup:** slice 21's `measure.py` item 4 is hard-wired to `XTBCliCalculator` (its `run.json` `settings.XTBCliCalculator`), so it needs a calculator option. Keep the starting geometry (`r_run.xyz`), the Si–H target of 1.700 Å, the frozen primitive index `[0]`, `fmax` and every other recorded setting. Record the new calculator's identity.
- **One attempt.** Run it first, before any gate wiring: it costs minutes at UMA.
- **What it would show:**
  - `held` (Si–H stays near η² on release) means the item may proceed;
  - `falls_to_product` means the level does not rescue the item as defined, and the question returns to TJ (§0 point 1).

**Cost of the second Phase G.** Ru, Pd, Ni and Rh are unchanged at GFN2. The Pt item adds the candidate's cost above.

## 4. Recommendation [resolve's, for TJ through the advisor]

1. **Before picking a level, show TJ §0** and ask what "Change the model" meant.
   - The level of theory alone is unlikely to make `pt_oa_sih`'s η² reactant a minimum. The MP4 and DFT literature on Pt(PH₃)₂ + SiH₄ finds a reactant-like transition state and no σ-complex well. Experiment finds direct oxidative addition for Pt(0) bis-phosphines.
   - If TJ meant the reaction model, it is a different decision, and the gate reaction would change, against the advisor's DO point 1.
2. **If TJ confirms a level change: Candidate A (UMA `uma-s-1p2p1`)**, on two conditions:
   - **(a)** TJ's word on using FAIR-Chemistry-licensed weights for a gate run;
   - **(b)** the item-4 check at UMA runs first, as one host job of minutes.

   **Why A over B:**
   - it is already in TS;
   - it is cheap enough for the whole gate item at slice 23's limits (B is not, at about 30–90 h for the band alone);
   - it approximates the same DFT level B would compute.
3. **Candidate B (PySCF B97M-V/def2-SVP)** is for a cross-check of the item-4 result only. Its use needs TJ's word on the bundled libxc and xcfun libraries.
4. **Expect `falls_to_product` at either level.** If that happens, Pt stays a chemistry failure, not a search failure. The fix is then the reaction model or the gate's Pt item, and both are TJ's.

## 5. What was done, and what was not

- **Read:**
  - the mission SPEC §2.4 (R9–R13), §5.11, §5.12 and §5.17;
  - slices 14 and 23;
  - `MEASURE.md` item 4 and `measure/4-pt-frozen/pt_oa_sih/run.json`;
  - the Pt fixture and `pt_oa_sih/H/{run,verdict}.json` and `GATE.md`;
  - `run_metal.py`, `cli.py` and `calculators/` headers (TS's own);
  - eta read-only at `7f7332b` (`git show`, `git ls-files`, `git grep`, and the dist-info METADATA, LICENSE and NOTICE files in eta's `.venv`);
  - pyscf `grad/rks.py`, after its Apache-2.0 licence was confirmed.
- **Web:** search-result abstracts and secondary sources for the papers cited. No paper's full text was read.
- **Not done:**
  - no calculator run and no host job; every cost here is an estimate;
  - no Phase G, no slice compile and no other slice edited;
  - `spec/archive/`, `tests/candidate_outputs/` and the clean-room folder were not read.

**Sources:**
- [Giorgi et al. 2002, Chem. Phys. Lett. 364, 87](https://www.sciencedirect.com/science/article/abs/pii/S0009261402011533)
- [ResearchGate entry for the same paper](https://www.researchgate.net/publication/244134045_Oxidative_addition_of_SiH4_to_PtPH32_A_dynamical_density_functional_study)
- [D. Chan thesis, citing Sakaki & Ieki 1993](https://etheses.whiterose.ac.uk/id/eprint/14173/1/301683.pdf)
- [Inorganics 2017, 5, 72](https://doi.org/10.3390/inorganics5040072)
- [Ríos et al. 2018, Angew. Chem.](https://onlinelibrary.wiley.com/doi/10.1002/anie.201712791)
