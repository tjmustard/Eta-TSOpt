---
id: OPR.0.7.0.8
slice: 08-metal-fixtures-heldouts
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Write the deterministic metal fixture generator with the five Phase G gate types' key and run geometries and the four own-GFN2 held-outs, import eta's two Ru held-out TSs with their sources and key end points, and add check_heldout.py proving each held-out matches its panel's active descriptors and differs in neighbourhood, with no GFN2 run."
depends_on: [OPR.0.7.0.7]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/build_ru_heldout.py, research/cores/v0.7.0/tools/check_heldout.py, "tests/data/metal/**", "tests/data/heldout/**", tests/unit/test_metal_fixtures.py, tests/unit/test_heldout.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0063, ADR-0060, ADR-0041]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Metal fixtures, held-out references and the held-out check

## Intent

Write the deterministic metal fixture generator and, with it, the key and run geometries of the five Phase G gate types (all five substituents each) and the four own-GFN2 held-outs (Pd, Ni, Pt/Ir, Rh). Import the two Ru held-out TSs from eta (TJ Q5-A) with their `SOURCES.md`, build their key end points, and add `check_heldout.py`, which proves before any GFN2 run that each held-out has the same active-atom descriptors as its panel type and a different distance-2 neighbourhood. No GFN2 is run in this slice.

Mission `release-0.7.0` §5.1, §5.10, §5.14; findings F3, F16, F21, F25, F27; ADR-0063, ADR-0060. New in replan R1.

## 1. The Confidence Mandate

**Score: 9/10.**
- Models, η² atoms, charge and multiplicity per type are fixed in mission §5.10's table; the held-outs are fixed in §5.14. Construction is RDKit plus explicit metal placement at `SEPARATION_ANG` and radius-sum contacts (§5.1), so nothing is chosen at build time.
- Measured (prototype P2): every gate type's key graphs give the token-bearing keys of §5.12's table through today's `diff_reactant_product` with `@<M>` appended; the Ru held-out's Ru has neighbours C1, C24, S73 plus the ethylene in `TS_trans`, so `r_key` gives `Ru_sd_cn3`; charge 0 and multiplicity 1 (eta `case.yaml` at `4155601`).
- Measured (resolve prototype P3, replan R6): with item 1's η² rule on the RDKit substrates, Pd captures Cl in every `pd_oa_arcl` substituent and on 2-chloropyridine; Ni captures nothing; Pt and Ru capture nothing. The run goldens in item 7 follow from that. With item 5's rule, both Ru cases give exactly their intended graphs, and their key diffs give `ru_22_form`'s four keys.
- Below 10: the generator's 3D embedding of the metal complexes (RDKit has no metal force field) is placed by explicit geometry rules; the builder checks each fixture's graph against the stated model with the tests below rather than by eye. The ancillary ligands' placement is the builder's; the item 7 goldens catch any ligand–substrate contact.

## Mini-requirements

1. **`research/cores/v0.7.0/tools/make_metal_fixtures.py --rxn <rxn> [--sub <sub>…] --out tests/data/metal`** (RDKit, `FIXTURE_SEED = 20261207`, byte-deterministic, repo-relative paths): writes `tests/data/metal/<rxn>/<sub>/{r_key,p_key,r_run,p_run}.xyz` and `fixture.json` (rxn, sub, charge, multiplicity with its reason, the two η² atom indices or `null`, the active atom indices, the generator command). One atom order across the four files.
   - `r_key`, `p_key`: the separated end points (fragments `SEPARATION_ANG = 4.0` Å apart along a fixed axis), ADR-0041.
   - `r_run`: the reactant side complexed through the type's two named substrate atoms, each at `COVALENT_RADII_ANG[M] + COVALENT_RADII_ANG[X]` from the metal; equals `r_key` byte for byte where the key reactant is one complex (RE, cleave, `ru_22_rev`). `p_run` = `p_key`. The Pd–Cl capture in the complexed ArCl (2.82 Å < 2.847 Å) is accepted as the constructed graph (F3).
   - **Organic pieces (R6):** each organic substrate is `Chem.AddHs(Chem.MolFromSmiles(s))`, embedded by `AllChem.EmbedMolecule` with `ETKDGv3` and `randomSeed = FIXTURE_SEED`, then `AllChem.MMFFOptimizeMolecule` (MMFF94, defaults). These coordinates are kept as they are in `r_run`.
   - **η² placement (R6, the §5.1 contact rule; red team M2).** Name the two η² atoms A and B:
     - **A and B:** A is the one with more heavy-atom neighbours (ties: the lower index). C is A's lowest-index neighbour other than B. For ArX, A = C_ipso and B = the lowest-index ortho ring **carbon** (on 2-chloropyridine, C3, never N). For H–SiR₃, A = Si and B = the lowest-index H on Si.
     - **Distances:** M sits at |MA| = r_M + r_A and |MB| = r_M + r_B, in the plane through A–B along a unit vector n normal to A–B. Where r_A = r_B, M is over the A–B midpoint along n.
     - **π pair (C=C, aryl C–C):** n = ±unit((B − A) × (C − A)), the sp² plane's normal (the ring normal for an aryl). The face is the sign whose smallest ratio d(M, X) / (1.3 × (r_M + r_X)), over the substrate's other atoms X, is larger; ties go to +.
     - **σ pair (Si–H, C–H, H–H):** n turns about A–B in whole degrees φ = 0…359 from n₀, the unit component normal to A–B of (A − C); with no C (H₂), of +x, else +y. The chosen φ has the largest such smallest ratio; ties go to the smaller φ.
     - **The metal fragment** is placed rigidly with M at that point and its other ligands away from the substrate. A ligand atom within its bond limit of a substrate atom shows up in the item 7 run golden as an extra bond, so the test fails.
     - **Captures, measured (P3) and accepted as the constructed graph (F3):** Pd–Cl 2.820–2.822 Å, under its 2.847 Å limit, so Pd **captures** Cl, on every substituent and on 2-chloropyridine. Ni–Cl is 2.752–2.753 Å, over its 2.717 Å limit, so Ni **does not**. Pt (every substituent and H–SiCl₃) and Ru (every olefin) capture no substrate atom.
   - Substituents `H, Me, OMe, F, CF3` at the type's remote site (§5.10).
2. **Written in this slice:** the five gate types `pd_oa_arcl`, `ni_oa_arcl`, `pt_oa_sih`, `rh_52_re`, `ru_22_form`, all five substituents each (25 fixtures); and the four own held-outs under `tests/data/heldout/<family>/` in the same four-file layout: Pd `pd_oa_arcl` on 2-chloropyridine, Ni `ni_oa_arcl` on 2-chloropyridine, Pt/Ir `pt_oa_sih` with H–SiCl₃, Rh `rh_52_re` from VCP + 2-butyne. Each panel slice adds its family's other types.
3. **`ru_22_form` model (F21):** the held-out's donor set, built from `TS_trans`'s ligand graph: NHC N-substituents → methyl, the alkylidene substituent → H (Ru=CH₂), the κ¹-S chelate kept as in the TS; Ru 3-coordinate in `r_key` (`Ru_sd_cn3`); charge 0, multiplicity 1. The olefin `CH2=CH-R` carries the substituent (R ∈ {H, Me, CH2OMe, CH2F, CH2CF3}).
   - **Ligands (R6; the SPEC wins over prototype P2).**
     - **The NHC** stays as `TS_trans` has it, with its saturated C26H₂–C27H₂ backbone; only its N-substituents become methyl.
     - **The S ligand** is the whole bis(2-mercaptoimidazolyl)methane as in the TS, κ¹ through S73.
     - **P2's IMe and its one-ring S model are not used.** They gave the same active-atom descriptors (Ru `Ru_sd_cn3`, C1 and both olefin carbons `C_sp2_cn3`) and the same keys. The `test_active_descriptors_equal_across_substituents` test and `check_heldout.py` assert the descriptors equal the held-out's.
   - **Regiochemistry:** Ru bonds the CHR carbon (C_α), and the methylidene C1 bonds the CH₂ terminus (C_β). This is the ring Ru–CH₂–CH₂–CHR that slice 16's `ru_22_rev` opens.
4. **Ru held-out import (TJ Q5-A):** `tests/data/heldout/ru/TS_trans.xyz` and `TS_cis.xyz`, byte copies of eta `tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/` at `4155601` (`git -C <eta> show 4155601:<path>`; read-only), and `tests/data/heldout/ru/SOURCES.md`: DOI `10.1021/acs.jpca.1c09336`; article CC BY 4.0; SI with no licence of its own; TJ's reading (row `qitem-20261207230515-d3794274`, held-out use only, never shipped); B3LYP-D3/LACVP**; SI pp. S17/S21; the eta path and commit. No home path in either file.
5. **`research/cores/v0.7.0/tools/build_ru_heldout.py`** (rewritten in R6) writes `r_key.xyz` and `p_key.xyz` for each case.
   - **What the lengths are:** construction lengths for the graphs, never chemical values. r_Ru = 1.25 and r_C = 0.75 (`COVALENT_RADII_ANG`); a bond limit is `COVALENT_FACTOR` (1.3) × the radius sum.
   - **Indices:** 0-based, asserted against the elements before use (Ru 0, C 1, C 94, C 95). No atom is reordered.
   - **Pairing, per case, read from eta's `case.yaml` `forming_bonds`.** F is the ethylene carbon that bonds C1; K is the other one, which bonds Ru.
     - `TS_trans` (`[[1, 94]]`): F = C94, K = C95. It forms C1–C94 and Ru–C95 and opens Ru–C94.
     - `TS_cis` (`[[1, 95]]`): F = C95, K = C94. It forms C1–C95 and Ru–C94 and opens Ru–C95.
     - **Asserted on the TS:** d(C1,F) < d(C1,K) and d(Ru,K) < d(Ru,F). For trans, 2.181 < 2.831 and 2.110 < 2.339; for cis, 2.091 < 3.028 and 2.126 < 2.333.
     - **The moving H:** H(F) and H(K) are the H bonded to F and K in the TS's covalent graph (C94: H96, H97; C95: H98, H99).
   - **`r_key.xyz`:** F, K, H(F) and H(K) are translated 4.0 Å along unit(midpoint_TS(F,K) − Ru). Every other atom is as in the TS.
   - **`p_key.xyz`:** Ru, C1 and every atom except F, K, H(F) and H(K) stay at the TS coordinates.
     - **The lengths:** the ring Ru–K–F–C1 is planar, with C1–F = 2 r_C = 1.50 Å and Ru–K = r_Ru + r_C = 2.00 Å (forming bonds at the plain radius sum, mission §5.1). K–F keeps its TS length (trans 1.449, cis 1.447 Å). Ru–C1 is as in the TS (ρ).
     - **The opened Ru–F diagonal, D (equal margin; lead's R6 follow-up row `qitem-20261208032439-325f69b5`):** D is the value at which the ring's two diagonals sit at the same multiple of their bond limits: D / 2.600 = d(C1,K) / 1.950, with d(C1,K) the other diagonal of the planar ring built at D (below). d(C1,K) falls as D rises, so the root is unique.
       - **How D is found:** bisection on [0.9 × 2.600, min(ρ + 1.50, 2.00 + d_TS(K,F)) − 1e-9], 200 halvings, taking the midpoint. The lower end moves up when D / 2.600 < d(C1,K) / 1.950.
       - **The margin is a result, not a parameter:** the common multiple is whatever the TS's ρ and K–F give.
     - **The frame:** e1 = unit(C1 − Ru). e2⁰ = the unit component normal to e1 of (midpoint_TS(F,K) − Ru). e3 = e1 × e2⁰, and e2(φ) = cos φ · e2⁰ + sin φ · e3.
     - **Placement in the (e1, e2(φ)) plane, from Ru:** F = (a, +√(D² − a²)), with a = (D² − 1.50² + ρ²) / (2ρ). K is the point 2.00 Å from Ru and d_TS(K,F) from F, on the far side of the line Ru–F from C1.
     - **φ:** φ runs over whole degrees 0…359. Choose the φ that maximises the smallest ratio d / limit over every pair (moved atom, any other atom) that is neither an edge of the intended graph nor a ring diagonal (Ru–F, C1–K). Ties go to the smaller φ.
     - **H:** H(F) and H(K) move by their carbon's translation.
   - **Intended graphs (asserted by the tool and tested):**
     - `p_key`'s covalent graph equals the TS's graph ∪ {C1–F, Ru–K} − {Ru–F}, with nothing else.
     - `r_key`'s graph equals the TS's graph with every edge touching F or K removed, plus F–K and the four C–H. Ru's neighbours are C1, C24 and S73 (`Ru_sd_cn3`).
     - The `r_key`→`p_key` diff forms Ru–K and C1–F, breaks nothing, and its keys equal `ru_22_form`'s four (item 7).
   - **Measured (resolve prototype P3):**
     - **D and the diagonals:** trans D = Ru–F 2.732 Å with C1–K 2.049 Å, both 1.0506 × their limits. Cis D = 2.765 Å with C1–K 2.073 Å, both 1.0633 ×.
     - **φ:** 331° for trans, 15° for cis.
     - **The tightest non-intended pair, diagonals included:** trans C94–C3 at 1.042 × its limit (then H99–Ru 1.045 ×, the diagonals 1.051 ×); cis the diagonals at 1.063 × (then C95–C3 1.089 ×, H97–Ru 1.090 ×).
   - **If an assertion fails,** stop and hand back. Never change a length, D's rule or φ's rule to make a graph match.
6. **`research/cores/v0.7.0/tools/check_heldout.py`** (no GFN2 in its default mode): per family, the held-out key diff's active-atom descriptors (with context) equal those of every panel fixture of its type present, and its distance-≤2 descriptor multiset differs from every one; prints `HELDOUT <family> <id> descriptors=<equal|DIFF> neighbourhood=<differs|SAME> ok|FAIL`; exit 0 iff every line is `ok`. The `rerun --work W` mode (release step 5) is written in slice 09, where the run driver exists; here it exits 2 with `rerun: not available until slice 09`.
7. **Every fixture has a test** (`tests/unit/test_metal_fixtures.py`, `no_network`, `guard_home`):
   - regeneration into `tmp_path` is byte-identical to the committed files;
   - the key diff (through `diff_reactant_product`) carries `@<M>`, and its bond set and keys equal the key golden below;
   - the `r_run`→`p_run` diff's bond set and keys equal the run golden below and carry the token (F25);
   - every active atom's descriptor is equal across the five substituents;
   - `fixture.json` charge/multiplicity equal §5.10's table.

   **Where the goldens come from (R6).** Both are graph facts derived from the stated construction rules (items 1, 3), never measured from the generator's own output. Resolve computed them (prototype P3) through the package's own `diff_reactant_product` on the stated edge sets, as P2 did. The run golden adds item 1's η² contacts and measured captures to each type's key reactant graph.
   - **Use as written:** the keys below are literal test strings, one token each, for all five substituents.
   - **The own held-outs** (2-chloropyridine with Pd and with Ni, H–SiCl₃, VCP + 2-butyne) give their type's two goldens.
   - **On any mismatch** with the built fixtures, stop and hand back. Never edit a golden to match a fixture.

   | rxn | Key golden (`r_key`→`p_key`) | Run golden (`r_run`→`p_run`): bonds | Run golden: keys |
   |---|---|---|---|
   | `pd_oa_arcl` | `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`, `Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd`, `C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd` | breaking C_ipso–Cl, Pd–C_ortho; no forming (Pd–Cl captured, Pd–C_ipso in both) | `C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd`, `C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd` |
   | `ni_oa_arcl` | `C_sp2_cn3--forming:ring3--Ni_sd_cn2@Ni`, `Cl_term_cn1--forming:ring3--Ni_sd_cn2@Ni`, `C_sp2_cn3--breaking:ring3--Cl_term_cn1@Ni` | forming Ni–Cl; breaking C_ipso–Cl, Ni–C_ortho (no capture) | `Cl_term_cn1--forming:ring3--Ni_sd_cn4@Ni`, `C_sp3_cn4--breaking:ring3--Ni_sd_cn4@Ni`, `C_sp3_cn4--breaking:ring3--Cl_term_cn1@Ni`; angle `C_sp3_cn4--Ni_sd_cn4--Cl_term_cn1@Ni` |
   | `pt_oa_sih` | `Pt_sd_cn2--forming:ring3--Si_sp3_cn4@Pt`, `H_s_cn1--forming:ring3--Pt_sd_cn2@Pt`, `H_s_cn1--breaking:ring3--Si_sp3_cn4@Pt` | breaking Si–H only (Pt–Si, Pt–H in both) | `H_s_cn2--breaking:ring3--Si_sp3_cn5@Pt` |
   | `rh_52_re` | `C_sp2_cn3--forming:ring3--C_sp3_cn4@Rh`, `C_sp3_cn4--breaking:ring3--Rh_sd_cn4@Rh`, `C_sp2_cn3--breaking:ring3--Rh_sd_cn4@Rh` | = the key golden (`r_run` = `r_key`): forming C_a–C_b; breaking Rh–C_a, Rh–C_b | = the key golden |
   | `ru_22_form` | `C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru`, `C_sp2_cn3--forming:ring4--C_sp2_cn3@Ru`; dihedrals `C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3--C_sp2_cn3@Ru`, `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3@Ru` | forming C1–C_β; breaking Ru–C_β (Ru–C_α in both) | `C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru`, `C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru` |

## 3. Implementation Plan (Task List)

- [x] Read `library/matcher.py` (`covalent_graph`, `diff_reactant_product`, `COVALENT_RADII_ANG`), `tests/data/pd_phcl/` (the existing layout), slice 07's context emission; prototype P2's construction (`$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/f23/f23_ceiling.py`, our own throwaway code) for the graphs; prototype P3 (`$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/r6/`, our own throwaway code) for item 1's η² rule, item 5's Ru rule and item 7's goldens.
- [x] Write the generator; generate the 25 gate fixtures and the 4 own held-outs.
- [x] Copy the two Ru TSs (read-only `git show`); write `SOURCES.md`; write and run `build_ru_heldout.py`.
- [x] Write `check_heldout.py`; run it (expect five `ok` families, Ru with two cases).
- [x] Write the tests; run them, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** run GFN2 or any host job in this slice.
- **DO NOT** write to eta-rxncat; read it only by `git show` at `4155601`.
- **DO NOT** add a held-out to a shipped table or `comparisons`; **DO NOT** change a held-out after this slice (§6).
- **DO NOT** type a coordinate by hand; every geometry comes from the generator or `build_ru_heldout.py`.
- **DO NOT** take keys from a run geometry.
- **DO NOT** write an absolute or home path into a fixture, record or `SOURCES.md`.
- **DO NOT** edit `src/`.

## Proof contract

- [ ] `tests/unit/test_metal_fixtures.py::test_fixtures_regenerate_identical` PASSED for all 25 gate fixtures and the 4 own held-outs.
- [ ] `::test_gate_key_diffs_golden` PASSED: each gate type's key bond set and keys equal item 7's key golden, for all five substituents and its own held-out.
- [ ] `::test_gate_run_diffs_golden` PASSED (F25): each `r_run`→`p_run` bond set and keys equal item 7's run golden (Pd: no forming bond; Ni: Ni–Cl forming) and carry the token, for all five substituents and its own held-out.
- [ ] `::test_active_descriptors_equal_across_substituents` PASSED.
- [ ] `::test_charge_multiplicity` PASSED against mission §5.10.
- [ ] `tests/unit/test_heldout.py::test_ru_heldout_sources` PASSED: the two TSs' sha256 equal those of eta `4155601`'s files (recorded in `SOURCES.md`); `SOURCES.md` names the DOI, the licence reading and the row.
- [ ] `::test_ru_heldout_is_cn3` PASSED: `r_key` for both cases gives `Ru_sd_cn3` in the key diff, as `ru_22_form`'s fixtures do.
- [ ] `::test_ru_heldout_graphs` PASSED (R6): for each case, `p_key`'s graph equals the TS's graph ∪ {C1–F, Ru–K} − {Ru–F} and `r_key`'s equals item 5's stated graph, with no other bond or contact. The pairing (F, K) is read from eta's `case.yaml` and asserted against the TS distances. The key diff equals `ru_22_form`'s four keys.
- [ ] `::test_check_heldout_all_ok` PASSED: `check_heldout.py` prints one `HELDOUT … ok` line per held-out (Pd, Ni, PtIr, Rh, Ru `TS_trans`, Ru `TS_cis`), exit 0; and on a planted held-out equal to a panel member it prints `neighbourhood=SAME … FAIL`, exit 1.
- [ ] `uv run python -I research/cores/v0.7.0/tools/check_heldout.py; echo $?` prints six `ok` lines and 0.
- [ ] `git diff --exit-code <start> -- src/` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `research/cores/v0.7.0/tools/make_metal_fixtures.py`, `build_ru_heldout.py`, `check_heldout.py`, files under `tests/data/metal/` and `tests/data/heldout/`, `tests/unit/test_metal_fixtures.py`, `tests/unit/test_heldout.py` and this slice's spec and proof files.

## Source material

- Mission §5.1, §5.10, §5.12 (the ceiling table), §5.14, §5.17, §2.4 R6; red team pass 2 F21, F25, F27, M2, M4.
- Prototype P3 (R6, resolve's own throwaway code, outside the repo): `$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/r6/`.
  - `ru_final.py` → `ru_pkey_maximin.out` is item 5's rule (equal margin). `ru_14.py` → `ru_pkey_1.4x.out` is the superseded 1.4 × variant (trans C1–K at 1.004 × its limit).
  - `eta2b.py` and `caps_all.py` → `eta2.out` are item 1's captures.
  - `key_goldens.py` and `run_goldens2.py` → `key_goldens.out` and `run_goldens.out` are item 7.
- eta `4155601`: `tests/e2e/data/cases/ru-metathesis-martinez2022/{case.yaml,xyz/TS_trans.xyz,xyz/TS_cis.xyz}` (TJ's own MIT repository; data).
- Lore: ADR-0063, ADR-0060, ADR-0041.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1)
- recompiled (R6): items 1 (η² rule, embedding, captures), 3 (ligands, regiochemistry), 5 (the Ru `p_key` rule) and 7 (the goldens), and the proof contract

## Dependencies

- OPR.0.7.0.7 (07-metal-context-keys): the fixture and held-out tests assert the `@<M>` token.
