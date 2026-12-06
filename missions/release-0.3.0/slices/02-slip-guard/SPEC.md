---
id: OPR.0.3.0.2
slice: 02-slip-guard
mission: release-0.3.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add the relaxed-mode rotamer-slip guard (Kabsch on active atoms with an all-atom fallback, pair and x0 triggers, delta and fmax halving from x0 up to 3 retries) and prove it with AC3 on a tilted double-well chain."
depends_on: [OPR.0.3.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executing
node_id: probe
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/probe/**", tests/unit/test_subspace_2n_slip.py, tests/unit/probe_surfaces.py, tests/unit/test_subspace_2n.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Rotamer-slip guard, retry rounds and AC3

## Intent

Add the relaxed-mode continuity guard to `Subspace2NProber.probe()`:
- per-pair heavy-spectator RMSDs after a proper Kabsch fit on the active atoms, with an all-atom
  fallback;
- a pair trigger and an x0 trigger;
- δ and `fmax` halving with a re-run from x0 in later rounds, capped at 3, then
  `rotamer_slip_unresolved`.

It is proven by AC3 on a test-local tilted-double-well chain, which runs the Kabsch primary path.

**Ledger node:** `probe`. This slice edits `src/eta_tsopt/probe/subspace_2n.py` (or a private helper
module in `src/eta_tsopt/probe/`) after slice 01. The mission's design annex is
`missions/release-0.3.0/SPEC.md` §5.5 and §5.9. Everything needed is restated here.

## 1. The Confidence Mandate

**Score: 9/10.** The AC3 constants were prototyped (`~/.hacf/ts-hacf/drafts/release-0.3.0/proto/`,
`p3b.py`, `EVIDENCE.md` P3).
- At δ = 0.03, pair 1 slips with RMSD 1.169 Å, and pair 0 stays at 0.023.
- At δ = 0.015, pair 1 is at 0.161 (+/x0 0.065, −/x0 0.096). It clears.
- After the halving, H = [[0.291, 0.12], [0.12, 0.0836]] against Schur 0.0945 on [1, 1].

The point below 10: the prototype's Kabsch is not the shipped one, and the 0.161 Å against 0.25
margin (36%) depends on the relaxations landing where the prototype's did (deterministic, warm from
the seed). Questions to reach 10: none.

## Mini-requirements

1. **US-005 atom sets and the fit.**
   - **Atom sets.**
     - Active atoms: the sorted union of the active primitives' atoms.
     - Spectators: every other atom.
     - Heavy: the symbol is not `"H"` (Z > 1).
   - **The RMSD.** `slip_rmsd_between(a, b)` aligns a onto b with a proper Kabsch rotation (det +1,
     a reflection fixed by flipping the last singular vector) fitted on the fit set, both centred on
     the fit set's centroid. It returns the RMSD over the heavy spectators, which are not refitted.
   - **Fallback.** The fit set is the active atoms, unless there are fewer than 3 of them, or they
     are collinear (rank ≤ 1): the second-largest singular value of their centred coordinates at x0
     is < 1e-6 Å. Then it is all atoms. A planar, non-collinear active set (any count ≥ 3) keeps the
     active-atom fit (replan R1). `diagnostics["slip_alignment"]` is `"active_atoms"` or `"all_atoms"`.
   - **No heavy spectators.** The RMSD is 0.0, and `slip_alignment` is `"no_heavy_spectators"`.
   - **Rigid mode:** `"not_applicable"`, with no guard.
   - **Unit tests.**
     - A rigid rotation and translation of a point set gives RMSD < 1e-12.
     - Moving one heavy spectator by 0.3 Å along x gives RMSD 0.3/√(number of heavy spectators).
     - A mirrored copy is not fitted by a reflection.
2. **US-005 the triggers and the retry.**
   - **Triggers.** After each round, for every pair evaluated in it, compute
     `(RMSD(x−, x+), RMSD(x+, x0), RMSD(x−, x0))`. x0 is the (pre-relaxed) probe x0. The pair
     slipped when any of the three is > `slip_rmsd`. The x0 triggers apply under `pre_relax=False`
     too: a caller passing False must pass a relaxed x0, or the probe stops
     `rotamer_slip_unresolved` (replan R2; mission §5.3).
   - **Retry.** A slipped pair, with fewer than `max_slip_halvings` retries so far, is re-run in
     round r + 1. Both signs start from x0 with fresh `enforce` seeds at δ_i/2, and the
     relaxation's `fmax` is halved too: `fmax_i = fmax·δ_i/δ_i⁰`. Pairs that did not slip are not
     re-run.
   - **Rounds.** Rounds run until no pair needs a re-run. Each round's tasks go through the
     configured executor and are kept in `tasks`, in (round, i, s) order.
   - **Unresolved.** A pair still slipping after `max_slip_halvings` retries stops the probe with
     `converged=False`, `stop_reason="rotamer_slip_unresolved"` and `decision=None`, with every task
     kept and `diagnostics["failed_task"] = (i, None, round)`.
   - **Assembly.** It uses each pair's final round and its final δ_i.
   - **Reported.** `rotamer_slip_detected` (any pair ever slipped), `slip_counts` (retries per
     pair), `deltas` (final), `spectator_rmsd` (per pair, the final round's three values) and
     `diagnostics["n_rounds"]`.
3. **US-013 AC3.**
   - **The surface.** Add `TiltedChainSurface` to `tests/unit/probe_surfaces.py`. It is slice 01's
     chain with K's row and column 8 (φ1234) zeroed, plus `V0·(u² − 1)² + c·(r12 − 1.5)·u`, where
     `u = (φ1234 − m)/w`, m = −0.5, w = 0.5, V0 = 2e-4 Eh and c = 0.014 Eh/Å.
   - **The gradient.** Add `V0·4u(u² − 1)/w + c·(r12 − 1.5)/w` to dE/dφ1234, and `c·u` to dE/dr12.
     φ1234 is the raw dihedral value from `GeodesicInternals`, in (−π, π].
   - **The start.** x0 = Z-matrix(q* with φ1234 = −1.0). Active bonds (0, 1) and (1, 2). Relaxed,
     all defaults (δ 0.03, `FMAX_PROBE`).
   - **The exact answer.** Schur = K′_AA − K′_AS K′_SS⁻¹ K′_SA, where K′ is K with its row and
     column 8 zeroed, then K′[8,8] = 8·V0/w² and K′[1,8] = K′[8,1] = c/w (≈ [[0.291, 0.12],
     [0.12, 0.0945]]).
   - **Assert.**
     - `converged`;
     - `rotamer_slip_detected`;
     - `slip_counts == (0, 1)` and `deltas == (0.03, 0.015)`;
     - `diagnostics["slip_alignment"] == "active_atoms"`;
     - round 0's pair-1 pair RMSD > 0.25 (recomputed from `tasks` with the module's RMSD function);
     - the final `spectator_rmsd[1]` all ≤ 0.25;
     - pair 1's round-1 tasks have `fmax == FMAX_PROBE / 2`;
     - max|H_active − Schur| ≤ 0.02 (prototype 0.011).
4. **Unresolved and fallback tests.**
   - (a) The AC3 surface with `max_slip_halvings=0` gives `rotamer_slip_unresolved`, with 4 tasks
     kept.
   - (b) LEPS collinear (0.90, 0.93), relaxed: `slip_alignment == "no_heavy_spectators"` (all H),
     `slip_counts == (0, 0)`.
   - (c) A 4-atom heavy test (the chain's first four atoms, or a C₄ variant of the chain surface)
     with a single active bond (2 active atoms) gives `"all_atoms"`.
   - (d) The collinearity rule (replan R1), with at least one heavy spectator so the fit set
     decides `slip_alignment`: 4 coplanar, non-collinear active atoms (a 1.5 Å square in the xy
     plane; smallest singular value 0) give `"active_atoms"`, and 3 active atoms on a line (x = 0,
     1.5, 3.0 Å) give `"all_atoms"`. It may call the module's fit-set rule directly.
5. **US-008 addition.** `rotamer_slip_unresolved` joins the stop reasons already exported by
   slice 01.

## 3. Implementation Plan (Task List)

- [ ] The Kabsch RMSD function and the atom-set and fit-set rules.
- [ ] Rounds: the guard after each round, re-running slipped pairs from x0 at δ/2 and fmax/2, the
  cap and the reporting.
- [ ] `TiltedChainSurface` in `tests/unit/probe_surfaces.py`.
- [ ] `tests/unit/test_subspace_2n_slip.py`: the RMSD unit tests, AC3, the unresolved case and the
  fallbacks.
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **Retries.**
  - **DO NOT** seed a retry from a slipped geometry. Every retry starts from x0.
  - **DO NOT** relax a retried pair at the original `fmax`.
- **Guard behaviour.**
  - **DO NOT** run the guard in rigid mode.
  - **DO NOT** change the 0.25 Å default or the 3-halving cap.
- **Tests.** **DO NOT** loosen the AC3 pins (0.25, (0, 1), 0.015, 0.02), or change the surface
  constants to make it pass. A failure goes to the lead.
- **Files.** **DO NOT** change any file outside `src/eta_tsopt/probe/` and the tests listed.
- **Slice 01's tests.** In `tests/unit/test_subspace_2n.py`, **DO NOT** change anything but the three
  edits the proof contract names (replan R2).

## Proof contract

- [ ] `tests/unit/test_subspace_2n_slip.py` passes. The AC3 prototype values, for the audit:
  - round 0 pair-1 RMSD 1.169 Å, pair 0 0.023;
  - after the halving 0.161 / 0.065 / 0.096;
  - H[1, 1] 0.0836 against Schur 0.0945.
- [ ] Slice 01's `tests/unit/test_subspace_2n.py` passes with exactly these edits and nothing else in
  it (replan R2):
  - `test_record_rebuilds_the_hessian_and_is_read_only`: the `spectator_rmsd` assert becomes
    `((0.0,) * 3, (0.0,) * 3)` and the `slip_alignment` assert becomes `"no_heavy_spectators"`
    (relaxed LEPS, all H: US-005 and mini-requirement 4b);
  - `test_without_pre_relax` passes `slip_rmsd=np.inf`. Its subject is "x0 used as given, one
    call", not the guard, and its x0 is not relaxed.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.3.0/SPEC.md` §2.3 F2, F7; §4 US-005, US-013; §5.5, §5.9.
- **Handoff.** `docs/handoff/v0.3.0.md` §2.3, and §4 AC3.
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/` (`prober.py` `kabsch_rmsd`,
  `chain.py` `dw`, `p3b.py`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.3.0.1 (01-probe-core)
