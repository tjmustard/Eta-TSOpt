---
id: OPR.0.4.0.6
slice: 06-idpp-band
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add band IDPP (Smidstrup 2014: images relaxed together on V_IDPP with NEB forces, springs and FIRE) and idpp_seed (band default, per-image fallback on non-convergence, path logged) to neb_idpp.py, with a test that measures the band's non-convergence rate on the committed Diels-Alder pair (TJ: Q5-A; replan R3)."
depends_on: [OPR.0.4.0.1, OPR.0.4.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/neb_idpp.py, tests/unit/test_idpp_band.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: band IDPP (Smidstrup 2014) as B1's seed, with the per-image fallback

## Intent

Add the published band IDPP to `src/eta_tsopt/opt/neb_idpp.py`, beside slice 01's per-image
`IDPPInterpolator` (audited, unchanged):
- **`IDPPBandInterpolator`.** The K interior images are relaxed **together**, each on its own
  V_IDPP surface, with NEB projected forces and springs, by FIRE. There are no calculator calls.
- **`idpp_seed`.** It runs the band and, **only if the band does not converge**, falls back to
  `IDPPInterpolator`. It records which path it took.

This is TJ's Q5-A. Slice 03 makes `idpp_seed` the default seed of `find_ts_b1`. A test measures and
prints the band's non-convergence rate on the committed Diels-Alder pair, pinned from measurement.

**Ledger node:** `saddle_search`. The design annex is `missions/release-0.4.0/SPEC.md` §5.5 and
§2.4 R3. Everything needed is restated here.

**TJ's decision (Q5).** Question `qitem-20261206203110-a1a94848929e1364`, relayed by lead row
`qitem-20261206203151-83051920`, 12-06 ~20:33Z, verbatim: **"A: band + fallback (Rec)"**.

**The advisor's requirements, which TJ saw:**
- the path each run took is logged in its result and diagnostics;
- the band's non-convergence rate is reported on the 12-12 page, measured by a test, not hoped;
- every figure is labelled prototype or audited. The figures below are **PROTOTYPE**.

## 1. The Confidence Mandate

**Score: 9/10.** Prototyped with the exact rule below (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p6_band.py`,
`p6b_band_rate.py`, their `.out`, `EVIDENCE.md` P6). These are **PROTOTYPE figures**, built from the
audited slice-01 `kabsch_align` and `_idpp_objective`.

| Case | Band | Per-image (slice 01) |
|---|---|---|
| Committed DA fixture, nearest map | **converged**, 187 iterations, min non-bonded 1.694 Å, ratio 1.53, < 0.1 s | 1.768 Å, ratio 7.40 |
| Committed DA fixture, swapped map (all four CH2) | **not converged** at 2000 (it runs off: V_IDPP → 0 as everything separates), 0.5 s | 1.722 Å, ratio 8.56 (the fallback) |
| LEPS AC3 endpoints (collinear) | converged at iteration 0; the path equals the linear path exactly (V_IDPP = 0 on it) | (the straight line) |
| P2r recipe, 6 maps × 6 RDKit seeds | **not converged in 8/36**: nearest 0/6, single-CH2 swaps 2/24, all four reversed 6/6 | all converged |

- **The rate on the committed pair is 1/2.**
- **Not tuned to pass.** At `ftol` = 1e-2 the swapped band "converges" (487 iterations, ratio 3.0).
  The tolerance stays at 1e-3, the value it was first measured at, and the fallback does its job.
- **What holds it below 10.** The prototype is not the shipped code.

## Mini-requirements

1. **The constants** (`Final`, in `neb_idpp.py`):
   - `BAND_K_SPRING = 1.0` (Å⁻⁴: V_IDPP is in Å⁻², its gradient in Å⁻³);
   - `BAND_FTOL = 1e-3` (Å⁻³);
   - `BAND_MAXITER = 2000`;
   - `BAND_MAX_MOVE = 0.05` (Å per atom per iteration);
   - the FIRE constants (Bitzek 2006): `dt0 = 0.05`, `dt_max = 0.5`, `alpha0 = 0.1`, `N_min = 5`,
     `f_inc = 1.1`, `f_dec = 0.5`, `f_alpha = 0.99`;
   - `IDPP_SEED_METHODS = ("band", "per_image")`.
2. **`IDPPBandInterpolator(n_images=K_IMAGES, *, k_spring=BAND_K_SPRING, ftol=BAND_FTOL,
   maxiter=BAND_MAXITER, seed=0)`** (Smidstrup, Pedersen, Stokbro, Jónsson, J. Chem. Phys. 2014,
   140, 214106). `.interpolate(x_r, x_p) -> IDPPBandPath`.
   1. **Validation, the targets and the start** are exactly `IDPPInterpolator`'s:
      - x_p′ = `kabsch_align(x_p, x_r)`;
      - the same `ValueError`s;
      - targets r^(m) = (1 − ξ_m) r(x_r) + ξ_m r(x_p′);
      - the linear start;
      - the same near-coincident nudge (`default_rng(seed + m)`, recorded in `perturbed_images`).

      Reuse slice 01's private helpers. Do not change them.
   2. **Each iteration.**
      - **Energies.** E_m = S_m(x_m) from slice 01's `_idpp_objective`, with gradient ∇S_m. The
        endpoints are fixed, with E = 0.
      - **The tangent.** τ_m is the improved tangent (Henkelman & Jónsson 2000) on E, normalised:
        - τ⁺ when E_{m+1} > E_m > E_{m−1};
        - τ⁻ when E_{m+1} < E_m < E_{m−1};
        - otherwise the ΔE_max/ΔE_min mix, with τ± = x_{m±1} − x_m and x_m − x_{m−1}.
      - **The force.** F_m = −(∇S_m − (∇S_m·τ_m)τ_m) + k (‖x_{m+1} − x_m‖ − ‖x_m − x_{m−1}‖) τ_m.
      - **Convergence**, checked before moving: max over interior images and components of |F_m|
        < `ftol`. This counts the spring force too, so a seeded band cannot "converge" without
        being evenly spaced.
      - **FIRE:**
        - P = Σ F·V;
        - if P > 0: V ← (1 − α)V + α‖V‖F/‖F‖, and after more than N_min positive steps,
          dt ← min(dt·f_inc, dt_max) and α ← α·f_alpha;
        - else: dt ← dt·f_dec, V ← 0, α ← α0, and reset the counter;
        - then V ← V + dt F;
        - the step dt V is capped per image so that no atom moves more than `BAND_MAX_MOVE`.
   3. **Stop at `maxiter` iterations** unconverged. That is not an error.
   4. **`IDPPBandPath`** (frozen):
      - `path` (K + 2, 3N), read-only, with row 0 = x_r bit-identical and row K + 1 = x_p′;
      - `converged: bool`, `n_iter: int`, `fmax: float`, `perturbed_images: tuple[int, ...]`;
      - `max_adjacent_rmsd_ratio`, defined as in `IDPPPath`.
3. **`idpp_seed(x_r, x_p, *, band=None, per_image=None) -> IDPPSeed`.**
   - **The defaults.** `band` defaults to `IDPPBandInterpolator()` and `per_image` to
     `IDPPInterpolator()`. They must have equal `n_images`, else `ValueError`.
   - **The run.** Run the band. If `band_result.converged`, the seed is the band path, with
     `method="band"` and `per_image=None`. Otherwise run `per_image.interpolate(x_r, x_p)`, and
     the seed is its path, with `method="per_image"`.
   - **`IDPPSeed`** (frozen): `path` (read-only), `method` (from `IDPP_SEED_METHODS`), `band`
     (`IDPPBandPath`, always present), `per_image` (`IDPPPath | None`), and `max_adjacent_rmsd_ratio`
     of the chosen path.
   - **The docstring** says:
     - the band is the default;
     - the per-image path is used only on band non-convergence;
     - a seed only removes collisions and claims no smoothness when `method == "per_image"`.
4. **Tests** (`tests/unit/test_idpp_band.py`).
   - (a) **Collinear LEPS** (the AC3 endpoints (0.7423, 2.5601) and the mirror, A at the origin
     along +x):
     - the band is `converged` with `n_iter == 0`;
     - its path equals the linear path (1 − ξ)x_r + ξ·`kabsch_align`(x_p, x_r) to 1e-12;
     - `idpp_seed(...).method == "band"`.
   - (b) **Rows.** Row 0 is `array_equal` to x_r, and row K + 1 is `kabsch_align`(x_p, x_r).
   - (c) **Validation.** The same `ValueError` cases as `IDPPInterpolator`, plus mismatched
     `n_images` in `idpp_seed`.
   - (d) **The fallback mechanics.** On the committed swapped fixture with
     `IDPPBandInterpolator(maxiter=1)`:
     - `method == "per_image"`;
     - `seed.path` is `array_equal` to `IDPPInterpolator().interpolate(x_r, x_p).path`;
     - `seed.band.converged` is False.
   - (e) **Determinism.** Two runs give `array_equal` paths.
   - (f) **The measured rate:**
     `test_band_nonconvergence_rate_diels_alder`. It reads the committed
     `tests/data/diels_alder/` (`reactant.xyz`, `product_nearest.xyz`, `product_swapped.xyz`,
     `bonds.json`, with "non-bonded" as in AC2), and calls `idpp_seed` with the defaults on both
     maps.
     - **Assert, from the measurement:**
       - nearest: `method == "band"` and `band.n_iter ≤ 400` (measured 187);
       - swapped: `method == "per_image"` and `band.converged` False;
       - so the not-converged count is exactly 1 of 2;
       - every interior image of both seeds has every non-bonded distance > 1.2 Å (measured
         1.694 nearest-band and 1.722 swapped-fallback);
       - nearest band `max_adjacent_rmsd_ratio` ≤ 2.0 (measured 1.53; 1.1 × the 1.54 maximum
         over the two tolerances measured, rounded up to 0.5).
     - **Print** `IDPPband map=<m> method=<band|per_image> band_converged=<b> band_iters=<n>
       min_nb=<d:.3f> ratio=<r:.2f>` per map, then `IDPPband not_converged=<k>/2`. These lines
       are the 12-12 page's audited rate.
     - **A different count** is a stop-and-report to the lead, never a tuning of `ftol`,
       `maxiter` or the FIRE constants.
   - (g) **Time.** The whole file is < 5 s (prototype: < 1 s for both maps). Report the time.

## 3. Implementation Plan (Task List)

- [x] `neb_idpp.py`: the constants, `IDPPBandInterpolator`, `IDPPBandPath`, `IDPPSeed`,
  `idpp_seed`, and the docstrings with the citations (Smidstrup 2014, Henkelman & Jónsson 2000,
  Bitzek 2006).
- [x] `tests/unit/test_idpp_band.py` (a)–(g).
- [x] Run the oracle, and record the `IDPPband` lines in the slice progress.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to. **DO NOT**
  read Sella's or ASE's source (ASE has an IDPP and a NEB; build from the papers).
- **Slice 01 is audited.** **DO NOT** change `IDPPInterpolator`, `IDPPPath`, `kabsch_align`,
  `_idpp_objective`, or any slice-01 constant or test. Add the new code beside them.
- **The pins.** **DO NOT** change `BAND_FTOL`, `BAND_MAXITER`, `BAND_K_SPRING` or the FIRE
  constants to change test (f)'s outcome. Stop and report instead.
- **Files.** **DO NOT** edit `opt/__init__.py`: slice 03 exports these names. **DO NOT** edit
  `tests/data/`. Touch only `src/eta_tsopt/opt/neb_idpp.py` and the new test file.
- **No calculator** is involved anywhere in this slice.

## Proof contract

- [ ] `tests/unit/test_idpp_band.py` (a)–(g) pass. The qa proof records the `IDPPband` lines.
- [ ] Slices 01 and 02's tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.2 Q5, §2.4 R3, §5.5, §5.12 P6.
- **Code.** `src/eta_tsopt/opt/neb_idpp.py` (slice 01), and `tests/data/diels_alder/` (slice 02).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p6_band.py` (the function `band` is
  this rule) and `p6b_band_rate.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (replan R3)

## Dependencies

- OPR.0.4.0.1 (01-idpp)
- OPR.0.4.0.2 (02-ac2-diels-alder): its committed fixture
