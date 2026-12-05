---
id: OPR.0.1.0.8
slice: 08-geodesic-limits
mission: release-0.1.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Make GeodesicInternals build on alkynes and cumulenes (allene, 2-butyne) and on fragments at any separation (two H2 at 6, 8 and 10 A) with linear-chain dihedrals, out-of-plane dihedrals, a joining-weight floor and a rigid-mode-projected rank check, each limit proven gone by tests."
depends_on: [OPR.0.1.0.5]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: coordinates
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/coords/constants.py, src/eta_tsopt/coords/geodesic.py, src/eta_tsopt/coords/base.py, tests/unit/test_geodesic_limits.py, tests/unit/test_geodesic_primitives.py, tests/unit/test_coords_constants.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0005, ADR-0014]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Geodesic limits (linear chains, planar centres, separated fragments)

## Intent

Make `GeodesicInternals` build on alkynes and cumulenes (allene, 2-butyne) and on fragments any distance apart (two H₂ at 6, 8 and 10 Å), with three new primitive rules and an honest rank check, and prove each limit is gone with tests.

**Ledger node:** `coordinates` (Module, parent `eta_tsopt`), the node slice 05 built. Its files: `src/eta_tsopt/coords/*`.

**Why this slice exists (replan R3, mission §2.4).** Slice 05 (OPR.0.1.0.5) passed its audit at `0688aba` with two documented limits, and the person, TJ, decided: **"B: fix both now"** (advisor row `qitem-20261205045550-283c9e0c`, answering `qitem-20261205044307-9c02af65fa76957c`). The two limits, measured on the audited code:
- **Linear chains.** Slice 05's rule 5 drops a dihedral when either of its angles is > 175°, and nothing replaces it. Allene raises `CoordinateRankError` (expected 15, got 12) and 2-butyne raises too (24 vs 23). The lost coordinates are the twist across the chain and the out-of-plane wag of a planar chain end.
- **Separated fragments.** The joining distance's Morse weight falls below the 1e-6 SVD cut-off at about 6 Å for two H₂. They build at 5.0 and 5.5 Å (σ = 9.4e-6 and 2.5e-6) and raise at 6.0 Å and beyond (expected 6, got 5).

Slice 05's `SPEC.md` is audited and stays as it is. This slice changes its code and two of its tests, named below.

## 1. The Confidence Mandate

**Score: 9/10.** The design was prototyped against the audited slice 05 code before this spec was written. The prototype overrides `GeodesicInternals._generate` only, and is kept at `~/.hacf/ts-hacf/drafts/release-0.1.0/r3/proto_r3.py`. With the three rules below, every geometry in this slice builds. Here is what was measured (RDKit 2026.09.3, ETKDG seed 61453 then MMFF):

| Geometry | Expected DOF | Projected rank | σ_k(B·P) | New primitives | Back-transform (0.01 Å) |
|---|---|---|---|---|---|
| allene | 15 | 15 | 0.402 | 4 chain dihedrals | converged, 4 iterations |
| 2-butyne | 24 | 24 | 0.249 | 9 chain dihedrals | converged, 3 |
| ketene | 9 | 9 | 0.529 | 1 out-of-plane | converged, 3 |
| butatriene | 18 | 18 | 0.282 | 4 chain | converged, 4 |
| 2,4-hexadiyne | 30 | 30 | 0.144 | 9 chain | converged, 4 |
| 1,3-dimethylallene | 33 | 33 | 0.133 | 4 chain | converged, 4 |
| formaldehyde | 6 | 6 | 0.835 | 1 out-of-plane | converged, 3 |
| two H₂, 6 / 8 / 10 Å | 6 | 6 | 0.0923 / 0.0922 / 0.0922 | joining weight floored | converged, 3 |

- **The joining step.** On two H₂ at 6, 8 and 10 Å, a ±0.5 Å step on the joining distance converged in 3 iterations, and it landed on the target to 1e-12 Å.
- **Unchanged geometries.** These kept slice 05's primitive lists exactly, and so they still build: ethane, cyclohexene, water, CO₂, linear and bent H₃, propyne, acetylene, acetonitrile, 1,3-butadiyne, benzonitrile, ethylene and acetone.
- **AC2 is unchanged:** +0.300000 Å, a 0.0000° largest ring-angle change, 3 iterations.
- **B is still exact.** B matched FD to ≤ 5e-10 on every geometry above.

The point below 10:
- **The out-of-plane rule goes one step past TJ's words.** It is needed for ketene, a cumulene, and the same rule also fixes formaldehyde. The audited code fails formaldehyde (expected 6, got 5), a planar centre whose neighbours are all terminal. This slice tests formaldehyde because the rule covers it. That limit is reported to the lead as found, not as TJ's decision.
- **The σ_k bound is set from the measurements.** The 1e-2 bound below is 9× under the measured floor-limited value (0.092), so it is a regression guard, not a derived constant.

Questions to reach 10: none open. If a listed geometry fails to build, that is a stop-and-report to the lead, not a relaxed bound.

## Mini-requirements

Rules 1–6 and every other behaviour of slice 05 hold unless a requirement here changes them. Primitive kinds are unchanged: chain and out-of-plane primitives are `kind="dihedral"`, weight `DIHEDRAL_WEIGHT` (0.25). They use slice 05's analytic dihedral B row and wrapped differences. Every new constant is read through the `constants` module at call time, as the existing ones are, so a test can monkeypatch it.

1. **US-001 (joining-weight floor, rule 3).**
   - Add `JOIN_WEIGHT_FLOOR = exp(−MORSE_ALPHA·(DISTANCE_CUTOFF_FACTOR − 1))` to `coords/constants.py`. It is ≈ 0.0925506, the Morse weight a rule-2 distance has at its own cut-off. Give it a docstring.
   - A fragment-joining pair (rule 3's Kruskal edges) gets the weight max(Morse weight, `JOIN_WEIGHT_FLOOR`). Within rule 2's cut-off the Morse weight is already ≥ the floor, so the floor only acts beyond it.
   - Every other distance keeps its plain Morse weight.
2. **US-002 (linear-chain dihedrals, new rule 5b).** These are added after rule 5's dihedrals.
   - **The chain.** A *linear chain* is a path a₀–a₁–…–a_p (p ≥ 2) on the connected graph whose every interior angle a_{t−1}–a_t–a_{t+1} is > 175°.
   - **Finding it.** For each atom a₀ in ascending order, and each neighbour n of a₀ in ascending order:
     - skip it if a₀ is itself a linear centre along this direction (some other neighbour i of a₀ has θ(i, a₀, n) > 175°);
     - otherwise start the path [a₀, n]. While the last atom c has a neighbour d not on the path with θ(previous, c, d) > 175°, append the lowest-index such d;
     - keep the path if it has ≥ 3 atoms. A chain found from both ends is kept once, oriented from its lower-index end.
   - **The dihedrals.** For each kept chain, add i–a₀–a_p–l for each i ∈ nbr(a₀) and each l ∈ nbr(a_p), where i and l are not on the chain, i ≠ l, and θ(i, a₀, a_p) ≤ 175° and θ(a₀, a_p, l) ≤ 175°.
   - **The order.** Sort them by (a₀, a_p, i, l). A dihedral equal to an active primitive or an existing one (canonical key) is not added twice.
3. **US-003 (out-of-plane dihedrals, new rule 5c).** These are added after rule 5b.
   - **Which atoms.** Each atom j that has exactly three neighbours on the connected graph and is an inner atom (second or third position) of no dihedral from rules 1, 5 or 5b.
   - **What it gets.** Exactly one dihedral (a, b, j, c). With its sorted neighbours (n₁, n₂, n₃), take the first of the rotations (n₁, n₂, n₃), (n₂, n₃, n₁), (n₃, n₁, n₂) for which θ(a, b, j) ≤ 175° and θ(b, j, c) ≤ 175°. If none qualifies, none is added, and the completeness check reports it.
   - **The order.** Ascending j.
4. **US-004 (honest completeness check, rule 6).**
   - `check_completeness(b_weighted, x)` counts the rank of B_w·P, where P = I − R Rᵀ and R is `rigid_modes(x)` (unit-mass, in `coords/base.py`). The rank is the count of singular values > 1e-6. It raises `CoordinateRankError(expected, actual)` when that rank is below the expected internal DOF. The expected DOF rule is unchanged.
   - Why: linear bends are measured against fixed Cartesian axes, so their rows leak into the rigid rotations. On 1,3-dimethylallene the raw rank is 34 against 33 expected. A raw count could hide a missing internal coordinate behind that leak; the projected count cannot.
5. **US-005 (what "builds" means).** A geometry *builds* when all of these hold:
   - (a) `GeodesicInternals(symbols).build(x)` raises nothing;
   - (b) the projected rank of US-004 equals the expected internal DOF exactly;
   - (c) σ_k(B_w·P) ≥ 1e-2, where σ_k is the k-th largest singular value and k is the expected DOF;
   - (d) analytic B matches central FD of `values` (step 1e-6 Å, dihedral differences wrapped) to 1e-6 absolute at every primitive;
   - (e) **the back-transform converges.** Take δ = `default_rng(20261205).normal(size=3N)`, scaled to ‖δ‖ = 0.01 Å. Set dq = wrap(values(x + δ) − values(x)), wrapping the dihedrals only. Then `step_cartesian(x, dq)` returns `converged=True` with `iterations ≤ 25` and `residual < 1e-6`.
6. **US-006 (TJ's geometries).** All are built with `rdkit_geometry` (`Chem.AddHs`, `AllChem.EmbedMolecule(mol, randomSeed=61453)`, `AllChem.MMFFOptimizeMolecule`), except the H₂ pairs.
   - Allene `C=C=C` builds (US-005). Its dihedrals are exactly the 4 chain dihedrals (3,0,2,5), (3,0,2,6), (4,0,2,5), (4,0,2,6).
   - 2-butyne `CC#CC` builds. Its dihedrals are exactly the 9 chain dihedrals i–0–3–l, with i ∈ {4,5,6} and l ∈ {7,8,9}, in that order.
   - Two H₂ at s = 6.0, 8.0 and 10.0 Å, atoms (0, 0, 0), (0.74, 0, 0), (0, s, 0), (0.3, s + 0.5, 0.45):
     - each builds;
     - the joining distance (0, 2) has weight == `JOIN_WEIGHT_FLOOR`;
     - `step_cartesian` with dq = ±0.5 Å on that distance (mask None) converges, and r₀₂ changes by ±0.5 within 1e-6 Å.
7. **US-007 (the rest of the family, and no regression).**
   - These build, and their dihedrals end with exactly these new ones (RDKit atom order, after the rule-5 dihedrals):
     - ketene `C=C=O`: rule 5 gives none; rule 5c adds (1,3,0,4);
     - butatriene `C=C=C=C`: rule 5 gives none; rule 5b adds i–0–3–l, i ∈ {4,5}, l ∈ {6,7};
     - 2,4-hexadiyne `CC#CC#CC`: rule 5 gives none; rule 5b adds i–0–5–l, i ∈ {6,7,8}, l ∈ {9,10,11};
     - 1,3-dimethylallene `CC=C=CC`: rule 5 gives 12; rule 5b adds (0,1,3,4), (0,1,3,9), (8,1,3,4), (8,1,3,9);
     - formaldehyde `C=O`: rule 5 gives none; rule 5c adds (1,2,0,3).
   - These build with **no** new primitive. Their dihedral counts equal slice 05's: propyne `CC#C` 0, acetylene `C#C` 0, acetonitrile `CC#N` 0, ethylene `C=C` 4, ethane 9, cyclohexene 43. Water, CO₂, and linear and bent H₃ have 0.
   - Slice 05's AC2 (`tests/unit/test_coords_ac2.py`) passes unchanged.

## 3. Implementation Plan (Task List)

- [x] `coords/constants.py`: `JOIN_WEIGHT_FLOOR` and its docstring.
- [x] `coords/geodesic.py`: in `_generate`, apply the floor to the joining pairs, then add rule 5b (chain finder and chain dihedrals) and rule 5c (out-of-plane), in that order, after rule 5. Update the module docstring.
- [x] `coords/base.py`: project the rigid modes out in `check_completeness`, and update its docstring.
- [x] Update the two slice-05 tests the new behaviour changes (below), then write `tests/unit/test_geodesic_limits.py` and run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to. The rules here come from this spec and the literature only.
- **DO NOT** write to or run anything in `~/PROJECTS/eta-rxncat`.
- **DO NOT** edit `missions/release-0.1.0/slices/05-coordinates/` (it is audited).
- **DO NOT** add a primitive kind or change `InternalPrimitive`. Chain and out-of-plane coordinates are `dihedral`s.
- **DO NOT** add Cartesian fallback rows, or any primitive that is not invariant to rigid motion.
- **DO NOT** change any slice 05 constant (US-003 of slice 05), the expected-DOF rule, the back-transform or `enforce`.
- **DO NOT** loosen a bound here or in slice 05's tests to make a geometry pass. A geometry that does not build is a stop-and-report to the lead.
- **DO NOT** change any slice 05 test except the two named in the Proof contract, and change those only as stated.
- **DO NOT** build the minimizer, P-RFO or IRC (slices 06–07).

## Proof contract

- [ ] `tests/unit/test_geodesic_primitives.py`, exactly two changes; every other test stays byte-identical:
  - `test_separated_fragments_get_one_joining_distance`: the weight assertion becomes `== pytest.approx(max(np.exp(-1.7 * (5.0 - r_cov) / r_cov), constants.JOIN_WEIGHT_FLOOR))`, which is the floor at 5.0 Å;
  - `test_a_failed_build_keeps_the_previous_one`: it monkeypatches `constants.JOIN_WEIGHT_FLOOR` to 0.0 before the far build (the pre-R3 weight), so the build still raises and the test keeps its purpose.
- [ ] `tests/unit/test_coords_constants.py`: `JOIN_WEIGHT_FLOOR == pytest.approx(0.0925506, abs=1e-7)`, and it equals the formula of US-001.
- [ ] `tests/unit/test_geodesic_limits.py` (new): one shared helper that asserts US-005 (a)–(e), used by every case below.
  - **US-001:** the floor does not raise a joining pair whose Morse weight is larger. Two H₂ at (0,0,0), (0.74,0,0), (0,1.2,0), (0.3,1.7,0.45) join on (0, 2), whose weight is the Morse value 0.225937 (±1e-6).
  - **US-002:** chains are found once, between their non-linear ends. The middle atoms of the chain dihedrals are (0, 2) in allene, (0, 3) in 2-butyne and butatriene, and (0, 5) in 2,4-hexadiyne.
  - **US-003:** formaldehyde and ketene each get exactly one out-of-plane dihedral, with atom 0 (the CH₂ carbon) third.
  - **US-004:** a matrix whose raw rank meets the expected DOF only through rigid-rotation leakage raises. Build it from water's B with one internal row replaced by a pure rigid-rotation row.
  - **US-006 and US-007:** parametrised over every geometry named there, with the exact new-primitive counts.
  - Each case prints the projected rank, σ_k and the back-transform iterations (`-s` shows them) for the proof record.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §2.4 R3 (TJ's decision, quoted), §5.3 (primitive rules as amended by R3), §5.11 (R3 prototype evidence).
- Slice 05's audit: `missions/release-0.1.0/slices/05-coordinates/proof/05-qa.md`, "Needs your attention" item 2.
- Lore: ADR-0005 (connected-graph primitives, linear bends, rank invariant), and ADR-0014 (the R3 decision: chain and out-of-plane dihedrals, the joining-weight floor, the projected rank; PROPOSED).
- Prototype: `~/.hacf/ts-hacf/drafts/release-0.1.0/r3/proto_r3.py` (throwaway, not shipped).
- Background, for the chain-dihedral idea only: redundant internal coordinates through linear segments are standard practice (for example Bakken & Helgaker, J. Chem. Phys. 2002, 117, 9160). No code is copied.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.5 (05-coordinates)
