---
id: OPR.0.7.0.33
slice: 33-phase-g-gate-2
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-11 against scaffold (hyper_scope slice create)"
created: "2026-12-11"
intent: "Run the second and last Phase G attempt TJ's waiver allows: place the Pt(dhpe)+benzene and Ru CH3 insertion fixtures under tests/data/metal by byte-checked copy from their audited builders, give gate_report.py an attempt-2 record whose items also require each new fixture's declared relaxed run diff (Ru: TJ's E ruling), name every band and route limit, then run pd_oa_arcl, ni_oa_arcl, pt_oa_arh, rh_52_re and ru_ins_ch3 (H, GFN2, one host job each, one attempt, no retry) under research/cores/v0.7.0/runs and record GATE2.md, so that five PASSes open the panels and any FAIL is stall point 1 for TJ."
depends_on: [OPR.0.7.0.23, OPR.0.7.0.29, OPR.0.7.0.30, OPR.0.7.0.31, OPR.0.7.0.32]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/place_gate_fixtures.py, research/cores/v0.7.0/tools/gate_report.py, tests/unit/test_gate_fixtures.py, tests/unit/test_v070_runs.py, "tests/data/metal/pt_oa_arh/**", "tests/data/metal/ru_ins_ch3/**", "research/cores/v0.7.0/runs/**", research/cores/v0.7.0/GATE2.md, research/cores/v0.7.0/GATE2_READING.md, research/cores/v0.7.0/GATE2_LIMITS.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The second Phase G, one recorded attempt (stall point 1)

## Intent

Run the second Phase G, **the one attempt TJ's waiver allows**: "Yes, OK a 2nd try" (row `qitem-20261209080524-2d33ea3784245cea`, mission §2.4 R13). Five named reactions, the H member of each family's gate type, one host job each, judged by slice 09's PASS rule plus each fixture's declared reaction, and recorded in `research/cores/v0.7.0/GATE2.md`.

What changed since attempt 1 (slice 10, 0/5), each by TJ:
- **The route** has the `guess` and `scan` stages (slice 23; TJ, "B: skip the tests and rebuild the whole route now.").
- **Pt/Ir:** `pt_oa_arh`, Pt(dhpe) + C₆H₆ through the η²-arene (TJ, "A: Pt(dhpe)+benzene (Rec)"; slice 29 relax check PASS).
- **Ru:** `ru_ins_ch3`, the CH3 1,2-insertion at charge +1, singlet, with expected product **E** (TJ, "I agree with your recommendation of E + UMA"; a ruling, not a pass). Slice 31 (UMA relax + frequencies) and slice 32 (soft-mode character) both PASS.
- **Pd, Ni, Rh:** unchanged, as the R13 wiring left them (`pd_oa_arcl`, `ni_oa_arcl`, `rh_52_re`, their slice 08 fixtures).

The verdicts decide what happens next:
- **All five PASS:** the panels (slice 12 first) may start.
- **Any FAIL:** stall point 1. The release stops and the builder hands back the five `GATE` lines for TJ. Nothing is tuned. A third attempt needs a new waiver.

Mission `release-0.7.0` §2.4 R24 (R14 part 3), §5.8, §5.10, §5.12, §5.13, §6; ADR-0064.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:** the five reactions and their fixtures (item 1), the PASS rule (slice 09 item 3, mission §5.8, unchanged), each new item's declared reaction (item 2), the Ni spin rule, one attempt each, every limit (item 3) and the record format (item 2).
- **Measured by resolve** (throwaway prototype at `39a78d8`, no calculator): `diff_reactant_product` on slice 30's GFN2 `relax/{r,p}_relaxed.xyz` (CH3) gives exactly {(0, 7) forming, (3, 6) forming, (6, 7) breaking}, which is E's run diff; on slice 29's Pt `relax/{r,p}_relaxed.xyz` it gives exactly {(0, 6) breaking, (1, 12) breaking, (6, 12) forming}. Both carry the metal token, so neither can stop on `no_context`. The gate's end-point relax is the relax those checks ran (slice 24's `measure_rc` reproduces `band_guess.py`'s), so both ends are expected to replay; the Ru product converged in 187 of 200 steps.
- **The proof is verdict-independent,** as slice 10's: it passes when the five runs happened and are recorded truthfully, whatever they gave.
- **Below 10:** the verdicts are unknown until the runs finish. That is the point of the gate.

## Mini-requirements

0. **Preconditions, checked before anything is written.** Stop and hand back if one fails.
   - `research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json` and `research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json` both read verdict `PASS`.
   - Slices 23, 29, 30, 31 and 32 are `hacf_status: audited`.
   - `research/cores/v0.7.0/runs/` does not exist. The attempt-1 directories (`research/cores/v0.7.0/<rxn>/H`, `GATE.md`) are slice 10's audited record and are never written.
   - Record `Start` (HEAD) in `PROOF.md`.

1. **Placement: `research/cores/v0.7.0/tools/place_gate_fixtures.py`** (new; deterministic; no calculator). It writes the two new gate fixtures under `tests/data/metal/`, never typing a coordinate:
   - **`pt_oa_arh/H/`:** runs `build_pt_arh.py --out <tmp>` and requires its four `.xyz` outputs to be byte-identical to `research/cores/v0.7.0/measure-r19/pt-arh/fixture/` and to that `fixture.json`'s `outputs` sha256s.
   - **`ru_ins_ch3/H/`:** runs `build_ru_alkyl.py --out <tmp>` and requires the same of `<tmp>/ru-ch3/fixture/` against `research/cores/v0.7.0/measure-r21/ru-ch3/fixture/`.
   - A mismatch exits 1 and writes nothing: stop and hand back.
   - **Written:** the four `.xyz` files, copied as bytes, and `fixture.json` = the builder's record, its `command` replaced by the placement command, plus:
     - `"placed_from"`: the measure fixture's directory (repo-relative);
     - `"expected_run_diff"`: the item's declared relaxed run diff (item 2's table), `{"forming": [[i, j], …], "breaking": [[i, j], …]}`, each pair ascending, each list sorted;
     - `"expected_basis"`: Pt `"R19 relax check PASS (slice 29); TJ A: Pt(dhpe)+benzene (Rec), advisor row qitem-20261209223858-7c25fc87"`; Ru `"E, a ruling not a pass: TJ 'I agree with your recommendation of E + UMA', relay row qitem-20261210225339-d693f363 (R22); slices 31 and 32 PASS"`.
   - `fixture.json` keeps the keys `run_metal.py` reads (`rxn`, `charge`, `multiplicity`, `multiplicity_reason`): Pt 0/1, Ru 1/1 from the builders.
   - **Not edited:** `build_pt_arh.py`, `build_ru_alkyl.py`, `make_metal_fixtures.py`, any slice 08 fixture, `tests/unit/test_metal_fixtures.py`.
   - **Tests: `tests/unit/test_gate_fixtures.py`** (new; `no_network`, `guard_home`, `tmp_path`):
     - `test_placement_regenerates`: the tool into `tmp_path` gives files byte-identical to the committed `tests/data/metal/{pt_oa_arh,ru_ins_ch3}/H/`;
     - `test_placed_state`: charge/multiplicity are Pt 0/1 and Ru 1/1, and `rxn` is the directory name;
     - `test_expected_diff_from_relaxed`: `diff_reactant_product` on the committed slice 29 and slice 30 `relax/{r,p}_relaxed.xyz` equals each `expected_run_diff` exactly, and every key carries `@Pt` / `@Ru`;
     - `test_placement_refuses_mismatch`: a changed byte in a copied measure fixture makes the tool exit 1 and write nothing.

2. **The record: `research/cores/v0.7.0/tools/gate_report.py` gains `--attempt {1,2}`** (default 1). Edited by name here (mission §5.0).
   - **Attempt 1 is byte-for-byte unchanged:** `gate_report.py` and `--require-pass` read the slice 10 runs and rewrite `GATE.md` exactly as today, and every existing test in `tests/unit/test_v070_runs.py` passes unedited.
   - **`--attempt 2`** reads `research/cores/v0.7.0/runs/<rxn>/H` and writes `research/cores/v0.7.0/GATE2.md`, in this order:

     | `<family>` | `<rxn>` | Fixture | Declared relaxed run diff (`expected`) |
     |---|---|---|---|
     | `pd` | `pd_oa_arcl` | slice 08 | none (`n/a`) |
     | `ni` | `ni_oa_arcl` | slice 08 | none (`n/a`) |
     | `ptir` | `pt_oa_arh` | item 1 | (0, 6) breaking, (1, 12) breaking, (6, 12) forming: C0–H6, Pt12–C1, Pt12–H6 |
     | `rh` | `rh_52_re` | slice 08 | none (`n/a`) |
     | `ru` | `ru_ins_ch3` | item 1 | (0, 7) forming, (3, 6) forming, (6, 7) breaking: C0–C7, Ru6–H3, Ru6–C7 (E; Ru6–C0 kept) |

   - **`GATE2.md`:**
     - line 1, exactly: `# GATE2 attempt 2 (TJ waiver qitem-20261209080524-2d33ea3784245cea): an item passes iff verdict=PASS and expected is match or n/a; grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess; spin single points take no gradients and are not counted.`;
     - one `GATE <family> rxn=<rxn> <the slice 10 fields, same order> expected=<match|DIFF|n/a> item=<PASS|FAIL>` line per family, in the table's order;
     - Ni's three `SPIN` lines;
     - `GATE totals wall_s=<sum> grad_calls=<sum> hess_calls=<sum> passed=<k>/5`, where `passed` counts `item=PASS`;
     - `GATE missing <family>` for an absent run.
   - **`expected`:** `match` iff the set of `band/band.json` `run_diff.bonds` as (ascending atom pair, action) equals the fixture's `expected_run_diff`; `DIFF` otherwise, including a `band.json` with no `run_diff`; `n/a` when the fixture declares none. It never changes `verdict.json`, which stays `run_metal.py`'s.
   - **No proton label.** The gate has no `proton_moved` label of any kind: a relaxed diff other than the declared one reads `expected=DIFF` (slice 24's audit note, carried by R17).
   - **Exit:** 0 when all five runs are recorded; with `--require-pass`, 0 only when all five read `item=PASS`; else 1.
   - **Tests, added to `tests/unit/test_v070_runs.py`** (existing tests untouched):
     - `test_gate2_record_regenerates`, `test_gate2_items_follow_rule` (every `item` is slice 09's PASS rule re-applied to the committed files and `expected` recomputed from `band.json` and `fixture.json`), `test_gate2_run_records` (charge and multiplicity equal mission §5.10; the route command carries the `PRE_V070_SNAPSHOT` `--priors` name and no `--max-grad-calls`; the recorded driver command carries `--root research/cores/v0.7.0/runs`), `test_gate2_grad_totals` (slice 10's three-way sum, recomputed);
     - `test_gate2_require_pass` on synthetic run directories: exit 0 with five PASS and `expected` in {match, n/a}; exit 1 when one run FAILs; exit 1 when every verdict is PASS but one `expected=DIFF`;
     - `test_gate_attempt1_unchanged`: `report(ROOT)` with no attempt argument returns the committed `GATE.md` bytes.

3. **Every limit, named (mission §6).** "default" is the package default, unchanged. No flag of the commands changes a limit, and `--max-grad-calls` is not passed, so there is no gradient budget. The route stages and their limits are slice 26 item 4's table (re-read at `bbfbcea`, `research/priors/own/LIMITS_sn2_cl_ch3cl.md`): tiers 1, 2:projected (skipped, `--no-cores`), 1.5, 2:direct, `guess`, `scan`, 3, the IRC check and `XTBCliCalculator`. This run adds the band:

   | Stage | Component | Limit | Value | Source |
   |---|---|---|---|---|
   | band, end-point relax (×2) | `GeodesicMinimizer` | `fmax`; `max_steps`; trust initial/max/min; start Hessian | `FMAX_PHYSICAL` (set by `band_guess.py`); 200; 0.15 / 0.15 / 1e-10 Å; identity | `band_guess.py:68`; `minimize.py:224-227` |
   | band, seed | `idpp_seed` | interior images; `IDPPBandInterpolator` / `IDPPInterpolator` settings | `K_IMAGES` = 9; defaults | `neb_idpp.py:46,527-533` |
   | band | `ClimbingImageNEB()` | `k_spring`; `ci_switch_fperp`; `fmax_ci`; `max_iter`; `dt0`; `dt_max`; `max_atom_step`; executor | `K_SPRING` 0.1; 0.15 eV/Å; 0.05 eV/Å; 1000; 0.1; 1.0; 0.1; serial | `neb_idpp.py:583-590,728-739` |
   | route | `--guess` | the band's climbing image (else its highest interior image) | — | `band_guess.py` |
   | spin (Ni) | `spin_check.py` | GFN2 single points at multiplicity 1 and 3 | 3 points × 2 | slice 09 |

   - **At Start** the builder re-reads every cited line (this table and slice 26's) and writes `research/cores/v0.7.0/GATE2_LIMITS.md` with any line that moved. A value that differs stops the slice before the first job: hand back, do not run.
   - **Cost, an estimate:** attempt 1 spent 33,794 gradients in 3,796 s over five runs. The new stages add at most, per run, ≤ 101 + 12,060 gradients and ≤ 68 exact Hessians (slice 23's bound). Ru is 49 atoms at ≈ 1.75 s per gradient (slice 30's CH3 relax): its band alone is ≤ ≈ 4.4 h and its worst case ≈ 15–20 h. The others take minutes to a few hours.

4. **Tools first.** Commit item 1's tool, its fixtures and test, item 2's `gate_report.py` edit and tests, and `GATE2_LIMITS.md`, alone, by explicit path. Its sha is `<tools>` in `PROOF.md`. No host job before this commit; from then on `place_gate_fixtures.py`, `gate_report.py`, `band_guess.py`, `run_metal.py` and the two new fixtures are frozen.

5. **The five gate runs,** in the table's order, one host job each, from the project root, with `ETA_TSOPT_XTB` set to the xtb 6.8.0 binary the release gate names (mission §5.16 step 3):
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-gate2-<family> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/run_metal.py --rxn <rxn> --sub H --root research/cores/v0.7.0/runs
   ```
   - **The calculator is GFN2-xTB for all five, Ru included** (R24's ruling: TJ's Q1-A gate is "one verified GFN2 TS per family"; slice 31 checked E at UMA, it did not move the gate to UMA).
   - **Exit codes.** `exit: 75` means the host is busy: run the same command again. That is not a retry, because nothing ran. Any other exit is the run's own result and is recorded.
   - **The job log** goes outside the repository, at `$HOME/.hacf/ts-hacf/runs/v0.7.0/gate2-<family>-<UTC stamp>.log`.

6. **One attempt each.** A run directory, once written, is never deleted, edited or re-run (`run_metal.py` refuses). No second type for a family, and no setting, fixture, default or declared diff changes after any verdict. All five run, whatever an earlier one gave.

7. **Record.** `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2` writes `GATE2.md`. Then `research/cores/v0.7.0/GATE2_READING.md`, plain text, information only (judges nothing): for `ptir` and `ru`, the largest per-atom displacement between each gate-2 `band/{r,p}_relaxed.xyz` and the slice 29 / 30 `relax/{r,p}_relaxed.xyz` (the predicted replay); for `ru`, N29–H40 at both relaxed ends and the TS; for every run, the stages the route reached (`tiers`).

8. **Committed,** by explicit path: `GATE2.md`, `GATE2_READING.md` and, per run, `run.json`, `verdict.json`, `band/{band.json,r_relaxed.xyz,p_relaxed.xyz,guess.xyz}`, `route/{result.json,ts.xyz}` and Ni's `spin.json`. Nothing else the route wrote.

9. **Hand-back (stall point 1).** Quote all five `GATE` lines, the `SPIN` lines and the totals verbatim, and say which branch applies.
   - **All five `item=PASS`:** the lead dispatches slice 12 (the panels' precondition is `gate_report.py --attempt 2 --require-pass`).
   - **Any FAIL:** the lead files TJ's question with the lines. This was the waiver's one attempt.

## 3. Implementation Plan (Task List)

- [x] Item 0's preconditions; record `Start`.
- [x] Write `place_gate_fixtures.py` and `tests/unit/test_gate_fixtures.py`; place the two fixtures.
- [x] Add `--attempt 2` to `gate_report.py` and its tests against synthetic run directories; confirm attempt 1's tests pass unedited.
- [x] Re-read every cited limit and write `GATE2_LIMITS.md`. Commit item 4's set as `<tools>`.
- [x] Submit the five host jobs in order, one at a time; log each exit.
- [x] Write `GATE2.md` and `GATE2_READING.md`; commit item 8's files by explicit path; run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** retry, resume or delete a run, try a second type for a family, or change any fixture, default, band setting, route setting, declared diff or rule after a verdict (mission §6 Phase G, Tuning). This is the last attempt TJ's waiver allows.
- **DO NOT** write under `research/cores/v0.7.0/<rxn>/H` or rewrite `GATE.md`: attempt 1 is slice 10's record.
- **DO NOT** pass `--max-grad-calls`. **DO NOT** run GFN2 outside the host queue. **DO NOT** run any calculator other than xtb (no UMA run in this slice).
- **DO NOT** edit `src/`, `tools/`, `band_guess.py`, `run_metal.py`, `spin_check.py`, the builders, `make_metal_fixtures.py`, any slice 08 fixture or `tests/unit/test_metal_fixtures.py`. The only edited audited files are `gate_report.py` and `tests/unit/test_v070_runs.py` (additions only), both by item 2.
- **DO NOT** start a panel run, derive a prior or a core, or write a shipped table.
- **DO NOT** relabel slice 30's `FAIL:diff` or call E a pass: `expected_basis` names it a ruling.
- **DO NOT** explain, tune or work around a FAIL. Record it and stop at the hand-back.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] Item 0's preconditions quoted; `Start` recorded.
- [ ] `<tools>` committed before the first gate job's log is opened; `GATE2_LIMITS.md` matches item 3's table.
- [ ] Five host-job exits recorded (log paths in `PROOF.md`), none `75` at the end.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/gate_report.py --attempt 2; echo $?` prints five `GATE` lines with `expected=` and `item=`, Ni's `SPIN` lines and the totals, and 0.
- [ ] `tests/unit/test_gate_fixtures.py` PASSED (four tests).
- [ ] `tests/unit/test_v070_runs.py` PASSED: the six slice 10 tests unedited, and `::test_gate2_record_regenerates`, `::test_gate2_items_follow_rule`, `::test_gate2_run_records`, `::test_gate2_grad_totals`, `::test_gate2_require_pass`, `::test_gate_attempt1_unchanged`.
- [ ] `git diff --exit-code <start> -- src/ tools/ research/cores/v0.7.0/GATE.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/build_pt_arh.py research/cores/v0.7.0/tools/build_ru_alkyl.py research/cores/v0.7.0/tools/make_metal_fixtures.py tests/unit/test_metal_fixtures.py` exits 0.
- [ ] `git diff --exit-code <tools> -- research/cores/v0.7.0/tools/gate_report.py research/cores/v0.7.0/tools/place_gate_fixtures.py tests/data/metal/pt_oa_arh tests/data/metal/ru_ins_ch3` exits 0.
- [ ] The slice oracle exits 0.
- [ ] The hand-back quotes all five `GATE` lines verbatim and names the branch.

## Source material

- Mission §2.4 R13 (the waiver), R14, R17, R19, R21–R24; §5.8 (the PASS rule), §5.10, §5.12 (gate table, stall point 1, E), §5.13 (the run root), §5.16 step 3, §6.
- Slice 10 (`gate_report.py`, the record and its tests), slice 23 (the stages and their bound), slice 26 item 4 and `research/priors/own/LIMITS_sn2_cl_ch3cl.md` (the route's limits), slices 29–32 (the fixtures and their checks).
- Lore: ADR-0064, ADR-0070.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R24, R14 part 3, 2026-12-11)

## Dependencies

- OPR.0.7.0.23 (23-route-wiring): the `guess` and `scan` stages.
- OPR.0.7.0.29 (29-r19-ru-chph-pt-arh): the Pt fixture and its relax check PASS.
- OPR.0.7.0.30 (30-r21-ru-alkyl-insertion): the Ru CH3 fixture and its GFN2 relaxed ends.
- OPR.0.7.0.31 (31-r22-ru-ch3-uma-check): E at UMA, PASS.
- OPR.0.7.0.32 (32-r23-ru-ch3-mode-character): the soft-mode condition, PASS.
