---
id: OPR.0.7.0.32
slice: 32-r23-ru-ch3-mode-character
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-11 against scaffold (hyper_scope slice create)"
created: "2026-12-11"
intent: "Recompute slice 31's UMA finite-difference Hessian once at its committed relaxed Ru CH3 product (no relax, same calculator, pins and charge/multiplicity, part of the frequency check TJ authorized), confirm it reproduces slice 31's frequencies within 1.0 cm-1, and judge TJ's condition on every soft mode in [-50, 0): PASS only if its Cartesian overlap with the Ru6-H3 and Ru6-C0 stretches is below 0.30, with its five largest-moving atoms reported, and a FAIL stops and goes to the advisor with no other Ru run."
depends_on: [OPR.0.7.0.31]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/measure_r23.py, tests/unit/test_measure_r23.py, "research/cores/v0.7.0/measure-r23/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R23 check: the character of the Ru CH3 product's soft mode at UMA (part of TJ's frequency check, not a new Ru run)

## Intent

Slice 31 gave `PASS` (audited at `d80d878`): the UMA relax converged, the graph is exactly E, `n_imaginary` is 0, and **one soft mode lies at −17.89 cm⁻¹**. Its `run.json` holds the frequencies only, with no eigenvectors and no Hessian, so the mode cannot be characterised from the record.

- **TJ, verbatim** (relay row `qitem-20261211003100-dad9c49d`, answering `qitem-20261210230253-02a1d229e51125f4`): **"A: fail below −50 (Rec)"**. Any frequency in [−50, 0) is recorded and named, not failed.
- **The condition attached to the option TJ accepted:** for each such mode, show it is a rotor or ligand twist, **not motion along Ru···H3 / Ru···C0**; give its largest-moving atoms, or its overlap with the Ru···H3 stretch, on the reading. **A small negative mode along the agostic contact fails the check.**
- **This slice is that condition, and so part of the frequency check TJ authorized** ("E + UMA": a UMA relax, **then a frequency check**). It is not a new Ru run: no relax, no new start, level, charge, spin or setting. It recomputes the one UMA finite-difference Hessian at slice 31's committed relaxed geometry, because the vectors were not stored, and reads the soft mode's vector.
- **Slice 31 stays closed.** Its `PASS` and its records are not edited. Its "no second Hessian without TJ" binds slice 31; TJ's acceptance of option A with the mode-character condition is the word for this recompute (mission §2.4 R23).

**A measurement, not a gate attempt.** No `src/` file, gate rule, committed `tests/data` fixture, default or audited record changes. One attempt, never retried.

Inputs: mission `release-0.7.0` §2.4 R22 and R23, §5.12 and §6 (the limits rule). Slice 31 (`31-r22-ru-ch3-uma-check`, audited), whose driver, records and geometry this slice reuses unchanged.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:** the geometry (a committed file, by sha256), the calculator and its record (equal to slice 31's), the reference frequencies (slice 31's `run.json`, by sha256), the reproduction tolerance, the projection, the two contact stretches, the threshold, the reported atoms, the PASS rule, and what happens on each result.
- **Checked by the resolver at `d80d878`,** reading committed files only, with no calculator:
  - slice 31's `run.json` (sha256 `6ce8cecdfbbc3527daf00aeeab982fbfd74e91bfab2bb20bcaea5cef0de1e979`): `verdict` `PASS`; `freq.n_modes` 141, `n_imaginary` 0, `soft_negative_cm1` `[-17.892698639587145]`, `lowest_cm1` starting −17.89, 15.22, 24.34; `hessian_method` `finite_difference`; `eta_tsopt_tree_sha256` `7a83c872c7f305e700cc34a6e4a10dc06b9887fcc5ea7ed638a53ef5ef8ffa74`; `calculator` device `cuda`, checkpoint sha256 `b2673b85…d5ce`, fairchem-core 2.26.0, torch 2.13.0, `high-precision`. `freq` has no vectors;
  - `p_uma_relaxed.xyz` sha256 `e27d9898b402c67400b7651dd08a02b7baf6285a57deb0113bc85454f1560b6e`; its relaxed Ru6–H3 1.787 Å, Ru6–C0 2.303 Å (`relax.contacts.relaxed`);
  - `git diff --stat f92fc5b d80d878 -- src/` is empty: `src/` has not changed since slice 31's `<tools>`, so the install check can hold with the same tree sha256.
- **Below 10:** the result is unknown until the Hessian is recomputed. Named risks, measured and not avoided:
  - the GPU FD Hessian may not reproduce slice 31's to the tolerance (item 3). That stops the slice, and nothing is tuned;
  - the soft mode may be partly along the agostic contact. Item 4's rule judges it, and every number is recorded whatever the verdict.

## Mini-requirements

**Words used below:**
- **`<r22>`:** `research/cores/v0.7.0/measure-r22/`, slice 31's. **Never edited.**
- **`<r23>`:** `research/cores/v0.7.0/measure-r23/`. The run directory is `<r23>ru-ch3-mode/`.
- **The geometry:** `<r22>ru-ch3-uma/p_uma_relaxed.xyz`, sha256 `e27d9898b402c67400b7651dd08a02b7baf6285a57deb0113bc85454f1560b6e`.
- **The reference:** `<r22>ru-ch3-uma/run.json`, sha256 `6ce8cecdfbbc3527daf00aeeab982fbfd74e91bfab2bb20bcaea5cef0de1e979`.
- **`p_run` and `fixture.json`:** slice 31's, at `measure_r22.SHA256`'s literals.
- **The tools:** `measure`, `measure_report`, `measure_r14`, `measure_r21` and `measure_r22`, the committed tools under `research/cores/v0.7.0/tools/`. Loaded by file path (`compile` and `exec`, no bytecode, as `measure_r22._load`) and **never edited**. Loading `measure_r22` loads the others.
- **Atom names** are slice 30's: C0 and C1 (H2, H3 on C0), Ru6, C7, N29, H40.
- **The contacts:** Ru6–H3 = (6, 3) and Ru6–C0 = (6, 0).

**Units:** Å, Hartree, Eh/Å², amu; frequencies in cm⁻¹.

0. **The tools and their test, committed before the host job.** Their commit's sha is `<tools>` in `PROOF.md`; from it on they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/measure_r23.py`:** `--item me-mode` runs the check (items 2–4); `--report` writes the report (item 7); any other argument exits 2.
   - **`tests/unit/test_measure_r23.py`** (item 8).
   - **No edit to** `measure.py`, `measure_report.py`, `measure_2r.py`, `measure_r14.py`, `measure_r19.py`, `measure_r21.py`, `measure_r22.py`, `build_ru_alkyl.py`, `build_ru_c7me.py`, `build_ru_chph.py`, `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py`, or their tests (`test_measure.py`, `test_measure_2r.py`, `test_measure_r14.py`, `test_measure_r19.py`, `test_measure_r21.py`, `test_measure_r22.py`, `test_metal_fixtures.py`). **Slices 08, 21, 22, 24, 29, 30 and 31's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_r22.run_me_uma`'s:**
     - **Refusal.** If `<r23>ru-ch3-mode/run.json` exists, print `MEASURE me-mode ru_ins_ch3 REFUSED reason=exists` and exit 2, before any calculator is built.
     - **Input check** (item 1), before anything is written. A failure prints `MEASURE me-mode ru_ins_ch3 INPUT reason=<…>` (through `measure.scrub`) and exits 4. Nothing is written; it is not an attempt.
     - **Record first, every outcome:** `measure_r14._run`, called unchanged, with `stage_stops=False`.
     - **Header:** `measure._header(run, settings_r23(), None)`, plus `item` `"me-mode"`; `command` `["python", "research/cores/v0.7.0/tools/measure_r23.py", "--item", "me-mode"]`; `status` `"started"`; `inputs` (the five files and their sha256); `electronic_state` (slice 31's, copied from the reference); `calculator` (`measure_r14.calculator_record`, unchanged); `eta_tsopt_tree_sha256`; `reference` `{"run": <the reference path>, "sha256": <its sha256>, "verdict": "PASS"}`; `condition`, the text: `"TJ, 'A: fail below -50 (Rec)' (relay row qitem-20261211003100-dad9c49d): each frequency in [-50, 0) is shown to be a rotor or ligand twist, not motion along Ru6...H3 / Ru6...C0; a soft mode along the agostic contact fails the check"`.
     - **Exit codes:** 0 when the run finished and was recorded, whatever it found; 1 on a calculator or coordinate error (still recorded); 2 refused or a bad argument; 4 the input check failed.
     - **The `MEASURE` line:** `measure._line`'s format.
   - **No committed file holds an absolute or home path.**

1. **Input check** (each failure is `INPUT reason=<…>`, exit 4):
   - the geometry's and the reference's sha256 equal the literals above, and `p_run`'s and `fixture.json`'s equal `measure_r22.SHA256`'s (`reason=sha256:<file>`);
   - 49 atoms with `measure_r22.ELEMENTS` (`reason=atom <i>`);
   - the geometry's `covalent_graph` equals `measure_r22.expected_graph(symbols, p_run)` (`reason=graph`);
   - the reference's `status` is `finished`, `verdict` `PASS`, `freq.n_modes` 141 and `freq.hessian_method` `finite_difference` (`reason=reference`);
   - fairchem-core `2.26.0` and torch `2.13.*` (`measure_r22`'s check; `reason=version:<pkg>`);
   - `measure_r22.install_check()` passes (`reason=stale_install`) **and** returns the reference's `eta_tsopt_tree_sha256` (`reason=tree_changed`): the same TS code as slice 31;
   - building `UMARuntimeCalculator(model_name="uma-s-1p2p1", task_name="omol", device="cuda", checkpoint=None)` succeeds (`reason=calculator_unavailable:<error>`), and `measure_r14.calculator_record(calculator)` equals the reference's `calculator` exactly (`reason=calculator_differs`).

   After the check, `run.meta` is `{"charge": 1, "multiplicity": 1}` (`measure_r21.CHARGE`, `MULTIPLICITY`). The driver registers `measure.SETTINGS["me-mode"] = measure.SETTINGS["rc"]`, as `measure_r22` does for `me-uma`.

2. **The recompute (one GPU host job): `measure_mode(run, calculator, x)`.** No relax.
   - **Part `freq`:** one evaluation, `run.objective(calculator, x).at(x, hessian=True)`, at the geometry exactly as read. Recorded: `hessian_method` (`objective.last_hessian_method`; it must be `finite_difference`, else the outcome is `FAIL:hessian_method`), and `gradient_max` at `x` (for comparison with slice 31's `relax.gradient_max`, 0.00067; not judged).
   - **The modes: `modes(x, hessian, masses)`** does `measure_r22.frequencies`' algebra with `np.linalg.eigh` in place of `eigvalsh`: masses `measure_r22.masses_of`; `W = M^-1/2 H M^-1/2`; `Q` the complement of `rigid_mode_basis(x, masses, "auto")` (the same `np.linalg.qr(..., mode="complete")`); `values, vectors = eigh(Q.T W Q)`; frequencies `sign(λ)·sqrt(|λ|)·CM1_PER_SQRT_EH_ANG2_AMU`, ascending.
     - **Mass-weighted mode** `q_k = Q v_k` (unit norm). **Cartesian displacement** `d_k = M^-1/2 q_k`, scaled to unit Euclidean norm, with its sign fixed so the component of largest absolute value is positive.
     - A test proves its frequencies equal `measure_r22.frequencies` and `IRCVerifier._frequencies` to 1e-9 (item 8).
   - **Recorded under `freq`:** `measure_r22.freq_record(nu, hessian_method, True)`, unchanged, so `n_modes`, `frequencies_cm1`, `lowest_cm1`, `n_imaginary`, `soft_negative_cm1` read as slice 31's do. `at_stationary_point` is `True` because slice 31's relax converged at this geometry.
   - **Bound:** 1 Hessian, 6N = 294 force evaluations, 0 relax steps; about 1–3 min on this GPU (slice 31's whole check, 82 steps plus one Hessian, took 169 s). The measured wall is recorded.

3. **Reproduction (stated before the run).** The recomputed spectrum must be the one slice 31 judged:
   - `n_modes` equal (141); `n_imaginary` equal (0); `len(soft_negative_cm1)` equal (1);
   - **every** frequency within **1.0 cm⁻¹** of slice 31's, mode by mode in ascending order: `max_abs_dev_cm1 = max_k |ν_k − ν_k^31| ≤ 1.0`.
   - **Why 1.0 cm⁻¹:** the same geometry, code, checkpoint, device and FD step should give the same Hessian up to GPU arithmetic order; 1.0 cm⁻¹ is far below the 32 cm⁻¹ between the soft mode and the cutoff and below the 33 cm⁻¹ gap to the next mode (15.22), so a pass leaves the soft mode identified without doubt.
   - **Recorded under `reproduction`:** `max_abs_dev_cm1`, `soft_dev_cm1` (the soft mode's own deviation), `n_modes`, `n_imaginary`, `n_soft` (each as `[recomputed, slice 31]`), `tolerance_cm1` 1.0, `reproduced` (bool).
   - **Not reproduced** means this Hessian is not the one slice 31 judged, so its vectors cannot speak for slice 31's soft mode. The verdict is `FAIL:not_reproduced`; item 4's numbers are still computed and recorded for the soft modes of the recomputed spectrum, labelled `judged: false`. **Stop: the lead is rowed** (item 6). No second recompute.

4. **The mode-character check (TJ's condition), for every recomputed frequency in [−50, 0).**
   - **The projection: Cartesian.** For a contact (a, b), the unit stretch vector `ŝ_ab` is the 3N vector with `−u` on atom a and `+u` on atom b, `u = (x_b − x_a)/|x_b − x_a|`, divided by √2. The **overlap** is `|d_k · ŝ_ab|` (the cosine between the mode's Cartesian displacement and the pure stretch).
     - **Why Cartesian:** the question is whether the mode changes the Ru···H3 or Ru···C0 distance; `d_k · ŝ_ab · √2` is exactly the rate of change of that distance per unit Cartesian displacement along the mode. Mass weighting would down-weight Ru against H and is reported, not judged.
     - **Scale:** a mode that moves only H3, all of it along Ru→H3, has overlap 1/√2 = 0.707; a pure two-atom stretch has 1.0; a random direction in 3N = 147 dimensions has about 1/√147 = 0.08.
   - **"Along the agostic contact"** means overlap **≥ 0.30** with Ru6–H3 **or** with Ru6–C0 (H3 carrying at least 18 % of the mode's squared amplitude along the Ru→H3 axis, or the equivalent mix). Below 0.30 on both, the mode is not along the contact.
   - **Recorded per soft mode, under `character`:** `freq_cm1`; `overlap` for (6, 3) and (6, 0) (judged); for information only, not judged: `overlap` for C0–H3 (0, 3), Ru6–C1 (6, 1) and C0–C7 (0, 7), and `overlap_mass_weighted` for (6, 3) and (6, 0) (`|q_k · ĝ|`, `ĝ` = `M^-1/2 ŝ` normalised); `top_atoms`: the 5 atoms of largest `|d_k,a|²`, each `[index, element, share]` (share = `|d_k,a|²`, so all 49 sum to 1), descending; `share_ru6_c0_h3` (the sum of the three atoms' shares); `along_contact` (bool); `judged` (true unless item 3 failed).
   - **The verdict (`verdict_mode`):** **`PASS`** iff reproduced (item 3), the Hessian is finite-difference, and no soft mode is along the contact. Otherwise **`FAIL:<reasons>`** joined by `+`, in this order: `hessian_method`, `not_reproduced`, `along_contact`. `checks` is `{"finite_difference", "reproduced", "not_along_contact"}`. No soft mode in the recomputed spectrum with item 3 passing cannot happen (item 3 requires one).
   - **No tuning:** the threshold, the tolerance, the contacts and the projection are fixed here. The builder does not choose among them after the run.

5. **The host job: one, one attempt,** after `<tools>`, from the project root.
   - **The venv:** slice 31 refreshed TS there from its `<tools>`, and `src/` has not changed since, so no refresh is planned. The driver's install check refuses a stale copy. If the job exits 4 with `stale_install`, refresh TS once with slice 31's command from the `<tools>` checkout, `uv pip install --python "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" --reinstall --no-deps .`, then submit again (exit 4 is not an attempt). Nothing else is installed, upgraded or removed.
   - **The job:**
     ```sh
     LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r23-ru-ch3-mode-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
     python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r23-ru-ch3-mode --gpu --ram-mb 8192 --wait-s 21600 -- env OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" -I research/cores/v0.7.0/tools/measure_r23.py --item me-mode > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
     ```
   - **`exit: 75`** (host busy) is not an attempt: run it again. **Exit 4** is not an attempt: stop and hand back with the reason, except the one `stale_install` refresh above. `tree_changed` or `calculator_differs` stops the slice: do not edit, switch device, venv or checkpoint.
   - **Any other exit** is the run's result and is recorded.

6. **One attempt; the outcome rules are fixed now.**
   - **`PASS`:** recorded. The lead rows the advisor with the reading's mode-character line. R14 part 3 (the second Phase G) may then be compiled with `ru_ins_ch3` as the Ru item under the ruling (mission §5.12).
   - **`FAIL:along_contact`:** the check fails, per TJ's condition. Recorded, then **stop**; the lead rows the advisor. **No other Ru run** without TJ.
   - **`FAIL:not_reproduced`, `FAIL:hessian_method` or an error:** recorded, then **stop**; the builder hands back to the lead, who rows the advisor. No second recompute, no other device or setting.
   - **Never, without TJ:** a relax, another start, conformer, charge, multiplicity, level, device, step, cutoff, threshold or tolerance, an R-end run, or a second Hessian.
   - **Either way:** nothing is retried, resumed, deleted or tuned after a result. A run directory, once written, is never deleted or edited.

7. **The report: `measure_r23.py --report`** writes `<r23>MEASURE_R23.md`.
   - **The generated block** between `<!-- BEGIN GENERATED: measure-r23 -->` and `<!-- END GENERATED: measure-r23 -->` is byte-deterministic: the `MEASURE` line, then every result field as `key=value` through `measure_report._fields`, unchanged, except `freq.frequencies_cm1`, written as its count (the list stays in `run.json`). `MEASURE me-mode missing` when `run.json` is absent or not `finished`.
   - **Exit:** 0 when the run is present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R23 check: the character of the Ru CH3 product's soft mode at UMA (not a gate attempt)` with the two markers.
   - **The reading,** written by the builder below the block, states:
     - the verdict and each check; the reproduction (max and soft-mode deviation);
     - **the mode-character line, one per soft mode:** `soft mode <ν> cm-1: overlap Ru6-H3 <o>, Ru6-C0 <o> (threshold 0.30); top atoms <i El share, …>; <not along the agostic contact | ALONG the agostic contact>`;
     - what the top atoms are (the group they belong to, by connectivity in `p_uma_relaxed.xyz`: for example a phosphine methyl, the C7 methyl, a ring) and whether the motion reads as a rotor or ligand twist;
     - the information-only overlaps (C0–H3, Ru6–C1, C0–C7, mass-weighted);
     - on `FAIL`, each failing condition, and that it goes to the advisor, not to a fix.

     Every claim carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

8. **Tests: `tests/unit/test_measure_r23.py`,** with `no_network`, `guard_home` and `tmp_path`, and no UMA and no GFN2. The calculator is a stub or a monkeypatched constructor (slice 31's field note: a stub Hessian must be exactly symmetric and carry `hessian_method` and `hessian_max_asymmetry`).
   - `test_inputs_committed`: the geometry's and the reference's sha256 equal the literals; the geometry's graph equals E; the reference reads `PASS` with one soft frequency.
   - `test_refuses_existing`: an existing `run.json` gives exit 2 and stays byte-identical; no calculator is built.
   - `test_input_check`: each gives exit 4 with nothing written: the geometry's sha256 changed; the reference's sha256 changed; a stale install; a tree sha256 other than the reference's; a calculator record differing in one field; a fairchem-core version other than 2.26.0; a constructor that raises.
   - `test_modes_match`: on a small stub system with a given symmetric Hessian, `modes`' frequencies equal `measure_r22.frequencies` and `IRCVerifier(..., mode="frequencies")._frequencies(x, H, masses).frequencies_cm1` to 1e-9; each `q_k` is unit and orthogonal to the rigid basis; each `d_k` is unit with its largest component positive.
   - `test_overlap`: on a stub geometry, a displacement that is the pure (6, 3) stretch gives overlap 1.0; H3 alone moving along Ru6→H3 gives 0.707; H3 moving perpendicular to Ru6–H3 gives 0.0; `top_atoms` and shares sum to 1.
   - `test_reproduction`: a spectrum equal to the reference passes; one shifted by 1.5 cm⁻¹ in any one mode, a second soft mode, or an extra mode below −50 gives `FAIL:not_reproduced`, with `character` recorded and `judged: false`.
   - `test_verdicts`: the Hessian is a spy built from chosen modes on the committed geometry's masses: a soft mode that is a twist of atoms far from Ru6 (overlaps < 0.30) gives `PASS`; one with overlap 0.35 with Ru6–H3 gives `FAIL:along_contact`; one with overlap 0.35 with Ru6–C0 gives `FAIL:along_contact`; a non-FD `hessian_method` gives `FAIL:hessian_method`; a Hessian that raises a calculator error records the error, exit 1, and no `freq`.
   - `test_settings`: the recorded `settings` equal `settings_r23()`: its `UMARuntimeCalculator`, `Molecule`, `Objective` and `freq` entries are byte-equal to `measure_r22.settings_uma()`'s, it has no minimiser entries, and its `mode` block holds `projection` `cartesian`, `threshold` 0.30, `contacts` `[[6, 3], [6, 0]]`, `info_contacts` `[[0, 3], [6, 1], [0, 7]]`, `reproduce_tol_cm1` 1.0 and `top_atoms` 5, each `measurement` with its why from items 3–4. A spy calculator records charge 1 and multiplicity 1.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE me-mode missing` and exit 1.
   - `test_frozen_tools_unchanged`: the item 0 "No edit" files have their blob ids at `<Start>` (the builder writes `<Start>`'s sha into the test), and `git diff --exit-code <Start> -- research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/measure-r22` holds.
   - `test_committed_run`: a tracked `<r23>ru-ch3-mode/run.json` has `status: finished`, `electronic_state` charge 1 and multiplicity 1, `calculator` equal to the reference's, `reference`, `condition`, `freq`, `reproduction`, `character` (unless the outcome is an error), `checks` and `verdict`. No tracked file under `<r23>` holds a home path. At `<tools>`, with no run committed, the test holds vacuously and says so in its docstring.

9. **Committed,** each by explicit path:
   - at `<tools>`: `measure_r23.py` and `test_measure_r23.py`;
   - after the job: `run.json`, `history.json` and `MEASURE_R23.md`. The Hessian and the mode vectors are **not** committed (the record holds the overlaps and shares); no geometry is written.

10. **Hand-back** to the lead:
    - the `MEASURE` line, verbatim;
    - the verdict and checks; the reproduction (max and soft deviation); per soft mode, the frequency, the two judged overlaps, the top atoms with shares and the group they belong to; the information-only overlaps;
    - the device, checkpoint sha256 and versions (equal to slice 31's); the `<tools>` sha, the final sha and the log path.

    The lead rows the advisor (`advisor-lead@kernel`) with the mode-character line, PASS or not. Nothing in this slice places a fixture in the gate or starts a Phase G.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD at dispatch).
- [x] Write `measure_r23.py` and `tests/unit/test_measure_r23.py`, tests first. Run `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r23.py tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [x] Commit the two files alone, by explicit path: that is `<tools>`. No host job runs before this commit.
- [x] Submit the host job (item 5) and log its exit.
- [x] Run `measure_r23.py --report`, then write the reading under the block.
- [x] Commit `run.json`, `history.json` and `MEASURE_R23.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, any file in item 0's "No edit" list, or anything under `research/cores/v0.7.0/measure*/` other than `<r23>`.
- **DO NOT** edit slice 31's records, `MEASURE_R22.md`, `p_uma_relaxed.xyz`, or anything under `missions/release-0.7.0/slices/31-r22-ru-ch3-uma-check/`. Slice 31 is audited and closed.
- **DO NOT** edit `tests/data/`, the Phase G records, `GATE.md`, `DIAGNOSIS.md`, any shipped table, the source ledger, `SOURCES.md`, `docs/LICENSING.md`, or anything under `missions/release-0.7.0/closed/`.
- **DO NOT** relax, move or re-optimise the geometry; **DO NOT** run any geometry but `<r22>ru-ch3-uma/p_uma_relaxed.xyz`, any level but `uma-s-1p2p1` (`omol`), any device but `cuda`, or any charge and multiplicity but 1 and 1.
- **DO NOT** change the threshold (0.30), the contacts, the projection, the tolerance (1.0 cm⁻¹) or the FD step, take a second Hessian, or pass `--max-grad-calls`.
- **DO NOT** treat the run as a gate attempt, start a Phase G, place a fixture in the gate or wire UMA into `run_metal.py` (R14 part 3).
- **DO NOT** retry, resume, delete or re-run a recorded run. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run UMA or GFN2 outside the host queue.
- **DO NOT** add fairchem-core, torch or any UMA package to `pyproject.toml` or `uv.lock`; **DO NOT** use eta's venv or write anything under `~/PROJECTS/eta-rxncat`.
- **DO NOT** read third-party code (rule 9). The venv's packages are used; their licences were read in slice 24 for the versions item 1 asserts.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.

## Proof contract

- [ ] `<tools>` (`measure_r23.py` and `test_measure_r23.py`) is committed before the host job's log is opened.
- [ ] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r23.py tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` passes every item 8 test and every slice 08, 21, 22, 24, 29, 30 and 31 test, unchanged.
- [ ] The host-job exit is recorded with its log path, not `75` or `4` at the end (and the one `stale_install` refresh, if it happened, with its exit); or an exit-4 hand-back with the reason, and no attempt.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r23.py --report; echo $?` prints the `MEASURE` line and exits 0.
- [ ] `run.json` has `status: finished`, `calculator` equal to slice 31's, `reference`, `condition`, `freq`, `reproduction`, `character`, `checks` and `verdict` (`::test_committed_run`).
- [ ] `MEASURE_R23.md`'s reading has one mode-character line per soft mode, in item 7's form.
- [ ] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock SOURCES.md docs/LICENSING.md research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/measure-r22 research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/measure_r14.py research/cores/v0.7.0/tools/measure_r19.py research/cores/v0.7.0/tools/measure_r21.py research/cores/v0.7.0/tools/measure_r22.py research/cores/v0.7.0/tools/build_ru_alkyl.py research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/build_ru_chph.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_measure_r14.py tests/unit/test_measure_r19.py tests/unit/test_measure_r21.py tests/unit/test_measure_r22.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md missions/release-0.7.0/closed missions/release-0.7.0/slices/31-r22-ru-ch3-uma-check` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only `research/cores/v0.7.0/tools/measure_r23.py`, `tests/unit/test_measure_r23.py`, paths under `research/cores/v0.7.0/measure-r23/`, this slice's `PROGRESS.md`, `PROOF.md` and `SPEC.md` (status and ticks), `missions/release-0.7.0/PROGRESS.md`, `missions/release-0.7.0/NOTES.md`, and `spec/compiled/architecture.yml` (the ledger).
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:** every line of step 7, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_][A-Za-z0-9_.-]*|/Users/[A-Za-z0-9_][A-Za-z0-9_.-]*|\.cache/fairchem|venvs/uma' HEAD -- research/cores/v0.7.0/measure-r23 research/cores/v0.7.0/tools/measure_r23.py tests/unit/test_measure_r23.py; echo "homescan exit: $?"` prints `homescan exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r23 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [ ] The hand-back quotes the `MEASURE` line and the mode-character line verbatim.

## Source material

- Mission §2.4 R22 and R23; §5.12 (the Ru gate item); §5.16 step 7; §6 (the limits rule).
- **TJ:** relay row `qitem-20261211003100-dad9c49d` ("A: fail below −50 (Rec)", with the mode-character condition), answering `qitem-20261210230253-02a1d229e51125f4`; advisor relay row `qitem-20261210225339-d693f363` ("I agree with your recommendation of E + UMA"); the lead's stage row `qitem-20261211003232-a332c97e`.
- **Slice 31 (audited at `d80d878`):** `SPEC.md` items 2, 3 and 4; `measure_r22.py` (`_load`, `SHA256`, `ELEMENTS`, `expected_graph`, `masses_of`, `frequencies`, `freq_record`, `settings_uma`, `install_check`, `run_me_uma`); `<r22>ru-ch3-uma/run.json` and `p_uma_relaxed.xyz`; `MEASURE_R22.md`; `missions/release-0.7.0/NOTES.md` (the stub-Hessian field note).
- **Slice 24 (audited):** `measure_r14.py` (`UMA_MODEL`, `UMA_TASK`, `UMA_DEVICE`, `calculator_record`, `_run`); `PROOF.md` (fairchem-core 2.26.0 MIT, torch 2.13.0 under TJ's safe list).
- `src/eta_tsopt/opt/irc.py` (`IRCVerifier._frequencies`, `rigid_mode_basis`, `CM1_PER_SQRT_EH_ANG2_AMU`); `src/eta_tsopt/opt/objective.py` (`Objective.at`, `last_hessian_method`); `src/eta_tsopt/calculators/uma_runtime.py` (`_FD_STEP_BOHR`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R23, spec-only): TJ's "A: fail below −50 (Rec)" and its mode-character condition. One recompute of slice 31's UMA FD Hessian at the committed relaxed geometry (no relax), reproduced within 1.0 cm⁻¹; each soft mode's Cartesian overlap with the Ru6–H3 and Ru6–C0 stretches must be below 0.30, with its top 5 atoms reported. One GPU host job; no `src/` edit, no gate attempt.

## Dependencies

- OPR.0.7.0.31 (31-r22-ru-ch3-uma-check): audited `PASS`. Its relaxed geometry, `run.json` and `measure_r22.py` are reused unchanged.
