---
id: OPR.0.2.0.3
slice: 03-cartesian-distance-coords
mission: release-0.2.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Add CartesianDistanceCoordinates, the 3N Cartesians plus one bond distance at row 0, so GeodesicMinimizer relaxes a molecule in pure Cartesian coordinates with that distance frozen, unchanged."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: coordinates
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/coords/cartesian_distance.py, src/eta_tsopt/coords/__init__.py, tests/unit/test_coords_cartesian_distance.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: A1's coordinate set (CartesianDistanceCoordinates)

## Intent

Add `CartesianDistanceCoordinates`, a coordinate system of the 3N Cartesian coordinates plus one bond distance at row 0, so `GeodesicMinimizer` can relax a molecule in pure Cartesian coordinates with that one distance frozen (TJ Q7, the A1 scanner's relaxation), with no change to the minimiser.

**Ledger node:** `coordinates` (its `src/eta_tsopt/coords/*` glob covers the new file). This slice writes `src/eta_tsopt/coords/cartesian_distance.py`, exports the class from `src/eta_tsopt/coords/__init__.py`, and adds `tests/unit/test_coords_cartesian_distance.py`. No other file changes.

## 1. The Confidence Mandate

**Score: 9/10.** Red team checked the algebra against `GeodesicMinimizer` (finding F13: B = [∇r; I] has full column rank, the frozen projector keeps ∇r·dx = 0, and convergence is the constrained minimum), and resolve's throwaway prototype of exactly this class (`~/.hacf/ts-hacf/drafts/release-0.2.0/proto/ac23.py`) relaxed a C–C–H test surface with the C–C distance frozen, the C–H spectator reaching 1.0900 ± 2e-4 Å, with the minimiser unchanged. The point below 10: the prototype was not typed or linted. Questions to reach 10: none. If the minimiser turns out to need a change, stop and report it to the lead: that is a replan.

## Mini-requirements

1. US-001 `CartesianDistanceCoordinates(n_atoms: int, i: int, j: int)` implements the `CoordinateSystem` protocol of `eta_tsopt.coords.base`. `CoordinateError` when `n_atoms < 2`, `i == j`, or either index is outside `[0, n_atoms)`. M = 3N + 1.
2. US-002 the members (x is (3N,) Å; inputs go through `as_vector`, so a wrong shape or a non-finite value raises `CoordinateError`; no method modifies its inputs):
   - `primitives` → `(InternalPrimitive(kind="bond", atoms=(i, j), weight=1.0),)`: one primitive, at index 0 (the minimiser's frozen bookkeeping reads `primitives[0]` and `values(x)[0]`).
   - `weights` → `np.ones(3N + 1)`.
   - `build(x)`: validates `x`; raises `CoordinateError` if atoms i and j coincide (r < 1e-8 Å).
   - `values(x)` → `[r_ij(x), x_0, …, x_{3N−1}]`, shape (3N + 1,).
   - `b_matrix(x)` → shape (3N + 1, 3N): row 0 is ∂r/∂x (u = (x_i − x_j)/r at atom i, −u at atom j, zero elsewhere); rows 1..3N are the identity.
   - `b_pinv(x)` → `svd_pinv(b_matrix(x))`; `min_singular_value(x)` → `smallest_singular_value(b_matrix(x))`.
   - `gradient_to_internal(x, g_x)` → `b_pinv(x).T @ g_x`.
   - `hessian_to_internal(x, H_x, g_x)` → `P.T @ (H_x − g_q[0] · D2) @ P`, with P = `b_pinv(x)`, g_q = Pᵀ g_x, and D2 the 3N × 3N second derivative of r: its (i, i) and (j, j) 3 × 3 blocks are (I − u uᵀ)/r, its (i, j) and (j, i) blocks −(I − u uᵀ)/r, zero elsewhere.
   - `step_cartesian(x, dq, mask=None)` → `BackTransformResult(x=x + dq[1:], converged=True, iterations=1, dx_norm=‖dq[1:]‖, residual=|r_ij(x + dq[1:]) − (r_ij(x) + dq[0])|)`. `dq` must have shape (3N + 1,). `mask` is accepted and ignored for rows 1..3N (they are exact); this is documented.
   - `enforce(x, indices, targets)`: `indices` empty → a copy of `x` (targets must be empty); `indices == [0]` with `targets = [t]`, t finite and > 0 → atoms i and j moved symmetrically along u, each by (t − r)/2, so r_ij = t (to 1e-12 Å) and their midpoint is unchanged; any other index, t ≤ 0, or coincident atoms → `CoordinateError`.
   - `n_internal_dof(x)` → 3N.
3. US-003 it works with the minimiser as is: `GeodesicMinimizer(CartesianDistanceCoordinates(3, 0, 1), fmax=1e-6, frozen_primitive_indices=(0,))` on the test surface below converges, holding r₀₁ at its start.

## 3. Implementation Plan (Task List)

- [ ] `coords/cartesian_distance.py` with the class, using `as_vector`, `svd_pinv`, `smallest_singular_value` and `BackTransformResult` from `coords.base`.
- [ ] Export `CartesianDistanceCoordinates` from `coords/__init__.py`.
- [ ] `tests/unit/test_coords_cartesian_distance.py`; then the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **DO NOT** change `GeodesicMinimizer`, `CartesianCoordinates`, `GeodesicInternals`, `coords/base.py` or `coords/constants.py`. A needed change there goes to the lead as a replan.
- **DO NOT** import or build `GeodesicInternals` in this module (TJ Q7: A1 is pure Cartesian).
- **DO NOT** add Z-matrix or any other primitive: the only primitive is the one bond.

## Proof contract

- [ ] `tests/unit/test_coords_cartesian_distance.py`:
  - construction errors (n_atoms 1; i == j; index 3 for 3 atoms);
  - on a seeded random 3-atom geometry (`np.random.default_rng(20261205)`): `values` has length 10 with `values[0] == ‖x_0 − x_1‖`; `b_matrix` row 0 equals a central finite difference of r (h = 1e-6) to 1e-8 and rows 1..9 are the identity; `B @ b_pinv @ B` equals B to 1e-10;
  - `hessian_to_internal`: D2 equals a central finite difference of row 0 of `b_matrix` to 1e-6;
  - `step_cartesian` returns exactly `x + dq[1:]`;
  - `enforce(x, [0], [1.7])` gives r = 1.7 to 1e-12, keeps the i–j midpoint and every other atom exactly; `enforce(x, [], [])` returns an equal copy, not the same object; `enforce` with index 1, with t = 0 or t = −1 raises `CoordinateError`;
  - **the minimiser, unchanged:** a test-local calculator on C, C, H (charge 0, spin multiplicity 2) with E = 0.13·(1 − exp(−2.0·(r₀₁ − 1.54)))² + 0.25·(r₁₂ − 1.09)² Eh and its analytic gradient, from C₀ (0, 0, 0), C₁ (1.70, 0, 0), H₂ = C₁ + 1.15·(cos 70°, sin 70°, 0): `GeodesicMinimizer(CartesianDistanceCoordinates(3, 0, 1), fmax=1e-6, frozen_primitive_indices=(0,)).minimize(...)` converges, r₀₁ stays 1.70 within 1e-8 Å, r₁₂ is 1.09 within 1e-4 Å, and `diagnostics["coordinate_system"] == "CartesianDistanceCoordinates"`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.2.0/SPEC.md` §5.2 (A1) and §2.3 F13.
- TJ Q7 (row `qitem-20261205151153-061da780135a35a5`): "Pure Cartesian (Rec)".
- Code: `src/eta_tsopt/coords/base.py` (the protocol and helpers), `src/eta_tsopt/coords/cartesian.py` (the closest existing implementation), `src/eta_tsopt/opt/minimize.py` (`reduced_basis`, `frozen_projector`, `_freeze`, `_check_frozen`: what the minimiser needs from row 0), `tests/unit/test_minimize_surfaces.py` (`SpringWater`: the test-local calculator pattern returning `energy_hartree` and `forces_hartree_per_bohr`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- none
