---
id: OPR.0.4.0.3
slice: 03-ci-neb-b1
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add ClimbingImageNEB (improved tangent, FIRE, 2-norm climbing switch, worker-built objectives on serial/thread/process), NEBResult and find_ts_b1 (band IDPP seed with per-image fallback via idpp_seed, CI-NEB, unchanged P-RFO and IRC), export the B1 names, and prove AC3 on LEPS from the collinear minima."
depends_on: [OPR.0.4.0.1, OPR.0.4.0.6]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/neb_idpp.py, src/eta_tsopt/opt/__init__.py, tests/unit/test_ci_neb.py, tests/unit/test_ac3_b1_leps.py, tests/unit/test_package.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0031, ADR-0032, ADR-0033]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: CI-NEB and the B1 pipeline (`ClimbingImageNEB`, `NEBResult`, `find_ts_b1`); AC3

## Intent

Add to `src/eta_tsopt/opt/neb_idpp.py`:
- **`ClimbingImageNEB`.** An improved-tangent climbing-image NEB in Cartesian coordinates,
  optimised by FIRE. It runs on serial, thread or process executors, and each image evaluation
  builds its `Objective` inside the worker and returns its call count.
- **`NEBResult`.**
- **`find_ts_b1`.** The IDPP seed from `idpp_seed` (slice 06: band IDPP by default, per-image only
  if the band does not converge; TJ's Q5-A, replan R3), then CI-NEB, then the unchanged
  `GeodesicPRFOOptimizer` from the climbing image, then the unchanged `IRCVerifier`, returning one
  `TSResult`.

It also exports the B1 names from `eta_tsopt.opt`. It is proven by mechanics tests and by AC3 on
LEPS from the two collinear minima.

**Ledger node:** `saddle_search`. The design annex is `missions/release-0.4.0/SPEC.md` §5.6 and
§5.8. Everything needed is restated here.

**Replan R3** (mission §2.4). This slice now builds after slice 06 and seeds B1 with `idpp_seed`.
It records the seed path in `diagnostics["idpp"]`, and exports slice 06's names. On LEPS the band is
the linear path exactly, so AC3's evidence (P1) is unchanged (P6: max |band − linear| = 0, converged
at iteration 0).

**Open question (Q4, row `qitem-20261206194431-eb007997566b0cdc`; gates nothing).** `K_SPRING` is
compiled as 0.1 Eh/Å² (Q4-A). Under Q4-B only this slice's default changes (to 0.1/27.211386245988),
and AC3 is re-run.

## 1. The Confidence Mandate

**Score: 9/10.** AC3 was prototyped (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p1_ac3_cineb.py`,
`p1b_ac3_cineb_2norm.py`, `EVIDENCE.md` P1), with this exact tangent, force, switch and FIRE:
- **K = 9, k = 0.1, 2-norm switch:** the band converged in 69 iterations, 641 gradient calls, and
  the climbing image landed 2.73e-3 Å from the saddle. The P-RFO converged 2.2e-5 Å from it, and
  the IRC verified at −1580.9 cm⁻¹.
- **Over K ∈ {4, 5, 8, 9, 10, 15} and k ∈ {0.1, 0.00367}:** the climbing image landed ≤ 6.97e-3 Å
  from the saddle, and the P-RFO converged ≤ 3.03e-4 Å from it.

**What holds it below 10.** The prototype is not the shipped code, and the process executor was not
prototyped (the probe's pattern is reused).

Questions to reach 10: none that gate this slice.

## Mini-requirements

1. **The constants** (`Final`):
   - `K_SPRING = 0.1` (Eh/Å²);
   - `CI_SWITCH_FPERP = 0.15 / HARTREE_EV` and `FMAX_CI = 0.05 / HARTREE_EV` (Eh/Å; `HARTREE_EV`
     from `eta_tsopt.units`);
   - `NEB_EXECUTORS = ("serial", "thread", "process")`;
   - `NEB_STOP_REASONS = ("converged", "max_iter", "calculator_error")`.
2. **`ClimbingImageNEB(*, k_spring=K_SPRING, ci_switch_fperp=CI_SWITCH_FPERP, fmax_ci=FMAX_CI,
   max_iter=1000, dt0=0.1, dt_max=1.0, max_atom_step=0.1, executor="serial", max_workers=None)`.**
   - **Validation.** Positive finite floats; `max_iter` an int ≥ 1; `executor` in `NEB_EXECUTORS`;
     `max_workers` required (an int ≥ 1) for thread and process, ignored for serial. Anything else
     raises `ValueError`.
   - **`.optimize(calculator, template, path) -> NEBResult`.** `path` is `(K + 2, 3N)` with K ≥ 1,
     finite, and N = `template.n_atoms`, else `ValueError`.
     0. **Iterations.** One iteration evaluates every interior image once, computes the forces,
        checks the switch and the stop, then takes one FIRE step. `n_iter` counts iterations, so
        `n_grad_calls == 2 + K·n_iter`.
     1. **Evaluation.** A module-level task `_evaluate_image(calculator, template, x)` builds
        `Objective(calculator, template)`, calls `at(x)` once, and returns
        `(energy_eh, gradient, n_grad_calls)`. Serial calls it directly; thread and process
        submit it.
        - **Process.** Pickle `calculator` and `template` once before the first round. Failure
          raises `ValueError("the process executor needs a picklable calculator and template:
          …")`.
        - **The pool.** One pool per `optimize()`: `ThreadPoolExecutor(max_workers)`, or
          `ProcessPoolExecutor(max_workers, mp_context=multiprocessing.get_context("spawn"))`,
          shut down in `finally`.
        - **Order.** Results are gathered in image order.
     2. **Endpoints.** Evaluated once, before the loop; never moved. `path[0]` and `path[-1]` come
        back `np.array_equal` to the input.
     3. **Tangent τ̂_i** (Henkelman & Jónsson 2000, improved tangent):
        - τ⁺ = R_{i+1} − R_i, τ⁻ = R_i − R_{i−1};
        - if E_{i+1} > E_i > E_{i−1}, τ⁺; if E_{i+1} < E_i < E_{i−1}, τ⁻;
        - otherwise, with ΔE_max = max(|E_{i+1} − E_i|, |E_{i−1} − E_i|) and ΔE_min the min:
          τ⁺ΔE_max + τ⁻ΔE_min if E_{i+1} > E_{i−1}, else τ⁺ΔE_min + τ⁻ΔE_max;
        - normalise. A norm < 1e-12 uses R_{i+1} − R_{i−1}; if that is also < 1e-12, the previous
          iteration's τ̂_i (at iteration 0, the unit of R_{i+1} − R_{i−1} of the input path).
     4. **Forces.**
        - **Interior:** F_i = −(g_i − (g_i·τ̂_i)τ̂_i) + k(‖R_{i+1} − R_i‖ − ‖R_i − R_{i−1}‖)τ̂_i.
        - **The climbing image:** F = −g + 2(g·τ̂)τ̂, with no spring (Henkelman, Uberuaga & Jónsson
          2000).
     5. **The switch** (the handoff's per-image norm).
        - **The quantity.** s = max over interior i of ‖g_i − (g_i·τ̂_i)τ̂_i‖₂, appended to
          `max_perp_force` every iteration.
        - **When.** At the first iteration with s < `ci_switch_fperp`.
        - **Then.** `climbing_index` = the interior image of highest energy at that iteration,
          fixed thereafter. `climb_started_at` = that iteration. Recompute that iteration's forces
          in climbing mode, and reset FIRE (v = 0, Δt = `dt0`, α = 0.1, the positive count = 0).
     6. **Stop.**
        - `converged` once climbing and max |F_ci component| < `fmax_ci`, checked after the forces
          of an iteration;
        - `max_iter` after `max_iter` iterations;
        - `calculator_error` on a `CalculatorError` from any image, with the band and energies of
          the last fully evaluated iteration kept.
     7. **FIRE** (Bitzek et al. 2006). N_min = 5, f_inc = 1.1, f_dec = 0.5, α₀ = 0.1, f_α = 0.99.
        - **P > 0:** v ← (1 − α)v + α‖v‖F/‖F‖; after N_min positive steps Δt ← min(Δt·f_inc,
          `dt_max`) and α ← α·f_α.
        - **Otherwise:** Δt ← Δt·f_dec, v ← 0, α ← α₀.
        - **The step.** Then v ← v + Δt F, and the step is Δt v, per interior image scaled so that
          no atom moves more than `max_atom_step` Å.
3. **`NEBResult`** (frozen dataclass):
   - `converged`, `stop_reason`;
   - `path` `(K + 2, 3N)` and `energies_eh` `(K + 2,)`, both read-only;
   - `climbing_index: int | None`, `tangent` `(3N,)` read-only (at the climbing image, else at the
     highest-energy interior image);
   - `n_iter`, `n_grad_calls` (the sum of the returned counts, endpoints included);
   - `max_perp_force: tuple[float, ...]`, `climb_started_at: int | None`.
4. **`find_ts_b1(calculator, template, x_r, x_p, *, coords_factory, idpp=None, idpp_fallback=None,
   neb=None, prfo_kwargs=None, irc_mode="frequencies", masses=None, irc_fmax=FMAX_PHYSICAL)
   -> TSResult`.**
   1. **Validation.** `prfo_kwargs` with key `initial_mode` or `coords` raises `ValueError` before
      any evaluation. `idpp` (an `IDPPBandInterpolator`) and `idpp_fallback` (an
      `IDPPInterpolator`) default inside `idpp_seed`; `neb` defaults to `ClimbingImageNEB()`.
   2. **The band.** `seed = idpp_seed(x_r, x_p, band=idpp, per_image=idpp_fallback)`;
      `band = neb.optimize(calculator, template, seed.path)`.
   3. **A band calculator error** returns a `TSResult` at the highest interior image of
      `band.path`, with no P-RFO:
      - `converged=False`, `method_used="idpp_ci_neb_prfo"`, `tier_used="none"`;
      - `energy_ha` its energy, `irc_verified=False`, `imaginary_freq_cm1=None`;
      - the counts = `band.n_grad_calls`, 0;
      - `diagnostics` = {`stop_reason`: `"calculator_error"`, `idpp`, `neb`}.
   4. **Otherwise** x₀ = the climbing image (else the highest interior image). Run
      `GeodesicPRFOOptimizer(coords_factory(), initial_mode=band.tangent,
      **(prfo_kwargs or {})).optimize(Objective(calculator, template), x₀)`.
   5. **The IRC.** If the P-RFO converged: `report = IRCVerifier(lambda:
      GeodesicMinimizer(coords_factory(), fmax=irc_fmax), mode=irc_mode,
      masses=masses).verify(Objective(calculator, template), ts_x)`, then `IRCVerifier.attach`.
   6. **The result.** The returned `TSResult` is the P-RFO's (with the IRC attached), copied with:
      - `method_used="idpp_ci_neb_prfo"`;
      - `n_grad_calls` = band + P-RFO, and `n_hess_calls` = P-RFO;
      - `diagnostics["idpp"]`:
        - `method` (`"band"` or `"per_image"`), `band_converged`, `band_n_iter`, `band_fmax`;
        - `per_image_converged` (a list, or `None` when the band was used);
        - `perturbed_images` (a list, from the chosen path);
        - `max_adjacent_rmsd_ratio` (a float, of the chosen path).

        The band-error result in 4.3 carries the same `idpp` dict.
      - `diagnostics["neb"]` = {`converged`, `stop_reason`, `n_iter`, `n_grad_calls`,
        `climbing_index`, `climb_started_at`, `max_perp_force` (list), `energies_eh` (list),
        `climbing_coords` (list of 3N floats: the P-RFO's start x₀)}.

      No ndarray or dataclass goes into `diagnostics`.
   7. **The docstring** says:
      - `converged` is the P-RFO's flag;
      - a B1 result is a verified TS only when `converged and irc_verified`;
      - a non-converged band is still handed to the P-RFO and recorded in `diagnostics["neb"]`.
5. **Exports** (`src/eta_tsopt/opt/__init__.py`, added to `__all__`): `IDPPInterpolator`,
   `IDPPPath`, `IDPPBandInterpolator`, `IDPPBandPath`, `IDPPSeed`, `idpp_seed`,
   `IDPP_SEED_METHODS`, `ClimbingImageNEB`, `NEBResult`, `NEB_STOP_REASONS`, `find_ts_b1`,
   `kabsch_align`.
   `tests/unit/test_package.py` is updated only if it pins `__all__`.
6. **Mechanics tests** (`tests/unit/test_ci_neb.py`; LEPS, the two relaxed collinear minima of
   requirement 7, the `idpp_seed` seed with K = 9, unless stated; on LEPS that is the band, equal
   to the linear path):
   - (a) **Serial.** `stop_reason == "converged"`, `climbing_index` interior, the endpoints
     `array_equal` to the input, and `n_grad_calls == 2 + 9·n_iter`. Each iteration evaluates
     every interior image exactly once; the switch recomputes forces from those gradients with no
     new call.
   - (b) **Serial vs thread** (`max_workers=3`): `np.array_equal` paths and energies, equal
     `n_grad_calls`, `n_iter` and `climbing_index` (F19).
   - (c) **Process smoke** (`max_workers=2`, `max_iter=3`): `array_equal` path and energies vs
     serial at `max_iter=3`, and equal `n_grad_calls` (F6, F8).
   - (d) **A calculator that raises `CalculatorRunError`** on its 20th call gives
     `stop_reason == "calculator_error"`, with a finite path and no exception.
   - (e) **Validation errors:** a bad executor, a missing `max_workers`, K = 0, a wrong width, an
     unpicklable calculator with process.
   - (f) **The switch.** `climb_started_at` is the first index with `max_perp_force` <
     `CI_SWITCH_FPERP`, and the climbing image is the highest-energy interior image at that
     iteration (the test records energies through a tiny calculator wrapper or recomputes them).
   - (g) **`find_ts_b1`** with `prfo_kwargs={"initial_mode": …}` raises `ValueError`, and makes no
     calculator call (a counting wrapper).
7. **AC3** (`tests/unit/test_ac3_b1_leps.py::test_ac3_b1_finds_leps_saddle_and_irc`).
   - **The endpoints.** Relax each with `GeodesicMinimizer(GeodesicInternals(["H"]*3),
     fmax=FMAX_PHYSICAL)` from A = (0,0,0), B = (r₁,0,0), C = (r₁ + r₂,0,0), at (r₁, r₂) = (0.742,
     2.0) and (2.0, 0.742). Prototype result: (0.7423, 2.5601) and the mirror.
   - **The run.** `find_ts_b1(LEPSCalculator(), leps_state(x_r), x_r, x_p, coords_factory=lambda:
     GeodesicInternals(["H"] * 3))`, with the defaults.
   - **Assert:**
     - `diagnostics["idpp"]["method"] == "band"` and `diagnostics["idpp"]["band_converged"]`
       (R3);
     - `diagnostics["neb"]["converged"]`;
     - the climbing image's two bond lengths, from `diagnostics["neb"]["climbing_coords"]`,
       within 0.02 Å of `LEPS_SADDLE_R_ANG` (prototype 2.7e-3);
     - `result.converged`;
     - both bonds of `result.ts_molecule` within 5e-3 Å of 0.915613 (prototype 2.2e-5);
     - the angle > 178°;
     - `result.irc_verified`;
     - `result.n_hess_calls ≥ 1`;
     - the IRC ends on opposite sides: sorted by r_AB, one end has r_AB ≈ 0.742 ± 5e-3 and
       r_BC > 1.5, the other the mirror;
     - `−1700 ≤ result.imaginary_freq_cm1 ≤ −1450`.
   - **Print** `AC3 idpp=<method> neb=converged ci_dev=<d:.2e> ts_dev=<e:.2e> angle=<a:.2f> irc=True
     freq=<f:.1f> n_grad=<n> n_hess=<m>`.

## 3. Implementation Plan (Task List)

- [ ] Constants, `_evaluate_image`, `ClimbingImageNEB` (tangent, forces, switch, FIRE, executors,
  pool lifetime) and `NEBResult`.
- [ ] `find_ts_b1` and its docstring.
- [ ] Exports in `opt/__init__.py`.
- [ ] `tests/unit/test_ci_neb.py` (a)–(g), and `tests/unit/test_ac3_b1_leps.py`.
- [ ] Run the oracle, and report the new tests' time (the mission budget is ≤ 30 s for all of
  v0.4.0's tests).

## 4. The Negative Space (Constraints)

- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference anything under
    `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
  - **DO NOT** read Sella's or ASE's source, or any NEB implementation. Build from Henkelman,
    Uberuaga & Jónsson, J. Chem. Phys. 2000, 113, 9901; Henkelman & Jónsson, J. Chem. Phys. 2000,
    113, 9978; and Bitzek et al., Phys. Rev. Lett. 2006, 97, 170201.
- **Composed classes.** **DO NOT** change `GeodesicPRFOOptimizer`, `IRCVerifier`,
  `GeodesicMinimizer`, `Objective`, `TSResult`, or anything in `prfo.py`, `irc.py`, `minimize.py`,
  `objective.py`, `types.py`, `probe/`, `scan/`, `coords/` or `calculators/`.
- **Objectives.** **DO NOT** share one `Objective` between images or threads. **DO NOT** count calls
  in the parent for process tasks.
- **AC3.** **DO NOT** start AC3 from a bent geometry, or loosen its tolerances (0.02 Å, 5e-3 Å,
  178°).
- **Files.** **DO NOT** edit files outside `src/eta_tsopt/opt/neb_idpp.py`,
  `src/eta_tsopt/opt/__init__.py`, the two new test files and (only if it pins `__all__`)
  `tests/unit/test_package.py`.

## Proof contract

- [ ] `tests/unit/test_ci_neb.py` passes (a)–(g).
- [ ] `tests/unit/test_ac3_b1_leps.py::test_ac3_b1_finds_leps_saddle_and_irc` passes. Its qa proof
  records the `PASSED` line and the `AC3 …` line.
- [ ] Slices 01–02's tests and all existing unit tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.2 Q4; §2.3 F4, F6, F8, F12, F15, F19; §4 US-008,
  US-009; §5.6, §5.8, §5.9, §5.11, §5.12 P1; §7 R6, R7; §8 AC3.
- **Handoff.** `docs/handoff/v0.4.0.md` §2.2, §4 AC3.
- **Code.**
  - `src/eta_tsopt/opt/prfo.py` (`GeodesicPRFOOptimizer(initial_mode=…)`);
  - `src/eta_tsopt/opt/irc.py` (`IRCVerifier`, `attach`);
  - `src/eta_tsopt/probe/subspace_2n.py` (`_run_task` and `_run_round`, the executor pattern to
    follow, read-only);
  - `tests/unit/test_ac5_leps.py` (the IRC end checks).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p1_ac3_cineb.py`,
  `p1b_ac3_cineb_2norm.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (replan R3)

## Dependencies

- OPR.0.4.0.1 (01-idpp)
- OPR.0.4.0.6 (06-idpp-band): `idpp_seed` and the band names (replan R3)
