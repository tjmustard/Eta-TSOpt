---
id: OPR.0.7.0.17
slice: 17-release-acs
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add AC1 (validate_library on the shipped tables: zero findings and the organic count gated, the metal counts reported but not gated in v0.7.0 per TJ, R30) and AC2 (level-1 priors within 0.12 Angstrom of every active bond of the held-out TS, reported but not gated in v0.7.0 for Pd, whose held-out run failed with N-Pd bound before any TS per TJ's B (R44), and for Ru's two cases, with no Ni, Pt/Ir or Rh case, those families not being in v0.7.0 per TJ's Pd-only waiver) in test_library_validation.py, a deterministic release record RELEASE.md generated from the shipped tables and run records, and the v0.7.0 CHANGELOG lines (Pd-only metal coverage, both gate records and diagnoses, the families moved to v0.8.0, the Ru and Pd held-out accuracy not gated and why, the AC1 metal counts stated and not gated, and the R32 library changes as Added and Changed lines), with the panel re-run summary and the per-method preview copied into the record (R35), with no GFN2; a failing gated AC is stall point 3 and goes to TJ untuned."
depends_on: [OPR.0.7.0.46, OPR.0.7.0.47, OPR.0.7.0.20]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [tests/unit/test_library_validation.py, research/cores/v0.7.0/tools/release_report.py, research/cores/v0.7.0/RELEASE.md, CHANGELOG.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Release ACs: AC1, AC2 and the release record

## Intent

Write the two hard acceptance tests and the release record, with no GFN2:
1. **AC1** asserts `validate_library()` on the shipped tables: zero findings and the organic count at the handoff's hard count (TJ Q1-A). **R30:** its three metal targets are reported, not gated, in v0.7.0 and move to v0.8.0 (TJ, **"A: report-only (Rec)"**, relay row `qitem-20261211171601-fef3e1c3`, answering `qitem-20261211171354-b173c15cb3d21aba`).
2. **AC2** asserts, per family, that the level-1 priors predict every active bond of a held-out TS within 0.12 Å (TJ Q3-C). **R29:** v0.7.0 is Pd only (TJ, "A: Pd only (Rec)"), so AC2 gates Pd; Ru's two cases stay reported, not gated (R23; TJ, "A: report-only (Rec)", relay row `qitem-20261211003101-7636a880`); Ni, Pt/Ir and Rh have no case in v0.7.0. **R44:** AC2[Pd] is report-only too (TJ, **"TS: B"**, advisor row `qitem-20261216071816-d5d5e3bb`, answering `qitem-20261216070218-76bdbfcb`). The Pd held-out run FAILed in its reactant relax with N–Pd bound, a real GFN2 minimum by slice 49's declared rule, so it has no TS to measure. No AC2 case is gated in v0.7.0.
3. **The release record**, `research/cores/v0.7.0/RELEASE.md`, is generated from the shipped tables and the committed records, slice 46's panel re-run and slice 47's preview included (R35). The lead quotes it on the release page.
4. **The CHANGELOG lines (R23, R29, R30):** `CHANGELOG.md` states v0.7.0's metal coverage (Pd only), both gate records with their diagnoses, the families moved to v0.8.0, that the Ru held-out accuracy is not gated, and why, that the Pd held-out FAILed and AC2[Pd] is not gated, and why (R44), and AC1's measured metal counts, not gated. **R35:** it also lists the library changes of R32's slices that a caller can see (item 5b).

A failing gated AC is **stall point 3**: it goes to TJ with its lines, and nothing is tuned. AC2[Ru] is reported, not gated (R23), so its result is never a stall. **R44:** neither is AC2[Pd]'s; only an AC2 input failure is.

Mission `release-0.7.0` §5.3, §5.12 (stall point 3), §5.14, §5.16; findings F5, F7, F12, F26, F27; ADR-0060. Replan R1, batch 3; R29 (with R24 batch 2's slice-17 items folded in); R35 (after slices 46 and 47).

## 1. The Confidence Mandate

**Score: 9/10.**
- **The assertions are fixed** in mission §5.14, and the evidence lines in §5.16. The counting rules (F26) live in slice 01's `validate_library`; this slice asserts them, it does not recount.
- **The held-out data is committed** before this slice:
  - Pd's held-out key end points under `tests/data/heldout/pd/` (slice 08) and its run under `research/cores/v0.7.0/heldout/pd/` (slice 46, which supersedes slice 12; R35). **R44:** that run is a recorded FAIL (`band:relax_graph_changed`) with no `route/` and no TS. The Ni, Pt/Ir and Rh held-outs are never run in v0.7.0 (R29);
  - Ru's `TS_trans` and `TS_cis` with their key end points: **local-only (R10, slice 20)**, under the held-out root's `ru/` (`ETA_TSOPT_HELDOUT_DIR`, default `~/.hacf/ts-hacf/heldout`), read through `research/cores/v0.7.0/tools/ru_heldout.py`, which checks each file's sha256 against `tests/data/heldout/ru/SOURCES.md` (slice 08's import, moved by slice 20).
- **Atom order.** The key end points and the held-out TS share one atom order: `run_metal.py` runs on the fixture's own atom order (slice 08 item 1), and `build_ru_heldout.py` moves atoms without reordering (slice 08 item 5). The test asserts equal element sequences before it measures anything.
- **The version bump is not here.** The lead makes it in the release commit, as at v0.6.0 (`623f1e6`). Neither AC test reads `__version__`, and the computed-entry test pins `COMPUTED_BY` (slice 12), so the bump moves no AC.
- **Below 10:** whether AC1 and AC2 pass is measured here.

## Mini-requirements

1. **Precondition (R24 batch 2, R29).**
   - `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2` exits 0 and its `GATE pd` line ends `item=PASS` (slice 12 item 1's two commands, kept by slice 46 item 1; TJ's Pd waiver).
   - **(R35)** Slices 46 and 47 read `audited`: `research/cores/v0.7.0/runs2/SUMMARY.md` and `research/cores/v0.7.0/PREVIEW.md` are committed.
   - `research/cores/v0.7.0/STALL.md` (written by slice 46) holds exactly one `STALL2` line, `family=pd`, with `core` ≥ 1. **(R44)** It reads `heldout=FAIL`, as slice 46 recorded it; a held-out FAIL is no longer a stop in v0.7.0 (TJ, "TS: B"), so `heldout=PASS` is not required.
   - Its `verdict` is `continue` (R30: the count inequalities are reported there, not a stop; R44: so is the held-out FAIL; slice 46 item 6).

   If any fails, stop and hand back.
2. **`tests/unit/test_library_validation.py`**, with `no_network` and `guard_home`. It writes nothing and reads only the shipped package tables, `tests/data/heldout/`, `research/cores/v0.7.0/heldout/` and the Ru files under the held-out root through `ru_heldout.py`. `guard_home` points `HOME` at `tmp_path`, so the module resolves the root once, at import (`ru_heldout.heldout_root()`, as `test_heldout.py` does after slice 20), and passes it explicitly.
3. **`test_ac1_validate_shipped`** (US-002):
   - `report = validate_library()` (the shipped package tables);
   - **(R30) The metal targets are reported, not gated, in v0.7.0** (TJ, **"A: report-only (Rec)"**, relay row `qitem-20261211171601-fef3e1c3`, answering `qitem-20261211171354-b173c15cb3d21aba`). With Pd only, `organometallic >= 40`, `cores >= 15` and `families >= 5` cannot hold (Pd's ceiling is 11 keys and 5 cores; one family); they move to v0.8.0 with Ni, Pt/Ir, Rh and Ru.
   - asserts `report.findings == []`, `counts["organic"] >= 150` and `report.targets_met["organic"]`. These bind as written.
   - does **not** assert `organometallic`, `cores` or `families`, or their `targets_met`; their values are only printed. It still fails if `validate_library()` raises or a count key is missing (the inputs bind, as for AC2[Ru]).
   - **before the asserts**, prints `AC1 organic=<n> organometallic=<m> organometallic_bonds=<b> cores=<c> families=<f> metal_gated=false`, so the line is in the log whether it passes or fails.
   - The targets are read from `HANDOFF_TARGETS` (slice 01), never restated as other numbers.
4. **`test_ac2_heldout_accuracy`** (US-005), parametrised with ids `Pd` and `Ru` (R29):

   | id | held-out case(s) | key end points | TS that gives `d_H` |
   |---|---|---|---|
   | `Pd` | 2-chloropyridine | `tests/data/heldout/pd/{r_key,p_key}.xyz` | none (R44): `research/cores/v0.7.0/heldout/pd/verdict.json` reads `FAIL`, `band:relax_graph_changed`, and the run has no `route/` |
   | `Ru` | `TS_trans`, `TS_cis` | the two key pairs under the held-out root, `ru/TS_trans/{r_key,p_key}.xyz` and `ru/TS_cis/…` (R10) | `ru/TS_trans.xyz`, `ru/TS_cis.xyz` under the held-out root (R10) |

   The builder reads the exact committed paths from slices 08, 46 and 20 and names them in the test's case table.
   - **Ni, Pt/Ir and Rh are dropped from v0.7.0's AC2, not report-only (R29).** Why: their held-outs are own GFN2 runs made only in their panels, which moved to v0.8.0, and no Ni, Pt or Rh prior ships, so a case would have no TS to measure and no input whose check could bind. A report-only case would print nothing measured. Ru differs: its held-out files exist (local-only, R10) and their sha256 check still binds. The three ids return with their panels in v0.8.0.
   - **Inputs are checked first.** Every file in the row exists. For an own held-out, its `verdict.json` reads `PASS` (R44: Pd's case is checked as its own bullet below says). The TS's element sequence equals `r_key`'s. A missing file or a non-PASS verdict fails the test; it never skips. **For `Ru` (R10):** each of the six files goes through `ru_heldout.status()`; `ABSENT` fails the test with `AC2 family=Ru heldout=<case> FAIL:absent` printed first, and `FAIL:sha256` fails it with `AC2 family=Ru heldout=<case> FAIL:sha256`. Absence is never a skip and never a pass (the slice 20 helper's skip is for slice 20's own unit tests only).
   - **Prediction.** `inspect_reaction_priors(r_key, p_key)` at its default `max_level=1`, on the shipped tables.
   - **Active bonds.** Every `PriorRow` of kind bond (the diff's forming and breaking bonds). Angles and dihedrals are not part of AC2.
   - **Per bond.** `hit` iff the row's `level == 1`. `d_H` is the distance between the bond's two atoms in the TS, by index, in Å. `err = |median_val − d_H|`. The bond passes iff it hit and `err < AC2_ACCURACY_MAX_ANG`, a module constant `= 0.12` (the handoff's number, mission §5.1).
   - **Evidence.** Printed before the asserts: per bond `AC2 family=<f> heldout=<id> bond=<key> hit=<1|miss> pred=<v|-> ref=<d_H> err=<e|-> pass=<b>`, then one `AC2 family=<f> bonds=<k> misses=<m> max_abs_err=<e> pass=<b>` line per family. A miss prints as `miss`, never as an error value (red team Part B).
   - **Pass.** The family passes iff every active bond of every case passes. A level-2 or level-3 hit is never counted (F7). For `Pd` the test asserts it.
   - **`Ru` is report-only in v0.7.0 (R23; TJ, "A: report-only (Rec)").** The case runs both held-outs through every step above and prints every line; its summary line is `AC2 family=Ru bonds=<k> misses=<m> max_abs_err=<e> pass=<b> gated=false`, with `pass` the measured value. It asserts its inputs only: `FAIL:absent` and `FAIL:sha256` still fail it (R10). It does **not** assert the accuracy, so a Ru miss or error ≥ 0.12 Å leaves the test passing. It is a plain test: no `xfail`, `skip` or caught assertion. **Why:** no Ru [2+2] key ships in v0.7.0 (the Ru gate item is the CH3 insertion, mission R22), so the Martínez 2022 [2+2] held-outs cannot reach a level-1 hit; they are kept, local-only, for when one ships.
   - **(R44) `Pd` is report-only in v0.7.0 (TJ, "TS: B").** Its held-out run stopped in the reactant relax with N–Pd bound (slice 49, `VERDICT REAL MINIMUM`), so there is no TS and no `d_H`.
     - **Inputs bind:** `r_key.xyz` and `p_key.xyz` exist and share one element sequence; `research/cores/v0.7.0/heldout/pd/verdict.json` exists and reads exactly `"verdict": "FAIL"` and `"reason": "band:relax_graph_changed"`. Anything else fails the test: a changed record is a new fact for a replan, not a pass.
     - **Prediction and lines:** `inspect_reaction_priors(r_key, p_key)` at level 1, as above. Per bond: `AC2 family=Pd heldout=2-chloropyridine bond=<key> hit=<1|miss> pred=<v|-> ref=n/a err=n/a pass=n/a`. Summary: `AC2 family=Pd bonds=<k> misses=<m> max_abs_err=n/a pass=n/a gated=false heldout=FAIL:band:relax_graph_changed`.
     - It asserts its inputs only, never the prediction. It is a plain test: no `xfail`, `skip` or caught assertion. **Why:** TJ's B; the held-out's start bonds N to Pd in GFN2 from the built start and from two turned starts (`research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md`), so v0.7.0 has no Pd held-out TS. The 0.12 Å bar stands for v0.8.0.
5. **`research/cores/v0.7.0/tools/release_report.py`** writes `research/cores/v0.7.0/RELEASE.md`. It is byte-deterministic, uses repo-relative paths only and holds no home path. It is generated from the shipped tables, `GATE.md`, `GATE2.md`, `STALL.md`, `runs2/SUMMARY.md`, `PREVIEW.md` and the run records, and lists:
   - every shipped metal core: `template_id`, `reaction_class` (which names the model ligands, R11), theory, xtb version, and `eta_tsopt_version`;
   - every shipped `computed` prior: key, n, median, IQR, theory (GFN2-xTB);
   - every `comparisons` record: key, scheme, theory, median, n;
   - every gap of both tables, with its reason;
   - both `GATE totals` lines (`GATE.md`, attempt 1, 0/5; `GATE2.md`, attempt 2, `passed=1/5`; R24 batch 2) and the `STALL2 family=pd` line, copied;
   - **(R35)** from slice 46's `runs2/SUMMARY.md`, copied: the `PANEL2` line, the `HELDOUT pd` line and the in-sample sentence that follows it (R32 F12); from slice 47's `PREVIEW.md`, copied: every `METHOD` line;
   - four stated lines: the open-shell Ni radical alkyl–aryl RE is out of scope (mission §3.2); AC2's limit (mission §5.14 "Stated"); every shipped value is `approved=false` (TJ Q2); and (R23) `AC2[Ru] is reported, not gated, in v0.7.0: no Ru [2+2] key ships, so the two Martinez 2022 [2+2] held-outs cannot reach a level-1 hit; they are kept, local-only, for when one ships.`; and (R44) `AC2[Pd] is reported, not gated, in v0.7.0: the Pd held-out (2-chloropyridine) failed in its reactant relax, where GFN2 binds the pyridine N to Pd (research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md), so there is no held-out TS and the Pd priors and cores have no out-of-sample test in this release.`; and (R29) the first three lines of item 5a, verbatim; and (R30) item 5a's fifth line as rendered, with the `AC1` line copied below it.

   **`test_release_record_regenerates`** (in `test_library_validation.py`) regenerates it into `tmp_path` and asserts it is byte-identical to the committed file.

   **5a. The CHANGELOG lines (R23, R29).** Under `CHANGELOG.md`'s `## [Unreleased]`, in a `Not promised:` list (the form 0.6.0 uses; create the list if it is absent, and change nothing else in the file), add exactly these five lines, in this order (and, R40, the sixth below; R44, the seventh):

   `- Metal coverage is Pd only. TJ waived the five-family gate for Pd alone: Pd passed the second Phase G and ships its GFN2 panel; Ni, Pt/Ir, Rh and Ru ship no metal prior or core in this release.`

   `- The two Phase G records ship as measured: attempt 1 passed 0 of 5 (research/cores/v0.7.0/GATE.md, diagnosed in DIAGNOSIS.md) and attempt 2 passed 1 of 5, Pd (GATE2.md, diagnosed in DIAGNOSIS2.md, with the follow-up measurements in measure-r28/MEASURE_R28.md).`

   `- Ni, Pt/Ir, Rh and Ru move to v0.8.0, starting from those measurements. AC2 does not test Ni, Pt/Ir or Rh in this release: their held-outs are run only with their panels.`

   `- AC2 does not gate Ru in this release. No Ru [2+2] key ships in v0.7.0, so the Ru held-outs (two Martínez 2022 [2+2] transition states, kept local-only) cannot reach a level-1 prediction. Their accuracy is reported, not gated, and they are kept for when a Ru [2+2] key ships.`

   `- AC1's metal targets are reported, not gated, in this release: v0.7.0 ships {organometallic} organometallic/halide keys and {cores} metal cores across {families} family (Pd), against the handoff's 40, 15 and five families. Those targets move to v0.8.0 with Ni, Pt/Ir, Rh and Ru. The organic target (150) and zero findings are gated.`

   **(R40, R41)** A sixth line follows the fifth. It states what slice 44's outcome does to the `pd_re_arn` model (TJ, "A: Pyrrolyl, cap 500 (Rec)"; on a fail, his B: NH₂ and the guard kept). The builder pastes the variant whose model is the `pd_re_arn` row of `make_core_template.py`'s `TYPES`, and changes nothing else in it:

   - pyrrolyl, `cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2`:

     `- The Pd C-N reductive elimination type (pd_re_arn) models an N-aryl pyrrole forming, cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2, not primary-amine coupling (ArNH2): with an NH2 donor the GFN2 relax bonds the amido N to a cis PH3 (research/cores/v0.7.0/arn-fix/ARN_FIX.md).`

   - NH₂ kept (slice 44's B), the row unchanged, `pd2_pph3x2_arnh2_re_v1`:

     `- The Pd C-N reductive elimination type (pd_re_arn) keeps its NH2 donor: with it the GFN2 relax bonds the amido N to a cis PH3 at 4 of 5 reactants (H, Me, OMe, CF3), and those runs stop before the band with relax_graph_changed (research/cores/v0.7.0/arn-fix/ARN_FIX.md).`

   **(R44)** A seventh line follows the sixth:

   `- AC2 does not gate Pd in this release. The Pd held-out (2-chloropyridine oxidative addition) failed in its reactant relax: in GFN2 the pyridine N binds Pd, from the built start and from two starts turned away from it (research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md). With no held-out transition state, the Pd priors and cores have no out-of-sample test in this release; the AC2 prediction lines are reported. No AC2 case is gated in v0.7.0.`

   The acetamidate variant is gone: R41 closed that donor. Which variant applies is read from the `TYPES` row; slice 44's close is checked through slice 46, which this slice depends on and which waits on 44.

   **(R30)** The fifth line is a template: `release_report.py` holds it as a stated constant and renders `{organometallic}`, `{cores}` and `{families}` from `validate_library().counts` on the shipped tables (write `family` as `families` when the count is not 1, and the `(Pd)` list from the shipped cores' families). The builder pastes the rendered line; nothing else in it changes.

   The lead turns `[Unreleased]` into `[0.7.0]` in the release commit and keeps the lines; the release notes quote them. `test_release_record_regenerates` also asserts that `CHANGELOG.md` holds each line exactly once, the fifth as rendered from the current counts (R30), the sixth as the variant `TYPES` names (R40), and the seventh (R44); and that the fourth line does not end `AC2 gates Pd.` (R44 removed that sentence).

   **5b. The library changes (R35).** R32's slices change what a library or eta caller sees: two defaults change (the scan's first step and the relaxation cap), Tier 3's start changes, and the rest are new options that are off by default. Under `## [Unreleased]`, before the `Not promised:` list, add exactly these lines under `### Added` and `### Changed` (create each heading if absent, and change nothing else):

   `### Added`

   `- route --traj and a TrajectoryRecorder constructor keyword on the optimizers, scanners, prober, CI-NEB and router: every search path is saved as multi-frame XYZ. Off by default; a result is the same with it on or off.`

   `- diagnostics["checks"]: one record per checked stage, naming the first failed test, the full frequency spectrum, each soft mode's overlap with the active bonds and each roll-down's outcome. diagnostics["irc"] is unchanged.`

   `- route --only-stage and --max-grad-equiv (only_stage, max_grad_equiv): run one stage alone, under a hard search-only budget in gradient-equivalents; a refused stage ends with reason budget_exhausted.`

   `### Changed`

   `- The scan's default first step is the smaller of today's default and 5.8 / m_w for bond-only directions (ADR-0072): heavier pairs such as C-Br and C-I start smaller, and every pair lighter than Pd-Cl keeps today's step.`

   `- Tier 3 starts from the best one-negative-mode step an earlier stage reached, recorded in diagnostics["tier3_start"], instead of the input geometry; with no such step it starts from the input geometry as before.`

   `- The constrained relaxation in the scanners and Subspace2NProber may take 500 steps by default, not 200 (MAX_RELAX_STEPS; ADR-0074): Pd relaxations that stopped on the old cap now converge, and a relaxation that still fails costs up to 501 gradients. An explicit max_relax_steps is unchanged.`

   `test_release_record_regenerates` asserts each of these lines exactly once. **Why here:** slice 17 is the only slice that writes `CHANGELOG.md`, and an eta caller must be told that the scan's default and Tier 3's start changed (CLAUDE.md rule 2).

6. **The light checks,** each run once and quoted in `PROOF.md`:
   - `check_priors.py` (mission §5.16 step 1's command);
   - `check_cores.py check`;
   - `check_heldout.py`;
   - `uv run --frozen python -m eta_tsopt library validate --categories --list-approved`, whose output includes `APPROVED none`.
7. **Stall point 3.** If AC1's gated part (findings, organic) fails, or `[Pd]`, `[Ru]` or AC1's metal report fails on its inputs (R44: no AC2 case is gated in v0.7.0):
   - nothing is tuned, marked `xfail` or `skip`, or relabelled;
   - the test file and `RELEASE.md` are still committed as written, and the commit message names the failing ids (as `623f1e6` named its known failure);
   - the hand-back carries every `AC1`/`AC2` line and the pytest summary, and the lead files TJ's question with them.
8. **Committed, by explicit path (unchanged by R35):** `tests/unit/test_library_validation.py`, `research/cores/v0.7.0/tools/release_report.py`, `research/cores/v0.7.0/RELEASE.md` and `CHANGELOG.md`.
9. **Hand-back.** Quote the `AC1` line, the two `AC2 family=…` summary lines (both with `gated=false`, R23, R44), item 5a's seven CHANGELOG lines (R40, R41: the sixth by slice 44's outcome; R44: the seventh) and item 5b's six, the `VALIDATE counts` and `VALIDATE targets` lines, `APPROVED none`, and the item-6 exits.
   - On a pass, the lead runs the release gate (mission §5.16) at the release commit.
   - On stall point 3, the lead files TJ's question.

## 3. Implementation Plan (Task List)

- [x] Check the precondition. Read slice 01's `validate_library`, `inspect_reaction_priors` and `HANDOFF_TARGETS`, slice 08's held-out layout, and the committed held-out runs.
- [x] Write `test_library_validation.py`'s AC tests and their case table.
- [x] Write `release_report.py`, generate `RELEASE.md`, and add its regeneration test.
- [x] Add item 5a's seven CHANGELOG lines (the fifth rendered from the counts, the sixth the variant `TYPES` names, R40; the seventh, R44; the fourth without `AC2 gates Pd.`) and item 5b's lines.
- [x] Run the item-6 checks, the new tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** run GFN2, and **DO NOT** submit a host job.
- **DO NOT** lower, soften or relabel a count or the 0.12 Å bar, or drop a family, to pass AC1 or AC2. (Ni, Pt/Ir and Rh leaving v0.7.0 is TJ's R29 decision, not a drop to pass; AC1's metal targets reported, not gated, is his R30 decision, not a relabel. `HANDOFF_TARGETS` keeps 40, 15 and 5.) **DO NOT** mark an AC test `xfail` or `skip`, or catch its failure.
- **DO NOT** count a level-2 or level-3 hit, a `comparisons` row or a gap.
- **DO NOT** change a held-out, a fixture, a run record or a shipped table. **DO NOT** commit a Ru held-out geometry file, or copy one into the repository (R10).
- **DO NOT** pin an AC test to `__version__`, and **DO NOT** bump the version (the lead's release commit).
- **DO NOT** edit `src/` code, `tools/`, or any earlier slice's tools and tests.
- **DO NOT** set `approved=True`.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] The item-1 precondition is quoted in `PROOF.md`.
- [ ] `tests/unit/test_library_validation.py::test_ac1_validate_shipped` and `::test_ac2_heldout_accuracy[Pd]` and `[Ru]` ran, and their verdicts are quoted with the `AC1`/`AC2` lines. A FAIL is stall point 3, reported as such, not as a slice failure.
- [ ] `tests/unit/test_library_validation.py::test_release_record_regenerates` PASSED.
- [ ] (R23, R30, R44) The `AC2 family=Ru … gated=false` and `AC2 family=Pd … gated=false heldout=FAIL:band:relax_graph_changed` summary lines and the `AC1 … metal_gated=false` line are quoted whatever they read; each of item 5a's seven lines (R40: the sixth, the variant `TYPES` names; R44: the seventh) and item 5b's six is in `CHANGELOG.md` exactly once (`grep -cF`); `git diff <start> -- CHANGELOG.md` adds only those lines (and the `Not promised:`, `### Added` and `### Changed` headings, if absent).
- [ ] The item-6 checks exit 0, and `APPROVED none` is printed.
- [ ] `git diff --exit-code <start> -- src/ tools/ tests/data/ research/cores/v0.7.0/heldout/ research/cores/v0.7.0/GATE.md research/cores/v0.7.0/GATE2.md research/cores/v0.7.0/STALL.md research/cores/v0.7.0/runs2/ research/cores/v0.7.0/PREVIEW.md research/cores/v0.7.0/tools/ru_heldout.py` exits 0.
- [ ] `tests/unit/test_heldout.py::test_ru_heldout_not_tracked` PASSED, and with `ETA_TSOPT_HELDOUT_DIR` set to an empty tmp dir `::test_ac2_heldout_accuracy[Ru]` FAILS with the two `AC2 family=Ru heldout=<case> FAIL:absent` lines (quoted; R10).
- [ ] The slice oracle exits 0. On stall point 3 it exits 1, and the only failed ids are the AC ids, which is recorded.
- [ ] (R44) `research/cores/v0.7.0/heldout/pd/verdict.json` quoted (`FAIL`, `band:relax_graph_changed`), and slice 49's `VERDICT REAL MINIMUM adopted=none` line quoted from `HELDOUT_DIAG.md`.

## Source material

- Mission §3.2, §5.1, §5.3, §5.12 (stall point 3), §5.14, §5.16 (the AC ids and evidence lines), §6, §8.
- Slices 01 (validate, inspect, the targets), 08 (the held-out layout), 10 (`GATE.md`), 33 (`GATE2.md`), 34 (`DIAGNOSIS2.md`), 35 (`MEASURE_R28.md`), 46 (`STALL.md`, the Pd held-out run, `runs2/SUMMARY.md`; it supersedes 12), 47 (`PREVIEW.md`) and 20 (the Ru local held-out root and `ru_heldout.py`; R10).
- Lore: ADR-0060.
- Mission §2.4 R23 (TJ, "A: report-only (Rec)", relay row `qitem-20261211003101-7636a880`, answering `qitem-20261210230305-a1e662e23687b2af`); `CHANGELOG.md` 0.6.0's `Not promised:` form.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 3)
- R10 (2026-12-08): the Ru held-out files are local-only (slice 20). Clauses changed: `depends_on` gains OPR.0.7.0.20; §1's Ru held-out bullet names the held-out root and `ru_heldout.py`; item 2 adds the Ru files' source and the import-time root (because of `guard_home`); item 4's table `Ru` row moves the key pairs and TSs to the root; item 4's "Inputs are checked first" gains the Ru `FAIL:absent`/`FAIL:sha256` rule (never a skip); Negative Space gains the no-commit clause; the proof contract's `git diff` line adds `ru_heldout.py`, and a new line requires `test_ru_heldout_not_tracked` and the absent-root FAIL of `[Ru]`; Source material names slice 20; Dependencies gains OPR.0.7.0.20.
- R23 (2026-12-11): AC2[Ru] is report-only in v0.7.0 (TJ, "A: report-only (Rec)"). Clauses changed: the intent; `hacf_touches` gains `CHANGELOG.md`; Intent items 2 and 4 and the stall line; item 4's Pass bullet and the new `Ru` report-only bullet (`gated=false`; inputs still checked); item 5's fourth stated line; new item 5a (the CHANGELOG line); items 7, 8 and 9; the task list; the proof contract's R23 line; Source material. Nothing else changes; the R10 absent-root FAIL of `[Ru]` stands.
- R29 (2026-12-11): v0.7.0 is Pd only (TJ, **"A: Pd only (Rec)"**, relay row `qitem-20261211170759-fc6e5d8d`, answering `qitem-20261211164211-3642def758824cac`). R24's batch 2 items for this slice are folded in: the `--attempt 2` precondition and the `GATE2.md` totals line; its Pt/Ir held-out row is moot. Clauses changed: the intent; Intent items 2 and 4; §1's held-out bullet; item 1 (Pd's `item=PASS`; one `STALL2` line; TJ's AC1 answer); item 3 (the open AC1 note; assertions unchanged); item 4 (ids `Pd`, `Ru`; Ni, Pt/Ir and Rh dropped, with the reason); item 5 (`GATE2.md`, both totals lines, the R29 stated lines); item 5a (four lines); items 7 and 9; the task list; Negative Space; the proof contract; Source material; Dependencies (16 → 12, by `hyper_scope.py slice close`). The Ru report-only rule (R23) and the R10 absent-root FAIL stand.
- R30 (2026-12-11): AC1's metal targets are reported, not gated, in v0.7.0 and move to v0.8.0 (TJ, **"A: report-only (Rec)"**, relay row `qitem-20261211171601-fef3e1c3`, answering `qitem-20261211171354-b173c15cb3d21aba`). Clauses changed: the intent; Intent items 1 and 4; item 1 (the `STALL2` verdict is `continue`); item 3 (organic and findings asserted; the metal counts printed, `metal_gated=false`); item 5 (the fifth line in `RELEASE.md`); item 5a (a fifth, rendered line); items 7 and 9; the task list; Negative Space; the proof contract's R23 line. `HANDOFF_TARGETS`, `src/` and slice 01's tests are unchanged.
- R35 (2026-12-14, R32 batch 2): slice 12 is closed (superseded by slice 46), and `depends_on` 12 → 46 by `hyper_scope.py slice close`, then gains 47 (R32's table). Clauses changed: the intent; Intent items 3 and 4; §1's held-out bullet (slice 46); item 1 (slices 46 and 47 audited; `STALL.md` from 46); item 4's path sources; item 5 (`SUMMARY.md`'s `PANEL2`, `HELDOUT` and in-sample lines; `PREVIEW.md`'s `METHOD` lines); new item 5b (the R32 library changes in `CHANGELOG.md`); items 8 and 9; the task list; the proof contract's CHANGELOG and `git diff` lines; Source material; Dependencies. AC1, AC2, stall point 3 and items 5a's five lines are unchanged.
- R36 (2026-12-14, R32 batch 3): slice 45 changes a default an eta caller sees (the relaxation cap, ADR-0074). Clauses changed: item 5b's lead sentence and its sixth line (`### Changed`, the cap); item 9 and the proof contract's CHANGELOG line (five → six). AC1, AC2, stall point 3 and item 5a's five lines are unchanged.
- R40 (2026-12-14): slice 44 replaces the `pd_re_arn` NH₂ donor with pyrrolyl or, if that fails, acetamidate (TJ, "A: Pyrrolyl, then acetamidate (Rec)", advisor row `qitem-20261214155153-8d41230c`), so the type's model changes. Clauses changed: item 5a (a sixth `Not promised:` line, by donor; the lead sentence; the regeneration test's line); item 9; the task list; the proof contract's CHANGELOG line. AC1, AC2, stall point 3, item 5a's first five lines and item 5b are unchanged. Slice 17's `hacf_touches` already holds `CHANGELOG.md`.
- R41 (2026-12-14): slice 44 re-runs pyrrolyl with the end relax at 500 steps (TJ, "A: Pyrrolyl, cap 500 (Rec)", advisor row `qitem-20261214190343-64d03a9a`); on a fail, NH₂ and the guard stay (B). Clauses changed: item 5a's sixth line (the acetamidate variant replaced by the NH₂-kept variant; the lead sentence; the stop sentence); item 9. Item 5b is unchanged: the cap is in `band_guess.py`, a research tool the wheel does not ship (`packages = ["src/eta_tsopt"]`), so no library or eta caller sees it.

- R44 (2026-12-16): AC2[Pd] is report-only in v0.7.0 (TJ, **"TS: B"**, advisor row `qitem-20261216071816-d5d5e3bb`, answering `qitem-20261216070218-76bdbfcb`), after slice 49's `VERDICT REAL MINIMUM`: the Pd held-out FAILed `band:relax_graph_changed` with no TS. Clauses changed: the intent; Intent items 2 and 4 and the stall line; §1's held-out bullet; item 1 (`heldout=PASS` no longer required; `core` ≥ 1 and `verdict=continue` stand); item 4 (the `Pd` row; the inputs bullet; the new `Pd` report-only bullet; the old "Pd summary line unchanged" sentence removed); item 5 (the R23 stated line loses "Pd is gated."; the R44 stated line); item 5a (the fourth line loses "AC2 gates Pd."; a seventh line; the regeneration test's line); items 7 and 9; the task list; the proof contract (the R23 line; a new R44 line). AC1, AC2[Ru], `depends_on` and `hacf_touches` are unchanged.

## Dependencies

- OPR.0.7.0.46 (46-r32-panel-rerun): the only shipped-table write, the Pd held-out run, `runs2/SUMMARY.md` and the one `STALL2` line (R35; it supersedes slice 12).
- OPR.0.7.0.47 (47-r32-method-preview): `PREVIEW.md`, copied into the release record (R35).
- OPR.0.7.0.20 (20-ru-heldout-local): the Ru held-out files under the local held-out root and `ru_heldout.py` (R10).
