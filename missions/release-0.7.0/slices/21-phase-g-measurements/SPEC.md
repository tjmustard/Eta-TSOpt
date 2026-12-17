---
id: OPR.0.7.0.21
slice: 21-phase-g-measurements
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-08 against scaffold (hyper_scope slice create)"
created: "2026-12-08"
intent: "Write one recorded, one-shot, refusing measurement driver and a deterministic reporter under research/cores/v0.7.0/tools/ with their tests, then run TJ's B + A2 batch, with no src/ edit and no gate attempt: P-RFO from the band's guess (Pd, Rh), the A2 scanner then P-RFO from the relaxed reactant (Pd, Ni, Rh), probe diagnostics on Rh, the Pt frozen-Si-H relax, the Ni and Ru bands at max_iter 5000, Lanczos alone on Pd, and the Ru ligand N-H and charge against the local source TSs (counts only). That is 10 host jobs and one local read, every step, iteration, Hessian and trust setting named and recorded, reported in MEASURE.md against DIAGNOSIS.md's ranked causes."
depends_on: [OPR.0.7.0.19, OPR.0.7.0.20]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/measure.py, research/cores/v0.7.0/tools/measure_report.py, tests/unit/test_measure.py, "research/cores/v0.7.0/measure/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Phase G measurements: P-RFO from the guess, the A2 scanner, and the open experiments (no gate attempt)

## Intent

TJ chose **"B: test batch + A2 (Rec)"** (advisor row `qitem-20261208163048-0f80f4c2`, answering `qitem-20261208154656-03dac368ae952f45`). He also said, verbatim: "Right but that are built into TS repo. We spent time building a few", "Yes add the A2 scanner to option B", and on the Ru N–H, "TS checks vs source".

The finding behind the choice is in the wiring. The router cascade never calls `opt/prfo.py` on the caller's guess, and never calls the A1/A2 scanners: nothing under `src/eta_tsopt/router/` imports `eta_tsopt.scan`.

This slice measures; it fixes nothing. It writes:
- one recorded, one-shot, refusing measurement driver: `research/cores/v0.7.0/tools/measure.py`;
- a deterministic reporter: `research/cores/v0.7.0/tools/measure_report.py`;
- their tests.

It then runs the advisor's seven items:
- items 1–6 as **10 host jobs**;
- item 7 as one local read with no calculator.

The output is `research/cores/v0.7.0/measure/MEASURE.md`. For each item it gives the result, or the failure with its stop reason, and what that says about each cause DIAGNOSIS.md ranks. The lead turns the hand-back into the advisor's page for TJ.

**None of these runs is a gate attempt.** No gate rule, PASS rule, fixture or default changes, and no `src/` file is edited. The drivers call existing `eta_tsopt` functions as they are. The wiring (P-RFO from the guess, the scanner as a cascade tier) is a later replan, after TJ reads the measurements.

Mission `release-0.7.0` §2.4 R11, §5.12, §6 (the limits rule); `research/cores/v0.7.0/DIAGNOSIS.md` at `a579453` (audited PASS at `f1e1b8a`): "Proposed first change" and "Open, not measured" 1–6.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The runs are fixed in advance:**
  - the seven items, the reactions for each and the 10 host jobs;
  - every input file;
  - every step, iteration, Hessian and trust setting, each by name and value, with whether it is the package default or set for this measurement (TJ's rule, mission §6);
  - the outcome rule per item, and which result bears on which ranked cause, copied from DIAGNOSIS.md before any run.
- **The proof does not depend on the results:** it passes when the runs happened and are recorded truthfully. A failed search is a measurement, recorded with its stop reason.
- **Below 10:**
  - the results are unknown until the runs finish, which is the point;
  - **the trust radius per step is not exposed by the package.** `GeodesicMinimizer` reports only `trust_radius_initial` and `trust_radius_final`. Item 3 records those two, plus each evaluation's step length as a proxy labelled `step_len_proxy`. A per-step trust-radius history would need a `src/` change, which R11 excludes. That gap is named for the lead, not filled.

## Mini-requirements

**Words used below:**
- **`<rxn>` dir:** the committed Phase G run, `research/cores/v0.7.0/<rxn>/H/`.
- **declared bonds:** the forming and breaking bonds of `diff_reactant_product(symbols, r_run, p_run)` on the committed fixture `tests/data/metal/<rxn>/H/{r_run,p_run}.xyz`. These are the run goldens slice 08 tested (`tests/unit/test_metal_fixtures.py` `RUN_GOLDEN`).
- **relaxed diff:** `diff_reactant_product(symbols, r_relaxed, p_relaxed)` on `<rxn> dir/band/{r_relaxed,p_relaxed}.xyz`. This is the diff the Phase G route checked against.
- **the usual check:** see item 1(c).

**Units** are those of the package: Å, Hartree, Eh/Å; `FMAX_PHYSICAL` = 0.02 eV/Å.

0. **The driver, the reporter and their tests, built and committed before any host job.** Its sha is `<tools>` in `PROOF.md`. From that commit on, both tools are frozen for this slice.
   - **`research/cores/v0.7.0/tools/measure.py --item <1-7> --rxn <rxn>`:** runs one (item, rxn) pair of the plan below and refuses every other pair (exit 2).
     - **Refusal.** If `research/cores/v0.7.0/measure/<item dir>/<rxn>/run.json` exists, it prints `MEASURE <item> <rxn> REFUSED reason=exists` and exits 2. It does this before constructing any calculator, as `run_metal.py` does.
     - **Record first.** It writes `run.json` with `"status": "started"`, the exact command and every setting, before the first calculator call. On every outcome it rewrites the same file with the results.
     - **A started but unfinished `run.json` still counts as the attempt.** It is never deleted.
   - **The item directories** (`<item dir>`): `1-prfo-guess`, `2-a2-prfo`, `3-probe`, `4-pt-frozen`, `5-band-iter`, `6-lanczos`, `7-ru-nh`.
   - **The calculator** is built explicitly: `XTBCliCalculator(method="gfn2", solvent=None, n_threads=1, binary=None, timeout_s=3600.0)`.
     - `binary=None` resolves `ETA_TSOPT_XTB`.
     - Every argument is its signature default, as the `route --calc xtb` backend uses it.
     - Charge and multiplicity are read from `tests/data/metal/<rxn>/H/fixture.json` (all `0`, `1`; mission §5.10).
     - Exact Hessians are xtb finite differences: package constant `_FD_STEP_BOHR = 0.005`, 6 × atoms gradient runs each.
   - **A recording wrapper** sits between the calculator and every `Objective`. It forwards `evaluate(state, *, forces, hessian)` unchanged, and records per evaluation:
     - the energy;
     - the largest absolute gradient component in Eh/Å;
     - whether a Hessian was returned;
     - `step_len_proxy`, the Cartesian distance from the previous evaluated geometry, in Å.

     It counts `grad_calls` (evaluations that returned a gradient), `hess_calls` (that returned a Hessian) and `fd_gradient_runs` (the sum of the results' `fd_gradient_runs`).

     It is written as `history.json` in the run directory. It is code in the driver, not a package change.
   - **No silent default.** Every package object an item constructs is built with **every** keyword of its signature passed explicitly, from one `SETTINGS` table in the driver. The table holds the values below. `run.json` records each one as `{"value": …, "source": "default" | "required" | "measurement", "why": …}`:
     - `default`: the value equals the signature default (read with `inspect.signature`);
     - `required`: the signature has no default, and the value is stated here;
     - `measurement`: the value differs from the default, and `why` gives the reason.

     A test (item 8) fails if any parameter of any constructed signature is unrecorded, or if a label is wrong.
   - **`run.json` fields:**
     - `item`, `rxn`;
     - `command` (argv, repo-relative);
     - `inputs` (repo-relative path and sha256 of every file read);
     - `settings` (per object, as above);
     - `xtb_version` (the `xtb --version` line), `eta_tsopt_version`;
     - `status` (`started` | `finished`);
     - `exit`, `stop_reason`;
     - `counts` (`grad_calls`, `hess_calls`, `fd_gradient_runs`);
     - `wall_s`;
     - the item's result fields (below).

     Any error text has every absolute path under the home directory replaced by `<home>`. No committed file may hold a home path: `check_cores` scans `research/cores`, and so does `test_v070_runs.py::test_no_home_path_in_runs`.
   - **Exit codes:**
     - 0: the item ran and was recorded, whatever it found;
     - 1: the recorded run stopped on a calculator or coordinate error (still recorded);
     - 2: refused (exists, or not in the plan);
     - 3: item 7 only, the local Ru files are `ABSENT` or `FAIL:sha256`; nothing is written and nothing counts as an attempt.
   - **The `MEASURE` line.** On finishing it prints one line: `MEASURE <item> <rxn> exit=<e> stop=<reason> outcome=<…> grad=<n> hess=<n> fd_grad=<n> wall_s=<s>`.
   - **Loading.** It runs as `python -I`. It loads `ru_heldout.py` (item 7) by file path, as `tests/unit/test_heldout.py`'s `_tool` does, and never writes bytecode.
   - **Private router helpers.** It may import `eta_tsopt.router.universal._reaction_match`, an existing function, called as it is, for the usual check. It edits nothing in `src/`.

**The plan:** item, reactions, starting geometry and settings. Each item's run directory is `research/cores/v0.7.0/measure/<item dir>/<rxn>/`.

1. **P-RFO from the guess** (DIAGNOSIS "Proposed first change"; ranked cause 1). Reactions: `pd_oa_arcl`, `rh_52_re`.
   - (a) **Start:** `<rxn> dir/band/guess.xyz`, the climbing image the band handed the route.
   - (b) **Search:** `GeodesicPRFOOptimizer(GeodesicInternals(symbols), trust_radius=0.15, fmax=FMAX_PHYSICAL, max_steps=100, max_hessian_refreshes=3, initial_mode=None)`. Every value is a `default`.
     - Hessians: one exact Hessian at the start, then at most 3 refreshes, so **at most 4 exact Hessians** and **at most 100 steps**.
     - Fixed module constants, not arguments: refresh radius 1e-3 Å, refresh streak 3.
     - **`initial_mode=None`** follows the lowest mode. `find_ts_b1` passes the band's tangent, but Phase G did not record that tangent. This difference from `find_ts_b1` is stated in `run.json`'s `why`.
   - (c) **The usual check**, only if the search converged:
     - **The IRC.** `IRCVerifier(lambda: GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=200, trust_radius=0.15, frozen_primitive_indices=(), initial_hessian="identity"), mode="frequencies", masses=None, rigid_modes="auto", displacement=0.15, imag_cutoff_cm1=-50.0, eig_cutoff=-1e-3, distinct_tol=0.1)`. This is the router's `_check` with every value written out: 1 exact Hessian, then at most 200 steps per side. `fmax` and `mode` are `required`; the rest are `default`.
     - **The reaction match.** `irc_reaction_match` is `_reaction_match(symbols, <relaxed diff>, report)`. `declared_reaction_match` is the same function with the declared bonds; it is informational, for cause 4.
   - (d) **Outcome:**
     - `verified` iff the search `converged`, `irc_verified`, `n_below_cutoff == 1` and `irc_reaction_match` is true. These are the route conditions of §5.8's PASS rule, judged on this search.
     - `not_verified:<first failing condition>` otherwise.
   - (e) **Recorded:**
     - `run.json`: `prfo` (`converged`, `stop_reason`, `n_steps`, `n_hessian_refreshes`, `trust_radius_final`, `energy_ha`, `followed_eigenvalue`, `n_negative_eigenvalues`), `irc` (`irc_verified`, `n_below_cutoff`, `imaginary_freq_cm1`, `distinct`, `both_below_ts`), `irc_reaction_match`, `declared_reaction_match`;
     - geometries: `ts.xyz`, `irc_forward.xyz`, `irc_backward.xyz` (the last two when the IRC ran);
     - `history.json`.
2. **A2 scanner, then P-RFO** (TJ's addition; ranked causes 1 and 3; it does not use the band). Reactions: `pd_oa_arcl`, `ni_oa_arcl`, `rh_52_re`.
   - (a) **Start:** `<rxn> dir/band/r_relaxed.xyz`, the relaxed reactant.
   - (b) **Active primitives:** the declared bonds, as `InternalPrimitive` bonds. The direction is +1 for a breaking bond and −1 for a forming bond (the scanner normalises it).
     - pd: breaks Cl0–C1 and C2–Pd12.
     - ni: forms Cl0–Ni12; breaks Cl0–C1 and C2–Ni12.
     - rh: forms C0–C12; breaks C0–Rh and C12–Rh.

     The driver computes these from the fixtures and records them; it never types them.
   - (c) **Scan:** `BracketedBisectionScanner(initial_step=None, contraction=0.5, max_total_disp=0.85, max_points=60, uphill_tolerance=1e-6, fmax=FMAX_SCAN, max_relax_steps=200)`, then `.scan(objective, x0, actives, direction, masses=None, k_eff=None, motif_max_bound=None, bystander_exempt=(), trajectory_path=<run dir>/scan.xyz)`. Every value is a `default`.
     - Limits: **at most 60 points**, each a frozen relax of **at most 200 steps** at `FMAX_SCAN` = `FMAX_PHYSICAL`/10; total displacement at most 0.85.
     - `initial_step=None` means `max(0.1, 2 × step_cutoff)`, and `run.json` records the value it resolved to.
     - Fixed module constants: active-bond wall 1.55 × the radius sum, bystander cleave 1.38 ×.
   - (d) **Search:** only if the scan's `converged` is true (it bracketed a ridge), P-RFO starts from `best_coords` with item 1(b)'s settings, then item 1(c)'s check. This is the order `Subspace2NProber.run` uses for its scan case.
     - If the scan did not bracket, no P-RFO runs and the outcome is `scan:<stop_reason>`.
     - Otherwise the outcome is item 1(d)'s.
   - (e) **Recorded:**
     - `run.json`: `scan` (`converged`, `stop_reason`, `n_records`, `bracket`, `best_displacement`, `best_index`, `best_energy_eh`, `step_cutoff`, `final_step`, `initial_step_resolved`, the actives and direction, `q0_active_values`, and per record `step_idx`, `displacement`, `energy_eh`, `phase`, `outcome`, `relax_converged`, `active_values`);
     - the scan's own `scan.xyz` trajectory, which records where the ridge was bracketed;
     - item 1(e)'s fields and geometries when the search ran;
     - `history.json`.
   - **Known from the committed files, recorded rather than adjusted:** Pd's declared C2–Pd12 is already 3.014 Å in the relaxed reactant. That is 1.546 × its radius sum, just under the 1.55 × wall (DIAGNOSIS R1 `DIST`: ratio 1.189 to the 1.30 × cutoff). The Pd scan may therefore meet the wall at once. That is a result, never a reason to swap in the relaxed diff's Pd–C6.
3. **Probe diagnostics on Rh** ("Open, not measured" 1; ranked cause 5). Reaction: `rh_52_re`.
   - (a) **Start:** `<rxn> dir/band/guess.xyz`.
   - (b) **Actives:** the relaxed diff's bonds, as the router's tier 2:direct passes them (`[b.primitive for b in diff.bonds]`). `product_active_values` is each bond's length in `p_relaxed.xyz`.
   - (c) **Probe:** `Subspace2NProber(mode="relaxed", deltas=None, executor="serial", max_workers=None, pre_relax=True, fmax=FMAX_PROBE, max_relax_steps=200, slip_rmsd=0.25, max_slip_halvings=3, negative_curvature_threshold=1e-3)`, then `.probe(...)` only, not `.run`. Every value is a `default`.
     - Limits: each relax at most 200 steps at `FMAX_PROBE` = `FMAX_PHYSICAL`/100; at most 3 slip halvings; `deltas=None` means 0.03 Å per bond.
     - If the probe converges, its decision is recorded and nothing follows.
   - (d) **The pre-relax again, alone,** on the same objective type, to expose what the probe discards: `GeodesicMinimizer(GeodesicInternals(symbols, active_primitives=actives), fmax=FMAX_PROBE, max_steps=200, trust_radius=0.15, frozen_primitive_indices=range(len(actives)), initial_hessian="identity")`. These are the probe's `_relax` values; the `source` of `fmax` and the frozen indices is `measurement`, with `why` "replicates Subspace2NProber's pre-relax".
   - (e) **Recorded:**
     - from (c): `probe` (`converged`, `stop_reason`, the `error` message, which names the relax's own stop and its final gradient, and `n_grad_calls`);
     - from (d): `relax` (`stop_reason` of `minimize.STOP_REASONS`, `n_steps`, `n_rejected`, `trust_radius_initial`, `trust_radius_final`, `gradient_max`);
     - `history.json`: the gradient history and `step_len_proxy` for both (c) and (d), each evaluation tagged with its part;
     - the end of (d) as `relax_end.xyz`.
4. **Pt: is there a GFN2 η²-silane minimum?** ("Open, not measured" 2; ranked cause 2). Reaction: `pt_oa_sih`.
   - (a) **Start:** the constructed reactant `tests/data/metal/pt_oa_sih/H/r_run.xyz`. Si and H are `fixture.json`'s `eta2_atoms`, `[0, 7]`.
   - (b) **Set Si–H to 1.700 Å:** move H7 alone along the Si0→H7 unit vector so that Si0–H7 = 1.700 Å. Every other atom stays.
     - The 1.700 Å target is `measurement`, with `why` "advisor item 4: Si–H frozen near 1.7 Å".
     - `run.json` records the constructed Si0–H7 length.
   - (c) **Frozen relax:** `GeodesicMinimizer(GeodesicInternals(symbols, active_primitives=(bond 0–7,)), fmax=FMAX_PHYSICAL, max_steps=200, trust_radius=0.15, frozen_primitive_indices=(0,), initial_hessian="identity")`. The frozen index is `measurement`; `fmax` is `required`.
   - (d) **Release:** `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=200, trust_radius=0.15, frozen_primitive_indices=(), initial_hessian="identity")` from (c)'s end. These are the band tool's relax values, named.
   - (e) **Outcome:**
     - `stays` iff Si0–H7 is bonded (`covalent_graph`, ≤ 1.30 × the radius sum) at (d)'s end;
     - `falls_to_product` iff (d)'s end graph equals the graph of `p_run.xyz`;
     - `other` otherwise.
   - (f) **Recorded:**
     - `run.json`: both relaxes' `stop_reason`, `n_steps`, `converged` and `gradient_max`; Si0–H7, Pt–H7 and Pt–Si0 in Å and as a ratio to the cutoff after (b), (c) and (d); the bonds (d)'s end gains and loses against `r_run` and against `p_run`;
     - geometries: `frozen.xyz`, `released.xyz`;
     - `history.json`.
5. **Ni and Ru bands with a higher iteration limit** ("Open, not measured" 4; ranked causes 6 and 3). Reactions: `ni_oa_arcl`, `ru_22_form`.
   - (a) **Ends:** `<rxn> dir/band/{r_relaxed,p_relaxed}.xyz`, held fixed and not relaxed again. Ru's ends are the unconverged Phase G ones, as recorded.
   - (b) **Seed:** `idpp_seed(x_r, x_p, band=IDPPBandInterpolator(n_images=9, k_spring=1.0, ftol=1e-3, maxiter=2000, seed=0), per_image=IDPPInterpolator(n_images=9, gtol=1e-6, maxiter=2000, seed=0))`. Every value is a `default`: the constants `K_IMAGES`, `BAND_K_SPRING`, `BAND_FTOL`, `BAND_MAXITER`, `IDPP_GTOL` and `IDPP_MAXITER`, read from the module and recorded. A test proves this gives the same path as `idpp_seed(x_r, x_p)` (item 8).
   - (c) **Band:** `ClimbingImageNEB(k_spring=K_SPRING, ci_switch_fperp=CI_SWITCH_FPERP, fmax_ci=FMAX_CI, max_iter=5000, dt0=0.1, dt_max=1.0, max_atom_step=0.1, executor="serial", max_workers=None)`.
     - `K_SPRING` = 0.1; `CI_SWITCH_FPERP` = 0.15 eV/Å; `FMAX_CI` = 0.05 eV/Å.
     - **`max_iter=5000` is `measurement`.** `why`: "5 × the default 1000, about 9 × the 576 iterations of the slowest band that converged in Phase G (rh: (5186 − 2)/9); enough to show convergence or a plateau in `max_perp_force`, at an expected wall of about 20 min (Ni) and 90 min (Ru)."
     - Limit: **at most 2 + 9 × 5000 = 45,002 gradient calls**. Everything else is a `default`.
   - (d) **The guess:** the climbing image, else the highest interior image, by `band_guess.py`'s rule.
   - (e) **Recorded:**
     - `run.json`: `converged`, `stop_reason`, `n_iter`, `n_grad_calls`, `climbing_index`, `climb_started_at`, `image_energies_eh`, the seed's `method`, and the bonds the guess loses and gains against `r_relaxed` (`covalent_graph`);
     - `force_history.json`: `max_perp_force`, one value per iteration;
     - geometries: `guess.xyz`, and `band_final.xyz` (every image, multi-frame);
     - `history.json`.
6. **Lanczos alone on the Pd guess** ("Open, not measured" 6; ranked causes 6 and 3). Reaction: `pd_oa_arcl`.
   - (a) **Start:** `<rxn> dir/band/guess.xyz`.
   - (b) **Search:** `GeodesicLanczosRFO(GeodesicInternals(symbols), trust_radius=0.15, fmax=FMAX_PHYSICAL, max_steps=200, max_lanczos=6, hvp_epsilon=1e-4, hvp_epsilon_cartesian=1e-4, lanczos_tol_abs=1e-4, seed=0)`. Every value is a `default`, the same as tier 3 in Phase G: **at most 200 steps** and 6 Lanczos vectors per step. No IRC follows.
   - (c) **Recorded:**
     - `run.json`: `converged`, `stop_reason`, `n_steps`, `trust_radius_final`, `energy_ha`, and from the diagnostics `lambda_min`, `lambda_2`, `lanczos_iterations`, `lanczos_converged`, `lanczos_residual` and `n_hvp_gradient_calls`;
     - `curvature_history.json`: `lambda_min` and `lambda_2` per step;
     - `history.json`;
     - `lanczos_end.xyz`.
7. **Ru N–H against the source** ("Open, not measured" 3; ranked cause 4). Case: `ru_22_form`. **No host job and no calculator:** run as `uv run --frozen python -I research/cores/v0.7.0/tools/measure.py --item 7 --rxn ru_22_form`.
   - (a) **Inputs:**
     - the fixture `tests/data/metal/ru_22_form/H/r_run.xyz` and its `fixture.json` charge;
     - each source TS, `TS_trans` and `TS_cis`, read **only** through slice 20's helper (`ru_heldout.path("ru/TS_trans.xyz")`, and the same for `TS_cis`), which checks its sha256;
     - the source charge, from `SOURCES.md`'s line "Charge 0, multiplicity 1".
   - (b) **The comparison:**
     - Take each geometry's `covalent_graph`, remove every bond to Ru, and find the connected components.
     - The **S ligand** is the component that holds S. For it, report the formula, the number of H bonded to N, the number bonded to S, and the H count on each N and S as a sorted list.
     - The **NHC** is the component holding the carbon bonded to Ru that has two N neighbours. Report its formula and its N–H count.
     - For each whole system, report the total charge and the electron-count parity (Σ Z − charge). Say whether multiplicity 1 is parity-consistent.
     - `differ` lists the fixture's S-ligand N and S atom ids whose H count has no match in the source's multiset of N/S H counts. The fixture is committed, so fixture ids are allowed.
   - (c) **Output: counts, formulas, charges, parities and fixture ids only.**
     - Never a coordinate, distance, angle or any decimal number from a source file, and never a source atom index.
     - It is written to `run.json` and `compare.json` and nowhere else. The held-out bytes never reach the repository, and slice 20's push guard stays clean.
     - The modelled differences (N-methyl for N-aryl, H for the alkylidene substituent) are expected, and `compare.json` labels them `model`. The N–H and S–H counts on the S ligand are the question for TJ.
   - (d) **Missing files.** If either file is `ABSENT` or `FAIL:sha256`, exit 3 and write nothing. That is not an attempt: restore the files per `SOURCES.md` and run again.
8. **Tests: `tests/unit/test_measure.py`,** with `no_network`, `guard_home` and `tmp_path`, and no GFN2. Each one on LEPS, a synthetic surface or synthetic geometries:
   - `test_refuses_existing`: an existing `run.json` gives exit 2 and stays byte-identical, and no calculator is constructed.
   - `test_refuses_unplanned`: an (item, rxn) pair outside the plan gives exit 2.
   - `test_settings_cover_signatures`: for every object each item constructs, the recorded settings hold every parameter of its signature (except `self` and `coords`). Each label equals `default`, `required` or `measurement` as computed with `inspect.signature`.
   - `test_measurement_settings_named`: the only `measurement` settings are item 3(d)'s `fmax` and frozen indices, item 4's 1.700 Å target and frozen index, and item 5's `max_iter=5000`. Each has a non-empty `why`.
   - `test_items_record`: items 1–6's item functions on LEPS (or the core surrogate) inputs write `run.json` with every field above, `status: finished`, and counts equal to the wrapper's. Every output is byte-identical across two runs except `wall_s`.
   - `test_recorder_transparent`: the wrapper returns the calculator's results unchanged, and its `grad_calls` and `hess_calls` equal an `Objective`'s own counts over the same calls.
   - `test_idpp_explicit_equals_default`: item 5(b)'s explicit interpolators give the same seed path as `idpp_seed(x_r, x_p)`.
   - `test_error_text_scrubbed`: an error message holding a home path is recorded with `<home>`.
   - `test_item7_no_coordinates`: on synthetic fixture and source geometries, `compare.json` and `run.json` hold no decimal number (`\d\.\d`), and no coordinate token of the synthetic source. An absent root and a sha256 mismatch each give exit 3 with nothing written.
   - `test_report_regenerates`: the reporter regenerates `MEASURE.md`'s generated block byte-identically, from synthetic run directories and, once `MEASURE.md` is committed, from the committed ones.
   - `test_committed_runs`: every committed run directory is one of the plan's 11 (item, rxn) pairs. Each `run.json` has `status: finished` and names every setting with its source, and no tracked file under `research/cores/v0.7.0/measure/` holds a home path. Completeness (all 11) is the reporter's exit 0 in the proof; the test also holds at `<tools>`, when none is committed yet.
9. **The host jobs:** 10 jobs, run one at a time in the plan's order, from the project root, after `<tools>`:
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-measure-<item>-<family> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure.py --item <item> --rxn <rxn>
   ```

   | # | item | rxn | estimate (DIAGNOSIS rates: ≈ 0.13 s/gradient Pd/Ni, ≈ 0.22 s Rh; bands ≈ 4 min (Ni), ≈ 18 min (Ru) per 1000 iterations) |
   |---|---|---|---|
   | 1 | 1 | `pd_oa_arcl` | ≤ ≈ 1,130 xtb gradient runs (100 steps, 4 Hessians × 126, IRC Hessian + 2 × 201): ≤ ≈ 3 min |
   | 2 | 1 | `rh_52_re` | ≤ ≈ 1,430 (Hessians × 186): ≤ ≈ 6 min |
   | 3 | 2 | `pd_oa_arcl` | scan ≤ 60 × 201 = 12,060 + item 1's: ≤ ≈ 30 min; ≈ 5 min if it brackets in ~10 points |
   | 4 | 2 | `ni_oa_arcl` | as Pd: ≤ ≈ 30 min |
   | 5 | 2 | `rh_52_re` | ≤ ≈ 50 min; ≈ 9 min if it brackets in ~10 points |
   | 6 | 3 | `rh_52_re` | ≈ 2 × 201 expected (Phase G's pre-relax stopped at 201): ≈ 2 min; bounded by the probe's caps |
   | 7 | 4 | `pt_oa_sih` | ≤ 2 × 201: ≈ 1 min |
   | 8 | 5 | `ni_oa_arcl` | ≤ 45,002: ≤ ≈ 20 min |
   | 9 | 5 | `ru_22_form` | ≤ 45,002: ≤ ≈ 90 min |
   | 10 | 6 | `pd_oa_arcl` | ≤ 200 steps (Phase G tier 3: 2,061 calls): ≈ 5 min |

   **Total:** about 2.5 h expected, at most about 4.5 h if every scan uses all 60 points, plus host-queue time. Every figure is an estimate scaled from the Phase G records; the measured walls go in `run.json`.
   - **Exit codes.** `exit: 75` (host busy) is not an attempt: run the same command again. Any other exit is the run's result and is recorded.
   - **Logs** go outside the repository, at `$HOME/.hacf/ts-hacf/runs/v0.7.0/measure-<item>-<rxn>-<UTC stamp>.log`.
   - Item 7 is run locally after the 10 jobs, with no host job.
10. **One attempt per (item, rxn).** A failure is recorded with its stop reason and is never retried, tuned or re-run with another setting. A run directory, once written, is never deleted or edited.
11. **`research/cores/v0.7.0/tools/measure_report.py`** reads every `measure/<item dir>/<rxn>/run.json` and writes `research/cores/v0.7.0/measure/MEASURE.md`.
    - **The generated block** sits between `<!-- BEGIN GENERATED: measure -->` and `<!-- END GENERATED: measure -->`, and is byte-deterministic:
      - one `MEASURE …` line per pair, in the plan's order;
      - after each line, its item-specific fields as `key=value` (floats at 6 significant figures);
      - a `MEASURE totals grad_calls=<Σ> hess_calls=<Σ> fd_gradient_runs=<Σ> wall_s=<Σ> pairs=<k>/11` line;
      - a `MEASURE missing <item> <rxn>` line for any pair without a finished `run.json`.
    - **Exit:** 0 when all 11 pairs are present and finished, else 1. Text outside the block is kept byte for byte.
    - **The reading,** written by the builder below the block, under one heading per item. It states the result (or the failure and its stop reason), then what it says about each of DIAGNOSIS.md's six ranked causes the item bears on, by the rules fixed here:
      - **Item 1:** `verified` for at least one reaction supports cause 1 (the route lacked the step). Not verified for both does not rule cause 1 out, and points to causes 3 and 4. Pd IRC ends that both hold the broken C–Cl support cause 3 (a product-side barrier; "Open" 5). Rh with `declared_reaction_match` true and `irc_reaction_match` false supports cause 4.
      - **Item 2:** a `verified` saddle reached without the band supports causes 1 and 3 together: the wiring, and the band's guess. The scan's stop reasons and bracket say whether A2 can be a cascade tier for these complexes.
      - **Item 3:** the relax's stop `max_steps` with a falling gradient points to the cap (cause 6). `min_trust_radius`, or a gradient that stalls, points to the threshold or the calculator's noise (cause 5).
      - **Item 4:** `stays` means the starting geometry was the problem (cause 2 is construction). `falls_to_product` means GFN2 has no reactant of the assumed kind, and what to do is TJ's call.
      - **Item 5:** a band that converges points to the cap (cause 6). Broken ligand bonds that persist in the guess point to the interpolated path (cause 3).
      - **Item 6:** a `lambda_min` that stays negative over the last 50 steps, with a slowly falling gradient, points to the cap (cause 6). No stable negative mode points to the starting point (cause 3).
      - **Item 7:** the fixture S ligand carrying an N–H (or S–H) the source lacks, or the reverse, means the fixture is wrong (cause 4 for Ru). Matching counts mean GFN2 moves a real proton, and the Ru model needs TJ's decision. Either way the result goes to TJ to confirm, and no fixture is changed.

      Every claim in the reading carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`. A `high` claim cites a committed file it was read from.
12. **Committed,** each by explicit path:
    - the two tools and the test;
    - per run directory: `run.json`, `history.json` and the item's named files;
    - `MEASURE.md`.

    Nothing else a run wrote is committed. Item 7 commits only `run.json` and `compare.json`.
13. **Hand-back** to the lead:
    - the 11 `MEASURE` lines and the totals, verbatim;
    - the reading's per-item summary;
    - the `<tools>` sha and the final sha;
    - the log paths.

    The lead turns it into the advisor's page for TJ. Nothing in this slice proposes or makes the wiring change.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD at the slice's start). Write `measure.py`, `measure_report.py` and `tests/unit/test_measure.py`, tests first.
- [x] Run `uv run pytest tests/unit/test_measure.py`, then the oracle. Commit the three files alone, by explicit path: that is `<tools>`. No host job before this commit.
- [x] Submit the 10 host jobs in the plan's order, one at a time, and log each exit.
- [x] Run item 7 locally.
- [x] Run `measure_report.py`, then write the reading under the block.
- [x] Commit the run files and `MEASURE.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `src/`, `tools/`, or the frozen tools `run_metal.py`, `band_guess.py`, `spin_check.py` and `gate_report.py`.
- **DO NOT** edit the Phase G records (`research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/`), `GATE.md`, `DIAGNOSIS.md`, any fixture under `tests/data/`, or any shipped table.
- **DO NOT** treat any run as a gate attempt. **DO NOT** change any gate rule, PASS rule, fixture or default, or start a second Phase G (mission §5.12, §6).
- **DO NOT** retry, resume, delete or re-run a recorded (item, rxn), or change a setting after a result. `exit: 75` and item 7's exit 3 are not attempts.
- **DO NOT** pass `--max-grad-calls`. **DO NOT** construct any package object without every keyword stated (item 0). **DO NOT** use a setting this SPEC does not name.
- **DO NOT** write any Ru held-out coordinate, distance, decimal value or source atom index into the repository, or copy a held-out file anywhere. **DO NOT** read the held-out files except through `ru_heldout.py`.
- **DO NOT** run GFN2 outside the host queue, or at a charge or multiplicity other than the fixture's.
- **DO NOT** write an absolute or home path into a committed file, or write bytecode under `research/cores`.
- **DO NOT** propose, prototype or make the router wiring change. It is a later replan.
- **DO NOT** touch slice 20's files.

## Proof contract

- [ ] `<tools>` (the driver, the reporter and the test) is committed before the first host job's log.
- [ ] `uv run pytest tests/unit/test_measure.py -v` PASSES every item 8 test.
- [ ] Ten host-job exits are recorded, with log paths, none `75` at the end. Item 7's local exit is 0.
- [ ] `uv run --frozen python -I research/cores/v0.7.0/tools/measure_report.py; echo $?` prints 11 `MEASURE` lines and the totals, and exit 0.
- [ ] Every committed run directory has a `run.json` with `status: finished`, and every step, iteration, Hessian and trust setting named with its `source` (`::test_committed_runs`).
- [ ] `git diff --exit-code <Start> -- src/ tools/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/gate_report.py research/cores/v0.7.0/GATE.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/pd_oa_arcl research/cores/v0.7.0/ni_oa_arcl research/cores/v0.7.0/pt_oa_sih research/cores/v0.7.0/rh_52_re research/cores/v0.7.0/ru_22_form tests/data/` exits 0.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `research/cores/v0.7.0/tools/measure.py`, `research/cores/v0.7.0/tools/measure_report.py`, `tests/unit/test_measure.py`;
  - paths under `research/cores/v0.7.0/measure/`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **Item 7 carries no coordinates:** `::test_item7_no_coordinates` PASSED. `grep -cE '[0-9]\.[0-9]' research/cores/v0.7.0/measure/7-ru-nh/ru_22_form/compare.json` prints 0.
- [ ] **Push guard (mission §5.16 step 7), over this slice's commits:**
  - `git rev-list --objects <Start>..HEAD | grep -E 'tests/data/heldout/ru/TS_(cis|trans)'; echo "guard path exit: $?"` prints nothing and `exit: 1`;
  - the blob-id line, with `<Start>..HEAD`, prints nothing and `exit: 1`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/cores/v0.7.0/measure research/cores/v0.7.0/tools/measure.py research/cores/v0.7.0/tools/measure_report.py tests/unit/test_measure.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [ ] **Bytecode:** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` prints 0, and `find research/cores/v0.7.0/measure -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0.
- [ ] The hand-back quotes all 11 `MEASURE` lines verbatim.

## Source material

- Mission §2.4 R9, R10, R11; §5.8; §5.12; §5.16 step 7; §6 (the limits rule).
- `research/cores/v0.7.0/DIAGNOSIS.md` at `a579453`: Per-run table, (b), (c), (d), "Where 201 and 9002 come from", "Causes ranked by evidence", "Proposed first change", "Open, not measured" 1–6.
- TJ, advisor row `qitem-20261208163048-0f80f4c2`: "B: test batch + A2 (Rec)", "Yes add the A2 scanner to option B", "Right but that are built into TS repo. We spent time building a few", "TS checks vs source".
- Lead's stage row `qitem-20261208163146-2820e47773f653a0`.
- Templates: slice 09 (`run_metal.py`: a recorded, one-shot, refusing driver) and slice 10 (one host job per run, logs outside the repo, a deterministic reporter). Slice 19's claim tags. Slice 20's `ru_heldout.py`.
- Code, read-only:
  - `src/eta_tsopt/opt/prfo.py`, `scan/bisection.py`, `scan/records.py`, `probe/subspace_2n.py`;
  - `opt/lanczos.py`, `opt/minimize.py`, `opt/neb_idpp.py`, `opt/irc.py`;
  - `router/universal.py` (`_check`, `_reaction_match`, `_probe`), `calculators/xtb_cli.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R11, spec-only): TJ's B + A2. Seven measurement items, 10 host jobs plus one local read, every limit named, no `src/` edit, no gate attempt.

## Dependencies

- OPR.0.7.0.19 (19-phase-g-diagnosis): DIAGNOSIS.md, the ranked causes and the open experiments these items run.
- OPR.0.7.0.20 (20-ru-heldout-local): `ru_heldout.py`, the only reader of the Ru held-out TSs that item 7 compares against.
