---
id: OPR.0.2.0.2
slice: 02-ridge-state-machine
mission: release-0.2.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Implement RidgeScan, the pure two-phase valley_climb/peak_bracket state machine with TJ alternating turnaround, the 1e-6 Eh uphill margin, the Q6 wall as an inward shrink, the displacement guard and the single restart, proven on scripted energy profiles."
depends_on: [OPR.0.2.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: scanner
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/ridge.py, src/eta_tsopt/scan/__init__.py, tests/unit/test_scan_ridge.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The ridge state machine (RidgeScan)

## Intent

Implement `RidgeScan`, the pure two-phase state machine (`valley_climb` then `peak_bracket`) with TJ's alternating turnaround, the 1e-6 Eh uphill margin, the Q6 wall as an inward shrink, the displacement guard and the single restart, driven by energies alone and proven on scripted profiles.

**Ledger node:** `scanner`. This slice writes `src/eta_tsopt/scan/ridge.py`, adds its exports to `src/eta_tsopt/scan/__init__.py`, and adds `tests/unit/test_scan_ridge.py`. It calls no calculator, coordinate system or minimiser.

## 1. The Confidence Mandate

**Score: 9/10.** The rules are TJ's (Q3 option A, Q4, Q6 option B) as mission §5.1 compiles them with red-team F4, F8 and F9. The exact sequences in US-005 were produced by resolve's throwaway prototype of these rules (`~/.hacf/ts-hacf/drafts/release-0.2.0/proto/scan_proto.py`), so they are a cross-check of two implementations, not a hand calculation. The point below 10: the prototype and this slice could share a misreading. If a sequence differs, compare each step against the rule text below, which is the authority, and report the difference to the lead rather than editing the expected values. Questions to reach 10: none.

## Mini-requirements

1. US-001 (types, `eta_tsopt.scan.ridge`): frozen dataclasses `Trial(displacement: float, step_size: float, direction: int, phase: str)` and `Stop(reason: str)`.
2. US-002 `RidgeScan(*, initial_step: float, contraction: float, step_cutoff: float, max_total_disp: float, max_points: int, uphill_tolerance: float)`, every argument keyword-only and required. `ValueError` when: `step_cutoff` is not finite and > 0; `initial_step` is not finite or ≤ `step_cutoff`; `contraction` is outside [1/3 − 1e-12, 0.5] (TJ Q3: "ratio 0.5 and then tunable from 1/3 to 1/2"); `max_total_disp` is not finite and > 0; `max_points` < 2; `uphill_tolerance` is not finite or < 0.
3. US-003 the protocol. A record is any observed point, the start and walls included; record indices count from 0.
   - `start(energy_eh: float) -> None`: record 0, the anchor; direction +1; step = `initial_step`; phase `valley_climb`; downhill count 0; not restarted. A second call raises `RuntimeError`.
   - `propose() -> Trial | Stop`, in this order:
     1. if the scan has stopped, return the same `Stop` again;
     2. if the record count ≥ `max_points`, stop `"max_points"`;
     3. `trial_s = anchor_s + direction · step`; if `abs(trial_s) > max_total_disp`: in `peak_bracket` stop `"displacement_limit"`; in `valley_climb` the climb is **out of room** (US-004) and `propose` continues from step 1;
     4. return `Trial(trial_s, step, direction, phase)`.
   - `observe_point(energy_eh: float) -> str` records the proposed trial as an evaluated point and returns `"uphill"` or `"downhill"`: uphill iff `energy_eh > anchor_energy + uphill_tolerance` (a tie and a NaN are downhill).
   - `observe_wall() -> None` records the proposed trial as a wall.
   - Calling `observe_*` without an outstanding `Trial` from `propose`, or `propose` before `start`, raises `RuntimeError`.
4. US-004 the rules (mission §5.1):
   - **`valley_climb`.** Uphill → the anchor moves to the trial; phase `peak_bracket`; downhill count 0. Downhill → the anchor moves to the trial (no reversal, no contraction). Wall → the anchor stays; `step *= contraction`; direction kept; phase kept; then if `step ≤ step_cutoff` the climb is out of room.
   - **Out of room.** If not yet restarted: anchor = record 0 (its energy), direction −1, step = `initial_step`, downhill count 0, phase `valley_climb`, restarted. Otherwise stop `"no_barrier_found"`.
   - **`peak_bracket`.** Uphill → the anchor moves to the trial; direction and step kept; downhill count 0. Downhill or wall → the anchor stays; `step *= contraction`; downhill count += 1; if the count ≥ 2, `direction = −direction`; then if `step ≤ step_cutoff`, stop `"converged"`.
5. US-005 read-only state: `stopped: Stop | None`, `anchor_index: int`, `anchor_displacement: float`, `anchor_energy: float`, `best_index` (= `anchor_index`; red-team F8: the best point is the final anchor), `step` (the current step; after a stop it is `final_step`), `direction`, `phase`, `restarted: bool`, `n_records: int`.
6. US-006 scripted sequences (exact; the test drives `propose`/`observe_point` with E(s) = the given function and `initial_step=0.1`, `step_cutoff=0.01`, `max_total_disp=0.85`, `max_points=60`, `uphill_tolerance=1e-6`; compare displacements with `pytest.approx(abs=1e-12)`; u = uphill, d = downhill):
   - **A.** E = −(s − 0.37)², contraction 0.5: trials 0.1 u (valley_climb), 0.2 u, 0.3 u, 0.4 u, 0.5 d, 0.45 d, 0.375 u, 0.35 d, 0.3625 d → `converged`, best 0.375 (index 7), final step 0.00625, 10 records.
   - **B.** E = −(s − 0.37)², contraction 1/3: trials 0.1 u, 0.2 u, 0.3 u, 0.4 u, 0.5 d, 0.433333… d, 0.388888… u, 0.377777… u, 0.366666… u, 0.355555… d → `converged`, best 0.366666…, final step 0.1/27 (≈ 0.0037037), 11 records.
   - **C** (the barrier is behind q0, US-005 restart). E = −(s + 0.23)², contraction 0.5: trials 0.1 … 0.8 all d in `valley_climb` (8 points); the 0.9 trial is never proposed; restart; −0.1 u (valley_climb, direction −1), −0.2 u, −0.3 d, −0.25 u, −0.3 d, −0.275 d, −0.2375 u, −0.225 u, −0.2125 d → `converged`, best −0.225, `restarted` True, 18 records.
   - **D** (pre-reactive valley, the handoff's AC2 in miniature). E = −0.03·exp(−((s − 0.40)/0.20)²) + 0.05·exp(−((s − 0.65)/0.08)²), contraction 0.5: trials 0.1 d, 0.2 d, 0.3 d, 0.4 d (all `valley_climb`, direction +1, no contraction), 0.5 u (still recorded as `valley_climb`; the phase becomes `peak_bracket` after it), 0.6 u, 0.7 u, 0.8 d, 0.75 d, 0.675 u, 0.65 u, 0.625 d, 0.6375 d → `converged`, best 0.65, final step 0.00625, 14 records.
   - **E** (uphill margin, Q4). Each value on a fresh `RidgeScan`: `start(0.0)`, `propose()`, then `observe_point(v)`: v = 5e-7 → `"downhill"`; v = 1e-6 → `"downhill"` (equal to the margin is a tie); v = 2e-6 → `"uphill"`; v = `nan` → `"downhill"`; and with `uphill_tolerance=0.0`, v = 1e-12 → `"uphill"`, v = 0.0 → `"downhill"`.
   - **F** (no barrier, US-005). E = −|s|, contraction 0.5: trials 0.1 … 0.8 d (8, `valley_climb`, direction +1); restart; −0.1 … −0.8 d (8, direction −1) → `no_barrier_found`, best −0.8, `restarted` True, 17 records.
   - **G** (displacement limit, F9). E = s: 0.1 u (`valley_climb`), 0.2 … 0.8 u (`peak_bracket`) → `displacement_limit` (the 0.9 trial is never proposed), best 0.8, final step 0.1, 9 records.
   - **H** (`max_points`). Case A with `max_points=5`: records 0, 0.1, 0.2, 0.3, 0.4 → `max_points`, best 0.4.
7. US-007 walls (Q6 B, red-team F4), driven by explicit calls:
   - In `peak_bracket` a wall is a downhill for the turnaround: after start(0), observe_point(1.0) at 0.1 (uphill → `peak_bracket`), `observe_wall()` at 0.2 → step 0.05, direction +1, anchor still index 1; a second `observe_wall()` at 0.15 → step 0.025, direction −1.
   - In `valley_climb` a wall shrinks inward: start(0), `observe_wall()` at 0.1 → anchor index 0, step 0.05, direction +1, phase `valley_climb`, next trial 0.05; with `initial_step=0.1`, `step_cutoff=0.04`, a second wall at 0.05 → step 0.025 ≤ 0.04 → out of room → restarted, next trial −0.1 at step 0.1.
   - A wall's record never becomes the anchor or the best, in either phase.

## 3. Implementation Plan (Task List)

- [ ] `scan/ridge.py`: `Trial`, `Stop`, `RidgeScan` (pure Python, no numpy needed).
- [ ] Export `RidgeScan`, `Trial`, `Stop` from `scan/__init__.py`.
- [ ] `tests/unit/test_scan_ridge.py` with every US-006 and US-007 case and the US-002/US-003 errors; then the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to. The rules are TJ's words as quoted in Source material.
- **DO NOT** restore the handoff's flip condition ("if the previous probe at this anchor also went downhill in the opposite direction") or its strict `>` (TJ Q3, Q4).
- **DO NOT** reverse or contract on a `valley_climb` downhill.
- **DO NOT** enter `peak_bracket` on a wall, or let a wall become the anchor (Q6, F4).
- **DO NOT** restart from `peak_bracket` (F9): its displacement limit is a stop.
- **DO NOT** import a calculator, coordinate system or minimiser here.
- **DO NOT** loosen or rewrite an expected sequence to make it pass; report a mismatch to the lead.

## Proof contract

- [ ] `tests/unit/test_scan_ridge.py`: cases A, B, C, E, F, G, H exactly as US-006 gives them; case D; US-007's three wall behaviours; every `ValueError` of US-002 (contraction 0.3 and 0.51 refused, 1/3 and 0.5 accepted; `initial_step` equal to `step_cutoff` refused); `RuntimeError` for `observe_point` before `propose`, `propose` before `start`, a second `start`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.2.0/SPEC.md` §5.1 (the authority for these rules) and §2.3 F4, F8, F9.
- TJ Q3 (row `qitem-20261205151147-963fe8b96763a881`), option A as picked: "First downhill: back to the highest point, shrink, same direction. Every later downhill at that point: shrink and flip. Shrink ratio 0.5 by default, adjustable within 1/3 to 1/2." His words: "This is where I'm not sure and maybe there's some tuning that is necessary to optimize. Let's start with my rule ratio 0.5 and then tunable from 1/3 to 1/2."
- TJ Q4 (row `qitem-20261205151148-8cf4cef3be35d12d`): "> +1e-6 Hartree (Rec)"; a tie counts as downhill.
- TJ Q6 (row `qitem-20261205151151-f7dc1e8bec15e99e`), option B: "A wall point counts as a turnaround (like downhill): it never becomes the anchor or the best point, and the step shrinks back inward."
- `docs/handoff/v0.2.0.md` §2.2 (the `valley_climb` push and the `max_total_disp` restart).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.2.0.1 (01-cutoff-records: the `scan` package it adds to)
