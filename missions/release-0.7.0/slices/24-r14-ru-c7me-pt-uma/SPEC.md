---
id: OPR.0.7.0.24
slice: 24-r14-ru-c7me-pt-uma
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Rebuild the Ru gate item's ends with the alkylidene C7 as CHCH3 (methyl anti to the NHC, atom indices kept) under research/cores/v0.7.0/measure-r14/ without touching tests/data, then run two one-attempt measurements through a thin refusing driver that reuses slice 21's tools unchanged: the GFN2 relax check of both substituted ends exactly as the gate relaxes them, judged by the advisor's rule (H40 stays on N29 at both ends and the relaxed diff is exactly C0-C7 forming and Ru-C0 breaking), and slice 21's Pt item 4 rerun at UMA uma-s-1p2p1 (omol) on the GPU from a user-installed fairchem-core, every limit named and recorded, with no src/ edit, no gate wiring and no gate attempt."
depends_on: [OPR.0.7.0.21, OPR.0.7.0.23]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/build_ru_c7me.py, research/cores/v0.7.0/tools/measure_r14.py, tests/unit/test_measure_r14.py, "research/cores/v0.7.0/measure-r14/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R14 checks: the Ru gate item with a C7 methyl (GFN2 relax check) and Pt item 4 at UMA (no gate attempt)

## Intent

Two decisions from TJ, each answered by one small measurement before its gate item can count in the second Phase G.

- **Ru.** TJ, verbatim (advisor row `qitem-20261209163513-1c824bdfd4ec4ade`): **"Yeah this is the wrong TS and not going to be a good proton shuttle example. If you were to use this TS again, the CH2 needs to be either a CHCH3 or a CHPh not having a methyl or larger substituent is causing the proton to be captured by the carbon."**
  - **What he saw.** In the built and GFN2-relaxed Phase G ends (`research/cores/v0.7.0/ru_22_form/H/band/{r,p}_relaxed.xyz`), H40 leaves N29. It goes to C7 in the reactant (C7–H40 1.094 Å; C0–C7 2.31 → 3.34 Å) and to Ru in the product (Ru–H40 1.494 Å).
  - **This slice** rebuilds the Ru gate item's ends with C7 as **CHCH3**. It then runs the **relax check**: both ends relaxed at GFN2 exactly as the gate relaxes them, judged by the advisor's PASS rule.
- **Pt.** TJ, verbatim (advisor row `qitem-20261209163548-f46381e3`, answering `missions/release-0.7.0/R14_pt_level_proposal.md` @ `83c772e`): **"A: UMA test first (Rec)"**.
  - **The licence OK** is the advisor's record: TJ OKs using the UMA weights (FAIR Chemistry License v1) for this, the way eta uses them: a user install that TS never ships, bundles or redistributes. fairchem-core stays a user install.
  - **This slice** reruns slice 21's **item 4** (Si–H set to 1.700 Å, relaxed frozen, then released) on `pt_oa_sih` with **UMA `uma-s-1p2p1` (`omol`)** in place of GFN2. Nothing else changes.

**Both are measurements, not gate attempts.** No `src/` file, gate rule, PASS rule, committed fixture or default changes. Each is one attempt, never retried. The lead turns the hand-back into the advisor's rows. The second Phase G and its gate wiring are R14 part 3, compiled after these results.

Mission `release-0.7.0` §2.4 R14, §5.12, §5.17, §6 (the limits rule); slice 21 (`21-phase-g-measurements`) item 4, whose code this slice reuses unchanged.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:**
  - the substituent (CHCH3) and why;
  - the C7 stereo rule and why;
  - the construction rule, by atom index;
  - every step, iteration, Hessian and trust setting of both runs, each with its value and source (mission §6);
  - the PASS and outcome rules, and what happens on each result.
- **Checked by the resolver at `83c772e`, with a throwaway prototype (no calculator) through the package's own `covalent_graph` and `diff_reactant_product`:**
  - the substituted ends keep the intended graphs. The run diff is {C0–C7 forming, Ru6–C0 breaking}, and the methyl's only bonds are C7–C8 and its three C–H;
  - the run-diff keys and the key-diff keys **equal the committed `ru_22_form` goldens** (`tests/unit/test_metal_fixtures.py` `RUN_GOLDEN`, `KEY_GOLDEN`). So the substitution changes no key token for the gate item;
  - the C7 geometry facts in item 1's table.
- **Below 10:** both results are unknown until the jobs run, which is the point. Two named risks:
  - **Ru:** the committed build's alkylidene lies in the Ru–C7–C0 plane (item 1). If the relax still moves H40, the cause may be that orientation and not the substituent. The rule is unchanged: record, stop, hand back;
  - **Pt:** R14 part 1 §0 expects `falls_to_product` at a DFT-like level. That is a result, not a reason to change a setting.

## Mini-requirements

**Words used below:**
- **`<H>`:** `tests/data/metal/ru_22_form/H/`, the committed Ru gate fixture. **Never edited.**
- **`<r14>`:** `research/cores/v0.7.0/measure-r14/`.
- **`<c7me>`:** `<r14>ru-c7me/fixture/`, the substituted ends. **`<rc>`:** `<r14>ru-c7me/relax/`, the relax check's run directory. **`<4u>`:** `<r14>4u-pt-uma/pt_oa_sih/`, item 4u's run directory.
- **`measure`, `measure_report`, `make_metal_fixtures`, `band_guess`:** the committed tools under `research/cores/v0.7.0/tools/`, loaded by file path as `measure._load_tool` does (`compile` and `exec`, so no bytecode is written) and **never edited**.
- **Atom names** are 0-based indices in `<H>`'s atom order: C0 the olefin's CH2 terminus (β), C1 the olefin carbon that bonds Ru (α), Ru6, C7 the alkylidene carbon, H8 and H9 its hydrogens, C16 the NHC carbene carbon, S27, N29, H40 (on N29).

**Units** are the package's: Å, Hartree, Eh/Å. `FMAX_PHYSICAL` = 0.02 eV/Å = 7.34986e-4 Eh/Å.

**Why `measure-r14/`.** Slice 21's `test_measure.py::test_committed_runs` refuses any other tracked path under `research/cores/v0.7.0/measure/`, and slice 22 owns `measure-2r/`. A new sibling keeps both unchanged.

**Why the substituted fixture lives under `<r14>` and not in `<H>`.** Only what the substitution forces now changes. `<H>` is pinned by slice 08's frozen regeneration and golden tests and by the Phase G attempt-1 records, which name it by path and sha256. Placing the substituted ends as the gate's Ru item, in `tests/data/metal/`, is R14 part 3's job, and only after a PASS.

0. **The tools and their test, built and committed before either host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/build_ru_c7me.py`** (no arguments; no calculator) writes `<c7me>` by item 1's rule. `--out DIR` writes there instead (for the tests). It is deterministic: two runs give the same bytes.
   - **`research/cores/v0.7.0/tools/measure_r14.py`:**
     - `--item rc` runs the Ru relax check (item 2);
     - `--item 4u` runs Pt item 4 at UMA (item 3);
     - `--report` writes the report (item 6);
     - any other argument exits 2.
   - **`tests/unit/test_measure_r14.py`** (item 7).
   - **No edit** to `measure.py`, `measure_report.py`, `test_measure.py`, `measure_2r.py`, `test_measure_2r.py`, `make_metal_fixtures.py`, `test_metal_fixtures.py`, `band_guess.py` or `run_metal.py`. **Slice 21's and slice 22's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_2r.py`'s:**
     - **Refusal.** If the item's `run.json` exists, it prints `MEASURE <item> <rxn> REFUSED reason=exists` and exits 2, before constructing any calculator.
     - **Input check** (items 2 and 3) before anything is written. A failure prints `MEASURE <item> <rxn> INPUT reason=<…>` and exits 4. Nothing is written, and it is not an attempt.
     - **Record first.** It writes `run.json` (`mode="x"`) with `"status": "started"`, the command, the inputs and every setting, before the first calculator evaluation. It rewrites the same file with the results on every outcome. A started but unfinished `run.json` counts as the attempt and is never deleted.
     - **Counts:** the calculator is wrapped in `measure.Recorder` (unchanged). Per part it records `grad_calls`, `hess_calls`, `fd_gradient_runs` and `stage_wall_s`, as slice 22's subclass does.
     - **Exit codes:** 0 the run finished and was recorded, whatever it found; 1 it stopped on a calculator or coordinate error (still recorded); 2 refused or a bad argument; 4 the input check failed, or the calculator could not be constructed (item 3).
     - **The `MEASURE` line:** `measure._line`'s format, with item `rc` (rxn `ru_22_form_c7me`) or `4u` (rxn `pt_oa_sih`).
   - **Error text** passes through `measure.scrub`. **No committed file holds an absolute or home path**, including the UMA checkpoint's location.

1. **The substituted Ru ends (`build_ru_c7me.py`).** No calculator.
   - **The substituent: CHCH3, not CHPh.** TJ allowed either. CHCH3 is:
     - the smallest substituent TJ named ("a methyl or larger"), so it changes the item least: +3 atoms, 51 in all, against +10 for phenyl;
     - free of a ring-orientation choice and of conjugation with the Ru=C bond, which phenyl brings;
     - cheaper in every later gate gradient.

     **CHPh is not built or run here.** If CHCH3 fails, the next step is the advisor's (TJ: "If the proton still moves with the substituent, stop and row the advisor").
   - **Inputs:** `<H>/r_run.xyz`, `<H>/r_key.xyz`, `<H>/p_run.xyz` and `<H>/fixture.json`. Each sha256 is recorded in `<c7me>/fixture.json` under `inputs`.
   - **Indices are kept.** Atom 8 becomes the methyl carbon (C8). The three methyl hydrogens are appended as atoms 48, 49 and 50, in that order, in every end. Atoms 0–47 keep their indices, so C0, C1, Ru6, C7, N29 and H40 keep the names TJ and the advisor used. No other atom moves, except H9 in the product (below).
   - **The facts the stereo rule rests on** (resolver, from `<H>` at `83c772e`):

     | end | signed volume (Ru6 − C7)·[(C0 − C7) × (Hx − C7)], Å³ | H8–C0 | H9–C0 | H8–C16 | H9–C16 |
     |---|---|---|---|---|---|
     | `r_run` | H8 0.000, H9 0.000 | 3.375 | 2.099 | 4.629 | 4.629 |
     | `p_run` | H8 +2.539, H9 −2.539 | 2.128 | 2.128 | 2.676 | 3.762 |

     - **In the reactant, C7 is sp² and both its hydrogens lie in the Ru6–C7–C0 plane.** So the reactant does not fix C7's configuration; the product does.
     - **In the product,** C7's two tetrahedral positions are syn to the NHC (H8's, 2.676 Å from C16) and anti to it (H9's, 3.762 Å).
   - **The stereo rule: the methyl is anti to the NHC in the product.** C16 is identified by graph, not by index: the carbon bonded to Ru in `p_run`'s covalent graph other than C1 and C7. The reasons:
     - the NHC is the bulkiest group beside C7. At a C–C length, a syn methyl would sit closer to the NHC than the syn hydrogen's 2.68 Å;
     - the anti position is also the farther one from N29–H40 (H40 is 2.549 Å from the syn hydrogen and 3.527 Å from the anti one), so the methyl itself does not push on the proton whose move is being tested.

     **Only this diastereomer is built and run.** The syn one is not a fallback.
   - **Construction (lengths are construction lengths, `make_metal_fixtures.radius_sum`, as slice 08's builder uses):**
     - **Reactant ends** (`r_run`, and `r_key` from `<H>/r_key.xyz` by the same rule): C8 = C7 + `radius_sum("C","C")` · unit(H8 − C7). The methyl stays in the plane where H8 was, the side away from C0. H9 lies 2.10 Å from C0, so a methyl there would overlap C0.
     - **Product** (`p_run`): with the anti position `a` and the syn position `s` taken from `<H>/p_run.xyz` by the rule above, C8 = C7 + `radius_sum("C","C")` · unit(a − C7), and H9 moves to `s`.
     - **The methyl hydrogens** sit at C8 + `radius_sum("C","H")` · d_k, k = 0, 1, 2, with C7–C8–H = 109.47°, at azimuths φ + 120°·k about the C7→C8 axis `u`.
       - The azimuth reference is unit(u × ẑ), or unit(u × x̂) if |u_z| ≥ 0.9.
       - φ is the whole degree in 0–119 that maximises `make_metal_fixtures.clearance` of the three hydrogens against every other atom. The first maximum wins, with the builder's 1e-9 tie margin.
       - The prototype found φ = 92 for `r_run` and `r_key` and 88 for `p_run`, with clearances 1.519, 1.519 and 1.485. These are expectations, not asserted values.
     - **`p_key.xyz`** is a byte copy of the new `p_run.xyz`, as in `<H>`.
     - **XYZ format:** `make_metal_fixtures.xyz_text`, comment line `rxn=ru_22_form sub=H c7=CHCH3 charge=0 multiplicity=1`.
   - **`<c7me>/fixture.json`:** `rxn` `ru_22_form`, `sub` `H`, `c7` `CHCH3`, `charge` 0, `multiplicity` 1 (copied from `<H>/fixture.json`, with its `multiplicity_reason`), `active_atoms` and `eta2_atoms` as `<H>`'s, `command` `uv run python research/cores/v0.7.0/tools/build_ru_c7me.py`, `inputs` (path → sha256), `outputs` (each written `.xyz` name → sha256), and `stereo`: `{"rule": "methyl anti to the NHC in the product", "carbene": 16, "anti_from_h": 9, "syn_from_h": 8}`. The indices are recorded as found by the rule, not typed.
   - **Asserted by the builder** (a failure exits 1 and writes nothing):
     - every end's covalent graph is `<H>`'s with atom 8 relabelled C and the edges (8, 48), (8, 49), (8, 50) added, and no other change;
     - the run diff (`r_run` → `p_run`) bonds are exactly {(0, 7) forming, (0, 6) breaking}, and its keys equal `ru_22_form`'s `RUN_GOLDEN`;
     - the key diff (`r_key` → `p_key`) keys equal `ru_22_form`'s `KEY_GOLDEN`;
     - in `p_run` the signed volume (Ru6 − C7)·[(C0 − C7) × (C8 − C7)] has the sign of H9's in `<H>/p_run.xyz` (negative), and in `r_run` its magnitude is below 1e-6 Å³.

     The goldens are read as literal strings copied into the builder from `test_metal_fixtures.py` at `83c772e`, not imported.

2. **Item rc: the Ru relax check (one host job, GFN2).**
   - **What it reproduces.** The gate's end-point relax: `band_guess.run_band`'s loop (`band_guess.py:65-72`), with `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL)` on each of `<c7me>/r_run.xyz` and `<c7me>/p_run.xyz`, at charge 0 and multiplicity 1. No band and no route.
   - **Input check:** the two files' symbols are equal and have 51 atoms; atom 0 is C, 6 is Ru, 7 is C, 8 is C, 29 is N, 40 is H; N29–H40 is bonded in both starting ends; the sha256 of each input equals `<c7me>/fixture.json`'s `outputs` record (so a hand edit fails).
   - **The PASS rule, the advisor's, fixed in advance:**
     - **(a)** in each relaxed end, (29, 40) is an edge of `covalent_graph`;
     - **(b)** `diff_reactant_product(symbols, R_relaxed, P_relaxed)`'s bonds are exactly {(0, 7) forming, (0, 6) breaking}, nothing more.

     **`PASS`** iff (a) at both ends and (b). Otherwise **`FAIL:<reasons>`**, the failing conditions in this order joined by `+`: `proton_moved_r`, `proton_moved_p`, `diff`.
   - **Convergence is recorded, not a PASS condition.** The gate uses the same relax with the same 200-step limit. Phase G attempt 1's Ru relaxes both stopped on it (`ru_22_form/H/band/band.json`, `relax_grad_calls` 201 and 201, `relax_converged` false). If either end stops unconverged, the outcome keeps its verdict and the reading must say so.
   - **Recorded in `<rc>/run.json`:**
     - per end, `measure._relax_record` of the result (converged, stop reason, steps, rejected steps, trust radii, gradient max, energy, error);
     - per end, at the start and relaxed: the distances N29–H40, C7–H40, Ru6–H40, C0–C7, Ru6–C0, Ru6–C1 and C7–C8, and H40's nearest heavy atom with its distance;
     - per end, `graph_changes` of the relaxed end against its start (gained and lost edges);
     - the relaxed diff's bonds with atoms, action and key, and its keys;
     - `checks`: `{"n29_h40_r": bool, "n29_h40_p": bool, "diff_exact": bool}`, the `verdict`, `stages` (`relax_r`, `relax_p`) and the totals as in item 0.
   - **Geometries in `<rc>`:** `r_relaxed.xyz`, `p_relaxed.xyz`, `history.json`.
   - **Outcome field:** `PASS` or `FAIL:<reasons>`; `calculator_error` or `coordinate_error` on an error. The stop field is `<r stop>/<p stop>`.
   - **Every limit named (mission §6).** `settings` is recorded in `measure.settings_record`'s format. Every value is the package default, which is also what `band_guess.py` passes:
     - `XTBCliCalculator`: `measure.CALCULATOR` (`method="gfn2"`, `solvent=None`, `n_threads=1`, `binary=None`, `timeout_s=3600.0`), from `measure.make_calculator()`. Exact Hessians: none are taken;
     - `Molecule`, `Objective`: `measure._MOLECULE`, `measure._OBJECTIVE`;
     - `GeodesicInternals`: `measure._INTERNALS` (no actives);
     - `GeodesicMinimizer`: `measure._minimizer()`, that is `fmax=FMAX_PHYSICAL` (`required`), `max_steps=200`, `trust_radius=0.15` (`TRUST_RADIUS_MAX`; floor `TRUST_RADIUS_MIN` = 1e-10), `frozen_primitive_indices=()`, `initial_hessian="identity"`;
     - **at most 200 steps per end.**
   - **Bound:** ≤ 2 × 201 gradient runs. Attempt 1 took 402 in all for the 48-atom ends. At ≈ 0.4–1.5 s each for 51 atoms, that is **≈ 3–10 min**. The measured wall is recorded.

3. **Item 4u: Pt item 4 at UMA (one GPU host job).**
   - **The run is slice 21's `measure.item4`, called unchanged**, on `measure.Run(4, "pt_oa_sih", <4u>)` after `run.load()`. It uses the same start geometry (`tests/data/metal/pt_oa_sih/H/r_run.xyz`), Si–H set to `measure.SI_H_TARGET_ANG` = 1.700 Å, the frozen primitive (the declared Si–H bond, index 0 of `frozen.GeodesicInternals`' actives), and the same minimisers and `fmax`. Item 4's outcome rule applies unchanged: `stays`, `falls_to_product` or `other`. **Only the calculator differs.**
   - **The calculator:** `UMARuntimeCalculator(model_name="uma-s-1p2p1", task_name="omol", device="cuda", checkpoint=None)`, wrapped in `measure.Recorder`.
     - It is constructed **before** `run.json` is written. `CalculatorUnavailableError`, or any construction error, prints `MEASURE 4u pt_oa_sih INPUT reason=calculator_unavailable:<scrubbed text>` and exits 4. That is an environment failure, not an attempt.
     - **No `uma` entry is added to `cli.py`'s `CALCULATORS`.** The measurement constructs the adapter directly, so it does not need one.
   - **Input check:** `run.load()` succeeds; the symbols are `pt_oa_sih`'s 24 atoms; `fixture.json` `eta2_atoms` names an Si and an H.
   - **Recorded in `<4u>/run.json`:** `measure.item4`'s fields unchanged, plus:
     - `calculator`: `model_name`, `task_name`, the resolved `device`, `checkpoint_sha256` (sha256 of the file `uma_runtime._resolve("uma-s-1p2p1", None)` returns; its path is not recorded), `inference_settings` (`"high-precision"`, the module constant), and the installed `fairchem-core` and `torch` versions (from `importlib.metadata`);
     - `xtb_version: null`;
     - geometries `frozen.xyz` and `released.xyz`, and `history.json`, as item 4 writes them.
   - **Every limit named (mission §6).** `settings` is `measure.settings_record(4)` with its `XTBCliCalculator` entry replaced by an `UMARuntimeCalculator` entry, plus a `"4u"` block. Every other entry stays byte-equal to item 4's:
     - **`UMARuntimeCalculator`:** `model_name="uma-s-1p2p1"` (`default`), `task_name="omol"` (`default`), `device="cuda"` (`measurement`, why: "the level would run on the GPU in a gate; R14 part 1 section 1"), `checkpoint=None` (`default`: fairchem's Hugging Face cache, read with `local_files_only=True`). Module constants: `_INFERENCE_SETTINGS` = `high-precision`; `_FD_STEP_BOHR` = 0.005, unused because item 4 takes no Hessian;
     - **the `"4u"` block** labels the calculator `measurement`, with why: "TJ, 'A: UMA test first (Rec)' (advisor row qitem-20261209163548-f46381e3): item 4 at UMA uma-s-1p2p1 (omol) in place of GFN2; every other setting is item 4's";
     - **from item 4, unchanged:** `frozen.GeodesicMinimizer` and `release.GeodesicMinimizer` (each `fmax=FMAX_PHYSICAL`, `max_steps=200`, `trust_radius=0.15`, `initial_hessian="identity"`; frozen indices `[0]` and `()`), and their `GeodesicInternals`, as `settings_record(4)` lists them;
     - **at most 200 steps per stage; no Hessian.**
   - **Bound:** ≤ 2 × 201 gradients. GFN2 item 4 took 117. At ≈ 0.05–0.3 s per gradient on the GPU, plus 10–30 s of model load, that is **≈ 1–3 min**.
   - **The environment: a user install outside the repository** (ADR-0002: fairchem-core is never a TS dependency), made once by the builder before the job:
     ```sh
     uv venv --python 3.12 "$HOME/.hacf/ts-hacf/venvs/uma"
     uv pip install --python "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" "fairchem-core==2.26.0" .
     ```
     The second command runs from the project root at `<tools>`, which installs TS's own package non-editable.
     - **Licence check (rule 9), before the job.** Read only the `License` and classifier fields of `fairchem_core-2.26.0.dist-info/METADATA` and `torch-*.dist-info/METADATA` in that venv. Proceed only if fairchem-core is MIT and torch is BSD-3-Clause, and record both in `PROOF.md` with the version and date.
     - **Other packages** in that venv are installed and used, never read or vendored, under TJ's user-install OK. The weights are the cached `uma-s-1p2p1.pt`; nothing is downloaded at run time (`HF_HUB_OFFLINE=1`).
     - **If the install fails or CUDA is unavailable** in that venv, stop and hand back with the error. Do not switch to `device="cpu"` or to another environment, and do not use eta's venv.

4. **The host jobs: two, one attempt each,** after `<tools>`, from the project root, in either order:
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r14-ru-relax-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r14-ru-relax --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r14.py --item rc > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"

   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r14-pt-uma-$(date -u +%Y%m%dT%H%M%SZ).log"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r14-pt-uma --gpu --ram-mb 8192 --wait-s 21600 -- env OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" -I research/cores/v0.7.0/tools/measure_r14.py --item 4u > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** is not an attempt either. Stop and hand back; do not edit anything to make it pass.
   - **Any other exit** is the run's result and is recorded.

5. **One attempt each; the outcome rules are fixed now.**
   - **Ru `PASS`:** recorded. The substituted ends may become the Ru gate item in R14 part 3; this slice does not place them.
   - **Ru `FAIL`, or an error:** recorded, then **stop**. No CHPh, no other diastereomer, no rotated alkylidene, no setting change. TJ: "If the proton still moves with the substituent, stop and row the advisor."
   - **Pt `stays`:** recorded. The Pt item may use UMA in the second Phase G, wired in R14 part 3.
   - **Pt `falls_to_product`, `other`, or an error:** recorded, then **stop**. No other level, setting or start geometry; the question goes back to TJ (change the reaction or drop Pt).
   - **Either way:** nothing is retried, resumed, deleted, re-run or tuned after a result. A run directory, once written, is never deleted or edited.

6. **The report: `measure_r14.py --report`** writes `<r14>MEASURE_R14.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r14 -->` and `<!-- END GENERATED: measure-r14 -->` and is byte-deterministic:
     - per item, `rc` then `4u`, its `MEASURE` line, then every result field as `key=value` through `measure_report._fields` unchanged;
     - `MEASURE <item> missing` for an item whose `run.json` is absent or not `finished`.
   - **Exit:** 0 when both runs are present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R14 checks: Ru C7 methyl relax and Pt item 4 at UMA (not gate attempts)` with the two markers.
   - **The reading,** written by the builder below the block, states each result and then, by these rules fixed in advance:
     - **rc `PASS`:** H40 stays on N29 at both ends and the diff is the intended one. Name each end's convergence; if one stopped on `max_steps`, say the geometry was not a converged minimum and quote its last gradient max;
     - **rc `FAIL`:** name each failing condition, where H40 went (its nearest heavy atom and distance), and the extra or missing diff bonds. Say plainly that the check failed with the substituent. Note that the in-plane alkylidene (item 1) is an untested alternative cause, stated as a question for TJ, not a fix;
     - **4u:** the outcome, Si–H at the set, frozen and released points, and the released-versus-`r_run` and released-versus-`p_run` graph changes. Compare with GFN2 item 4 (`measure/4-pt-frozen/pt_oa_sih/run.json`: `falls_to_product`, Si–H 2.69 Å released);
     - **every claim** carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

7. **Tests: `tests/unit/test_measure_r14.py`,** with `no_network`, `guard_home` and `tmp_path`, with no GFN2 and no UMA. The calculators are stubs or monkeypatched constructors.
   - `test_c7me_regenerates`: `build_ru_c7me.py --out <tmp>` gives bytes equal to the committed `<c7me>` files, twice.
   - `test_c7me_graphs`: item 1's four assertions on the committed files, against the literal golden strings.
   - `test_c7me_indices_kept`: atoms 0–47 have `<H>`'s symbols except atom 8 (C). Every atom other than 8 (both ends) and 9 (`p_run` only), and the appended 48–50, has `<H>`'s coordinates. The three appended atoms are H.
   - `test_c7me_stereo`: in `p_run`, C8 is farther from the carbene carbon than H9, and the signed volume is negative; in `r_run`, its magnitude is below 1e-6.
   - `test_refuses_existing`: for each item, an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_input_check_rc`: a swapped element, a broken N29–H40 bond in a start, and an input whose sha256 differs from the record each give exit 4 with nothing written.
   - `test_rc_verdicts`: the relax is replaced by a spy that returns given geometries. It covers four cases: PASS; H40 on C7 in R (`FAIL:proton_moved_r`); H40 on Ru in P (`FAIL:proton_moved_p`); an extra forming bond (`FAIL:diff`). Each writes every field of item 2 with `status: finished`. An unconverged end keeps the verdict, with `converged: false` recorded.
   - `test_4u_calculator_unavailable`: a constructor raising `CalculatorUnavailableError` gives exit 4, the `INPUT reason=calculator_unavailable` line and nothing written.
   - `test_4u_settings`: `settings` equals `measure.settings_record(4)` with only the calculator entry replaced, plus the `"4u"` block. The `calculator` record holds no path, and `checkpoint_sha256` is a 64-hex string (stubbed).
   - `test_4u_runs_item4_unchanged`: with a stub calculator, the driver calls `measure.item4` (a spy) once, with a `Run` of item 4 on `pt_oa_sih` and `<4u>` as its directory.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE <item> missing` and exit 1.
   - `test_frozen_tools_unchanged`: `measure.py`, `measure_report.py`, `test_measure.py`, `measure_2r.py`, `test_measure_2r.py`, `make_metal_fixtures.py`, `test_metal_fixtures.py`, `band_guess.py` and `run_metal.py` have the blob ids they have at `83c772e`.
   - `test_committed_runs`: each tracked `run.json` under `<r14>` has `status: finished` and its item. No tracked file under `<r14>` holds a home path or a checkpoint path. At `<tools>`, with no run committed, it holds vacuously and says so in its docstring.

8. **Committed,** each by explicit path:
   - at `<tools>`: `build_ru_c7me.py`, `measure_r14.py`, `test_measure_r14.py`, and `<c7me>`'s six files;
   - after the jobs: each run directory's `run.json`, `history.json` and geometries (`<rc>`: `r_relaxed.xyz`, `p_relaxed.xyz`; `<4u>`: `frozen.xyz`, `released.xyz`), and `MEASURE_R14.md`.

   Nothing else a run wrote is committed. The venv is never committed.

9. **Hand-back** to the lead (rows `qitem-20261209163551-61830bb1` and `qitem-20261209163607-9da83a0f`'s execute row):
   - both `MEASURE` lines, verbatim;
   - for rc: the verdict, the checks, each end's convergence and H40's nearest atom;
   - for 4u: the outcome, the Si–H distances, the device, the checkpoint sha256, and the fairchem-core and torch versions;
   - the licence-check record;
   - the reading's summary;
   - the `<tools>` sha, the final sha and both log paths.

   The lead rows the advisor with each result. Nothing in this slice places the Ru fixture in the gate, wires UMA into the gate, or starts a Phase G.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD).
- [x] Write `build_ru_c7me.py`, `measure_r14.py` and `tests/unit/test_measure_r14.py`, tests first. Run `build_ru_c7me.py`, then `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [x] Commit the three tools and `<c7me>` alone, by explicit path: that is `<tools>`. No host job before this commit.
- [x] Make the UMA venv (item 3), read and record the two licences, then submit the two host jobs (item 4) and log each exit.
- [x] Run `measure_r14.py --report`, then write the reading under the block.
- [x] Commit the run files and `MEASURE_R14.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/` (including `cli.py`'s `CALCULATORS`), `tools/`, or any file named in item 0's "No edit" list. **DO NOT** edit anything under `research/cores/v0.7.0/measure/` or `measure-2r/`.
- **DO NOT** edit `tests/data/` (including `<H>` and every other Ru substituent), the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any shipped table, or `R14_pt_level_proposal.md`.
- **DO NOT** treat either run as a gate attempt, start a Phase G, place the substituted ends in the gate, or wire UMA into `run_metal.py` (R14 part 3).
- **DO NOT** build or run CHPh, the syn diastereomer, a rotated alkylidene, or any other Ru variant. **DO NOT** run 4u at any level other than `uma-s-1p2p1` (`omol`), on any device other than `cuda`, or from any start other than item 4's.
- **DO NOT** change any setting from item 2's and item 3's tables. **DO NOT** pass `--max-grad-calls`.
- **DO NOT** retry, resume, delete or re-run a recorded run, or change a setting after a result. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run GFN2 or UMA outside the host queue, or at a charge or multiplicity other than the fixture's.
- **DO NOT** add fairchem-core, torch or any UMA package to `pyproject.toml` or `uv.lock`; **DO NOT** run `uv sync` with an extra; **DO NOT** use eta's venv or write anything under `~/PROJECTS/eta-rxncat`.
- **DO NOT** read third-party code (rule 9): the venv's packages are installed and used; only the two licence fields are read.
- **DO NOT** write an absolute or home path, or the checkpoint's location, into a committed file, or write bytecode under `research/cores`.
- **DO NOT** read the Ru held-out geometry files to design or check the substitution.

## Proof contract

- [ ] `<tools>` (the three tools and `<c7me>`) is committed before either host job's log is opened.
- [ ] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` PASSES every item 7 test and every slice 08, 21 and 22 test, unchanged.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/build_ru_c7me.py --out <tmp>` then `diff -r <tmp> research/cores/v0.7.0/measure-r14/ru-c7me/fixture` exits 0.
- [ ] Two host-job exits are recorded with their log paths, neither `75` nor `4` at the end. Or, for 4u, an exit-4 or install hand-back with the error, and no attempt.
- [ ] `PROOF.md` records the fairchem-core and torch licence reads (package, version, licence field, where read, date).
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r14.py --report; echo $?` prints both `MEASURE` lines and exits 0 (or 1 with `MEASURE 4u missing` if 4u could not run, said so in the hand-back).
- [ ] `<rc>/run.json` has `status: finished`, both relax records, `checks` and `verdict`. `<4u>/run.json` has `status: finished`, item 4's fields, `calculator` with `checkpoint_sha256`, and the settings of item 3 (`::test_committed_runs`, `::test_4u_settings`).
- [ ] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form missions/release-0.7.0/R14_pt_level_proposal.md` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/build_ru_c7me.py`, `research/cores/v0.7.0/tools/measure_r14.py`, `tests/unit/test_measure_r14.py`;
  - paths under `research/cores/v0.7.0/measure-r14/`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:**
  - `git rev-list --objects <Start>..HEAD | grep -E 'tests/data/heldout/ru/TS_(cis|trans)'; echo "guard path exit: $?"` prints nothing and `exit: 1`;
  - §5.16 step 7's blob-id line, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+|\.cache/fairchem' HEAD -- research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/measure_r14.py tests/unit/test_measure_r14.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [ ] The hand-back quotes both `MEASURE` lines verbatim.

## Source material

- Mission §2.1, §2.4 R13 and R14; §5.10 (`ru_22_form`, `pt_oa_sih`); §5.12; §5.16 step 7; §5.17; §6 (the limits rule).
- TJ, Ru: advisor row `qitem-20261209163513-1c824bdfd4ec4ade`; the lead's row `qitem-20261209163551-61830bb1`.
- TJ, Pt and the licence OK: advisor row `qitem-20261209163548-f46381e3`; the lead's row `qitem-20261209163607-9da83a0f`; `missions/release-0.7.0/R14_pt_level_proposal.md` @ `83c772e` §1 and §3.
- The Ru fixture `tests/data/metal/ru_22_form/H/` and its builder `make_metal_fixtures.build_ru_22_form` (`:471-540`); the Phase G Ru ends `research/cores/v0.7.0/ru_22_form/H/band/{r_relaxed,p_relaxed}.xyz` and `band.json`; `tests/unit/test_metal_fixtures.py` (`KEY_GOLDEN`, `RUN_GOLDEN`, `:117-169`).
- Slice 21's tools at `83c772e`: `measure.py` (`CALCULATOR`, `_MOLECULE`, `_OBJECTIVE`, `_INTERNALS`, `_minimizer`, `SETTINGS[4]`, `settings_record`, `Run`, `Recorder`, `item4`, `_relax_record`, `scrub`, `_line`, `_load_tool`, `make_calculator`) and `measure_report.py` (`_fields`); GFN2 item 4's record `research/cores/v0.7.0/measure/4-pt-frozen/pt_oa_sih/run.json`. Slice 22's `measure_2r.py`, as the driver pattern.
- `band_guess.py:48-78` (the gate's end-point relax); `src/eta_tsopt/opt/minimize.py:219-256` (`GeodesicMinimizer` defaults); `src/eta_tsopt/calculators/uma_runtime.py` (`UMARuntimeCalculator`, `_resolve`, `_INFERENCE_SETTINGS`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R14 part 2, spec-only): TJ's Ru substitution (CHCH3, methyl anti to the NHC) with the advisor's GFN2 relax check, and TJ's Pt item 4 at UMA. Two host jobs; no `src/` edit, no fixture under `tests/data/` changed, no gate attempt.

## Dependencies

- OPR.0.7.0.21 (21-phase-g-measurements): `measure.py` and `measure_report.py`, imported unchanged; item 4's code and its GFN2 record.
- OPR.0.7.0.23 (23-route-wiring): audited; this slice follows it on the build order, so the ledger has one writer.
