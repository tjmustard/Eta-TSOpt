---
id: OPR.0.7.0.42
slice: 42-r32-tier3-start
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make Tier 3 start from the eligible step with the smallest largest-force component among the accepted P-RFO and Lanczos steps with one negative mode that earlier stages reached, kept by an internal candidate recorder that is always attached so the result never depends on a caller's recorder (R32 F4), excluding every frame of a stage whose check refused its converged end with mode_count, not_distinct or not_below_ts (F5), falling back to x0, and recording the source, the counts and the runner-up in diagnostics[\"tier3_start\"]."
depends_on: [OPR.0.7.0.40]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/router/universal.py, tests/unit/test_tier3_start.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Tier 3 starts from the best point the route has reached (TJ #6; W06)

## Intent

TJ, decision 6: Tier 3 starts from the best point so far. Today `_tier3` starts Lanczos-RFO from `run.x0` (`router/universal.py:776-780`), whatever an earlier stage reached.

This slice gives the router **its own candidate list**, always kept, of every accepted P-RFO and Lanczos step with one negative mode. Tier 3 starts from the candidate with the smallest largest-force component, after removing every frame of a stage whose converged end the check refused. The rulings applied are R32's:
- **F4:** the selection must never depend on whether a caller attached a recorder. A route must return the same result with recording on or off, and eta's callers attach none.
- **F5:** the exclusion is **by stage**, not by radius. A 0.05 Å whole-molecule RMSD leaves the last steps of a refused basin eligible.
- The runner-up candidate is recorded, so a reader can see the choice.

Mission §2.4 R32 (F4, F5, F11, F14), R35; the draft §5.5, read through R32.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The frames exist after slice 40.** Every P-RFO step (`<stage>.prfo`: `1.5` and `2:direct` through the prober, `guess`, `scan`) and every Lanczos macro-step (`3.lanczos`) is written through a `TrajectoryRecorder` the classes take on their constructors. Each frame carries the geometry and `energy_eh`, `fmax_eh_per_ang`, `n_neg` and `accepted` (slice 40 item 2). The router passes its recorder to everything it builds (slice 40 item 3).
- **The check outcome exists after slice 39.** Every checked stage leaves a record in `diagnostics["checks"]` with `test_failed` (slice 39 item 3). The three refusals F5 names are `mode_count`, `not_distinct` and `not_below_ts`.
- **So the candidate list is a second, internal recorder.** It is always attached, it keeps only what the rule needs, and the caller's recorder (if any) receives the same frames through a tee. Neither one evaluates the calculator (slice 40 item 3), so a route's result cannot depend on the caller's recorder.
- **Below 10:** `n_neg` on P-RFO's updated Hessian is approximate, and Lanczos's `n_neg` comes from `lambda_min` and `lambda_2`, so it is not the same quantity (R32 F5's question). Both are stated, not hidden. Whether the new start helps is judged only after slice 45 lands (F14: while the prober's first relaxation fails, `1.5` and `2:direct` leave no frame).

## Mini-requirements

1. **The candidate list** (`src/eta_tsopt/router/universal.py`).
   - A private `_Candidates` class implements slice 40's `TrajectoryRecorder` protocol. For a frame of a stream ending `.prfo` or equal to `3.lanczos`, with `accepted` true and `n_neg == 1`, it keeps `(stage, stream, step, x, fmax_eh_per_ang, energy_eh, n_neg, order)`. `order` is the frame's arrival index in the route. It ignores every other frame, and `path()` returns `None`.
   - `x` is a read-only copy. The frame's geometry, energy, `fmax` and `n_neg` must describe the same evaluated point. The builder confirms this from slice 40's frame code and quotes the line in PROOF.md. If a stream's `n_neg` is taken at a different point than its `x`, that stream is not a candidate source, and the spec's stated limits name it.
   - The route always passes a recorder to what it builds: `_Candidates` alone when the caller passed none, or a private tee that forwards each frame to `_Candidates` and to the caller's recorder. The tee forwards `path()` to the caller's recorder.
   - **Unchanged without a caller recorder:** there is no `traj` key and no check-record `geometry` key, as slice 40 item 3 requires. The internal list is never serialised whole.

2. **The exclusion (F5).** After each stage's check, a stage whose record has `test_failed` in `("mode_count", "not_distinct", "not_below_ts")` is marked refused. **Every** candidate of a refused stage is excluded. A stage that failed for any other reason (not converged, a probe or scan stop, `irc_end_not_converged`, `reaction_mismatch`, an exception) keeps its candidates.

3. **The pick.** When Tier 3 starts:
   - the start is the eligible candidate with the smallest `fmax_eh_per_ang`; a tie goes to the smaller `order` (the earlier frame);
   - with no eligible candidate, the start is `run.x0`, as today;
   - Lanczos-RFO is constructed and called exactly as today, with `optimize(run.objective, start.copy())`.

4. **The record.** `diagnostics["tier3_start"]` is written whenever Tier 3 runs:
   - **with a candidate:** `{"source_stage", "stream", "step", "fmax_eh_per_ang", "energy_eh", "n_neg", "n_candidates", "n_excluded", "excluded_stages", "runner_up"}`. `runner_up` is the same six fields of the second-best eligible candidate, or `null`. `excluded_stages` is the refused stages, in stage order;
   - **with none:** `{"source_stage": "x0", "n_candidates": <n>, "n_excluded": <m>, "excluded_stages": […], "runner_up": null}`.

   Values are JSON-plain. The record holds no geometry; with recording on, the chosen frame is found in its `stream` by `step`.

5. **Unchanged:** the stage order, every eligibility rule, every reason string, `diagnostics["irc"]`, `TSResult`, `Molecule`, every `optimize` signature, and the Tier 3 settings. A route in which Tier 3 does not run has no `tier3_start` key.

6. **Tests, a new file `tests/unit/test_tier3_start.py`,** on the router tests' surrogate and patched stages, with no GFN2:
   - **The pick:** a cascade where `guess` converges, its check fails `mode_count`, and `scan`'s P-RFO leaves frames with `n_neg == 1`. Tier 3 starts at the scan frame of smallest `fmax` (a spy on `GeodesicLanczosRFO.optimize` sees that `x`). Every guess frame is excluded, `excluded_stages == ["guess"]`, and `runner_up` is the scan's second-best.
   - **The exclusion is by stage:** a frame of the refused stage with a smaller `fmax` than any other is not picked.
   - **Not refused:** a stage that failed `not_converged` keeps its candidates.
   - **No candidate:** every earlier frame has `n_neg != 1` or `accepted` false → `source_stage == "x0"`, and the spy sees `run.x0`.
   - **The tie:** two equal `fmax` frames → the earlier one.
   - **Parity (F4):** the same route with an `XYZTrajectoryRecorder` and with none gives an equal `tier3_start`, equal `TSResult` fields and equal call counts. Removing `traj` and the check records' `geometry` makes the `diagnostics` equal too.
   - **Passive:** a counting calculator sees the same calls with `_Candidates` attached as with a recorder that drops every frame.
   - `tests/unit/test_router.py`, `test_router_wiring.py` and `test_traj.py` pass unedited. If an existing test pins Tier 3's start at `x0` on a route where an eligible candidate now exists, the builder stops and names it: that is a contract the lead rules on, not a test to edit here.

## 3. Implementation Plan (Task List)

- [x] Read slice 40's frame code in P-RFO and Lanczos and confirm item 1's same-point condition. Quote the lines.
- [x] `_Candidates`, the tee, and the threading through the route's constructors.
- [x] The exclusion after `_check`, the pick in `_tier3`, and `tier3_start`.
- [x] `test_tier3_start.py`, then the router and trajectory tests unedited.
- [x] Commit by explicit path, with the subject ending `(OPR.0.7.0.42)`. Then run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** let Tier 3's start, or any result, depend on whether the caller attached a recorder (F4).
- **DO NOT** evaluate the calculator to choose a start, or rank by energy, a radius or anything other than item 3's rule.
- **DO NOT** take a candidate from a scan point, a band frame, a minimiser frame or a rejected step. None of them carries the quantities the rule needs.
- **DO NOT** change the stage order, an eligibility rule, `TSResult`, `Molecule` or any `optimize` signature.
- **DO NOT** judge this slice by a panel result. Its effect is measured in slice 46, after slice 45 (F14).
- **DO NOT** stage another seat's file, or use `git add -A`, `git commit -a`, stash, checkout or reset.

## Proof contract

- [x] `tests/unit/test_tier3_start.py`: every test in item 6 PASSED, with the parity and exclusion tests quoted by id.
- [x] `tests/unit/test_router.py`, `tests/unit/test_router_wiring.py`, `tests/unit/test_traj.py` and `tests/unit/test_check_records.py` PASSED, unedited (`git diff <Start> -- <those files>` empty).
- [x] PROOF.md quotes slice 40's frame lines that put `x`, `energy_eh`, `fmax_eh_per_ang` and `n_neg` at one point (item 1).
- [x] `git diff <Start> -- src/` touches only `router/universal.py`, as a short reviewed list in PROOF.md.
- [x] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (F4, F5, F11, F14), R33, R35.
- `spec/active/Draft_PRD.md` §5.5 and `spec/active/RedTeam_Report.md` §5.5 (F4, F5), as R32 rules them.
- Slice 39 (the check record, `test_failed`) and slice 40 (the recorder protocol, the frames, the constructor seam).
- `src/eta_tsopt/router/universal.py` (`_tier3`, `_run_stage`, `_check`), `opt/prfo.py`, `opt/lanczos.py`, `probe/subspace_2n.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 2, R35)

## Dependencies

- OPR.0.7.0.40 (40-r32-trajectories): the recorder seam and the P-RFO and Lanczos frames. Through 40, slice 39's check records.
