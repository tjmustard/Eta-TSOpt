---
id: OPR.0.7.0.29
slice: 29-r19-ru-chph-pt-arh
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Build the Ru gate item's ends with the alkylidene C7 as CHPh in the [2+2] orientation (phenyl anti to the NHC, atom indices kept, +-90 degrees chosen by the product's signed volume) and the Pt(dhpe) + benzene C-H oxidative addition ends (eta-2 arene reactant, cis hydrido-phenyl product) by TS's own construction under research/cores/v0.7.0/measure-r19/ without touching tests/data, run one GFN2 relax check of each through a thin refusing driver that reuses slice 24's measure_r14.py relax and settings unchanged, judged by the advisor's rules (Ru: H40 stays on N29 at both ends and the relaxed diff is exactly C0-C7 forming and Ru-C0 breaking; Pt: the eta-2 reactant converges with its graph kept, the product keeps its graph, and the relaxed diff is exactly C-H breaking, Pt-H forming and Pt-C1 breaking), and record TJ's licence ruling (i) in docs/LICENSING.md, with no src/ edit and no gate attempt."
depends_on: [OPR.0.7.0.24, OPR.0.7.0.28]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/build_ru_chph.py, research/cores/v0.7.0/tools/build_pt_arh.py, research/cores/v0.7.0/tools/measure_r19.py, tests/unit/test_measure_r19.py, "research/cores/v0.7.0/measure-r19/**", docs/LICENSING.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R19 checks: the Ru gate item with C7 as CHPh in the [2+2] orientation, and Pt(dhpe) + benzene C–H oxidative addition, one GFN2 relax check each (no gate attempt)

## Intent

TJ's two decisions after slice 24's Ru `FAIL` and the R17 Pt proposal. Each is answered by one small measurement before its item can count in the second Phase G.

- **TJ, verbatim** (advisor row `qitem-20261209223858-7c25fc87`):
  - **Ru:** **"B: CHPh"**. The option read: "Genuinely new product start; same relax check." This is against the lead's and the advisor's Rec C; TJ had resolve's rotation finding when he chose.
  - **Pt:** **"A: Pt(dhpe)+benzene (Rec)"**.
  - **Licence:** **"(i) No (Rec)"**. Taking only a reaction's identity from Reinhold, McGrady & Perutz (JACS 2004, doi:10.1021/ja0396908) is not steering, so the Pt priors stay in a commercial build.
- **The advisor's DO, quoted:**
  - **Ru (B):** "Replace CHCH3 with CHPh at C7. Choose its orientation and stereo, and say how you chose. One relax check at GFN2. Pass = H40 stays on N29 at both ends, and the bond diff is only the intended change. Drop slice 27 (rotate); don't run it. If CHPh also fails, stop and row the advisor with C/D. No further variants without TJ."
  - **Pt (A):** "Build Pt(dhpe) + benzene, C–H oxidative addition (η²-benzene reactant → cis hydrido-phenyl Pt), as in R17. Run the 1–3 min relax check before it counts. Pass = the η²-benzene reactant is a minimum at GFN2, and the bond diff is only the C–H oxidative addition. Take only the reaction's identity from the paper: no numbers, no structures, no SI. Record (i) in docs/LICENSING.md with this row id."
- **This slice:**
  - builds the Ru ends with C7 as CHPh, in the [2+2] orientation with the product's stereo, and runs one GFN2 relax check under the advisor's rule;
  - builds both Pt(dhpe) + C₆H₆ ends by TS's own construction, and runs one GFN2 relax check under the advisor's rule;
  - records TJ's (i) in `docs/LICENSING.md`.

**Measurements, not gate attempts.** No `src/` file, gate rule, committed `tests/data` fixture or default changes. Each check is one attempt, never retried. Slice 27 is superseded (R19) and never run.

Mission `release-0.7.0` §2.4 R14, R17 and R19, §5.10, §5.12, §5.17, §5.21, §6 (the limits rule); slice 24 (`24-r14-ru-c7me-pt-uma`) items 1, 2 and 6, whose code this slice reuses unchanged; `missions/release-0.7.0/R17_ptir_reaction_proposal.md` §1.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:**
  - both construction rules, by atom index, and the Ru orientation and stereo, each with the reason;
  - every relax setting (slice 24 item 2's, reused, not restated);
  - both PASS rules and what happens on each result;
  - the Pt key goldens, measured by the resolver.
- **Checked by the resolver at `e7ef7ea`, with a throwaway prototype (no calculator)** through the package's `covalent_graph` and `diff_reactant_product`, `make_metal_fixtures.py`'s helpers and `build_ru_c7me.py`'s constants:
  - **Ru:**
    - in `<H>/r_run.xyz`, C0–Ru6–C7–H8 is −180.00°;
    - the +90.0° target gives the signed volume (Ru6 − C7)·[(C0 − C7) × (C8 − C7)] = −4.898 Å³, the sign of the product's (−3.559 Å³). −90.0° gives +4.898 Å³;
    - every built end's graph is `<H>`'s with atom 8 relabelled C plus exactly the phenyl's 11 edges;
    - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 7) forming, (0, 6) breaking}, with keys equal to `RUN_GOLDEN`; the key diff's keys equal `KEY_GOLDEN`;
    - the phenyl's clearance against the rest is 1.170 in `r_run` and in `r_key` (ring atoms only: 1.246), and the product's best ring turn is φ = 30, with ring clearance 1.286.
  - **Pt:**
    - 25 atoms; `r_run`, `r_key` and `p_run` each pass `Atoms.check` (graph exactly as intended);
    - the run diff bonds are exactly {(0, 6) breaking, (6, 12) forming, (1, 12) breaking}, and the key diff bonds {(0, 12) forming, (6, 12) forming, (0, 6) breaking}, with the keys in item 2's goldens;
    - the dhpe placement picks conformer 9 at both ends (bite 104.3°, clearance 1.113; the 80 options span bites of 103.1–149.1°);
    - the build is deterministic: two runs gave the same `r_run` bytes.
- **Below 10:** both results are unknown until the jobs run, which is the point. Named risks:
  - **Ru:** the product's phenyl comes within 2.84 Å of H40 (reactant: 5.15 Å). The anti site is the one farther from H40 (slice 24 item 1), so this is the closest a phenyl gets there. It is recorded, not a reason to change the start;
  - **Ru:** substituent and orientation change together, so a PASS or FAIL does not separate the two. TJ chose B with that known;
  - **Pt:** GFN2 may slip the η²-arene to another C=C, or to η¹, or may not hold it. That is what the check measures. The dhpe bite starts wide (104°) because free-ligand conformers are used; the relax closes it.

## Mini-requirements

**Words used below:**
- **`<H>`:** `tests/data/metal/ru_22_form/H/`, the committed Ru gate fixture. **`<c7me>`:** `research/cores/v0.7.0/measure-r14/ru-c7me/fixture/`. Both **never edited**.
- **`<r19>`:** `research/cores/v0.7.0/measure-r19/`.
  - **`<ph>`:** `<r19>ru-chph/fixture/`, the Ru ends; **`<phr>`:** `<r19>ru-chph/relax/`, its run directory.
  - **`<pa>`:** `<r19>pt-arh/fixture/`, the Pt ends; **`<par>`:** `<r19>pt-arh/relax/`, its run directory.
- **`measure`, `measure_report`, `make_metal_fixtures`, `measure_r14`, `build_ru_c7me`:** the committed tools under `research/cores/v0.7.0/tools/`. They are loaded by file path (`compile` and `exec`, no bytecode) and **never edited**. Loading `measure_r14` registers `measure.SETTINGS["rc"]`.
- **Ru atom names** are 0-based indices in `<H>`'s order: C0, C1, Ru6, C7, C8 (`<H>`'s H8, now the phenyl's ipso carbon), H9, C16 (the NHC carbene carbon), N29, H40. The phenyl's other atoms are appended as 48–57.
- **Pt atom names** are 0-based indices in `<pa>`'s order: C0 and C1 (the η² pair), H6 (on C0), Pt12, P13, P16.

**Units** are the package's: Å, Hartree, Eh/Å.

**Why `measure-r19/`.** Slice 24's `test_committed_runs` covers `measure-r14/`, and a run directory, once written, is never edited. A new sibling keeps slice 24 unchanged. **Why not `tests/data/metal/`:** placing either fixture in the gate is R14 part 3's job, and only after a PASS.

0. **The tools and their test, built and committed before either host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/build_ru_chph.py`** (no arguments; no calculator) writes `<ph>` by item 1's rule.
   - **`research/cores/v0.7.0/tools/build_pt_arh.py`** (no arguments; no calculator) writes `<pa>` by item 2's rule.
   - Each builder takes `--out DIR` to write there instead (for the tests), and is deterministic: two runs give the same bytes.
   - **`research/cores/v0.7.0/tools/measure_r19.py`:**
     - `--item ph` runs the Ru relax check (item 3);
     - `--item pa` runs the Pt relax check (item 4);
     - `--report` writes the report (item 7);
     - any other argument exits 2.
   - **`tests/unit/test_measure_r19.py`** (item 8).
   - **No edit** to `measure.py`, `measure_report.py`, `measure_2r.py`, `measure_r14.py`, `build_ru_c7me.py`, `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py`, `test_measure.py`, `test_measure_2r.py`, `test_measure_r14.py` or `test_metal_fixtures.py`. **Slices 08, 21, 22 and 24's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_r14.py`'s, reusing it:**
     - **Refusal.** If the item's `run.json` exists, it prints `MEASURE <item> <rxn> REFUSED reason=exists` and exits 2, before constructing any calculator.
     - **Input check** before anything is written (items 3 and 4). A failure prints `MEASURE <item> <rxn> INPUT reason=<…>` (through `measure.scrub`) and exits 4. Nothing is written, and it is not an attempt.
     - **Record first, every outcome:** `measure_r14._run`, called unchanged with `measure.make_calculator`. Its `run.json` is opened `mode="x"`, holds `"status": "started"` before the first gradient, and is rewritten with the results on every outcome. A started but unfinished `run.json` counts as the attempt and is never deleted.
     - **Header:** `measure._header(run, measure.settings_record("rc"), measure.xtb_version_line())`, plus `item`, `command` `["python", "research/cores/v0.7.0/tools/measure_r19.py", "--item", <item>]`, `status` `"started"` and `inputs` (`run.inputs`). The item ids are `ph` (rxn `ru_22_form_chph`) and `pa` (rxn `pt_oa_arh`).
     - **Settings:** the recorded `settings` equal `measure.settings_record("rc")` byte for byte. If `measure.Run` needs the item in `measure.SETTINGS`, the driver registers `ph` and `pa` as the same dict object as `"rc"`.
     - **Exit codes:** 0 the run finished and was recorded, whatever it found; 1 it stopped on a calculator or coordinate error (still recorded); 2 refused or a bad argument; 4 the input check failed.
     - **The `MEASURE` line:** `measure._line`'s format.
   - **No committed file holds an absolute or home path.**

1. **The Ru ends (`build_ru_chph.py`).** No calculator.
   - **Inputs:** `<H>/r_run.xyz`, `<H>/r_key.xyz`, `<H>/p_run.xyz` and `<H>/fixture.json`. Each sha256 is recorded in `<ph>/fixture.json` under `inputs`.
   - **The substituent: CHPh** (TJ). Atom 8 becomes the phenyl's ipso carbon (C8). The phenyl's other five carbons are appended as 48–52 and their hydrogens as 53–57: carbon 48 + k carries hydrogen 53 + k. The ring is 8–48–49–50–51–52–8. Atoms 0–47 keep their indices, so C0, Ru6, C7, N29 and H40 keep the names TJ and the advisor used. 58 atoms.
   - **The phenyl:** `make_metal_fixtures.organic("c1ccccc1")` (ETKDGv3 at `FIXTURE_SEED`, then MMFF94, as slice 08), with ring atom 0 as ipso and its hydrogen removed, placed **rigidly**:
     - ipso at C8, and the ipso → para (ring atom 3) axis along `u` = unit(C8 − C7);
     - the in-plane direction ipso → ring atom 1 (its component normal to the axis) along the stated in-plane unit vector `e` (below). Ring atoms 1–5 go to 48–52 in that order.
   - **The orientation in the reactant: the [2+2] orientation.** For the [2+2], C7's p orbital must lie in the Ru6–C7–C0 plane and point at C0. So the carbene's substituent plane (Ru6, C7, C8, H9) is perpendicular to it: C0–Ru6–C7–C8 and C0–Ru6–C7–H9 are ±90° and of opposite sign.
     - **Why this and not `<H>`'s in-plane orientation:** slice 24 left the in-plane alkylidene as an untested alternative cause, and slice 27 was compiled to test it. TJ's B replaces slice 27, so the reactant is built in the orientation the reaction needs.
   - **Reactant ends (`r_run`, and `r_key` from `<H>/r_key.xyz` by the same rule):**
     - rotate {H8, H9} rigidly about the Ru6–C7 axis so that the dihedral C0–Ru6–C7–H8 equals the target;
     - **target:** +90.0° or −90.0°, whichever gives the signed volume (Ru6 − C7)·[(C0 − C7) × (C8 − C7)] the sign of this build's `p_run` (negative). The builder computes both and asserts that exactly one has that sign. The prototype found +90.0°. The chosen target is recorded, not typed. The same target is used for `r_key`, and its sign is asserted there too;
     - C8 = C7 + `radius_sum("C","C")` · unit(rotated H8 − C7); H9 stays at its rotated position;
     - **ring plane coplanar with the carbene plane** (conjugation with Ru=C): `e` = unit(the component of Ru6 − C7 normal to `u`). Both coplanar placements are the same atoms by the ring's symmetry; this rule puts ring atom 48 on the Ru6 side.
   - **The stereo in the product: the phenyl is anti to the NHC**, slice 24's rule unchanged. C16 is found by graph as `build_ru_c7me.carbene` does. The anti site `a` is `<H>/p_run.xyz`'s H9 position and the syn site `s` is its H8 position, as `<c7me>/fixture.json` records (`anti_from_h` 9, `syn_from_h` 8). The builder re-derives both by the rule and asserts them.
     - **Why:** the NHC is the bulkiest group beside C7, and the anti site is the one farther from N29–H40 (slice 24 item 1).
     - **Only this diastereomer is built and run.**
   - **Product (`p_run`):**
     - C8 = C7 + `radius_sum("C","C")` · unit(`a` − C7); H9 moves to `s`;
     - the ring turn: `e` = cos φ · e1 + sin φ · e2, with e1 = unit(u × ẑ) (or u × x̂ if |u_z| ≥ 0.9) and e2 = u × e1;
     - φ is the whole degree in 0–179 that maximises `make_metal_fixtures.clearance` of atoms 48–57 against every atom except 8 and 48–57. The first maximum wins, with a 1e-9 margin. The prototype found φ = 30 (clearance 1.286). That is an expectation, not an asserted value.
   - **`p_key.xyz`** is a byte copy of the new `p_run.xyz`.
   - **XYZ format:** `make_metal_fixtures.xyz_text`, comment line `rxn=ru_22_form sub=H c7=CHPh c7_orient=2+2 charge=0 multiplicity=1`.
   - **`<ph>/fixture.json`:**
     - `rxn` `ru_22_form`, `sub` `H`, `c7` `CHPh`, `c7_orient` `"2+2"`, and `charge`, `multiplicity` and `multiplicity_reason` copied from `<H>/fixture.json`;
     - `active_atoms` and `eta2_atoms` as `<H>`'s;
     - `command` `uv run python research/cores/v0.7.0/tools/build_ru_chph.py`, `inputs` (path → sha256) and `outputs` (each written `.xyz` name → sha256);
     - `stereo`: `{"rule": "phenyl anti to the NHC in the product", "carbene": 16, "anti_from_h": 9, "syn_from_h": 8}`;
     - `orientation`: `{"rotated": [8, 9], "axis": [6, 7], "dihedral": [0, 6, 7, 8], "target_deg": <±90.0>, "start_deg": {"r_run": <…>, "r_key": <…>}, "signed_volume": {"r_run": <…>, "r_key": <…>, "p_run": <…>}, "ring_plane": "carbene plane (Ru6, C7, C8)"}`;
     - `ring_turn_deg` (the product's φ).

     Every index and angle is recorded as found, not typed.
   - **Asserted by the builder** (a failure exits 1 and writes nothing):
     - in each reactant end, C0–Ru6–C7–C8 equals the target and C0–Ru6–C7–H9 equals minus the target, each within 1e-6°, and Ru6–C7–C8–C48 is 0° within 1e-6° (ring in the carbene plane);
     - the signed volume has the product's sign in `r_run`, `r_key` and `p_run`;
     - every end's covalent graph is `<H>`'s with atom 8 relabelled C plus exactly the 11 phenyl edges, and no other change;
     - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 7) forming, (0, 6) breaking}, and its keys equal `RUN_GOLDEN`; the key diff's keys equal `KEY_GOLDEN`. The goldens are read from `build_ru_c7me.py`'s constants by loading it as a tool, not copied;
     - `make_metal_fixtures.clearance` of {8, 48–57} against every atom except C7 is ≥ 1.0 in each end.

2. **The Pt ends (`build_pt_arh.py`): Pt(dhpe) + C₆H₆ → η²-C₆H₆ complex → cis-Pt(H)(C₆H₅)(dhpe).** No calculator. No input file: everything is built from SMILES by TS's own rules.
   - **What the paper gives, and all it gives:** the reaction's identity (TJ's (i)). No number, geometry or SI from it enters the builder, a fixture, a test or the report.
   - **The arene:** `make_metal_fixtures.organic("c1ccccc1")`. The η² pair is `make_metal_fixtures.eta2_atoms(benzene, 0, 1)`, which gives (C0, C1). H6 is C0's hydrogen, found by graph.
   - **The reactant (`r_run`):**
     - Pt over the pair: `make_metal_fixtures.eta2_place("Pt", benzene, 0, 1, sigma=False)`, then `complexed(...)`, as `build_oa_arcl` does. Pt is atom 12;
     - the dhpe chelate, by the rule below, with `away` = −(unit(C0 − Pt) + unit(C1 − Pt)) and `across` = C1 − C0, the directions `phosphines()` uses.
   - **The key reactant (`r_key`):** `make_metal_fixtures.separated(r_run, 12, n, contacts)`. Pt and dhpe move `SEPARATION_ANG` along the η² normal, and the Pt–C contacts are dropped.
   - **The product (`p_run`), as `build_oa_arcl` builds its product:**
     - Pt at the origin, C0 on +x at `radius_sum("Pt","C")`, the ring normal along +y;
     - H6 at (0, `radius_sum("Pt","H")`, 0), with the C0–H6 bond removed;
     - the dhpe chelate with `away` = (−1, −1, 0) and `across` = (1, −1, 0), so the P atoms sit toward −x and −y, cis to each other.
   - **The dhpe rule** (new; `phosphines()` places two PH₃, not a chelate):
     - **Conformers:** `Chem.AddHs(Chem.MolFromSmiles("PCCP"))`, `LIGAND_CONFORMERS` conformers by ETKDGv3 at `FIXTURE_SEED`, then MMFF94, as `protonated()` embeds.
     - **Options:** for each conformer, and each order (P_a, P_b) of its two phosphorus atoms, with d = |P_b − P_a| < 2 · `radius_sum("Pt","P")`:
       - the site is M + √(r² − (d/2)²) · w, where M is the P–P midpoint and r = `radius_sum("Pt","P")`;
       - w is the unit component, normal to P_b − P_a, of v_a + v_b, where v_i = unit(P_i − the mean of P_i's bonded neighbours) (each phosphorus's lone-pair direction);
       - the conformer moves rigidly so that the site lands on Pt, unit(M − site) on `away`, and P_b − P_a on `across`'s component normal to `away`.
     - **Choice:** the option with the largest `clearance` of the ligand against the host, skipping the two Pt–P pairs. Ties go to the earlier conformer, then the earlier order, with a 1e-9 margin. The two Pt–P bonds are added. The prototype found conformer 9 at both ends (bite 104.3°, clearance 1.113). That is an expectation, not an asserted value.
     - **The ligand is dhpe, not PH₃,** because that keeps the documented system (R17 proposal §1).
   - **Atom order, the same in every end:** benzene 0–11 (C 0–5, H 6–11, in `organic`'s order), Pt 12, dhpe 13–24 (P13, C14, C15, P16, H17–H24).
   - **`p_key.xyz`** is a byte copy of `p_run.xyz`.
   - **XYZ format:** `make_metal_fixtures.xyz_text`, comment line `rxn=pt_oa_arh sub=H charge=0 multiplicity=1`.
   - **`<pa>/fixture.json`,** in `make_metal_fixtures.write`'s fields:
     - `rxn` `pt_oa_arh`, `sub` `H`, `charge` 0, `multiplicity` 1, `multiplicity_reason` `"Pt(0) to Pt(II), closed shell"`;
     - `eta2_atoms` [0, 1], and `active_atoms` (the atoms of the edges that differ between `r_key` and `p_key`);
     - `command` `uv run python research/cores/v0.7.0/tools/build_pt_arh.py`, `outputs` (name → sha256);
     - `dhpe`: `{"conformer": <…>, "order": [<P_a>, <P_b>], "bite_deg": {"r_run": <…>, "p_run": <…>}}`;
     - `reaction_source`: `{"doi": "10.1021/ja0396908", "taken": "reaction identity only; no number, structure or SI", "ruling": "TJ (i), advisor row qitem-20261209223858-7c25fc87"}`.
   - **The goldens (measured by the resolver; the builder holds them as literals and asserts them as sets):**
     - `PT_RUN_GOLDEN` = {`H_s_cn1--forming:ring3--Pt_sd_cn4@Pt`, `C_sp3_cn4--breaking:ring3--H_s_cn1@Pt`, `C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt`};
     - `PT_KEY_GOLDEN` = {`C_sp2_cn3--forming:ring3--Pt_sd_cn2@Pt`, `H_s_cn1--forming:ring3--Pt_sd_cn2@Pt`, `C_sp2_cn3--breaking:ring3--H_s_cn1@Pt`}, with no angle or dihedral key.

     These replace the R17 proposal's guessed key shapes, which were never derived. Three bond keys, as `pt_oa_sih` had.
   - **Asserted by the builder** (a failure exits 1 and writes nothing):
     - `Atoms.check` on `r_run`, `r_key` and `p_run`: each covalent graph is exactly the intended one;
     - the three ends have the same symbols, 25 atoms;
     - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 6) breaking, (6, 12) forming, (1, 12) breaking}, with keys equal to `PT_RUN_GOLDEN`;
     - the key diff (`r_key` → `p_key`) bonds are exactly {(0, 12) forming, (6, 12) forming, (0, 6) breaking}, with keys equal to `PT_KEY_GOLDEN`.

3. **Item ph: the Ru relax check (one host job, GFN2).**
   - **What runs:** `measure_r14.measure_rc(run, calculator, r, p)`, unchanged, on `<ph>/r_run.xyz` and `<ph>/p_run.xyz`. That is slice 24 item 2's relax with its settings (`measure.settings_record("rc")`): the gate's end-point relax, GFN2, at most 200 steps per end, charge 0 and multiplicity 1 from the fixture. Nothing is restated or changed.
   - **Input check:**
     - 58 atoms; atom 0 is C, 6 is Ru, 7 is C, 8 is C, 29 is N, 40 is H;
     - N29–H40 bonded in both starts;
     - each input's sha256 equals `<ph>/fixture.json`'s `outputs` record.
   - **The PASS rule, the advisor's:** `measure_r14.verdict_rc`, called unchanged.
     - **(a)** in each relaxed end, (29, 40) is an edge of `covalent_graph`;
     - **(b)** the relaxed diff's bonds are exactly {(0, 7) forming, (0, 6) breaking}.

     **`PASS`** iff (a) at both ends and (b). Otherwise **`FAIL:<reasons>`**, the failing conditions in this order joined by `+`: `proton_moved_r`, `proton_moved_p`, `diff`.
   - **No bare one-end label (slice 24's audit note).** A proton that leaves N29 in only one end also puts bonds into the relaxed diff, so such a verdict reads `FAIL:proton_moved_r+diff` or `FAIL:proton_moved_p+diff`. Tests, report and hand-back use the labels `verdict_rc` returns, and never write a bare one-end label as an expected outcome.
   - **Convergence is recorded, not a PASS condition** (slice 24 item 2).
   - **Recorded in `<phr>/run.json`:**
     - every field `measure_rc` returns, and `stages`, `counts`, `wall_s`, `exit`, `stop_reason` and `outcome`, as slice 24's `run.json` has them;
     - `orientation`: `<ph>/fixture.json`'s `orientation` block, added by the driver;
     - `phenyl_h40_min_ang`: per end, start and relaxed, the smallest distance from H40 to atoms 8 and 48–57, added by the driver.
   - **Geometries in `<phr>`:** `r_relaxed.xyz`, `p_relaxed.xyz`, `history.json`.
   - **Bound:** ≤ 2 × 201 gradient runs. Slice 24's 51-atom rc took 378 in 769 s, so **≈ 13–17 min** for 58 atoms. The measured wall is recorded.

4. **Item pa: the Pt relax check (one host job, GFN2).**
   - **What runs:** the same end-point relax as item 3, through a `measure_pa` in `measure_r19.py` that mirrors `measure_r14.measure_rc`'s loop, with the same settings (`measure.settings_record("rc")`), on `<pa>/r_run.xyz` and `<pa>/p_run.xyz`, charge 0 and multiplicity 1 from the fixture. At most 200 steps per end.
   - **Input check:**
     - 25 atoms; atoms 0 and 1 are C, 6 is H, 12 is Pt, 13 and 16 are P;
     - in `r_run`, Pt12–C0, Pt12–C1 and C0–H6 are bonded and Pt12–H6 is not; in `p_run`, Pt12–C0 and Pt12–H6 are bonded and C0–H6 and Pt12–C1 are not;
     - each input's sha256 equals `<pa>/fixture.json`'s `outputs` record.
   - **The PASS rule, the advisor's, made operational:**
     - **(a) the η² reactant is a minimum at GFN2:** the R relax stops on `converged` (the gate's `fmax=FMAX_PHYSICAL`), **and** the relaxed R's `covalent_graph` equals `r_run`'s. So η² is kept (Pt12–C0 and Pt12–C1 present), C0–H6 is kept, there is no Pt12–H6, and nothing else changes;
     - **(b)** the relaxed P's `covalent_graph` equals `p_run`'s;
     - **(c) the bond diff is only the C–H oxidative addition:** the relaxed diff's bonds are exactly {(0, 6) breaking, (6, 12) forming, (1, 12) breaking}.

     **`PASS`** iff (a), (b) and (c). Otherwise **`FAIL:<reasons>`**, joined by `+` in this order: `r_not_converged`, `r_graph`, `p_graph`, `diff`.
   - **Why "a minimum" means converged with the graph kept, and no Hessian:** it is what the gate's end-point relax asks of the start. The gate takes no Hessian there, and a frequency check would be a new code path that the advisor did not ask for. **R's convergence is a PASS condition here,** unlike item 3, because the advisor's rule names a minimum. P's convergence is recorded only.
   - **No bare one-end label:** a graph change in one end that also shows in the diff reads `…+diff`. Tests assert the string `verdict_pa` returns.
   - **Recorded in `<par>/run.json`:**
     - per end, `measure._relax_record`; at the start and relaxed, the distances Pt12–C0, Pt12–C1, C0–H6, Pt12–H6, C0–C1, Pt12–P13 and Pt12–P16, and H6's nearest heavy atom with its distance; and `graph_changes` against its start;
     - `relaxed_diff` (bonds with atoms, action and key, and the keys), `checks` (`{"r_converged", "r_graph_kept", "p_graph_kept", "diff_exact"}`), `verdict`, `stages`, `counts`, `wall_s`, `exit`, `stop_reason` and `outcome`, as in item 3;
     - `reaction_source`: `<pa>/fixture.json`'s block.
   - **Geometries in `<par>`:** `r_relaxed.xyz`, `p_relaxed.xyz`, `history.json`.
   - **Bound:** ≤ 2 × 201 gradient runs at ≈ 0.36 s each (`pt_oa_sih`'s 24 atoms), so **≈ 1–3 min**.

5. **The host jobs: two, one attempt each,** after `<tools>`, from the project root, in either order:
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r19-ru-chph-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r19-ru-chph --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r19.py --item ph > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"

   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r19-pt-arh-$(date -u +%Y%m%dT%H%M%SZ).log"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r19-pt-arh --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r19.py --item pa > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** is not an attempt either. Stop and hand back; do not edit anything to make it pass.
   - **Any other exit** is the run's result and is recorded.

6. **One attempt each; the outcome rules are fixed now.**
   - **Ru `PASS`:** recorded. The CHPh ends may become the Ru gate item in R14 part 3; this slice does not place them.
   - **Ru `FAIL`, or an error:** recorded, then **stop**. Per the advisor, the lead rows the advisor with C/D. No other orientation, no syn diastereomer, no in-plane CHPh, no other substituent, no setting change, no R-only rerun.
   - **Pt `PASS`:** recorded. `pt_oa_arh` may become the gate's Pt/Ir item in R14 part 3 (with the Pt/Ir held-out replan); this slice does not place it.
   - **Pt `FAIL`, or an error:** recorded, then **stop**. No C₆F₆, no other ligand, arene pair or setting. The question goes back to TJ.
   - **Either way:** nothing is retried, resumed, deleted, re-run or tuned after a result. A run directory, once written, is never deleted or edited. **The second Phase G starts only when both items pass, or TJ rules otherwise** (the advisor's done).

7. **The report: `measure_r19.py --report`** writes `<r19>MEASURE_R19.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r19 -->` and `<!-- END GENERATED: measure-r19 -->` and is byte-deterministic:
     - per item, `ph` then `pa`, its `MEASURE` line, then every result field as `key=value` through `measure_report._fields` unchanged;
     - `MEASURE <item> missing` for an item whose `run.json` is absent or not `finished`.
   - **Exit:** 0 when both runs are present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R19 checks: Ru CHPh in the [2+2] orientation and Pt(dhpe) + benzene (not gate attempts)` with the two markers.
   - **The reading,** written by the builder below the block, states each result and then, by these rules fixed in advance:
     - **ph:** per end, whether H40 stayed on N29, H40's nearest heavy atom and distance, C0–C7 and Ru6–C0 relaxed, `phenyl_h40_min_ang`, and convergence (on `max_steps`, the last gradient max). Compare with slice 24's rc (`measure-r14/ru-c7me/relax/run.json`: H40 on Ru at both ends). On `FAIL`, name each failing condition and the extra or missing diff bonds, and say it goes to the advisor with C/D, not to a fix;
     - **pa:** per end, the η² contacts and C0–H6 relaxed, H6's nearest heavy atom, the graph changes and convergence. On `FAIL`, name each failing condition (for example η² slipped to another pair, the C–H broke in R, or R did not converge) and say it goes back to TJ;
     - **every claim** carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`;
     - **nothing** from the paper beyond the reaction's identity: no comparison with its numbers or structures.

8. **Tests: `tests/unit/test_measure_r19.py`,** with `no_network`, `guard_home` and `tmp_path`, with no GFN2. The calculator is a stub or a monkeypatched constructor.
   - `test_ph_regenerates`, `test_pa_regenerates`: each builder `--out <tmp>` gives bytes equal to the committed files, twice.
   - `test_ph_orientation`: on the committed files, item 1's dihedral, ring-plane and signed-volume assertions, and that the recorded `target_deg` is the one with the product's sign.
   - `test_ph_graphs`: item 1's graph, run-diff and key-diff assertions, against `build_ru_c7me.py`'s golden constants.
   - `test_ph_indices_kept`: atoms 0–47 have `<H>`'s symbols except atom 8 (C). In the reactant ends, every atom other than 8 and 9 has `<H>`'s coordinates; in `p_run`, every atom other than 8 and 9. Atoms 48–52 are C and 53–57 are H. `p_run.xyz` differs from `<c7me>/p_run.xyz`.
   - `test_pa_graphs`: item 2's assertions on the committed files, against `PT_RUN_GOLDEN` and `PT_KEY_GOLDEN`; the atom order of item 2; `reaction_source` as item 2 states.
   - `test_refuses_existing`: for each item, an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_input_check_ph`, `test_input_check_pa`: a swapped element, a broken required bond in a start (N29–H40; Pt12–C0), and an input whose sha256 differs from the record each give exit 4 with nothing written.
   - `test_settings`: each item's recorded `settings` equals `measure.settings_record("rc")`.
   - `test_ph_verdicts`: the relax is replaced by a spy returning given geometries. Each case writes every field of item 3 with `status: finished`, and the expected verdict is the string `verdict_rc` returns. The cases:
     - PASS;
     - H40 on Ru in P only (`FAIL:proton_moved_p+diff`);
     - H40 on Ru in both ends, the diff otherwise exact (`FAIL:proton_moved_r+proton_moved_p`).
   - `test_pa_verdicts`, the same way, against `verdict_pa`:
     - PASS;
     - R unconverged with the graph kept (`FAIL:r_not_converged`);
     - η² slipped in R to (1, 12) and (2, 12) (`FAIL:r_graph+diff`);
     - C0–H6 broken in R (`FAIL:r_graph+diff`);
     - an extra Pt12–H bond in P from a dhpe hydrogen (`FAIL:p_graph+diff`).

     No case asserts a bare one-end graph label.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE <item> missing` and exit 1.
   - `test_frozen_tools_unchanged`: the files in item 0's "No edit" list have the blob ids they have at `<Start>` (the builder writes `<Start>`'s sha into the test), and `git diff --exit-code <Start> -- research/cores/v0.7.0/measure-r14` holds.
   - `test_committed_runs`: each tracked `run.json` under `<r19>` has `status: finished` and its item, and no tracked file under `<r19>` holds a home path. At `<tools>`, with no run committed, it holds vacuously and says so in its docstring.

9. **`docs/LICENSING.md`: TJ's (i), recorded.** A new section, `## Reactions chosen from a restricted paper`, placed after `## TJ's decisions on the ingestion gap analysis (D1 to D7)`, holds:
   - TJ's words verbatim, **"(i) No (Rec)"**, with the advisor row `qitem-20261209223858-7c25fc87`, and the question it answers: whether choosing a reaction from a restricted paper counts as steering under the one filter;
   - the ruling: taking only a reaction's identity (which reaction, and that a precomplex and a TS exist) from a restricted paper is **not steering**. It adds no `source` record, and the priors computed from TS's own build of that reaction stay in a commercial build;
   - the case: `pt_oa_arh`, Pt(dhpe) + C₆H₆, from Reinhold, McGrady & Perutz, JACS 2004, doi:10.1021/ja0396908, licence none stated (restricted). Only the abstract was read; no number, structure or SI was taken (R17 proposal §1);
   - the limit: a number, a geometry, a start constraint or an SI file taken from such a paper is still steering (D3) and is flagged.

   **The released history (TJ, verbatim, advisor row `qitem-20261209225027-9b37e513`: "A: leave history (Rec)").** The advisor's DO: "`docs/LICENSING.md` states plainly that releases v0.5.0–v0.6.x carried these three cited values (with DOIs and licences) and that v0.7.0 replaced them, citing this row."
   - **Where:** in `## Where restricted numbers still sit`, **replacing** the one sentence slice 28 item 6 writes there ("the same numbers are in the shipped table of the released versions up to v0.6.x … v0.7.0 replaced them"), so the fact is stated once, completely.
   - **The paragraph states plainly:**
     - releases v0.5.0–v0.6.x shipped three cited values in the library table: the two Kubelka 2017 values (doi:10.1021/acs.jpca.6b12240, CC-BY-NC-ND) and the one Black 2012 value (doi:10.1073/pnas.1209316109, no licence stated);
     - v0.7.0 replaced them with TS-computed `computed_ts` values (slice 26), which stay flagged through their `source` records, so the one filter still drops them;
     - published history is left as it is: no published ref is rewritten and nothing is force-pushed. It cites TJ's row `qitem-20261209225027-9b37e513`.
   - Slice 28's snapshot paragraph (the local-only root) is kept as it is.

   **Ordered after slice 28,** which also edits `docs/LICENSING.md`. This slice edits only the new section and that one sentence, and keeps the rest of the file byte for byte.

10. **Committed,** each by explicit path:
    - at `<tools>`: `build_ru_chph.py`, `build_pt_arh.py`, `measure_r19.py`, `test_measure_r19.py`, `<ph>`'s five files and `<pa>`'s five files (`r_run.xyz`, `r_key.xyz`, `p_run.xyz`, `p_key.xyz`, `fixture.json`), and `docs/LICENSING.md`;
    - after the jobs: each run directory's `run.json`, `history.json`, `r_relaxed.xyz` and `p_relaxed.xyz`, and `MEASURE_R19.md`.

    Nothing else a run wrote is committed.

11. **Hand-back** to the lead:
    - both `MEASURE` lines, verbatim;
    - for each item, the verdict, the checks, each end's convergence, and (ph) H40's nearest atom or (pa) the η² contacts;
    - the reading's summary;
    - the `<tools>` sha, the final sha and both log paths.

    The lead rows the advisor (`advisor-lead@kernel`) with both results. Nothing in this slice places a fixture in the gate or starts a Phase G.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD, after slice 28 is audited).
- [x] Write `build_ru_chph.py`, `build_pt_arh.py`, `measure_r19.py` and `tests/unit/test_measure_r19.py`, tests first. Run both builders, then `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [x] Write the `docs/LICENSING.md` section (item 9).
- [x] Commit the four tools, `<ph>`, `<pa>` and `docs/LICENSING.md` alone, by explicit path: that is `<tools>`. No host job before this commit.
- [x] Submit the two host jobs (item 5) and log each exit.
- [x] Run `measure_r19.py --report`, then write the reading under the block.
- [x] Commit the run files and `MEASURE_R19.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, any file named in item 0's "No edit" list, or anything under `research/cores/v0.7.0/measure/`, `measure-2r/` or `measure-r14/`.
- **DO NOT** edit `tests/data/`, the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any shipped table, the source ledger (`src/eta_tsopt/library/data/sources.json`), `SOURCES.md`, `R14_pt_level_proposal.md`, `R17_ptir_reaction_proposal.md` or anything under `missions/release-0.7.0/closed/`.
- **DO NOT** treat either run as a gate attempt, start a Phase G, or place either fixture in the gate (R14 part 3).
- **DO NOT** build or run a Ru variant other than item 1's (no in-plane CHPh, no −90°, no syn phenyl, no CHCH3 rerun, no slice 27 build), or a Pt variant other than item 2's (no C₆F₆, no PH₃, no other arene pair), or an Ir check.
- **DO NOT** open, fetch or read the Reinhold 2004 full text or SI, or take any number or geometry from it (TJ's (i); D3).
- **DO NOT** change any setting of slice 24 item 2, or pass `--max-grad-calls`.
- **DO NOT** retry, resume, delete or re-run a recorded run, or change a setting after a result. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run GFN2 outside the host queue, or at a charge or multiplicity other than the fixture's.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.
- **DO NOT** read the Ru held-out geometry files to design or check the build.
- **DO NOT** write a bare one-end label (`FAIL:proton_moved_r`, `FAIL:proton_moved_p`, `FAIL:r_graph`, `FAIL:p_graph`) as an expected verdict where the diff also changes (items 3 and 4).

## Proof contract

- [x] `<tools>` (the four tools, `<ph>`, `<pa>` and `docs/LICENSING.md`) is committed before either host job's log is opened.
- [x] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` PASSES every item 8 test and every slice 08, 21, 22 and 24 test, unchanged.
- [x] For each builder, `uv run --frozen python -I research/cores/v0.7.0/tools/<builder>.py --out <tmp>` then `diff -r <tmp> <its fixture dir>` exits 0.
- [x] Two host-job exits are recorded with their log paths, neither `75` nor `4` at the end; or an exit-4 hand-back with the error, and no attempt.
- [x] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r19.py --report; echo $?` prints both `MEASURE` lines and exits 0.
- [x] `<phr>/run.json` and `<par>/run.json` have `status: finished`, both relax records, `checks` and `verdict`, plus `orientation` (ph) or `reaction_source` (pa) (`::test_committed_runs`).
- [x] `git diff <Start> -- docs/LICENSING.md` adds only item 9's section and replaces only slice 28's one released-history sentence with item 9's paragraph, which names v0.5.0–v0.6.x, both DOIs with their licences, and row `qitem-20261209225027-9b37e513`.
- [x] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock SOURCES.md research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/measure_r14.py research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_measure_r14.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form missions/release-0.7.0/R14_pt_level_proposal.md missions/release-0.7.0/R17_ptir_reaction_proposal.md missions/release-0.7.0/closed` exits 0.
- [x] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/build_ru_chph.py`, `research/cores/v0.7.0/tools/build_pt_arh.py`, `research/cores/v0.7.0/tools/measure_r19.py`, `tests/unit/test_measure_r19.py`, `docs/LICENSING.md`;
  - paths under `research/cores/v0.7.0/measure-r19/`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [x] **Push guard (mission §5.16 step 7), over this slice's commits:** every line of step 7, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [x] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/tools/build_ru_chph.py research/cores/v0.7.0/tools/build_pt_arh.py research/cores/v0.7.0/tools/measure_r19.py tests/unit/test_measure_r19.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [x] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [x] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [x] The hand-back quotes both `MEASURE` lines verbatim.

## Source material

- Mission §2.4 R14, R17 and R19; §5.10 (`ru_22_form`, `pt_oa_sih`); §5.12; §5.16 step 7; §5.17; §5.21 (the steering rule); §6 (the limits rule).
- TJ: advisor row `qitem-20261209223858-7c25fc87` (Ru B, Pt A, licence (i)); the lead's row `qitem-20261209223934-307082e9`. TJ's "A: leave history (Rec)": advisor row `qitem-20261209225027-9b37e513` (answering `qitem-20261209220512-c1cc91ad2fa900ba`); the lead's row `qitem-20261209225043-39321bd0`.
- `missions/release-0.7.0/R17_ptir_reaction_proposal.md` §1 (the reaction, the paper's licence verdict, the abstract-only read) and §4.
- Slice 24 (audited): `SPEC.md` items 1, 2 and 6; `PROOF.md` (the `+diff` label note); `build_ru_c7me.py` (`RUN_GOLDEN`, `KEY_GOLDEN`, `carbene`, `volume`, `read_xyz`) and `measure_r14.py` (`measure`, `measure_report`, `SETTINGS["rc"]`, `measure_rc`, `verdict_rc`, `_run`, `_diff_record`, `StageRecorder`, `InputError`); `measure-r14/ru-c7me/relax/run.json` and `MEASURE_R14.md` @ `ac1e13d`.
- Slice 27's SPEC (superseded, never run), for the [2+2] orientation's definition.
- `make_metal_fixtures.py` (`organic`, `eta2_atoms`, `eta2_place`, `complexed`, `separated`, `clearance`, `radius_sum`, `unit`, `normal_part`, `rotation`, `Atoms`, `xyz_text`, `build_oa_arcl`, `phosphines`, `protonated`, `FIXTURE_SEED`, `LIGAND_CONFORMERS`, `SEPARATION_ANG`).
- Slice 21's `measure.py` (`_header`, `_line`, `settings_record`, `make_calculator`, `xtb_version_line`, `scrub`, `Run`, `_relax_record`, `_ERRORS`) and `measure_report.py` (`_fields`).
- `docs/LICENSING.md` (D3, the one filter), as slice 28 leaves it.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R19, spec-only): TJ's Ru "B: CHPh" (the [2+2] orientation, phenyl anti to the NHC) and Pt "A: Pt(dhpe)+benzene", one GFN2 relax check each by the advisor's rules, and TJ's licence (i) in `docs/LICENSING.md`. Two host jobs; no `src/` edit, no `tests/data` edit, no gate attempt. Supersedes slice 27.

## Dependencies

- OPR.0.7.0.24 (24-r14-ru-c7me-pt-uma): audited; `build_ru_c7me.py`, `measure_r14.py` and its fixture, reused unchanged.
- OPR.0.7.0.28 (28-r18-snapshot-local): it edits `docs/LICENSING.md`, so this slice is built after it is audited.
- **Not built:** the optional `ir_oa_hh` / `ir_oa_ch` relax checks. No builder exists for either type (slice 14 item 1 creates them), so a check would mean designing slice 14's fixtures here. They stay a named follow-on for the Pt/Ir held-out replan.
