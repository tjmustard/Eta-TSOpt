---
id: OPR.0.7.0.22
slice: 22-pd-a2-relaxed-actives
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-08 against scaffold (hyper_scope slice create)"
created: "2026-12-08"
intent: "Write one thin recorded, one-shot, refusing driver (measure_2r.py, reusing slice 21's measure.py and measure_report.py unchanged) and its test, then run TJ's item 2r as one host job: the A2 scanner on pd_oa_arcl from the relaxed reactant with actives C1-Cl, Pd-Cl and Pd-C6 and the normalised R-to-P change of their lengths as the direction, both read from the relaxed end points, every other setting at item 2's value, then P-RFO, the IRC and the reaction check if it brackets, every geometry, stop reason, count and limit recorded in measure-2r/, with no src/ edit and no gate attempt."
depends_on: [OPR.0.7.0.21]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/measure_2r.py, tests/unit/test_measure_2r.py, "research/cores/v0.7.0/measure-2r/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Item 2r: the A2 scanner on Pd with actives and direction from the relaxed end points (no gate attempt)

## Intent

TJ, verbatim (advisor row `qitem-20261208201224-b0260920c01412b5`): **"Agreed. Let's try this change for Pd only then provide me an update."**

**The finding behind it.** It comes from slice 21's item 2 Pd record, `research/cores/v0.7.0/measure/2-a2-prfo/pd_oa_arcl/run.json`:
- Item 2 took its A2 actives from the fixture: C1–Cl (atoms 0–1) and Pd–C2 (2–12).
- After the GFN2 relax, Pd sits on C6. Pd–C2 was 3.014 Å, 0.009 Å under its 1.55 × wall of 3.022 Å.
- Points 1–3 were walls. The step fell below its cutoff, and the ridge restarted backward and compressed C–Cl to 1.39 Å (+49 kcal/mol, `stop_reason: relaxation_failed`).
- The scan never moved in the reaction's direction.

**This slice runs one changed measurement, item 2r, on `pd_oa_arcl` only.** The actives and the direction come from the relaxed reactant and the relaxed product. Everything else stays at item 2's values. It writes:
- one thin driver, `research/cores/v0.7.0/tools/measure_2r.py`, which imports slice 21's `measure.py` and `measure_report.py` unchanged;
- its test, `tests/unit/test_measure_2r.py`.

Then it runs **one host job** and records it in `research/cores/v0.7.0/measure-2r/`.

**It is a measurement, not a gate attempt.** No gate rule, PASS rule, fixture or default changes. No `src/` file and no slice 21 file is edited. The lead turns the hand-back into TJ's update.

Mission `release-0.7.0` §2.4 R12, §5.12, §6 (the limits rule); slice 21 (`21-phase-g-measurements`) item 2, whose tools this slice reuses.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:**
  - the one run and its inputs;
  - the three actives, by the atom indices TJ named;
  - the rule that turns the end-point distances into the direction;
  - every step, iteration, Hessian and trust setting, each with its value and whether it is the package default or item 2's (mission §6);
  - the outcome rule.
- **Checked by the resolver from the committed files, at `dc2c614`:**
  - the R and P distances (table below);
  - that the scanner accepts a signed, unequal direction (`src/eta_tsopt/scan/bisection.py:230-236`);
  - the walls, the bystander set and the reach of `max_total_disp` (item 3).
- **Below 10:** the result is unknown until the job runs, which is the point.
  - **Named risk, from the arithmetic in item 3:** the ridge may lie past what `max_total_disp` = 0.85 reaches. Along this direction that is C–Cl ≤ 2.508 Å and Pd–C6 ≤ 2.776 Å. If so, the scan stops `no_barrier_found`. That is a result, never a reason to change a setting.

## Mini-requirements

**Words used below:**
- **`<band>`:** `research/cores/v0.7.0/pd_oa_arcl/H/band/`, the committed Phase G band directory.
- **R:** `<band>/r_relaxed.xyz` (sha256 `370e4597e712e69d03e371e533ead88704e637a03f97203777145e26347e7bca`).
- **P:** `<band>/p_relaxed.xyz` (sha256 `572437ff7702a853f458f3e56497ebadcd01243872cf991c836bf599a9f1619b`).
- **relaxed diff:** `diff_reactant_product(symbols, R, P)`. It is {Cl0–C1 breaking, C6–Pd12 breaking}. Pd–Cl is not in it, because it is bonded at both ends (1.171 × and 1.031 × the radius sum, under the 1.30 × cutoff).
- **`<run dir>`:** `research/cores/v0.7.0/measure-2r/pd_oa_arcl/`.
- **`measure`, `measure_report`:** slice 21's tools at `dc2c614`, loaded by file path, never edited.

**Units** are the package's: Å, Hartree, Eh/Å. `FMAX_PHYSICAL` = 0.02 eV/Å = 7.34986e-4 Eh/Å.

**Why `measure-2r/` and not `measure/2r/`.** Slice 21's `tests/unit/test_measure.py::test_committed_runs` (`:438-458`) fails on any tracked file under `research/cores/v0.7.0/measure/` other than its 11 planned run directories and `MEASURE.md`. That test is frozen. A sibling directory keeps it passing unchanged, and leaves `MEASURE.md` and its determinism test untouched.

0. **The driver and its test, built and committed before the host job.** Their commit's sha is `<tools>` in `PROOF.md`. From that commit on, both are frozen for this slice.
   - **No edit to `measure.py`, `measure_report.py` or `test_measure.py`.** The driver loads both tools as `measure.py`'s own `_load_tool` does (`compile` and `exec` from the file path, so no bytecode is written). It reuses, unchanged:
     - `SETTINGS[2]`, `settings_record(2)` and `_build`/`_kwargs` with item `2`;
     - `Run` (constructed with item `2` and `<run dir>`), `Recorder`, `scrub`, `_write_json`, `_jsonable`, `read_xyz`;
     - `_search_and_check`, `make_calculator` and `xtb_version_line`.

     **Slice 21's tests must pass unchanged at `<tools>` and at the end.**
   - **`research/cores/v0.7.0/tools/measure_2r.py`** (no arguments) runs the one pair. **`measure_2r.py --report`** writes the report (item 7). Any other argument exits 2.
     - **Refusal.** If `<run dir>/run.json` exists, it prints `MEASURE 2r pd_oa_arcl REFUSED reason=exists` and exits 2. It does this before constructing any calculator.
     - **Record first.** It writes `run.json` (`mode="x"`) with `"status": "started"`, the command, the inputs, the actives, the direction and every setting, before the first calculator call. On every outcome it rewrites the same file with the results.
     - **A started but unfinished `run.json` counts as the attempt.** It is never deleted.
   - **The calculator:** `measure.make_calculator()`, which is `XTBCliCalculator(method="gfn2", solvent=None, n_threads=1, binary=None, timeout_s=3600.0)`. Every value is a `default`. Charge 0 and multiplicity 1 come from `tests/data/metal/pd_oa_arcl/H/fixture.json`. Exact Hessians are xtb finite differences (package constant `_FD_STEP_BOHR` = 0.005; 6 × 21 = 126 gradient runs each).
   - **Per-stage counts and wall.** The driver subclasses `Recorder` in `measure_2r.py` (the base class is unchanged). The subclass notes `time.perf_counter()` at each `new_part`. Per part (`scan`, `prfo`, `irc`) it records:
     - `stage_wall_s`;
     - `grad_calls`, `hess_calls` and `fd_gradient_runs`, summed from its own history rows.
   - **Exit codes:**
     - 0: the run finished and was recorded, whatever it found;
     - 1: it stopped on a calculator or coordinate error (still recorded);
     - 2: refused, or a bad argument;
     - 4: the input check failed (item 1 below). Nothing is written and it is not an attempt.
   - **The `MEASURE` line:** `measure._line`'s format with item `2r`: `MEASURE 2r pd_oa_arcl exit=<e> stop=<reason> outcome=<…> grad=<n> hess=<n> fd_grad=<n> wall_s=<s>`.

1. **The actives and the direction are data, read from R and P by the driver.** The only typed values are the atom pairs TJ named, in this order:

   | # | bond | atoms (sorted) | R (Å) | P (Å) | P − R |
   |---|---|---|---|---|---|
   | 1 | C1–Cl | (0, 1) | 1.7428 | 2.9494 | +1.2065 |
   | 2 | Pd–Cl | (0, 12) | 2.5642 | 2.2577 | −0.3064 |
   | 3 | Pd–C6 | (6, 12) | 2.4609 | 2.9571 | +0.4963 |

   The resolver measured these from R and P at `dc2c614`, to 4 decimals. The driver never types them.
   - **Actives:** `InternalPrimitive(kind="bond", atoms=<pair>, weight=1.0)`, the form `diff_reactant_product` gives its bonds.
   - **Raw direction:** `d_k = |P_i − P_j| − |R_i − R_j|` per active, in Å.
   - **Direction passed to the scanner:** `d / ‖d‖` ≈ (+0.9003, −0.2287, +0.3703). The scanner normalises it again (`bisection.py:230-236`), which is a no-op on a unit vector.
   - **Input check, before `run.json` is written:**
     - R's and P's symbols equal the fixture's `r_run.xyz` order;
     - atom 0 is Cl, atom 1 is C, atom 6 is C and atom 12 is Pd;
     - the signs of `d` are (+, −, +), TJ's stated direction.

     A failure prints `MEASURE 2r pd_oa_arcl INPUT reason=<…>` and exits 4, with nothing written.
   - **Not equal weights.** The direction is the R→P change, never `±1` per active, and never item 2's rule.
   - **`run.json` records:**
     - `actives` (atoms, label, and `relaxed_diff_action`: `breaking` for 1 and 3, `null` for Pd–Cl);
     - `r_active_values` and `p_active_values` (Å);
     - `direction_raw` and `direction_unit`;
     - the sha256 of R and P under `inputs`.

2. **The plan: one pair, `(2r, pd_oa_arcl)`.**
   - **(a) Start:** R, as in item 2.
   - **(b) Scan:** `measure._build(2, "BracketedBisectionScanner")`, then `.scan(objective, x0, actives, direction_unit, trajectory_path=<run dir>/scan.xyz, **measure._kwargs(2, "BracketedBisectionScanner.scan"))`. These are item 2's calls with only the actives and the direction changed.
   - **(c) Search:** only if the scan's `converged` is true, meaning it bracketed a ridge.
     - The driver writes `prfo_start.xyz` (the scan's `best_coords`).
     - It then calls `measure._search_and_check(run, recorder, best_coords, fields)` unchanged: P-RFO with an exact Hessian at item 1(b)'s defaults, then the IRC and the reaction check.
     - `irc_reaction_match` is `_reaction_match(symbols, relaxed diff, report)`, which is what TJ asked for. `declared_reaction_match`, against the fixture's declared bonds, is informational.
   - **(d) Outcome:**
     - `scan:<stop_reason>` if the scan did not bracket;
     - otherwise `_search_and_check`'s outcome: `verified` iff P-RFO `converged`, `irc_verified`, `n_below_cutoff == 1` and `irc_reaction_match`; else `not_verified:<first failing condition>`.
   - **(e) Recorded in `run.json`:**
     - `scan`: item 2's fields (`converged`, `stop_reason`, `n_records`, `bracket`, `best_displacement`, `best_index`, `best_energy_eh`, `step_cutoff`, `final_step`, `initial_step_resolved`, `direction`, `q0_active_values`, `error`, `bystander_pair`, and per record `step_idx`, `displacement`, `energy_eh`, `phase`, `outcome`, `relax_converged`, `active_values`);
     - when the search ran, `_search_and_check`'s `prfo`. Its `n_negative_eigenvalues` and `followed_eigenvalue` are one entry per P-RFO step, which is TJ's per-step negative-eigenvalue count. Also `irc` (with each side's `stop_reason`), `irc_reaction_match` and `declared_reaction_match`;
     - `stages`: per stage that ran, its `stop_reason`, its `stage_wall_s` and its counts (item 0);
     - the totals: `counts`, `wall_s`, `exit`, `stop_reason`, `outcome`, `status: finished`.
   - **(f) Geometries in `<run dir>`:**
     - `scan.xyz`: every scan record, written by the scanner. Each frame's comment carries `energy_eh` (`nan` at a wall) and the active values;
     - `prfo_start.xyz` and `ts.xyz` (the P-RFO start and end), when the search ran;
     - `irc_forward.xyz` and `irc_backward.xyz`, when the IRC ran;
     - `history.json`: every evaluation, tagged by part.
   - **`run.json`'s header:**
     - `item: "2r"`, `rxn`;
     - `command`: `["python", "research/cores/v0.7.0/tools/measure_2r.py"]`;
     - `inputs` (repo-relative path → sha256 of every file read);
     - `settings`: item 3's table;
     - `xtb_version`, `eta_tsopt_version`.

     Error text is passed through `measure.scrub`.

3. **Every limit named (mission §6).** `run.json`'s `settings` is `measure.settings_record(2)`, byte-equal to item 2's, plus a `"2r"` block.
   - **The `"2r"` block** labels `actives` and `direction` as `source: "measurement"`, with `why`: "TJ item 2r: actives C1-Cl, Pd-Cl, Pd-C6 and the normalised R->P change of their lengths, read from r_relaxed.xyz and p_relaxed.xyz; item 2 took the fixture's declared bonds with equal weights".
   - **These are the only settings that differ from item 2.** Each limit below has its value and source. "Item 2" means it equals item 2's recorded value, which for every keyword is the package default.
   - **Scanner,** `BracketedBisectionScanner` (all `default`, as item 2):
     - `initial_step=None`, which resolves to `max(0.1, 2 × step_cutoff)`; the resolved value is recorded;
     - `contraction=0.5`, `max_total_disp=0.85`, `max_points=60`, `uphill_tolerance=1e-6`;
     - `fmax=FMAX_SCAN` = `FMAX_PHYSICAL`/10 = 7.34986e-5 Eh/Å;
     - `max_relax_steps=200`.
   - **`.scan` keywords** (`default`, as item 2): `masses=None`, `k_eff=None`, `motif_max_bound=None`, `bystander_exempt=()`.
   - **Scanner module constants** (fixed, not arguments):
     - active-bond wall: 1.55 × the radius sum (`_WALL_FACTOR`);
     - bystander cleave: 1.38 × (`_CLEAVE_FACTOR`);
     - bonded: ≤ 1.30 × (`COVALENT_FACTOR`);
     - `_DEFAULT_INITIAL_STEP` = 0.1.
   - **Each scan point's frozen relax,** built inside the scanner:
     - `GeodesicMinimizer(fmax=FMAX_SCAN, max_steps=200, frozen_primitive_indices=<the actives>)`;
     - `trust_radius` at its default `TRUST_RADIUS_MAX` = 0.15 Å, floor `TRUST_RADIUS_MIN` = 1e-10;
     - `initial_hessian="identity"` (default).
   - **The walls, bystanders and reach along this direction** (radius sums from `COVALENT_RADII_ANG`, computed by the resolver):

     | bond | radius sum | wall (1.55 ×) | at R | reach at disp +0.85 | reach at disp −0.85 |
     |---|---|---|---|---|---|
     | C1–Cl | 1.740 | 2.697 | 1.743 | 2.508 | 0.978 |
     | Pd–Cl | 2.190 | 3.394 | 2.564 | 2.370 | 2.758 |
     | Pd–C6 | 1.950 | 3.022 | 2.461 | 2.776 | 2.146 |

     - **No wall can be crossed within ±0.85.** The C–Cl wall (2.697 Å) lies at displacement ≈ 1.06, beyond `max_total_disp`. The risk TJ's DO names, "a ridge past the C–Cl wall reads as a wall", therefore shows up here as the scan running out of room (`no_barrier_found`), not as a wall.
     - **The bystanders watched at R** that involve Pd or Cl are Pd–C1 (1.136 ×; it cleaves at 1.38 × = 2.691 Å, and in P it is 2.007 Å), Pd–P13 (1.023 ×) and Pd–P17 (1.009 ×). The scanner computes this set itself.
   - **P-RFO,** `GeodesicPRFOOptimizer` (all `default`, as item 1(b)):
     - `trust_radius=0.15`, `fmax=FMAX_PHYSICAL`, `max_steps=100`, `max_hessian_refreshes=3`;
     - `initial_mode=None`, which follows the lowest mode (item 2's `why`);
     - exact Hessians: 1 at the start and at most 3 refreshes, so **at most 4**;
     - module constants: refresh radius 1e-3 Å, refresh streak 3, negative eigenvalue below −1e-6;
     - trust radius capped at `TRUST_RADIUS_MAX` = 0.15 Å.
   - **IRC,** `IRCVerifier` (item 1(c)):
     - `mode="frequencies"` (`required`);
     - `masses=None`, `rigid_modes="auto"`, `displacement=0.15`, `imag_cutoff_cm1=-50.0`, `eig_cutoff=-1e-3`, `distinct_tol=0.1` (`default`);
     - 1 exact Hessian.
   - **The IRC's minimiser,** per side:
     - `GeodesicMinimizer(fmax=FMAX_PHYSICAL (required), max_steps=200, trust_radius=0.15, frozen_primitive_indices=(), initial_hessian="identity")`;
     - **at most 200 steps per side.**
   - **Calculator:** item 0.
   - **Bound on gradient runs,** an estimate from item 2's Pd rate (666 gradients in 248 s, ≈ 0.37 s each including relax overhead):
     - scan ≤ 60 × 201 = 12,060;
     - P-RFO ≤ 100 + 4 × 126;
     - IRC ≤ 126 + 2 × 201.

     That is ≤ ≈ 13,200 xtb gradient runs, **≤ ≈ 80 min, and ≈ 5–15 min if it brackets in ~10 points.** The measured wall is recorded.

4. **The host job: one, at the next free slot,** after `<tools>`, from the project root:
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/measure-2r-pd_oa_arcl-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-measure-2r-pd --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_2r.py > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) is not an attempt: run the same command again.
   - **Exit 4** (input check) is not an attempt either. Stop and hand back; do not edit anything to make it pass.
   - **Any other exit** is the run's result and is recorded.

5. **One attempt.** A failure is recorded with its stop reason and is never retried, tuned or re-run with another setting. `<run dir>`, once written, is never deleted or edited.

6. **The report: `measure_2r.py --report`** writes `research/cores/v0.7.0/measure-2r/MEASURE_2r.md`. `MEASURE.md` is slice 21's, and this slice neither regenerates nor edits it.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-2r -->` and `<!-- END GENERATED: measure-2r -->`, and is byte-deterministic:
     - the `MEASURE 2r …` line;
     - then every result field as `key=value`, using `measure_report._fields` unchanged (floats at 6 significant figures; a long list shown as its length and last entry);
     - the line `MEASURE 2r missing` if `<run dir>/run.json` is absent or not `finished`.
   - **Exit:** 0 when the run is present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# Item 2r: A2 on Pd with relaxed actives (not a gate attempt)` with the two markers.
   - **The reading,** written by the builder below the block, states the result (or the failure and its stop reason) and then, by these rules fixed in advance, what it says next to item 2's Pd result:
     - **The scan moved uphill** in the reaction's direction (positive displacements recorded uphill, no walls): the item 2 failure was the actives, not the scanner.
     - **A bracket, then `verified`:** A2 from the relaxed reactant reaches the Pd OA saddle without the band. This bears on DIAGNOSIS's causes 1 and 3, as slice 21 item 2's rule states.
     - **A bracket, then `not_verified`:** name the first failing condition. If the IRC ends match the declared bonds but not the relaxed diff, say so (cause 4).
     - **`no_barrier_found`:** the ridge lies beyond `max_total_disp` along this direction (C–Cl > 2.508 Å). State the last active values reached.
     - **Any other stop:** its reason and the record where it happened.
     - **Every claim** carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

7. **Tests: `tests/unit/test_measure_2r.py`,** with `no_network`, `guard_home` and `tmp_path`, and no GFN2. Each one runs on LEPS, the core surrogate or synthetic geometries, with the driver's paths redirected into `tmp_path` (as `test_measure.py` does):
   - `test_refuses_existing`: an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_direction_from_data`: on synthetic R and P (with the indices' elements and chosen distances), the recorded `direction_raw` equals P − R per active, and `direction_unit` is that over its norm. The direction passed to the scanner equals `direction_unit` (a spy on `scan`). The raw values are signed and unequal.
   - `test_direction_not_equal_weights`: the direction passed to the scanner is not proportional to any vector of `±1` entries, and differs from item 2's rule applied to the same actives.
   - `test_input_check`: each of a swapped element, a different atom order and a flipped sign gives exit 4 with nothing written under `<run dir>`.
   - `test_settings_recorded`: `run.json`'s `settings` equals `measure.settings_record(2)` plus the `"2r"` block, whose `actives` and `direction` are `measurement` with a non-empty `why`. Every other entry is item 2's.
   - `test_run_records`: the full driver path on LEPS or the surrogate, forced once through each branch (a scan that brackets, then P-RFO and the check; and one that does not). It writes every field of item 2(e) with `status: finished`, the geometries of item 2(f) for the branch taken, and `stages` whose counts sum to `counts`. Every output is byte-identical across two runs except `wall_s` and `stages.*.stage_wall_s`.
   - `test_report_regenerates`: the report's block is byte-stable across two runs, and text after the block is kept; a missing run gives `MEASURE 2r missing` and exit 1.
   - `test_slice21_tools_unchanged`: `measure.py`, `measure_report.py` and `test_measure.py` have the blob ids they have at `dc2c614` (`git rev-parse dc2c614:<path>` equal to `git hash-object <path>`).
   - `test_committed_run`: if `<run dir>/run.json` is tracked, it has `item: "2r"` and `status: finished`, and no tracked file under `research/cores/v0.7.0/measure-2r/` holds a home path. At `<tools>`, with nothing committed yet, it holds vacuously and says so in its docstring.

8. **Committed,** each by explicit path:
   - `measure_2r.py` and `test_measure_2r.py` (at `<tools>`);
   - `<run dir>`'s `run.json`, `history.json`, `scan.xyz`, and whichever of `prfo_start.xyz`, `ts.xyz`, `irc_forward.xyz` and `irc_backward.xyz` the run wrote;
   - `MEASURE_2r.md`.

   Nothing else a run wrote is committed.

9. **Hand-back** to the lead:
   - the `MEASURE 2r` line, verbatim;
   - the scan's records (displacement, energy, outcome, active values);
   - the outcome, and each stage's stop reason, counts and wall;
   - the reading's summary;
   - the `<tools>` sha and the final sha;
   - the log path.

   The lead turns it into TJ's update. Nothing in this slice proposes or makes the wiring change, or runs 2r on another reaction.

## 3. Implementation Plan (Task List)

- [x] Wait until slice 21 is closed (audited or stopped by the lead), so its directory, tools and records are settled. Record `Start` (HEAD). (Wait overridden by the lead ruling on qitem-20261209015147-51e8f7b8; Start 8176cd0.)
- [x] Write `measure_2r.py` and `tests/unit/test_measure_2r.py`, tests first. Run `uv run pytest tests/unit/test_measure_2r.py tests/unit/test_measure.py`, then the oracle.
- [x] Commit the two files alone, by explicit path: that is `<tools>`. No host job before this commit.
- [x] Submit the one host job (item 4) and log its exit.
- [x] Run `measure_2r.py --report`, then write the reading under the block.
- [x] Commit the run files and `MEASURE_2r.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, slice 21's `measure.py`, `measure_report.py` or `tests/unit/test_measure.py`, or anything under `research/cores/v0.7.0/measure/` (including `MEASURE.md`).
- **DO NOT** edit `run_metal.py`, `band_guess.py`, `spin_check.py`, `gate_report.py`, the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any fixture under `tests/data/`, or any shipped table.
- **DO NOT** treat the run as a gate attempt. **DO NOT** change any gate rule, PASS rule, fixture or default, or start a second Phase G (mission §5.12, §6).
- **DO NOT** run 2r on any reaction but `pd_oa_arcl`, or add any other item.
- **DO NOT** type a distance or a direction component. The driver reads them from R and P; the only typed values are the three atom pairs.
- **DO NOT** substitute equal weights, item 2's `±1` rule or any other direction if the scanner refuses this one. Record the refusal and hand back.
- **DO NOT** change any setting from item 2's value (item 3). **DO NOT** pass `--max-grad-calls`.
- **DO NOT** retry, resume, delete or re-run the recorded pair, or change a setting after a result. `exit: 75` and exit 4 are not attempts.
- **DO NOT** run GFN2 outside the host queue, or at a charge or multiplicity other than the fixture's.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.
- **DO NOT** propose, prototype or make the router wiring change. It is a later replan.

## Proof contract

- [ ] `<tools>` (the driver and its test) is committed before the host job's log is opened.
- [ ] `uv run pytest tests/unit/test_measure_2r.py tests/unit/test_measure.py -v` PASSES every item 7 test and every slice 21 test, unchanged.
- [ ] One host-job exit is recorded with its log path, not `75` and not `4` at the end.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_2r.py --report; echo $?` prints the `MEASURE 2r` line and exits 0.
- [ ] `run.json` has `status: finished`, the actives, `r_active_values`, `p_active_values`, `direction_raw` and `direction_unit`. Its `r_active_values` and `p_active_values` equal item 1's table to 4 decimals. `settings` equals item 3's (`::test_committed_run`, `::test_settings_recorded`).
- [ ] `git diff --exit-code <Start> -- src/ tools/ research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py tests/unit/test_measure.py research/cores/v0.7.0/measure research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/gate_report.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form tests/data/` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/measure_2r.py`, `tests/unit/test_measure_2r.py`;
  - paths under `research/cores/v0.7.0/measure-2r/`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:**
  - `git rev-list --objects <Start>..HEAD | grep -E 'tests/data/heldout/ru/TS_(cis|trans)'; echo "guard path exit: $?"` prints nothing and `exit: 1`;
  - §5.16 step 7's blob-id line, with `<Start>..HEAD` for `<ref>`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/cores/v0.7.0/measure-2r research/cores/v0.7.0/tools/measure_2r.py tests/unit/test_measure_2r.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure-2r research/cores/v0.7.0/tools -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0.
- [ ] The hand-back quotes the `MEASURE 2r` line verbatim.

## Source material

- Mission §2.4 R11, R12; §5.12; §5.16 step 7; §6 (the limits rule).
- TJ, advisor row `qitem-20261208201224-b0260920c01412b5`: "Agreed. Let's try this change for Pd only then provide me an update." Lead's stage row `qitem-20261208201319-60e601a5`.
- Slice 21's SPEC, items 0–2 and 8–12, and its tools at `dc2c614`: `research/cores/v0.7.0/tools/measure.py` (`SETTINGS`, `settings_record`, `_build`, `_kwargs`, `Run`, `Recorder`, `_search_and_check`, `item2`, `_load_tool`, `run_item`, `_line`) and `measure_report.py` (`_fields`, `render`).
- Item 2's Pd record: `research/cores/v0.7.0/measure/2-a2-prfo/pd_oa_arcl/run.json` (`scan.records`, `scan.direction`, `stop_reason: relaxation_failed`).
- Inputs: `research/cores/v0.7.0/pd_oa_arcl/H/band/{r_relaxed,p_relaxed}.xyz`; `tests/data/metal/pd_oa_arcl/H/{fixture.json,r_run.xyz,p_run.xyz}`.
- Code, read-only:
  - `src/eta_tsopt/scan/bisection.py`: `:48-54` (constants), `:96-139` (scanner settings), `:230-236` (direction: any finite, non-zero vector, normalised), `:284-295` (walls and bystanders), `:376-382` (the wall crossing), `:437-442` (the point relax);
  - `scan/ridge.py` (`_run_out_of_room`), `scan/records.py` (`write_trajectory`);
  - `opt/prfo.py` (`:35-37`, the per-step `n_negative_eigenvalues`), `opt/minimize.py` (`:30-39`);
  - `router/universal.py` (`_reaction_match`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R12, spec-only): TJ's item 2r, Pd only. One host job, actives and direction from the relaxed end points, every other setting at item 2's value; no `src/` edit, no slice 21 edit, no gate attempt.

## Dependencies

- OPR.0.7.0.21 (21-phase-g-measurements): `measure.py` and `measure_report.py`, imported unchanged, and item 2's Pd record, which this run is read against.
