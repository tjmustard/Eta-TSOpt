---
id: OPR.0.3.0.3
slice: 03-run-branch
mission: release-0.3.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add Subspace2NProber.run(): a trust-limited Case A P-RFO jump or a Case B bisection scan along the uphill v_min with k_eff, then GeodesicPRFOOptimizer, proven by AC2 on LEPS and Case B mechanics tests."
depends_on: [OPR.0.3.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: probe
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/probe/**", tests/unit/test_subspace_2n_run.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: `run()`: Case A jump, Case B scan, then P-RFO; AC2

## Intent

Add `Subspace2NProber.run()`. It probes, then acts on the decision:
- **Case A:** a trust-limited subspace P-RFO jump, then `GeodesicPRFOOptimizer` seeded with
  `v_min`.
- **Case B:** a `BracketedBisectionScanner` scan along the uphill-oriented `v_min` with `k_eff`,
  then P-RFO from the bracket top.
- **Otherwise:** the probe alone.

It is proven by AC2 on LEPS and by Case B mechanics tests.

**Ledger node:** `probe`. This slice edits `src/eta_tsopt/probe/subspace_2n.py` after slices 01
and 02. The design annex is `missions/release-0.3.0/SPEC.md` §5.7. Everything needed is restated
here.

## 1. The Confidence Mandate

**Score: 9/10.** AC2 was prototyped (`~/.hacf/ts-hacf/drafts/release-0.3.0/proto/p4_ac2.py`,
`EVIDENCE.md` P4).
- (0.90, 0.93): λ = (−0.1052, 0.6448), jump 0.013 Å, P-RFO converged 1.6e-3 Å from the saddle.
- (0.925613, 0.905613): 6.4e-4 Å.
- The Case B mechanics path ran end to end (P5).

**What holds it below 10.**
- **Q4 is answered** (question `qitem-20261206002434-cf2661c06d1518e2`; TJ, 12-06 ~00:35Z: **"A: as handoff, known limit (Rec)"** (relay `qitem-20261206005741-d6a059a6`)). Case B along
  `v_min` lands on the LEPS H–H wall from shoulder starts. That is a known limit, recorded for the
  v0.9.2 benchmark. This slice builds the handoff's Case B and tests its mechanics only.
- The prototype is not the shipped code.

Questions to reach 10: none open.

## Mini-requirements

1. **The signature.** `run(objective, x0, active_primitives, *, product_active_values=None,
   masses=None, scanner=None, prfo_kwargs=None) -> ProbeRun`.
   - **Validation.** `prfo_kwargs` containing `initial_mode` or `coords` raises `ValueError` before
     any evaluation. `scanner` defaults to `BracketedBisectionScanner()`.
   - **The probe.** It calls `self.probe(objective, x0, active_primitives,
     product_active_values=…)`.
2. **No branch.**
   - A probe that did not converge gives `ProbeRun(probe, outcome="probe_not_converged",
     detail=probe.stop_reason, scan=None, ts=None, jump_coords=None)`.
   - `decision == "higher_order"` gives `outcome="higher_order"`, with no scan and no TS.
3. **US-009 Case A** (`decision == "prfo_jump"`).
   1. `dq = _prfo_step(eigenvalues, eigenvectors, g0, 0)`, imported from `eta_tsopt.opt.prfo`
      (unchanged).
   2. On a `GeodesicInternals(symbols, active_primitives=active)` built at `probe.x0_coords`, pad
      dq to the primitive count and call `step_cartesian(x0, padded, mask=range(N))`. Set
      `disp = ‖x_jump − x0‖₂`.
   3. While `disp > JUMP_TRUST_RADIUS_ANG·(1 + 1e-9)` and there have been fewer than
      `MAX_JUMP_RESCALES` (5) rescales: `dq ← dq·JUMP_TRUST_RADIUS_ANG/disp`, then step again.
   4. **Still over:** `outcome="jump_failed"`, `detail` = "jump displacement <d> Å above 0.15 Å
      after 5 rescales", no P-RFO. A `CoordinateError` during the jump is also `jump_failed`,
      with its message.
   5. **Otherwise:** build a fresh `GeodesicInternals(symbols, active_primitives=active)` at
      `x_jump` and set `initial_mode = pinv(b_matrix(x_jump)[:N]) @ v_min`. Run
      `GeodesicPRFOOptimizer(GeodesicInternals(symbols), initial_mode=initial_mode,
      **(prfo_kwargs or {}))` on `Objective(objective.calculator, objective.template)` from
      `x_jump`.
   6. **The result:** `ProbeRun(outcome="ts_search_ran", scan=None, ts=<TSResult>,
      jump_coords=x_jump (read-only))`.
4. **US-010 Case B** (`decision == "scan"`).
   - **Orientation.** `σ = sign(g0·v_min)` if `|g0·v_min| > ORIENTATION_TOL` (1e-4). Otherwise,
     when `product_active_values` is given, `σ = sign((q_prod − q0)·v_min)` with the dihedral
     entries wrapped to (−π, π]. A zero product dot, or no product, gives σ = +1.
     `direction = σ·v_min`. Record `diagnostics`-style detail in `ProbeRun.detail`:
     `"sigma=<±1> from <gradient|product|default>"`.
   - **The scan.** `scan_result = scanner.scan(Objective(objective.calculator, objective.template),
     probe.x0_coords, active, direction, masses=masses, k_eff=max(abs(λ_min), MIN_K_EFF))`.
   - **After the scan.** If `scan_result.converged`, build coordinates at `best_coords` with the
     actives and set `initial_mode = pinv(b_matrix(best)[:N]) @ direction`. Run P-RFO as in Case A
     from `best_coords`, and return `outcome="ts_search_ran", scan=scan_result, ts=<TSResult>,
     jump_coords=None`. Otherwise return `outcome="scan_not_converged", scan=scan_result,
     ts=None`.
5. **US-012 AC2** (`tests/unit/test_subspace_2n_run.py`).
   - **Setup.** LEPS, `X(r1, r2)` collinear, relaxed, defaults, active bonds (0, 1) and (1, 2),
     `prfo_kwargs={"fmax": FMAX_PHYSICAL, "max_steps": 100}`. Parametrised over (0.90, 0.93) and
     (0.925613, 0.905613).
   - **Assert.**
     - `probe.decision == "prfo_jump"`;
     - `probe.diagnostics["decision_margin"] ≥ 10`;
     - `run.scan is None` and `outcome == "ts_search_ran"`;
     - `‖jump_coords − x0_coords‖ ≤ 0.15 + 1e-9`;
     - `ts.converged`;
     - both bond lengths of `ts.ts_molecule` within 0.02 Å of `LEPS_SADDLE_R_ANG`
       (prototype 1.6e-3 and 6.4e-4).
6. **Case B mechanics** (Q4 option A: never assert where it lands).
   - **Setup.** LEPS from v0.2.0's AC1 start: A (−0.80, 0, 0), B (0, 0, 0),
     C = (−1.031226·cos 150°, 1.031226·sin 150°, 0). Relaxed, defaults,
     `masses=(195.0, 35.45, 195.0)`.
   - **Assert.**
     - `probe.decision == "scan"`;
     - `decision_margin ≥ 10` (prototype λ_min 0.015);
     - `run.scan is not None`;
     - the scan's recorded direction equals `σ·v_min` normalised (`np.allclose`, 1e-12), with
       σ = sign(g0·v_min);
     - `scan.step_cutoff == compute_step_cutoff` for those end-atom masses and
       `k_eff = max(|λ_min|, 1e-3)` (call the v0.2.0 function to compute the expectation);
     - if `scan.converged`: `ts is not None` and `outcome == "ts_search_ran"`; else
       `outcome == "scan_not_converged"`.
   - **Prototype.** Converged, bracket (0.525, 0.55), on the wall side.
7. **Unit tests of the edges.**
   - (a) A stub scanner records its call arguments and returns a non-converged `ScanResult`
     (or a `MagicMock` with `converged=False`), and the outcome is `scan_not_converged` with no
     P-RFO.
   - (b) With `ORIENTATION_TOL` not exceeded, and `product_active_values` given, σ follows the
     product (use a stub probe result or a monkeypatched `probe` returning a fixed `ProbeResult`).
   - (c) `higher_order`, and a non-converged probe, return without a scan or a TS.
   - (d) A jump whose displacement stays above 0.15 Å after 5 rescales (monkeypatch
     `step_cartesian` to return a point 1 Å away) is `jump_failed`.
   - (e) `prfo_kwargs={"initial_mode": …}` raises `ValueError`.

## 3. Implementation Plan (Task List)

- [ ] `run()`: validation, no-branch outcomes, the Case A jump with rescales and the Case B
  orientation and scan, then P-RFO.
- [ ] `tests/unit/test_subspace_2n_run.py`: AC2 (two starts), Case B mechanics, edges (a)–(e).
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **Composed classes.** **DO NOT** change `GeodesicPRFOOptimizer`, `_prfo_step`,
  `BracketedBisectionScanner`, `compute_step_cutoff`, `GeodesicInternals` or `Objective`.
- **Branching.**
  - **DO NOT** branch from a non-converged probe or from `higher_order`.
  - **DO NOT** change Case B's direction rule (σ·v_min, the handoff), or add a re-probe or a
    product-directed scan (TJ Q4: "A: as handoff, known limit (Rec)").
- **Tests.**
  - **DO NOT** assert where Case B lands.
  - **DO NOT** loosen AC2's 0.02 Å or `decision_margin ≥ 10`.
- **Files.** **DO NOT** change any file outside `src/eta_tsopt/probe/` and the test listed.

## Proof contract

- [ ] `tests/unit/test_subspace_2n_run.py` passes: AC2 at both starts (prototype P-RFO deviation
  1.6e-3 and 6.4e-4 Å), Case B mechanics, and edges (a)–(e).
- [ ] Slices 01–02's tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.3.0/SPEC.md` §2.2 Q4; §2.3 F9; §4 US-009, US-010, US-012; §5.7,
  §5.9, §5.11 P4/P5.
- **Handoff.** `docs/handoff/v0.3.0.md` §2.5, and §4 AC2.
- **Code.**
  - `src/eta_tsopt/opt/prfo.py` (`_prfo_step`, `GeodesicPRFOOptimizer(initial_mode=…)`).
  - `src/eta_tsopt/scan/bisection.py` (`BracketedBisectionScanner.scan`, keyword `masses` and
    `k_eff`).
  - `src/eta_tsopt/scan/cutoff.py`.
  - `tests/unit/test_scan_acceptance.py` (the v0.2.0 AC1 start and the P-RFO call pattern).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/p4_ac2.py`, `p5_caseb.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.3.0.2 (02-slip-guard)
