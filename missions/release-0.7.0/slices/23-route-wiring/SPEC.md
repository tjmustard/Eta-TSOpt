---
id: OPR.0.7.0.23
slice: 23-route-wiring
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Add two route stages after 2:direct and before 3, run only with a reactant and product: guess (P-RFO from the caller's guess) and scan (the A2 scanner from the reactant with the relaxed diff's bonds and their signed R-to-P length change as the direction, then P-RFO from the bracket), both with P-RFO's first followed mode chosen by overlap with that reaction direction and a named Hessian-refresh limit of 33, every limit named; and make the CI-NEB keep a calculator error's text and the failing image's geometry; tested on test surfaces only, with no GFN2 and no gate run."
depends_on: [OPR.0.7.0.21, OPR.0.7.0.22]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: router
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/router/universal.py, src/eta_tsopt/opt/neb_idpp.py, tests/unit/test_router_wiring.py, tests/unit/test_router.py, tests/unit/test_ci_neb.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The route wiring: P-RFO from the guess and an A2 scanner stage, with the reaction-direction mode and a named refresh limit, and the band's error text kept (no gate run)

## Intent

TJ, verbatim (advisor row `qitem-20261209075917-9918d84a`, answering the lead's row `qitem-20261209030523-c17ab964a3fc00d1`): **"B: skip the tests and rebuild the whole route now."** Option B, as the lead put it to TJ: "go straight to the wiring replan. P-RFO from the guess, plus a scanner tier with relaxed-end bonds, every limit named. Then a second Phase G, which needs TJ's written waiver of 'one attempt'." TJ chose it against the recommendation (A).

**What the evidence says** (DIAGNOSIS.md cause 1; MEASURE.md items 1 and 2; MEASURE_2r.md):
- The cascade never runs P-RFO on the caller's guess and never calls the A2 scanner. Nothing under `src/eta_tsopt/router/` imports `eta_tsopt.scan` (`universal.py:67-75`, `:467-483`).
- P-RFO from the band's guess (item 1, Pd and Rh) and from the 2r ridge top (Pd) stopped on `max_hessian_refreshes` after 11, 25 and 12 of its 100 steps, mostly with **2** negative eigenvalues. It followed the lowest mode (`initial_mode=None`).
- A2 with the fixture's bonds hit walls (item 2). A2 with bonds and direction from the relaxed end points bracketed a Pd ridge 18.1 kcal/mol above its start (2r).

**This slice changes the package, with tests on test surfaces only:**
1. two new route stages, `guess` and `scan`, after `2:direct` and before `3`. They run only when the caller gives a reactant and a product;
2. two named P-RFO settings for those two stages: a refresh limit of 33, and the first followed mode chosen by overlap with the reaction direction over every active bond;
3. `ClimbingImageNEB` keeps the calculator error's text and the failing image's geometry.

**No host job, no GFN2 and no gate run.** The gate's recorded route command (`run_metal.py:104-124`: `route --guess … --reactant r_relaxed --product p_relaxed`) reaches the new stages unchanged. TJ has waived "one attempt" for exactly one more Phase G (**"Yes, OK a 2nd try"**, row `qitem-20261209080524-2d33ea3784245cea`), to run after this slice is built and after his Pt and Ru decisions are relayed. That run is a later slice, compiled once those answers arrive (mission §2.4 R13).

Mission `release-0.7.0` §2.4 R13, §5.0, §5.12, §5.19 T9, §6 (the limits rule).

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed here:**
  - where the stages sit, when they run, their start points, actives, direction and mode;
  - every step, iteration, Hessian, trust and point limit, each with its value and source (item 4);
  - the band's error record;
  - which audited tests may change, and how (item 6).
- **Checked by the resolver at `0b9b8b7`:**
  - the cascade and its stage rules (`universal.py:420-436`, `:438-458`);
  - P-RFO's refresh triggers (`prfo.py:207-226`);
  - the prober's `_mode_to_cartesian` (`subspace_2n.py:413-419`), which this slice reuses;
  - the scanner's arguments (`bisection.py:96-139`, `:226-236`);
  - the band's error path (`neb_idpp.py:938-939`);
  - the relaxed-diff bonds of the four reactions that have one (item 2's table);
  - `hyper_ledger.py impact` over the touched files: nodes `router`, `saddle_search`, `unmapped: []`.
- **Below 10:**
  - Whether these stages find GFN2 saddles on the metal complexes is unmeasured. That is the second Phase G's question, not this slice's.
  - The `scan` stage's actives are the relaxed diff's bonds only. 2r also drove Pd–Cl, which is bonded at both ends, and no general rule picks it out without a threshold fitted to one case (item 2). The question goes to the lead in R13's hand-back; it does not gate this build.

## Mini-requirements

**Words used below:**
- **diff:** `run.diff`, which is `diff_reactant_product(symbols, reactant, product)` on the caller's ends. At the gate, those are `r_relaxed.xyz` and `p_relaxed.xyz`, so the diff is the relaxed diff.
- **actives:** `[b.primitive for b in run.diff.bonds]`. That is every forming bond, then every breaking bond, in the diff's own order, and nothing else: no angle, no dihedral, no bond that is bonded at both ends.
- **direction:** `d_k = |x_P[i] − x_P[j]| − |x_R[i] − x_R[j]|` (Å) per active `(i, j)`, on the caller's reactant R and product P. **`u`** is `d / ‖d‖`. Each `d_k` is non-zero: a forming or breaking bond crosses the bonded cutoff (1.30 × the radius sum) between R and P.
- **reaction mode at `x`:** `_mode_to_cartesian(symbols, tuple(actives), x, u)`, imported unchanged from `eta_tsopt.probe.subspace_2n`. It is `pinv(B_active(x)) @ u`, the Cartesian move that changes the actives along `u`. P-RFO normalises it (`prfo.py:117-122`).
- **`FMAX_PHYSICAL`** = 0.02 eV/Å = 7.34986e-4 Eh/Å. **`FMAX_SCAN`** = `FMAX_PHYSICAL`/10.

1. **The cascade (`src/eta_tsopt/router/universal.py`).** The stage order becomes `1`, `2:projected`, `1.5`, `2:direct`, **`guess`**, **`scan`**, `3`.
   - **`_STAGES` gains** `"guess": ("guess", "guess_prfo")` and `"scan": ("scan", "scan_prfo")`, mapping to (`tier_used`, `method_used`).
   - **`_next_stage`:** `guess` and `scan` run when `run.diff is not None`. Each runs at most once, whatever ran before. They never run with `active_primitives` alone or with the molecule alone.
   - **Nothing before them changes.** A stage that succeeds still ends the cascade, so any route that succeeded before this slice returns the same result, stages and escalations. `3` stays last.
   - **The success check is the existing `_check`:** converged, IRC-verified (unless `irc=False`), and `_reaction_match` against the diff. Errors are contained by the existing `_run_stage` (`TSOptError`, `ValueError` after the first call).
   - **The `max_grad_calls` budget** applies to the new stages as to the others.
   - **The public `route` signature, `TSResult` and the CLI do not change.** The new `tier_used` values are `"guess"` and `"scan"`; eta reads no `tier_used` (checked at eta `473e4c5`, `git grep`, read-only).

2. **The `guess` stage: P-RFO from the caller's guess.**
   - **Start:** `run.x0`, the caller's molecule.
   - **Search:** `GeodesicPRFOOptimizer(GeodesicInternals(symbols), **settings).optimize(run.objective, run.x0)`. `settings` is item 3's, with `initial_mode` = the reaction mode at `run.x0`.
   - **Then `_check`.**
   - **`diagnostics["guess"]`** (JSON-plain, no NaN; `_plain` for floats) holds:
     - `actives`, a list of `{"atoms": [i, j], "action": "forming"|"breaking"}`;
     - `direction_raw`, which is `d`, and `direction_unit`, which is `u`;
     - `settings`, the resolved P-RFO keywords without `initial_mode`, plus `"initial_mode": "reaction_direction"`;
     - `prfo`, with `stop_reason`, `n_steps`, `n_hessian_refreshes`, `n_negative_eigenvalues` (per step), `followed_eigenvalue` (per step) and `mode_overlap`, all from the result's diagnostics.

   **The direction is computed once per route,** from R and P, and shared by `guess` and `scan`.

   **The scanner's direction (measured at `0b9b8b7` by the resolver, from the committed `research/cores/v0.7.0/<rxn>/H/band/{r,p}_relaxed.xyz`):**

   | reaction | actives (forming, then breaking) | `d` (Å) |
   |---|---|---|
   | `pd_oa_arcl` | breaking C1–Cl (0,1), Pd–C6 (6,12) | +1.207, +0.496 |
   | `ni_oa_arcl` | breaking C1–Cl (0,1), Ni–C2 (2,12) | +0.966, +0.546 |
   | `rh_52_re` | forming C0–C12, H13–Rh, H26–Rh; breaking C1–Rh | −2.041, −0.768, −0.724, +1.118 |
   | `ru_22_form` | forming C0–C7, Ru–H9, Ru–H40; breaking C0–Ru, Ru–N29, C7–H40 | −1.839, −0.871, −1.226, +0.631, +1.225, +1.139 |
   | `pt_oa_sih` | none: GFN2 relaxes R into P (cause 2) | — |

   - `pt_oa_sih`'s ends give no bond change, so `route` raises `ValueError` before any calculator call, as it does today (`matcher.py:315`).
   - Rh's and Ru's rows carry cause 4 (the relaxed ends are not the intended reaction). The stage takes the ends as given; fixing them is TJ's Ru decision and a later replan.

3. **The two P-RFO settings for `guess` and `scan` (TJ's B, named settings).** These are the keywords of `GeodesicPRFOOptimizer` for the two new stages. Stages `1`, `2:projected`, `1.5` and `2:direct` keep exactly what they pass today. The package default of `GeodesicPRFOOptimizer` (3) does **not** change.
   - **(i) `max_hessian_refreshes = 33`,** a new module constant `ROUTE_PRFO_MAX_HESSIAN_REFRESHES: Final = 33` in `universal.py`, with this docstring reason.
     - **The value:** ⌊`max_steps` / `_REFRESH_STREAK`⌋ = ⌊100 / 3⌋. A refresh for a wrong eigenvalue count needs 3 consecutive steps without exactly one negative eigenvalue (`prfo.py:214-216`). So 33 is the most such refreshes 100 steps can ask for.
     - **The reason:** with this limit, a search whose index stays wrong ends on the step limit, not on the refresh limit. All three measured searches stopped on today's 3 after 11, 25 and 12 of 100 steps.
     - **Not enough on its own:** refreshes after a rejected step (`prfo.py:207-212`) can still reach 33 first. That stop stays `max_hessian_refreshes` and is recorded.
     - **Cost:** at most 34 exact Hessians, each 6 × N xtb gradient runs (`_fd.py:19-21`): 126 for Pd, 186 for Rh, 288 for Ru.
   - **(ii) The first followed mode:** `initial_mode` = the reaction mode at the search's start, never `None`.
     - P-RFO then follows, at its first step, the eigenvector with the largest |overlap| with that direction, and afterwards the one nearest the mode it followed before (`prfo.py:233-241`, unchanged).
     - It replaces "the lowest mode", which item 1 and 2r followed.
   - **Precedence:** the caller's `prfo_kwargs` (already validated to exclude `initial_mode` and `coords`) apply on top of (i), as they do for the other stages. The CLI passes none, so the gate's route uses 33.
   - **The other P-RFO keywords** stay at the package defaults: `trust_radius=0.15`, `fmax=FMAX_PHYSICAL`, `max_steps=100`.

4. **The `scan` stage: A2 from the caller's reactant, then P-RFO from the bracket.**
   - **Scan:** `BracketedBisectionScanner(**scanner_kwargs).scan(run.objective, run.reactant, actives, u)`, with every `.scan` keyword at its default: `masses=None`, `k_eff=None`, `motif_max_bound=None`, `bystander_exempt=()`, `trajectory_path=None`.
   - **Did not bracket** (`converged` false): `outcome.reason = f"scan:{stop_reason}"`, and the cascade goes on to `3`.
   - **Bracketed:** P-RFO with item 3's settings and `initial_mode` = the reaction mode at `scan.best_coords`, from `scan.best_coords`, then `_check`.
   - **`diagnostics["scan"]`** holds:
     - `actives`, `direction_raw`, `direction_unit`;
     - `settings`: the scanner's resolved settings, with `initial_step_resolved` from `scan.diagnostics["initial_step"]`;
     - `converged`, `stop_reason`, `n_records`, `bracket`, `best_displacement`, `best_energy_eh`, `q0_active_values`, `bystander_pair`, `error`;
     - when P-RFO ran, `prfo` as in item 2.
   - **New constructor argument** `scanner_kwargs: Mapping[str, Any] | None = None`: the keywords of `BracketedBisectionScanner`. The constructor builds one scanner from it, so a bad setting raises `ValueError` before any route.
   - **Docstring changes:** the class's and module's docstrings name the two new stages and their order.

**Every limit the two new stages use (mission §6).** "default" means the package default, unchanged here.

| Where | Limit | Value | Source |
|---|---|---|---|
| P-RFO (`guess`, `scan`) | `max_steps` | 100 | default |
| | `max_hessian_refreshes` | **33** | **set here, item 3(i)** |
| | exact Hessians | ≤ 34 (1 + 33) | follows |
| | `trust_radius` (initial, and cap `TRUST_RADIUS_MAX`) | 0.15 Å | default |
| | `fmax` | `FMAX_PHYSICAL` | default |
| | `initial_mode` | reaction mode | **set here, item 3(ii)** |
| | refresh radius / streak / negative eigenvalue | 1e-3 Å / 3 / −1e-6 | module constants |
| A2 scanner (`scan`) | `initial_step` | `None` → max(0.1, 2 × step cutoff) | default |
| | `contraction` | 0.5 | default |
| | `max_total_disp` | 0.85 | default |
| | `max_points` | 60 | default |
| | `uphill_tolerance` | 1e-6 Eh | default |
| | `fmax` of each point | `FMAX_SCAN` | default |
| | `max_relax_steps` of each point | 200 | default |
| | the point relax | `GeodesicMinimizer(trust_radius=0.15, initial_hessian="identity")` with the actives frozen | default |
| | wall / bystander cleave / bonded | 1.55 × / 1.38 × / 1.30 × radius sum | module constants |
| IRC (existing `_check`) | `IRCVerifier` | `mode=irc_mode` ("frequencies" at the CLI); `displacement=0.15`, `imag_cutoff_cm1=-50.0`, `eig_cutoff=-1e-3`, `distinct_tol=0.1`, `rigid_modes="auto"` | defaults |
| | each side's minimiser | `GeodesicMinimizer(fmax=FMAX_PHYSICAL, max_steps=200, trust_radius=0.15)`; 1 exact Hessian | defaults |
| Route | `max_grad_calls` | `None` (the gate passes none) | default |

**Bound on calculator work per stage, for an N-atom system:**
- `guess`: ≤ 101 gradients + 34 Hessians (34 × 6N xtb gradient runs) + the IRC (1 Hessian, ≤ 2 × 201 gradients).
- `scan`: the scanner, ≤ 60 points × ≤ 201 gradients = 12,060, then the same as `guess`.
- **For Pd (N = 21),** at the measured ≈ 0.13 s per route gradient and ≈ 0.33 s per scan gradient: `guess` ≤ ≈ 11 min and `scan` ≤ ≈ 80 min. These are for the later gate replan's cost estimate; this slice runs neither.

5. **The band keeps its error (`src/eta_tsopt/opt/neb_idpp.py`).**
   - **`NEBResult` gains three fields,** at the end with default `None`, so every existing constructor call is unchanged:
     - `error: str | None`: `f"{type(exc).__name__}: {exc}"` of the `CalculatorError` that stopped the band;
     - `failing_image: int | None`: the row of `path` (0 to K + 1) whose evaluation raised. When several rows of one round raise, it is the lowest row; the serial executor stops there, and the pool's futures are read in row order;
     - `failing_coords: Vector | None`: that row's coordinates as they were sent to the calculator, shape `(3N,)`, Å, read-only.

     All three are `None` unless `stop_reason == "calculator_error"`. `path` and `energies_eh` still hold the last fully evaluated iteration, as documented today.
   - **Implementation:** `_round` reports which row raised, for example by wrapping the `CalculatorError` with the row in a private exception that `_run` unpacks. This covers both the end-point round and the iteration rounds. No other exception type is caught.
   - **`find_ts_b1`'s `neb_info`** gains `error`, `failing_image` and `failing_coords` (a list of floats, or `None`).
   - **Writing a file is the caller's job.** The frozen gate tools (`band_guess.py`, `measure.py`) are not edited. The later gate replan names the file its band tool writes. The text is stored unscrubbed; a recorder that writes it (as `measure.scrub` does) scrubs it.
   - **Not in this slice:** the per-step trust-radius history (MEASURE.md's other package finding). Neither item 3 setting reads it.

6. **Tests.** Every test uses `no_network`, `guard_home` and `tmp_path` and runs on a test surface (LEPS, the core surrogate, or a synthetic quadratic). None uses GFN2.
   - **New file `tests/unit/test_router_wiring.py`** (mapped to `router` by its `test_router*.py` glob):
     - `test_stage_order`: with R and P, and every earlier stage made to fail, `stages` is `[…, "2:direct", "guess", "scan", "3"]`. With `active_primitives` alone, or the molecule alone, neither new stage appears.
     - `test_guess_stage_succeeds`: a guess near a saddle (LEPS H3 or the surrogate) with R and P, and no cores or priors. `tier_used == "guess"`, converged, IRC-verified, `irc_reaction_match is True`, and `diagnostics["guess"]` has every field of item 2.
     - `test_scan_stage_succeeds`: with `guess` made to fail (a far guess or a patched stage), the scan from R brackets, P-RFO converges, `tier_used == "scan"` and the match is true. `diagnostics["scan"]` has every field of item 4.
     - `test_scan_no_bracket_escalates`: a scan that cannot bracket (for example `scanner_kwargs={"max_points": 2}`) gives the reason `scan:<stop_reason>`, and `3` runs.
     - `test_direction_and_mode`: a spy on `GeodesicPRFOOptimizer.__init__` records `initial_mode` and `max_hessian_refreshes` for each new stage. Checks:
       - `initial_mode` equals `_mode_to_cartesian(symbols, actives, start, u)`;
       - `direction_raw` equals P − R per active, with signs (+ breaking, − forming);
       - `direction_unit` is its unit vector;
       - `max_hessian_refreshes == 33`.

       A second spy shows that stages `1` and `2:direct` pass no `max_hessian_refreshes` and no `initial_mode` of this slice's (their calls are unchanged).
     - `test_mode_picks_reaction_not_lowest`: on a synthetic surface with two negative curvatures, where the reaction direction lies along the higher one, the first followed eigenvalue of the `guess` stage's P-RFO is the higher one (`diagnostics["guess"]["prfo"]["followed_eigenvalue"][0]`). Without `initial_mode` it would be the lowest, as `tests/unit/test_prfo.py::test_mode_following` shows.
     - `test_refresh_limit_constant`: `ROUTE_PRFO_MAX_HESSIAN_REFRESHES == 33 == 100 // 3`. `prfo_kwargs={"max_hessian_refreshes": 5}` reaches the new stages as 5.
     - `test_scanner_kwargs_validated`: a bad scanner setting raises `ValueError` in the constructor, with no calculator call.
     - `test_budget_reaches_new_stages`: a `max_grad_calls` spent before `guess` blocks it with the existing `budget` record.
     - `test_diagnostics_json_plain`: `json.dumps(result.diagnostics, allow_nan=False)` succeeds for a route through both new stages, including a scan with a wall (NaN energy) record.
     - `test_earlier_success_unchanged`: the routes of `test_ac1_router_tier1_direct_prfo`, `test_route_tier15_reactant_product` and `test_route_tier2_active_primitives` (rebuilt here, not edited there) give the same `stages`, `escalations` and `tier_used` as at `0b9b8b7`, and neither new key appears in `diagnostics`.
   - **Added to `tests/unit/test_ci_neb.py`** (audited; tests added, none edited):
     - `test_calculator_error_keeps_text_and_geometry`: a calculator that raises `CalculatorRunError("boom at image")` on a chosen interior row in iteration n gives:
       - `stop_reason == "calculator_error"`;
       - `error == "CalculatorRunError: boom at image"`;
       - `failing_image` is that row, and `failing_coords` equals the coordinates it was sent;
       - `path` and `energies_eh` are iteration n − 1's.

       The test runs with the serial and the thread executor.
     - `test_calculator_error_end_point`: the same for an end point (row 0), raised in the first round.
     - `test_no_error_fields_when_converged`: all three fields are `None` on a converged band and on a `max_iter` stop.
     - `test_find_ts_b1_neb_info_error`: `find_ts_b1`'s `diagnostics["neb"]` carries the three fields after a band calculator error.
   - **Audited tests that the new stages change** (mission §5.0, R13). Only in `tests/unit/test_router.py`, and only these tests: `test_f1_active_mismatch_skips_tier1`, `test_f3_error_after_calls_is_recorded`, `test_f3_every_stage_fails_without_raising` and `test_f5_reaction_mismatch_escalates`. They pass a reactant and a product, and their cascade reaches `3`.
     - **Allowed edits:**
       - the expected `stages`, `reasons`, escalation count and `tier_used` lines, changed to the new cascade;
       - or, where a test is about a stage after `guess`/`scan`, a `monkeypatch` making the two new stages fail, so the test keeps its purpose.
     - **Each edit is listed in `PROOF.md`** with the old and the new line, and why.
     - **Stop rule:** if any other audited test fails, the builder stops and hands back without editing it. This covers `tests/unit/test_cli_exits.py`, `tests/integration/test_universal_router.py` and every slice 21 or 22 test.

7. **The ledger.** The builder runs `python3 .agents/scripts/hypergraph_updater.py` as the execute skill states, for the blast radius. Every touched file is already mapped. The audit reconciles the `router` and `saddle_search` descriptions. Nothing edits `architecture.yml` by hand.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD). Run `uv run pytest tests/unit/test_router.py tests/unit/test_ci_neb.py tests/integration/test_universal_router.py -q` as the before state.
- [x] Write `tests/unit/test_router_wiring.py` and the four `test_ci_neb.py` tests first, and see them fail.
- [x] `neb_idpp.py`: the three `NEBResult` fields, `_round`'s row, and `find_ts_b1`'s `neb_info`.
- [x] `universal.py`: `_STAGES`, `_next_stage`, `_run_stage`'s map, the direction helper, `_guess`, `_scan`, `ROUTE_PRFO_MAX_HESSIAN_REFRESHES`, `scanner_kwargs`, and the docstrings.
- [x] Run the full suite. Make only item 6's allowed edits in `test_router.py`, or stop if another audited test fails.
- [x] Run the oracle, the blast-radius script and the proof checks. Commit by explicit path.

## 4. The Negative Space (Constraints)

- **DO NOT** run GFN2, submit a host job or run any part of Phase G. **DO NOT** write anything under `research/cores/`.
- **DO NOT** compile, build or stub a gate-run slice, driver or record. TJ's one extra Phase G (row `qitem-20261209080524-2d33ea3784245cea`) is a later slice, compiled after his Pt and Ru decisions are relayed (mission §2.4 R13).
- **DO NOT** change the package default of any keyword: `GeodesicPRFOOptimizer(max_hessian_refreshes=3)`, `BracketedBisectionScanner`, `GeodesicMinimizer`, `IRCVerifier`, `ClimbingImageNEB` and `Subspace2NProber` keep theirs. The two settings of item 3 apply to the `guess` and `scan` stages only.
- **DO NOT** change what stages `1`, `2:projected`, `1.5`, `2:direct` or `3` pass, their order, or the success check.
- **DO NOT** add an active beyond the diff's bonds, a threshold on bond-length change, or equal-weight directions.
- **DO NOT** edit `src/eta_tsopt/scan/`, `src/eta_tsopt/probe/`, `src/eta_tsopt/opt/prfo.py`, `cli.py`, `library/`, `tools/`, or any research tool (`run_metal.py`, `band_guess.py`, `measure.py`, `measure_2r.py`, `measure_report.py`, `gate_report.py`, `spin_check.py`).
- **DO NOT** edit an audited test except item 6's named ones in item 6's ways. **DO NOT** edit `tests/unit/test_prfo.py`, `test_measure.py`, `test_measure_2r.py`, `test_band_guess.py` or any fixture under `tests/data/`.
- **DO NOT** add a per-step trust-radius history. It is not asked for, and neither setting reads it.
- **DO NOT** touch the shipped tables, slices 11–17, or the pre-slice-12 replan's items.
- **DO NOT** write an absolute or home path into a committed file, or bytecode under `research/cores`.
- **DO NOT** push.

## Proof contract

- [x] `uv run pytest tests/unit/test_router_wiring.py tests/unit/test_ci_neb.py -v` passes every item 6 test.
- [x] `uv run pytest tests/unit/test_router.py tests/integration/test_universal_router.py tests/unit/test_cli_exits.py tests/unit/test_prfo.py tests/unit/test_measure.py tests/unit/test_measure_2r.py -q` exits 0.
- [x] Every `test_router.py` change is one of item 6's, listed in `PROOF.md` with the old and the new line.
- [x] `git grep -n 'ROUTE_PRFO_MAX_HESSIAN_REFRESHES: Final = 33' -- src/eta_tsopt/router/universal.py` prints one line. `git grep -n 'max_hessian_refreshes: int = 3,' -- src/eta_tsopt/opt/prfo.py` prints one line, showing the package default is unchanged.
- [x] `git diff --exit-code <Start> -- src/eta_tsopt/scan src/eta_tsopt/probe src/eta_tsopt/opt/prfo.py src/eta_tsopt/opt/minimize.py src/eta_tsopt/opt/irc.py src/eta_tsopt/cli.py src/eta_tsopt/library tools research tests/data tests/unit/test_prfo.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_band_guess.py` exits 0.
- [x] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `src/eta_tsopt/router/universal.py`, `src/eta_tsopt/opt/neb_idpp.py`;
  - `tests/unit/test_router_wiring.py`, `tests/unit/test_router.py`, `tests/unit/test_ci_neb.py`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [x] `python3 .agents/scripts/hyper_ledger.py impact --files src/eta_tsopt/router/universal.py,src/eta_tsopt/opt/neb_idpp.py,tests/unit/test_router_wiring.py,tests/unit/test_router.py,tests/unit/test_ci_neb.py` prints `unmapped: []`.
- [x] **Push guard (mission §5.16 step 7), over this slice's commits:** `git rev-list --objects <Start>..HEAD | grep -E 'tests/data/heldout/ru/TS_(cis|trans)'; echo "guard path exit: $?"` prints nothing and `exit: 1`.
- [x] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- src/eta_tsopt/router src/eta_tsopt/opt/neb_idpp.py tests/unit/test_router_wiring.py tests/unit/test_ci_neb.py; echo "homescan exit: $?"` prints `exit: 1` only.
- [x] The slice oracle exits 0.
- [x] The hand-back names the `Start` and final shas, the oracle's pass count, and every `test_router.py` edit.

## Source material

- Mission §2.4 R9–R13, §5.0, §5.12, §5.16 step 7, §6 (the limits rule).
- TJ, advisor row `qitem-20261209075917-9918d84a`: "B: skip the tests and rebuild the whole route now." TJ's waiver, row `qitem-20261209080524-2d33ea3784245cea`: "Yes, OK a 2nd try". Lead's stage row `qitem-20261209080034-17e4aa70`.
- `research/cores/v0.7.0/DIAGNOSIS.md` (causes 1–6; `route_hess=0`; "Proposed first change") at `a579453`.
- `research/cores/v0.7.0/measure/MEASURE.md`, items 1, 2 and 5, at `9cc44f3`/`c152fe0`.
- `research/cores/v0.7.0/measure-2r/MEASURE_2r.md` at `9755bf5`.
- Code at `0b9b8b7`, read-only except the two files this slice edits:
  - `router/universal.py`: `_STAGES` `:67-75`, `route` `:255-332`, `_next_stage` `:420-436`, `_run_stage` `:438-458`, `_check` `:615-634`;
  - `opt/prfo.py`: `:84-127` (settings), `:207-226` (refresh triggers), `:233-241` (mode following);
  - `probe/subspace_2n.py`: `:413-419` (`_mode_to_cartesian`), `:784-798`;
  - `scan/bisection.py`: `:96-139` (settings), `:226-236` (direction);
  - `opt/neb_idpp.py`: `:600-610` (`_evaluate_image`), `:662-696` (`NEBResult`), `:809-815` (`_round`), `:864-962` (`_run`), `:1040-1076` (`find_ts_b1`);
  - `research/cores/v0.7.0/tools/run_metal.py:104-124` (the gate's route command).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R13, spec-only): TJ's B. The route gains the `guess` and `scan` stages, with a P-RFO refresh limit of 33 and the reaction-direction mode. The band keeps its error text and failing geometry. No GFN2 and no gate run.

## Dependencies

- OPR.0.7.0.21 (21-phase-g-measurements): items 1, 2 and 5, the evidence for the stages, the two settings and the band fix.
- OPR.0.7.0.22 (22-pd-a2-relaxed-actives): item 2r, the evidence for the relaxed-end actives and direction.
