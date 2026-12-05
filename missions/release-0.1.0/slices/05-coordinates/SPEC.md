---
id: OPR.0.1.0.5
slice: 05-coordinates
mission: release-0.1.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Provide one coordinate-system interface with Cartesian and Morse-weighted geodesic-internal implementations (connected-graph primitives, linear bends, completeness invariant, analytic B, curvature term, bounded back-transform) that passes AC2 on cyclohexene."
depends_on: [OPR.0.1.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: coordinates
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/coords/*", tests/unit/test_coords_constants.py, tests/unit/test_coords_cartesian.py, tests/unit/test_geodesic_primitives.py, tests/unit/test_geodesic_bmatrix.py, tests/unit/test_geodesic_hessian.py, tests/unit/test_geodesic_backtransform.py, tests/unit/test_coords_ac2.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Coordinate systems (interface, Cartesian, Morse-weighted geodesic internals, AC2)

## Intent

Provide one coordinate-system interface with two implementations, `CartesianCoordinates` and `GeodesicInternals`. The geodesic internals have connected-graph primitives, linear bends, a completeness invariant, analytic B, the curvature term and a bounded back-transform, and the slice passes acceptance criterion AC2 on cyclohexene.

**Ledger node:** `coordinates` (Module, parent `eta_tsopt`). Its files: `src/eta_tsopt/coords/*` (`__init__`, `constants`, `base`, `cartesian`, `geodesic`).

## 1. The Confidence Mandate

**Score: 9/10.** The person chose the design (Q2 "Cartesian mode + LEPS test (Rec)", row `qitem-20261205014052-3210095b`) and AC2's reading (P3a "Both as written (Rec)", row `qitem-20261205015442-cf5d8507`). The red-team geometry findings F1, F2, F3 and F9 are resolved in mission §5.3–5.4. A throwaway prototype in mission §5.11 passed AC2 with this back-transform (+0.300 Å, 0.000° ring-angle change, 3 iterations). This slice settles two points the mission left implicit, so no builder has to guess them:
- **Which space each quantity is in.** B, g_q and H_q are in weighted internals q̃ = W·q. `values`, `dq` and constraint targets are raw (Å, rad, or dimensionless for linear bends).
- **When weights and axes are fixed.** Weights and linear-bend axes are frozen at `build(x)`.

The point below 10: the prototype's ring bond for AC2 is not recorded, so this slice pins one (C3–C4 of `C1=CCCCC1`). With the other distances free, any ring single bond should pass, but that is reasoning, not a measurement.

Questions to reach 10: none open. If AC2 fails on C3–C4, that is a stop-and-report to the lead, not a swap to another bond.

## Mini-requirements

1. US-001 (interface): `eta_tsopt.coords.base.CoordinateSystem` is a `typing.Protocol`. All x are `(3N,)` float64 in Å, and no method mutates its inputs. Its members:
   - `build(x) -> None` re-derives primitives, weights and axes at x;
   - `primitives -> tuple[InternalPrimitive, ...]` and `weights -> NDArray (M,)`;
   - `values(x) -> NDArray (M,)`, raw;
   - `b_matrix(x) -> NDArray (M, 3N)`, weighted: row m = w_m·∂q_m/∂x;
   - `b_pinv(x) -> NDArray (3N, M)`, an SVD pseudo-inverse with σ < 1e-6 dropped;
   - `min_singular_value(x) -> float`, the smallest σ of weighted B above 1e-12;
   - `gradient_to_internal(x, g_x) -> (B⁺)ᵀ g_x`;
   - `hessian_to_internal(x, H_x, g_x) -> (B⁺)ᵀ(H_x − K)B⁺` (US-007);
   - `step_cartesian(x, dq, mask=None) -> BackTransformResult` (US-008);
   - `enforce(x, indices, targets) -> NDArray (3N,)` (US-009);
   - `n_internal_dof(x) -> int`.

   `BackTransformResult` is a frozen dataclass: `x`, `converged: bool`, `iterations: int`, `dx_norm: float`, `residual: float` (max |wrap(q_goal − q)| over masked rows).
2. US-002 (`CartesianCoordinates(n_atoms, project_rigid: bool)`):
   - It has no primitives and all weights are 1, with M = 3N and `values(x) = x`.
   - B = I, or, when `project_rigid`, the orthogonal projector P onto the complement of the unit-mass rigid modes at x (3 translations; rotations: 3, or 2 if linear, or 0 for N = 1).
   - K = 0. `step_cartesian` returns x + dq (or x + P·dq) in exactly 1 iteration with `converged=True`.
   - `n_internal_dof` is 3N, or 3N − 6 / 3N − 5 / 3N − 3 when `project_rigid`.
   - `enforce` with any index raises `CoordinateError` (Cartesian has no primitives to hold).
3. US-003 (constants): `eta_tsopt.coords.constants` holds the Pyykkö–Atsumi single-bond covalent radii (Chem. Eur. J. 2009, 15, 186–197) for Z 1–118 in Å, keyed by symbol, and the named thresholds:
   - `DISTANCE_CUTOFF_FACTOR = 2.4`, `COVALENT_FACTOR = 1.30`, `MORSE_ALPHA = 1.7`;
   - `LINEAR_ANGLE_DEG = 175.0`;
   - `ANGLE_WEIGHT = 0.5`, `LINEAR_BEND_WEIGHT = 0.5`, `DIHEDRAL_WEIGHT = 0.25`;
   - `SVD_CUTOFF = 1e-6`, `BT_TOL = 1e-6`, `BT_MAX_ITER = 25`, `BT_DIVERGE_FACTOR = 10.0`;
   - `ENFORCE_TOL = 1e-8`, `ENFORCE_MAX_ITER = 25`, `K_FD_STEP = 1e-5`, `LINEAR_INERTIA_RATIO = 1e-4`.

   Spot values (tested): H 0.32, He 0.46, Li 1.33, C 0.75, N 0.71, O 0.63, F 0.64, Si 1.16, P 1.11, S 1.03, Cl 0.99, Br 1.14, I 1.33.
4. US-004 (`GeodesicInternals(symbols, active_primitives=())`): the primitive rules at each `build(x)`, with r_cov = r_i + r_j:
   1. `active_primitives` come first, with weight 1.0, in the given order (indices 0…k−1, stable across builds). A later rule never adds a duplicate of an active primitive; bonds and angles are compared with canonical atom order.
   2. Distance primitives for every pair with r_ij ≤ 2.4·r_cov, weight w_ij = exp(−1.7·max(0, r_ij − r_cov)/r_cov).
   3. The connected graph is the covalent graph (r_ij ≤ 1.30·r_cov) plus fragment-joining edges. While there is more than one component, add the globally shortest pair between two different components (Kruskal order). A joining pair is also added as a Morse-weighted distance primitive if rule 2 missed it.
   4. For each centre j and neighbour pair i < k on the connected graph: an angle (weight 0.5) if θ_ijk ≤ 175°. Otherwise it is replaced by two `linear_bend` primitives (axis 0 and 1, weight 0.5 each). The axis û is the Cartesian unit vector with the smallest |û·ê_ik|, orthogonalised to ê_ik and normalised, chosen at `build` and then fixed. ŵ = ê_ik × û, and LB_u = (ê_ji + ê_jk)·û, LB_w = (ê_ji + ê_jk)·ŵ, with ê_ab = unit(x_b − x_a).
   5. For each connected-graph edge j–k, and each i ∈ nbr(j) \ {k} and l ∈ nbr(k) \ {j, i}: a proper dihedral i–j–k–l (weight 0.25). It is skipped if θ_ijk or θ_jkl > 175°. Dihedral differences are wrapped to [−π, π].
   6. The order after the actives is fully deterministic: distances sorted by (i, j); then angles and linear bends by (j, i, k, axis); then dihedrals by (j, k, i, l), with j < k.

   Weights and linear-bend axes are fixed at `build` and stay constant until the next `build`, so B_w = W·B_raw exactly.
5. US-005 (completeness invariant): `build` checks that rank(weighted B, σ > 1e-6) equals the expected internal DOF:
   - 0 for N = 1;
   - 1 for N = 2;
   - otherwise 3N − 5 if the geometry is linear (smallest principal moment of the unit-mass inertia tensor < 1e-4 × the largest), else 3N − 6.

   A shortfall raises `CoordinateRankError(expected, actual)`. The check lives in a public function `check_completeness(b_weighted, x) -> None`, so it can be tested directly. Geometries that must build: H atom, H₂, water, ethane, cyclohexene, CO₂ (linear), linear H₃ (r = 0.915613 Å), bent H₃ (r 0.80/1.10 Å, 150°), and two H₂ molecules 5.0 Å apart (separated fragments).
6. US-006 (analytic B): B is analytic for every kind, including linear bends with fixed axes and dihedrals. It matches central FD of `values` (step 1e-6 Å, dihedral differences wrapped) to 1e-6 absolute, at every primitive of ethane, cyclohexene, bent H₃, linear H₃ and CO₂.
7. US-007 (curvature term, mission §5.4): `hessian_to_internal` uses K = Σ_m (g_q)_m · ∂B_w,m/∂x, with ∂B/∂x from central differences of `b_matrix` (step 1e-5 Å, weights and axes held). K is symmetrised.
   - On `CartesianCoordinates`, K = 0.
   - With g_x = 0, the result equals (B⁺)ᵀ H_x B⁺ exactly.
   - Independent check: on bent H₃ and on water with a random g_x (seeded `default_rng(20261205)`), K equals Σ_m (g_q)_m·w_m·∇²q_m, where ∇²q_m comes from second central differences of `values` (step 1e-4 Å), to 1e-5 absolute.
8. US-008 (back-transform, F3): `step_cartesian(x, dq, mask)`:
   - `mask` is a sequence of primitive indices, or None for all. q_goal = q(x) + dq on the masked rows; dq is raw and full-length M, and unmasked entries are ignored.
   - It iterates Δx = B_m⁺ · W_m · wrap(q_goal − q(x)) on the masked rows (with B, W and axes from the current build), x ← x + Δx, until ‖Δx‖₂ < 1e-6 Å, at most 25 iterations.
   - At the cap, or if ‖Δx‖ ever exceeds 10× the first ‖Δx‖, it returns the first-order point x₀ + B_m⁺W_m·dq_m with `converged=False`.
   - The result's `iterations`, `dx_norm` (last ‖Δx‖) and `residual` are always set. It never raises for non-convergence.
9. US-009 (`enforce(x, indices, targets)`): Newton on the selected primitives only. Δx = B_f⁺·W_f·wrap(t − q_f(x)) until max|t − q_f| < 1e-8 (Å or rad), at most 25 iterations, otherwise `CoordinateError`. On water with the H–O–H angle held at +5° from its current value, the result meets 1e-8.
10. US-010 (AC2, TJ P3a A): build cyclohexene with RDKit from SMILES `C1=CCCCC1`: `Chem.AddHs`, `AllChem.EmbedMolecule(mol, randomSeed=61453)` (ETKDG), then `AllChem.MMFFOptimizeMolecule`. Use `GeodesicInternals` with active primitive 0 = the bond C3–C4 (heavy-atom indices 3 and 4, the ring single bond opposite the double bond).
    - Call `step_cartesian` with dq = +0.3 Å on primitive 0 and 0 elsewhere. The mask is primitive 0 plus every angle, linear bend and dihedral; every other distance primitive is free.
    - Pass:
      - r_34 changes by 0.300 ± 0.001 Å;
      - each of the six ring angles (C5–C0–C1, C0–C1–C2, C1–C2–C3, C2–C3–C4, C3–C4–C5, C4–C5–C0), measured geometrically before and after, changes by < 0.5°;
      - `converged=True` with `iterations ≤ 25`.
    - The test prints r, the six angle changes and the iteration count (`-s` shows them) for the proof record.

## 3. Implementation Plan (Task List)

- [x] `coords/constants.py`: the Pyykkö table (transcribed with its citation in the module docstring) and the named thresholds.
- [x] `coords/base.py`: `CoordinateSystem`, `BackTransformResult`, `check_completeness`, and shared helpers: SVD pseudo-inverse, angle wrap, unit-mass rigid modes, linearity test.
- [x] `coords/cartesian.py`: `CartesianCoordinates`.
- [x] `coords/geodesic.py`: primitive generation (rules 1–6, with `networkx` for components), values, analytic B rows per kind, K via FD of B, back-transform, `enforce`, `min_singular_value`, `n_internal_dof`.
- [x] `coords/__init__.py`: export the public names.
- [x] Write the tests in the Proof contract, then run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to. The geodesic coordinates here are built from the mission's §5.3 text and the literature only.
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`.
- **DO NOT** import `calculators`, `opt`, `eta_rxncat` or `ase` from `coords/`. `coords` depends only on `types`, `errors`, numpy, scipy, networkx (and rdkit only in tests).
- **DO NOT** store or update any Hessian in internal space here. `hessian_to_internal` is a pure transform of a Cartesian Hessian.
- **DO NOT** let `step_cartesian` raise or loop past 25 iterations, and **DO NOT** silently drop rank. A shortfall is `CoordinateRankError`.
- **DO NOT** change the thresholds of US-003 or loosen the AC2 criterion. A failure is reported to the lead (mission §7: Replan, not a looser test).
- **DO NOT** mutate a caller's array.
- **DO NOT** build the minimizer, P-RFO or IRC (slices 06–07).

## Proof contract

- [ ] `tests/unit/test_coords_constants.py`: the 13 spot radii (exact), 118 entries, and the threshold values.
- [ ] `tests/unit/test_coords_cartesian.py`: US-002. P is idempotent and symmetric with rank 3N−6 for water, 3N−5 for linear H₃ and 0 for N = 1; `step_cartesian` is exact in 1 iteration; K = 0; `enforce` raises.
- [ ] `tests/unit/test_geodesic_primitives.py`:
  - rules 1–6 on the US-005 geometries: linear H₃ gives two `linear_bend` rows and no A–B–C angle; bent H₃ has the A–B–C angle; separated 2×H₂ gets exactly one joining distance;
  - active primitives keep indices 0…k−1 across a rebuild at a moved geometry, and are not duplicated;
  - the deterministic order: building twice gives identical tuples;
  - weights and axes stay fixed between builds;
  - US-005: every listed geometry builds, and `check_completeness` on a rank-deficient matrix raises `CoordinateRankError` naming expected and actual.
- [ ] `tests/unit/test_geodesic_bmatrix.py`: US-006, and `min_singular_value` > 1e-3 on linear H₃ and bent H₃.
- [ ] `tests/unit/test_geodesic_hessian.py`: US-007.
- [ ] `tests/unit/test_geodesic_backtransform.py`:
  - US-008: a small dq on water converges; a mask restricts the residual;
  - forcing `BT_MAX_ITER=1` (monkeypatch) on a large dq returns the first-order point with `converged=False`;
  - a contrived divergent case returns `converged=False`;
  - US-009 `enforce`.
- [ ] `tests/unit/test_coords_ac2.py`: US-010 (AC2).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §5.3 (interface, primitive rules, completeness, back-transform, `enforce`, AC5 conditioning hook), §5.4 (Cartesian Hessian, curvature term), §5.11 (AC2 prototype), §8 AC2, §2.3 F1/F2/F3/F9.
- Lore: ADR-0003 (AC2 reading, back-transform stop rule), ADR-0005 (connected-graph primitives, linear bends), ADR-0007 (Hessian in Cartesian space, curvature term).
- Literature: Pyykkö & Atsumi, Chem. Eur. J. 2009, 15, 186–197 (single-bond covalent radii).
- Slice 01 provides `InternalPrimitive`, `CoordinateError` and `CoordinateRankError`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.1 (01-core-contract)
