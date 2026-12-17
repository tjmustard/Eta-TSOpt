---
id: OPR.0.7.0.27
slice: 27-r17-ru-c7me-rotated
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Rotate the CHCH3 alkylidene of slice 24's Ru ends rigidly about Ru6-C7 into the [2+2] orientation (C0-Ru6-C7-C8 at the +-90 degrees whose signed volume keeps slice 24's product diastereomer, products byte-copied) under research/cores/v0.7.0/measure-r17/ without touching tests/data, then run one GFN2 relax check of both ends through a thin refusing driver that reuses slice 24's measure_r14.py relax, settings and advisor PASS rule unchanged (H40 stays on N29 at both ends and the relaxed diff is exactly C0-C7 forming and Ru-C0 breaking), recording whether the unchanged product end replays slice 24, with no src/ edit and no gate attempt."
depends_on: [OPR.0.7.0.24]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/build_ru_c7me_rot.py, research/cores/v0.7.0/tools/measure_r17.py, tests/unit/test_measure_r17.py, "research/cores/v0.7.0/measure-r17/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-09"
---

# MiniPRD: R17 Ru recheck: the CHCH3 alkylidene rotated into the [2+2] orientation, one GFN2 relax check (no gate attempt)

## Intent

TJ's Ru decision after slice 24's `FAIL`, answered by one small measurement before the Ru item can count in the second Phase G.

- **TJ, verbatim** (advisor row `qitem-20261209210818-0c08d509`): **"A: rotate, recheck (Rec)"**.
- **The advisor's DO, quoted:** "Keep CHCH3. Rotate the alkylidene into the [2+2] orientation and run one relax check (about 13 min). Pass = H40 stays on N29 at both ends, and the bond diff is only the intended change. If it fails, stop and row the advisor; B/C/D go back to TJ. No further variants without him."
- **What slice 24 found** (`research/cores/v0.7.0/measure-r14/MEASURE_R14.md` @ `ac1e13d`): with C7 as CHCH3, H40 no longer goes to C7. It goes to Ru in both relaxed ends (Ru6–H40 1.540 Å in R, 1.507 Å in P), and the product's methyl turns agostic (Ru6–C8, Ru6–H48). The verdict was `FAIL:proton_moved_r+proton_moved_p+diff`. Slice 24 left one alternative cause untested: its reactant alkylidene lies in the Ru6–C7–C0 plane, 90° from the orientation a [2+2] needs.
- **This slice** rotates the reactant's alkylidene into the [2+2] orientation, keeping CHCH3 and slice 24's stereo. It then runs **one** GFN2 relax check of both ends, with slice 24's code, settings and PASS rule unchanged.

**A measurement, not a gate attempt.** No `src/` file, gate rule, PASS rule, committed fixture or default changes. One attempt, never retried.

Mission `release-0.7.0` §2.4 R14 and R17, §5.12, §6 (the limits rule); slice 24 (`24-r14-ru-c7me-pt-uma`) items 1, 2 and 5, whose code and fixture this slice reuses unchanged.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:**
  - the rotation (which atoms move, about which axis, to which dihedral, and which of the two signs, by a rule), and how it is checked;
  - that the product ends are slice 24's bytes;
  - every relax setting (slice 24 item 2's, reused, not restated);
  - the PASS rule and what happens on each result.
- **Checked by the resolver at `096397b`, with a throwaway prototype (no calculator)** through the package's `covalent_graph` and `diff_reactant_product` and slice 24's committed `build_ru_c7me.py` constants:
  - in slice 24's `r_run.xyz` and `r_key.xyz`, the dihedral C0–Ru6–C7–C8 is −180.00° (the methyl in the Ru6–C7–C0 plane, away from C0), and H9's is 0°;
  - rotating {C8, H9, H48, H49, H50} rigidly about the Ru6–C7 axis to C0–Ru6–C7–C8 = **+90.0°** puts H9 at −90.0°. The signed volume (Ru6 − C7)·[(C0 − C7) × (C8 − C7)] becomes −4.898 Å³ (`r_run`) and −15.290 Å³ (`r_key`), the sign of `p_run`'s (−3.559). The −90° choice gives +4.898, the other diastereomer;
  - after the rotation, both reactant ends keep slice 24's covalent graphs. The run diff (`r_run` → `p_run`) has bonds exactly {(0, 7) forming, (0, 6) breaking}, with keys equal to `RUN_GOLDEN`, and the key diff equals `KEY_GOLDEN`;
  - the moved group's nearest other atom is 1.87 Å away (an H···H contact). `make_metal_fixtures.clearance` of the group against the rest is 1.170. C8 is 5.33 Å from H40 and 5.77 Å from N29.
- **Read this before running: the product end is a replay.** The [2+2] orientation is a property of the reactant's Ru=C7 bond; the product, a ruthenacyclobutane, has no alkylidene to rotate. Slice 24's stereo rule fixes the product, and the +90° sign is chosen to keep it. So `p_run.xyz` here is **byte-identical** to slice 24's. GFN2 (`n_threads=1`) and `GeodesicMinimizer` are deterministic, so **the P relax is expected to reproduce slice 24's P result**: H40 on Ru, and the agostic methyl. **The advisor's PASS then cannot be met, whatever R does.** The new information is the R end: whether the rotated reactant keeps H40 on N29 and C0–C7 near its start.
  - The resolver hands this to the lead before the build (R17 part B), so the advisor can choose to run as compiled or take B/C/D to TJ now.
  - The slice records whether P reproduced slice 24 (item 2), so the replay claim is measured, not assumed.
- **Below 10:** the R result is unknown until the job runs, which is the point. One named risk: the start's 1.87 Å H···H contact is a construction contact, so the relax may turn the methyl; that is recorded, not a reason to change the start.

## Mini-requirements

**Words used below:**
- **`<c7me>`:** `research/cores/v0.7.0/measure-r14/ru-c7me/fixture/`, slice 24's substituted ends (audited). **Never edited.**
- **`<r17>`:** `research/cores/v0.7.0/measure-r17/`. **`<rot>`:** `<r17>ru-c7me-rot/fixture/`, the rotated ends. **`<rr>`:** `<r17>ru-c7me-rot/relax/`, the relax check's run directory.
- **`measure_r14`:** slice 24's `research/cores/v0.7.0/tools/measure_r14.py`, loaded by file path as it loads `measure` (`compile` and `exec`, no bytecode) and **never edited**. Loading it registers `measure.SETTINGS["rc"]` in the `measure` module it holds (`measure_r14.measure`).
- **Atom names** are 0-based indices in `<c7me>`'s atom order: C0, Ru6, C7, C8 (the methyl carbon), H9 (C7's hydrogen), N29, H40, and the methyl hydrogens H48, H49 and H50.

**Units** are the package's: Å, Hartree, Eh/Å.

**Why `measure-r17/`.** Slice 24's `test_measure_r14.py::test_committed_runs` covers `measure-r14/`, and a run directory, once written, is never edited. A new sibling keeps slice 24 unchanged.

0. **The tools and their test, built and committed before the host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/build_ru_c7me_rot.py`** (no arguments; no calculator) writes `<rot>` by item 1's rule. `--out DIR` writes there instead (for the tests). It is deterministic: two runs give the same bytes.
   - **`research/cores/v0.7.0/tools/measure_r17.py`:** `--item rr` runs the relax check (item 2); `--report` writes the report (item 5); any other argument exits 2.
   - **`tests/unit/test_measure_r17.py`** (item 6).
   - **No edit** to `measure.py`, `measure_report.py`, `measure_2r.py`, `measure_r14.py`, `build_ru_c7me.py`, `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py`, `test_measure.py`, `test_measure_2r.py`, `test_measure_r14.py` or `test_metal_fixtures.py`. **Slices 21, 22 and 24's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_r14.py`'s, reusing it:**
     - **Refusal.** If `<rr>/run.json` exists, it prints `MEASURE rr ru_22_form_c7me_rot REFUSED reason=exists` and exits 2, before constructing any calculator.
     - **Input check** before anything is written (item 2). A failure prints `MEASURE rr ru_22_form_c7me_rot INPUT reason=<…>` (through `measure.scrub`) and exits 4. Nothing is written, and it is not an attempt.
     - **Record first, every outcome:** `measure_r14._run`, called unchanged with `measure.make_calculator`. Its `run.json` is opened `mode="x"`, holds `"status": "started"` before the first gradient, and is rewritten with the results on every outcome. A started but unfinished `run.json` counts as the attempt and is never deleted.
     - **Header:** `measure._header(run, measure.settings_record("rc"), measure.xtb_version_line())`, plus `item` `"rr"`, `command` `["python", "research/cores/v0.7.0/tools/measure_r17.py", "--item", "rr"]`, `status` `"started"` and `inputs` (`run.inputs`).
     - **Exit codes:** 0 the run finished and was recorded, whatever it found; 1 it stopped on a calculator or coordinate error (still recorded); 2 refused or a bad argument; 4 the input check failed.
   - **No committed file holds an absolute or home path.**

1. **The rotated ends (`build_ru_c7me_rot.py`).** No calculator.
   - **Inputs:** `<c7me>/r_run.xyz`, `r_key.xyz`, `p_run.xyz`, `p_key.xyz` and `fixture.json`. Each sha256 is recorded in `<rot>/fixture.json` under `inputs`, and each must equal `<c7me>/fixture.json`'s `outputs` record (a mismatch exits 1).
   - **The [2+2] orientation, defined.** For a [2+2], C7's p orbital must lie in the Ru6–C7–C0 plane and point at C0. So the alkylidene's substituent plane (Ru6, C7, C8, H9) is perpendicular to it: the dihedrals C0–Ru6–C7–C8 and C0–Ru6–C7–H9 are ±90° and of opposite sign.
   - **The rotation, in each reactant end (`r_run`, `r_key`):**
     - **Group:** atoms {8, 9, 48, 49, 50} rotate rigidly about the axis through Ru6 and C7, by the angle that takes the dihedral C0–Ru6–C7–C8 to the target. No other atom moves.
     - **Target:** +90.0° or −90.0°, **whichever gives the signed volume (Ru6 − C7)·[(C0 − C7) × (C8 − C7)] the sign of `<c7me>/p_run.xyz`'s** (negative), so the [2+2] leads to slice 24's product diastereomer (methyl anti to the NHC). The builder computes both and asserts that exactly one has that sign (the prototype found +90.0°). The chosen target is recorded, not typed.
     - **Dihedral:** the standard signed dihedral in degrees, `atan2` form, the convention the builder states in its docstring.
   - **The products:** `p_run.xyz` and `p_key.xyz` are **byte copies** of `<c7me>`'s.
   - **XYZ format:** `make_metal_fixtures.xyz_text`, comment line `rxn=ru_22_form sub=H c7=CHCH3 c7_orient=2+2 charge=0 multiplicity=1` for the rotated ends. The copied products keep their own bytes.
   - **`<rot>/fixture.json`:** every field of `<c7me>/fixture.json`, with `command` `uv run python research/cores/v0.7.0/tools/build_ru_c7me_rot.py`, `inputs` and `outputs` (name → sha256) replaced, `c7_orient` `"2+2"`, and `rotation`: `{"group": [8, 9, 48, 49, 50], "axis": [6, 7], "dihedral": [0, 6, 7, 8], "target_deg": <±90.0>, "start_deg": {"r_run": <…>, "r_key": <…>}, "signed_volume": {"r_run": <…>, "r_key": <…>}}`.
   - **Asserted by the builder** (a failure exits 1 and writes nothing):
     - in each rotated end, C0–Ru6–C7–C8 equals the target and C0–Ru6–C7–H9 equals minus the target, each within 1e-6°;
     - the rotation is rigid: every distance within the group, and from each group atom to C7 and to Ru6, equals `<c7me>`'s within 1e-9 Å;
     - every end's covalent graph equals the matching `<c7me>` end's graph;
     - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 7) forming, (0, 6) breaking}, and its keys equal `RUN_GOLDEN`; the key diff's keys equal `KEY_GOLDEN`. The goldens are read from `build_ru_c7me.py`'s constants by loading it as a tool, not copied;
     - `make_metal_fixtures.clearance` of the group against every other atom is ≥ 1.0, so the rotation creates no bond.

2. **Item rr: the relax check (one host job, GFN2).**
   - **What runs:** `measure_r14.measure_rc(run, calculator, r, p)`, unchanged, on `<rot>/r_run.xyz` and `<rot>/p_run.xyz`. That is slice 24 item 2's relax, the gate's end-point relax (`band_guess.run_band`'s loop), with **slice 24 item 2's settings** through `measure.settings_record("rc")`: GFN2 by `measure.CALCULATOR`, `GeodesicMinimizer` with `fmax=FMAX_PHYSICAL`, `max_steps=200`, `trust_radius=0.15` and `initial_hessian="identity"`, no actives, **at most 200 steps per end**, charge 0 and multiplicity 1 from the fixture. Nothing is restated or changed.
   - **Input check**, as `measure_r14.read_inputs_rc` with these paths:
     - 51 atoms; atom 0 is C, 6 is Ru, 7 is C, 8 is C, 29 is N, 40 is H;
     - N29–H40 bonded in both starts;
     - each input's sha256 equals `<rot>/fixture.json`'s `outputs` record;
     - **and** `<rot>/p_run.xyz`'s sha256 equals `<c7me>/fixture.json`'s `outputs["p_run.xyz"]`.
   - **The PASS rule, the advisor's, unchanged:** `measure_r14.verdict_rc`, called unchanged.
     - **(a)** in each relaxed end, (29, 40) is an edge of `covalent_graph`;
     - **(b)** the relaxed diff's bonds are exactly {(0, 7) forming, (0, 6) breaking}.

     **`PASS`** iff (a) at both ends and (b). Otherwise **`FAIL:<reasons>`**, the failing conditions in this order joined by `+`: `proton_moved_r`, `proton_moved_p`, `diff`.
   - **No bare one-end label (slice 24's audit note).** A proton that leaves N29 in only one end also puts bonds into the relaxed diff. So such a verdict reads `FAIL:proton_moved_r+diff` or `FAIL:proton_moved_p+diff`. This slice's tests, report and hand-back use the labels `verdict_rc` returns, and never write a bare `FAIL:proton_moved_r` or `FAIL:proton_moved_p` as an expected outcome.
   - **Convergence is recorded, not a PASS condition** (slice 24 item 2). If an end stops on `max_steps`, the verdict stands and the reading says so.
   - **Recorded in `<rr>/run.json`:** every field `measure_rc` returns (per end: the relax record, the start and relaxed distances, H40's nearest heavy atom, `graph_changes`; `relaxed_diff`; `checks`; `verdict`), and `stages`, `counts`, `wall_s`, `exit`, `stop_reason` and `outcome`, as slice 24's `run.json` has them. Added by this driver, after `measure_rc` returns:
     - `rotation`: `<rot>/fixture.json`'s `rotation` block;
     - `p_replay`: `{"r14_run": "research/cores/v0.7.0/measure-r14/ru-c7me/relax/p_relaxed.xyz", "max_abs_ang": <the largest absolute coordinate difference between this run's relaxed P and that file>, "same_stop": <relax.p.stop_reason and n_steps equal slice 24's run.json's>}`. It is recorded, not a PASS condition. It is absent if the P relax did not run (an error in R).
   - **Geometries in `<rr>`:** `r_relaxed.xyz`, `p_relaxed.xyz` and `history.json`, as `measure_rc` and `_run` write them.
   - **The `MEASURE` line:** `measure._line`'s format, item `rr`, rxn `ru_22_form_c7me_rot`.
   - **Bound:** ≤ 2 × 201 gradient runs. Slice 24's rc took 378 in 769 s, so **≈ 13 min**. The measured wall is recorded.

3. **The host job: one, one attempt,** after `<tools>`, from the project root:
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r17-ru-rot-relax-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r17-ru-rot --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r17.py --item rr > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** is not an attempt either. Stop and hand back; do not edit anything to make it pass.
   - **Any other exit** is the run's result and is recorded.

4. **One attempt; the outcome rules are fixed now.**
   - **`PASS`:** recorded. The rotated ends may become the Ru gate item in R14 part 3; this slice does not place them.
   - **`FAIL`, or an error:** recorded, then **stop**. Per the advisor, B/C/D go back to TJ. No CHPh, no syn diastereomer, no −90° rotation, no other orientation, no setting change, no R-only rerun.
   - **Either way:** nothing is retried, resumed, deleted, re-run or tuned after a result. A run directory, once written, is never deleted or edited.

5. **The report: `measure_r17.py --report`** writes `<r17>MEASURE_R17.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r17 -->` and `<!-- END GENERATED: measure-r17 -->` and is byte-deterministic: the `MEASURE` line, then every result field as `key=value` through `measure_report._fields` unchanged, or `MEASURE rr missing` if `run.json` is absent or not `finished`.
   - **Exit:** 0 when the run is present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R17 check: Ru CHCH3 alkylidene in the [2+2] orientation (not a gate attempt)` with the two markers.
   - **The reading,** written by the builder below the block, states the result and then, by these rules fixed in advance:
     - **per end:** whether H40 stayed on N29, H40's nearest heavy atom and distance, C0–C7 and Ru6–C0 relaxed, and convergence (on `max_steps`, the last gradient max);
     - **R against slice 24's R** (`measure-r14/ru-c7me/relax/run.json#relax.r`): did the rotation change where H40 went, and C0–C7's drift (2.31 → 3.04 Å there)?
     - **P:** quote `p_replay`. If `max_abs_ang` < 1e-6 and `same_stop`, say plainly that P replayed slice 24 and that P alone fails the rule. Otherwise say how it differed;
     - **on `FAIL`:** name each failing condition and the extra or missing diff bonds. If R kept H40 on N29 and only P failed, say that the remaining failure is in the product end, which the rotation cannot change. Either way it is a question for TJ (B/C/D), not a fix;
     - **every claim** carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

6. **Tests: `tests/unit/test_measure_r17.py`,** with `no_network`, `guard_home` and `tmp_path`, with no GFN2. The calculator is a stub or a monkeypatched constructor.
   - `test_rot_regenerates`: `build_ru_c7me_rot.py --out <tmp>` gives bytes equal to the committed `<rot>` files, twice.
   - `test_rot_orientation`: on the committed files, item 1's dihedral, sign and rigidity assertions, and that the recorded `target_deg` is the one with the negative signed volume.
   - `test_rot_graphs`: item 1's graph, run-diff and key-diff assertions, against `build_ru_c7me.py`'s golden constants.
   - `test_rot_only_group_moved`: each rotated end differs from `<c7me>`'s only at atoms 8, 9, 48, 49 and 50; `p_run.xyz` and `p_key.xyz` are byte-equal to `<c7me>`'s.
   - `test_refuses_existing`: an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_input_check_rr`: a swapped element, a broken N29–H40 bond in a start, an input whose sha256 differs from `<rot>`'s record, and a `p_run.xyz` that differs from `<c7me>`'s each give exit 4 with nothing written.
   - `test_rr_verdicts`: the relax is replaced by a spy returning given geometries. Each case writes every field of item 2 with `status: finished`, and the expected verdict is the string `measure_r14.verdict_rc` returns. The cases:
     - PASS;
     - H40 on Ru in P only (`FAIL:proton_moved_p+diff`);
     - H40 on C7 in R only (`FAIL:proton_moved_r+diff`);
     - H40 on Ru in both ends, with the diff otherwise exact (`FAIL:proton_moved_r+proton_moved_p`: a proton that moves the same way in both ends adds no diff bond);
     - an extra forming bond with H40 kept (`FAIL:diff`).

     No case asserts a bare one-end label. An unconverged end keeps its verdict, with `converged: false` recorded.
   - `test_p_replay_field`: with the spy returning slice 24's committed `p_relaxed.xyz` for P, `p_replay.max_abs_ang` is 0.0; with a shifted copy it equals the shift.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE rr missing` and exit 1.
   - `test_frozen_tools_unchanged`: the files in item 0's "No edit" list have the blob ids they have at `096397b`, and `git diff --exit-code 096397b -- research/cores/v0.7.0/measure-r14` holds.
   - `test_committed_runs`: each tracked `run.json` under `<r17>` has `status: finished` and item `rr`, and no tracked file under `<r17>` holds a home path. At `<tools>`, with no run committed, it holds vacuously and says so in its docstring.

7. **Committed,** each by explicit path:
   - at `<tools>`: `build_ru_c7me_rot.py`, `measure_r17.py`, `test_measure_r17.py`, and `<rot>`'s five files (`r_run.xyz`, `r_key.xyz`, `p_run.xyz`, `p_key.xyz`, `fixture.json`);
   - after the job: `<rr>`'s `run.json`, `history.json`, `r_relaxed.xyz` and `p_relaxed.xyz`, and `MEASURE_R17.md`.

   Nothing else a run wrote is committed.

8. **Hand-back** to the lead:
   - the `MEASURE` line, verbatim;
   - the verdict and the checks, each end's convergence and H40's nearest atom;
   - `p_replay`;
   - the reading's summary;
   - the `<tools>` sha, the final sha and the log path.

   The lead rows the advisor. Nothing in this slice places the Ru fixture in the gate or starts a Phase G.

## 3. Implementation Plan (Task List)

- [ ] Record `Start` (HEAD).
- [ ] Write `build_ru_c7me_rot.py`, `measure_r17.py` and `tests/unit/test_measure_r17.py`, tests first. Run `build_ru_c7me_rot.py`, then `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r17.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [ ] Commit the three tools and `<rot>` alone, by explicit path: that is `<tools>`. No host job before this commit.
- [ ] Submit the host job (item 3) and log its exit.
- [ ] Run `measure_r17.py --report`, then write the reading under the block.
- [ ] Commit the run files and `MEASURE_R17.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, any file named in item 0's "No edit" list, or anything under `research/cores/v0.7.0/measure/`, `measure-2r/` or `measure-r14/`.
- **DO NOT** edit `tests/data/`, the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any shipped table, `R14_pt_level_proposal.md` or `R17_ptir_reaction_proposal.md`.
- **DO NOT** treat the run as a gate attempt, start a Phase G, or place the rotated ends in the gate (R14 part 3).
- **DO NOT** build or run CHPh, the syn diastereomer, the −90° rotation, any other orientation, a rebuilt product, an R-only relax, or any other Ru variant.
- **DO NOT** change any setting of slice 24 item 2, or pass `--max-grad-calls`.
- **DO NOT** retry, resume, delete or re-run a recorded run, or change a setting after a result. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run GFN2 outside the host queue, or at a charge or multiplicity other than the fixture's.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.
- **DO NOT** read the Ru held-out geometry files to design or check the rotation.
- **DO NOT** write a bare `FAIL:proton_moved_r` or `FAIL:proton_moved_p` as an expected verdict anywhere (item 2).

## Proof contract

- [ ] `<tools>` (the three tools and `<rot>`) is committed before the host job's log is opened.
- [ ] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r17.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` PASSES every item 6 test and every slice 08, 21, 22 and 24 test, unchanged.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/build_ru_c7me_rot.py --out <tmp>` then `diff -r <tmp> research/cores/v0.7.0/measure-r17/ru-c7me-rot/fixture` exits 0.
- [ ] One host-job exit is recorded with its log path, not `75` or `4` at the end; or an exit-4 hand-back with the error, and no attempt.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r17.py --report; echo $?` prints the `MEASURE rr` line and exits 0.
- [ ] `<rr>/run.json` has `status: finished`, both relax records, `checks`, `verdict`, `rotation` and `p_replay` (`::test_committed_runs`).
- [ ] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/measure_r14.py research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_measure_r14.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form missions/release-0.7.0/R14_pt_level_proposal.md missions/release-0.7.0/R17_ptir_reaction_proposal.md` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/build_ru_c7me_rot.py`, `research/cores/v0.7.0/tools/measure_r17.py`, `tests/unit/test_measure_r17.py`;
  - paths under `research/cores/v0.7.0/measure-r17/`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:**
  - `git rev-list --objects <Start>..HEAD | grep -E 'tests/data/heldout/ru/TS_(cis|trans)'; echo "guard path exit: $?"` prints nothing and `exit: 1`;
  - §5.16 step 7's blob-id line, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/cores/v0.7.0/measure-r17 research/cores/v0.7.0/tools/build_ru_c7me_rot.py research/cores/v0.7.0/tools/measure_r17.py tests/unit/test_measure_r17.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r17 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [ ] The hand-back quotes the `MEASURE` line verbatim and states `p_replay`.

## Source material

- Mission §2.4 R14 and R17; §5.10 (`ru_22_form`); §5.12; §5.16 step 7; §6 (the limits rule).
- TJ, Ru: advisor row `qitem-20261209210818-0c08d509`; the lead's row `qitem-20261209210850-23971df4`.
- Slice 24 (audited): `SPEC.md` items 1, 2 and 5; `PROOF.md` (the `+diff` label note); `research/cores/v0.7.0/tools/build_ru_c7me.py` (`RUN_GOLDEN`, `KEY_GOLDEN`, the stereo rule) and `measure_r14.py` (`measure`, `SETTINGS["rc"]`, `read_inputs_rc`, `measure_rc`, `verdict_rc`, `_run`, `InputError`, `ELEMENTS`); `research/cores/v0.7.0/measure-r14/ru-c7me/fixture/` and `relax/{run.json,p_relaxed.xyz}`; `MEASURE_R14.md` @ `ac1e13d`.
- Slice 21's `measure.py` (`_header`, `_line`, `settings_record`, `make_calculator`, `xtb_version_line`, `scrub`, `Run`) and `measure_report.py` (`_fields`); `make_metal_fixtures.py` (`xyz_text`, `clearance`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R17 part B, spec-only): TJ's "A: rotate, recheck". The CHCH3 alkylidene is rotated into the [2+2] orientation with slice 24's stereo, products are slice 24's bytes, and there is one GFN2 relax check by the advisor's rule. One host job; no `src/` edit, no `tests/data` edit, no gate attempt.
- **superseded (R19, 2026-12-09), never built or run.** TJ, advisor row `qitem-20261209223858-7c25fc87`: Ru **"B: CHPh"**; the advisor's DO: "Drop slice 27 (rotate); don't run it." Replaced by slice 29 (`29-r19-ru-chph-pt-arh`), which builds CHPh in the [2+2] orientation defined here.

## Dependencies

- OPR.0.7.0.24 (24-r14-ru-c7me-pt-uma): audited; its fixture, `build_ru_c7me.py` and `measure_r14.py`, reused unchanged.
- **Build order:** after slice 11 closes, so the ledger has one writer (the lead dispatches).
