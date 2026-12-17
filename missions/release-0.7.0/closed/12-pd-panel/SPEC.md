---
id: OPR.0.7.0.12
slice: 12-pd-panel
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Behind Pd's second Phase G PASS (TJ's waiver of all five for Pd, R29), run the Pd panel (five types, five substituents each, the gate's H run reused) and the Pd held-out through run_metal.py, merge the Pd computed priors (the three Pd lit values move to comparisons) and the Pd cores into the shipped tables, write the reusable core-template, core-table and panel-report tools, and end at stall point 2 for Pd, the only v0.7.0 panel."
depends_on: [OPR.0.7.0.10, OPR.0.7.0.11, OPR.0.7.0.31, OPR.0.7.0.32, OPR.0.7.0.33]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/make_core_template.py, research/cores/v0.7.0/tools/build_core_table.py, research/cores/v0.7.0/tools/panel_report.py, "research/cores/v0.7.0/runs/pd_*/**", "research/cores/v0.7.0/heldout/pd/**", research/cores/v0.7.0/STALL.md, "tests/data/metal/pd_*/**", src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, tests/unit/test_metal_fixtures.py, tests/unit/test_v070_runs.py, tests/unit/test_computed_priors.py, tests/unit/test_shipped_priors.py, tests/unit/test_core_schema.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-14"
---

# MiniPRD: The Pd panel, its held-out run, and the panel tooling

## Intent

Build the first family panel, Pd, and the three tools every panel reuses. The work, in order:
1. Generate the Pd family's four other reaction types.
2. Run every Pd panel member through `run_metal.py` under the run root `research/cores/v0.7.0/runs/` (one host job per type; the second gate's `pd_oa_arcl` H run, `research/cores/v0.7.0/runs/pd_oa_arcl/H`, is reused) and run the Pd held-out (2-chloropyridine).
3. Derive and merge the Pd `computed` priors into the shipped motif table. The three shipped Pd `lit` values move to `comparisons` (F28).
4. Derive one core per verified type into the shipped core table, filling the v0.6.0 `pd0_pph3x2_arcl_oa_v1` gap if that core verifies.
5. Record `PANEL.md` per type, and end at **stall point 2**.

**R29:** this is v0.7.0's only panel (TJ, "A: Pd only (Rec)"); Ni, Pt/Ir, Rh and Ru move to v0.8.0. The tools written here, and reused by v0.8.0's panels, are `make_core_template.py`, `build_core_table.py` and `panel_report.py`.

Mission `release-0.7.0` §5.10, §5.11, §5.12 (stall point 2), §5.13, §5.14; findings F11, F23, F26, F27, F28; ADR-0060, ADR-0066. Replan R1, batch 2; R29.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Settled in the mission.** The models, charges and multiplicities are fixed in mission §5.10. The run, PASS rule, deriver and merge come from slices 09 and 11. The stall inequality is §5.12's.
- **The Pd keys, measured** (prototype P2, `pd_*` key graphs through `diff_reactant_product` with `@Pd`). The golden lists for item 2:
  - `pd_oa_arcl`: `C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd`, `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`, `Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd`.
  - `pd_oa_arbr`: `Br_term_cn1--breaking:ring3--C_sp2_cn3@Pd`, `Br_term_cn1--forming:ring3--Pd_sd_cn2@Pd`, `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`.
  - `pd_oa_ari`: `C_sp2_cn3--breaking:ring3--I_term_cn1@Pd`, `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`, `I_term_cn1--forming:ring3--Pd_sd_cn2@Pd`.
  - `pd_re_arar`: `C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd`, `C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd`.
  - `pd_re_arn`: `C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd`, `C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd`, `N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd`.

  That is 11 distinct keys and 5 cores at the ceiling.
- **Core template rule, by resolve.** It is mechanical. Measured by resolve at `ae413b5` on `tests/data/pd_phcl/reactant.xyz` (separated): the active atoms Cl 0, C 1 and Pd 12 have the heavy neighbours C 2, C 6, P 13 and P 17. The rule therefore gives the 7-atom set {0, 1, 2, 6, 12, 13, 17}, which is the v0.6.0 Pd template's set (Pd, 2 P, C_ipso, Cl, 2 C_ortho; v0.6.0 `atom_map` `[12, 13, 17, 1, 0, 2, 6]`). The order is this rule's own, not v0.6.0's.
- **Audited tests that break** (both read at `ae413b5`), each edited here for the reason given:
  - `test_core_schema.py:233-246` pins the exact core-id set to the four v0.6.0 names;
  - `test_shipped_priors.py`'s `test_shipped_keys_match_fixtures` counts `lit` records in `entries` only (`lit_entries == 6`), and the three Pd `lit` records move to `comparisons`.
- **Below 10:** panel yield and the held-out verdict are measured here.

## Mini-requirements

1. **Precondition (R29).** TJ waives "all five gate passes" for the Pd panel only (relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`: **"A: Pd only (Rec)"**). The panel opens on Pd's own second-gate item:
   ```sh
   G="$(mktemp)"; uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2 > "$G"; echo "gate exit: $?"
   grep -cE '^GATE pd rxn=pd_oa_arcl verdict=PASS .* item=PASS$' "$G"
   ```
   `gate exit: 0` (all five recorded) and a count of `1`. If either differs, stop before any run and hand back. `--require-pass` is not used: it asks for all five, which TJ waived for Pd only. `GATE2.md` (slice 33, 1/5) stays as recorded; attempt 1 (`GATE.md`, 0/5) opens nothing.
   - **Not run here:** the panel runs after the weekly usage reset, **Sat 12-12 6pm PT (2026-12-13 02:00Z)**; the lead dispatches then.
2. **Fixtures.** `make_metal_fixtures.py` gains `pd_oa_arbr`, `pd_oa_ari`, `pd_re_arar` and `pd_re_arn`, with the models of mission §5.10 (charge 0, multiplicity 1, closed shell; substituents `H, Me, OMe, F, CF3` para on Ar). It writes their 20 fixtures.
   - **RE types:** the key reactant is one complex, so `r_run` = `r_key`.
   - **Tests** (`test_metal_fixtures.py`): the regeneration, golden key-diff, golden run-diff, descriptor-equality and charge/multiplicity tests are extended to these types, with the key goldens as listed in §1.
3. **Runs.** One host job per type, from the project root, in this order: `pd_oa_arcl`, `pd_oa_arbr`, `pd_oa_ari`, `pd_re_arar`, `pd_re_arn`.
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-panel-<rxn> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/run_metal.py --rxn <rxn> --sub <…>
   ```
   - **Run root (R24).** Every type command ends `--root research/cores/v0.7.0/runs`, so each run is `research/cores/v0.7.0/runs/<rxn>/<sub>`. The attempt-1 directories `research/cores/v0.7.0/<rxn>/H` are slice 10's record and are read by no tool of this slice.
   - **Subs.** `pd_oa_arcl` runs `--sub Me --sub OMe --sub F --sub CF3`, since H is the second gate's run, reused. Every other type runs all five.
   - **Held-out.** Then `--job ts-v070-heldout-pd … run_metal.py --heldout pd`, with no `--root`: held-outs keep the default root (`research/cores/v0.7.0/heldout/pd`), which attempt 1 never wrote.
   - **Rules.** One attempt per run; `exit: 75` means submit again. Logs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
4. **Held-out check.** `uv run --frozen python -I research/cores/v0.7.0/tools/check_heldout.py` prints the Pd line `ok`. The held-out run's `verdict.json` is recorded as it is; a held-out FAIL is a stall (item 9), never a re-run.
5. **Priors.**
   ```sh
   T="$(mktemp -d)"
   uv run --frozen python -I tools/derive_panel_priors.py --runs 'research/cores/v0.7.0/runs/pd_*/*/run.json' --out "$T/pd.json"
   uv run --frozen python -I tools/merge_priors.py --table src/eta_tsopt/library/data/motif_priors.json --computed "$T/pd.json" --out "$T/merged.json"
   cp "$T/merged.json" src/eta_tsopt/library/data/motif_priors.json
   ```
   - The held-out directory (`research/cores/v0.7.0/heldout/`) is never in the glob.
   - **Expected:** the three `pd_oa_arcl` keys are `MOVED … lit->comparisons` when their computed entries ship.
6. **Core tools,** written here and reused by v0.8.0's panels:
   - **`research/cores/v0.7.0/tools/make_core_template.py --run <run dir>`** writes `<run dir>/template.json` with exactly `check_cores.py`'s `_TEMPLATE_KEYS`:
     - **`template_id`, `reaction_class`:** `template_id` from the table below; `reaction_class` is `"<rxn> (model: <§5.10 model>, GFN2-xTB)"` (R11).
     - **`command`, `inputs`:** `run.json`'s `route_command` and its three inputs.
     - **`active_primitives`:** the `r_run`→`p_run` diff's forming and breaking bonds, weight 1.0, in diff order.
     - **Core atoms:** the active atoms, plus every heavy-atom neighbour of an active atom in the `r_key` graph.
     - **`atom_map` order:** metal atoms ascending, then their `r_key` heavy neighbours ascending, then the other active atoms ascending, then the remaining neighbours ascending.
     - **`core_symbols`:** in that order.
     - **`core_smarts`:** one `[#Z:i]` per core atom (map number = position + 1). The `r_key` bonds among core atoms are written as `~`. Fragments are joined by `.`.
   - **`research/cores/v0.7.0/tools/build_core_table.py --family <pd|ni|ptir|rh|ru>`:** for each type of the family, in table order:
     - an H run with verdict PASS → `tools/check_cores.py derive --template <run dir>/template.json --run <D>` (subprocess), and the entry is added or replaced. `D` is, as text, the `--out` value of `run.json`'s `route_command` (`research/cores/v0.7.0/runs/<rxn>/H/route`, where `ts.xyz` and `result.json` are): `derive` refuses a command whose out tokens name another directory, and one with no priors token (`FAIL:out_path`, `FAIL:priors_path`; slice 18, R5);
     - otherwise → the gap `{template_id, reason: "v0.7.0 GFN2 run: <RUN reason>"}`.

     It loads and dumps through `CoreTable`, byte-deterministic, and never touches another family's templates or gaps. `pd0_biarylphosphine_arbr_oa_v1` and `rh1_phosphine_5plus2_cycloaddition_v1` stay gaps, unchanged.
   - **`template_id` per type** (fixed now, for all five families):

     | rxn | `template_id` |
     |---|---|
     | `pd_oa_arcl` | `pd0_pph3x2_arcl_oa_v1` (fills the v0.6.0 gap) |
     | `pd_oa_arbr` | `pd0_pph3x2_arbr_oa_v1` |
     | `pd_oa_ari` | `pd0_pph3x2_ari_oa_v1` |
     | `pd_re_arar` | `pd2_pph3x2_arar_re_v1` |
     | `pd_re_arn` | `pd2_pph3x2_arnh2_re_v1` |
     | `ni_oa_arcl` | `ni0_pph3x2_arcl_oa_v1` |
     | `ni_oa_arbr` | `ni0_pph3x2_arbr_oa_v1` |
     | `ni_re_mear` | `ni2_pph3x2_mear_re_v1` |
     | `pt_oa_arh` | `pt0_dhpe_arh_oa_v1` (R24; replaces `pt_oa_sih`) |
     | `ir_oa_hh` | `ir1_clco_pph3x2_hh_oa_v1` |
     | `ir_oa_ch` | `ir1_cp_pph3_ch_oa_v1` |
     | `pt_xa_cl` | `pt2_me_pph3x2_cl_xa_v1` |
     | `pt_xa_br` | `pt2_me_pph3x2_br_xa_v1` |
     | `rh_52_cleave` | `rh1_clco_vcp_cleave_v1` |
     | `rh_52_re` | `rh3_clco_52_re_v1` |
     | `rh_cmd` | `rh3_cp_oac_cmd_v1` |
     | `ru_ins_ch3` | `ru2_nhc_s_ch3_ins_v1` (R24; replaces `ru_22_form` and `ru_22_rev`) |

   - **`research/cores/v0.7.0/tools/panel_report.py`:**
     - **`--rxn <rxn>`** writes `research/cores/v0.7.0/runs/<rxn>/PANEL.md` from the runs under `research/cores/v0.7.0/runs/<rxn>/`: one `RUN` line per substituent (from `verdict.json`), the type's wall and call totals (the gradient total is Σ `relax_grad` + `band_grad` + `route_grad`, `None` adding 0, as slice 10's `GATE totals`; R8), each derived key with n, median, IQR and theory, and the core's `CORE`/gap line.
     - **`--stall --family <f>`** writes `research/cores/v0.7.0/STALL.md`. It is regenerated from every family run so far, one line per family, in the order `pd, ni, ptir, rh, ru`; in v0.7.0 that is the one `pd` line (R29):

       `STALL2 family=<f> S=<s> R=<r> C=<c> T=<t> core=<n> heldout=<PASS|FAIL|n/a> verdict=<continue|stop> reason=<…>`
     - **Where the figures come from.** `S` is `validate_library().counts["organometallic"]` on the shipped tables, and `C` is its `cores` count. `R` and `T` sum, over the families after `<f>`, the measured ceiling of mission §5.12 (Pd 11/5, Ni 8/3, PtIr 21/5, Rh 14/3, Ru 5/1: keys/types; R24), held as a stated constant. **R29:** the families still to run in v0.7.0 are a second stated constant, `V070_FAMILIES = ("pd",)`, and `R`/`T` sum only over the families after `<f>` in it, so for `pd` they are 0. The ceiling table stays whole for v0.8.0's panels.
     - **Stop** iff `core == 0`, or `heldout == FAIL`, or (only when the counts gate) `S + R < 40` or `C + T < 15`. **R30:** in v0.7.0 the counts do not gate (TJ, **"A: report-only (Rec)"**, relay row `qitem-20261211171601-fef3e1c3`, answering `qitem-20261211171354-b173c15cb3d21aba`; AC1's metal targets move to v0.8.0), held as a third stated constant `V070_COUNTS_GATE = False`; v0.8.0's panels set it true.
     - **`reason`** names each inequality that holds, in the order `S+R<40`, `C+T<15`, `core=0`, `heldout=FAIL`, joined by `,`, or `none`. Under R30 the count terms are reported there and do not make `stop`.
     - **Exit.** 0 on `continue`, 1 on `stop`.
     - **Hygiene.** Deterministic, with no home path.
7. **Cores.** For each Pd type: `make_core_template.py --run research/cores/v0.7.0/runs/<rxn>/H` for each verified H run, then `build_core_table.py --family pd`, then `uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` (exit 0).
8. **Version pin and audited test edits** (F30):
   - **`tests/unit/test_computed_priors.py`** gains `COMPUTED_BY = "<the eta_tsopt_version the Pd runs recorded>"`, read from the records once, and `test_shipped_computed_entries`. For every shipped computed entry and computed comparison, that test checks:
     - `eta_tsopt_version == COMPUTED_BY`, `theory == "GFN2-xTB"` and `approved is False`;
     - `charge` and `multiplicity` equal its runs' `run.json`;
     - `n >= 3`;
     - the entry re-derives (as `check_priors`).

     It never compares with `__version__`.
   - **`tests/unit/test_shipped_priors.py::test_shipped_keys_match_fixtures`:** the `lit` loop runs over `(*table.entries, *table.comparisons)`, so the six `lit` records are still found and still keyed by their fixtures wherever F28 put them. Nothing else in that file changes; lines 81-82 are untouched.
   - **`tests/unit/test_core_schema.py::test_shipped_table_cores_and_gaps`:** the exact-set assertion becomes two assertions. Each of the four named ids is a template or a gap. Every other id is a `template_id` of item 6's table. The other assertions are unchanged.
   - **`tests/unit/test_v070_runs.py`** gains `test_panel_records_regenerate` (every committed `PANEL.md` and `STALL.md`) and `test_core_template_rule` (on `tests/data/pd_phcl/reactant.xyz` → `product.xyz`, the rule's core atom set is exactly {0, 1, 2, 6, 12, 13, 17} and its order is `[12, 13, 17, 0, 1, 2, 6]`).
9. **Committed, by explicit path:**
   - the new fixtures;
   - each run's files (as slice 10 item 4);
   - each `template.json` and `PANEL.md`, and `STALL.md`;
   - the two shipped tables;
   - the tools and tests.
10. **Hand-back (stall point 2).** Quote the `STALL2 family=pd …` line, the five `PANEL.md` totals, the `MERGE` line and the `CORE` lines.
    - **Expected under R30:** `verdict=continue` with `reason=S+R<40,C+T<15`. Pd's ceiling (11 keys, 5 cores) cannot reach AC1's 40 and 15 alone; TJ made those targets report-only in v0.7.0 (R30), so they are recorded, not a stop. Slice 17 follows.
    - On `stop` for `core == 0` or `heldout == FAIL`, the lead files TJ's question with these figures.
    - The next slice is 17, dispatched by the lead once TJ's AC1 answer is recorded (slice 17 item 1).

## 3. Implementation Plan (Task List)

- [ ] Check the precondition (item 1). Read slices 08–11's tools, `tools/check_cores.py` (`derive`, `_TEMPLATE_KEYS`), `library/cores.py` (`CoreTable`), and `research/cores/v0.6.0/build_table.py`, our own precedent for merging derives and gaps.
- [ ] Extend the generator and its tests. Write `make_core_template.py`, `build_core_table.py`, `panel_report.py` and their tests against synthetic and committed data, with no GFN2.
- [ ] Submit the five type jobs and the held-out job, one at a time.
- [ ] Derive and merge the priors, make the templates, build and check the core table, write the reports.
- [ ] Make the item-8 test edits. Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** start without item 1's precondition, and **DO NOT** run before the 2026-12-13 02:00Z reset (R29).
- **DO NOT** retry, resume, delete or re-run a run, or change any fixture, setting or rule after a verdict.
- **DO NOT** pass `--max-grad-calls`.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** put a held-out run in the panel glob, a shipped table or `comparisons`, and **DO NOT** change a held-out.
- **DO NOT** average a `lit` and a `computed` value. **DO NOT** count a comparison or a gap.
- **DO NOT** type a value or coordinate by hand. **DO NOT** take keys from a run geometry.
- **DO NOT** touch another family's templates, gaps or keys.
- **DO NOT** set `approved=True`. **DO NOT** edit `test_shipped_priors.py:81-82` or `test_shipped_cores.py:83`.
- **DO NOT** edit `src/` code (`*.py`). Only the two shipped data tables change under `src/`.
- **DO NOT** lower, soften or relabel a count, or work around a stall.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] Item 1's precondition (`gate exit: 0` and the `GATE pd … item=PASS` count `1`) is quoted in `PROOF.md`.
- [ ] Six host-job exits recorded (five types and the held-out).
- [ ] `tests/unit/test_metal_fixtures.py` PASSED for the four new types.
- [ ] `tests/unit/test_v070_runs.py::test_panel_records_regenerate` and `::test_core_template_rule` PASSED.
- [ ] `tests/unit/test_computed_priors.py::test_shipped_computed_entries` PASSED.
- [ ] `tests/unit/test_shipped_priors.py`, `tests/unit/test_shipped_cores.py` and `tests/unit/test_core_schema.py` PASSED.
- [ ] `check_priors.py` (mission §5.16 step 1's command) exits 0 with a `PRIOR key=<k> scheme=<s> check=pass` line per Pd computed entry, `computed` being among the `+`-joined schemes `<s>` (slice 11's format, R17).
- [ ] `check_cores.py check` exits 0 with a `CORE … ok` line per Pd core.
- [ ] `check_heldout.py` prints the Pd line `ok`.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories; echo $?` exits 0 with zero findings.
- [ ] `panel_report.py --stall --family pd` prints the `STALL2 family=pd` line. Its exit, 0 or 1, is reported as the stall verdict, not as a slice failure.
- [ ] `git diff --exit-code <start> -- 'src/**/*.py' tools/` exits 0.
- [ ] The slice oracle exits 0.

## Source material

- Mission §5.10 (Pd rows), §5.11, §5.12 (the ceiling table, stall point 2), §5.13, §5.14 (the Pd held-out), §5.16, §6.
- `research/cores/v0.6.0/build_table.py` (our own precedent) and `tests/data/pd_phcl/` (the rule's test geometry). `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` is untracked and is never committed or required.
- Prototype P2 (`$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/f23/f23_ceiling.out`, prototype figures).
- Lore: ADR-0060, ADR-0066.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 2)
- replanned (R5): item 6 names `derive`'s `--run` value, which slice 18's `out_path` rule fixes; nothing else changes.
- R22 (2026-12-10): `depends_on` gains OPR.0.7.0.31, and item 1 gains the slice 31 PASS precondition. The second Phase G waits for TJ's E + UMA check (mission §2.4 R22, §5.12). Nothing else changes.
- R23 (2026-12-11): `depends_on` gains OPR.0.7.0.32, and item 1's precondition also requires slice 32's `PASS` (TJ's "A: fail below −50 (Rec)" with its mode-character condition; mission §2.4 R23). Nothing else changes.
- R24 (2026-12-11, R14 part 3): `depends_on` gains OPR.0.7.0.33 (the second Phase G). Item 1 reads `gate_report.py --attempt 2 --require-pass`. Every panel run goes under the run root `research/cores/v0.7.0/runs/` (items 2, 3, 5, 6, 7; `hacf_touches`), because attempt 1's `research/cores/v0.7.0/<rxn>/H` directories exist and `run_metal.py` refuses them; held-outs keep the default root. Item 6: the `pt_oa_arh` and `ru_ins_ch3` template ids replace `pt_oa_sih`, `ru_22_form` and `ru_22_rev`, and the ceiling constant's Ru term is 5/1. Item 10: slice 13 waits for R24 batch 2. Nothing else changes.
- R29 (2026-12-11): TJ's **"A: Pd only (Rec)"** waives "all five" for this panel only. Clauses changed: the intent; Intent (the only panel; the tools' reuse); item 1 (Pd's own `item=PASS` from `GATE2.md`, not `--require-pass`; the run waits for the 2026-12-13 02:00Z reset); items 6 and 10 (`V070_FAMILIES`, so `R`/`T` are 0 for `pd`; the expected count stop; next slice 17); Negative Space; the proof contract's precondition line; Dependencies. Slices 13–16 are closed (superseded). Nothing else changes.
- R30 (2026-12-11): AC1's metal targets are report-only in v0.7.0 (TJ, **"A: report-only (Rec)"**, relay row `qitem-20261211171601-fef3e1c3`, answering `qitem-20261211171354-b173c15cb3d21aba`). Clauses changed: item 6's stop rule (`V070_COUNTS_GATE = False`: the count inequalities are named in `reason` and do not stop; `core == 0` and `heldout == FAIL` still stop) and item 10's expected verdict (`continue`). Nothing else changes.
- R35 (2026-12-14): closed, superseded by slice 46 (OPR.0.7.0.46), as R32 ruled (F7). The first panel's results were never committed. Its reusable tooling is slice 38's. Its run, priors, cores, held-out and stall work, the pins and R31's deviations are slice 46's, and slice 17 now depends on 46 and 47.

## Dependencies

- OPR.0.7.0.10 (10-phase-g-gate): the first attempt (0/5); its records stay, and nothing here reads them.
- OPR.0.7.0.33 (33-phase-g-gate-2): its Pd item is `item=PASS` (`GATE2.md`, 1/5; TJ's Pd waiver, R29), and its Pd H run is reused.
- OPR.0.7.0.11 (11-computed-scheme-comparisons): the `computed` scheme, `comparisons`, the deriver and the merge.
- OPR.0.7.0.31 (31-r22-ru-ch3-uma-check): its `PASS` opens the second Phase G, which this slice's gate precondition reads (R22).
- OPR.0.7.0.32 (32-r23-ru-ch3-mode-character): its `PASS` (TJ's soft-mode condition) is also required before the second Phase G (R23).
