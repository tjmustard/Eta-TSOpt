---
id: OPR.0.7.0.31
slice: 31-r22-ru-ch3-uma-check
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-10 against scaffold (hyper_scope slice create)"
created: "2026-12-10"
intent: "Relax slice 30's GFN2 CH3 insertion product (the Ru gate item under TJ's E ruling, charge +1 and multiplicity 1 set explicitly) once at UMA uma-s-1p2p1 (omol) on the GPU through a thin refusing driver that reuses slice 24's UMA calculator, record and run wrapper unchanged, then take one finite-difference Hessian and its frequencies as TS's IRC check computes them, judged PASS only if the relax converges, no frequency lies below -50 cm-1 and the relaxed graph is exactly the declared beta-agostic product (insertion product plus Ru6-H3 and Ru6-C0), with every limit named, no src/ edit and no gate attempt."
depends_on: [OPR.0.7.0.30, OPR.0.7.0.24]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/measure_r22.py, tests/unit/test_measure_r22.py, "research/cores/v0.7.0/measure-r22/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R22 check: UMA relax and frequency check of the β-agostic Ru CH3 insertion product at charge +1 (no gate attempt)

## Intent

TJ's E + UMA after slice 30's three `FAIL:diff` results. This slice runs the one new run TJ's choice allows before the second Phase G.

- **TJ, verbatim** (advisor relay row `qitem-20261210225339-d693f363`, answering `qitem-20261210210920-c0fc10a45133437c`; TJ had reviewed the advisor's structures page): **"I agree with your recommendation of E + UMA"**.
- **The advisor's DO** (what E + UMA means, relayed on the lead's stage row `qitem-20261210225431-6c37b637`):
  - CH3 is the Ru gate item. Its expected product is declared as the β-agostic Ru(II) alkyl. TJ changed the pass rule after seeing the result, so it is recorded as **a ruling, not a pass**.
  - Both contacts are declared: Ru···H3 (~1.75 Å) **and** Ru···C0 (~2.33 Å). The expected-product graph gains both. With only Ru–H3, E fails again.
  - One new run before the second Phase G: a UMA relax of the CH3 product (charge +1, singlet, both set explicitly), then a frequency check. It passes when the result is a minimum (no imaginary modes) and stays β-agostic. If UMA drops the agostic contact or the result is not a minimum, **stop and row the advisor**. No other Ru runs.
  - CH2CH3 and CH2Ph stay out (unconverged).
  - The second Phase G (Pd, Ni, Pt, Rh and Ru) starts after the UMA check passes.
- **This slice:**
  - starts from slice 30's GFN2-relaxed CH3 product, unchanged;
  - relaxes it once at UMA `uma-s-1p2p1` (`omol`) on the GPU, at charge 1 and multiplicity 1;
  - takes one finite-difference Hessian at the UMA-relaxed geometry and computes its frequencies the way TS's own IRC check does;
  - judges it by item 3's rule.

**A measurement, not a gate attempt.** No `src/` file, gate rule, committed `tests/data` fixture, default or audited record changes. The run is one attempt, never retried. Slice 30's verdicts stay `FAIL:diff` in every record: the ruling is the mission's (§2.4 R22, §5.12), not a change to slice 30.

Inputs: mission `release-0.7.0` §2.4 R14, R21 and R22, §5.12 and §6 (the limits rule). Slices 24 (`24-r14-ru-c7me-pt-uma`) and 30 (`30-r21-ru-alkyl-insertion`), both audited, whose code and records this slice reuses unchanged.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:** the start (a committed file, by sha256), the expected-product graph and its two contacts, the electronic state, every relax and frequency setting with its source, the PASS rule, and what happens on each result.
- **Checked by the resolver at `f385cf1`,** with a throwaway prototype through the package's `covalent_graph` and `diff_reactant_product`, and no calculator:
  - E (item 1) is `covalent_graph(p_run)` plus exactly (0, 6) and (3, 6). Slice 30's GFN2 `p_relaxed.xyz` has exactly graph E: nothing extra, nothing missing. C0–H3 is still bonded (1.194 Å), N29–H40 is bonded, Ru6–H3 is 1.750 Å and Ru6–C0 2.334 Å;
  - slice 30's GFN2 `r_relaxed.xyz` has exactly `r_run`'s graph;
  - the diff from `r_run` (and from `r_relaxed`) to `p_relaxed` is exactly {(0, 7) forming, (3, 6) forming, (6, 7) breaking}, with Ru6–C0 kept. That is the expected run diff of the gate item under the ruling;
  - the UMA venv slice 24 made (`$HOME/.hacf/ts-hacf/venvs/uma`) exists and holds fairchem-core 2.26.0 and torch 2.13.0, whose licences slice 24 read and recorded. Its `eta_tsopt` is a **non-editable copy from slice 24's time**, so item 4 reinstalls TS from `<tools>` and the driver refuses a stale copy.
- **Below 10:** the result is unknown until the job runs, which is the point. Named risks, measured and not avoided:
  - UMA may open the agostic contact (Ru6–H3 above the graph's cutoff) or close it into a β-H transfer (C0–H3 lost);
  - a finite-difference Hessian (0.005 bohr) on a 49-atom cation can show small spurious negative frequencies from soft rotors. Item 3's cutoff is TS's own; every negative frequency is recorded whatever the verdict;
  - 200 steps may not converge, even from a GFN2 minimum.

## Mini-requirements

**Words used below:**
- **`<r21>`:** `research/cores/v0.7.0/measure-r21/ru-ch3/`, slice 30's CH3 item. **Never edited.**
- **`<r22>`:** `research/cores/v0.7.0/measure-r22/`. The run directory is `<r22>ru-ch3-uma/`.
- **The start:** `<r21>relax/p_relaxed.xyz` (49 atoms, GFN2-relaxed, converged in 187 steps), sha256 `fc0c0a75e06beb3d37b1d428671990fb3982aff8517dfa78689adca6ecc04766`.
- **`p_run`:** `<r21>fixture/p_run.xyz`, sha256 `3d4aa267c9fe9c23f6db5036f839ec16fc64ad75131a021d55008cc80971db22`. **`fixture.json`:** `<r21>fixture/fixture.json`, sha256 `80674d11653d8d954fde02b898d0b0b8da7d7b77635182c18ea0b2381ccdd9f6`.
- **The tools:** `measure`, `measure_report`, `measure_r14` and `measure_r21`, the committed tools under `research/cores/v0.7.0/tools/`. They are loaded by file path (`compile` and `exec`, no bytecode) and **never edited**. Loading `measure_r14` registers `measure.SETTINGS["rc"]`.
- **Atom names** are slice 30's: C0 and C1 (H2, H3 on C0), Ru6, C7 (H8, H9), N29, H40, and Hn = 48.

**Units** are the package's: Å, Hartree, Eh/Å; frequencies in cm⁻¹.

0. **The tools and their test, built and committed before the host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/measure_r22.py`:**
     - `--item me-uma` runs the check (item 3);
     - `--report` writes the report (item 6);
     - any other argument exits 2.
   - **`tests/unit/test_measure_r22.py`** (item 7).
   - **No edit to:** `measure.py`, `measure_report.py`, `measure_2r.py`, `measure_r14.py`, `measure_r19.py`, `measure_r21.py`, `build_ru_alkyl.py`, `build_ru_c7me.py`, `build_ru_chph.py`, `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py`, or their tests (`test_measure.py`, `test_measure_2r.py`, `test_measure_r14.py`, `test_measure_r19.py`, `test_measure_r21.py`, `test_metal_fixtures.py`). **Slices 08, 21, 22, 24, 29 and 30's tests must pass unchanged at `<tools>` and at the end.**
   - **Driver behaviour, as `measure_r14.run_4u`'s:**
     - **Refusal.** If `<r22>ru-ch3-uma/run.json` exists, print `MEASURE me-uma ru_ins_ch3 REFUSED reason=exists` and exit 2, before any calculator is built.
     - **Input check** (item 2), before anything is written. A failure prints `MEASURE me-uma ru_ins_ch3 INPUT reason=<…>` (through `measure.scrub`) and exits 4. Nothing is written, and it is not an attempt.
     - **Record first, every outcome:** `measure_r14._run`, called unchanged, with `stage_stops=False`.
     - **Header:** `measure._header(run, settings_uma(), None)`, plus:
       - `item` `"me-uma"`;
       - `command` `["python", "research/cores/v0.7.0/tools/measure_r22.py", "--item", "me-uma"]`;
       - `status` `"started"`; `inputs` (`run.inputs`: the three files and their sha256);
       - `electronic_state` `{"charge": 1, "multiplicity": 1, "reason": <fixture.json's charge_reason>}`;
       - `calculator`: `measure_r14.calculator_record(calculator)`, unchanged (model, task, device, checkpoint sha256, inference settings, fairchem-core and torch versions; never a path);
       - `eta_tsopt_tree_sha256`: item 2's install check value;
       - `expected_product` `{"base": "covalent_graph(p_run)", "added": [[0, 6], [3, 6]], "ruling": <the ruling text below>}`. The ruling text is: `"TJ, 'I agree with your recommendation of E + UMA' (advisor relay row qitem-20261210225339-d693f363): the CH3 gate item's expected product is the beta-agostic Ru(II) alkyl, Ru6-H3 and Ru6-C0 both declared; a ruling after slice 30's FAIL:diff, not a pass"`.
     - **Exit codes:** 0 when the run finished and was recorded, whatever it found; 1 on a calculator or coordinate error (still recorded); 2 refused or a bad argument; 4 the input check failed.
     - **The `MEASURE` line:** `measure._line`'s format.
   - **No committed file holds an absolute or home path,** including the checkpoint's and the venv's.

1. **The expected-product graph E.** `expected_graph(symbols, x_p_run)` returns `covalent_graph(symbols, x_p_run) | {(0, 6), (3, 6)}`. Neither edge is in `p_run`'s graph; the function asserts that.
   - **Its meaning:** the 1,2-insertion product Ru–C1H2–C0H2–C7H3 with C0–H3 kept, plus the β-agostic pair Ru6···H3 and Ru6···C0.
   - **The expected diff** from slice 30's `r_run` to an end with graph E is {(0, 7) forming, (3, 6) forming, (6, 7) breaking}; Ru6–C0 is kept.
   - **Only E counts.** A graph with only (3, 6) added, or with H2 in place of H3, is not E.

2. **Input check** (each failure is `INPUT reason=<…>`, exit 4):
   - the three files' sha256 equal the literals above (`reason=sha256:<file>`);
   - 49 atoms; atoms 0, 1 and 7 are C, 6 is Ru, 29 is N, and 3, 8, 40 and 48 are H (`reason=atom <i>`);
   - `fixture.json`'s `charge` is 1 and its `multiplicity` is 1 (`measure_r21.CHARGE` and `MULTIPLICITY`; `reason=charge` or `reason=multiplicity`);
   - the start's `covalent_graph` equals E (`reason=start_graph`);
   - `importlib.metadata.version("fairchem-core")` is `2.26.0` and `version("torch")` starts with `2.13.0`: the versions whose licences slice 24 read (`reason=version:<pkg>`). Another version needs a new licence read first, so the slice stops;
   - **the install check:** every `.py` file under the imported `eta_tsopt` package's directory and under `src/eta_tsopt/` in the repository has the same relative path and sha256 (`reason=stale_install`). `eta_tsopt_tree_sha256` is the sha256 of the sorted `"<relative path> <sha256>\n"` lines;
   - building `UMARuntimeCalculator(model_name="uma-s-1p2p1", task_name="omol", device="cuda", checkpoint=None)` and `measure_r14.calculator_record` succeed (`reason=calculator_unavailable:<error>`, as slice 24's 4u).

   After the check, `run.meta` is `{"charge": 1, "multiplicity": 1}`, so `run.molecule` builds every state at charge 1 and multiplicity 1.

3. **The check (one GPU host job): `measure_uma(run, calculator, x0)`.**
   - **Part `relax_p`:** `run.minimizer("GeodesicMinimizer", run.internals()).minimize(run.objective(calculator, x0), x0)`, as `measure_r14.measure_rc` relaxes each end. The geometry goes to `p_uma_relaxed.xyz`. The record is `measure._relax_record(result)` plus `start` and `relaxed` (`measure_r14._geometry`), `contacts` (`measure_r21.contacts_at(symbols, x, 48)` at the start and relaxed), and `graph_vs_expected` `{"gained": [...], "lost": [...]}` (the relaxed graph against E, as sorted pairs).
     - On a calculator or coordinate error the outcome is that error, and part `freq` does not run.
   - **Part `freq`:** one Hessian at the relaxed geometry, `run.objective(calculator, x).at(x, hessian=True).hessian_eh_per_ang2`. UMA gives it by central finite differences of its forces (`uma_runtime._FD_STEP_BOHR` = 0.005 bohr, 6N = 294 force evaluations). It runs whether or not the relax converged; a Hessian at a point that is not stationary is recorded and labelled so.
   - **The frequencies** are `opt/irc.py`'s `IRCVerifier._frequencies` (`irc.py:343-366`), restated with its public parts: masses are RDKit's most common isotope per element (`IRCVerifier`'s default source); the mass-weighted Hessian is projected off `rigid_mode_basis(x, masses, "auto")` (translations and rotations removed); frequencies are `sign(λ)·sqrt(|λ|)·CM1_PER_SQRT_EH_ANG2_AMU`, ascending. A test proves the two agree.
   - **Recorded under `freq`:** `n_modes` (141 for 49 atoms), `frequencies_cm1` (all, ascending), `lowest_cm1` (the first 7), `n_imaginary` (frequencies below `IMAG_CUTOFF_CM1` = −50.0), `soft_negative_cm1` (in [−50.0, 0.0)), `hessian_method`, `at_stationary_point` (the relax's `converged`), `masses_source` `"rdkit-most-common-isotope"`.
   - **The PASS rule (`verdict_uma`):**
     - **(a) a converged minimum's relax:** the relax's `converged` is true;
     - **(b) no imaginary mode:** `n_imaginary` is 0;
     - **(c) stays β-agostic:** the relaxed `covalent_graph` equals E exactly. This holds Ru6–H3 and Ru6–C0, C0–H3 (no β-H transfer), N29–H40, and nothing else.

     **`PASS`** iff (a), (b) and (c). Otherwise **`FAIL:<reasons>`**, the failing conditions in this order joined by `+`: `not_converged`, `imaginary`, `graph`. `checks` is `{"converged", "no_imaginary", "graph_expected"}`.
   - **"No imaginary modes", read by resolve (R22):** a frequency below −50 cm⁻¹, the cutoff TS's own IRC check uses (`IRCVerifier(imag_cutoff_cm1=-50.0)`, its default). A negative frequency in [−50, 0) is a soft mode: recorded, named in the reading and the hand-back, and not a failure. The lead takes that reading to the advisor with the result.
   - **Settings, every limit named (mission §6): `settings_uma()`** is `measure.settings_record("rc")` with its `XTBCliCalculator` entry replaced by an `UMARuntimeCalculator` entry, plus a `freq` block and an `me-uma` block. Every other entry stays byte-equal to `rc`'s:
     - **`UMARuntimeCalculator`:** `model_name="uma-s-1p2p1"` (`default`), `task_name="omol"` (`default`), `device="cuda"` (`measurement`, why: `measure_r14.WHY_DEVICE`), `checkpoint=None` (`default`: fairchem's Hugging Face cache, `local_files_only=True`). Module constants: `_INFERENCE_SETTINGS` = `high-precision`; `_FD_STEP_BOHR` = 0.005, **used** (why: "the frequency check's finite-difference Hessian");
     - **from `rc`, unchanged:** `GeodesicMinimizer` (`fmax=FMAX_PHYSICAL`, `max_steps=200`, `trust_radius=0.15`, `initial_hessian="identity"`, `frozen_primitive_indices=()`) and its `GeodesicInternals`;
     - **`freq`:** `hessians` 1 (`measurement`), `imag_cutoff_cm1` −50.0 (`default`, `IRCVerifier`'s), `rigid_modes` `"auto"` (`default`, `IRCVerifier`'s), `masses` `rdkit-most-common-isotope` (`default`, `IRCVerifier`'s);
     - **`me-uma`:** the calculator labelled `measurement`, why: `"TJ, 'I agree with your recommendation of E + UMA' (advisor relay row qitem-20261210225339-d693f363): the CH3 product relaxed at UMA uma-s-1p2p1 (omol), then a frequency check"`.
   - **Recorded in `run.json`:** `relax`, `freq`, `checks`, `verdict`, `stages`, `counts`, `wall_s`, `exit`, `stop_reason` (`<relax stop>`), `outcome` (the verdict, or the error), and `gfn2_reference` (slice 30's `relax.p.relaxed` distances and `contacts.p.relaxed`, read from `<r21>relax/run.json`, for comparison only).
   - **Geometries in `<r22>ru-ch3-uma/`:** `p_uma_relaxed.xyz` and `history.json`.
   - **Bound:** at most 201 gradients and 1 Hessian (294 force evaluations), about 500 UMA predictions. Slice 24's 4u took 98 gradients in 80.6 s on this GPU, model load included, so expect **≈ 2–10 min**. The measured wall is recorded.

4. **The host job: one, one attempt,** after `<tools>`, from the project root.
   - **First, refresh TS in the UMA venv** (it holds a copy from slice 24's time), from the `<tools>` checkout:
     ```sh
     uv pip install --python "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" --reinstall --no-deps .
     ```
     No other package is installed, upgraded or removed. Nothing in the repository changes.
   - **The job:**
     ```sh
     LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r22-ru-ch3-uma-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
     python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r22-ru-ch3-uma --gpu --ram-mb 8192 --wait-s 21600 -- env OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 "$HOME/.hacf/ts-hacf/venvs/uma/bin/python" -I research/cores/v0.7.0/tools/measure_r22.py --item me-uma > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
     ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** is not an attempt either. Stop and hand back with the reason. Do not edit anything to make it pass, do not switch to `device="cpu"`, another venv or eta's venv.
   - **Any other exit** is the run's result and is recorded.

5. **One attempt; the outcome rules are fixed now.**
   - **`PASS`:** recorded. The lead rows the advisor with the result. The second Phase G (R14 part 3) may then be compiled with `ru_ins_ch3` as the Ru item under the ruling (mission §5.12). This slice does not place it.
   - **A `FAIL`, or an error:** recorded, then **stop**. The lead rows the advisor (TJ's DO). Nothing is changed or rerun.
   - **Never, without TJ:** another Ru run of any kind (CH2CH3, CH2Ph, another start, conformer, charge, multiplicity, level, device, step limit or cutoff), an R-end run, or a second Hessian.
   - **Either way:** nothing is retried, resumed, deleted or tuned after a result. A run directory, once written, is never deleted or edited.

6. **The report: `measure_r22.py --report`** writes `<r22>MEASURE_R22.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r22 -->` and `<!-- END GENERATED: measure-r22 -->` and is byte-deterministic: the `MEASURE` line, then every result field as `key=value` through `measure_report._fields`, unchanged, except `freq.frequencies_cm1`, which is written as its count (the full list stays in `run.json`). `MEASURE me-uma missing` when `run.json` is absent or not `finished`.
   - **Exit:** 0 when the run is present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R22 check: Ru CH3 insertion product at UMA, relax and frequencies (not a gate attempt)` with the two markers.
   - **The reading,** written by the builder below the block, states:
     - the verdict and each check;
     - convergence (steps, last gradient max);
     - Ru6–H3, Ru6–C0, C0–H3, C0–C7 and N29–H40, at the start (GFN2) and relaxed (UMA), and every `ru6_close` contact;
     - the graph against E (gained, lost), and whether any change is a β-H transfer;
     - `n_imaginary`, every soft negative frequency, and the lowest seven frequencies;
     - on `FAIL`, each failing condition, and that it goes to the advisor, not to a fix.

     Every claim carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

7. **Tests: `tests/unit/test_measure_r22.py`,** with `no_network`, `guard_home` and `tmp_path`, and no UMA and no GFN2. The calculator is a stub or a monkeypatched constructor.
   - `test_expected_graph`: on the committed `<r21>` files, E is `p_run`'s graph plus exactly (0, 6) and (3, 6); slice 30's `p_relaxed.xyz` graph equals E; `r_run` → `p_relaxed` bond diff is exactly {(0, 7) forming, (3, 6) forming, (6, 7) breaking}; `p_run`'s graph plus (3, 6) alone is not equal to `p_relaxed`'s graph.
   - `test_refuses_existing`: an existing `run.json` gives exit 2 and stays byte-identical; no calculator is built.
   - `test_input_check`: each gives exit 4 with nothing written: a start sha256 changed; `fixture.json` with charge 0, or multiplicity 2; a start with H3 moved 1.0 Å further from Ru6 (graph not E); a fairchem-core version other than 2.26.0; a stale install (a package directory with one file changed); a calculator constructor that raises.
   - `test_frequencies_match_irc`: for a small stub system with a given symmetric Hessian, the driver's frequencies equal `IRCVerifier(..., mode="frequencies")._frequencies(x, H, masses).frequencies_cm1` to 1e-9; a mode at −60 cm⁻¹ counts in `n_imaginary`, and one at −40 cm⁻¹ only in `soft_negative_cm1`.
   - `test_settings_and_charge`: the recorded `settings` equal `settings_uma()`; its `rc` entries other than the calculator equal `measure.settings_record("rc")`'s; `freq`'s cutoff, rigid modes and mass source equal `IRCVerifier`'s defaults (read with `inspect.signature`); `_FD_STEP_BOHR` equals `uma_runtime._FD_STEP_BOHR`. A spy calculator records that every molecule it is given has charge 1 and multiplicity 1.
   - `test_verdicts`: the relax and the Hessian are spies returning given values. Each case writes every field of item 3 with `status: finished`. Cases: PASS; not converged (`FAIL:not_converged`); one frequency at −120 cm⁻¹ (`FAIL:imaginary`); Ru6–H3 opened to 2.6 Å (`FAIL:graph`); C0–H3 lost with H3 on Ru6 (`FAIL:graph`); not converged and imaginary (`FAIL:not_converged+imaginary`). A relax that raises a calculator error records the error, exit 1, and no `freq`.
   - `test_report_regenerates`: the block is byte-stable across two runs and text after it is kept; a missing run gives `MEASURE me-uma missing` and exit 1.
   - `test_frozen_tools_unchanged`: the item 0 "No edit" files have their blob ids at `<Start>` (the builder writes `<Start>`'s sha into the test), and `git diff --exit-code <Start> -- research/cores/v0.7.0/measure-r21` holds.
   - `test_committed_run`: a tracked `<r22>ru-ch3-uma/run.json` has `status: finished`, `electronic_state` charge 1 and multiplicity 1, `calculator`, `expected_product`, `relax`, `freq` (unless the outcome is an error), `checks` and `verdict`. No tracked file under `<r22>` holds a home path. At `<tools>`, with no run committed, the test holds vacuously and says so in its docstring.

8. **Committed,** each by explicit path:
   - at `<tools>`: `measure_r22.py` and `test_measure_r22.py`;
   - after the job: `run.json`, `history.json`, `p_uma_relaxed.xyz` and `MEASURE_R22.md`.

   Nothing else a run wrote is committed. The venv is never committed.

9. **Hand-back** to the lead:
   - the `MEASURE` line, verbatim;
   - the verdict and checks, convergence, Ru6–H3, Ru6–C0 and C0–H3 relaxed, `n_imaginary`, every soft negative frequency, the lowest seven frequencies, and the device, checkpoint sha256 and versions;
   - the `<tools>` sha, the final sha and the log path.

   The lead rows the advisor (`advisor-lead@kernel`) with the result, PASS or not. Nothing in this slice places a fixture in the gate or starts a Phase G.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD at dispatch).
- [x] Write `measure_r22.py` and `tests/unit/test_measure_r22.py`, tests first. Run `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py`, then the oracle.
- [x] Commit the two files alone, by explicit path: that is `<tools>`. No host job runs before this commit.
- [x] Refresh TS in the UMA venv (item 4), then submit the host job and log its exit.
- [x] Run `measure_r22.py --report`, then write the reading under the block.
- [x] Commit the run files and `MEASURE_R22.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, any file in item 0's "No edit" list, or anything under `research/cores/v0.7.0/measure*/` other than `<r22>`.
- **DO NOT** edit `tests/data/`, the Phase G records, `GATE.md`, `DIAGNOSIS.md`, `MEASURE_R21.md`, any shipped table, the source ledger, `SOURCES.md`, `docs/LICENSING.md`, or anything under `missions/release-0.7.0/closed/`.
- **DO NOT** relabel slice 30's verdicts or records. The ruling lives in the mission, not in slice 30.
- **DO NOT** treat the run as a gate attempt, start a Phase G, place a fixture in the gate or wire UMA into `run_metal.py` (R14 part 3).
- **DO NOT** run any Ru item but the CH3 product, any start but `<r21>relax/p_relaxed.xyz`, any level but `uma-s-1p2p1` (`omol`), any device but `cuda`, or any charge and multiplicity but 1 and 1.
- **DO NOT** change a setting of item 3, pass `--max-grad-calls`, or take a second Hessian.
- **DO NOT** retry, resume, delete or re-run a recorded run. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run UMA or GFN2 outside the host queue.
- **DO NOT** add fairchem-core, torch or any UMA package to `pyproject.toml` or `uv.lock`; **DO NOT** run `uv sync` with an extra; **DO NOT** use eta's venv or write anything under `~/PROJECTS/eta-rxncat`.
- **DO NOT** read third-party code (rule 9). The venv's packages are installed and used; their licences were read in slice 24 for the versions item 2 asserts.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.

## Proof contract

- [ ] `<tools>` (`measure_r22.py` and `test_measure_r22.py`) is committed before the host job's log is opened.
- [ ] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r22.py tests/unit/test_measure_r21.py tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v` passes every item 7 test and every slice 08, 21, 22, 24, 29 and 30 test, unchanged.
- [ ] The venv refresh command and its exit are recorded; the host-job exit is recorded with its log path, not `75` or `4` at the end; or an exit-4 hand-back with the reason, and no attempt.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r22.py --report; echo $?` prints the `MEASURE` line and exits 0.
- [ ] `run.json` has `status: finished`, `electronic_state` charge 1 and multiplicity 1, `calculator` with device `cuda`, `expected_product`, `relax`, `freq`, `checks` and `verdict` (`::test_committed_run`).
- [ ] `git diff --exit-code <Start> -- src/ tools/ tests/data/ pyproject.toml uv.lock SOURCES.md docs/LICENSING.md research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r research/cores/v0.7.0/measure-r14 research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/measure-r21 research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py research/cores/v0.7.0/tools/measure_2r.py research/cores/v0.7.0/tools/measure_r14.py research/cores/v0.7.0/tools/measure_r19.py research/cores/v0.7.0/tools/measure_r21.py research/cores/v0.7.0/tools/build_ru_alkyl.py research/cores/v0.7.0/tools/build_ru_c7me.py research/cores/v0.7.0/tools/build_ru_chph.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/run_metal.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_measure_r14.py tests/unit/test_measure_r19.py tests/unit/test_measure_r21.py tests/unit/test_metal_fixtures.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md missions/release-0.7.0/closed` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only `research/cores/v0.7.0/tools/measure_r22.py`, `tests/unit/test_measure_r22.py`, paths under `research/cores/v0.7.0/measure-r22/`, this slice's `PROGRESS.md`, `PROOF.md` and `SPEC.md` (status and ticks), `missions/release-0.7.0/PROGRESS.md`, `missions/release-0.7.0/NOTES.md`, and `spec/compiled/architecture.yml` (the ledger).
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:** every line of step 7, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_][A-Za-z0-9_.-]*|/Users/[A-Za-z0-9_][A-Za-z0-9_.-]*|\.cache/fairchem|venvs/uma' HEAD -- research/cores/v0.7.0/measure-r22 research/cores/v0.7.0/tools/measure_r22.py tests/unit/test_measure_r22.py; echo "homescan exit: $?"` prints `homescan exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-r22 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [ ] The hand-back quotes the `MEASURE` line verbatim.

## Source material

- Mission §2.4 R14, R21 and R22; §5.12 (the Ru gate item); §5.16 step 7; §6 (the limits rule).
- **TJ:** advisor relay row `qitem-20261210225339-d693f363` ("I agree with your recommendation of E + UMA"), answering `qitem-20261210210920-c0fc10a45133437c`; the lead's stage row `qitem-20261210225431-6c37b637`.
- **Slice 30 (audited at `4a88396`):** `SPEC.md` items 1 and 3; `measure_r21.py` (`CHARGE`, `MULTIPLICITY`, `contacts_at`); `<r21>fixture/`, `<r21>relax/run.json` and `p_relaxed.xyz`, and `MEASURE_R21.md` @ `fcbd0db`.
- **Slice 24 (audited):** `SPEC.md` item 3 (4u: the UMA calculator, venv, licence reads); `measure_r14.py` (`UMA_MODEL`, `UMA_TASK`, `UMA_DEVICE`, `WHY_DEVICE`, `settings_4u`, `calculator_record`, `_run`, `_geometry`, `measure_rc`); `PROOF.md` (fairchem-core 2.26.0 MIT, torch 2.13.0 under TJ's safe list).
- `src/eta_tsopt/opt/irc.py` (`IRCVerifier.__init__` defaults, `_frequencies` at `:343-366`, `rigid_mode_basis`, `CM1_PER_SQRT_EH_ANG2_AMU`); `src/eta_tsopt/opt/objective.py` (`Objective.at`, `hessian_eh_per_ang2`); `src/eta_tsopt/calculators/uma_runtime.py` (`UMARuntimeCalculator`, `_FD_STEP_BOHR`, its FD Hessian).
- Slice 21's `measure.py` (`_header`, `_line`, `settings_record`, `_relax_record`, `scrub`, `Run`, `read_xyz`) and `measure_report.py` (`_fields`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R22, spec-only): TJ's "I agree with your recommendation of E + UMA". The CH3 product (slice 30, GFN2) relaxed once at UMA on the GPU at charge +1, singlet, then one finite-difference Hessian and its frequencies; PASS = converged, no frequency below −50 cm⁻¹, graph exactly E (β-agostic Ru6···H3 and Ru6···C0). One host job; no `src/` edit, no `tests/data` edit, no gate attempt.

## Dependencies

- OPR.0.7.0.30 (30-r21-ru-alkyl-insertion): audited. Its CH3 fixture, relaxed product and `measure_r21.py` are reused unchanged.
- OPR.0.7.0.24 (24-r14-ru-c7me-pt-uma): audited. `measure_r14.py`'s UMA calculator, record and `_run` are reused unchanged; its venv is refreshed (item 4).
