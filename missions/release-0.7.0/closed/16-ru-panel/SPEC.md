---
id: OPR.0.7.0.16
slice: 16-ru-panel
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "After the Rh stall check continues, run the Ru panel for TJ's insertion gate item (ru_ins_ch3, the CH3 1,2-insertion at charge +1, singlet, with the held-out's donor set; four substituents built from the ru_22_form fixtures by slice 30's construction, the second gate's H run reused) through run_metal.py with no held-out and no UMA run, merge the Ru computed priors and core into the shipped tables with slice 12's tools, and end at stall point 2 for ru."
depends_on: [OPR.0.7.0.15, OPR.0.7.0.20, OPR.0.7.0.33]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/conserved_cores.json, research/cores/v0.7.0/STALL.md, research/cores/v0.7.0/tools/build_ru_alkyl.py, tests/unit/test_ru_ins_fixtures.py, "research/cores/v0.7.0/runs/ru_*/**", "tests/data/metal/ru_ins_ch3/Me/**", "tests/data/metal/ru_ins_ch3/OMe/**", "tests/data/metal/ru_ins_ch3/F/**", "tests/data/metal/ru_ins_ch3/CF3/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-11"
---

# MiniPRD: The Ru panel (the CH3 insertion family)

## Intent

Build the Ru family panel, the last, with slice 12's tools, for the Ru gate item TJ ruled: `ru_ins_ch3`, the 1,2-migratory insertion of the η² olefin into Ru–CH₃, charge +1, singlet (mission §2.4 R21, R22, R24).
1. Build `ru_ins_ch3`'s four other substituents from slice 08's `ru_22_form` substituent fixtures, by the construction slice 30 used for H.
2. Run them through `run_metal.py` (the second gate's `ru_ins_ch3` H run is reused). Ru runs **no held-out GFN2**: its held-outs are eta's two Martínez 2022 [2+2] TSs, and AC2[Ru] is report-only in v0.7.0 (R23).
3. Derive and merge the Ru `computed` priors, and build the Ru core.
4. Record `PANEL.md`, and end at **stall point 2** for `ru`, the last panel before the release slice.

**The Ru runs this slice makes, plainly** (TJ allowed no other Ru run until the UMA check was seen; slices 31 and 32 have now passed): **four GFN2 runs**, `ru_ins_ch3` with substituents Me, OMe, F and CF3, one host job, one attempt each, at charge +1 and multiplicity 1. No held-out run, no UMA run, no other Ru type or variant. With the second gate's one Ru run (slice 33), that is five Ru GFN2 runs in v0.7.0. At the release, §5.16 step 4 reruns the Ru core's recorded route once, as it does every core.

Mission `release-0.7.0` §5.10 (Ru rows), §5.11, §5.12, §5.13, §5.14; findings F21, F23, F26, F27; ADR-0060, ADR-0064, ADR-0066. Replan R1, batch 3; recompiled by **R24** (R14 part 3) for the insertion family.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every tool and rule this slice runs is written and tested by slices 08–12, 30 and 33. This slice adds four substituents of one type, runs, and records.
- **One Ru type, by resolve (R24).** The panel is `ru_ins_ch3` only. `ru_22_form` and `ru_22_rev` leave it: no Ru [2+2] item passed a relax check, and the gate's Ru item is the insertion (R22). No second insertion-family type has had a relax check, and TJ's word is needed for any new Ru reaction (R21, R22), so none is added here. The ceiling's Ru row becomes 1 type, 5 keys, 3 bond keys, 1 core (§5.12).
- **The model** is slice 30's: the `ru_22_form` donor set (the NHC with methyl N-substituents and the κ¹-S chelate, F21), C7 as CH₃ from TJ's added H⁺, charge +1, multiplicity 1 (TJ, "A: H+, +1 singlet (Rec)", relay row `qitem-20261210165230-08d51d9e`). Ru stays `Ru_sd_cn3` in the key reactant, so F21's donor-set rule is unchanged.
- **The substituents:** R on the olefin carbon that stays on Ru (C1 in the H member), the carbon that carries R in slice 08's `ru_22_form` fixtures (Ru bonds to CHR in that type). Checked by resolve at `39a78d8`: in `ru_22_form/Me/r_run.xyz` the methyl carbon (atom 2) is bonded to C1 (1.49 Å) and C0 keeps both of its H; in the H member H2 and H3 sit on C0 and H4, H5 on C1. Names `H, Me, OMe, F, CF3`, the directory names slice 08 wrote. After the insertion R sits on the α-carbon (Ru–CHR–CH₂–CH₃); C0 and its H3 keep their place, so the β-agostic contact E names is not moved by R's position.
- **The Ru keys, measured** (slice 30's `KEY_GOLDEN`, `build_ru_alkyl.py`): the bonds `C_sp2_cn3--forming:ring4--C_sp3_cn4@Ru`, `C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru`, `C_sp3_cn4--breaking:ring4--Ru_sd_cn3@Ru`; the angles `C_sp2_cn3--C_sp3_cn4--Ru_sd_cn3@Ru`, `C_sp2_cn3--Ru_sd_cn3--C_sp3_cn4@Ru`. That is 5 keys (3 bond keys) and 1 core at the ceiling. Every active atom keeps its descriptor for all five substituents, because R replaces an H on a carbon that is sp³ with four neighbours in the key product either way; item 2's test asserts it.
- **Below 10:** Ru yield is measured here, and how ring substitution on C1 changes the GFN2 product's agostic contact is unmeasured. The panel's PASS rule is §5.8's, as every family's: E's declared run diff is the gate item's rule (slice 33), not a panel rule.

## Mini-requirements

1. **Precondition.**
   - `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2 --require-pass` exits 0 (slice 33's `GATE2.md`, every item `item=PASS`).
   - `research/cores/v0.7.0/STALL.md`'s `family=rh` line reads `verdict=continue`.

   If either fails, stop before any run and hand back.
2. **Fixtures, by `research/cores/v0.7.0/tools/build_ru_alkyl.py`** (slice 30's builder; edited by name here).
   - **It gains `--sub <H|Me|OMe|F|CF3>`,** for the CH3 item only, reading `tests/data/metal/ru_22_form/<sub>/`, and `--out`. With no `--sub` it behaves exactly as today (three items from `ru_22_form/H`), so slice 30's records and slice 33's `test_placement_regenerates` hold unedited.
   - **Atom mapping.** The `ru_22_form/<sub>` atom order differs from H's (the substituent's atoms come early). The builder maps each `ru_22_form/<sub>` atom onto `ru_22_form/H` by the covalent graph of `r_run` (RDKit substructure match of the H member's graph with the replaced H as a wildcard). It asserts that R is bonded to the image of C1 and that the named atoms (C0, C1, H2, H3, Ru6, C7, H8, H9, N29, H40) map one to one. A failed assertion stops: hand back, never move R.
   - **Construction.** Slice 30's CH3 construction, unchanged, applied to the mapped atoms: the added H⁺ on C7, the reactant dihedral (0, 6, 7, 8) at 180°, the product chain extended anti.
   - **Output order.** The H member's 49 atoms in its order, with the H that R replaces taking R's attachment atom, then R's other atoms appended. So atoms 0–3, 6, 7, 29 and 40 keep their indices in every member (R replaces H4 or H5, both on C1). Charge 1, multiplicity 1 and the reasons are written to each `fixture.json`.
   - **Written:** `tests/data/metal/ru_ins_ch3/<sub>/` for Me, OMe, F and CF3. `ru_ins_ch3/H/` is slice 33's and is not rewritten.
   - **Tests: `tests/unit/test_ru_ins_fixtures.py`** (new; `no_network`, `guard_home`, `tmp_path`):
     - regeneration of the four substituents, byte-identical;
     - each key diff equals §1's golden exactly, and each constructed run diff equals slice 30's `RUN_GOLDEN` with the `@Ru` token;
     - C0, C1, Ru6 and C7 keep the H member's descriptors in all five;
     - charge 1, multiplicity 1;
     - the builder with no `--sub` still writes slice 30's three committed fixtures byte-identically.
3. **Runs.** One host job (the command as slice 12 item 3, `--job ts-v070-panel-ru_ins_ch3`): `run_metal.py --rxn ru_ins_ch3 --sub Me --sub OMe --sub F --sub CF3 --root research/cores/v0.7.0/runs`. H is the second gate's run, reused.
   - One attempt per run; `exit: 75` means submit again. Logs go to `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
   - **No `--heldout ru` run exists, and none is submitted** (mission §5.13).
4. **Held-out check.** `uv run --frozen python -I research/cores/v0.7.0/tools/check_heldout.py` prints both Ru lines (`TS_trans`, `TS_cis`) `ok`. They compare the Martínez [2+2] held-outs with slice 08's `ru_22_form` fixtures, unchanged. That is an input check for AC2[Ru], which is report-only (R23); it does not test the insertion panel. A Ru line that is not `ok` is a stall (item 9), never a change to a held-out or a fixture.
   - **The Ru files are local-only (R10, slice 20).** They are read from the held-out root (`ETA_TSOPT_HELDOUT_DIR`, default `~/.hacf/ts-hacf/heldout`) through `ru_heldout.py`. `HELDOUT Ru <case> FAIL:absent` or `FAIL:sha256` is a Ru line that is not `ok`: a stall, never a skip, and never fixed by copying a file into the repository.
5. **Priors.** The slice 12 item 5 commands with `--runs 'research/cores/v0.7.0/runs/ru_*/*/run.json'` and `--out "$T/ru.json"`; then `check_priors.py` (mission §5.16 step 1's command) exits 0. Every Ru `computed` record carries charge 1 and multiplicity 1 from its runs.
6. **Cores.** `make_core_template.py --run research/cores/v0.7.0/runs/ru_ins_ch3/H` if that run verified (it did, or slice 33 would not have opened the panels), then `build_core_table.py --family ru`, then `uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` exits 0. The template id is slice 12 item 6's Ru row, `ru2_nhc_s_ch3_ins_v1`.
7. **Records.**
   - `panel_report.py --rxn ru_ins_ch3`, then `panel_report.py --stall --family ru`. The latter regenerates `STALL.md` with all five lines.
   - **For `ru`:** `R` = 0 and `T` = 0, so the line stops iff `S < 40`, `C < 15` or `core == 0`. Ru has no own held-out run, so the line carries `heldout=n/a`; item 4's two Ru lines are its input check.
   - `tests/unit/test_v070_runs.py::test_panel_records_regenerate` and `tests/unit/test_computed_priors.py::test_shipped_computed_entries` pass over the Ru additions unchanged. If either needs an edit, stop and hand back: the slice-12 tests are family-agnostic.
8. **Committed, by explicit path:** the four new fixtures; each Ru run's files (as slice 10 item 4); `template.json` and `PANEL.md`; `STALL.md`; the two shipped tables; `build_ru_alkyl.py` and `tests/unit/test_ru_ins_fixtures.py`. Never a Ru held-out geometry file (R10).
9. **Hand-back (stall point 2).** Quote the `STALL2 family=ru …` line, the `PANEL.md` totals, the `MERGE` line, the `CORE` line and the two Ru `HELDOUT` lines.
   - On `stop`, or on a Ru `HELDOUT` line that is not `ok`, the lead files TJ's question with them. Nothing is tuned, re-run or relabelled.
   - On `continue`, the lead dispatches slice 17.

## 3. Implementation Plan (Task List)

- [ ] Check the precondition. Read slice 12's tools and the `PANEL.md` and `STALL.md` formats, `build_ru_alkyl.py`, and slice 08's `ru_22_form` substituent fixtures.
- [ ] Extend `build_ru_alkyl.py` with `--sub` and write `tests/unit/test_ru_ins_fixtures.py`; write the four fixtures. Submit the one type job.
- [ ] Derive and merge the priors, make the template, build and check the cores, and write the reports.
- [ ] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** start without item 1's precondition.
- **DO NOT** run any Ru calculation beyond item 3's four GFN2 runs: no held-out run, no UMA run, no `ru_22_form` or `ru_22_rev` run, no other alkyl, charge, spin or conformer.
- **DO NOT** change, re-optimise or ship either Ru held-out TS. **DO NOT** commit a Ru held-out geometry file, or copy one into the repository (R10).
- **DO NOT** change `ru_22_form`'s fixtures, `ru_ins_ch3/H`, or the Ru donor set.
- **DO NOT** retry, resume, delete or re-run a run, or change any fixture, setting or rule after a verdict.
- **DO NOT** pass `--max-grad-calls`. **DO NOT** run GFN2 outside the host queue.
- **DO NOT** type a value or coordinate by hand. **DO NOT** take keys from a run geometry.
- **DO NOT** touch another family's templates, gaps, keys or runs.
- **DO NOT** edit `src/` code, `tools/`, or slices 08–12's and 33's tools and tests. `build_ru_alkyl.py` is extended by item 2 only.
- **DO NOT** set `approved=True`.
- **DO NOT** lower, soften or relabel a count, or work around a stall.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] The item-1 precondition is quoted in `PROOF.md`. One host-job exit is recorded.
- [ ] `tests/unit/test_ru_ins_fixtures.py` PASSED; `tests/unit/test_gate_fixtures.py` and the slice 30 tests PASSED unedited.
- [ ] `tests/unit/test_v070_runs.py` and `tests/unit/test_computed_priors.py` PASSED, unedited.
- [ ] `check_priors.py` exits 0 with a `PRIOR key=<k> scheme=<s> check=pass` line per Ru computed entry, `computed` being among the `+`-joined schemes `<s>` (slice 11's format, R17). `check_cores.py check` exits 0 with a `CORE … ok` line for the Ru core (or the Ru gap line, if the H run's core does not derive).
- [ ] `check_heldout.py` prints both Ru lines `ok` (the files present under the held-out root, R10).
- [ ] `tests/unit/test_heldout.py::test_ru_heldout_not_tracked` PASSED: `git ls-files -- tests/data/heldout/ru` lists only `SOURCES.md`.
- [ ] `uv run --frozen python -m eta_tsopt library validate --categories` exits 0 with zero findings.
- [ ] `panel_report.py --stall --family ru` prints the `STALL2 family=ru` line. Its exit is reported as the stall verdict, not as a slice failure.
- [ ] `git diff --exit-code <start> -- 'src/**/*.py' tools/ tests/data/heldout/ tests/data/metal/ru_22_form tests/data/metal/ru_ins_ch3/H research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/gate_report.py research/cores/v0.7.0/tools/make_core_template.py research/cores/v0.7.0/tools/build_core_table.py research/cores/v0.7.0/tools/panel_report.py research/cores/v0.7.0/tools/build_ru_heldout.py research/cores/v0.7.0/tools/check_heldout.py` exits 0.
- [ ] The slice oracle exits 0.

## Source material

- Mission §2.4 R21–R24, §5.10 (Ru rows, the Ru held-out), §5.12 (the ceiling table, stall point 2, E), §5.13 (Ru runs no held-out GFN2), §5.14 (AC2[Ru] report-only), §6.
- Slice 08 (the `ru_22_form` fixtures and donor set, the held-out import, `check_heldout.py`), slice 20 (the local held-out root; R10), slice 30 (`build_ru_alkyl.py`, the goldens), slice 33 (the gate's Ru run) and slice 12's tools and formats.
- Lore: ADR-0060, ADR-0064, ADR-0066.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 3)
- R10 (2026-12-08): the Ru held-out files are local-only (slice 20). Clauses changed: `depends_on` gains OPR.0.7.0.20; item 4 gains the local-root and `FAIL:absent`/`FAIL:sha256` sub-bullet; item 8 gains "Never a Ru held-out geometry file"; Negative Space's Ru held-out line gains the no-commit clause; the proof contract's `check_heldout.py` line names the root and gains `test_ru_heldout_not_tracked`; Source material names slice 20; Dependencies gains OPR.0.7.0.20.
- R22 (2026-12-10): the Ru gate item is `ru_ins_ch3` by TJ's ruling ("I agree with your recommendation of E + UMA", advisor relay row `qitem-20261210225339-d693f363`). Item 1 gained a recompile precondition.
- R24 (2026-12-11, R14 part 3): recompiled for the insertion family. The intent, §1, items 1–9, the Negative Space, the proof contract and the touches now build one type, `ru_ins_ch3`, from the `ru_22_form` substituent fixtures by slice 30's construction (`build_ru_alkyl.py --sub`), run four GFN2 members under the run root, and derive one core; `ru_22_form`/`ru_22_rev` leave the panel; R22's recompile precondition is met and removed; AC2[Ru] stays report-only (R23), and item 4 is its input check.
- **superseded (R29, 2026-12-11), never built or run.** TJ, relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`: **"A: Pd only (Rec)"**. v0.7.0 ships the Pd panel only; the Ru panel moves to v0.8.0, starting from mission §2.4 R29's Ru line (`MEASURE_R28.md`, `DIAGNOSIS2.md`).

## Dependencies

- OPR.0.7.0.15 (15-rh-panel): the `rh` stall line, and the serial order of shipped-table writes.
- OPR.0.7.0.20 (20-ru-heldout-local): the Ru held-out files under the local held-out root, read through `ru_heldout.py` (R10).
- OPR.0.7.0.33 (33-phase-g-gate-2): the Ru gate run reused as H, and the gate's precondition (R24).
