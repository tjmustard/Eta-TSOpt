---
id: OPR.0.7.0.14
slice: 14-ptir-panel
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "After the Ni stall check continues, run the Pt/Ir panel (pt_oa_arh, ir_oa_hh, ir_oa_ch, pt_xa_cl, pt_xa_br; the second gate's H run reused) and the Pt/Ir held-out (Pt(dhpe) + fluorobenzene, the C-H ortho to F) through run_metal.py, merge the Pt/Ir computed priors and cores into the shipped tables with slice 12's tools, and end at stall point 2 for ptir."
depends_on: [OPR.0.7.0.13]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, research/cores/v0.7.0/STALL.md, tests/unit/test_metal_fixtures.py, tests/unit/test_pt_arh_fixtures.py, tests/unit/test_heldout.py, research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/build_pt_arh.py, research/cores/v0.7.0/tools/check_heldout.py, "research/cores/v0.7.0/runs/pt_*/**", "research/cores/v0.7.0/runs/ir_*/**", "research/cores/v0.7.0/heldout/ptir/**", "tests/data/metal/pt_oa_arh/**", "tests/data/metal/pt_xa_*/**", "tests/data/metal/ir_*/**", "tests/data/heldout/ptir/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-11"
---

# MiniPRD: The Pt/Ir panel and its held-out run

## Intent

Build the Pt/Ir family panel (tooling name `ptir`) with slice 12's tools:
1. Generate `ir_oa_hh`, `ir_oa_ch`, `pt_xa_cl` and `pt_xa_br`.
2. Run every Pt/Ir panel member (`pt_oa_arh`'s second-gate H run, `research/cores/v0.7.0/runs/pt_oa_arh/H`, is reused) and the Pt/Ir held-out (`pt_oa_arh` on fluorobenzene, the C–H ortho to F) through `run_metal.py`.
3. Derive and merge the Pt/Ir `computed` priors, and build the Pt/Ir cores.
4. Record `PANEL.md` per type, and end at **stall point 2** for `ptir`.

Mission `release-0.7.0` §5.10 (Pt/Ir rows), §5.11, §5.12, §5.13, §5.14; findings F23, F26, F27, F33; ADR-0060, ADR-0064, ADR-0066, ADR-0070. Replan R1, batch 3; **R24** (R14 part 3): the gate type is `pt_oa_arh` (TJ, "A: Pt(dhpe)+benzene (Rec)", advisor row `qitem-20261209223858-7c25fc87`), so it replaces `pt_oa_sih` in the panel, and the held-out changes with it.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every tool and rule this slice runs is written and tested by slices 09–12, 29 and 33. This slice adds four fixture types, four `pt_oa_arh` substituents and the new held-out, runs, and records.
- **The models** are fixed in mission §5.10. All five types are charge 0, multiplicity 1, closed shell. The halide-abstraction mechanism and its silane partner are labelled [resolve] there (F33), and that label goes into each `pt_xa_*` `reaction_class`.
- **The Pt/Ir keys, measured** (prototype P2, key graphs through `diff_reactant_product` with the token). The golden lists for item 2:
  - `pt_oa_arh` (R24; measured by slice 29, `tests/unit/test_measure_r19.py` `PT_KEY_GOLDEN`): `C_sp2_cn3--forming:ring3--Pt_sd_cn2@Pt`, `H_s_cn1--forming:ring3--Pt_sd_cn2@Pt`, `C_sp2_cn3--breaking:ring3--H_s_cn1@Pt`. No angle or dihedral key. It shares no key with another Pt/Ir type. (`pt_oa_sih`'s three Si keys leave the panel; it is no longer run.)
  - `ir_oa_hh`: `H_s_cn1--breaking:ring3--H_s_cn1@Ir`, `H_s_cn1--forming:ring3--Ir_sd_cn4@Ir`.
  - `ir_oa_ch`: `C_sp3_cn4--breaking:ring3--H_s_cn1@Ir`, `C_sp3_cn4--forming:ring3--Ir_sd_cn6@Ir`, `H_s_cn1--forming:ring3--Ir_sd_cn6@Ir`.
  - `pt_xa_cl`: the bonds `Cl_term_cn1--breaking:ring4--Pt_sd_cn4@Pt`, `Cl_term_cn1--forming:ring4--Si_sp3_cn4@Pt`, `H_s_cn1--breaking:ring4--Si_sp3_cn4@Pt`, `H_s_cn1--forming:ring4--Pt_sd_cn4@Pt`; the angles `Cl_term_cn1--Pt_sd_cn4--H_s_cn1@Pt`, `Cl_term_cn1--Si_sp3_cn4--H_s_cn1@Pt`, `Pt_sd_cn4--Cl_term_cn1--Si_sp3_cn4@Pt`, `Pt_sd_cn4--H_s_cn1--Si_sp3_cn4@Pt`.
  - `pt_xa_br`: the same eight with `Br_term_cn1` in place of `Cl_term_cn1` (the angle `Pt_sd_cn4--H_s_cn1--Si_sp3_cn4@Pt` and the two `H_s_cn1` bonds are shared with `pt_xa_cl`).

  That is 21 distinct keys (14 bond keys) and 5 cores at the ceiling, unchanged by R24 (3 bond keys out, 3 in).
- **The `pt_oa_arh` substituent rule, by resolve (R24):** X ∈ {H, Me, OMe, F, CF₃} on the arene carbon **para to C0**, the carbon whose C–H breaks. That is §5.10's "para on the aryl" rule as the Pd OA types apply it to C_ipso. X is then four bonds from C0 and at least three from every key-active atom, so the descriptors and the distance-2 neighbourhoods of C0, H6 and Pt stay those of the H member. (R17's proposal wrote "a C–H meta to X"; para is the mission's existing rule and keeps X farther from the active atoms.)
- **The Pt/Ir held-out, by resolve (R24; §5.14):** Pt(dhpe) + C₆H₅F, the C–H **ortho to F**: C0 carries H6, its ring neighbour other than C1 carries F, and the η² pair is C0–C1, away from F. C0, H6 and Pt keep the panel's descriptors, and F sits two bonds from C0, where every panel member has an H. So `check_heldout.py`'s distance-2 rule holds by construction, and the script checks it before any GFN2. It replaces `pt_oa_sih` + H–SiCl₃, whose type no longer runs. No held-out has been run, so F27's "fixed before any panel run" holds.
- **Below 10:** Pt/Ir yield and the held-out verdict are measured here. GFN2 may take a C–F path on the held-out; that is its one attempt's result, recorded, never a re-run.

## Mini-requirements

1. **Precondition.**
   - `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2 --require-pass` exits 0 (slice 33's `GATE2.md`; R24).
   - `research/cores/v0.7.0/STALL.md`'s `family=ni` line reads `verdict=continue`.

   If either fails, stop before any run and hand back.
2. **Fixtures.** `make_metal_fixtures.py` gains four types, each charge 0, multiplicity 1, with substituents `H, Me, OMe, F, CF3` para on the named aryl:

   | rxn | Model (R → P) | η² atoms (run R) | Aryl carrying the substituent |
   |---|---|---|---|
   | `ir_oa_hh` | trans-IrCl(CO)(PH₃)(PH₂Ar) + H₂ → cis-Ir(H)₂Cl(CO)(PH₃)(PH₂Ar) | H, H | the phosphine's aryl |
   | `ir_oa_ch` | CpIr(PH₃) + CH₃–Ar → CpIr(H)(CH₂Ar)(PH₃) (benzylic C–H) | the benzylic C and one of its H | the toluene's aryl |
   | `pt_xa_cl` | trans-Pt(Cl)(CH₃)(PH₃)₂ + H–SiH₂Ar → trans-Pt(H)(CH₃)(PH₃)₂ + Cl–SiH₂Ar | Si, H | the silane's aryl |
   | `pt_xa_br` | as `pt_xa_cl`, with Br | Si, H | the silane's aryl |

   - `r_key` and `p_key` are separated (`SEPARATION_ANG`); `r_run` is the reactant side complexed through the two η² atoms at radius sums, as slice 08 item 1; `p_run` = `p_key`.
   - **Tests.** `tests/unit/test_metal_fixtures.py`'s five fixture tests (regeneration, golden key diff, golden run diff, descriptor equality, charge/multiplicity) are extended to the four types, with the key goldens as listed in §1. The run-diff golden is the generator's measured `r_run`→`p_run` bond set, which must carry the token.
   - **`pt_oa_arh` substituents and the held-out (R24), by `build_pt_arh.py`** (slice 29's builder; edited by name here). It gains `--sub <H|Me|OMe|F|CF3>` (default `H`) with X para to C0 (§1), and `--heldout` (C₆H₅F, F on C0's other ring neighbour, §1). Atom order: the H member's 25 atoms first, in its order, with the H on the substituted carbon replaced by X's (or F's) first atom and X's other atoms appended, so atoms 0, 1, 6 and 12 keep their indices. `--sub H` output stays byte-identical to `tests/data/metal/pt_oa_arh/H/` (slice 33's `test_placement_regenerates` must still pass unedited). It writes `tests/data/metal/pt_oa_arh/<sub>/` for Me, OMe, F and CF3, and `tests/data/heldout/ptir/`, replacing slice 08's `pt_oa_sih` + H–SiCl₃ files there (audited data, replaced by name).
   - **Tests: `tests/unit/test_pt_arh_fixtures.py`** (new): regeneration of the four substituents and the held-out, byte-identical; each key diff equals §1's `pt_oa_arh` golden; each run diff is exactly slice 33's declared set {(0, 6) breaking, (1, 12) breaking, (6, 12) forming} with `@Pt`; C0, H6 and Pt12 keep the H member's descriptors in all five and in the held-out; charge 0, multiplicity 1.
   - **Audited edits for the held-out swap, each named:** `tests/unit/test_metal_fixtures.py` `OWN_HELDOUT` drops `"pt_oa_sih": "ptir"` (its `pt_oa_sih` panel cases stay and still regenerate); `research/cores/v0.7.0/tools/check_heldout.py` `HELDOUTS` row `("PtIr", "H-SiCl3", "ptir", "pt_oa_sih")` becomes `("PtIr", "PhF-orthoCH", "ptir", "pt_oa_arh")`; `tests/unit/test_heldout.py:171` `["PtIr", "H-SiCl3"]` becomes `["PtIr", "PhF-orthoCH"]`. Nothing else in those files changes.
   - **Before any GFN2:** `check_heldout.py` prints the `ptir` line `descriptors=equal neighbourhood=differs ok`. Otherwise stop and hand back; never change the held-out to pass.
3. **Runs.** One host job per type, in this order (the command as slice 12 item 3, `--job ts-v070-panel-<rxn>`):
   - `pt_oa_arh` with `--sub Me --sub OMe --sub F --sub CF3` (H is the second gate's run);
   - `ir_oa_hh`, `ir_oa_ch`, `pt_xa_cl` and `pt_xa_br` with all five;
   - each type command ends `--root research/cores/v0.7.0/runs` (R24, slice 12 item 3);
   - then `--job ts-v070-heldout-ptir … run_metal.py --heldout ptir`, with no `--root`.

   One attempt per run; `exit: 75` means submit again. Logs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
4. **Held-out check.** `uv run --frozen python -I research/cores/v0.7.0/tools/check_heldout.py` prints the `ptir` line `ok`. The held-out run's `verdict.json` is recorded as it is; a held-out FAIL is a stall (item 9), never a re-run.
5. **Priors.** The slice 12 item 5 commands, twice, in this order: first with `--runs 'research/cores/v0.7.0/runs/pt_*/*/run.json' --out "$T/pt.json"`, merged into the shipped table; then with `--runs 'research/cores/v0.7.0/runs/ir_*/*/run.json' --out "$T/ir.json"`, merged into the result. The `@Pt` and `@Ir` keys never coincide, so the order changes no value. Then `check_priors.py` (mission §5.16 step 1's command) exits 0. The held-out directory is never in a glob.
6. **Cores.** `make_core_template.py` per verified Pt/Ir H run, then `build_core_table.py --family ptir`, then `uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` exits 0. The template ids are slice 12 item 6's Pt/Ir rows (`pt0_dhpe_arh_oa_v1`, `ir1_clco_pph3x2_hh_oa_v1`, `ir1_cp_pph3_ch_oa_v1`, `pt2_me_pph3x2_cl_xa_v1`, `pt2_me_pph3x2_br_xa_v1`).
7. **Records.**
   - `panel_report.py --rxn <rxn>` for the five Pt/Ir types, then `panel_report.py --stall --family ptir`. The latter regenerates `STALL.md` with the `pd`, `ni` and `ptir` lines. For `ptir`, `R` = 19 and `T` = 4 (Rh 14/3 and Ru 5/1 still to run; R24).
   - `tests/unit/test_v070_runs.py::test_panel_records_regenerate` and `tests/unit/test_computed_priors.py::test_shipped_computed_entries` pass over the Pt/Ir additions unchanged. If either needs an edit, stop and hand back: the slice-12 tests are family-agnostic.
8. **Committed, by explicit path:** the new fixtures and the replaced `tests/data/heldout/ptir/` files; each Pt/Ir run's files (as slice 10 item 4); each `template.json` and `PANEL.md`; `STALL.md`; the two shipped tables; the generator, `build_pt_arh.py`, `check_heldout.py` and the three test files.
9. **Hand-back (stall point 2).** Quote the `STALL2 family=ptir …` line, the five `PANEL.md` totals, the `MERGE` line and the `CORE` lines.
   - On `stop`, the lead files TJ's question with them. Nothing is tuned, re-run or relabelled.
   - On `continue`, the lead dispatches slice 15.

## 3. Implementation Plan (Task List)

- [ ] Check the precondition. Read slice 12's tools and the `PANEL.md` and `STALL.md` formats, the generator, and `build_pt_arh.py`.
- [ ] Extend the generator and `build_pt_arh.py` and their tests; make the three named held-out edits; run `check_heldout.py` before any job. Submit the five type jobs and the held-out job, one at a time.
- [ ] Derive and merge the priors, make the templates, build and check the cores, and write the reports.
- [ ] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** start without item 1's precondition.
- **DO NOT** retry, resume, delete or re-run a run, or change any fixture, setting or rule after a verdict.
- **DO NOT** pass `--max-grad-calls`.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** put a held-out run in a panel glob, a shipped table or `comparisons`, and **DO NOT** change a held-out after item 2 writes it (R24's swap is the only change, before any run).
- **DO NOT** type a value or coordinate by hand. **DO NOT** take keys from a run geometry.
- **DO NOT** touch another family's templates, gaps, keys or runs.
- **DO NOT** edit `src/` code, `tools/`, or slices 09–12's and 33's tools and tests, except item 2's named edits (`build_pt_arh.py`, `check_heldout.py`'s one row, `test_metal_fixtures.py`'s one mapping entry, `test_heldout.py:171`). **DO NOT** run `pt_oa_sih`.
- **DO NOT** set `approved=True`.
- **DO NOT** lower, soften or relabel a count, or work around a stall.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] The item-1 precondition is quoted in `PROOF.md`. Six host-job exits are recorded (five types and the held-out).
- [ ] `tests/unit/test_metal_fixtures.py` PASSED for `ir_oa_hh`, `ir_oa_ch`, `pt_xa_cl` and `pt_xa_br`.
- [ ] `tests/unit/test_pt_arh_fixtures.py`, `tests/unit/test_gate_fixtures.py` and `tests/unit/test_heldout.py` PASSED; `check_heldout.py`'s `ptir` line `ok` before the first job is quoted in `PROOF.md`.
- [ ] `tests/unit/test_v070_runs.py` and `tests/unit/test_computed_priors.py` PASSED, unedited.
- [ ] `check_priors.py` exits 0 with a `PRIOR key=<k> scheme=<s> check=pass` line per Pt/Ir computed entry, `computed` being among the `+`-joined schemes `<s>` (slice 11's format, R17). `check_cores.py check` exits 0 with a `CORE … ok` line per Pt/Ir core.
- [ ] `check_heldout.py` prints the `ptir` line `ok`.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories` exits 0 with zero findings.
- [ ] `panel_report.py --stall --family ptir` prints the `STALL2 family=ptir` line. Its exit is reported as the stall verdict, not as a slice failure.
- [ ] `git diff --exit-code <start> -- 'src/**/*.py' tools/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/make_core_template.py research/cores/v0.7.0/tools/build_core_table.py research/cores/v0.7.0/tools/panel_report.py research/cores/v0.7.0/tools/gate_report.py tests/data/metal/pt_oa_arh/H tests/data/metal/pt_oa_sih` exits 0.
- [ ] The slice oracle exits 0.

## Source material

- Mission §2.4 R17 (the proposal's panel and held-out notes), R19, R24; §5.10 (Pt/Ir rows), §5.12 (the ceiling table, stall point 2), §5.13, §5.14 (the Pt/Ir held-out), §6.
- Slice 12's tools and formats; slice 29's `build_pt_arh.py`; slice 33's placement and `GATE2.md`.
- Reinhold, McGrady, Perutz, JACS 2004, doi:10.1021/ja0396908: the reaction's identity only, nothing numeric (TJ's (i), ADR-0070).
- Prototype P2 (`$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/f23/f23_ceiling.out`, prototype figures).
- Lore: ADR-0060, ADR-0064, ADR-0066.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 3)
- R24 (2026-12-11, R14 part 3): `pt_oa_arh` replaces `pt_oa_sih` as the gate type and panel member (intent, §1 keys, items 2, 3, 6); its substituents para to C0 and the held-out Pt(dhpe) + C₆H₅F (C–H ortho to F) by `build_pt_arh.py`, with three named audited edits for the held-out swap (item 2); the second gate's precondition and the run root (items 1, 3, 5); `R` = 19, `T` = 4 (item 7). The `ir_oa_hh` / `ir_oa_ch` relax checks R17 suggested stay a named follow-on for the pre-panel replan.
- **superseded (R29, 2026-12-11), never built or run.** TJ, relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`: **"A: Pd only (Rec)"**. v0.7.0 ships the Pd panel only; the Pt/Ir panel moves to v0.8.0, starting from mission §2.4 R29's Pt/Ir line (`MEASURE_R28.md`, `DIAGNOSIS2.md`).

## Dependencies

- OPR.0.7.0.13 (13-ni-panel): the Ni stall line, and the serial order of shipped-table writes.
