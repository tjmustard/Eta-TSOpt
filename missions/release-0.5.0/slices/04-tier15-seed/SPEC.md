---
id: OPR.0.5.0.4
slice: 04-tier15-seed
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add seed.py with seed_tier15 and Tier15Seed: bonds required and angles/dihedrals optional from exact-level priors by default, A6a or clipped A6b targets, near-linear angles excluded for the prober, enforce on the IDPP midpoint, a coarse frozen relaxation on the caller's objective, collision floors and never-raise stop reasons, proven by AC3 on an IDPP surrogate with a synthetic test table and by a GFN2 acceptance_xtb test."
depends_on: [OPR.0.5.0.2, OPR.0.5.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/__init__.py, src/eta_tsopt/library/seed.py, tests/unit/tier15_surrogate.py, tests/unit/test_tier15_seed.py, tests/data/motif_priors_test.json, tests/acceptance/test_ac3_tier15_xtb.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0008, ADR-0022, ADR-0031, ADR-0037, ADR-0038, ADR-0042]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Tier 1.5 seeding, A6a and A6b (AC3, surrogate and GFN2)

## Intent

Add `src/eta_tsopt/library/seed.py`: `seed_tier15` and `Tier15Seed`. The seed:
- looks up the diff's bonds (required) and coupled angles and dihedrals (optional);
- sets A6a or A6b targets;
- drops near-linear angles the prober would refuse;
- enforces the targets on the IDPP ξ = 0.5 image;
- relaxes on the caller's objective with them frozen;
- checks collision floors, and hands back a seed `Subspace2NProber` accepts.

AC3 is proven on an IDPP surrogate with a synthetic test table, plus a GFN2 `acceptance_xtb`
test for the release gate.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Prototyped on all three reactions** (`~/.hacf/ts-hacf/drafts/release-0.5.0/proto/`, P2–P4).
  - Enforce reached ≤ 7.9e-9.
  - Non-bonded min was 1.814 Å and the bonded ratio min 0.927.
  - The prober accepted every seed.
  - Keeping a 178° angle reproduced the prober's `ValueError`. That is why item 5 exists.
- **The cost** is in the untouched coordinate code. At `FMAX_PHYSICAL`: SN2 0.1 s, DA 5.9 s, Pd
  24.5 s per seed.
- **What holds it below 10.**
  - Q5 is OPEN (the GFN2 half), and so are Q3 (A6b) and Q4 (the `require_approved` default),
    each written on its Rec:
    - **Q5-B** drops item 9;
    - **Q5-C** moves AC3 to item 9 only;
    - **Q3-C** removes A6b and its test;
    - **Q4-B** flips the default.
  - The GFN2 behaviour on the Pd case has not been measured. It is a real surface, which is why
    it is a gate.

## Mini-requirements

1. **The signature** (exactly):
   ```python
   def seed_tier15(
       objective: Objective, x_r: ArrayLike, x_p: ArrayLike, table: MotifTable, *,
       hammond_shift: bool = False, delta_e_rxn_eh: float | None = None,
       max_fallback_level: int = 1, require_approved: bool = False,
       fmax: float = FMAX_PHYSICAL, max_steps: int = 200,
       idpp: IDPPInterpolator | None = None,
   ) -> Tier15Seed
   ```
   - **`ValueError`** (argument errors only) on: shapes that do not match the template's atoms;
     `max_fallback_level` ∉ {1, 2, 3}; `fmax` not finite and > 0; `max_steps < 1`; a
     `delta_e_rxn_eh` given while `hammond_shift=False`.
   - **The docstring** says `max_fallback_level=1` (exact only) is the default because every
     lower-level hit in the shipped table crosses a mechanism (mission F3). TJ's order is
     unchanged in `MotifTable.lookup`.
2. **The diff and lookup.**
   - `d = diff_reactant_product(objective.template.symbols, x_r, x_p)`. A `ValueError` from it
     propagates: bad input is an argument error.
   - Each of `d.bonds`, `d.angles` and `d.dihedrals` is looked up with `table.lookup(key,
     max_level=max_fallback_level, require_approved=require_approved)`.
   - **A bond miss** returns at once `stop_reason="no_prior"`, `converged=False`,
     `missing_keys` = every missed bond key (sorted), `x` = `x_r`, and no evaluation.
   - **A missed angle or dihedral** goes in `unseeded` as `(atoms, key)`.
3. **ΔE (A6b only).**
   - `delta_e_rxn_eh` if given (`delta_e_source="caller"`).
   - Else `objective.at(x_p).energy − objective.at(x_r).energy` (`"single_point"`). Use the
     attribute names in `opt/objective.py`.
   - A non-finite ΔE gives `invalid_delta_e`.
   - A `CalculatorError` gives `calculator_error`.
4. **Targets.**
   - **A6a:** `median_val`.
   - **A6b:** t = `median_val + hammond_slope · ΔE`, then clipped by `min_bound` and `max_bound`
     where not `None`. Each clipped key goes in `clipped`.
   - `mode` is `"A6b"` iff `hammond_shift`.
5. **The near-linear exclusion (F2).**
   - An angle with target t is kept only if `DELTA_ANGULAR_RAD < t ≤ radians(LINEAR_ANGLE_DEG) −
     DELTA_ANGULAR_RAD`. `DELTA_ANGULAR_RAD` is imported from `eta_tsopt.probe.subspace_2n` and
     `LINEAR_ANGLE_DEG` from `eta_tsopt.coords.constants`.
   - Otherwise it goes in `excluded` as `(atoms, key, "near_linear")`.
   - `probe/` is not edited.
6. **The geometry.**
   - **The midpoint.** `path = (idpp or IDPPInterpolator(n_images=1)).interpolate(x_r, x_p)`;
     x_mid = `path.path[1]`. Record `path.converged[0]` and `path.perturbed_images`.
   - **Order.** `active` = the seeded bonds (forming then breaking, as in `d.bonds`), then the
     kept angles, then the seeded dihedrals; k = len(active).
   - **Enforce.** `coords = GeodesicInternals(symbols, active)`; `coords.build(x_mid)`;
     `x_t = coords.enforce(x_mid, range(k), q_target)`. A `CoordinateError` gives
     `enforce_failed`.
   - **Relax.** `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_steps,
     frozen_primitive_indices=range(k)).minimize(objective, x_t)`.
     - Not converged gives `relax_not_converged`, with x kept.
     - A `CalculatorError` gives `calculator_error`; a `CoordinateError` gives
       `coordinate_error`.
7. **The checks at the result** (stated rules: `MIN_NONBONDED_ANG = 1.2`,
   `BONDED_FLOOR_RATIO = 0.6`, `ACTIVE_TOL = 1e-6`).
   - Rebuild and measure `active_max_dev = max |q_active − q_target|`. Above `ACTIVE_TOL` gives
     `active_drift`.
   - **Collisions.** Pairs bonded in neither `d.reactant_bonds` nor `d.product_bonds` must be ≥
     1.2 Å. Pairs bonded in either must be ≥ 0.6 × (r_i + r_j) from `COVALENT_RADII_ANG`.
     Otherwise `collision`.
   - **`ready_for_probe`:** every active kind is in (`bond`, `angle`, `dihedral`), and every
     active angle at `x` lies in `(DELTA_ANGULAR_RAD, radians(LINEAR_ANGLE_DEG) −
     DELTA_ANGULAR_RAD]`.
   - All passing gives `stop_reason="seeded"`, `converged=True`.
8. **`TIER15_STOP_REASONS`** = (`seeded`, `no_prior`, `invalid_delta_e`, `enforce_failed`,
   `relax_not_converged`, `active_drift`, `collision`, `calculator_error`, `coordinate_error`).
   - Every stop returns a `Tier15Seed`, never raises (ADR-0008).
   - **`Tier15Seed`** (frozen dataclass):
     - `converged`, `stop_reason`, `mode`;
     - `x` (read-only), `active`, `keys`, `q_target` (read-only), `levels`, `theories`,
       `approved`, `clipped`;
     - `unseeded`, `excluded`, `missing_keys`;
     - `delta_e_rxn_eh`, `delta_e_source`;
     - `ready_for_probe`;
     - `diagnostics`: `idpp_converged`, `perturbed_images`, `enforce_max_dev`, `active_max_dev`,
       `nonbonded_min`, `bonded_ratio_min`, `relax_converged`, `relax_n_grad_calls` and
       `n_grad_calls`, as scalars and lists only.
   - **The docstring** names the prober handoff: `Subspace2NProber().probe(objective, seed.x,
     seed.active)`. Its default `pre_relax=True` tightens this coarse relaxation to
     `FMAX_PROBE`. Keep it unless `fmax=FMAX_PROBE` was passed.
9. **The GFN2 acceptance test** (`tests/acceptance/test_ac3_tier15_xtb.py`, marker
   `acceptance_xtb`).
   - **The xtb gate** is v0.3.0's: with `ETA_TSOPT_REQUIRE_XTB=1`, a missing xtb is
     `pytest.fail`; otherwise it skips. xtb is found through `ETA_TSOPT_XTB`.
     `XTBCliCalculator()` is GFN2, and the template charge comes from each fixture's `meta.json`
     (SN2 −1).
   - **`test_ac3_tier15_gfn2`:** for each of SN2, DA and Pd, and each of A6a and A6b:
     - **Which table.** `seed_tier15` on the **shipped** table (`MotifTable.load` of
       `eta_tsopt/library/data/motif_priors.json`). If it returns `no_prior`, print
       `AC3gfn2 rxn=<r> table=shipped stop=no_prior keys=<…>` and seed on the test table instead.
       If the shipped file does not exist yet (before slice 05), use the test table and print
       `table=test`.
     - **Assert** `stop_reason == "seeded"`, `ready_for_probe`, and the floors of item 7.
     - **The probe.** Run `Subspace2NProber(mode="relaxed").probe` on SN2 only; it must not raise.
       DA and Pd use `RaisingCalculator` (item 10) to prove readiness.
     - **Print** `AC3gfn2 rxn=<r> table=<shipped|test> mode=<m> stop=seeded active_dev=<d>
       nonbonded_min=<a> bonded_ratio_min=<b> xtb=<version>`.
   - **Who runs it.** The builder and the auditor each run it once, through the host queue, with
     the command in mission §5.12 step 3. Record the lines as proof. A `SKIPPED` run is **not** a
     pass.
10. **Test support.**
    - **`tests/unit/tier15_surrogate.py`** (not collected as tests):
      - **`IDPPSurrogateCalculator(x_r, x_p)`:** `evaluate(state, *, forces=True, hessian=False)`.
        - **Energy:** S(x) = Σ_{i<j} d⁻⁴(r_ij − d)², with target r_ij = ½ d_ij(x_r) + ½
          d_ij(`kabsch_align(x_p, x_r)`), in "Eh" with Å.
        - **Forces:** −∇S converted to Eh/Bohr (`BOHR_ANGSTROM`).
        - **`hessian=True`** raises `CalculatorError`.
        - **The docstring** says it proves mechanics, not chemistry, and is built to avoid
          collisions.
      - **`RaisingCalculator`:** raises `CalculatorError` on every call.
    - **`tests/data/motif_priors_test.json`.** It is synthetic: every record is `{"note": "test
      only, never shipped", "scheme": "synthetic"}`, loaded with `allow_synthetic=True`. These
      numbers are test inputs, not priors. Unless stated, each entry has `iqr_val` 0.0,
      `sample_count` 1, `hammond_slope` 0.0 and bounds `None`.

      | Key | `median_val` | Also |
      |---|---|---|
      | `C_sp3_cn4--forming:acyclic--Cl_none_cn0` | 2.35 | slope 0.5 |
      | `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` | 2.35 | slope 0.5, `max_bound` 2.40 (binds under A6b) |
      | `C_sp2_cn3--forming:ring6--C_sp2_cn3` | 2.27 | slope 0.4 |
      | `Cl_term_cn1--forming:ring3--Pd_sd_cn2` | 2.52 | |
      | `C_sp2_cn3--forming:ring3--Pd_sd_cn2` | 2.20 | |
      | `C_sp2_cn3--breaking:ring3--Cl_term_cn1` | 2.09 | |
      | `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1` (angle) | radians(178.0) | F2: must be excluded |
      | `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3` (dihedral) | 0.0 | |

      **The prototype for the dihedral row** (P4): the IDPP midpoint has 56.7° and 36.1°. Seeding
      at 0.0 converged in 39 gradients (12.6 s), with deviation 5e-15 and non-bonded ≥ 1.794 Å.
11. **Unit tests** (`tests/unit/test_tier15_seed.py`, `pytestmark =
    pytest.mark.usefixtures("no_network")`). Each reaction's template is a `Molecule` from its
    fixture's R geometry and `meta.json` charge.
    - **`test_ac3_a6a_seeds_surrogate`:** for SN2, DA and Pd, with the surrogate and the test
      table at `max_fallback_level=1`:
      - **Assert** `stop_reason == "seeded"`, `active_max_dev ≤ 1e-6`, `nonbonded_min ≥ 1.2`,
        `bonded_ratio_min ≥ 0.6` and `ready_for_probe`.
      - **SN2:**
        - `excluded == ((<the angle atoms>, "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1", "near_linear"),)`;
        - `Subspace2NProber(mode="relaxed").probe(objective, seed.x, seed.active)` returns
          without raising.
      - **DA:** the dihedral prior at 0.0 is seeded and is in `active`.
      - **DA and Pd:** `Subspace2NProber(mode="relaxed").probe(Objective(RaisingCalculator(),
        template), seed.x, seed.active)` returns `stop_reason == "calculator_error"` without
        `ValueError`. The prober checks angles before its first evaluation.
      - **Print** `AC3 rxn=<r> mode=A6a stop=seeded active_dev=<d:.1e> nonbonded_min=<a:.3f>
        bonded_ratio_min=<b:.3f> excluded=<keys> probe=<ok|calculator_error>`.
    - **`test_ac3_a6b_seeds_surrogate`:** the same three with `hammond_shift=True,
      delta_e_rxn_eh=0.2`, and the same assertions.
      - **F14:**
        - for SN2, the forming target is 2.45 (2.35 + 0.5 × 0.2), and the breaking target
          (2.45 before the clip) is clipped to 2.40, with its key in `clipped`;
        - for DA, both bond targets are 2.35 (2.27 + 0.4 × 0.2);
        - `max|q_target(A6b) − q_target(A6a)| ≥ 1e-3` over the three;
        - `delta_e_source == "caller"`.
      - Print the six AC3 lines and `AC3 a6b_shift_max=<s:.3f> clipped=<key>`.
    - **`test_no_prior_exact_only` (F3):**
      - a test table holding only the SN2 breaking key under ring tag `acyclic`, used on the Pd
        fixture → `no_prior` with the three Pd bond keys in `missing_keys` and zero calculator
        calls;
      - a table whose Pd breaking entry is keyed `C_sp2_cn3--breaking:acyclic--Cl_term_cn1` →
        `no_prior` at level 1, and seeds at `max_fallback_level=2` with `levels` showing 2.
    - **`test_unseeded_angle`:** the SN2 seed on a table with no angle entry gives `seeded`, with
      the angle in `unseeded` (F1).
    - **`test_delta_e_paths`:**
      - `delta_e_rxn_eh=float("nan")` → `invalid_delta_e`;
      - no ΔE given → `single_point`, with exactly 2 extra gradient calls counted on the objective;
      - `RaisingCalculator` → `calculator_error`, with no raise.
    - **`test_bad_arguments`:** each `ValueError` of item 1.
    - **Budget.** Report the module's wall time. Mission §5.9 allows ≤ 120 s for all v0.5.0 tests;
      the prototype (P3, P4) implies about 80 s for this module.
12. **Exports.** `seed_tier15`, `Tier15Seed`, `TIER15_STOP_REASONS`, `MIN_NONBONDED_ANG`,
    `BONDED_FLOOR_RATIO` and `ACTIVE_TOL`.

## 3. Implementation Plan (Task List)

- [ ] `seed.py`.
- [ ] `tests/unit/tier15_surrogate.py` and `tests/data/motif_priors_test.json`.
- [ ] Write `tests/unit/test_tier15_seed.py`.
- [ ] Write `tests/acceptance/test_ac3_tier15_xtb.py`.
- [ ] Run the targeted tests, then the oracle.
- [ ] Run the GFN2 job once through the host queue (mission §5.12 step 3) and record the lines.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search
  `~` or `~/Documents` in any way that could reach them.
- **Existing modules.**
  - **DO NOT** edit `probe/` (the v0.3.0 guard included), `coords/`, `opt/`, `calculators/` or
    `types.py`.
  - **DO NOT** call a private method of another module.
- **The prober.** **DO NOT** hand it an angle outside the F2 window. **DO NOT** add a
  `linear_bend` to `active`.
- **Values.**
  - **DO NOT** invent or default a prior: a missing bond prior is `no_prior`.
  - **DO NOT** put a test-table number in `src/`.
- **Pins and the GFN2 run.**
  - **DO NOT** change a floor (1.2 Å, 0.6, 1e-6), a test target or a tolerance to make a test
    pass. Stop and report.
  - **DO NOT** run xtb in `tests/unit`.
  - **DO NOT** report the GFN2 test passed from a skipped run.
- **Files.** **DO NOT** write outside `tmp_path`, or to `tests/fixtures/`.

## Proof contract

- [ ] `test_ac3_a6a_seeds_surrogate` and `test_ac3_a6b_seeds_surrogate` pass. Their qa proof
  records the `PASSED` lines and the AC3 lines.
- [ ] The F3, F1, ΔE and argument tests pass.
- [ ] `tests/acceptance/test_ac3_tier15_xtb.py::test_ac3_tier15_gfn2` PASSED through the host
  queue: `1 passed`, no `skipped`, `exit: 0`, and the six `AC3gfn2` lines. Each is recorded by
  both the builder and the auditor.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.2 Q3, Q4, Q5; §2.3 F1, F2, F3, F8, F14, F16, Part B;
  - §5.5 (the contract), §5.8 (the test table and surrogate), §5.9 (time), §5.11, §5.12 (gate
    step 3 and the AC3 ids and lines).
- **Handoff.** `docs/handoff/v0.5.0.md` §3, §5 AC3.
- **Code.**
  - `src/eta_tsopt/probe/subspace_2n.py`: `DELTA_ANGULAR_RAD`, `Subspace2NProber.probe`, the
    angle checks at `:944-960` and their order at `:560-570`;
  - `src/eta_tsopt/coords/geodesic.py`: `GeodesicInternals`, `enforce`;
  - `src/eta_tsopt/opt/minimize.py`: `GeodesicMinimizer`, `FMAX_PHYSICAL`;
  - `src/eta_tsopt/opt/neb_idpp.py`: `IDPPInterpolator`, `kabsch_align`;
  - `src/eta_tsopt/opt/objective.py`;
  - `tests/acceptance/test_ac1_sn2_xtb.py`: the v0.3.0 xtb gate pattern.
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.5.0/proto/p2_seed_surrogate.py`,
  `p3_seed_cost.py`, `EVIDENCE.md`. These are references, not code to copy.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.2 (02-motif-diff): the diff, the keys, the three fixtures.
- OPR.0.5.0.3 (03-motif-miner): ordering only. Both edit `library/__init__.py`; there is no code dependency.
- OPR.0.5.0.1 (through 02): `MotifTable.lookup`.
