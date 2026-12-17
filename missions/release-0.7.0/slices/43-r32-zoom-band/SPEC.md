---
id: OPR.0.7.0.43
slice: 43-r32-zoom-band
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make band_guess.py test the converged band's peak (an edge peak next to an original reactant or product end, or a margin below max(0.5 x (ds_L/ds_0)^2, 0.005) kcal/mol) and, when it is ill-defined, run at most two zoom CI-NEB bands of K = 9 between the peak's two neighbouring images held fixed and unrelaxed, seeded by arc length along p-1, p, p+1 (TJ's Q2 A, Q3 + TQ3, TQ6 A; red team Appendix A as R35 rules it), keeping L0's profile, barrier and image energies, recording every level's window, spacing, threshold, margin, cost and verdict in band.json and a BAND line in PANEL.md, handing on the last converged level's climbing image, with ADR-W07 (ADR-0073) quoted by a constants test."
depends_on: [OPR.0.7.0.40]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/band_guess.py, research/cores/v0.7.0/tools/panel_report.py, tests/unit/test_band_zoom.py, tests/unit/test_v070_runs.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The sparse band zooms on an ill-defined peak (TJ #7; W07) and ADR-W07

## Intent

TJ, decision 7: "More images only if the energy surface is too flat. If a peak is not easy to determine from a sparse NEB add more images." The band driver keeps K = 9 by default and, when the peak is ill-defined, runs a **zoom band** between the peak's two neighbours.

TJ's settled answers:
- **Q2 "A: 0.5 kcal/mol + edge (Rec)".**
- **Q3 + TQ3 "Zoom band + scaled"** (R33).
- **TQ6 "A"** (advisor row `qitem-20261214040711-e84f2e39`): a floor of 0.005 kcal/mol, and at most 2 zooms.

The red team's zoom check (`spec/active/RedTeam_Report.md` Appendix A) is applied as ruled in R35:
- **A1:** the threshold is written in arc-length spacing, with TJ's floor.
- **A2:** the edge test applies only at a window end that is the original reactant or product.
- **A3:** the zoom's ends are not relaxed; it is seeded by arc length along p−1, p, p+1; L0 keeps the profile and the barrier; each level's window is recorded; a failed level hands on the last converged level's climbing image.

ADR-W07 records the rule. Resolve filed it PROPOSED with this compile (R35), so the constant is frozen before the re-run (R32 F12).

Mission §2.4 R32 (C2, C3, F2, F12, F17), R33, R35; the draft §5.6, read through R33 and Appendix A.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The band driver is small and research tooling.** `research/cores/v0.7.0/tools/band_guess.py` relaxes the ends, runs `idpp_seed` and `ClimbingImageNEB()` at `find_ts_b1`'s defaults, and writes `guess.xyz` and `band.json` (`band_guess.py:61-158`). The zoom is a loop around the existing `ClimbingImageNEB().optimize` call, so no `src/` change is needed.
- **The CI-NEB already holds a fixed end correctly.** It "evaluates the end points once, and they never move" (`opt/neb_idpp.py:716-726`; rows 0 and K+1 are evaluated once at `:900-904`). A zoom's ends are the parent's images, held fixed. Their energies are recomputed once, deterministically, at 2 gradient calls per level.
- **The scaled threshold is settled** (R33, TQ3 A; Appendix A1; TQ6 A): `ΔE_ill(L) = max(0.5 × (Δs_L / Δs_0)², 0.005)` kcal/mol. With nominal spacing that gives 0.5, 0.020 and 0.005 (floored from 0.0008) at L0, L1 and L2.
- **Below 10:** whether a zoom flips a verdict on Pd is measured only in slice 46. The stored first-panel records hold image energies, but no geometries or arc lengths (Appendix A, "Limit").

## Mini-requirements

1. **Named constants** in `band_guess.py`:
   - `BAND_K = 9` (today's default, now named);
   - `BAND_MAX_REFINEMENTS = 2`;
   - `BAND_ILL_DEFINED_KCAL = 0.5`;
   - `BAND_ILL_FLOOR_KCAL = 0.005`.

   Energies are converted with `eta_tsopt.units.HARTREE_KCAL_MOL`. A change to any of these is a spec-only edit through the lead, and ADR-W07 quotes them.

2. **The peak test at level L,** on a converged band of rows `0..K+1`:
   - **The peak:** `p = 1 + argmax(E[1..K])`, the highest interior image. A tie goes to the lower row.
   - **The margin:** `m = (E[p] − max(E[p−1], E[p+1])) × HARTREE_KCAL_MOL`.
   - **The spacing:** `Δs_L = mean_i ‖x[i+1] − x[i]‖` over `i = 0..K`, the 3N Cartesian norm in Å on the band's own rows. `Δs_0` is L0's.
   - **The threshold:** `ΔE_ill(L) = max(BAND_ILL_DEFINED_KCAL × (Δs_L / Δs_0)², BAND_ILL_FLOOR_KCAL)`.
   - **The edge test (A2):** `edge` holds when `p == 1` and row 0 is an **original end**, or `p == K` and row K+1 is an original end. At L0 both ends are original: the relaxed reactant and product. At a zoom, a window end is original only if it is the reactant or product itself. The parent's interior images are never original ends.
   - **Ill-defined** iff `edge` or `m < ΔE_ill(L)`. At an end that is not original, a peak at row 1 or K is judged by the margin alone. Its neighbour there is the window end, whose energy the band holds.
   - One-image spikes (a large margin) are not flagged, as today (Appendix A3).

3. **The zoom (C3 as R33, seeded as A3).** While the last level is converged, ill-defined, and fewer than `BAND_MAX_REFINEMENTS` zooms have run:
   - **The window:** rows `p−1` and `p+1` of that level, held fixed and **not relaxed**. For an edge peak at row 1 this is the band end and the peak's inner neighbour, as R33 says.
   - **The seed (A3):** `BAND_K` interior images by arc length along the piecewise-linear path `x[p−1] → x[p] → x[p+1]`. Image `i` is at arc length `i × (a + b)/(K + 1)` for `i = 0..K+1`, where `a = ‖x[p] − x[p−1]‖` and `b = ‖x[p+1] − x[p]‖`. The seed's rows 0 and K+1 are exactly `x[p−1]` and `x[p+1]`. No IDPP: an IDPP between two non-minima would discard the parent peak's geometry (A3).
   - **The run:** `ClimbingImageNEB().optimize(calculator, template, seed)`, at its defaults: the driver's existing step limit, `max_iter` 1000 (F17).
   - **Original ends** pass down: the new level's row 0 is original iff the parent's `p−1` was row 0 and original; likewise row K+1.

   The relax-graph guard (slice 44) runs on L0's ends only (A3).

4. **Stopping:**
   - **Well-defined:** stop.
   - **After 2 zooms and still ill-defined:** stop with `peak_ill_defined: true`.
   - **A zoom that does not converge (`max_iter`):** that level is recorded with `ill_defined: null`, and refining stops.
   - **A calculator error at a zoom:** recorded in that level's entry (`stop_reason: "calculator_error"`, `band_error`, `failing_image`), and refining stops. The run does **not** fail: L0 is a complete band that today's driver would have handed on, and a zoom is a refinement of it. A calculator error at L0 keeps today's record and exit 1, unchanged.
   - **L0 not converged:** there is no zoom (a zoom needs a converged parent), and `peak_ill_defined` is `null`.

5. **The hand-off (`guess.xyz`):** the climbing image of the **last converged level**, else that level's highest interior image (today's rule, `band_guess.py:150-156`). When L0 itself did not converge, today's rule applies to L0. `guess.xyz`'s comment names the level and image: `guess level=<L> image=<row>`.

6. **`band.json`** (A3, F17). Every existing key keeps its meaning, except as stated:
   - `image_energies_eh` and `converged` stay **L0's**. Barriers are measured from L0's reactant, which the project's reports already read this way.
   - `n_grad_calls` is the band's total over every level (the cost a band spends). L0's own count is `refinements[0].n_grad_calls`.
   - **New `refinements`:** one entry per level run, L0 first. Each entry is `{"level", "parent_level", "parent_images", "original_ends", "K", "converged", "stop_reason", "n_iter", "n_grad_calls", "spacing_ang", "threshold_kcal", "peak_image", "peak_minus_neighbour_kcal", "d_peak_neighbour_ang", "edge", "ill_defined", "image_energies_eh", "band_error", "failing_image"}`.
     - `parent_level` and `parent_images` (`[p−1, p+1]`) are `null` at L0.
     - `original_ends` is `[bool, bool]`.
     - `d_peak_neighbour_ang` is `‖x[p] − x[higher neighbour]‖` (A1: so v0.8.0 can tell a geometric small margin from a flat top).
     - On an unconverged or failed level, the peak fields and `ill_defined` are `null`.
   - **New `peak_ill_defined`:** the `ill_defined` of the last level tested, or `null` when L0 did not converge.
   - **New `guess_level`** and **`guess_image`:** the hand-off of item 5.
   - **New `zoom_scope: "local"`:** the zoom refines only L0's highest region. A lower hump elsewhere is never refined (A3).

7. **Recording (slice 40).** Each level `n` records `band/L<n>/band_final.xyz` and `band/L<n>/peak_per_iter.xyz`, through `ClimbingImageNEB`'s recorder and the stream names slice 40 fixed for L0. `band.json`'s `traj` lists them.

8. **The report (F17): `research/cores/v0.7.0/tools/panel_report.py`.** Each run in `PANEL.md` gains one line, after its `RUN` line:

   `BAND <rxn>/<sub> levels=<n> peak_ill_defined=<true|false|null> guess_level=<L> grad_total=<n> grad_per_level=<a,b,…> margins_kcal=<m0,m1,…> thresholds_kcal=<t0,t1,…>`

   It is read from `band.json`, deterministic, and holds no home path. A run whose `band.json` has no `refinements` (an older record) prints `BAND <rxn>/<sub> levels=n/a`.

9. **ADR-W07 is filed** (R35) as `ADR-0073`, PROPOSED, with the text in mission §2.4 R35. This slice adds a test that the constants of item 1 equal the values the ADR quotes, read from the ADR file. If the rule is ever changed, the test fails until both are changed together.

10. **Tests:**
    - **`tests/unit/test_band_zoom.py` (new), with no calculator.** It uses the pure functions (peak test, threshold, arc-length seed) and `run_band` with `ClimbingImageNEB.optimize` patched to return scripted bands. The cases:
      - **the threshold:** spacing ratios 1, 1/5 and 1/25 give 0.5, 0.02 and 0.005 kcal/mol (the floor), to 1e-12;
      - **the seed:** ends exact, `K + 2` rows, equal arc-length steps along the two segments, and `x[p]` reproduced when it falls on a seed point;
      - **the edge rule:** a peak at row 1 next to an original end is ill-defined at any margin; next to a parent image, it is judged by the margin alone;
      - **no zoom:** a well-defined L0 runs one level, and `band.json`'s pre-existing keys equal today's values on the same scripted band;
      - **one zoom resolves:** an interior L0 flag is followed by a well-defined L1; `guess_level == 1`;
      - **the cap:** a flat top at every level gives three levels, `peak_ill_defined: true`, and the hand-off at L2;
      - **a failed zoom:** an L1 that ends `max_iter` gives `ill_defined: null` at L1 and the hand-off from L0's climbing image. An L1 `calculator_error` leaves `failure` null and exit 0;
      - **an edge window:** an L0 peak at row 1 zooms on `[row 0, row 2]` with `original_ends == [true, false]`;
      - **the ADR:** item 9's test.
    - **`tests/unit/test_band_guess.py`** passes unedited on its LEPS/surrogate path.
    - **`tests/unit/test_v070_runs.py`** gains the `BAND` line on a synthetic run, and its regeneration tests still pass.

## 3. Implementation Plan (Task List)

- [x] The constants and pure functions (peak test, threshold, seed) with their tests.
- [x] The zoom loop in `run_band`, `band.json`'s new keys, and the hand-off; the scripted-band tests.
- [x] Level streams through slice 40's recorder; the `BAND` line in `panel_report.py`.
- [x] Item 9's ADR test.
- [x] Commit by explicit path. `band_guess.py` is in `R32_EDITABLE`, so the subject ends `(OPR.0.7.0.43)`, and the oracle runs after the commit (slice 38 item 4).

## 4. The Negative Space (Constraints)

- **DO NOT** refine without item 2's test, beyond `BAND_MAX_REFINEMENTS`, or below `BAND_ILL_FLOOR_KCAL`. **DO NOT** hide a band that is still ill-defined.
- **DO NOT** relax a zoom's ends, seed a zoom by IDPP, or move L0's profile, barrier or `image_energies_eh` to a zoom level.
- **DO NOT** change K for L0, `ClimbingImageNEB`'s defaults, `find_ts_b1` or anything under `src/`.
- **DO NOT** flag or refine a one-image spike. That is not TJ's decision 7.
- **DO NOT** tune a constant on a panel result. They are frozen in ADR-W07 before slice 46 runs (F12).
- **DO NOT** run GFN2 or a host job: this slice is proved on scripted bands.
- **DO NOT** write an absolute or home path into a committed file. **DO NOT** stage another seat's file.

## Proof contract

- [x] `tests/unit/test_band_zoom.py`: every case of item 10 PASSED, quoted by id.
- [x] `tests/unit/test_band_guess.py` PASSED, unedited (`git diff <Start> -- tests/unit/test_band_guess.py` empty).
- [x] `tests/unit/test_v070_runs.py` PASSED, with the `BAND` line test named.
- [x] `python3 .agents/scripts/hyper_lore.py show ADR-0073` prints `status: CANON` (TJ's approval, `d1b11f3`; R36), and item 9's test PASSED.
- [x] `git diff --exit-code <Start> -- src/` exits 0.
- [x] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (C2, C3, F2, F12, F17), R33 (the zoom; C2 in spacing), R35 (TQ6 A, Appendix A as ruled, ADR-W07's text).
- `spec/active/RedTeam_Report.md` Appendix A (A1–A3) and §5.6 (F2, F17); `spec/active/Draft_PRD.md` §5.6.
- `research/cores/v0.7.0/tools/band_guess.py`; `src/eta_tsopt/opt/neb_idpp.py` (`ClimbingImageNEB`, `find_ts_b1`); `src/eta_tsopt/units.py`.
- Slice 40 (the band streams), slice 44 (the guard on L0's ends).
- Lore: ADR-0032 (CI-NEB mechanics), ADR-0073 (ADR-W07).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 2, R35)
- R36 (2026-12-14): ADR-0073 is CANON since `d1b11f3`. Clause changed: the proof contract's lore `show` line reads `status: CANON`. Nothing else changes.

## Dependencies

- OPR.0.7.0.40 (40-r32-trajectories): the band's L0 streams and the recorder this slice extends to L1 and L2.
