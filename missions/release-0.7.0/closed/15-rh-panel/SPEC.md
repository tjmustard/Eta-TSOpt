---
id: OPR.0.7.0.15
slice: 15-rh-panel
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "After the Pt/Ir stall check continues, run the Rh panel (rh_52_cleave, rh_52_re, rh_cmd at charge +1; the gate's H run reused) and the Rh held-out through run_metal.py, merge the Rh computed priors and cores into the shipped tables with slice 12's tools, and end at stall point 2 for rh."
depends_on: [OPR.0.7.0.14]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, research/cores/v0.7.0/STALL.md, tests/unit/test_metal_fixtures.py, research/cores/v0.7.0/tools/make_metal_fixtures.py, "research/cores/v0.7.0/rh_*/**", "research/cores/v0.7.0/heldout/rh/**", "tests/data/metal/rh_*/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-11"
---

# MiniPRD: The Rh panel and its held-out run

## Intent

Build the Rh family panel with slice 12's tools:
1. Generate `rh_52_cleave` and `rh_cmd`.
2. Run every Rh panel member (`rh_52_re`'s gate H run is reused) and the Rh held-out (`rh_52_re` from VCP + 2-butyne) through `run_metal.py`.
3. Derive and merge the Rh `computed` priors, and build the Rh cores.
4. Record `PANEL.md` per type, and end at **stall point 2** for `rh`.

Mission `release-0.7.0` §5.10 (Rh rows), §5.11, §5.12, §5.13, §5.14; findings F16, F23, F26, F27; ADR-0060, ADR-0064, ADR-0066. Replan R1, batch 3.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every tool and rule this slice runs is written and tested by slices 09–12. This slice adds two fixture types, runs, and records.
- **The models** are fixed in mission §5.10. `rh_52_cleave` is charge 0, multiplicity 1. `rh_cmd` is the cationic Rh(III) κ¹-acetate model, **charge +1**, multiplicity 1; `run_metal.py` copies both from `fixture.json` (F16), and nothing defaults them.
- **The Rh keys, measured** (prototype P2). The golden lists for item 2:
  - `rh_52_cleave`: the bonds `C_sp2_cn3--forming:ring5--Rh_sd_cn2@Rh`, `C_sp3_cn4--breaking:ring3--C_sp3_cn4@Rh`, `C_sp3_cn4--forming:ring5--Rh_sd_cn2@Rh`; the angles `C_sp2_cn3--Rh_sd_cn2--C_sp3_cn4@Rh`, `C_sp3_cn4--C_sp3_cn4--Rh_sd_cn2@Rh`; the dihedral `C_sp2_cn3--C_sp2_cn3--Rh_sd_cn2--C_sp3_cn4@Rh`.
  - `rh_52_re`: `C_sp2_cn3--breaking:ring3--Rh_sd_cn4@Rh`, `C_sp2_cn3--forming:ring3--C_sp3_cn4@Rh`, `C_sp3_cn4--breaking:ring3--Rh_sd_cn4@Rh`.
  - `rh_cmd` (κ¹-OAc, P2's counted variant): the bonds `C_sp2_cn3--breaking:ring6--H_s_cn1@Rh`, `C_sp2_cn3--forming:ring6--Rh_sd_cn6@Rh`, `H_s_cn1--forming:ring6--O_term_cn1@Rh`; the angles `C_sp2_cn3--H_s_cn1--O_term_cn1@Rh`, `H_s_cn1--C_sp2_cn3--Rh_sd_cn6@Rh`.

  That is 14 distinct keys (9 bond keys) and 3 cores at the ceiling. P2's κ²-acetate alternative was measured and not counted; it is not built.
- **Below 10:** Rh yield and the held-out verdict are measured here.

## Mini-requirements

1. **Precondition.**
   - `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --require-pass` exits 0.
   - `research/cores/v0.7.0/STALL.md`'s `family=ptir` line reads `verdict=continue`.

   If either fails, stop before any run and hand back.
2. **Fixtures.** `make_metal_fixtures.py` gains two types, with substituents `H, Me, OMe, F, CF3` para on the named aryl:

   | rxn | Model (R → P) | η² atoms (run R) | q / m | Aryl carrying the substituent |
   |---|---|---|---|---|
   | `rh_52_cleave` | RhCl(CO) + vinylcyclopropane Ar–CH=CH–cC₃H₅ → rhodacyclohexene | the vinyl C=C | 0 / 1 | the aryl at the vinyl terminus |
   | `rh_cmd` | [CpRh(κ¹-OAc)]⁺ + ArH → [CpRh(Ar)(HOAc)]⁺ | the C and H of the activated C–H | +1 / 1 | the arene, para to the activated C–H |

   - `r_key` and `p_key` are separated (`SEPARATION_ANG`) where the side has two fragments; `r_run` is the reactant side complexed through the two η² atoms at radius sums, as slice 08 item 1; `p_run` = `p_key`.
   - **Tests.** `tests/unit/test_metal_fixtures.py`'s five fixture tests are extended to both types, with the key goldens as listed in §1. The run-diff golden is the generator's measured `r_run`→`p_run` bond set, which must carry the token. The charge/multiplicity test asserts `rh_cmd`'s +1.
3. **Runs.** One host job per type, in this order (the command as slice 12 item 3, `--job ts-v070-panel-<rxn>`):
   - `rh_52_re` with `--sub Me --sub OMe --sub F --sub CF3` (H is the gate run);
   - `rh_52_cleave` and `rh_cmd` with all five;
   - then `--job ts-v070-heldout-rh … run_metal.py --heldout rh`.

   One attempt per run; `exit: 75` means submit again. Logs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
4. **Held-out check.** `uv run --frozen python -I research/cores/v0.7.0/tools/check_heldout.py` prints the `rh` line `ok`. The held-out run's `verdict.json` is recorded as it is; a held-out FAIL is a stall (item 9), never a re-run.
5. **Priors.** The slice 12 item 5 commands with `--runs 'research/cores/v0.7.0/rh_*/*/run.json'` and `--out "$T/rh.json"`; then `check_priors.py` (mission §5.16 step 1's command) exits 0. The held-out directory is never in the glob.
6. **Cores.** `make_core_template.py` per verified Rh H run, then `build_core_table.py --family rh`, then `uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` exits 0. The template ids are slice 12 item 6's Rh rows (`rh1_clco_vcp_cleave_v1`, `rh3_clco_52_re_v1`, `rh3_cp_oac_cmd_v1`). The v0.6.0 gap `rh1_phosphine_5plus2_cycloaddition_v1` stays a gap, unchanged.
7. **Records.**
   - `panel_report.py --rxn <rxn>` for the three Rh types, then `panel_report.py --stall --family rh`. The latter regenerates `STALL.md` with the `pd`, `ni`, `ptir` and `rh` lines. For `rh`, `R` = 6 and `T` = 2 (Ru still to run).
   - `tests/unit/test_v070_runs.py::test_panel_records_regenerate` and `tests/unit/test_computed_priors.py::test_shipped_computed_entries` pass over the Rh additions unchanged. If either needs an edit, stop and hand back: the slice-12 tests are family-agnostic.
8. **Committed, by explicit path:** the new fixtures; each Rh run's files (as slice 10 item 4); each `template.json` and `PANEL.md`; `STALL.md`; the two shipped tables; the generator and `test_metal_fixtures.py`.
9. **Hand-back (stall point 2).** Quote the `STALL2 family=rh …` line, the three `PANEL.md` totals, the `MERGE` line and the `CORE` lines.
   - On `stop`, the lead files TJ's question with them. Nothing is tuned, re-run or relabelled.
   - On `continue`, the lead dispatches slice 16.

## 3. Implementation Plan (Task List)

- [ ] Check the precondition. Read slice 12's tools and the `PANEL.md` and `STALL.md` formats, and the generator's existing `rh_52_re`.
- [ ] Extend the generator and its tests. Submit the three type jobs and the held-out job, one at a time.
- [ ] Derive and merge the priors, make the templates, build and check the cores, and write the reports.
- [ ] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** start without item 1's precondition.
- **DO NOT** run a type at a charge or multiplicity other than its `fixture.json`'s.
- **DO NOT** build the κ²-acetate `rh_cmd` variant or any second Rh model.
- **DO NOT** retry, resume, delete or re-run a run, or change any fixture, setting or rule after a verdict.
- **DO NOT** pass `--max-grad-calls`.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** put a held-out run in the panel glob, a shipped table or `comparisons`, and **DO NOT** change a held-out.
- **DO NOT** type a value or coordinate by hand. **DO NOT** take keys from a run geometry.
- **DO NOT** touch another family's templates, gaps, keys or runs.
- **DO NOT** edit `src/` code, `tools/`, or slices 09–12's tools and tests.
- **DO NOT** set `approved=True`.
- **DO NOT** lower, soften or relabel a count, or work around a stall.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] The item-1 precondition is quoted in `PROOF.md`. Four host-job exits are recorded (three types and the held-out).
- [ ] `tests/unit/test_metal_fixtures.py` PASSED for `rh_52_cleave` and `rh_cmd`.
- [ ] `tests/unit/test_v070_runs.py` and `tests/unit/test_computed_priors.py` PASSED, unedited.
- [ ] `check_priors.py` exits 0 with a `PRIOR key=<k> scheme=<s> check=pass` line per Rh computed entry, `computed` being among the `+`-joined schemes `<s>` (slice 11's format, R17). `check_cores.py check` exits 0 with a `CORE … ok` line per Rh core.
- [ ] `check_heldout.py` prints the `rh` line `ok`.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories` exits 0 with zero findings.
- [ ] `panel_report.py --stall --family rh` prints the `STALL2 family=rh` line. Its exit is reported as the stall verdict, not as a slice failure.
- [ ] `git diff --exit-code <start> -- 'src/**/*.py' tools/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/make_core_template.py research/cores/v0.7.0/tools/build_core_table.py research/cores/v0.7.0/tools/panel_report.py` exits 0.
- [ ] The slice oracle exits 0.

## Source material

- Mission §5.10 (Rh rows), §5.12 (the ceiling table, stall point 2), §5.13, §5.14 (the Rh held-out), §6.
- Slice 12's tools and formats.
- Prototype P2 (`$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/f23/f23_ceiling.out`, prototype figures).
- Lore: ADR-0060, ADR-0064, ADR-0066.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 3)
- **superseded (R29, 2026-12-11), never built or run.** TJ, relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`: **"A: Pd only (Rec)"**. v0.7.0 ships the Pd panel only; the Rh panel moves to v0.8.0, starting from mission §2.4 R29's Rh line (`MEASURE_R28.md`, `DIAGNOSIS2.md`).

## Dependencies

- OPR.0.7.0.14 (14-ptir-panel): the `ptir` stall line, and the serial order of shipped-table writes.
