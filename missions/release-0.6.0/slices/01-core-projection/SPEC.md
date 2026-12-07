---
id: OPR.0.6.0.1
slice: 01-core-projection
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add library/cores.py (CoreTemplate3D with computed/lit/synthetic/approved records, byte-deterministic CoreTable with shipped and synthetic loads) and library/projection.py (match_core on the reactant connectivity graph, per-fragment Kabsch fit, anchor-carry snap with a clash stop, all-core-pairs frozen relaxation, the min-norm lambda Tier 1 gate), with the core surrogate and guard_home, proving AC1 projection on the surrogate with spectators on both fragments."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/cores.py, src/eta_tsopt/library/projection.py, src/eta_tsopt/library/__init__.py, src/eta_tsopt/library/data/conserved_cores.json, tests/unit/core_surrogate.py, tests/unit/v060_guards.py, tests/unit/test_core_schema.py, tests/unit/test_core_projection.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Core templates and conserved-core projection (AC1 unit)

## Intent

Add `src/eta_tsopt/library/cores.py` (`CoreTemplate3D`, its provenance records, `CoreTable`) and
`src/eta_tsopt/library/projection.py` (`match_core`, `project_conserved_core`, `CoreProjection`,
the Tier 1 gate). Add the test surface `tests/unit/core_surrogate.py` and the guard fixture
`tests/unit/v060_guards.py`. Prove AC1's projection half on the surrogate, with a spectator on
each fragment.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Prototyped** (`$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/`, P1, PROTOTYPE):
  - **DA reactant:** the `~` SMARTS matched 4 times, the intended map among them. The per-fragment fit plus the translation anchor-carry kept every spectator bond. The build with 15 frozen pairs succeeded (min singular value 0.176).
  - **The draft's whole-target snap** tore C3–H11. That is why item 4 exists.
- **The redundant frozen set** is tolerated by `frozen_projector` (an SVD null space) and by `enforce` (a pseudo-inverse); the red team checked both in the code.
- **What holds it below 10:**
  - the gate quantity (item 6) is a stated definition, measured here on the surrogate for the first time;
  - the surrogate (item 9) is new test code whose parameters the builder picks to meet the properties listed.
- **No question is open.** TJ answered Q1 A and Q2 A. This slice ships no value.

## Mini-requirements

1. **Constants** (module level, each with a one-line comment saying it is a stated rule, not a cited value):
   - in `cores.py`: `IMAG_FREQ_TOL = 0.25` and `CORES_SCHEMA = "eta_tsopt.conserved_cores/1"`;
   - in `projection.py`: `TIER1_GATE_EH_PER_ANG = 0.08` (the handoff's number), `CORE_FIT_RMSD_MAX_ANG = 0.5`, `CORE_MAX_MATCHES = 10000` and `CLASH_MIN_ANG = 0.5`.
2. **`CoreTemplate3D`** (pydantic, frozen, `extra="forbid"`). Field names are the handoff's, plus `provenance: list[str]`. It refuses, each with a `ValueError` naming the rule:
   - a `template_id` not matching `^[a-z0-9_]+_v[0-9]+$`;
   - an empty `reaction_class`;
   - a `core_smarts` that RDKit cannot parse;
   - a SMARTS bond that is not `~` (each `GetBonds()` query's `GetSmarts()` must be `~`);
   - a SMARTS atom with no map number, map numbers that are not exactly `1..n`, or a SMARTS atom that names no single element;
   - `core_symbols` that differ from the SMARTS atoms' elements in map order;
   - `core_coords` that are not `n × 3` finite values;
   - an active primitive that is not a `bond`, an index outside `0..n−1`, a duplicate pair, or no actives at all;
   - an `expected_imag_freq_range` that is not `None` and not `lo < hi < 0`;
   - `approved=True` without an `approved` record.
3. **The records** (`parse_core_record(s: str) -> dict`, `cores.py`'s own parser): each string is one JSON object, and the schemes and their required keys are exactly as mission §5.3 lists them:
   - **`computed`:**
     - `scheme`, `template_id`, `command`, `env`;
     - `calculator`, `method`, `xtb_version`, `eta_tsopt_version`;
     - `inputs`, `priors_sha256`, `artifact_dir`, `ts_sha256`, `result_sha256`;
     - `atom_map`, `frame` (must be `"centroid"`);
     - `tier_used`, `irc_verified`, `irc_reaction_match`, `n_imaginary`, `imag_freq_cm1`;
     - `charge`, `multiplicity`, `date`.
   - **`lit`:** `url`, `locator`, `licence` ∈ {`CC-BY-4.0`, `CC0-1.0`, `MIT`}, `artifact_sha256`, `atom_map`, `frame`.
   - **`synthetic`** and **`approved`.**
   - **Refused:** an unknown scheme, a missing key, a `command` or `artifact_dir` element that is absolute or a home path (R5-P: starts with `/`, `~` or a drive letter, or contains `/home/`, `/Users/`, `/root/`, `~/` or `$HOME`), an `atom_map` of the wrong length, and `irc_verified` or `irc_reaction_match` not `true` in a `computed` record.
4. **`CoreTable`:** `schema`, `templates` (sorted by id) and `gaps: list[{template_id, reason}]`.
   - **Loading:** `load(path, *, allow_synthetic=False)`, `load_shipped()` (the package file `library/data/conserved_cores.json` via `importlib.resources`) and `empty()`.
   - **`dump(path)`** is byte-deterministic: `json.dumps(sort_keys=True, indent=1)`, floats rounded to 6 decimals, a trailing newline.
   - **The shipped load refuses:**
     - a template with no `computed` or `lit` record (`uncited`);
     - any `synthetic` record;
     - a duplicate id;
     - a gap id equal to a template id;
     - another schema string.
   - **The synthetic load** also accepts `synthetic` as the citation.
   - **This slice writes** `src/eta_tsopt/library/data/conserved_cores.json` with zero templates and the two v0.7.0 gaps of TJ's Q2-A: `rh1_phosphine_5plus2_cycloaddition_v1` and `pd0_biarylphosphine_arbr_oa_v1`, reason `"v0.7.0 (TJ Q2-A)"`. Slice 05 adds the shipped cores.
5. **`match_core(symbols, x, template) -> CoreMatch`** (no calculator):
   - **Build the graph:** an RDKit `RWMol` with one atom per symbol (`SetNoImplicit(True)`) and one `BondType.UNSPECIFIED` bond per edge of `matcher.covalent_graph(symbols, x)`, then `UpdatePropertyCache(strict=False)`.
   - **Match:** `GetSubstructMatches(patt, uniquify=False, useChirality=False, maxMatches=CORE_MAX_MATCHES)`, each match put in map order. `truncated = len(matches) >= CORE_MAX_MATCHES`.
   - **Fit each match per fragment** (mission §5.4 step 2). The fragments are the connected components of that graph holding matched atoms. Each fragment moves rigidly by the proper-rotation Kabsch fit of its matched atoms onto their `core_coords` rows (det +1, the convention of `opt.neb_idpp.kabsch_align`). A fragment with fewer than 3 matched atoms, or with a second singular value of its centred matched coordinates ≤ 1e-3 Å, is translated by the centroid difference only.
   - **`fit_rmsd`** is the RMSD over all matched atoms after the fits.
   - **The pick:** the lowest `fit_rmsd`; ties go to the lexicographically smallest map-ordered atom tuple.
   - **`CoreMatch`** (frozen) holds `matched`, `n_matches`, `truncated`, `atom_map` (a tuple of target indices in map order), `fit_rmsd` and `x_fit` (read-only `(3N,)`).
6. **`project_conserved_core(objective, x, template, *, fmax=FMAX_PHYSICAL, max_steps=200, tier1_gate=TIER1_GATE_EH_PER_ANG) -> CoreProjection`.**
   - **(a) Match.** `match_core`. No match gives `no_match`, with no calculator call.
   - **(b) Snap.** The matched atoms are set to `core_coords`. Every other atom is translated by its anchor's displacement. The anchor is found by a BFS over the graph seeded with the matched atoms in ascending index; the first matched atom to reach an atom owns it, and an atom unreachable from any matched atom keeps its fitted position. A non-bonded pair (not an edge of the graph) closer than `CLASH_MIN_ANG` gives `coordinate_error`.
   - **(c) Relax.** `frozen` = every core pair `(a, b)`, `a < b`, in ascending order, as `InternalPrimitive(kind="bond", atoms=(map[a], map[b]), weight=1.0)`. Then `coords = GeodesicInternals(symbols, active_primitives=frozen)` and `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_steps, frozen_primitive_indices=range(len(frozen)))` on `objective` from the snapped x. A `CoordinateError` gives `coordinate_error`, and a non-converged run gives `relax_failed` (with x at the minimiser's last good point).
   - **(d) Gate** (mission §5.5), on `projected` only. `g = objective.at(x).gradient_eh_per_ang` is **one** gradient call. `coords.build(x)`, then `B = coords.b_matrix(x)[:len(frozen)]` and `lam = scipy.linalg.lstsq(B.T, g)[0]` (the minimum-norm solution). `gate_norm = ‖lam[i]‖₂` over the rows i whose pair is a template active. `gate_passed = gate_norm < tier1_gate`. `core_cart_grad_norm = ‖g on the core atoms‖₂` is a diagnostic only.
   - **(e) `core_rmsd`** = `opt.irc.kabsch_rmsd(x[core atoms], core_coords)` (Kabsch-aligned, F13).
   - **Raises** `ValueError` only on bad arguments: a shape mismatch, a non-finite x, `tier1_gate ≤ 0`, `max_steps < 1`. It never raises on chemistry, and never modifies x.
7. **`CoreProjection`** (frozen dataclass; arrays read-only):
   - `matched`;
   - `stop_reason` ∈ `PROJECTION_STOP_REASONS = ("projected", "no_match", "coordinate_error", "relax_failed")`;
   - `x`, `atom_map`, `n_matches`, `truncated`;
   - `fit_rmsd`, `core_rmsd`, `relax_converged`;
   - `active` (the template's actives in target indices, weight 1.0);
   - `gate_norm`, `gate_passed`, `core_cart_grad_norm` (NaN when the gate did not run);
   - `n_grad_calls`, `n_hess_calls` (from the objective's counters, deltas over this call);
   - `diagnostics` (the minimiser's stop reason and steps, and `template_id`).
8. **`library/__init__.py`** exports `CoreTemplate3D`, `CoreTable`, `CoreMatch`, `CoreProjection`, `match_core`, `project_conserved_core` and the constants. Existing exports are unchanged.
9. **`tests/unit/core_surrogate.py`** (F19; test code, not shipped). A calculator class with `evaluate(state, *, forces=True, hessian=False) -> EvalResult` (eta's call shape; units as `EvalResult` requires) and these properties, which the builder checks once and records in the module docstring:
   - **(a) The core:** 4 core atoms in two fragments of 2 (A–B and C–D). The core energy is Morse pair terms plus an analytic coupling, chosen so the core alone has exactly one first-order saddle between an "R" basin (A–B, C–D bonded) and a "P" basin (A–C, B–D bonded, or another stated exchange).
   - **(b) Spectators:** on **each** fragment, at least one, held to their anchor by harmonic bonds. A pairwise repulsion `A·exp(−r/ρ)` acts between spectators and the core atoms of the **other** fragment. A `hindered` flag raises `A` or moves a spectator so the projected `gate_norm > 0.08` (it is used by slice 02's AC2).
   - **(c) Derivatives:** the gradient is analytic; the Hessian is central differences of the analytic gradient, step 1e-4 Å.
   - **(d) Element symbols** are real elements whose covalent radii make `matcher.covalent_graph` give exactly the intended bonds at R and at the saddle. The builder asserts this in a test.
   - **(e) The saddle:** found once by `GeodesicPRFOOptimizer` at `fmax=1e-6` from a stated start. Its core coordinates (centroid frame, 6 decimals) are written as literals into a synthetic `CoreTemplate3D` (with a `synthetic` record) in the test module. `IRCVerifier(..., mode="eigenvalues")` verifies it, and its two ends are the R and P basins. The builder records the saddle's energy and lowest eigenvalue in the docstring.
   - **(f) Surface parameters** are test constants, not chemistry.
10. **`tests/unit/v060_guards.py`:** the fixture `guard_home(tmp_path, monkeypatch)`. It reads the real home via `pwd.getpwuid(os.getuid()).pw_dir`, records whether `<real home>/.eta_tsopt` exists and its mtime, sets `HOME` to `tmp_path/"home"`, yields, and then asserts both are unchanged. Every new test module of this mission uses `pytestmark = pytest.mark.usefixtures("no_network", "guard_home")` and imports the fixture by name. `tests/unit/conftest.py` is **not** edited.
11. **Tests** (`tests/unit/test_core_schema.py`, `tests/unit/test_core_projection.py`):
    - **(a) Schema:** each refusal in items 2–4 (one case each); round-trip `dump` then `load` byte-identical; the shipped package file loads with zero templates and two gaps; the synthetic template loads only with `allow_synthetic=True`.
    - **(b) Match:** the DA fixture `tests/data/diels_alder/reactant.xyz` with SMARTS `[#6:1]~[#6:2]~[#6:3]~[#6:4].[#6:5]~[#6:6]` and a synthetic core gives `n_matches == 4`, and the pick's `atom_map` is a permutation-equivalent of `(0, 1, 2, 3, 4, 5)` (its set equals {0..5}, with 0–3 a chain). With `CORE_MAX_MATCHES` patched to 2, `truncated` is `True`.
    - **(c) F2:** `test_ac1_two_fragment_spectators_kept`. On the surrogate's R geometry with spectators on both fragments, and on the DA reactant with a synthetic core (the reactant's own 6 C, translated, plus a 0.1 Å perturbation of one fragment), the snapped geometry's `covalent_graph` keeps every bond not between two core atoms, and adds none. It prints `AC1 spectators fragments=2 lost=0 new=0`.
    - **(d) AC1 projection:** `test_ac1_projection_surrogate`. The un-hindered surrogate from R gives:
      - `stop_reason == "projected"` and `relax_converged`;
      - `core_rmsd < 0.01`;
      - `gate_passed`, with `gate_norm` printed;
      - `GeodesicPRFOOptimizer(GeodesicInternals(symbols, projection.active)).optimize(objective, projection.x)` converges.

      It prints `AC1 surrogate core_rmsd=<c> relax=True spectator_bonds_kept=True gate_norm=<g> prfo_converged=True`.
    - **(e) The gate math:** on a hand-built case where `g` lies exactly in the span of one active row, `gate_norm` equals that row's coefficient (to 1e-10). A strain put only on a non-active pair gives `gate_norm` below 1e-10, which is the F7 property.
    - **(f) Failure stops:** a spectator placed 0.3 Å from a core atom gives `coordinate_error` without raising; `max_steps=1` gives `relax_failed`; no match gives `no_match` with 0 calls.
    - **(g) Inputs:** x and the template are unchanged after the call.

## 3. Implementation Plan (Task List)

- [ ] Add the constants, `parse_core_record`, `CoreTemplate3D` and `CoreTable` in `cores.py`; write the package `conserved_cores.json` (gaps only).
- [ ] Add `match_core` (graph → RDKit → matches → per-fragment fit → pick).
- [ ] Add the snap, relax and gate in `project_conserved_core`, and `CoreProjection`.
- [ ] Add `v060_guards.py`.
- [ ] Build `core_surrogate.py`; find and record its saddle; check the IRC and the graphs.
- [ ] Write the schema tests.
- [ ] Write the projection tests, including the AC1 and F2 tests.
- [ ] Export from `library/__init__.py`; run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** edit `types.py`, `errors.py`, `coords/`, `opt/`, `probe/`, `scan/`, `calculators/`, `library/schema.py`, `matcher.py`, `seed.py`, `miner.py` or `tests/unit/conftest.py`.
- **DO NOT** ship a template in `conserved_cores.json` in this slice. Gaps only.
- **DO NOT** tune `TIER1_GATE_EH_PER_ANG`, `CORE_FIT_RMSD_MAX_ANG`, `CLASH_MIN_ANG`, `FMAX_*` or trust radii to make a test pass. A measured miss goes to the lead.
- **DO NOT** allow an angle or dihedral active in v0.6.0 (F7).
- **DO NOT** write outside `tmp_path`, use the network, or touch the real home.
- **DO NOT** read Sella's, ASE's or nMAP code, or anything in the legacy Eta scripts folder under `~/Documents/GitHub`.

## Proof contract

- [ ] `tests/unit/test_core_projection.py::test_ac1_projection_surrogate` and `::test_ac1_two_fragment_spectators_kept` PASSED. Their qa proof records the `PASSED` lines and the `AC1` lines.
- [ ] Every refusal in items 2–4 has a passing test, and the shipped package table loads (0 templates, 2 gaps).
- [ ] The F7 gate-math tests and the failure-stop tests pass.
- [ ] The surrogate's saddle, its IRC verdict (eigenvalues mode) and its R/P graphs are asserted in a test and recorded in its docstring.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §5.1, §5.2, §5.3, §5.4, §5.5, §5.8; findings F2, F7, F13, F14, F18, F19, F20.
- `docs/handoff/v0.6.0.md` §2.1, §2.2.
- Code: `library/matcher.py` (`covalent_graph`); `opt/neb_idpp.py` (`kabsch_align`); `opt/irc.py` (`kabsch_rmsd`, `IRCVerifier`); `opt/minimize.py` (`GeodesicMinimizer`, `frozen_projector`); `coords/geodesic.py` (`GeodesicInternals.build`, `b_matrix`); `tests/unit/conftest.py` (`no_network`).
- Prototype: `$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/p1_snap.py`, `.out` (PROTOTYPE).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- None. This is the first slice of the mission.
