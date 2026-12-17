---
id: OPR.0.7.0.30
slice: 30-r21-ru-alkyl-insertion
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-10 against scaffold (hyper_scope slice create)"
created: "2026-12-10"
intent: "Build the Ru gate item's ends with C7 as an alkyl (CH3, CH2CH3, CH2Ph; TJ's added H as H+, charge +1, multiplicity 1, set explicitly and asserted) for the 1,2-migratory insertion of the eta-2 ethylene into Ru-C7 (C0-C7 forming, Ru6-C0 and Ru6-C7 breaking) by TS's own construction under research/cores/v0.7.0/measure-r21/ without touching tests/data, atom indices kept, then run one GFN2 relax check of each through a thin refusing driver that reuses slice 24's measure_rc and settings unchanged, judged by the insertion rule (H40 stays on N29 at both ends and the relaxed diff is exactly the insertion set) and recording H40's position and every Ru agostic or eta-3 contact, with no src/ edit and no gate attempt."
depends_on: [OPR.0.7.0.24, OPR.0.7.0.29]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/build_ru_alkyl.py, research/cores/v0.7.0/tools/measure_r21.py, tests/unit/test_measure_r21.py, "research/cores/v0.7.0/measure-r21/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R21 checks: the Ru gate item with C7 as an alkyl (CH3, CH2CH3, CH2Ph), 1,2-migratory insertion at charge +1, one GFN2 relax check each (no gate attempt)

## Intent

TJ's new Ru reaction after slice 29's CHPh `FAIL`. This slice answers it with three small measurements before Ru can count in the second Phase G.

- **TJ, verbatim:**
  - advisor relay row `qitem-20261210162658-ec4e6eb5`, answering `qitem-20261210013419-1d3ffae418d22b7f` (which offered C, a new literature Ru reaction, and D, drop Ru): **"New reaction. Add a hydrogen to the C. So it is CH3, CH2CH3, or CH2Ph"**;
  - advisor relay row `qitem-20261210165230-08d51d9e`, answering `qitem-20261210163118-0aea103a39cc398c`: **"A: H+, +1 singlet (Rec)"**.
- **The advisor's DO, quoted:** "Compile the one slice: relax checks for CH3, CH2CH3 and CH2Ph at charge +1, multiplicity 1, set explicitly. Report audited results, including H40's position and any β-agostic or η³ contact." "If all three fail, row back with D (drop Ru). No other variants without TJ."
- **This slice:**
  - builds the reactant and product ends of the three alkyls by TS's own construction;
  - runs one GFN2 relax check of each through slice 24's `measure_rc` and settings, unchanged, at charge +1 and multiplicity 1;
  - judges each by the insertion rule (item 3).

**Measurements, not gate attempts.** No `src/` file, gate rule, committed `tests/data` fixture or default changes. Each check is one attempt, never retried.

Inputs: mission `release-0.7.0` §2.4 R14, R17, R19 and R21, §5.10, §5.12 and §6 (the limits rule). Slices 24 (`24-r14-ru-c7me-pt-uma`) and 29 (`29-r19-ru-chph-pt-arh`), both audited, whose code this slice reuses unchanged.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:**
  - the reaction (step, bond set, charge, multiplicity), with the reason for each;
  - the construction rules, by atom index;
  - every relax setting (slice 24 item 2's, reused, not restated);
  - the PASS rule, the contact thresholds, and what happens on each result;
  - the run and key goldens, measured by the resolver.
- **Checked by the resolver at `8883074`,** with a throwaway prototype and no calculator. It ran through the package's `covalent_graph` and `diff_reactant_product`, `make_metal_fixtures.py`'s helpers, `build_ru_c7me.methyl_hydrogens` and `build_ru_chph.place_phenyl`, all by item 1's rules:
  - every end's graph is exactly the intended one (item 1's assertion), for all three items;
  - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 7) forming, (0, 6) breaking, (6, 7) breaking}, with keys equal to `RUN_GOLDEN`. The key diff (`r_key` → `p_key`) bonds are exactly {(0, 7) forming, (1, 6) forming, (6, 7) breaking}, with keys equal to `KEY_GOLDEN`. Both are the same for all three items;
  - the smallest clearance of a built atom is:

    | Item | `r_run` | `r_key` | `p_run` |
    |---|---|---|---|
    | `me` | 1.256 | 1.256 | 1.256 |
    | `et` | 1.105 | 1.105 | 1.256 |
    | `bn` | 1.105 | 1.105 | 1.239 |

  - the `bn` ring turn is φ = 1, 1 and 0 at `r_run`, `r_key` and `p_run` (ring clearance 1.286);
  - the electron count at charge +1 is even: 232 (`me`), 240 (`et`) and 272 (`bn`);
  - at the start, Ru6 has no H within 2.30 Å in any end. Ru6–Hn is 2.563 Å in R and 4.496 Å in P. Ru6–H2/H3 is 2.892 Å in P.
- **Below 10:** all three results are unknown until the jobs run, which is the point. Named risks, measured by the check and not avoided:
  - the cation makes N29–H40 more acidic, and H40 went to Ru in slice 24 (both ends) and in slice 29 (R);
  - the product is an unsaturated Ru(II) alkyl (14 e), so GFN2 may give a β-agostic contact (H2/H3) or move a β-H to Ru;
  - the `bn` benzyl may bind η³ in R (slice 29's phenyl went η² to Ru in P);
  - Hn sits 2.56 Å from Ru in R, so an α-agostic contact may form.

## Mini-requirements

**Words used below:**
- **`<H>`:** `tests/data/metal/ru_22_form/H/`, the committed Ru gate fixture. **Never edited.**
- **`<r21>`:** `research/cores/v0.7.0/measure-r21/`.
- **The items:**

  | Item | C7 | rxn | Directory |
  |---|---|---|---|
  | `me` | CH3 | `ru_ins_ch3` | `<r21>ru-ch3/` |
  | `et` | CH2CH3 | `ru_ins_c2h5` | `<r21>ru-et/` |
  | `bn` | CH2Ph | `ru_ins_bn` | `<r21>ru-bn/` |

  Each item's directory holds `fixture/` (its ends) and `relax/` (its run directory).
- **The tools:** `measure`, `measure_report`, `measure_r14`, `measure_r19`, `make_metal_fixtures`, `build_ru_c7me` and `build_ru_chph`, the committed tools under `research/cores/v0.7.0/tools/`. They are loaded by file path (`compile` and `exec`, no bytecode) and **never edited**. Loading `measure_r14` registers `measure.SETTINGS["rc"]`.
- **Atom names** are 0-based indices in `<H>`'s order:
  - C0 and C1 (the η² ethylene; H2 and H3 on C0, H4 and H5 on C1);
  - Ru6;
  - C7 (the alkylidene carbon, with H8 and H9);
  - C16 (the NHC carbene carbon), S27, N29 and H40.

  **Hn** is the added hydrogen, always the last atom.
- **The frame rule:** for a centre `c`, an axis atom `b` and an anti atom `d`:
  - `a` = unit(x_c − x_b);
  - `e1` = −`normal_part`(x_d − x_c, `a`);
  - `e2` = `a` × `e1`;
  - site(θ) = cos 70.53° · `a` + sin 70.53° · (cos θ · `e1` + sin θ · `e2`).

  The three sites θ = 0°, 120° and 240° are tetrahedral about the b–c bond. Site 0° makes the dihedral d–b–c–(site 0°) equal 180°.

**Units** are the package's: Å, Hartree, Eh/Å.

### The reaction (resolve's definition, as TJ answered it)

- **"The C" is C7.** In `<H>`, Ru6's contacts are C0 and C1 (η², 2.00 Å), C7 (2.00 Å), C16 (2.00 Å) and S27 (2.28 Å). TJ's three items track C7's substituent: =CH2 (`<H>`), =CHCH3 (slice 24) and =CHPh (slice 29). One added H gives Ru–CH3, Ru–CH2CH3 and Ru–CH2Ph. The rest of the complex, N29–H40 included, is unchanged.
- **The step is 1,2-migratory insertion of the η² ethylene into the Ru–C7 alkyl bond:**

  Ru(η²-C1H2=C0H2)(–C7H2R) → Ru–C1H2–C0H2–C7H2R, with R = H, CH3 or Ph.

  - **forming:** C0–C7;
  - **breaking:** Ru6–C0 and Ru6–C7;
  - **kept:** Ru6–C1 (η² to σ), C0–C1 and N29–H40.

  The products are Ru-propyl, Ru-n-butyl and Ru-(3-phenylpropyl).
  - **Why not C–C reductive elimination:** that joins two carbons σ-bonded to Ru, and C0 here is half of a π-bound olefin.
  - **Why the metathesis set {C0–C7 forming, Ru6–C0 breaking} cannot hold:** an alkyl C7 already has four bonds, so C0–C7 can form only if Ru6–C7 breaks.
  - **Symmetry:** ethylene is symmetric, so 1,2- and 2,1-insertion are the same atoms. C7 is not a stereocentre at either end, so no diastereomer is chosen.
- **Charge +1, multiplicity 1 (TJ's A: the added hydrogen is H⁺).**
  - **`<H>`:** a neutral singlet with 232 electrons. S27's ligand is C7H8N4S2 with both N–H present (N29–H40, N37–H47), the neutral bis(imidazole-2-thione), an L donor. Ru6 carries no X ligand.
  - **Counting the start:** with the alkylidene counted as an L-type carbene, it is Ru(0), d8, 16 e. Counted Schrock-type it is Ru(II).
  - **After H⁺ on C7,** both conventions agree: the alkyl is X-type and the cation is Ru(II), d6, 14 e. The electron count stays even, so the cation is a closed-shell singlet.
  - **Why set it explicitly:** charge 0 with multiplicity 1 would be an impossible odd-electron singlet, so nothing defaults. The builder writes charge 1 and multiplicity 1, and the driver asserts both before any calculator is built.
- **No paper is cited.** None was opened, so there is no licence check to record.

0. **The tools and their test, built and committed before any host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/build_ru_alkyl.py`** takes no arguments and uses no calculator. It writes all three items' `fixture/` by item 1's rule.
     - `--out DIR` writes `DIR/ru-ch3/fixture/`, `DIR/ru-et/fixture/` and `DIR/ru-bn/fixture/` instead (for the tests).
     - It is deterministic: two runs give the same bytes.
   - **`research/cores/v0.7.0/tools/measure_r21.py`:**
     - `--item me`, `--item et` or `--item bn` runs that item's relax check (item 3);
     - `--report` writes the report (item 6);
     - any other argument exits 2.
   - **`tests/unit/test_measure_r21.py`** (item 7).
   - **No edit to these files:**
     - tools: `measure.py`, `measure_report.py`, `measure_2r.py`, `measure_r14.py`, `measure_r19.py`, `build_ru_c7me.py`, `build_ru_chph.py`, `build_pt_arh.py`, `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py`;
     - tests: `test_measure.py`, `test_measure_2r.py`, `test_measure_r14.py`, `test_measure_r19.py`, `test_metal_fixtures.py`.

     **Slices 08, 21, 22, 24 and 29's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_r19.py`'s:**
     - **Refusal.** If the item's `run.json` exists, the driver prints `MEASURE <item> <rxn> REFUSED reason=exists` and exits 2, before it constructs any calculator.
     - **Input check,** before anything is written. A failure prints `MEASURE <item> <rxn> INPUT reason=<…>` (through `measure.scrub`) and exits 4. Nothing is written, and it is not an attempt.
     - **Record first, every outcome:** `measure_r14._run`, called unchanged with `measure.make_calculator`.
     - **Header:** `measure._header(run, measure.settings_record("rc"), measure.xtb_version_line())`, plus:
       - `item`;
       - `command` `["python", "research/cores/v0.7.0/tools/measure_r21.py", "--item", <item>]`;
       - `status` `"started"`;
       - `inputs` (`run.inputs`);
       - `electronic_state` `{"charge": 1, "multiplicity": 1, "reason": <fixture.json's charge_reason>}`.
     - **Settings:** the driver registers `me`, `et` and `bn` in `measure.SETTINGS` as the same dict object as `"rc"`. The recorded `settings` equal `measure.settings_record("rc")` byte for byte.
     - **Exit codes:**
       - 0: the run finished and was recorded, whatever it found;
       - 1: it stopped on a calculator or coordinate error (still recorded);
       - 2: refused, or a bad argument;
       - 4: the input check failed.
     - **The `MEASURE` line:** `measure._line`'s format.
   - **No committed file holds an absolute or home path.**

1. **The ends (`build_ru_alkyl.py`).** No calculator.
   - **Inputs:** `<H>/r_run.xyz`, `<H>/r_key.xyz`, `<H>/p_run.xyz` and `<H>/fixture.json`. Each sha256 is recorded in every item's `fixture.json` under `inputs`.
   - **Atom layout,** the same in every end of an item. Atoms 0–47 keep `<H>`'s indices, so C0, C1, Ru6, C7, N29 and H40 keep their names. Hn is last.

     | Item | Atom 8 | Appended | Hn | Atoms |
     |---|---|---|---|---|
     | `me` | H | none | 48 | 49 |
     | `et` | C | methyl H 48–50 (slice 24's order) | 51 | 52 |
     | `bn` | C (ipso) | ring C 48–52 and H 53–57 (slice 29's order: carbon 48 + k carries hydrogen 53 + k; the ring is 8–48–49–50–51–52–8) | 58 | 59 |

   - **Reactant ends (`r_run` from `<H>/r_run.xyz`, `r_key` from `<H>/r_key.xyz`, by one rule):**
     - Use the frame at C7 with axis atom Ru6 and anti atom C0.
     - Atom 8 goes to C7 + ρ · site(0°), where ρ = `radius_sum("C","H")` for `me` and `radius_sum("C","C")` otherwise. So C0–Ru6–C7–8 = 180°: R points away from the olefin.
     - H9 goes to C7 + `radius_sum("C","H")` · site(120°), and Hn to C7 + `radius_sum("C","H")` · site(240°).
     - Every other atom keeps `<H>`'s coordinates. Ru6–C7 stays at `<H>`'s 2.00 Å.
   - **Product end (`p_run` from `<H>/p_run.xyz`):**
     - **Open the ring to the anti chain.** Use the frame at C0 with axis atom C1 and anti atom Ru6. C7 goes to C0 + `radius_sum("C","C")` · site(0°), so Ru6–C1–C0–C7 = 180°. H2 goes to C0 + `radius_sum("C","H")` · site(120°) and H3 to site(240°).
     - **Rebuild C7's substituents.** Use the frame at C7 with axis atom C0 and anti atom C1. Atom 8 goes to C7 + ρ · site(0°), so C1–C0–C7–8 = 180°. H9 goes to site(120°) and Hn to site(240°), at `radius_sum("C","H")`.
     - Every other atom (Ru6, C1, H4, H5 and the ligands) keeps `<H>/p_run.xyz`'s coordinates.
     - **Why the anti chain and a tetrahedral C0:** the metallacyclobutane's C1–C0–C7 is 88.2°, and an open alkyl chain has no ring strain to keep. The extended conformer is the plainest start and puts C7 4.18 Å from Ru6.
   - **The R group, on the end with atoms 0–47 placed and Hn present:**
     - **`me`:** atom 8 stays H.
     - **`et`:** atom 8 becomes C. Its three hydrogens come from `build_ru_c7me.methyl_hydrogens(symbols, x, 8)`, called unchanged on the 49-atom end (0–47 and Hn), with atom 8 relabelled C. That is slice 24's rule: the azimuth of the three that maximises their clearance.
     - **`bn`:** atom 8 becomes the ipso C. The ring goes in by `build_ru_chph.place_phenyl(x, u, e)`, called unchanged, with `u` = unit(x₈ − x₇) and `e` = cos φ · e1 + sin φ · e2.
       - e1 = unit(u × ẑ) (or u × x̂ if |u_z| ≥ 0.9), and e2 = u × e1.
       - φ is the whole degree in 0–179 that maximises `make_metal_fixtures.clearance` of the ring's ten atoms against every atom except atom 8 and the ring itself (Hn included). The first maximum wins, with a 1e-9 margin. This is slice 29's product rule, used at every end.
       - The prototype found φ = 1, 1 and 0. That is an expectation, not an asserted value.
   - **`p_key.xyz`** is a byte copy of `p_run.xyz`.
   - **XYZ format:** `make_metal_fixtures.xyz_text`, with comment line `rxn=<rxn> sub=H c7=<CH3|CH2CH3|CH2Ph> step=insertion charge=1 multiplicity=1`.
   - **`fixture.json`,** per item, sorted keys and indent 1:
     - `rxn`; `sub` `H`; `c7`;
     - `step` `"1,2-migratory insertion"`;
     - `bonds` `{"forming": [[0, 7]], "breaking": [[0, 6], [6, 7]]}`;
     - `charge` 1 and `multiplicity` 1;
     - `charge_reason` `"TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)"`;
     - `multiplicity_reason` `"Ru(II) alkyl cation, d6, even electron count"`;
     - `electrons` (Σ Z − charge, as computed);
     - `hn` (Hn's index);
     - `eta2_atoms` and `active_atoms` as `<H>`'s;
     - `frame` `{"r": {"dihedral": [0, 6, 7, 8], "deg": 180.0}, "p": {"chain": [6, 1, 0, 7], "r_anti": [1, 0, 7, 8], "deg": 180.0}}`;
     - `ring_turn_deg` per end (`bn` only, as found);
     - `command` `uv run python research/cores/v0.7.0/tools/build_ru_alkyl.py`, `inputs` (path → sha256) and `outputs` (each written `.xyz` name → sha256).
   - **The goldens** were measured by the resolver. The builder holds them as literals and asserts them as sorted lists, the same for all three items:
     - `RUN_GOLDEN` = [`C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru`, `C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru`, `C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru`]. The two breaking bonds share one key;
     - `KEY_GOLDEN` = [`C_sp2_cn3--C_sp3_cn4--Ru_sd_cn3@Ru`, `C_sp2_cn3--Ru_sd_cn3--C_sp3_cn4@Ru`, `C_sp2_cn3--forming:ring4--C_sp3_cn4@Ru`, `C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru`, `C_sp3_cn4--breaking:ring4--Ru_sd_cn3@Ru`].

     The keys are `sorted(q.key for q in diff.bonds + diff.angles + diff.dihedrals)`, as `build_ru_c7me` computes them.
   - **Asserted by the builder,** per item (a failure exits 1 and writes nothing):
     - **The graphs.** Each end's `covalent_graph` is exactly:
       - `<H>`'s graph of its source end, minus (6, 7) for `p_run`;
       - with atom 8 relabelled;
       - plus (7, Hn) and the R group's edges: `et` adds (8, 48), (8, 49) and (8, 50), and `bn` adds the 11 phenyl edges, `build_ru_chph.phenyl_edges()`;
       - and nothing else.
     - **The run diff** (`r_run` → `p_run`): the bonds are exactly {(0, 7) forming, (0, 6) breaking, (6, 7) breaking}, and the keys equal `RUN_GOLDEN`.
     - **The key diff** (`r_key` → `p_key`): the bonds are exactly {(0, 7) forming, (1, 6) forming, (6, 7) breaking}, and the keys equal `KEY_GOLDEN`.
     - **The dihedrals,** each 180° within 1e-6° (as |d| by `build_ru_chph.dihedral`): C0–Ru6–C7–8 in `r_run` and `r_key`; Ru6–C1–C0–C7 and C1–C0–C7–8 in `p_run`.
     - **The electron count** at charge 1 is even, and Hn is H.
     - **Clearance.** `make_metal_fixtures.clearance` of each built atom, against every other atom not bonded to it in that end's graph, is ≥ 1.0. The built atoms are 8, 9, Hn and the appended atoms, plus 2, 3 and 7 in `p_run`.

2. **Item ids and directories.** `me`, `et` and `bn` as in the table above. Their run directories are `<r21>ru-ch3/relax/`, `<r21>ru-et/relax/` and `<r21>ru-bn/relax/`.

3. **The relax check, per item (one host job each, GFN2).**
   - **What runs:** `measure_r14.measure_rc(run, calculator, r, p)`, unchanged, on the item's `fixture/r_run.xyz` and `fixture/p_run.xyz`. That is slice 24 item 2's relax with its settings (`measure.settings_record("rc")`): the gate's end-point relax, GFN2, at most 200 steps per end.
     - The charge and multiplicity reach xtb as `--chrg 1 --uhf 0` through `run.meta`, which the driver sets to `{"charge": 1, "multiplicity": 1}` after the input check.
     - Nothing else is restated or changed.
   - **Input check:**
     - the item's atom count; atoms 0, 1 and 7 are C, 6 is Ru, 29 is N, 40 and Hn are H, and atom 8 is the item's element (H for `me`, C otherwise);
     - `fixture.json`'s `charge` is 1 and its `multiplicity` is 1. The driver holds these as constants and compares them; any other value is `INPUT reason=charge` or `INPUT reason=multiplicity`;
     - N29–H40 and C7–Hn are bonded in both starts; Ru6–C7 is bonded in `r_run` and not in `p_run`;
     - each input's sha256 equals `fixture.json`'s `outputs` record.
   - **The verdict:** `measure_rc` judges `verdict_rc`, the metathesis rule, which does not apply here. The driver keeps that result and adds its own:
     - when `measure_rc` returns without an error, the driver moves its `checks` and `verdict` under `rc_rule` (kept, labelled as slice 24's metathesis rule and not this slice's verdict);
     - it reads `r_relaxed.xyz` and `p_relaxed.xyz` back from the run directory, as `measure_r19.measure_ph` does;
     - it sets `checks`, `verdict` and the outcome from `verdict_ins`.
   - **The PASS rule (`verdict_ins` in `measure_r21.py`):**
     - **(a)** in each relaxed end, (29, 40) is an edge of `covalent_graph`;
     - **(b)** the relaxed diff's bonds are exactly {(0, 7) forming, (0, 6) breaking, (6, 7) breaking}.

     **`PASS`** iff (a) at both ends and (b). Otherwise the verdict is **`FAIL:<reasons>`**, the failing conditions in this order joined by `+`: `proton_moved_r`, `proton_moved_p`, `diff`. `checks` is `{"n29_h40_r", "n29_h40_p", "diff_exact"}`.
   - **No bare one-end label.** A proton that leaves N29 in only one end also puts bonds into the relaxed diff. Tests, report and hand-back use the labels `verdict_ins` returns, and never write a bare one-end label as an expected outcome.
   - **Convergence is recorded, not a PASS condition** (slice 24 item 2).
   - **Contacts, recorded and not PASS conditions.** The driver adds `contacts` to `run.json`. Per end (`r`, `p`), at the start and relaxed, it records:
     - `ru6_c7` and `ru6_hn` (Å);
     - `ru6_close`: every atom other than Ru6 with an H within **2.30 Å** of Ru6 or a C within **2.60 Å**, as `[index, element, Å]` sorted by index.

     The thresholds: 2.30 Å is the top of the usual M···H agostic range, and 2.60 Å covers an η³-benzyl Ru–C. They report contacts and judge nothing.
   - **Recorded in `run.json`:** every field `measure_rc` returns (its `relax` records already hold H40's nearest heavy atom and the Ru6–H40, N29–H40, C0–C7, Ru6–C0 and Ru6–C1 distances), plus:
     - `rc_rule`, `checks`, `verdict` and `contacts`;
     - `reaction`: `fixture.json`'s `step` and `bonds`;
     - `stages`, `counts`, `wall_s`, `exit`, `stop_reason` and `outcome`, as slice 24's `run.json` has them.
   - **Geometries in `relax/`:** `r_relaxed.xyz`, `p_relaxed.xyz` and `history.json`.
   - **Bound:** at most 2 × 201 gradient runs per item. Slice 24's 51-atom rc took 378 in 769 s, and slice 29's 58-atom ph took 367 in 930 s, so expect **≈ 13–17 min each and ≈ 45 min in all**. The measured wall is recorded.

4. **The host jobs: three, one attempt each,** after `<tools>`, from the project root, in the order `me`, `et`, `bn`, each submitted after the previous one exits. For `<item>` in `me`, `et`, `bn`:
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r21-ru-<item>-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r21-ru-<item> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r21.py --item <item> > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** is not an attempt either. Stop and hand back; do not edit anything to make it pass.
   - **Any other exit** is the run's result and is recorded. All three run whatever the earlier ones found: TJ named the three together.

5. **One attempt each; the outcome rules are fixed now.**
   - **Any `PASS`:** recorded. That alkyl may become the Ru gate item in R14 part 3. This slice does not place it.
   - **A `FAIL`, or an error:** recorded. Nothing about that item is changed or rerun.
   - **All three fail (FAIL or error):** **stop** and hand back. Per the advisor, the lead rows the advisor with D (drop Ru).
   - **Never, without TJ:** another alkyl, another charge or multiplicity, another conformer or frame, a setting change, or an R-only or P-only rerun.
   - **Either way:** nothing is retried, resumed, deleted, re-run or tuned after a result. A run directory, once written, is never deleted or edited. **The second Phase G waits until Ru passes, or TJ rules otherwise.**

6. **The report: `measure_r21.py --report`** writes `<r21>MEASURE_R21.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r21 -->` and `<!-- END GENERATED: measure-r21 -->` and is byte-deterministic:
     - per item, in the order `me`, `et`, `bn`, its `MEASURE` line, then every result field as `key=value` through `measure_report._fields` unchanged;
     - `MEASURE <item> missing` for an item whose `run.json` is absent or not `finished`.
   - **Exit:** 0 when all three runs are present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R21 checks: Ru alkyl at C7, olefin insertion at charge +1 (not gate attempts)` with the two markers.
   - **The reading** is written by the builder below the block. It states each result and then, per item and per end, by these rules fixed in advance:
     - **H40:** whether it stayed on N29, its nearest heavy atom and distance, and Ru6–H40;
     - **the bonds:** C0–C7, Ru6–C0, Ru6–C1 and Ru6–C7 relaxed;
     - **every `ru6_close` contact,** named by this rule:
       - **α-agostic:** H9 or Hn in R;
       - **β-agostic:** H2 or H3 in P, or 48–50 in `et`'s R;
       - **η³-benzyl:** `bn`'s R with C8 and C48 or C52 both close;
       - anything else is named by its atoms;
     - any graph change against the start, and whether it is a β-H transfer (a Ru6–H bond formed with that H's C–H lost);
     - convergence (on `max_steps`, the last gradient max).
   - **Comparison:** set the result against slice 24's rc and slice 29's ph (`measure-r14/ru-c7me/relax/run.json`, `measure-r19/ru-chph/relax/run.json`). On `FAIL`, name each failing condition and the extra or missing diff bonds.
   - **If all three fail,** say it goes to the advisor with D, not to a fix.
   - **Every claim** carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

7. **Tests: `tests/unit/test_measure_r21.py`,** with `no_network`, `guard_home` and `tmp_path`, and no GFN2. The calculator is a stub or a monkeypatched constructor.
   - `test_regenerates`: `build_ru_alkyl.py --out <tmp>` gives bytes equal to the committed files of all three items, twice.
   - `test_graphs`: item 1's graph, run-diff and key-diff assertions on the committed files, against `RUN_GOLDEN` and `KEY_GOLDEN`, per item.
   - `test_frame_and_indices`, per item:
     - item 1's dihedrals;
     - atoms 0–47 have `<H>`'s symbols except atom 8 (C for `et` and `bn`);
     - in the reactant ends, every atom other than 8, 9 and the appended ones has `<H>`'s coordinates of its source end;
     - in `p_run`, every atom other than 2, 3, 7, 8, 9 and the appended ones has `<H>/p_run.xyz`'s coordinates;
     - the appended atoms' elements and Hn's index are as in the layout table.
   - `test_electronic_state`, per item: `fixture.json` has charge 1, multiplicity 1, `charge_reason` naming row `qitem-20261210165230-08d51d9e`, and an even `electrons` equal to Σ Z − 1. Every `.xyz` comment line has `charge=1 multiplicity=1`.
   - `test_refuses_existing`: for each item, an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_input_check`: each of these gives exit 4 with nothing written:
     - a swapped element;
     - N29–H40 broken in a start;
     - Ru6–C7 broken in `r_run`;
     - `fixture.json` with charge 0, or multiplicity 2;
     - an input whose sha256 differs from the record.
   - `test_settings_and_charge`: each item's recorded `settings` equals `measure.settings_record("rc")`. A spy calculator records the molecule it is given, which has charge 1 and spin multiplicity 1. `electronic_state` is recorded.
   - `test_verdicts`: the relax is replaced by a spy that returns given geometries. Each case writes every field of item 3 with `status: finished` and keeps `rc_rule`. The expected verdict is the string `verdict_ins` returns. The cases:
     - PASS (the committed P end's graph reached from R);
     - H40 on Ru in P only (`FAIL:proton_moved_p+diff`);
     - H40 on Ru in both ends, the diff otherwise exact (`FAIL:proton_moved_r+proton_moved_p`);
     - Ru6–C7 kept in P, the metathesis set (`FAIL:diff`).
   - `test_contacts`: a planted H at 2.29 Å from Ru6 is listed in `ru6_close` and one at 2.31 Å is not; the same for a C at 2.59 Å and 2.61 Å.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE <item> missing` and exit 1.
   - `test_frozen_tools_unchanged`: the files in item 0's "No edit" list have their blob ids at `<Start>` (the builder writes `<Start>`'s sha into the test), and `git diff --exit-code <Start> -- research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/measure-r19` holds.
   - `test_committed_runs`: each tracked `run.json` under `<r21>` has `status: finished`, its item, `electronic_state` charge 1 and multiplicity 1, `checks`, `verdict`, `rc_rule` and `contacts`. No tracked file under `<r21>` holds a home path. At `<tools>`, with no run committed, the test holds vacuously and says so in its docstring.

8. **Committed,** each by explicit path:
   - at `<tools>`: `build_ru_alkyl.py`, `measure_r21.py`, `test_measure_r21.py` and each item's five `fixture/` files (`r_run.xyz`, `r_key.xyz`, `p_run.xyz`, `p_key.xyz`, `fixture.json`);
   - after the jobs: each run directory's `run.json`, `history.json`, `r_relaxed.xyz` and `p_relaxed.xyz`, and `MEASURE_R21.md`.

   Nothing else a run wrote is committed.

9. **Hand-back** to the lead:
   - the three `MEASURE` lines, verbatim;
   - per item, the verdict and checks, each end's convergence, H40's nearest heavy atom per end, and every `ru6_close` contact with its name;
   - the reading's summary;
   - the `<tools>` sha, the final sha and the three log paths.

   The lead rows the advisor (`advisor-lead@kernel`) with the reaction definition and the three results. Nothing in this slice places a fixture in the gate or starts a Phase G.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD at dispatch).
- [x] Write `build_ru_alkyl.py`, `measure_r21.py` and `tests/unit/test_measure_r21.py`, tests first. Run the builder, then `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [x] Commit the three tools and the three `fixture/` directories alone, by explicit path: that is `<tools>`. No host job runs before this commit.
- [x] Submit the three host jobs (item 4) and log each exit.
- [x] Run `measure_r21.py --report`, then write the reading under the block.
- [x] Commit the run files and `MEASURE_R21.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, any file in item 0's "No edit" list, or anything under `research/cores/v0.7.0/measure/`, `measure-2r/`, `measure-r14/` or `measure-r19/`.
- **DO NOT** edit `tests/data/`, the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any shipped table, the source ledger, `SOURCES.md`, `docs/LICENSING.md`, `R14_pt_level_proposal.md`, `R17_ptir_reaction_proposal.md` or anything under `missions/release-0.7.0/closed/`.
- **DO NOT** treat any run as a gate attempt, start a Phase G, or place a fixture in the gate (R14 part 3).
- **DO NOT** build or run any variant beyond item 1's three: no other alkyl, no other charge or multiplicity (no neutral doublet, no anion), no other conformer, frame or Hn site, and no other R placement.
- **DO NOT** change any setting of slice 24 item 2, or pass `--max-grad-calls`.
- **DO NOT** retry, resume, delete or re-run a recorded run, or change a setting after a result. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run GFN2 outside the host queue, or at any charge or multiplicity other than 1 and 1.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.
- **DO NOT** read the Ru held-out geometry files to design or check the build.
- **DO NOT** write a bare one-end label (`FAIL:proton_moved_r`, `FAIL:proton_moved_p`) as an expected verdict where the diff also changes.
- **DO NOT** open third-party code. If a literature precedent is wanted later, the licence-first rule applies to any SI script or code.

## Proof contract

- [x] `<tools>` (the three tools and the three `fixture/` directories) is committed before the first host job's log is opened.
- [x] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` passes every item 7 test and every slice 08, 21, 22, 24 and 29 test, unchanged.
- [x] `uv run --frozen python -I research/cores/v0.7.0/tools/build_ru_alkyl.py --out <tmp>`, then `diff -r <tmp>/ru-<x>/fixture research/cores/v0.7.0/measure-r21/ru-<x>/fixture` for each of `ch3`, `et` and `bn`, exits 0.
- [x] Each `fixture.json` holds charge 1 and multiplicity 1, and each `run.json` holds `electronic_state` charge 1 and multiplicity 1 (`::test_committed_runs`).
- [x] Three host-job exits are recorded with their log paths, none `75` or `4` at the end; or an exit-4 hand-back with the error, and no attempt.
- [x] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r21.py --report; echo $?` prints the three `MEASURE` lines and exits 0.
- [x] Each `run.json` has `status: finished`, both relax records, `rc_rule`, `checks`, `verdict`, `contacts` and `reaction` (`::test_committed_runs`).
- [x] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock SOURCES.md docs/LICENSING.md research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/measure_r14.py research/cores/v0.7.0/tools/measure_r19.py research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/build_ru_chph.py research/cores/v0.7.0/tools/build_pt_arh.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_measure_r14.py tests/unit/test_measure_r19.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form missions/release-0.7.0/R14_pt_level_proposal.md missions/release-0.7.0/R17_ptir_reaction_proposal.md missions/release-0.7.0/closed` exits 0.
- [x] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/build_ru_alkyl.py`, `research/cores/v0.7.0/tools/measure_r21.py` and `tests/unit/test_measure_r21.py`;
  - paths under `research/cores/v0.7.0/measure-r21/`;
  - this slice's `PROGRESS.md`, `PROOF.md` and `SPEC.md` (status and ticks), `missions/release-0.7.0/PROGRESS.md`, `missions/release-0.7.0/NOTES.md`, and `spec/compiled/architecture.yml` (the ledger).
- [x] **Push guard (mission §5.16 step 7), over this slice's commits:** every line of step 7, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [x] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_][A-Za-z0-9_.-]*|/Users/[A-Za-z0-9_][A-Za-z0-9_.-]*' HEAD -- research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/tools/build_ru_alkyl.py research/cores/v0.7.0/tools/measure_r21.py tests/unit/test_measure_r21.py; echo "homescan exit: $?"` prints `homescan exit: 1` only.
- [x] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [x] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [x] The hand-back quotes the three `MEASURE` lines verbatim.

## Source material

- Mission §2.4 R14, R17, R19 and R21; §5.10 (`ru_22_form`); §5.12; §5.16 step 7; §6 (the limits rule).
- **TJ:**
  - advisor relay row `qitem-20261210162658-ec4e6eb5` ("New reaction…"), answering `qitem-20261210013419-1d3ffae418d22b7f`;
  - advisor relay row `qitem-20261210165230-08d51d9e` ("A: H+, +1 singlet (Rec)"), answering `qitem-20261210163118-0aea103a39cc398c`;
  - the lead's stage row `qitem-20261210165248-4ff8f916`.
- **Slice 24 (audited):**
  - `SPEC.md` items 1, 2 and 6;
  - `build_ru_c7me.py` (`methyl_hydrogens`, `read_xyz`);
  - `measure_r14.py` (`measure`, `measure_report`, `SETTINGS["rc"]`, `measure_rc`, `verdict_rc`, `_run`, `_diff_record`, `StageRecorder`, `InputError`);
  - `measure-r14/ru-c7me/relax/run.json` @ `ac1e13d`.
- **Slice 29 (audited):**
  - `SPEC.md` items 1, 3 and 7;
  - `build_ru_chph.py` (`place_phenyl`, `phenyl_edges`, `dihedral`);
  - `measure_r19.py` (the driver pattern, `measure_ph`'s read-back of the relaxed ends);
  - `measure-r19/ru-chph/relax/run.json` and `MEASURE_R19.md` @ `c95365d`.
- `make_metal_fixtures.py` (`clearance`, `radius_sum`, `unit`, `normal_part`, `Atoms`, `xyz_text`).
- Slice 21's `measure.py` (`_header`, `_line`, `settings_record`, `make_calculator`, `xtb_version_line`, `scrub`, `Run`, `read_xyz`) and `measure_report.py` (`_fields`).
- `src/eta_tsopt/calculators/xtb_cli.py` (`--chrg` and `--uhf` from the molecule).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R21, spec-only): TJ's "New reaction. Add a hydrogen to the C" with his A (H⁺, +1 singlet). Three Ru alkyls (CH3, CH2CH3, CH2Ph), 1,2-migratory insertion, one GFN2 relax check each by the insertion rule. Three host jobs; no `src/` edit, no `tests/data` edit, no gate attempt.

## Dependencies

- OPR.0.7.0.24 (24-r14-ru-c7me-pt-uma): audited. `build_ru_c7me.py` and `measure_r14.py` are reused unchanged.
- OPR.0.7.0.29 (29-r19-ru-chph-pt-arh): audited. `build_ru_chph.py` and `measure_r19.py`'s pattern are reused unchanged.
