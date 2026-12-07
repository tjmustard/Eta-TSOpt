---
id: OPR.0.6.0.2
slice: 02-universal-router
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add router/universal.py with UniversalTSRouter A5: up-front input validation, Tier 1 eligibility, the stage cascade 1, 2:projected, 1.5, 2:direct, 3 (Tier 3 from the caller geometry), containment of TSOptError and ValueError after the first call, success as converged plus IRC-verified plus R/P reaction match, exact counts via a counting proxy, an optional gradient budget and an eta-compatible TSResult, proven by AC1-router, AC2, the four input shapes and the known-limit tests."
depends_on: [OPR.0.6.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: router
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/router/__init__.py, src/eta_tsopt/router/universal.py, tests/unit/test_router.py, tests/integration/test_universal_router.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration/test_universal_router.py], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: UniversalTSRouter A5 (cascade, eligibility, containment, AC2)

## Intent

Add `src/eta_tsopt/router/__init__.py` and `router/universal.py` with `UniversalTSRouter`: the A5
stage cascade with the Tier 1 eligibility rule, up-front input validation, containment of every
`TSOptError`/`ValueError` after the first calculator call, success = converged ∧ IRC-verified ∧
R/P reaction match, exact call counts through a counting proxy, an optional gradient budget, and
an eta-compatible `TSResult`. Prove AC1's router half, AC2, the four input shapes and the known
limits on test surfaces.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Every component signature was read at `1ce1bfd`:**
  - `Subspace2NProber.run` → `ProbeRun(probe, outcome, detail, scan, ts, jump_coords)`, which bans `initial_mode` and `coords` in `prfo_kwargs`;
  - `seed_tier15` → `Tier15Seed`;
  - `IRCVerifier(minimizer_factory, *, mode=...)`, whose `IRCReport.forward.x` and `backward.x` carry the ends the reaction match needs;
  - `GeodesicPRFOOptimizer(coords, ...)` and `GeodesicLanczosRFO(coords, ...)` `.optimize(objective, x0) -> TSResult`;
  - `diff_reactant_product`, which is pure, so a bad diff raises before any call.
- **What holds it below 10:** the AC2 surrogate's hindered variant must trip the gate by construction (slice 01's surrogate flag). Its norm is first measured here.
- **No question is open.** The learned loop (TJ's Q3-D) is slice 03's; this slice records `learned: "off"`.

## Mini-requirements

1. **The signature** is exactly mission §5.6, **without** `learned_staging_path` (slice 03 adds it):

   ```python
   UniversalTSRouter(*, cores=None, priors=None, theory=None,
                     tier1_gate=TIER1_GATE_EH_PER_ANG, irc=True, irc_mode="frequencies",
                     max_grad_calls=None, prober_kwargs=None, prfo_kwargs=None,
                     lanczos_kwargs=None)
   .route(molecule, calculator, *, reactant=None, product=None,
          active_primitives=None, delta_e_rxn_eh=None) -> TSResult
   ```

   - `cores=None` means `CoreTable.load_shipped()`, and `priors=None` means the shipped `MotifTable` (`MotifTable.load(<library/data/motif_priors.json via importlib.resources>)`, the shipped load, `allow_synthetic=False`).
   - **The constructor raises `ValueError`** on `tier1_gate ≤ 0` or non-finite, an `irc_mode` not in `("frequencies", "eigenvalues")`, `max_grad_calls` not `None` and not an int ≥ 1, `prfo_kwargs` holding `initial_mode` or `coords`, or `prober_kwargs` holding `executor` other than `"serial"` or `mode` other than `"relaxed"`.
2. **Up-front validation in `route()`** (F3). All of these raise `ValueError` **before** any calculator call:
   - `reactant` and `product`: both given or both `None`; each `(N, 3)` or `(3N,)` with N = `molecule.n_atoms`; all finite;
   - `product` and `active_primitives` not both given;
   - `active_primitives`: indices in range, no duplicate primitive, and every active angle at `molecule` inside the prober's window `(DELTA_ANGULAR_RAD, radians(LINEAR_ANGLE_DEG) − DELTA_ANGULAR_RAD]` (`DELTA_ANGULAR_RAD` from `probe.subspace_2n`, `LINEAR_ANGLE_DEG` from `coords.constants`);
   - with R+P, `diff_reactant_product(symbols, R, P)` is computed here, and its `ValueError` (no bond change, etc.) propagates;
   - `delta_e_rxn_eh` given without R+P, or non-finite.

   A test wraps the calculator in a counter and asserts 0 calls for each case.
3. **The counting proxy** (F15). `route()` wraps `calculator` in a private proxy whose `evaluate(state, *, forces=True, hessian=False)` forwards and counts: a Hessian call when `hessian=True`, else a gradient call. Every `Objective` is built on the proxy with `molecule` as its template. Per-stage counts are proxy deltas, IRC included. `TSResult.n_grad_calls` and `n_hess_calls` are the proxy totals.
4. **Tier 1 eligibility** (F1, F14). For every template in `cores`, run `match_core(symbols, x_match, t)`, where `x_match` is `reactant` if given, else `molecule`. Candidates are sorted by `(fit_rmsd, template_id)`. The first candidate is eligible iff:
   - `matched`;
   - not `truncated`;
   - `fit_rmsd ≤ CORE_FIT_RMSD_MAX_ANG`;
   - its active pairs, mapped to target indices as sorted pairs, **equal**: the diff's `forming ∪ breaking` (with R+P), or the set of the caller's **bond** actives (with `active_primitives`). With `molecule` only, this check does not apply.

   If the first candidate fails, the next is tried. Only the first eligible one runs. `diagnostics["tier1"]` lists each candidate as `{"template_id", "n_matches", "fit_rmsd", "eligible", "reason"}`, with reason ∈ `no_match`, `truncated`, `fit_rmsd`, `active_mismatch` or `null`.
5. **The stages** (mission §5.6 table, exactly). In order, each at most once, a stage with missing inputs skipped:
   - **`1`:** `project_conserved_core(objective, x_match, template, tier1_gate=...)`. Then on `gate_passed`: `GeodesicPRFOOptimizer(GeodesicInternals(symbols, projection.active), **prfo_kwargs).optimize(objective, projection.x)`.
   - **`2:projected`:** when stage 1 reached `projected` and did not succeed (gate fail, P-RFO, IRC or match failure): `Subspace2NProber(mode="relaxed", **prober_kwargs).run(objective, projection.x, projection.active, product_active_values=<their values at P, if P>, prfo_kwargs=prfo_kwargs)`.
   - **`1.5`:** with R+P: `seed_tier15(objective, R, P, priors, hammond_shift=delta_e_rxn_eh is not None, delta_e_rxn_eh=delta_e_rxn_eh)`. If `stop_reason == "seeded"` and `ready_for_probe`: `run(objective, seed.x, seed.active, product_active_values=<seed.active at P>, prfo_kwargs=...)`. Otherwise it fails with `seed:<stop_reason>` (or `seed:not_ready_for_probe`).
   - **`2:direct`:** when `2:projected` has not run, and either `active_primitives` were given (`run(objective, molecule x, active_primitives)`), or R+P were given and stage `1.5` failed before its probe (`run(objective, molecule x, [b.primitive for b in diff.bonds], product_active_values=<at P>)`).
   - **`3`:** `GeodesicLanczosRFO(GeodesicInternals(symbols), **lanczos_kwargs).optimize(objective, molecule x)`. It always runs last, from the **caller's** `molecule` geometry (F1).

   Values at P come from `GeodesicInternals(symbols, prims).values(P_flat)[:k]`.
6. **Success** (F5). A stage's `TSResult` must be `converged`. If `irc` is set, `IRCVerifier(lambda: GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL), mode=irc_mode).verify(objective, ts_x)` must give `irc_verified`. With R+P, `irc_reaction_match` must be `True`:
   - over the diff's forming set F and breaking set B (F ∪ B is never empty: `diff_reactant_product` refuses a pair with no bond change), using `covalent_graph` of `IRCReport.forward.x` and `backward.x`, the match holds when all three hold, with the ends either way round:
     1. one end is the **P-end**: every bond of F is present and no bond of B is present;
     2. the other end is the **R-end**: every bond of B is present and no bond of F is present;
     3. the bonds outside F ∪ B are the same set at both ends.

     An empty F (a pure bond breaking) or an empty B (a pure bond formation) needs no special case. Rule 3 compares the two IRC ends with each other, never with the caller's R or P, so a pre-complex or other spectator bonding that differs from the caller's R is ignored, while a bond that changes along the IRC outside the diff (a larger exchange) is a mismatch. An end holding only part of F (a stepwise intermediate) is a mismatch: success needs the elementary step that turns the caller's R into P (replan R2);
   - the rule is one pure function over edge sets, `_ends_match(forming, breaking, first, second) -> bool`, which `_reaction_match` calls with the two IRC ends' covalent graphs;
   - without R+P it is `"unchecked"`;
   - with `irc=False` the IRC is skipped, `irc_verified` is `False` and the match is `"unchecked"`, and success needs convergence only.

   A `ProbeRun` with no `ts` fails with `probe:<outcome>`.
7. **Containment** (F3, L2). Each stage body is wrapped. A `TSOptError` or `ValueError` raised after the call count left 0 is caught and recorded as `exception:<ClassName>: <message>`, and the cascade escalates. Any other exception propagates (a bug). The IRC call is inside the same wrapper.
8. **Escalations.** Each failure appends `{"from": stage, "to": <next stage that will run> | None, "reason": <reason>, "detail": {...}}`. The reasons are exactly: `tier1_gate` (detail `gate_norm`, `tier1_gate`), `projection:<stop_reason>`, `not_converged`, `irc_not_verified`, `irc_reaction_mismatch`, `probe:<outcome>`, `seed:<stop>`, `exception:<Class>: <msg>`, `budget`.
9. **Budget** (F15). Before each stage, if `max_grad_calls` is set and the proxy's gradient count is at least it, no further stage runs. `budget` is recorded, and `diagnostics["budget"] = {"max_grad_calls", "spent"}`.
10. **The result.**
    - **Which `TSResult`:** the succeeding stage's; else the last stage's that returned one; else `TSResult(converged=False, method_used=<last stage's>, tier_used=<last>, ts_molecule=molecule, energy_ha=float("nan"), ...)`.
    - **The fields:**
      - `tier_used` ∈ {`"1"`, `"1.5"`, `"2"`, `"3"`};
      - `method_used` ∈ {`core_projection_prfo`, `tier15_subspace_2n`, `subspace_2n`, `lanczos_rfo`};
      - `irc_verified` from the IRC check;
      - `imaginary_freq_cm1` from the IRC report when it ran, else the inner result's;
      - `wall_time_sec` from the router's own clock.
    - **`diagnostics`**, JSON-plain (no numpy types, no arrays):
      - `stages`, `escalations`, `per_stage` (`{stage: {"n_grad_calls", "n_hess_calls"}}`), `tier1`;
      - `projection`: `template_id`, `fit_rmsd`, `core_rmsd`, `relax_converged`, `gate_norm`, `core_cart_grad_norm`, `core_rmsd_after_prfo` (the Kabsch RMSD of the P-RFO end's core atoms vs `core_coords`; `null` if P-RFO did not run);
      - `seed`: `stop_reason`, `keys`;
      - `probe`: `outcome`;
      - `irc`: `irc_verified`, `n_below_cutoff`, `imaginary_freq_cm1`, `irc_reaction_match`;
      - `learned: "off"`;
      - `energy_finite`, `budget`.
11. **Never modifies inputs.** `molecule`, `reactant`, `product` and `active_primitives` are unchanged (a test compares deep copies).
12. **Docstrings** (F16): say that through eta's sketched scalar `options` mapping only Tier 1 and Tier 3 are reachable, and that mapping `TSResult` to eta's `TSValidation` is eta's adapter.
13. **Tests** (`tests/unit/test_router.py`, with slice 01's surrogate and synthetic template; `tests/integration/test_universal_router.py`, the handoff's file, light):
    - **(a) `test_ac1_router_tier1_direct_prfo`:** the un-hindered surrogate with R+P → `tier_used == "1"`, `escalations == []`, converged, `irc_verified` (eigenvalues), `irc_reaction_match is True`. It prints `AC1 router tier=1 escalations=0 gate_norm=<g> grad=<n> hess=<n>`.
    - **(b) `test_ac2_gate_escalates_to_tier2`:** the hindered surrogate. It asserts that the projection's `gate_norm > 0.08` (a precondition, printed), then `escalations[0]["reason"] == "tier1_gate"`, `"2:projected" in stages`, `tier_used == "2"`, converged, verified and matched. It prints `AC2 surrogate gate_norm=<g> escalated=tier1_gate->2:projected tier=2 irc=True match=True`.
    - **(c) Integration** `test_ac2_hindered_escalates`: the same through the public import `from eta_tsopt.router import UniversalTSRouter`.
    - **(d) The input shapes** (integration): `test_route_tier1_template` (surrogate + template); `test_route_tier15_reactant_product` (surrogate R+P, empty cores, a synthetic `MotifTable` seeding its bonds → `"1.5"`); `test_route_tier2_active_primitives` (`active_primitives` only → `"2"`); `test_route_tier3_guess_only` (LEPS H₃ near its saddle, `molecule` only → `"3"`, converged).
    - **(e) F1:** a template whose actives differ from the R/P diff is skipped (`active_mismatch`), stage `1.5` runs, and Tier 3, if reached, starts from `molecule` (assert the Lanczos `x0` via a spy).
    - **(f) F3 and L2:** `Subspace2NProber.run` patched to raise `CoordinateError`, and in another case `ValueError`, after Tier 1 spent calls. Both are recorded `exception:…`, the cascade continues, and `route()` returns. A 4-atom molecule on `LEPSCalculator` escalates through every stage and returns `converged=False` without raising.
    - **(g) F5:** a surrogate R/P pair whose bond change is not the saddle's: IRC-verified, yet `irc_reaction_mismatch` escalates. It is kept unchanged and must still pass.
    - **(g1) `test_f5_ends_match_table`** (R2): `_ends_match` on edge sets, with atoms A–D = 0–3 and a spectator pair X–Y. Each case holds with the ends in both orders:
      - F=∅, B={AB}, ends {AB,XY}/{XY} → True;
      - F={AC}, B={AB,CD}, ends {AB,CD}/{AC,BD} (the larger exchange) → False;
      - the same diff, ends {AB,CD}/{AC} → True;
      - F={AC}, B={AB}, ends {AB,XY}/{AC,XY} (a pre-complex) → True;
      - the same diff, ends {AB}/{AC,XY} (XY forms along the IRC) → False;
      - F={AC,BD}, B=∅, ends {AC}/{AC,BD} (a partial-F end) → False;
      - F=∅, B={AB}, ends {AB}/{AB} → False.
    - **(g2) `test_f5_bond_breaking_only_succeeds`** (R2): a route whose R/P diff has F = ∅. `IRCVerifier.verify` is patched to return a verified report whose ends are the caller's R and P. The route succeeds with `irc_reaction_match is True`.
    - **(g3) `test_f5_precomplex_matches`** (R2): a route whose caller R lacks a spectator bond that both IRC ends hold (patched as in (g2)) succeeds with `irc_reaction_match is True`.
    - **(g4) `test_f5_larger_exchange_mismatches`** (R2): a route whose diff is F={AC}, B={AB,CD}, with IRC ends AB+CD and AC+BD (patched as in (g2)). It escalates with `irc_reaction_mismatch` and `irc_reaction_match is False`.
    - **(h) L1:** collinear LEPS H₃ with `active_primitives=[bond 0-1, bond 1-2]` → stage 2 fails or succeeds as measured. If it fails, Tier 3 converges. The test asserts the final result converged and records the stages.
    - **(i) Counts:** the proxy totals equal an outer counting wrapper's totals, and `sum(per_stage)` equals the totals.
    - **(j) Budget:** `max_grad_calls=1` stops after the first stage with `budget`.
    - **(k) Validation:** every item-2 and item-1 case raises before 0 calls.
    - **(l) JSON:** `json.dumps(result.diagnostics, allow_nan=True)` succeeds, and no value is a numpy type.

## 3. Implementation Plan (Task List)

- [x] Create the `router` package; write the constructor validation.
- [x] Write the counting proxy and the up-front `route()` validation.
- [x] Write eligibility (`match_core` over the table) and the `diagnostics["tier1"]` records.
- [x] Write the stage runners (1, 2:projected, 1.5, 2:direct, 3) with containment.
- [x] Write the IRC success check and the reaction-match rule.
- [x] Write escalation records, the budget, and result assembly.
- [x] Write the unit tests (AC1 router, AC2, F1, F3/L2, F5, counts, budget, validation).
- [x] Write the integration tests (AC2, the four shapes, L1); run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** edit any audited file (`types.py`, `errors.py`, `coords/`, `opt/`, `probe/`, `scan/`, `calculators/`, `library/schema.py`, `matcher.py`, `seed.py`, `miner.py`, `tests/unit/conftest.py`), or slice 01's modules beyond a bug fix the audit is told about.
- **DO NOT** raise from `route()` after the first calculator call, or catch exceptions other than `TSOptError` and `ValueError`.
- **DO NOT** start Tier 3 from a projected or seeded geometry.
- **DO NOT** run a stage twice, or run `2:direct` after `2:projected`.
- **DO NOT** add B1 to the cascade, or default to A6b.
- **DO NOT** write any file (the learned loop is slice 03's).
- **DO NOT** tune 0.08, `CORE_FIT_RMSD_MAX_ANG` or any earlier default to make AC1 or AC2 pass.

## Proof contract

- [ ] `tests/unit/test_router.py::test_ac1_router_tier1_direct_prfo` and `::test_ac2_gate_escalates_to_tier2` PASSED, with their `AC1 router` and `AC2 surrogate` lines, recorded as qa proof.
- [ ] `tests/integration/test_universal_router.py::test_ac2_hindered_escalates`, `::test_route_tier1_template`, `::test_route_tier15_reactant_product`, `::test_route_tier2_active_primitives` and `::test_route_tier3_guess_only` PASSED.
- [ ] The F1, F3/L2, F5, L1, count, budget, validation and JSON tests pass.
- [ ] The oracle exits 0: `uv run pytest tests/unit tests/integration/test_universal_router.py`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §5.6, §5.8, §5.10; findings F1, F3, F5, F14, F15, F16.
- `docs/handoff/v0.6.0.md` §2.2 step 4, §2.4.
- Code: `probe/subspace_2n.py` (`Subspace2NProber.run`, `ProbeRun`, the angle-window constants); `library/seed.py` (`seed_tier15`, `Tier15Seed`); `library/matcher.py` (`diff_reactant_product`, `covalent_graph`); `opt/irc.py` (`IRCVerifier`, `IRCReport`); `opt/prfo.py`; `opt/lanczos.py`; `opt/objective.py`; `types.py` (`TSResult`).
- Slice 01's `cores.py`, `projection.py`, `core_surrogate.py`, `v060_guards.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.1 (01-core-projection): `CoreTable`, `match_core`, `project_conserved_core`, the surrogate and its synthetic template, `guard_home`.
