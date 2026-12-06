---
id: OPR.0.4.0.1
slice: 01-idpp
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Create neb_idpp.py with kabsch_align and IDPPInterpolator: the Smidstrup 2014 IDPP objective minimised independently per image by L-BFGS-B with zero calculator calls, returning IDPPPath with per-image convergence and a continuity ratio, proven by mechanics tests."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/neb_idpp.py, tests/unit/test_idpp.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: IDPP path seeding (`kabsch_align`, `IDPPInterpolator`, `IDPPPath`)

## Intent

Create `src/eta_tsopt/opt/neb_idpp.py` with three pieces:
- `kabsch_align`;
- `IDPPInterpolator`, the IDPP objective of Smidstrup et al. 2014, minimised independently for each
  of K interior images by SciPy L-BFGS-B from the linear interpolation, with zero calculator calls;
- the frozen `IDPPPath` result, which reports per-image convergence and a path-continuity ratio.

It is proven by mechanics tests on H3 and small test-local geometries.

**Ledger node:** `saddle_search`. The new file is unmapped until the audit's reconcile. The design
annex is `missions/release-0.4.0/SPEC.md` §5.5. Everything needed is restated here. No open TJ
question touches this slice.

## 1. The Confidence Mandate

**Score: 9/10.** The objective, its gradient and the per-image L-BFGS-B were prototyped on the
Diels-Alder pair (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p2_da_idpp.py`, `EVIDENCE.md` P2).
Every image converged; the minimum non-bonded distance was ≥ 1.74 Å, and the continuity ratio
1.65–7.19.

**What holds it below 10.** The prototype is not the shipped code.

Questions to reach 10: none open.

## Mini-requirements

1. **`kabsch_align(mobile, reference) -> NDArray[np.float64]`** (shape `(3N,)`; inputs `(N, 3)` or
   `(3N,)`; Kabsch 1976).
   - **The fit.** Translate `mobile`'s centroid to the reference centroid, with unit weights, and
     rotate by the proper rotation (det +1) minimising the RMSD.
   - **Errors.** Mismatched shapes or non-finite values raise `ValueError`.
   - **Tests:**
     - a rotated and translated copy comes back to the reference to 1e-10;
     - a mirror image is not reflected (its RMSD stays > 0);
     - `irc.kabsch_rmsd(aligned, reference)` equals the RMS of `aligned − reference` to 1e-12.
2. **The constants** (module level, `Final`): `K_IMAGES = 9`, `IDPP_GTOL = 1e-6` (Å⁻³, the
   gradient of S), `IDPP_MAXITER = 2000`.
3. **`IDPPInterpolator(n_images=K_IMAGES, *, gtol=IDPP_GTOL, maxiter=IDPP_MAXITER, seed=0)`.**
   - **Validation.** `n_images` must be an int ≥ 1, `gtol > 0` and `maxiter` an int ≥ 1, else
     `ValueError`.
   - **`.interpolate(x_r, x_p) -> IDPPPath`:**
     1. **Inputs.** Both must be finite, of equal shape (3N,) (or (N, 3), flattened), with N ≥ 2,
        else `ValueError`.
     2. **Alignment.** x_p′ = `kabsch_align(x_p, x_r)`. If `irc.kabsch_rmsd(x_r, x_p′) < 1e-8`,
        raise `ValueError` ("identical end points").
     3. **The targets.** For m = 1..K: ξ_m = m/(K + 1), and r_ij^(m) = (1 − ξ_m) r_ij(x_r) +
        ξ_m r_ij(x_p′) over all pairs i < j.
     4. **The objective.** S_m(x) = Σ_{i<j} d_ij⁻⁴ (r_ij^(m) − d_ij)², where d_ij is the
        **current** distance.
        - **The gradient** is analytic and differentiates the weight:
          ∂S/∂d = −2 d⁻⁴ (r^(m) − d) − 4 d⁻⁵ (r^(m) − d)², chained through ∂d_ij/∂x.
     5. **The start.** The linear image x_m⁰ = (1 − ξ_m) x_r + ξ_m x_p′. If any pair in x_m⁰ has
        d < 1e-3 Å, add 1e-2 × u to x_m⁰ first, with u a unit (3N,) vector from
        `np.random.default_rng(seed + m).standard_normal(3N)`, and record m.
     6. **The solve.** `scipy.optimize.minimize(S_m, x_m⁰, jac=True, method="L-BFGS-B",
        options={"gtol": gtol, "maxiter": maxiter})`. A non-converged image is kept (`converged`
        False) and does not raise.
4. **`IDPPPath`** (frozen dataclass):
   - `path`: `(K + 2, 3N)`, read-only. Row 0 is `x_r` **bit-identical** as given (flattened), row
     K + 1 is x_p′, and rows 1..K are the minimised images.
   - `converged: tuple[bool, ...]` and `n_iter: tuple[int, ...]` (length K), and
     `perturbed_images: tuple[int, ...]`.
   - `max_adjacent_rmsd_ratio: float` = max_k `kabsch_rmsd(path[k], path[k+1])` /
     (`kabsch_rmsd(path[0], path[K+1])` / (K + 1)).
5. **Tests** (`tests/unit/test_idpp.py`):
   - (a) **Collinear H3**, x_r = (0,0,0, 0.742,0,0, 3.302,0,0) and x_p = (0,0,0, 2.56,0,0,
     3.302,0,0). Every interior image lies on the straight line (all y and z within 1e-6 Å after
     alignment), and the path is monotone in r_AB.
   - (b) **Endpoints.** `path[0]` is `np.array_equal` to `x_r`. `path[-1]` equals
     `kabsch_align(x_p, x_r)` to 1e-12, and is unchanged by the call.
   - (c) **The gradient** equals central differences (h = 1e-6 Å) of S to 1e-6 relative, at a
     random non-degenerate 5-atom geometry with random targets (seeded).
   - (d) **Shapes.** `path.shape == (K + 2, 3N)` for K = 1, 3 and 9. `path.flags.writeable` is
     False.
   - (e) **A near-coincident start** is perturbed and recorded.
     - **The geometry.** x_r = [(−1,0,0), (1,0,0), (0,2,0), (0,0,3)], and x_p is the same with
       atoms 0 and 1 exchanged.
     - **Why it collides.** Alignment leaves x_p unchanged (checked at resolve), so at K = 1,
       ξ = 0.5, atoms 0 and 1 coincide in the linear image.
     - **Expect** `perturbed_images == (1,)`, a finite path, and atoms 0 and 1 > 0.5 Å apart in
       image 1.
   - (f) **Errors.** Identical endpoints raise `ValueError`; mismatched shapes and N = 1 raise
     `ValueError`; bad constructor arguments raise `ValueError`.
   - (g) **Continuity.** On (a), `max_adjacent_rmsd_ratio` is within [1.0, 1.5].
   - (h) **Determinism.** Two calls with the same inputs give `np.array_equal` paths.

## 3. Implementation Plan (Task List)

- [x] Create `src/eta_tsopt/opt/neb_idpp.py`: the module docstring naming Smidstrup et al. 2014 and
  Kabsch 1976, the constants, `kabsch_align`, the objective and its gradient, `IDPPPath` and
  `IDPPInterpolator`.
- [x] `tests/unit/test_idpp.py`: (a)–(h).
- [x] Run the oracle, and report the time the new tests take.

## 4. The Negative Space (Constraints)

- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference anything under
    `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
  - **DO NOT** read Sella's or ASE's source (installed or online) or any IDPP or NEB
    implementation. Build from Smidstrup et al., J. Chem. Phys. 2014, 140, 214106, and Kabsch,
    Acta Cryst. 1976, A32, 922.
- **The method.**
  - **DO NOT** relax the images as a band on the IDPP surface. The mission measured it fragile (F5).
  - **DO NOT** call any calculator or `Objective`.
- **Scope.**
  - **DO NOT** edit `opt/__init__.py` in this slice (slice 03 exports the B1 names), or any other
    existing file.
  - **DO NOT** add a dependency.

## Proof contract

- [ ] `tests/unit/test_idpp.py` passes (a)–(h).
- [ ] The existing unit tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.3 F5, F13, F16; §4 US-006; §5.1, §5.5, §5.12 P2.
- **Code.**
  - `src/eta_tsopt/opt/irc.py` (`kabsch_rmsd`, for the tests and the ratio);
  - `src/eta_tsopt/opt/minimize.py` (style of frozen results and `Final` constants).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p2_da_idpp.py` (functions `S`,
  `kabsch`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- none
