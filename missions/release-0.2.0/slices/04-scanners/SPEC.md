---
id: OPR.0.2.0.4
slice: 04-scanners
mission: release-0.2.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Build BracketedBisectionScanner (A2) and CartesianSingleCoordScanner (A1), which drive RidgeScan with frozen-primitive relaxations, apply the wall and bystander watchdogs, return a ScanResult on every outcome and write the trajectory when asked."
depends_on: [OPR.0.2.0.1, OPR.0.2.0.2, OPR.0.2.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: scanner
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/bisection.py, src/eta_tsopt/scan/__init__.py, tests/unit/test_bisection_scanner.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The A2 and A1 scanners

## Intent

Build `BracketedBisectionScanner` (A2: 1..N active geodesic primitives along a caller-given direction) and `CartesianSingleCoordScanner` (A1: one bond, relaxed in pure Cartesian coordinates), which drive `RidgeScan` with frozen-primitive relaxations, apply the wall and bystander watchdogs, return a `ScanResult` on every outcome, and write the trajectory when asked.

**Ledger node:** `scanner`. This slice writes `src/eta_tsopt/scan/bisection.py`, adds its exports to `src/eta_tsopt/scan/__init__.py`, and adds `tests/unit/test_bisection_scanner.py`. It uses, and does not change, slices 01–03 and every v0.1.0 module.

## 1. The Confidence Mandate

**Score: 9/10.** The point procedure, the watchdog order and the failure mapping are fixed by mission §5.1 and §5.4 (red-team F6, F10, F12, F18), and resolve's throwaway prototype ran the same procedure on LEPS H3 and on the C–C–H test surface under both A1 and A2 (`~/.hacf/ts-hacf/drafts/release-0.2.0/proto/`). The point below 10: the error paths (calculator, coordinate and relaxation failures) were not prototyped; they are tested here with fakes. Replan R1 (pre-build) added the non-finite-energy guard in US-005 step 4; it is a stop on an existing reason with a fake-driven test and does not move the score. Replan R2 (after the build halted on the proof item for an explicit `initial_step=0.1`) made US-002's cutoff comparison rounding-safe; it changes one predicate and adds one proof case, and does not move the score. Questions to reach 10: none.

## Mini-requirements

1. US-001 constants and constructors (`eta_tsopt.scan.bisection`):
   - `FMAX_SCAN = FMAX_PHYSICAL / 10` (≈ 7.35e-5 Eh/Å; red-team F7: keeps relaxation noise under TJ's 1e-6 Eh margin).
   - `BracketedBisectionScanner(*, initial_step: float | None = None, contraction: float = 0.5, max_total_disp: float = 0.85, max_points: int = 60, uphill_tolerance: float = 1e-6, fmax: float = FMAX_SCAN, max_relax_steps: int = 200)` and `CartesianSingleCoordScanner` with the same keywords. The constructor validates what it can without masses (`contraction` in [1/3 − 1e-12, 0.5], `max_total_disp` > 0, `max_points` ≥ 2, `uphill_tolerance` ≥ 0, `fmax` > 0, `max_relax_steps` ≥ 1, an explicit `initial_step` finite and > 0); else `ValueError`.
2. US-002 the A2 call: `scan(objective, x0, active_primitives, direction, *, masses=None, k_eff=None, motif_max_bound=None, bystander_exempt=(), trajectory_path=None) -> ScanResult`. `ValueError` (raised before any evaluation) when:
   - `x0` is not a finite (3N,) array for the objective's template;
   - `active_primitives` is empty, holds a `linear_bend`, holds two primitives with the same kind and atoms, or names an atom out of range;
   - `direction` does not have one finite entry per primitive, or its norm is 0;
   - an active `angle` at x0 is above `LINEAR_ANGLE_DEG` (175°) (red-team F18);
   - `masses` is given and is not N finite values > 0;
   - `motif_max_bound` has a key that is not an active bond (keys are `(min(i, j), max(i, j))`) or a value not finite and > 0;
   - a `bystander_exempt` pair is not two distinct in-range atoms;
   - an explicit `initial_step` is at or below the step cutoff, equality counted within rounding (red-team F1; replan R2): reject when `initial_step <= step_cutoff or math.isclose(initial_step, step_cutoff, rel_tol=1e-12, abs_tol=0.0)`. Why: TJ's C–C cutoff is 0.10 (Q1), but `compute_step_cutoff([24.0])` returns `2.4 / 24.0 = 0.09999999999999999`; the 1e-17 is a float artifact, not a different cutoff. This is the only place slice 04 compares a step with the cutoff; the contraction stops (`step <= step_cutoff`) are `RidgeScan`'s (slice 02, audited, unchanged), so an explicit `initial_step=0.2` with C–C masses takes one more contraction than the default `2 · step_cutoff` does (0.2 → 0.1 is above 0.09999999999999999). That is a finer bracket, still within TJ's cutoff, and is accepted (R2).
   The direction is normalised.
3. US-003 the A1 call: `CartesianSingleCoordScanner.scan(objective, x0, bond: tuple[int, int], *, masses=None, k_eff=None, motif_max_bound=None, bystander_exempt=(), trajectory_path=None) -> ScanResult`: the A2 procedure with `active_primitives = (InternalPrimitive(kind="bond", atoms=bond, weight=1.0),)`, `direction = (1.0,)`, and the relaxation on `CartesianDistanceCoordinates(N, i, j)` (slice 03). The same `ValueError`s apply. **No `GeodesicInternals` is constructed anywhere in an A1 scan** (TJ Q7).
4. US-004 setup (both scanners):
   - masses = `masses` or `default_masses(symbols)`; `diagnostics["masses_source"]` per slice 01;
   - `step_cutoff = compute_step_cutoff([m_a + m_b for (a, b) in map(mass_atoms, active)], k_eff)`;
   - `initial_step` = the explicit value, or `max(0.1, 2 · step_cutoff)` (red-team F1);
   - q0's active values: from the coordinate system built at x0 (A2: `GeodesicInternals(symbols, active_primitives=active)`, the first k values; A1: `values(x0)[0]`);
   - the bystander bond set from x0 (mission §5.4): pairs with d ≤ `COVALENT_FACTOR` × (r_a + r_b), minus the active bonds, minus `bystander_exempt`;
   - wall thresholds per active bond: `motif_max_bound[(min, max)]` if given, else `1.55 × (r_a + r_b)` (`COVALENT_RADII_ANG`).
5. US-005 one point (mission §5.1, in this order; red-team F12):
   1. **Wall test on the targets** (targets = q0 active + s · direction, dihedrals wrapped into (−π, π]): a wall when, for any active bond, target > threshold **and** the anchor's value ≤ threshold (red-team F5, crossing semantics). A wall is not relaxed: record it (`energy_eh = nan`, `relax_converged=False`, `coords` = the anchor's relaxed geometry, `active_values` = the targets, outcome `"wall"`) and call `RidgeScan.observe_wall()`.
   2. **Angle limit:** an active-angle target outside (0, `LINEAR_ANGLE_DEG`] (in radians) stops `coordinate_error` with `diagnostics["error"]` naming the angle; no relaxation.
   3. **Geometry:** a fresh coordinate system (A2: `GeodesicInternals(symbols, active_primitives=active)`; A1: `CartesianDistanceCoordinates`), `build(x_anchor)`, then `x_t = enforce(x_anchor, range(k), targets)`. A `CoordinateError` (from `build` or `enforce`) stops `coordinate_error`.
   4. **Relax:** `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_relax_steps, frozen_primitive_indices=tuple(range(k))).minimize(objective, x_t)`. Minimiser `converged` with a finite `energy_eh` → go on; minimiser `converged` with a non-finite `energy_eh` (NaN or ±inf) → stop `calculator_error` with `diagnostics["error"]` naming the non-finite relaxed energy, and `RidgeScan.observe_point` is **not** called (replan R1: `observe_point` counts a NaN as downhill, slice 02 US-004, so a NaN anchor would hide every later uphill point; `Objective.at` already rejects non-finite calculator output, so this guard is defence in depth against any other source); `calculator_error` / `coordinate_error` → the same scan stop with `diagnostics["error"]` from the minimiser; `max_steps`, `min_trust_radius` or any other non-converged reason → `relaxation_failed` (red-team F6).
   5. **Bystander check** on the relaxed geometry: a pair above `1.38 × (r_a + r_b)` stops `bystander_bond_cleaved`, `diagnostics["bystander_pair"] = (a, b)`.
   6. Otherwise record the point (outcome from `RidgeScan.observe_point(E)`, `active_values` from the relaxed geometry, `relax_converged=True`).
   - A point that stops the scan in steps 2–5 is recorded with outcome `"stopped"` (its energy and geometry are the minimiser's last good ones where it ran, else `nan` and the anchor geometry), and the scan ends with that reason and `converged=False`.
   - The non-finite-energy guard of step 4 applies to every relaxation, the pre-relax included: a non-finite E0 stops `calculator_error` before `RidgeScan.start`.
   - The **pre-relax** at s = 0 runs steps 3–5 at x0 with targets = q0's values, phase `"pre_relax"`, outcome `"start"`, then `RidgeScan.start(E0)`. If it fails, the scan ends with that reason, one `"stopped"` record, and the best fields per mission §5.6 (x0, the minimiser's energy, displacement 0.0, index 0).
6. US-006 the loop: `propose()`; a `Trial` → one point; a `Stop` → end. `converged = (stop_reason == "converged")`.
7. US-007 the result (`ScanResult`, slice 01): `best_*` from the record at `RidgeScan.best_index` (`best_molecule = objective.template.with_coordinates(best_coords)`); `bracket = bracket_of(records, best_displacement)`; `step_cutoff`; `final_step = RidgeScan.step`; `direction` (normalised, as a tuple); `active_primitives`; `q0_active_values`; `symbols`; `records`; `n_grad_calls`/`n_hess_calls` as deltas of the objective's counters over the scan; `wall_time_sec`.
8. US-008 `diagnostics`, every scan: `stop_reason`, `scanner` (`"A2"` or `"A1"`), `n_points` (records), `n_walls`, `restarted`, `peak_below_start` (`best_energy_eh < E0`, `False` when E0 is not finite), `initial_step` (the value used), `contraction`, `max_total_disp`, `max_points`, `uphill_tolerance`, `fmax`, `max_relax_steps`, `masses_source`, `provisional_angle_rule` (True when an `angle` or `dihedral` is active), `ts_version` (`eta_tsopt.__version__`); conditional `error`, `bystander_pair`, `trajectory_error`.
9. US-009 the trajectory: when `trajectory_path` is given, after the scan ends (every stop reason) call `result.write_trajectory(trajectory_path)`; an `OSError` is caught and stored as `diagnostics["trajectory_error"] = str(exc)`, and the scan still returns. No file is written when it is `None`.
10. US-010 failures return: no `CalculatorError`, `CoordinateError` or `OSError` from the trajectory leaves `scan()`; any other exception propagates.
11. US-011 exports from `eta_tsopt.scan`: `BracketedBisectionScanner`, `CartesianSingleCoordScanner`, `FMAX_SCAN`.

## 3. Implementation Plan (Task List)

- [x] `scan/bisection.py`: `FMAX_SCAN`, a shared private base (setup, the point procedure, the loop, the result) and the two public classes that differ only in the coordinate system and the call signature.
- [x] Exports in `scan/__init__.py`.
- [x] `tests/unit/test_bisection_scanner.py`; then the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **DO NOT** change `GeodesicMinimizer`, `GeodesicPRFOOptimizer`, `IRCVerifier`, `GeodesicInternals`, `CartesianCoordinates`, `LEPSCalculator` or slices 01–03's modules; a needed change goes to the lead.
- **DO NOT** construct `GeodesicInternals` in an A1 scan (TJ Q7).
- **DO NOT** call P-RFO or IRC from the scanner (TJ Q5).
- **DO NOT** hand a non-finite energy to `RidgeScan.observe_point` or `RidgeScan.start` (replan R1).
- **DO NOT** relax a wall point, or let a wall or a non-converged point become the anchor or the best (Q6, F6, F12).
- **DO NOT** drop records on a failed scan; **DO NOT** write a file unless `trajectory_path` is given; **DO NOT** raise for calculator, coordinate, relaxation or trajectory-I/O failures.
- **DO NOT** put test surfaces in `src/`.

## Proof contract

- [ ] `tests/unit/test_bisection_scanner.py`, on test-local surfaces (the C, C, H surface of mission §5.8 with the AC3 Morse f, and fakes):
  - every US-002 `ValueError` case, and that none of them calls the calculator (counter still 0);
  - default `initial_step` = 0.2 for C–C default masses and 0.24 for `masses=(1.0, 1.0, 1.0)`; an explicit `initial_step=0.1` with C–C default masses raises `ValueError` (cutoff 0.100); an explicit `initial_step=0.0999` with C–C default masses also raises `ValueError` (replan R2);
  - **wall order (F12):** on the AC3 Morse from R₀ = 1.70 (A2), the wall record at s = 0.8 has `energy_eh` NaN, `relax_converged` False, `coords` equal to the anchor record's coords, and the calculator call count did not change across it;
  - **crossing (F5):** on the same Morse surface from R₀ = 2.40 (above the 2.325 Å threshold at the start), the first trial lengthens the bond to 2.60 and is not a wall (it is relaxed and recorded `uphill`);
  - **`motif_max_bound`:** `{(0, 1): 2.0}` on the Morse from 1.70 turns the 2.1 trial into a wall;
  - **bystander (US-007 of the mission):** a test-local variant of the surface whose spectator term is 0.25·(r₁₂ − 1.60)² when r₀₁ > 2.0 Å (and 0.25·(r₁₂ − 1.09)² otherwise), on the Morse from R₀ = 1.70, stops at the 2.1 Å trial with `bystander_bond_cleaved` with `bystander_pair == (1, 2)`; with `bystander_exempt=((2, 1),)` it does not;
  - **failures return:** a calculator raising `CalculatorRunError` on its 5th call → `calculator_error`, records kept, the last record `"stopped"`; `max_relax_steps=1` from a strained start → `relaxation_failed` and `converged` False; an active angle stepped toward 180° (a test-local harmonic O, H, H surface, active angle (1, 0, 2) starting at 170°, direction (1.0,), `initial_step=0.2` rad, so the first target is 181.5°) → `coordinate_error` with `error` naming the angle and no relaxation at that trial;
  - **non-finite relaxed energy (replan R1):** on the Morse surface from R₀ = 1.70 (A2), monkeypatch `GeodesicMinimizer.minimize` so that the call for the first trial (the second call; the pre-relax is unchanged) returns the real result with `energy_eh=float("nan")` and `converged=True` (`dataclasses.replace`) → `stop_reason == "calculator_error"`, `converged` False, `diagnostics["error"]` mentions the non-finite energy, the records are kept (the pre-relax `"start"` record, then the last record `"stopped"`), and `observe_point` was never called (spy on `RidgeScan.observe_point`); the same patch on the pre-relax call stops `calculator_error` with one `"stopped"` record;
  - **A1 builds no `GeodesicInternals`:** monkeypatch `eta_tsopt.coords.geodesic.GeodesicInternals.__init__` to raise and run an A1 scan on the Morse surface to completion;
  - **no P-RFO:** monkeypatch `GeodesicPRFOOptimizer.optimize` to raise; both scanners complete;
  - **trajectory:** `trajectory_path=tmp_path / "s.xyz"` writes a file that `read_trajectory` returns equal to `result.records`; a path in a missing directory gives `diagnostics["trajectory_error"]` and no exception; no path → no file in `tmp_path`;
  - `diagnostics` holds every US-008 key on a converged scan and on each failure stop; `n_grad_calls` is a delta on a reused `Objective`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.2.0/SPEC.md`: §5.1 (how a point is made), §5.2 (A1/A2), §5.4 (watchdogs), §5.6 (contracts, diagnostics), §5.8 (test surfaces), §2.3 F1, F5, F6, F7, F10, F12, F14, F17, F18.
- TJ: Q5 (the scanner only brackets; keep the trajectory), Q6 option B (the wall), Q7 "Pure Cartesian (Rec)" (rows in the mission §2.1).
- `docs/handoff/v0.2.0.md` §2.2–§2.3 (the relaxed point and the watchdogs; the formula and flip condition there are superseded by TJ, mission §2.1).
- Code: slices 01–03 (`eta_tsopt.scan.cutoff`, `.records`, `.ridge`; `eta_tsopt.coords.cartesian_distance`), `src/eta_tsopt/opt/minimize.py` (`GeodesicMinimizer`, `STOP_REASONS`, `FMAX_PHYSICAL`), `src/eta_tsopt/coords/geodesic.py` (`build` before `enforce`; active primitives at 0..k−1), `src/eta_tsopt/coords/constants.py` (`COVALENT_RADII_ANG`, `COVALENT_FACTOR`, `LINEAR_ANGLE_DEG`), `src/eta_tsopt/opt/objective.py` (counters).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.2.0.1 (01-cutoff-records)
- OPR.0.2.0.2 (02-ridge-state-machine)
- OPR.0.2.0.3 (03-cartesian-distance-coords)
