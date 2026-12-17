---
id: OPR.0.7.0.13
slice: 13-ni-panel
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "After the Pd stall check continues, run the Ni panel (ni_oa_arcl, ni_oa_arbr, ni_re_mear; the gate's H run reused) and the Ni held-out through run_metal.py with the singlet/triplet check on every run, merge the Ni computed priors and cores into the shipped tables with slice 12's tools, and end at stall point 2 for Ni."
depends_on: [OPR.0.7.0.12]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/make_metal_fixtures.py, "research/cores/v0.7.0/ni_*/**", "research/cores/v0.7.0/heldout/ni/**", research/cores/v0.7.0/STALL.md, "tests/data/metal/ni_*/**", src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, tests/unit/test_metal_fixtures.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-11"
---

# MiniPRD: The Ni panel and its held-out run

## Intent

Build the Ni family panel with slice 12's tools:
1. Generate `ni_oa_arbr` and `ni_re_mear`.
2. Run every Ni panel member (`ni_oa_arcl`'s gate H run is reused) and the Ni held-out (2-chloropyridine) through `run_metal.py`. Every Ni run carries the singlet/triplet spin check (slice 09, ruling b).
3. Derive and merge the Ni `computed` priors, and build the Ni cores.
4. Record `PANEL.md` per type, and end at **stall point 2** for Ni.

Mission `release-0.7.0` §5.10 (Ni rows), §5.11, §5.12, §5.13, §5.14; findings F16, F23, F26, F27; ADR-0060, ADR-0064, ADR-0066. Replan R1, batch 2.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every tool and rule this slice runs is written and tested by slices 09–12. This slice adds two fixture types, runs, and records.
- **The Ni keys, measured** (prototype P2). The golden lists for item 2:
  - `ni_oa_arcl`: `C_sp2_cn3--breaking:ring3--Cl_term_cn1@Ni`, `C_sp2_cn3--forming:ring3--Ni_sd_cn2@Ni`, `Cl_term_cn1--forming:ring3--Ni_sd_cn2@Ni`.
  - `ni_oa_arbr`: `Br_term_cn1--breaking:ring3--C_sp2_cn3@Ni`, `Br_term_cn1--forming:ring3--Ni_sd_cn2@Ni`, `C_sp2_cn3--forming:ring3--Ni_sd_cn2@Ni`.
  - `ni_re_mear`: `C_sp2_cn3--breaking:ring3--Ni_sd_cn4@Ni`, `C_sp2_cn3--forming:ring3--C_sp3_cn4@Ni`, `C_sp3_cn4--breaking:ring3--Ni_sd_cn4@Ni`.

  That is 8 distinct keys and 3 cores at the ceiling.
- **Spin rule.** It is fixed: closed-shell singlet runs only, and a run whose spin check finds the triplet lower at the relaxed R, the relaxed P or the TS is `FAIL:spin_state`. That is never a triplet route, and the open-shell Ni radical RE is out of scope (mission §3.2).
- **Below 10:** Ni yield and the held-out verdict are measured here.

## Mini-requirements

1. **Precondition.**
   - `gate_report.py --require-pass` exits 0.
   - `research/cores/v0.7.0/STALL.md`'s `family=pd` line reads `verdict=continue`.

   If either fails, stop before any run and hand back.
2. **Fixtures.** `make_metal_fixtures.py` gains `ni_oa_arbr` (Ni(PH₃)₂ + ArBr → cis-Ni(Ar)(Br)(PH₃)₂; η² atoms C_ipso, C_ortho) and `ni_re_mear` (cis-Ni(Me)(Ar)(PH₃)₂ → Ar–Me + Ni(PH₃)₂, concerted; `r_run` = `r_key`).
   - **Both:** charge 0, multiplicity 1 (`run_metal.py` adds `spin_points: [1, 3]` to every Ni `run.json`, slice 09); substituents `H, Me, OMe, F, CF3` para on Ar.
   - **Tests.** `tests/unit/test_metal_fixtures.py`'s five fixture tests are extended to both types, with the key goldens as listed in §1.
3. **Runs.** One host job per type, in this order (the command as slice 12 item 3):
   - `ni_oa_arcl` with `--sub Me --sub OMe --sub F --sub CF3` (H is the gate run);
   - `ni_oa_arbr` and `ni_re_mear` with all five;
   - then `--job ts-v070-heldout-ni … run_metal.py --heldout ni`.

   One attempt per run; `exit: 75` means submit again.
4. **Held-out check.** `check_heldout.py` prints the Ni line `ok`. The held-out's verdict is recorded as it is.
5. **Priors.** The slice 12 item 5 commands with `--runs 'research/cores/v0.7.0/ni_*/*/run.json'` and `--out "$T/ni.json"`; then `check_priors.py` exits 0.
6. **Cores.** `make_core_template.py` per verified Ni H run, then `build_core_table.py --family ni`, then `check_cores.py check` exits 0. The template ids are slice 12 item 6's Ni rows.
7. **Records.**
   - `panel_report.py --rxn <rxn>` for the three Ni types, then `panel_report.py --stall --family ni`. The latter regenerates `STALL.md` with the `pd` and `ni` lines.
   - `tests/unit/test_v070_runs.py::test_panel_records_regenerate` and `tests/unit/test_computed_priors.py::test_shipped_computed_entries` pass over the Ni additions unchanged. If either needs an edit, stop and hand back: the slice-12 tests are meant to be family-agnostic.
8. **Committed, by explicit path:** the new fixtures; each Ni run's files (as slice 10 item 4, with `spin.json`); each `template.json` and `PANEL.md`; `STALL.md`; the two shipped tables; the generator and `test_metal_fixtures.py`.
9. **Hand-back (stall point 2).** Quote the `STALL2 family=ni …` line, the three `PANEL.md` totals, every Ni `SPIN` line that is `lower=3`, the `MERGE` line and the `CORE` lines.
   - On `stop`, the lead files TJ's question with them.
   - On `continue`, the lead dispatches slice 14.

## 3. Implementation Plan (Task List)

- [ ] Check the precondition. Read slice 12's tools and `PANEL.md` and `STALL.md` format, and slice 09's spin handling.
- [ ] Extend the generator and its tests. Submit the three type jobs and the held-out job, one at a time.
- [ ] Derive and merge the priors, make the templates, build and check the cores, and write the reports.
- [ ] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** start without item 1's precondition.
- **DO NOT** run Ni at any multiplicity other than 1, apart from the stated spin single points. **DO NOT** add a triplet or open-shell route.
- **DO NOT** retry, resume, delete or re-run a run, or change any fixture, setting or rule after a verdict.
- **DO NOT** pass `--max-grad-calls`.
- **DO NOT** run GFN2 outside the host queue.
- **DO NOT** put a held-out run in the panel glob, a shipped table or `comparisons`.
- **DO NOT** touch another family's templates, gaps, keys or runs.
- **DO NOT** edit `src/` code, `tools/`, or slices 09–12's tools and tests.
- **DO NOT** set `approved=True`.
- **DO NOT** lower, soften or relabel a count, or work around a stall.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] The item-1 precondition is quoted in `PROOF.md`. Four host-job exits are recorded.
- [ ] `tests/unit/test_metal_fixtures.py` PASSED for `ni_oa_arbr` and `ni_re_mear`.
- [ ] `tests/unit/test_v070_runs.py` and `tests/unit/test_computed_priors.py` PASSED, unedited.
- [ ] `check_priors.py` exits 0 with a `PRIOR key=<k> scheme=<s> check=pass` line per Ni computed entry, `computed` being among the `+`-joined schemes `<s>` (slice 11's format, R17). `check_cores.py check` exits 0 with a `CORE … ok` line per Ni core.
- [ ] `check_heldout.py` prints the Ni line `ok`.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories` exits 0 with zero findings.
- [ ] `panel_report.py --stall --family ni` prints the `STALL2 family=ni` line. Its exit is reported as the stall verdict.
- [ ] `git diff --exit-code <start> -- 'src/**/*.py' tools/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/make_core_template.py research/cores/v0.7.0/tools/build_core_table.py research/cores/v0.7.0/tools/panel_report.py` exits 0.
- [ ] The slice oracle exits 0.

## Source material

- Mission §3.2 (open-shell excluded), §5.10 (Ni rows), §5.12 (Ni spin rule, stall point 2), §5.13, §5.14 (the Ni held-out), §6.
- Slice 12's tools and formats.
- Prototype P2 (prototype figures).
- Lore: ADR-0060, ADR-0064, ADR-0066.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 2)
- **superseded (R29, 2026-12-11), never built or run.** TJ, relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`: **"A: Pd only (Rec)"**. v0.7.0 ships the Pd panel only; the Ni panel moves to v0.8.0, starting from mission §2.4 R29's Ni line (`MEASURE_R28.md`, `DIAGNOSIS2.md`).

## Dependencies

- OPR.0.7.0.12 (12-pd-panel): the panel tooling, the Pd stall line, and the serial order of shipped-table writes.
