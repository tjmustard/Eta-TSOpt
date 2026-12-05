---
id: OPR.0.1.0.3
slice: 03-calculator-protocol
mission: release-0.1.0
status: done
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Define the eta-shaped calculator protocol, the optimizer-owned Objective that converts units and counts calls, and the M\u00fcller-Brown and pinned LEPS H3 analytical calculators with exact gradients and Hessians."
depends_on: [OPR.0.1.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: calculators_core
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/calculators/__init__.py, src/eta_tsopt/calculators/base.py, src/eta_tsopt/calculators/analytical.py, src/eta_tsopt/opt/__init__.py, src/eta_tsopt/opt/objective.py, tests/unit/test_calculator_protocol.py, tests/unit/test_muller_brown.py, tests/unit/test_leps.py, tests/unit/test_objective.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Calculator protocol, Objective and analytical surfaces (Müller-Brown, LEPS)

## Intent

Define the eta-shaped calculator protocol, the optimizer-owned `Objective` that converts units and counts calls, and the two analytical calculators (Müller-Brown and the pinned LEPS H₃ surface) with exact gradients and Hessians.

**Ledger node:** `calculators_core` (Module, parent `eta_tsopt`). Its files: `src/eta_tsopt/calculators/{__init__,base,analytical}.py` and `src/eta_tsopt/opt/objective.py`. This slice also creates `src/eta_tsopt/opt/__init__.py`.

## 1. The Confidence Mandate

**Score: 9/10.** The call shape is TJ's decision (P1 "Match eta's call shape (Rec)", row `qitem-20261205015442-8f980c6a`). The two surfaces are pinned to closed forms with parameters. Resolve independently re-derived every reference value below on 2026-12-05 with scipy (LEPS saddle r = 0.9156134 Å, E = −4.5169649 eV; MB stationary points match to 1e-4). What stays with the builder: the LEPS analytic Hessian through the chain rule (three distances, then the square root). It is checked against FD, so an error cannot pass silently.

Questions to reach 10: none open.

## Mini-requirements

1. US-001 (protocol): `eta_tsopt.calculators.base.CalculatorProtocol` is a `typing.Protocol` (`runtime_checkable`) with `evaluate(self, state: Molecule, *, forces: bool = True, hessian: bool = False) -> EvalResult`. `hessian=True` implies forces. Calculators carry **no** call counters.
2. US-002 (`Objective`): `eta_tsopt.opt.objective.Objective(calculator, template: Molecule)`. `calculator` is any object with that `evaluate` signature whose result has the attributes `energy_hartree`, `forces_hartree_per_bohr` and `hessian_hartree_per_bohr2` (lists or arrays). eta's `PotentialResult` qualifies. `hessian_method` and `fd_gradient_runs` are read with `getattr(..., None)` / `getattr(..., 0)`.
   - `Objective.at(x_ang, hessian=False) -> ObjectiveValue`. `x_ang` is `(3N,)` in Å. It builds `template.with_coordinates(x)`, calls `evaluate(state, forces=True, hessian=hessian)` and returns a frozen `ObjectiveValue(energy_eh: float, gradient_eh_per_ang: NDArray (3N,), hessian_eh_per_ang2: NDArray (3N,3N) | None)`, converted with `units.forces_bohr_to_gradient_ang` and `units.hessian_bohr2_to_ang2`.
   - Counters (read-only properties): `n_grad_calls` (+1 per `hessian=False` call), `n_hess_calls` (+1 per `hessian=True` call, which is not also counted as a gradient call), `n_fd_gradient_runs` (+ the result's `fd_gradient_runs`), and `last_hessian_method`.
   - Failures: any exception from `evaluate` that is not a `CalculatorError` is re-raised as `CalculatorRunError` chained (`raise ... from exc`), and a `CalculatorError` propagates unchanged. A result whose energy, gradient or Hessian is non-finite, wrongly shaped or missing when requested raises `CalculatorRunError`. Counters still count a call that raised.
   - The template and `x_ang` are never mutated. `Objective` is documented as not thread-safe.
3. US-003 (`MullerBrownCalculator`): V(x,y,z) = Σₖ Aₖ exp(aₖ(x−x⁰ₖ)² + bₖ(x−x⁰ₖ)(y−y⁰ₖ) + cₖ(y−y⁰ₖ)²) + ½·k_z·z², with A = (−200, −100, −170, 15), a = (−1, −1, −6.5, 0.7), b = (0, 0, 11, 0.6), c = (−10, −10, −6.5, 0.7), x⁰ = (1, 0, −0.5, −1), y⁰ = (0, 0.5, 1.5, 1) and `k_z = 1000.0` (a constructor argument). The state is one atom (x, y, z = its coordinates in Å; 1 MB length ≡ 1 Å, 1 MB energy ≡ 1 Eh). It returns `energy_hartree = V`, `forces_hartree_per_bohr = −∇V·BOHR_ANGSTROM` and `hessian_hartree_per_bohr2 = ∇²V·BOHR_ANGSTROM²`, so `Objective` yields ∇V and ∇²V in MB units exactly. `hessian_method="analytic"`, `hessian_max_asymmetry=0.0`. It raises `ValueError` unless the state has exactly 1 atom. The module also exports `MB_SADDLES` and `MB_MINIMA` (the reference points of US-005) and `muller_brown_state(x, y, z=0.0) -> Molecule` (`symbols=["H"]`, `charge=0`, `spin_multiplicity=2`).
4. US-004 (`LEPSCalculator`): with the three pair distances r of atoms (A, B, C) = (0, 1, 2), in Å:
   - Q(r) = (D/4)·[(3+S)·e^{−2α(r−r₀)} − (2+6S)·e^{−α(r−r₀)}]
   - J(r) = (D/4)·[(1+3S)·e^{−2α(r−r₀)} − (6+2S)·e^{−α(r−r₀)}]
   - V = [Q_AB + Q_BC + Q_AC − √(J_AB² + J_BC² + J_AC² − J_AB·J_BC − J_BC·J_AC − J_AB·J_AC)] / (1+S), in eV, then `/ HARTREE_EV`.

   The defaults are D = 4.746 eV, α = 1.942 Å⁻¹, r₀ = 0.742 Å and S = 0.18, all constructor arguments. It reports the analytic forces (Eh/Bohr) and the analytic Hessian (Eh/Bohr², exactly symmetric after `(H+Hᵀ)/2`, with `hessian_max_asymmetry` recorded), and `hessian_method="analytic"`. Any state that is not exactly 3 atoms raises `ValueError`. There is no `masses` argument. The module exports `LEPS_SADDLE_R_ANG = 0.915613`, `LEPS_SADDLE_E_EV = -4.516965`, and `leps_state(coords) -> Molecule` (`["H","H","H"]`, charge 0, mult 2).
5. US-005 (references, deterministic):
   - MB saddles (−0.82200, 0.62431), E = −40.665, and (0.21249, 0.29299), E = −72.249.
   - MB minima (−0.558224, 1.441726), E = −146.70; (0.623499, 0.028038), E = −108.17; (−0.050011, 0.466694), E = −80.77. These are given to 6 decimals because the minima's curvatures are about 1e3, so a 4-decimal rounding leaves |∇V| up to 0.14 (mission R1).
   - Each of the five tabulated points (saddles at 5 decimals, minima at 6) has |∇V| < 1e-2 at the tabulated coordinates. Resolve's measurements: minima ≤ 1.5e-3, saddles ≤ 2.4e-3. `scipy.optimize.root` on ∇V from each tabulated point lands within 1e-3 of it, with energy within 1e-2. `MB_MINIMA` holds the 6-decimal values.
   - Saddles have Hessian eigenvalues (x,y block) of opposite signs; minima have both positive.
   - LEPS, collinear and symmetric: minimising V(r, r, 2r) over r gives r = 0.915613 ± 1e-4 Å and E = −4.516965 ± 1e-5 eV. At that geometry, the mass-unweighted Cartesian Hessian has exactly one eigenvalue < −1e-6 (Eh/Å²) once its 5 rigid modes (linear) are projected out.
   - The H₂ + H asymptote (r_AB = 0.742, r_BC = 50 Å, collinear) is E = −4.746 ± 1e-6 eV.
6. US-006 (derivatives): for both calculators, at ≥ 5 deterministic geometries each (seeded `numpy.random.default_rng(20261205)`, non-degenerate: LEPS pair distances in [0.6, 3.0] Å, non-collinear), the analytic gradient and Hessian match central FD of the energy and gradient (h = 1e-5 Å) to `rtol=1e-6, atol=1e-8` in MB units / Eh-Å units.
7. US-007 (eta-shaped engine): a fake engine whose `evaluate(state, *, forces, hessian)` returns a plain object holding **lists** under eta's field names, and no `fd_gradient_runs`, drives `Objective` correctly. The values equal those from the same surface via `MullerBrownCalculator`, and `n_fd_gradient_runs` stays 0.

## 3. Implementation Plan (Task List)

- [x] `calculators/base.py`: `CalculatorProtocol`.
- [x] `calculators/analytical.py`: `MullerBrownCalculator` (vectorised over the 4 terms; analytic ∂ and ∂² in x, y; z harmonic).
- [x] `calculators/analytical.py`: `LEPSCalculator`. Compute V(r₁,r₂,r₃), ∂V/∂rᵢ and ∂²V/∂rᵢ∂rⱼ in closed form, then chain through r(x): ∂r/∂x = unit vectors, and ∂²r/∂x² = (I − ûûᵀ)/r on the pair blocks.
- [x] Module constants and the state helpers `muller_brown_state` and `leps_state`.
- [x] `calculators/__init__.py`: re-export `CalculatorProtocol`, `MullerBrownCalculator` and `LEPSCalculator`. It must import nothing heavy, and nothing from slice 04's modules.
- [x] `opt/__init__.py` (exports `Objective`, `ObjectiveValue`) and `opt/objective.py`.
- [x] The tests in the Proof contract, then the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to.
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`. Read it only via `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`.
- **DO NOT** put counters on calculators: counting is `Objective`'s alone.
- **DO NOT** import `coords`, `opt` or `eta_rxncat` from `calculators/`, and **DO NOT** import `ase` anywhere. `opt/objective.py` imports `calculators.base`, never the reverse.
- **DO NOT** add `masses` to `LEPSCalculator`, or a project-rigid option to any calculator: rigid-mode handling belongs to the coordinate systems and the IRC verifier.
- **DO NOT** change the MB or LEPS constants, or `k_z = 1000`.
- **DO NOT** mutate a caller's `Molecule` or array.
- **DO NOT** build xTB or UMA here (slice 04), or anything in `coords/` (slice 05).

## Proof contract

- [x] `tests/unit/test_calculator_protocol.py`: `isinstance(MullerBrownCalculator(), CalculatorProtocol)` and the same for `LEPSCalculator()`. `evaluate(..., hessian=True)` returns forces as well.
- [x] `tests/unit/test_muller_brown.py`: US-003 and US-005 (MB part), and US-006 for MB. A 2-atom state raises `ValueError`. The z mode curvature is exactly `k_z`.
- [x] `tests/unit/test_leps.py`: US-004 and US-005 (LEPS part), and US-006 for LEPS. A 2-atom or 4-atom state raises `ValueError`. Energy is invariant to a rigid translation and rotation (1e-12 eV).
- [x] `tests/unit/test_objective.py`:
  - unit conversion: `Objective(MullerBrownCalculator(), ...)` gradient equals the analytic ∇V to 1e-12;
  - counters across 3 gradient calls and 2 Hessian calls: `n_grad_calls=3`, `n_hess_calls=2`;
  - `n_fd_gradient_runs` adds a fake result's `fd_gradient_runs=12` twice to 24, and `last_hessian_method` is recorded;
  - a fake engine raising `RuntimeError` becomes `CalculatorRunError` with `__cause__` set, while a `CalculatorUnavailableError` propagates as itself;
  - a fake result with NaN energy, or with no Hessian when one was asked for, raises `CalculatorRunError`;
  - US-007, the list-returning eta-shaped engine;
  - the template and input array are unchanged after calls.
- [x] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §5.2 (protocol, `Objective`, units), §5.2.1 (MB), §5.2.2 (rigid modes), §5.2.3 (LEPS), §5.6 (counters feed `diagnostics`), §5.11 (prototype evidence).
- eta @ `3b6d17b`, for the call shape only: `src/eta_rxncat/engines/base.py` (`Engine.evaluate`) and `src/eta_rxncat/core/results.py` (`PotentialResult` field names and units).
- Lore: ADR-0001 (eta call shape, counting in `Objective`), ADR-0006 (working units), ADR-0011 (LEPS pinned).
- Slice 01 provides `Molecule`, `EvalResult`, `units` and `errors`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.1 (01-core-contract)
