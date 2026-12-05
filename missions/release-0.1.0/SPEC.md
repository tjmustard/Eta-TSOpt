---
id: OPR.0.1.0
mission: release-0.1.0
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope mission create)"
created: "2026-12-05"
intent: "Scaffold Eta-TSOpt v0.1.0: an eta-compatible molecular contract, analytical/xTB/UMA calculators, Morse-weighted geodesic internals, a constrained minimizer, P-RFO and an IRC verifier, under an exact MIT licence gate."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: []
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.1.0 — Foundation, Calculators & Geodesic P-RFO Core

## Intent

Scaffold Eta-TSOpt ("TS") v0.1.0, a standalone MIT Python library that Eta-RxnCat ("eta") imports.
It delivers an eta-compatible molecular contract and calculator call shape, analytical (Müller-Brown,
LEPS), GFN2-xTB and UMA calculators, Cartesian and Morse-weighted geodesic coordinate systems, a
constrained minimizer, a P-RFO saddle optimizer and an IRC verifier, all under an exact MIT licence
gate.

> **How to read this mission.** Written by `spec-resolve@ts-hacf` (stage row
> `qitem-20261205015019-721a26a1`), it hardens `Draft_PRD.md` against all 27 findings of
> `RedTeam_Report.md`. **§5 is the design annex:** every slice is compiled from it, and a builder
> who finds a slice silent on a point reads §5. Each red-team finding's decision is in §2.3, keyed
> `F1`–`F27`. The drafts are preserved at `~/.hacf/ts-hacf/drafts/release-0.1.0/`.

## 1. Introduction & Goals

**Problem.** Transition-state (TS) search fails differently across chemical regimes: Cartesian and
plain redundant internals lock up in rings and go singular on separated fragments. eta needs a
permissively licensed TS engine it can import directly. v0.1.0 builds the numerical core that later
versions (scanner, 2N probe, Lanczos/NEB, motif library, router, benchmarks) extend, and proves it
on surfaces with known answers.

**Solution (v0.1.0).**
1. `Molecule` with eta's `MolecularState` validation, and results named and unit-labelled as eta's `PotentialResult` (TJ Q1).
2. A calculator protocol with **eta's call shape**, `evaluate(state, *, forces=True, hessian=False)`
   (TJ P1). Counting lives in an `Objective` wrapper that the optimizers own.
3. Calculators: `MullerBrownCalculator` and `LEPSCalculator` (analytical), `XTBCliCalculator`
   (GFN2-xTB subprocess) and `UMARuntimeCalculator` (fairchem, no `ase` import from TS).
4. One coordinate-system interface with two implementations, `CartesianCoordinates` and
   `GeodesicInternals` (TJ Q2), with a completeness invariant and linear-bend handling (F1, F2).
5. `GeodesicMinimizer` with `frozen_primitive_indices` (the v0.2.0/v0.3.0 seam).
6. `GeodesicPRFOOptimizer` (mode-following P-RFO with trust radius and Bofill) and `IRCVerifier`.
7. Scaffolding: `pyproject.toml`, `py.typed`, ruff/mypy, and the exact licence gate as a release gate.

**Audience.** eta (library consumer), later TS versions (the base they extend), TJ (the scientist
judging the numerics).

## 2. Confidence Mandate

**Score: 9/10.** Every red-team finding has a decision (§2.3), and every question that went to TJ
is answered (§2.1). The numerics I could check ahead of the build were checked in a throwaway
prototype (§5.11): all 8 AC3 starts converge in ≤ 9 gradient calls, AC2's chosen reading passes
(+0.300 Å, 0.000° ring-angle change, 3 iterations), and the LEPS saddle is pinned. The missing point:
AC5 has been prototyped only in Cartesian coordinates. Geodesic P-RFO through the linear-bend switch
is new code with no prototype, which is why §5.3 makes the builder show B's conditioning along the
AC5 path.

### 2.1 The person's decisions (binding; quoted)

| Id | Decision (verbatim) | Row | Meaning compiled here |
|---|---|---|---|
| Licence | "Let's match the license between ETA and TS" | lead's row `qitem-20261205013456-12acd265` | MIT; exact licence gate (eta's `tools/licence_gate.py`, ADR-0013) is a release gate; no copyleft dependency; `ase` never imported by TS code |
| Sister project | copy eta's own MIT code freely, attributed; interfaces eta-compatible; eta read-only | `qitem-20261205012320-1bd79a426e71a797` | §5.10 copy rules; copies come from commit `3b6d17b` via `git show` (F22) |
| Q1 | "eta's real contract (Rec)" | `qitem-20261205013912-bdd39fa7` | §5.1 `Molecule`, `EvalResult` |
| Q2 | "Cartesian mode + LEPS test (Rec)" | `qitem-20261205014052-3210095b` | §5.3 coordinate interface; AC3 in Cartesian on MB; AC5 geodesic on LEPS |
| Q3 | `requires-python >=3.12,<3.14` — advisor's delegated decision, "Decided by the advisor from TJ's standing words, not asked fresh" | `qitem-20261205014134-b44f7189` | kept (F20, §2.3) |
| P1 | "Match eta's call shape (Rec)" = A | `qitem-20261205015442-8f980c6a` (answers `qitem-20261205014955-928b08a1fcede6eb`) | §5.2: `evaluate(state, *, forces, hessian)` with eta's result field names; counting in an optimizer-owned wrapper; P-RFO as an eta `TransitionStateOptimizer` waits for v1.0.0 |
| P2 | "No extra; copyleft-free (Rec)" = A | `qitem-20261205015442-c33f4629` (answers `qitem-20261205014957-07cc99edc7f91b16`) | no `uma` extra; users or eta's `mlip-uma` bring `fairchem-core`; UMA smoke skips without it |
| P3a | "Both as written (Rec)" = A for AC2 | `qitem-20261205015442-cf5d8507` (answers `qitem-20261205014958-537e45aaecdf3b54`) | §8 AC2 |
| P3b | "Both as written (Rec)" = A for AC3 | `qitem-20261205015443-ecd63130` (answers `qitem-20261205015000-9a5cd80839784ec7`) | §8 AC3 |
| Licence-dev | "One pinned dev-only exemption (Rec)" = A | `qitem-20261205032148-a6f01a9e` (answers `qitem-20261205020459-8807a65e026d2342`) | §5.9: `pathspec` (MPL-2.0, pulled in by mypy) is exempt in `dev` only, pinned to its locked version; `base` stays exemption-free (R2) |
| Clean room | hard rule | operator row `qitem-20261205011928-5a4d580afdda9078` | §6 |

Standing rule (Q1's row): where the handoff's text disagrees with eta's code on shared, mechanical
contracts, follow eta and record the difference (§5.12).

### 2.2 Open questions

None. Nothing in this mission waits on the person.

### 2.3 Red-team findings: decision per finding

Outcomes: **resolved** (the design changed), **accepted** (risk kept, with a human row),
**out of scope** (excluded, with the reason). Part B's per-section questions map onto the same ids,
and each is answered in the row named.

| F | Sev | Outcome | Decision (detail in §5) |
|---|---|---|---|
| F1 | high | resolved | Angles and dihedrals are built over the **connected graph** (covalent graph plus fragment-joining edges), so H₃ has the A–B–C angle. Any angle > 175° is replaced by two **linear-bend** coordinates. Dihedrals whose angles are > 175° are dropped (R3: and replaced by linear-chain dihedrals between the chain's ends, plus one out-of-plane dihedral at a three-neighbour atom no dihedral covers). AC5's test records the smallest weighted singular value of B at every step and asserts ≥ 1e-3 (§5.3). |
| F2 | high | resolved | Completeness invariant: at every primitive build, rank(weighted B, σ > 1e-6) must equal the expected internal DOF (3N−6, 3N−5 if linear, 1 for N = 2, 0 for N = 1). Disconnected fragments are joined by their shortest inter-fragment pair, whatever the cut-off (R3: its weight is floored at `JOIN_WEIGHT_FLOOR`, and the rank is counted with the rigid modes projected out). If the rank still falls short, `CoordinateRankError` is raised; nothing stalls silently. AC5's start geometry is fixed (§8). |
| F3 | high | resolved + TJ (P3a) | Back-transform stop rule: ‖Δx‖₂ < 1e-6 Å within 25 iterations. At the cap it returns the first-order step, flagged `converged=False`. `step_cartesian` takes a `mask` of the primitives in the residual. AC2 is TJ's reading A (§8). |
| F4 | high | resolved | Thresholds, step caps, Hessian-refresh cap and stop reasons are in §5.6. Failure returns `converged=False` with `diagnostics["stop_reason"]`; it never raises. |
| F5 | high | resolved by TJ (P3b) | AC3 start set: the four ±0.15 axis offsets of each saddle, 8 starts (§8). |
| F6 | high | resolved | Optimizer working units are Å, Eh, Eh/Å and Eh/Å². MB: 1 unit = 1 Å and 1 unit = 1 Eh; the particle is `H`, charge 0, multiplicity 2. LEPS is in eV and Å, converted to Eh. The trust radius bounds the 2-norm of the linearised Cartesian step in Å (§5.5). |
| F7 | high | resolved by TJ (P1) | eta's call shape and result field names. The `Objective` wrapper counts calls. The `TransitionStateOptimizer` adapter is v1.0.0 (§3.2). |
| F8 | high | resolved by TJ (P2) | No `uma` extra, so `ase`, `lmdb` and NVIDIA wheels are absent from `uv.lock` and from every gate profile. |
| F9 | medium | resolved | The Hessian is stored and updated in Cartesian space (Eh/Å²) and projected each step. H_q includes the curvature term. Primitives are rebuilt at every step, and a rebuild invalidates nothing (§5.4). |
| F10 | medium | resolved | A committed eta-contract fixture with provenance and a refresh procedure, plus forward and reverse tests. TS never imports `eta_rxncat` (§5.1, §6). |
| F11 | medium | resolved | Port invariants listed, one test each. Attribution header formats for verbatim copies and for ports (§5.10). |
| F12 | medium | resolved | Gate profiles `base` (`uv sync --frozen --no-dev`) and `dev` (`uv sync --frozen`). The test uses synthetic distribution metadata and never installs a copyleft package (§5.9). |
| F13 | medium | resolved | Imaginary-mode rule. An explicit `masses` argument. `mode="frequencies"` (physical surfaces, AC5) or `"eigenvalues"` (MB). Distinctness per coordinate system. Linearity tolerance (§5.7). |
| F14 | medium | resolved | Separate counters: `n_grad_calls` (evaluations with `hessian=False`), `n_hess_calls` (with `hessian=True`), `diagnostics["n_fd_gradient_runs"]` and `["hessian_method"]` (§5.2). |
| F15 | medium | resolved | The audit runs the xTB smoke once with `ETA_TSOPT_XTB` pointing at eta's provisioned 6.8.0 binary, and reports UMA as "verified" or "skipped: <reason>" (§8 AC4). |
| F16 | medium | resolved | `src/eta_tsopt/py.typed` in the scaffold and the wheel. |
| F17 | medium | resolved | Mode following by maximum Cartesian overlap. The initial mode is the lowest, or a caller-given vector. Overlaps are recorded (§5.5). |
| F18 | medium | resolved | Error hierarchy, finite and symmetry validation, a 3600 s xtb timeout, FD Hessians symmetrised with the asymmetry recorded. The optimizer stops with `stop_reason="calculator_error"` (§5.8). |
| F19 | low | resolved | LEPS functional form, parameters and reference saddle pinned (§5.2.3). |
| F20 | low | resolved (kept) | `>=3.12,<3.14` is kept, following eta under the standing mechanical rule. Reason: TS is tested on exactly the interpreters eta runs, and rdkit/torch/fairchem wheels are co-installed and tested there. Revisit when eta lifts its cap. |
| F21 | low | resolved | UMA `device="auto"` (eta); `task_name` accepts only `"omol"`; xtb binary precedence argument > `ETA_TSOPT_XTB` > `ETA_RXNCAT_XTB` > `PATH` (§5.12). |
| F22 | low | resolved | Copy with `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`, never from eta's working tree. Strip eta-internal references (§5.10). |
| F23 | low | resolved | D8 is kept (RDKit most-common-isotope masses) with `masses_source` recorded. The wording now reads: they differ from IUPAC standard weights by up to ~1 amu (Br 78.92 vs 79.90, Cl 34.97 vs 35.45). |
| F24 | low | resolved | Calculators and `Objective` are **not thread-safe** in v0.1.0. v0.3.0 gives one per worker (documented in docstrings). |
| F25 | low | resolved | Minimum `diagnostics` keys listed (§5.6). |
| F26 | low | resolved | Resolve created the ledger (`hyper_ledger.py init`) and one node per slice (`ensure-node`) before the first slice. The audit reconciles through `/hyper-audit`. |
| F27 | medium | resolved | §6 hardened. The licence rule is the gate's allow-list, and `ase` is barred from TS code, not from fairchem's own process. Missing constraints added. |

No finding is **accepted** as a standing risk, and none is out of scope. F7's `TransitionStateOptimizer`
adapter is deferred to v1.0.0 by TJ's own answer (P1 A), not by this stage.

### 2.4 Replan log

| R | Date | Slice | Change | Why |
|---|---|---|---|---|
| R1 | 2026-12-05 | OPR.0.1.0.3 (03-calculator-protocol) | §5.2.1 and slice 03's US-005 now give the MB minima to 6 decimals: (−0.558224, 1.441726), (0.623499, 0.028038), (−0.050011, 0.466694). US-005's stationarity sentence now reads "|∇V| < 1e-2 at the tabulated coordinates", and the root-within-1e-3 check stays. | The builder's halt (lead's row `qitem-20261205025959-9c253113`): at 4 decimals the minima are about 4e-5 from their roots, and with curvatures of about 1e3 that gives \|∇V\| = 0.142, 0.113 and 0.011, so the sentence was false. At 6 decimals, resolve measured \|∇V\| ≤ 1.5e-3 at the minima (and ≤ 2.4e-3 at the 5-decimal saddles). Option B (widening the bound to 0.2) would test nothing. The saddles, AC3's starts and the IRC rule are unchanged: AC3 needs only "two different MB minima", which the more precise points serve better. Mechanical, not TJ's. |
| R2 | 2026-12-05 | OPR.0.1.0.2 (02-licence-gate), compiled under it | §5.9's "pinned exemptions: none in v0.1.0" becomes one exemption: `pathspec==1.1.1`, profile `dev`, licence MPL-2.0, pulled in by mypy. | Found while compiling slice 02: mypy 2.4.1 depends on `pathspec`, whose only licence metadata is the MPL-2.0 classifier, so the `dev` gate could not pass as written. The licence is TJ's: he answered "One pinned dev-only exemption (Rec)" (row `qitem-20261205032148-a6f01a9e`). `base` and the wheel stay copyleft-free, and §6's allow-list rule stands: the exemption is the gate's own pinned mechanism, not a new dependency. |
| R3 | 2026-12-05 | OPR.0.1.0.5 (05-coordinates, audited, unchanged); new slice OPR.0.1.0.8 (08-geodesic-limits), which 06 and 07 now depend on | §5.3 gains three primitive rules and an honest rank check: **3** the fragment-joining distance's weight is max(Morse, `JOIN_WEIGHT_FLOOR` = exp(−1.7·1.4) ≈ 0.0926, a rule-2 distance's weight at its own cut-off); **5b** dihedrals i–a₀–a_p–l across each maximal linear chain a₀…a_p; **5c** one out-of-plane dihedral at each three-neighbour atom that no dihedral has as an inner atom; **6** the rank is counted on B·P, the rigid modes projected out. Slice 05's spec stays as audited; slice 08 changes its code and two of its tests (named in slice 08). | TJ, verbatim: **"B: fix both now"** (advisor row `qitem-20261205045550-283c9e0c`, answering `qitem-20261205044307-9c02af65fa76957c`; not the recommended option). Slice 05's audit (PASS at `0688aba`, `05-coordinates/proof/05-qa.md` item 2) found allene (15 vs 12) and 2-butyne (24 vs 23) rank deficient, and two H₂ deficient from 6 Å (6 vs 5). The prototype (§5.11) builds all of them, plus ketene, butatriene, 2,4-hexadiyne, 1,3-dimethylallene, and two H₂ to 20 Å, with AC2 unchanged. **Beyond TJ's words:** formaldehyde also fails the audited code (6 vs 5). The planar-centre rule that ketene needs fixes it too, so slice 08 tests it, and the lead is told it was found here. A Cartesian-fallback design was rejected because its rows are not invariant to rigid motion. |
| R4 | 2026-12-05 | OPR.0.1.0.6 (06-minimizer, audited, unchanged); OPR.0.1.0.7 (07-saddle-search) gains US-010 | §5.6's minimiser gains the rejected-step rule: on a rejected step (ΔE > 0), R ← min(R, ‖Δx_lin‖₂)/2, whatever ρ is. When a rejection takes R below `TRUST_RADIUS_MIN` = 1e-10 Å, the run stops with a new stop reason, `min_trust_radius` (`converged=False`). Slice 07 carries the `minimize.py` change (US-010), the one `STOP_REASONS` assertion in slice 06's `test_constants`, and a new `test_minimize_stall.py`. Its `depends_on` is unchanged. | Slice 06's audit (PASS, `06-minimizer/proof/06-qa.md`, spec-level note; lead's row `qitem-20261205084611-8492cc05`) ruled US-005 steps 6–8 a low-severity spec defect. A rejected step keeps x, g and H, so the identical step is re-evaluated (a real calculator call) until R/2 falls below it, or for ever when \|ΔE_pred\| ≤ 1e-12. It matters for slice 07 because `IRCVerifier` relaxes with this minimiser on noisy xTB and UMA. In resolve's prototype on the six US-009 MB starts with 1e-6 energy noise, the audited code repeated 528 evaluations and the auditor's halving rule alone still repeated 407 (R fell to about 1e-17, below the resolution of x). With the floor, there were 0 repeats, the noisy runs stopped in 19–36 steps instead of 200, and the clean results and step counts were unchanged (slice 07 §1). **Folded into 07** (the lead's preference) rather than a new slice: the change is two constants and three lines, and a separate slice costs a build-and-audit cycle before tonight's push. **Beyond the audit's suggestion:** the floor and the new stop reason, because without them the repeats remain. Mechanical, not TJ's. |
| R5 | 2026-12-05 | OPR.0.1.0.7 (07-saddle-search, halted, unfinished) gains US-011 | §5.5 gains the **index guard**: when a step leaves a point whose Hessian had exactly one eigenvalue < −1e-6 for one that does not, the step is rejected. x, E and g go back to that point, an exact Hessian is taken there (a refresh, counted against `max_hessian_refreshes`), R ← min(R, ‖Δx_lin‖₂)/2 without the reset to 0.15, and the step is recomputed. With the refreshes spent, the run stops `max_hessian_refreshes` at that point. P-RFO steps are no longer "always accepted": the guard is the one way to reject one. AC5 and AC3 are unchanged: the same criteria, starts, thresholds and caps. | The builder's halt (lead's row `qitem-20261205100739-805336db`): in `GeodesicInternals`, AC5 stopped `max_hessian_refreshes` after 13 steps with min σ 2.5e-10, the §7 risk. The 2nd step, a full 0.15 Å uphill along a Bofill mode with curvature −0.017 Eh/Å² (exact: −0.147), crossed the ridge to r = 0.937/0.795 Å at 175.7°, where the exact internal Hessian has no negative eigenvalue (0.065, 0.065, 0.319, 2.81). P-RFO then climbed the asymmetric stretch into the repulsive wall. In resolve's prototype (§5.11, slice 07 §1), exact Hessians every step, a streak of 1, lowest-mode or negative-mode following, a revert without the exact Hessian, and trust caps of 0.12, 0.10 and 0.075 Å all fail; a 0.05 Å cap passes but is a tuned number. With the guard, AC5 converges in 7 gradient and 2 Hessian calls to 0.9163/0.9166 Å at 179.73°, min σ 0.354, and the frequency IRC verifies it (−1596.8 cm⁻¹, H₂ + H on opposite sides). AC3 is unchanged (8/8, the same gradient counts, the guard never fires), and 16 of 20 varied LEPS starts pass against 10 before. The lead's bound held: AC5's intent (P-RFO in `GeodesicInternals`, IRC-verified) is kept, so this is an algorithm change, not a scope question for TJ. Lore: ADR-0016 (PROPOSED). |

## 3. Scope

### 3.1 In scope

- `pyproject.toml` (hatchling, `src/eta_tsopt`, deps per §5.9, dev group, ruff, mypy, pytest,
  `[tool.eta-tsopt.licence-gate]`), `uv.lock`, `src/eta_tsopt/py.typed`, `README.md`.
- `src/eta_tsopt/`: `__init__.py`, `units.py`, `elements.py`, `errors.py`, `types.py`,
  `calculators/{__init__,base,analytical,xtb_cli,uma_runtime}.py`,
  `coords/{__init__,constants,base,cartesian,geodesic}.py`,
  `opt/{__init__,objective,minimize,prfo,irc}.py`.
- `tools/licence_gate.py` (port of eta's).
- Tests under `tests/unit/`, `tests/integration/`, and the eta-contract fixture under
  `tests/data/eta_contract/`.

### 3.2 Out of scope

- Everything v0.2.0+: `scan/`, `probe/`, `opt/lanczos.py`, `opt/neb_idpp.py`, `library/`,
  `router/`, `cli.py`, `benchmarks/`.
- **Making TS's P-RFO an eta `TransitionStateOptimizer` (`find_saddle`, `TSSearchResult`,
  `forming_bonds`)** is v1.0.0 (TJ P1 A). v0.1.0 only lets an eta-shaped engine drive TS's
  optimizers through `Objective`.
- A full Euler / Page-McIver IRC integrator. v0.1.0's `IRCVerifier` is a mode nudge plus relaxation.
- `tblite` and `xtb-python` adapters; a `uma` extra (TJ P2 A).
- eta's provenance and caching layer (`StageConfig`, `EngineKeying`, artifact store).
- Full JSON/YAML run manifests (v0.9.0). v0.1.0 records the §5.6 `diagnostics` keys.
- Hessians at IRC endpoints. Endpoints are judged by minimizer convergence (§5.7).
- Any write to `~/PROJECTS/eta-rxncat`; anything under `~/Documents/GitHub/Eta_Scripts/`.

### 3.3 Future work from TJ's IDEA.md (not built here)

Mass-aware smart scan → v0.2.0; 2N uphill probing → v0.3.0; template seeding → v0.6.0; validated TS
library and expected-motion model → v0.5.0/v0.7.0; efficiency matrix → v0.9.x. Clean-room note: the
original scan script is nMAP-derived, so only TJ's plain-language description may be used. The seam
v0.1.0 leaves is `frozen_primitive_indices`.

## 4. User Stories (Atomic)

| ID | User Story | Acceptance Criteria | Priority |
|---|---|---|---|
| US-001 | As eta, I want to pass my molecular state to TS without an adapter. | The committed eta fixture (`tests/data/eta_contract/`) validates as `Molecule` unchanged, and its invalid cases are rejected with the same field errors. A `Molecule.model_dump(mode="json")` has exactly eta's field set and round-trips. `charge`/`spin_multiplicity` are required. | P0 |
| US-002 | As eta, I want my engines to drive TS's optimizers. | Any object with `evaluate(state, *, forces, hessian)` returning eta-named fields (lists or arrays) works through `Objective`; a fake list-returning engine drives `GeodesicMinimizer` in a test. | P0 |
| US-003 | As a test author, I want analytical surfaces with exact derivatives. | MB: 3 minima, 2 saddles to 1e-3; LEPS: the reference saddle of §5.2.3 to 1e-4 Å / 1e-5 eV. Analytic gradient and Hessian match central FD (h = 1e-5) to 1e-6 relative (atol 1e-8). | P0 |
| US-004 | As a user with xtb, I want a GFN2-xTB calculator. | Missing binary → `CalculatorUnavailableError` with a provisioning hint; water energy/forces finite and N×3; FD Hessian 3N×3N symmetric with `hessian_method="finite_difference"`. | P0 |
| US-005 | As a user with a UMA checkpoint, I want a UMA calculator that never imports `ase` from TS code. | AST scan of `src/eta_tsopt` finds no `ase` import; the port invariants of §5.10 each have a passing fake-fairchem test; the smoke test skips cleanly without fairchem/checkpoint. | P0 |
| US-006 | As an optimizer, I want Morse-weighted geodesic internals that do not go singular. | §5.3 primitive rules; B analytic matches 1e-6 Å FD; completeness invariant; linear bends; back-transform stop rule; AC2. | P0 |
| US-007 | As v0.2.0/v0.3.0, I want a minimizer that holds chosen primitives exactly. | After every accepted step, every frozen primitive is within 1e-8 (Å or rad) of its target; the rest converge (§5.6). | P0 |
| US-008 | As a user, I want P-RFO to find first-order saddles. | AC3 and AC5 (§8). | P0 |
| US-009 | As a user, I want a TS verified. | §5.7 rule; `irc_verified` set by it. | P0 |
| US-010 | As the release owner, I want an exact licence gate. | `base` and `dev` profiles exit 0; synthetic LGPL/MPL/unknown metadata makes it exit 1; no substring matching. | P0 |
| US-011 | As an optimizer author, I want one coordinate interface. | Minimizer, P-RFO and IRC run unchanged on `CartesianCoordinates` and `GeodesicInternals` (§5.3). | P0 |

## 5. Technical Specifications (design annex)

### 5.0 Architecture and dependency direction

```
eta_tsopt/
  units.py, elements.py, errors.py, types.py      # core contract (slice 01)
  calculators/base.py, analytical.py               # protocol + MB/LEPS (slice 03)
  calculators/xtb_cli.py, uma_runtime.py           # external (slice 04)
  coords/constants.py, base.py, cartesian.py, geodesic.py   # (slice 05; R3 rules: slice 08)
  opt/objective.py                                 # counting wrapper (slice 03)
  opt/minimize.py                                  # (slice 06)
  opt/prfo.py, irc.py                              # (slice 07)
tools/licence_gate.py                              # (slice 02)
```

`types`, `units`, `elements` and `errors` ← `calculators` ← `opt`; `coords` ← `opt`. `calculators` never
imports `coords` or `opt` (`opt/objective.py` imports `calculators.base`, never the reverse).
torch and fairchem are imported only inside `uma_runtime` functions. No module imports `ase` or
`eta_rxncat`.

**Blast radius.** Greenfield: the ledger had 0 nodes before this mission. The only external
consumer is eta (read-only), whose contract is pinned by the §5.1 fixture.

### 5.1 Core contract (`types.py`, `units.py`, `elements.py`, `errors.py`)

- **`units.py`**: a verbatim copy of eta `src/eta_rxncat/engines/units.py` @ `3b6d17b` (CODATA 2018:
  `BOHR_ANGSTROM = 0.529177210903`, `HARTREE_EV = 27.211386245988`), plus TS helpers
  `forces_bohr_to_gradient_ang(f) = -f / BOHR_ANGSTROM` and
  `hessian_bohr2_to_ang2(h) = h / BOHR_ANGSTROM**2`, and the inverses.
- **`elements.py`**: a verbatim copy of eta `src/eta_rxncat/core/elements.py` (Z 1–118).
- **`Molecule`**: a port of eta `MolecularState` (`src/eta_rxncat/core/models.py`). Fields `symbols`,
  `coordinates` (Å, N×3 lists of finite floats), `charge` (StrictInt), `spin_multiplicity`
  (≥ 1, required), `active_atom_indices`, `metadata` (scalar values only), frozen,
  `extra="forbid"`, electron-parity check. Validation is identical to eta's at `3b6d17b`.
  `coords_array()` returns a new `(N, 3)` float64 array, and `with_coordinates(x)` returns a new
  `Molecule`. Nothing mutates a caller's model or array.
- **`InternalPrimitive`**: `kind: Literal["bond","angle","dihedral","linear_bend"]`,
  `atoms: tuple[int, ...]` (length 2/3/4/3), `weight: float` (> 0), and `axis: int | None` (0 or 1 for
  `linear_bend`, else None). Frozen.
- **`EvalResult`** (eta field names and units; numpy inside):
  `energy_hartree: float` (finite), `forces_hartree_per_bohr: NDArray (N,3) | None`,
  `hessian_hartree_per_bohr2: NDArray (3N,3N) | None` (index `3*atom+axis`, exactly symmetric,
  unprojected), `hessian_method: Literal["analytic","finite_difference"] | None` (set iff a
  Hessian is), `hessian_max_asymmetry: float | None` (≥ 0, set iff a Hessian is), and
  `fd_gradient_runs: int = 0` (a TS extra: gradient evaluations spent inside an FD Hessian).
  Validation rejects non-finite values, wrong shapes and a non-symmetric Hessian. Arrays are
  copied in and returned read-only (`flags.writeable = False`).
- **`TSResult`**: the handoff §4.1 fields verbatim: `converged`, `method_used`, `tier_used`
  (v0.1.0 always `"none"`), `ts_molecule: Molecule`, `energy_ha`, `imaginary_freq_cm1: float | None`,
  `irc_verified`, `n_grad_calls`, `n_hess_calls`, `wall_time_sec`, `diagnostics: dict[str, Any]`.
- **`errors.py`**: `TSOptError(Exception)`. `CalculatorError(TSOptError)`, with subclasses
  `CalculatorUnavailableError` (missing binary, package or checkpoint) and `CalculatorRunError`
  (non-zero exit, timeout, SCF failure, missing or unparsable output, non-finite result).
  `CoordinateError(TSOptError)`, with subclass `CoordinateRankError`.
- **eta-contract fixture** `tests/data/eta_contract/`: `molecular_state_valid.json` (≥ 3 dumps:
  closed-shell water; a doublet radical; a molecule with `active_atom_indices` and scalar
  `metadata`), `molecular_state_invalid.json` (≥ 6 cases: missing `charge`, missing
  `spin_multiplicity`, a parity violation, an unknown key, non-scalar metadata, a duplicate active
  index), each with the field eta's validator names, and `PROVENANCE.md`. The provenance file
  records the eta path and the full sha `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`, eta's
  `MolecularState` field list, and the refresh procedure: re-read
  `git -C ~/PROJECTS/eta-rxncat show <sha>:src/eta_rxncat/core/models.py`, hand-edit the JSON and
  bump the sha. Eta is never imported or run. A drift test asserts that `Molecule.model_fields` keys
  equal the field list recorded in the fixture. The reverse test dumps a TS `Molecule` and asserts
  exactly that key set, then round-trips it.

### 5.2 Calculators (eta call shape, TJ P1 A)

- **`CalculatorProtocol`** (`calculators/base.py`, `typing.Protocol`):
  `evaluate(self, state: Molecule, *, forces: bool = True, hessian: bool = False) -> EvalResult`.
  `hessian=True` implies forces. Calculators carry **no counters** (eta's engines carry none);
  counting is `Objective`'s job.
- **`Objective`** (`opt/objective.py`, owned by the optimizers): `Objective(calculator, template: Molecule)`.
  `calculator` is anything with that `evaluate` signature, whose result exposes
  `energy_hartree`, `forces_hartree_per_bohr` and `hessian_hartree_per_bohr2` (lists or arrays; eta's
  `PotentialResult` qualifies). `Objective.at(x_ang) -> ObjectiveValue(energy_eh,
  gradient_eh_per_ang (3N,), hessian_eh_per_ang2 (3N,3N) | None)` and
  `Objective.at(x, hessian=True)`. It converts with §5.1's helpers and counts:
  `n_grad_calls` (+1 per `hessian=False` call), `n_hess_calls` (+1 per `hessian=True` call,
  which is not also a gradient call), `n_fd_gradient_runs` (+ `fd_gradient_runs` from the result,
  0 when absent), and the last `hessian_method`. It wraps any exception the calculator raises that
  is not a `CalculatorError` into `CalculatorRunError`, chained, and validates finiteness itself.
  It is not thread-safe.
- **Units (F6).** The optimizers work in **Å, Eh, Eh/Å, Eh/Å²**. The trust radius, step
  thresholds and IRC displacements are in Å (or Å·√amu).

#### 5.2.1 `MullerBrownCalculator`

V(x,y,z) = Σₖ Aₖ exp(aₖ(x−x⁰ₖ)² + bₖ(x−x⁰ₖ)(y−y⁰ₖ) + cₖ(y−y⁰ₖ)²) + ½·k_z·z², with
A = (−200, −100, −170, 15), a = (−1, −1, −6.5, 0.7), b = (0, 0, 11, 0.6), c = (−10, −10, −6.5, 0.7),
x⁰ = (1, 0, −0.5, −1), y⁰ = (0, 0.5, 1.5, 1), **k_z = 1000**. The prototype showed k_z = 100 lets
one AC3 start latch onto the z mode, while k_z = 1000 does not. Unit mapping: 1 MB length ≡ 1 Å,
1 MB energy ≡ 1 Eh. Forces are reported as −∇V·`BOHR_ANGSTROM` (Eh/Bohr) and the Hessian as
∇²V·`BOHR_ANGSTROM`² (Eh/Bohr²), so `Objective` hands the optimizers ∇V in MB units exactly.
The state is one atom: `symbols=["H"]`, `charge=0`, `spin_multiplicity=2`. Analytic gradient and
Hessian; `hessian_method="analytic"`. References (prototype, 1e-4): saddles (−0.82200, 0.62431)
E = −40.665 and (0.21249, 0.29299) E = −72.249; minima (−0.558224, 1.441726) E = −146.70,
(0.623499, 0.028038) E = −108.17 and (−0.050011, 0.466694) E = −80.77 (6 decimals: R1).

#### 5.2.2 Rigid modes on analytical surfaces

MB is an external field (not translation-invariant): its users pass `project_rigid=False` /
`rigid_modes="none"`. LEPS, xTB and UMA are invariant.

#### 5.2.3 `LEPSCalculator` (pinned, F19)

Sato LEPS form, energy zero at three separated atoms, with r the three pair distances (Å) of atoms
(A, B, C) = state atoms (0, 1, 2):
- Q(r) = (D/4)·[(3+S)·e^{−2α(r−r₀)} − (2+6S)·e^{−α(r−r₀)}]
- J(r) = (D/4)·[(1+3S)·e^{−2α(r−r₀)} − (6+2S)·e^{−α(r−r₀)}]
- V = [Q_AB + Q_BC + Q_AC − √(J_AB² + J_BC² + J_AC² − J_AB·J_BC − J_BC·J_AC − J_AB·J_AC)] / (1+S)

Defaults (H₃, Sato's S): **D = 4.746 eV, α = 1.942 Å⁻¹, r₀ = 0.742 Å, S = 0.18**, all
constructor arguments. Energies are converted with `/ HARTREE_EV`. It requires exactly 3 atoms
(`ValueError` otherwise). It reports the analytic gradient and analytic Hessian (chain rule through
the distances), with `hessian_method="analytic"`. Masses are **not** a calculator argument
(F13): they belong to `IRCVerifier`. The state is `["H","H","H"]`, charge 0, multiplicity 2.
**Reference saddle (prototype):** collinear and symmetric, r_AB = r_BC = 0.915613 Å (±1e-4),
E = −4.516965 eV = −0.1659954 Eh (±1e-5 eV), one imaginary mode ≈ −1581 cm⁻¹ with H masses. H₂
asymptote: r_e = 0.742 Å, E = −4.746 eV. Barrier 0.229 eV.

#### 5.2.4 `XTBCliCalculator` (port of eta `engines/xtb_subprocess.py`, D2, D3)

`XTBCliCalculator(method="gfn2", solvent=None, n_threads=1, binary=None, timeout_s=3600.0)`.
- **Binary:** `binary` argument > `ETA_TSOPT_XTB` > `ETA_RXNCAT_XTB` > `shutil.which("xtb")`. When
  none resolves, `CalculatorUnavailableError` names all four and eta's provisioning hint.
- **Run:** a fresh `tempfile.TemporaryDirectory()` per run, `subprocess.run([...], shell=False,
  timeout=timeout_s)`, an `xtb coord.xyz --gfn 2 --chrg <q> --uhf <mult−1> --grad` run; parse
  `energy` and `gradient`. **Never** `--hess` (D2: xtb's `hessian` file is projected).
- **Hessian:** central differences of `--grad` forces, step 0.005 Bohr (eta's `fd.py`): 6N runs,
  symmetrised, with `hessian_max_asymmetry`, `hessian_method="finite_difference"` and
  `fd_gradient_runs=6N`.
- **Failures:** a non-zero exit, a timeout, a missing or unparsable `gradient`, or a non-finite value
  raises `CalculatorRunError`. A failure inside an FD Hessian aborts the whole Hessian, never
  returning a partial one.

#### 5.2.5 `UMARuntimeCalculator` (port of eta `engines/_fairchem_bridge.py` + `uma_direct.py`, D4–D7)

`UMARuntimeCalculator(model_name="uma-s-1p2p1", task_name="omol", device="auto", checkpoint=None)`.
`task_name` other than `"omol"` raises `ValueError`. torch and fairchem are imported inside functions
only. The port invariants (one test each with a fake `fairchem` module injected into `sys.modules`,
§5.10): builds `AtomicData` directly (no `FAIRChemCalculator`); always sets `charge` and `spin`
(spin = multiplicity); `inference_settings="high-precision"`; loads with `local_files_only=True`;
refuses direct-force checkpoints; converts eV → Eh and eV/Å → Eh/Bohr with §5.1's constants. Hessian:
central FD of forces (eta `fd.py`). Missing torch, fairchem or checkpoint raises
`CalculatorUnavailableError`, whose hint says to install `fairchem-core` (no TS extra, TJ P2 A).

### 5.3 Coordinate systems (TJ Q2; F1, F2, F3)

**Interface** `CoordinateSystem` (`coords/base.py`, Protocol), all in Å / rad:
`build(x) -> None` (re-derives primitives at geometry `x`, shape (3N,)); `values(x) -> q`;
`b_matrix(x) -> B` (weighted, (M, 3N)); `b_pinv(x) -> B⁺` (SVD, σ < 1e-6 dropped);
`gradient_to_internal(x, g_x) -> g_q = (B⁺)ᵀ g_x`; `hessian_to_internal(x, H_x, g_x) -> H_q` (with the
curvature term, §5.4); `step_cartesian(x, dq, mask=None) -> BackTransformResult`;
`primitives` (tuple of `InternalPrimitive`); `n_internal_dof(x) -> int`.

**`CartesianCoordinates(n_atoms, project_rigid: bool)`**: B = I (or the projector onto the
complement of the rigid modes when `project_rigid`); `step_cartesian` is exact in one iteration.

**`GeodesicInternals(symbols, active_primitives=())`**, primitive rules at each `build`:
1. `active_primitives` first, weight 1.0, in the given order (stable indices 0…k−1).
2. Pairs with r_ij ≤ 2.4·(r_i + r_j) (Pyykkö single-bond radii, `coords/constants.py`), weight
   w_ij = exp(−1.7·max(0, r_ij − r_cov)/r_cov), r_cov = r_i + r_j.
3. **Connected graph** = the covalent graph (r_ij ≤ 1.30·r_cov) plus fragment-joining edges: while
   the graph has more than one component, add the shortest pair between two different components
   (Kruskal order). A joining pair is also added as a distance primitive (Morse weight) if rule 2
   missed it. **R3:** a joining pair's weight is max(Morse weight, `JOIN_WEIGHT_FLOOR`), with
   `JOIN_WEIGHT_FLOOR` = exp(−1.7·(2.4 − 1)) ≈ 0.0926, so fragments any distance apart stay in rank.
4. Valence angles (weight 0.5) over the connected graph. An angle with θ > 175° is replaced by **two
   linear-bend coordinates** (weight 0.5 each). For atoms i–j–k, ê_ik = unit(x_k − x_i). û is the
   Cartesian unit axis with the smallest |·ê_ik|, orthogonalised to ê_ik and normalised, chosen at
   `build` and then held fixed. ŵ = ê_ik × û. LB_u = (ê_ji + ê_jk)·û and LB_w = (ê_ji + ê_jk)·ŵ, with
   ê_ji = unit(x_i − x_j).
5. Proper dihedrals (weight 0.25) over the connected graph, skipping any whose i–j–k or j–k–l angle
   is > 175°. Dihedral differences are wrapped to [−π, π].
   - **5b (R3), linear chains:** for each maximal linear chain a₀–…–a_p (p ≥ 2, every interior angle
     > 175°), add dihedrals i–a₀–a_p–l over the chain's outside neighbours i of a₀ and l of a_p, with
     the two end angles ≤ 175°. They restore the twist and the end wags (allene, 2-butyne).
   - **5c (R3), planar centres:** each atom with exactly three neighbours that is an inner atom of no
     dihedral gets one out-of-plane dihedral (a, b, j, c) over its neighbours (ketene, formaldehyde).
   - Both are `kind="dihedral"`, weight 0.25. Slice 08 has the exact construction and order.
6. **Completeness invariant:** rank(weighted B, σ > 1e-6) must equal the expected internal DOF
   (R3: counted on B·P, with P the projector off the unit-mass rigid modes, because linear-bend rows
   leak into rotations):
   3N−6; 3N−5 if linear (smallest principal moment of inertia < 1e-4 × the largest, unit masses);
   1 for N = 2; 0 for N = 1. A shortfall raises `CoordinateRankError(expected, actual)`.

B is analytic for every kind, validated against central FD at 1e-6 Å to 1e-6 absolute.

**Back-transform** `step_cartesian(x, dq, mask)`: the target is q_goal = q(x) + dq. Iterate
Δx = B_m⁺ · W_m · wrap(q_goal − q(x)), with B_m and W_m restricted to the masked primitives,
**until ‖Δx‖₂ < 1e-6 Å, at most 25 iterations**. It returns `BackTransformResult(x, converged,
iterations, dx_norm, residual)`. At the cap, or if ‖Δx‖ grows above 10× its first value, it returns
the first-order step x + B⁺W·dq with `converged=False`. The optimizers count those fallbacks in
`diagnostics["backtransform_fallbacks"]`.

**Constraint polish** `enforce(x, indices, targets)`: Newton on the selected primitives only,
Δx = B_f⁺(t − q_f(x)) until max|t − q_f| < 1e-8 (Å or rad), at most 25 iterations; raises
`CoordinateError` if not met.

**AC5 conditioning proof (F1):** the AC5 test records min σ(weighted B) at every P-RFO step in
`diagnostics["min_singular_value"]` and asserts every value ≥ 1e-3.

### 5.4 Hessian handling (F9)

The Hessian, exact or updated, lives in **Cartesian space** (Eh/Å²). Each step: `build(x)`, then
g_q = (B⁺)ᵀg_x and H_q = (B⁺)ᵀ(H_x − K)B⁺, where K = Σ_m (g_q)_m · w_m · ∂²q_m/∂x². K comes from
central differences of B (step 1e-5 Å). Quasi-Newton updates (BFGS for the minimizer, Bofill for
P-RFO) act on H_x with Cartesian Δx and Δg. An update is skipped when |ξ|·|Δx| < 1e-12, with
ξ = Δg − H_xΔx. Because nothing is stored in internal space, a primitive rebuild invalidates nothing.
`CartesianCoordinates` has K = 0.

### 5.5 P-RFO (`GeodesicPRFOOptimizer`)

`GeodesicPRFOOptimizer(coords, *, trust_radius=0.15, fmax=FMAX_PHYSICAL, max_steps=100,
max_hessian_refreshes=3, initial_mode=None)`, `optimize(objective, x0) -> TSResult`.
- Exact Hessian at step 0 (`Objective.at(x, hessian=True)`). After that, Bofill.
- Diagonalise H_q. The followed mode at step 0 is the lowest eigenvector, or the one with the
  largest |overlap| with `initial_mode` (a Cartesian vector). At later steps it is the eigenvector
  whose Cartesian image (B⁺v, normalised) has the largest |overlap| with the previous followed
  Cartesian mode. The overlaps go to `diagnostics["mode_overlap"]`.
- Maximise along the followed mode with λ_p = ½λ_k + ½√(λ_k² + 4g̃_k²), and minimise along the rest
  with λ_n the lowest eigenvalue of the RFO augmented Hessian.
- **Trust radius:** Δx_lin = B⁺ s_q. If ‖Δx_lin‖₂ > R, scale s_q by R/‖Δx_lin‖₂. Then
  `step_cartesian`. R starts at and never exceeds 0.15 Å (the handoff's cap). ρ = ΔE_actual /
  ΔE_quadratic: R ← R/2 when ρ < 0.25 or ρ > 1.75, and R ← min(2R, 0.15) when 0.75 ≤ ρ ≤ 1.25. Steps
  are taken whatever ΔE is; only the index guard rejects one.
- **Index guard (R5):** when a step leaves a point with exactly one eigenvalue < −1e-6 for a point
  without exactly one, it is rejected: x, E and g return to that point, an exact Hessian is taken there
  (a refresh, counted against `max_hessian_refreshes`; with none left, the run stops
  `max_hessian_refreshes` at that point), R ← min(R, ‖Δx_lin‖₂)/2 with no reset to 0.15, and the step
  is recomputed. Slice 07's US-011 gives the exact bookkeeping.
- **Exact refresh** when R < 1e-3 Å, or when H_q's count of eigenvalues < −1e-6 has been ≠ 1 for 3
  consecutive steps. Each refresh resets R = 0.15 and counts against `max_hessian_refreshes`; when
  the refreshes are spent, the optimizer stops (`stop_reason="max_hessian_refreshes"`).
- **Convergence:** max |component| of the (free) Cartesian gradient ≤ `fmax`.
- Result: `TSResult` with `method_used="prfo"`, `tier_used="none"`, `irc_verified=False` (set only by
  `IRCVerifier`), and the counters from `Objective`.

### 5.6 Thresholds, caps, failure semantics (F4, F25)

- `FMAX_PHYSICAL = 0.02 / HARTREE_EV` Eh/Å (7.35e-4; master handoff §2.4, 0.02 eV/Å).
  `FMAX_SURFACE = 1e-4` (MB units; the prototype converged all 8 AC3 starts at this value).
- Caps: P-RFO `max_steps=100`, `max_hessian_refreshes=3`. Minimizer `max_steps=200`. Each IRC
  relaxation `max_steps=200`.
- **Failure never raises.** It returns `converged=False` with `diagnostics["stop_reason"]` ∈
  {`converged`, `max_steps`, `max_hessian_refreshes`, `min_trust_radius` (minimiser only, R4),
  `calculator_error`, `coordinate_error`},
  plus `diagnostics["error"]` (message) for the last two. Only `CalculatorError` and
  `CoordinateError` are caught. Any other exception is a bug and propagates.
- **Minimizer** (`GeodesicMinimizer(coords, *, fmax, max_steps=200, trust_radius=0.15,
  frozen_primitive_indices=())`): an RFO minimisation step on a BFGS Hessian kept in Cartesian space
  (§5.4). The initial Hessian is the builder's choice, recorded in
  `diagnostics["initial_hessian"]`. The frozen primitives' components are projected out of g_q, and
  their targets (the values at x0) are re-imposed with `enforce` after every step. Convergence is
  max |projected Cartesian gradient| ≤ `fmax`. **Rejected steps (R4):** a step with ΔE > 0 is
  rejected and sets R ← min(R, ‖Δx_lin‖₂)/2, so the next step is never the same point. When a
  rejection takes R below `TRUST_RADIUS_MIN` = 1e-10 Å, the run stops with `min_trust_radius`.
- **`diagnostics` minimum keys** (every optimizer): `stop_reason`, `n_steps`, `fmax`, `max_steps`,
  `trust_radius_initial`, `trust_radius_final`, `n_hessian_refreshes`, `n_fd_gradient_runs`,
  `hessian_method`, `coordinate_system`, `backtransform_fallbacks`, `calculator` (class name),
  `ts_version` (`eta_tsopt.__version__`). `IRCVerifier` adds `masses_source`.

### 5.7 IRC verifier (F13)

`IRCVerifier(minimizer_factory, *, mode: Literal["frequencies","eigenvalues"], masses=None,
rigid_modes: Literal["auto","none"]="auto", displacement=0.15, imag_cutoff_cm1=-50.0,
eig_cutoff=-1e-3, distinct_tol=0.1)`, `verify(objective, x_ts) -> IRCReport`.
- **Masses:** the `masses` argument (amu), else RDKit most-common-isotope masses from `symbols`
  (eta `thermo/masses.py`, D8). `masses_source` is `"argument"` or `"rdkit-most-common-isotope"`.
- **Rigid modes** for `"auto"`: N = 1 → 3 translations; linear (smallest principal moment of the
  mass-weighted inertia tensor < 1e-4 × the largest) → 5; otherwise 6. `"none"` projects nothing.
- **`mode="frequencies"`** (xTB, UMA, LEPS/AC5): project the mass-weighted Hessian. It passes
  iff **exactly one** frequency is < `imag_cutoff_cm1`. Frequencies in (−50, 0) cm⁻¹ are recorded
  in `soft_imaginary_modes` and do not fail. `imaginary_freq_cm1` is reported. The displacement is
  ±0.15 Å·√amu along the mass-weighted mode.
- **`mode="eigenvalues"`** (MB): raw Hessian in working units, no projection. It passes iff exactly
  one eigenvalue is < `eig_cutoff`. The displacement is ±0.15 (coordinate units) along the unit
  eigenvector. `imaginary_freq_cm1=None`.
- **Relaxation:** each displaced point is relaxed with the minimizer (§5.6). Both relaxations must
  converge.
- **Distinct:** with rigid modes projected, the endpoint RMSD after Kabsch alignment (fixed atom
  labels) must be > `distinct_tol` Å, and each endpoint's RMSD from the TS must be > `distinct_tol`.
  With `rigid_modes="none"`, use the plain Euclidean distance. Both endpoints must also have energy
  below the TS.
- `irc_verified = mode check ∧ both relaxations converged ∧ distinct`. The `IRCReport` carries every
  sub-verdict and the endpoint geometries and energies.

### 5.8 Errors and validation (F18)

§5.1's hierarchy. `EvalResult` rejects non-finite values. FD Hessians are symmetrised by the
calculator before validation. The optimizers catch `CalculatorError`/`CoordinateError` per §5.6.

### 5.9 Packaging and licence gate (F8, F12, F16, F20)

- `requires-python = ">=3.12,<3.14"`. Runtime deps: `numpy>=1.26`, `scipy>=1.12`, `pydantic>=2.6`,
  `pyyaml>=6.0`, `rdkit>=2024.3`, `networkx>=3.2`. Dev group: `pytest`, `ruff`, `mypy`,
  `types-PyYAML`. **No optional extras** (TJ P2 A). Hatchling wheel of `src/eta_tsopt`, including
  `py.typed`.
- ruff: line 100, `E,F,W,I,D`, Google docstrings. mypy: `strict = true` with the pydantic plugin
  (D12, eta's `pyproject.toml`).
- **Gate** `tools/licence_gate.py`, ported from eta's with exact SPDX/classifier/name evaluation and
  no substring matching. It reads `[tool.eta-tsopt.licence-gate]` (allow-list, pinned exemptions:
  exactly one in v0.1.0, `pathspec` 1.1.1 in profile `dev` only, TJ's decision, R2). Profiles come from config: `base` = the env from `uv sync --frozen --no-dev`;
  `dev` = `uv sync --frozen`. The skip set is `{"eta-tsopt", "pip"}`. Release gate: both profiles
  exit 0. Tests build synthetic `importlib.metadata`-like distributions (an LGPL one, an MPL one, an
  unknown one, a "GPL" substring inside an allowed name, an exemption whose version differs) and
  never install a package.

### 5.10 Copying from eta (F11, F22)

- Source: always `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`, never the working tree.
- A verbatim copy's module header reads: `from Eta-RxnCat <path> @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT)`.
- A port's header reads: `from Eta-RxnCat <path> @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: <one line of what changed>`.
- Eta-internal references (mission ids, R-numbers, TJ timestamps, `StageConfig` keys) are stripped.
- The commit message names each eta source path and the sha.
- eta's third-party material under another licence (for example `uma_LICENSE.txt`) is never copied.

### 5.11 Prototype evidence (resolve's throwaway scripts, not shipped)

- **MB, Cartesian P-RFO** (exact Hessian at step 0, Bofill, R = 0.15, overlap following,
  fmax 1e-4, k_z = 1000): the 8 AC3 starts converged in 5, 6, 7, 9 and 5, 4, 8, 6 gradient calls, all to
  the correct saddle.
- **AC2, Gauss-Newton back-transform** on RDKit-built cyclohexene (seed 61453, MMFF): with the other
  distance primitives free, the bond gained +0.300 Å, the six ring angles changed by 0.000°, and it
  converged in 3 iterations. With every primitive held, it reached only +0.241 Å with 2.9° of
  ring-angle change. That is why AC2's mask is part of the criterion.
- **LEPS, Cartesian P-RFO** from (r_AB 0.80, r_BC 1.10, 150°): converged in 11 gradient calls to
  r = 0.915/0.915 Å, 179.7°.
- **R5, P-RFO index guard** (`~/.hacf/ts-hacf/drafts/release-0.1.0/r5/`, throwaway copies of the
  builder's uncommitted slice 07 `prfo.py`): AC5 in `GeodesicInternals` converged in 7 gradient and 2
  Hessian calls (1 rejection) to r = 0.9163/0.9166 Å, 179.73°, min σ 0.354; the frequency IRC found
  one mode at −1596.8 cm⁻¹ and ends at r = 0.742 Å on opposite sides. AC3: 8/8, 5, 6, 7, 9 and 5, 4, 9, 6
  gradient calls, 0 rejections. 16 of 20 varied LEPS starts pass the search and the IRC (10 without
  the guard). The failed variants are in slice 07 §1.
- **R3, geodesic limits** (`~/.hacf/ts-hacf/drafts/release-0.1.0/r3/proto_r3.py`, against the audited
  slice 05 code; RDKit seed 61453 + MMFF). On the audited rules: allene raised (15 vs 12), 2-butyne
  (24 vs 23), ketene (9 vs 8), butatriene (18 vs 17), 2,4-hexadiyne (30 vs 29), 1,3-dimethylallene (33 vs
  32) and formaldehyde (6 vs 5). Two H₂ built at 5.0 and 5.5 Å (σ_min 9.4e-6, 2.5e-6) and raised at
  6, 7, 8, 10, 15 and 20 Å (6 vs 5). With rules 3, 5b, 5c and the projected rank, every one of them
  builds, with projected rank = expected and σ_k(B·P) between 0.092 (two H₂ at every separation) and
  0.835. A 0.01 Å consistent back-transform converged in 3–4 iterations on each, and a ±0.5 Å joining
  step at 6, 8 and 10 Å converged in 3. B matched FD to ≤ 5e-10. The geometries that already built
  gained no primitive, and AC2 is unchanged (+0.300000 Å, 0.0000°, 3 iterations).

### 5.12 Handoff text vs eta (followed eta, per TJ's standing rule)

| Handoff | eta @ 3b6d17b | TS |
|---|---|---|
| `Molecule.coords`, `multiplicity`, defaults | `coordinates`, `spin_multiplicity`, required | eta (Q1) |
| `EvalResult.gradient_ha_ang` | forces Eh/Bohr, Hessian Eh/Bohr² | eta (Q1) |
| `evaluate(mol, compute_hessian)` + counters on calculator | `evaluate(state, *, forces, hessian)`, no counters | eta (P1) |
| xtb `--hess` | `--grad` + FD Hessian | eta (D2) |
| UMA `uma-s-1p1`, `device="cuda"`, free `task_name` | `uma-s-1p2p1`, `device="auto"`, omol only | eta (D5, F21) |
| "IUPAC masses" | RDKit most-common-isotope | eta (D8, F23) |
| `requires-python >=3.11` | `>=3.12,<3.14` | eta (Q3, F20) |
| `XTBCliCalculator` checks `which("xtb")` only | argument > env > which | eta (D3) + `ETA_TSOPT_XTB` first (F21) |

### 5.13 Execution checklist (the slices)

1. `01-core-contract`: pyproject, package, `py.typed`, units, elements, errors, types, eta fixture, README.
2. `02-licence-gate`: the gate port and its tests; the gate run on `base` and `dev`.
3. `03-calculator-protocol`: protocol, `Objective`, MB, LEPS.
4. `04-external-calculators`: xTB and UMA ports and smoke tests.
5. `05-coordinates`: interface, Cartesian, geodesic, AC2.
5b. `08-geodesic-limits` (R3, built after 05 and before 06): linear-chain and out-of-plane dihedrals,
   the joining-weight floor, the projected rank; allene, 2-butyne and two H₂ at 6, 8 and 10 Å.
6. `06-minimizer`: `GeodesicMinimizer` with frozen primitives.
7. `07-saddle-search`: P-RFO, IRC, AC3, AC5, and (R4, US-010) the minimiser's rejected-step rule, and (R5, US-011) the P-RFO index guard.

### 5.14 Dependencies

Runtime: numpy, scipy, pydantic, pyyaml, rdkit, networkx (all permissive). User-provisioned, never
declared: `fairchem-core` and `torch` (FAIR Chemistry Licence weights), and the `xtb` 6.8.0 binary
(LGPL-3.0, run only as a separate process, never vendored).

## 6. Negative Constraints

- **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to.
- **DO NOT** write, branch, commit, run tests, `uv sync` or run any writing tool in
  `~/PROJECTS/eta-rxncat`. Read it only through `git show 3b6d17b:<path>`.
- **DO NOT** import `eta_rxncat` from TS code or tests.
- **DO NOT** import `ase` from any TS module or test file. (fairchem may load it in its own process
  during the UMA smoke test, and that test does not assert its absence.) **DO NOT** use
  `fairchem.core.FAIRChemCalculator`.
- **DO NOT** add a dependency whose licence is not on the gate's allow-list. The allow-list, not a
  GPL/AGPL/LGPL deny-list, is the rule. **DO NOT** add optional extras (TJ P2 A).
- **DO NOT** copy eta third-party material under another licence, copy eta code without the §5.10
  header, or copy from eta's working tree.
- **DO NOT** default `charge` or `spin_multiplicity`.
- **DO NOT** use xtb's `--hess` Hessian; **DO NOT** invoke a subprocess with `shell=True` or outside a
  fresh temp directory.
- **DO NOT** download at runtime: UMA loads with `local_files_only=True`.
- **DO NOT** mutate a caller's `Molecule` or array.
- **DO NOT** report `converged=True` or `irc_verified=True` without the checks of §5.5–5.7.
- **DO NOT** build anything in §3.2.

## 7. Risks & Mitigation

| Risk | Trigger | Mitigation |
|---|---|---|
| Geodesic P-RFO through the angle → linear-bend switch fails AC5 | AC5 fails, or min σ < 1e-3 | **Happened** (R5): a step overshot the ridge on a Bofill Hessian, not a fault of the switch. The index guard (§5.5) fixes it in the prototype. If AC5 still fails as built, it goes to the lead for another Replan, not a looser test. |
| AC2's reading A verifies the back-transform machinery more than the Morse weighting: with the other distances free, the target is consistent, so angles hold by construction | The person expected AC2 to show the weighting preserving angles | §5.11 evidence goes to the lead with this hand-off. The held-everything variant (2.9°) is recorded. The person decided A on row `qitem-20261205015442-cf5d8507`. |
| eta's real engines are never run against TS (TS never imports eta) | v1.0.0 integration finds a mismatch | A fake list-returning, eta-shaped engine drives the minimizer (US-002). §5.1's fixture pins the state contract. |
| FD Hessian cost on xTB | refreshes on big systems | `max_hessian_refreshes=3` caps a P-RFO run at 1 + 3 exact Hessians (≤ 4·6N gradient runs). |
| xtb absent from PATH on this host | AC4 skipped | The audit points `ETA_TSOPT_XTB` at eta's provisioned binary (§8 AC4). |

## 8. Success Metrics

- **AC1:** `uv run pytest tests/unit` passes 100%, and the unit conftest asserts `"ase" not in sys.modules` at session end.
- **AC2 (TJ P3a A):** on cyclohexene built with RDKit (ETKDG `randomSeed=61453`, then MMFF), call
  `step_cartesian` with dq = +0.3 Å on one ring C–C **single** bond (registered as active primitive 0).
  The mask is that bond plus every angle, linear bend and dihedral; the other distance primitives are
  free. Pass: the bond changes by 0.300 ± 0.001 Å; each of the six ring angles changes by < 0.5°;
  `converged=True` within 25 iterations (‖Δx‖₂ < 1e-6 Å), and the cap is never hit.
- **AC3 (TJ Q2 + P3b A):** Cartesian P-RFO (`project_rigid=False`, `fmax=FMAX_SURFACE`) on
  `MullerBrownCalculator`, from each of the 8 starts saddle ± (0.15, 0, 0) and saddle ± (0, 0.15, 0)
  for both saddles of §5.2.1. Every run converges to its own saddle (within 1e-3) with
  `n_grad_calls < 15`, and passes `IRCVerifier(mode="eigenvalues", rigid_modes="none")` with
  distinct endpoints at two different MB minima.
- **AC5 (TJ Q2):** geodesic P-RFO on `LEPSCalculator` (defaults) from the fixed non-collinear start
  A = (−0.80, 0, 0), B = (0, 0, 0), C = 1.10·(−cos 150°, sin 150°, 0) Å converges
  (`fmax=FMAX_PHYSICAL`, ≤ 100 steps) to r_AB, r_BC within 5e-3 Å of 0.915613 and an angle > 178°.
  Min σ(weighted B) ≥ 1e-3 at every step. It passes `IRCVerifier(mode="frequencies")` with H masses:
  exactly one frequency < −50 cm⁻¹, and endpoints H₂ + H on opposite sides.
- **AC4:** the xTB smoke passes once with `ETA_TSOPT_XTB=~/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb` (eta's provisioned 6.8.0 binary)
  (the audit reports the path and the result). UMA is reported as "verified" or "skipped: <reason>".
  Both skip cleanly in a bare environment.
- **Gate:** `tools/licence_gate.py` exits 0 on `base` and `dev` (release gate).
- `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy` exit 0.

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.1.0.1 | slices/01-core-contract | Stand up the eta_tsopt package and its eta-compatible core contract (Molecule, InternalPrimitive, EvalResult, TSResult, units, elements, errors) with a committed eta-contract fixture pinned to Eta-RxnCat 3b6d17b. |
| OPR.0.1.0.2 | slices/02-licence-gate | Port eta's exact licence gate (exact SPDX, classifier and name evaluation, no substring matching, version-pinned exemptions) to tools/licence_gate.py under [tool.eta-tsopt.licence-gate], and run it as TS's release gate on the base and dev profiles. |
| OPR.0.1.0.3 | slices/03-calculator-protocol | Define the eta-shaped calculator protocol, the optimizer-owned Objective that converts units and counts calls, and the Müller-Brown and pinned LEPS H3 analytical calculators with exact gradients and Hessians. |
| OPR.0.1.0.4 | slices/04-external-calculators | Port eta's GFN2-xTB subprocess engine and fairchem UMA bridge to TS's calculator protocol with FD Hessians from forces, fake-binary and fake-fairchem unit tests, and smoke tests that skip cleanly when the binary or model is absent. |
| OPR.0.1.0.5 | slices/05-coordinates | Provide one coordinate-system interface with Cartesian and Morse-weighted geodesic-internal implementations (connected-graph primitives, linear bends, completeness invariant, analytic B, curvature term, bounded back-transform) that passes AC2 on cyclohexene. |
| OPR.0.1.0.6 | slices/06-minimizer | Provide GeodesicMinimizer, an RFO minimiser on a Cartesian BFGS Hessian that runs on any CoordinateSystem, holds frozen primitives exactly, never raises on optimisation failure, and supplies the reduced-basis step machinery the P-RFO reuses. |
| OPR.0.1.0.7 | slices/07-saddle-search | Provide GeodesicPRFOOptimizer (mode-following P-RFO with trust radius, Bofill and bounded exact-Hessian refreshes) and IRCVerifier (imaginary-mode check, two-sided relaxation, distinctness), passing TJ's AC3 on Muller-Brown and AC5 on LEPS H3. |
| OPR.0.1.0.8 | slices/08-geodesic-limits | Make GeodesicInternals build on alkynes and cumulenes (allene, 2-butyne) and on fragments at any separation (two H2 at 6, 8 and 10 A) with linear-chain dihedrals, out-of-plane dihedrals, a joining-weight floor and a rigid-mode-projected rank check, each limit proven gone by tests. |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
