---
id: OPR.0.6.0.5
slice: 05-shipped-cores
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Ship the Diels-Alder and Pd(PH3)2/PhCl cores as computed records from GFN2 host runs of the router with committed artifacts, add tools/check_cores.py (derive, check, rerun) and the isoprene+ethylene fixture, and prove AC1 on GFN2 as the hard release gate."
depends_on: [OPR.0.6.0.4, OPR.0.6.0.6]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: [tools/check_cores.py, src/eta_tsopt/library/data/conserved_cores.json, "research/cores/v0.6.0/**", "tests/data/isoprene_ethylene/*", tests/unit/test_shipped_cores.py, tests/acceptance/test_ac1_core_xtb.py, src/eta_tsopt/library/projection.py, src/eta_tsopt/router/universal.py, tests/unit/test_core_match_rule.py, tests/unit/test_core_schema.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration/test_universal_router.py], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0052]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Shipped cores, check_cores, and AC1 on GFN2 (hard gate)

## Intent

Ship the two cores of TJ's Q2-A as `computed` records (TJ's Q1-A):
- each is found by TS's own router on GFN2-xTB through the host queue, IRC-verified against its
  parent reaction, and derived from committed artifacts by a tool;
- `tools/check_cores.py` (`derive`, `check`, `rerun`) is added;
- the isoprene + ethylene fixture is added;
- AC1 on GFN2 is proven as TJ's hard release gate (F10-A).

**Replan R7** (the lead's row qitem-20261207193854-34ddb27250045109, after the builder's halt) adds items 10–13:
- **Tier 1 picks each core match by the active rule first, then by fit.** Per-fragment fitting makes a symmetry twin (the reversed diene with the ethylene unchanged) fit exactly as well as the intended map, so float noise chose the map that eligibility checked. On DA's own parent the twin won (0.067768 Å each) and the core read `active_mismatch`; on isoprene the right map won by about 1e-6 Å.
- **One audited test,** `test_core_schema.py::test_shipped_table_has_gaps_only`, is rewritten to describe the table item 5 ships.

It also writes the builder's in-passing decisions into items 1, 2, 5 and 7, so the audit judges against the text.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Settled by TJ:** Q1 "A: own calc + open SI (Rec)", Q2 "A: two small cores (Rec)", F10 "A: hard gate (Rec)" (mission §2.1). Nothing is open.
- **The two maps and SMARTS** (mission §5.3) are P1's intended matches on the parent reactants (PROTOTYPE).
- **What holds it below 10:**
  - **Whether GFN2 verifies each parent TS, and whether DA converges directly on isoprene,** is unknown until the host runs. Both outcomes have stated consequences: a core that does not verify is a gap; an AC1 miss stops the release and goes to TJ untuned.
  - **The Pd core's own fit and projection** on its reactant are unmeasured (P2 used a stand-in).

## Mini-requirements

0. **Before the host runs.** Run the light oracle at the starting commit and record the shas of `src/eta_tsopt/library/data/motif_priors.json` and of the HEAD.
1. **The isoprene + ethylene fixture** (`tests/data/isoprene_ethylene/`). Like `tests/data/diels_alder/generate.py` (ADR-0034):
   - a committed `generate.py`, run by hand, seeded RDKit ETKDG (seed 20261207) + MMFF;
   - an s-cis isoprene (2-methyl-1,3-butadiene) and ethylene, separated as in the DA fixture's placement rule;
   - the product, **1-methylcyclohexene** (the methyl sits on a ring alkene carbon; corrected in replan R7, as the structural rules here already fixed it), in the **same atom order**, with the forming bonds diene C1–ethylene C and diene C4–ethylene C;
   - writes `reactant.xyz`, `product.xyz` and `bonds.json`;
   - **keeps MMFF's inter-fragment terms** (R7). RDKit's default drops them; with the default the ethylene swung into the diene (a bonded margin of 0.910 and spurious breaking bonds). `generate.py` says why in a comment.

   **The margin test** (as ADR-0041): every bonded pair ≤ 0.90 × its 1.30 threshold, and every non-bonded pair ≥ 1.10 ×, in R and in P. `diff_reactant_product` gives exactly the 2 forming bonds and no breaking bond.

   **The atom order** puts the diene's four C and ethylene's two C so that the shipped DA SMARTS matches. That match is asserted, with the methyl C as a spectator on the diene fragment.
2. **`tools/check_cores.py`** (stdlib + eta_tsopt; `python -I tools/check_cores.py <subcommand>`; repo-relative paths; exit 0 iff no failure).
   - **(a) `derive --template research/cores/v0.6.0/<id>/template.json --run research/cores/v0.6.0/<id>`** prints one `CoreTemplate3D` JSON entry.
     - **`template.json`** holds only the non-numeric fields, written by the builder from mission §5.3, **after** the run: `route` refuses a non-empty `--out`, and `template.json` lives in that directory (R7):
       - `template_id`, `reaction_class`, `core_smarts`, `core_symbols`;
       - `atom_map`, `active_primitives` (core indices);
       - `command`, the exact argv run;
       - `inputs` (role → path).
     - **The tool reads** `result.json` and `ts.xyz` and requires: `converged`, `irc_verified`, `diagnostics.irc.irc_reaction_match is true`, and `n_below_cutoff == 1`.
     - **The tool sets:**
       - `core_coords` = the `ts.xyz` coordinates of `atom_map`, minus their centroid, rounded to 6 decimals;
       - `expected_imag_freq_range` = `sorted(f·(1−IMAG_FREQ_TOL), f·(1+IMAG_FREQ_TOL))` from the IRC frequency `f < 0`;
       - `approved: false`;
       - one `computed` record (all keys of slice 01 item 3). The shas are computed by the tool. `result.json` carries no xtb version, so `xtb_version` comes from `xtb --version` run by the tool, and the record gains one extra key, `xtb_version_source: "xtb --version run by check_cores derive"` (R7). Slice 06's parser accepts it unedited: `parse_core_record` refuses only **missing** required keys (`cores.py`, `_REQUIRED`), and no test refuses an extra record key (`test_core_schema.py:143` is about `CoreTemplate3D` fields). Dates are UTC.
     - **A run that fails a requirement** prints `DERIVE <id> FAIL:<reason>`, exits 1, and the core becomes a gap with that reason.
   - **(b) `check --table <json>`** loads with the **shipped** load (an uncited core fails there), then, per template:
     - every `computed` record's `artifact_dir` exists;
     - the sha256 of `ts.xyz`, `result.json` and each input matches;
     - `core_coords` re-derived from `ts.xyz` by `atom_map` (centroid frame) match within `CORE_COORD_TOL_ANG = 1e-6` per coordinate;
     - `result.json` still says converged, `irc_verified`, `irc_reaction_match` and `n_below_cutoff == 1`;
     - the imaginary frequency equals the record's;
     - no path-valued field is a local path: the shipped load runs slice 06's parser rules over
       `command`, `artifact_dir`, `inputs[*].path` and `env` (replan R1). No text file under
       `research/cores/` contains `/home/`, `/Users/`, `/root/`, `~/`, `$HOME` or `${HOME}` (R5-P).

     **Order (R7):** the home-path scan of the table and of `research/cores/` runs **before** the shipped load, so a home path is reported as `FAIL:home_path` with the template named rather than as a load refusal. Per template, `verdict` (the `result.json` fields above) is checked **before** `result_sha256`, so an edited verdict reads `FAIL:verdict`.

     A `lit` record checks its `artifact_sha256` against a capture under `--sources DIR`: a capture is **any file under `--sources`** whose sha256 equals the recorded one, since the record names no file (R7; none ship; tested with a synthetic table). It prints `CORE <id> ok` or `CORE <id> FAIL:<reason>`, then `CORES entries=<n> computed=<c> lit=<l> gaps=<g> failures=<f>`.
   - **(c) `rerun --table <json> --work DIR`** is a host job only. For each `computed` template, from the repo root, it re-runs the record's `command` with `--out` replaced by `DIR/<id>` and `env` applied, via `sys.executable -m eta_tsopt …`. It requires:
     - the current `motif_priors.json` sha equals `priors_sha256` (else `FAIL:stale_priors`, without running);
     - the new run converged, `irc_verified`, `irc_reaction_match`;
     - the Kabsch RMSD of its `atom_map` atoms vs `core_coords` ≤ `CORE_RERUN_TOL_ANG = 0.01`.

     It prints `RERUN <id> priors=same verified=<b> match=<b> core_rmsd=<r> ok|FAIL:<reason>`, then the `CORES` summary.
   - **The constants** `CORE_COORD_TOL_ANG` and `CORE_RERUN_TOL_ANG` are stated rules, commented as such.
3. **The host runs** (one per core; a host job each; from the repo root). The commands, verbatim:

   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v060-core-da --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -m eta_tsopt route --guess tests/data/diels_alder/reactant.xyz --reactant tests/data/diels_alder/reactant.xyz --product tests/data/diels_alder/product_nearest.xyz --calc xtb --charge 0 --mult 1 --no-cores --no-stage --out research/cores/v0.6.0/diels_alder_c6_4plus2_v1
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v060-core-pd --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -m eta_tsopt route --guess tests/data/pd_phcl/reactant.xyz --reactant tests/data/pd_phcl/reactant.xyz --product tests/data/pd_phcl/product.xyz --calc xtb --charge 0 --mult 1 --no-cores --no-stage --out research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1
   ```

   - **The record's `command`** is the argv from `python` on: `["python", "-m", "eta_tsopt", "route", …]`, all paths repo-relative. `env` is `{"OMP_NUM_THREADS": "1"}`. `ETA_TSOPT_XTB` is **not** recorded (a home path); `xtb_version` is.
   - **Exit 75** means the host was busy: wait and re-run. A run whose route exits 1 is a gap. Keep its directory for the page, and do not commit it.
4. **`template.json` per core**, exactly mission §5.3:
   - **DA:** `diels_alder_c6_4plus2_v1`, reaction class `diels_alder_4plus2`, SMARTS `[#6:1]~[#6:2]~[#6:3]~[#6:4].[#6:5]~[#6:6]`, symbols C×6, `atom_map` `[0,1,2,3,4,5]`, actives bonds (0,5) and (3,4).
   - **Pd:** `pd0_pph3x2_arcl_oa_v1`, reaction class `pd0_oxidative_addition_arcl`, SMARTS `[Pd:1](~[P:2])~[P:3].[Cl:5]~[#6:4](~[#6:6])~[#6:7]`, symbols `[Pd,P,P,C,Cl,C,C]`, `atom_map` `[12,13,17,1,0,2,6]`, actives bonds (0,3), (0,4), (3,4).
   - The `inputs` and `command` are as item 3.
5. **`conserved_cores.json`:** each core whose `derive` passed is added by a committed one-off step, `research/cores/v0.6.0/build_table.py` (R7): `check_cores derive` output merged into the table, then `CoreTable.load(...).dump(...)` for byte-determinism.
   - **The gaps:** the two v0.7.0 gaps, plus a gap `{template_id, reason}` for any core that failed (reason = the `DERIVE` failure or the route's exit).
   - **Committed:** `research/cores/v0.6.0/<id>/{template.json, ts.xyz, result.json}` for shipped cores only. They are our own MIT output, a few kB each, outside `src/` and not in the wheel (mission F6).
6. **`tests/unit/test_shipped_cores.py`** (`no_network`, `guard_home`):
   - **(a) `test_shipped_cores_table`:** the shipped load passes; every template has exactly one `computed` record and no `synthetic`; ids and gaps are disjoint; `approved` is false; `check_cores check` (in-process `main(["check", ...])`) returns 0.
   - **(b) `test_shipped_cores_match_own_reactant`:** for each shipped core, `match_core` on its parent reactant (from its `inputs`), with `required_bonds` set to the parent's R/P diff (forming ∪ breaking; item 10), finds the record's `atom_map`. It prints `CORE <id> n_matches=<m> fit_rmsd=<f> eligible=<b> reason=<r>`, with eligibility per the router's F1 rule and the parent's R/P diff. **Eligibility is printed, not asserted:** the Pd core may exceed 0.5 Å on its 4 Å-separated reactant, and that goes on the page, untuned.
   - **(c) The isoprene fixture:** the margin test and the exact diff (item 1); the DA core matches it with the methyl as a diene spectator and is eligible (fit RMSD ≤ 0.5).
   - **(d) `check_cores` unit cases** on a synthetic table in `tmp_path`: a changed `ts.xyz` byte → `FAIL:ts_sha256`; a 1e-5 Å coordinate edit → `FAIL:core_coords`; `irc_reaction_match: false` in `result.json` → `FAIL:verdict`; a home path in `command` → `FAIL:home_path`; `$HOME` in an artifact's `result.json` → `FAIL:home_path`; an uncited template → shipped load refused; a `lit` record with a missing capture → `FAIL:capture`.
7. **AC1 on GFN2** (`tests/acceptance/test_ac1_core_xtb.py::test_ac1_core_gfn2`; marker `acceptance_xtb`; skipped without xtb unless `ETA_TSOPT_REQUIRE_XTB=1`, as the v0.3.0 and v0.5.0 acceptance tests):
   - **The run:** `UniversalTSRouter().route(<isoprene+ethylene reactant Molecule, charge 0, mult 1>, XTBCliCalculator(), reactant=R, product=P)` with the **shipped** table.
   - **It asserts:**
     - `tier_used == "1"` and `diagnostics["escalations"] == []`;
     - `converged`, `irc_verified`, `diagnostics["irc"]["irc_reaction_match"] is True`;
     - `diagnostics["projection"]["relax_converged"]` and `core_rmsd < 0.01`;
     - `template_id == "diels_alder_c6_4plus2_v1"`.
   - **It prints** `AC1gfn2 template=<id> fit_rmsd=<f> core_rmsd=<c> relax=<b> gate_norm=<g> prfo_grad=<n> core_rmsd_after_prfo=<r> irc=<b> match=<b> grad=<n> hess=<n> xtb=<version>`. `prfo_grad` is read by wrapping `GeodesicPRFOOptimizer.optimize` in the test (R7); no source file changes for it.
   - **If the DA core is a gap,** the test fails (`AssertionError("no shipped DA core")`). The release stops (F10-A).
8. **Run the gate steps once** (mission §5.12 steps 1, 3 and 4), builder and auditor each, and record the lines. **After items 10–11 land, re-run steps 3 and 4 through the host** (R7): the runs before R7 passed on a twin tie, and AC1 must pass on the active rule. A step-3 miss is **not** tuned: stop and hand to the lead with the `AC1gfn2` line and the log (the lead reports it to `advisor-lead@kernel`).
9. **`library/__init__.py`:** no new exports are needed. `CoreTable.load_shipped` is slice 01's.
10. **The match rule** (replan R7, ADR-0052; an allowed edit to audited `library/projection.py`):
    - `match_core(symbols, x, template, *, required_bonds=None)` gains one keyword-only argument, a collection of sorted target-index pairs, or `None`.
    - **With `required_bonds`,** the matches are those whose mapped active bonds, `{tuple(sorted(atom_map[a] for a in p.atoms)) for p in template.active_primitives}`, equal `set(required_bonds)`. Among them it returns the lowest `fit_rmsd`, with exact ties going to the lexicographically smallest map-ordered `atom_map`. That is the tie rule it already has, so the choice no longer depends on float order between twins.
    - **If no match satisfies the rule,** it returns the lowest-fit match overall, exactly as now. The router's existing check then gives `active_mismatch`.
    - **With `required_bonds=None`,** behaviour is unchanged: the same match, `n_matches`, `truncated` and fit, for every existing caller and test.
    - `n_matches` and `truncated` always count all the matches found.
    - `project_conserved_core(..., required_bonds=None)` gains the same keyword-only argument and passes it to its own `match_core` call. Nothing else in `projection.py` changes.
11. **The router** (an allowed edit to audited `router/universal.py`). It passes the F1 `required` set it already computes (the R/P diff's forming ∪ breaking, or the caller's bond actives, as mission F1 states; `None` with `molecule` only) as `required_bonds` to `match_core` in `_eligibility` and to `project_conserved_core` in `_tier1`.
    - Both calls get the same symbols, `x_match`, template and set, so the projection uses the map that eligibility chose.
    - The set is computed in one place: one small helper, or one field on `_Route`; the builder's choice.
    - The eligibility checks, their order, the reasons, the sort between templates and `CORE_FIT_RMSD_MAX_ANG` are unchanged. A record's `fit_rmsd` is the chosen match's.
12. **Tests for items 10–11:** a new `tests/unit/test_core_match_rule.py` (`no_network`, `guard_home`; no calculator calls):
    - **(a) The DA twin:** on DA's own parent (`tests/data/diels_alder/reactant.xyz`, with the shipped DA template and the parent's R/P diff as `required_bonds`), `match_core` returns `(0, 1, 2, 3, 4, 5)`. The test then monkeypatches `projection._fit` so the twin `(3, 2, 1, 0, 4, 5)` gets an exactly equal, then a 1e-9 Å lower, `fit_rmsd`; each still returns `(0, 1, 2, 3, 4, 5)`. Without `required_bonds`, the result equals today's unrestricted pick (asserted against a direct computation, not a hard-coded twin).
    - **(b) Robustness:** a synthetic case (a patched `_fit`, or a perturbed geometry) where the wrong twin fits better by ≥ 0.01 Å; with `required_bonds` the matching map is returned, with its own `fit_rmsd`.
    - **(c) No matching map:** `required_bonds` that no map can produce returns the same match as `required_bonds=None`.
    - **(d) The router passes the set to both calls:** a DA route with R and P (the parent fixture) on the shipped table, with `universal.project_conserved_core` monkeypatched to a spy that records its arguments and raises a private exception before any calculator call. The spy saw the DA template and `required_bonds` equal to the diff set, and `match_core` with those arguments returns `(0, 1, 2, 3, 4, 5)`. The test catches the private exception.
    - **The audited tests still pass unedited:** `test_core_projection.py` (`match_core` and `project_conserved_core` without the keyword), and `test_router.py`. `test_f1_active_mismatch_skips_tier1` still reads `active_mismatch`, because its 2-bond template can never equal the surrogate's 4-bond diff; `test_eligibility_order_and_reasons` is unchanged, because its eligible matches already satisfied the rule.
13. **The shipped-table test** (replan R7; an allowed edit to audited `tests/unit/test_core_schema.py`, that one function only). `test_shipped_table_has_gaps_only` (line 233) asserts an empty table, which item 5 ends. It is rewritten, and may be renamed `test_shipped_table_cores_and_gaps`, to assert what item 5 defines, data-driven:
    - the two v0.7.0 gaps are present, exactly as now (`pd0_biarylphosphine_arbr_oa_v1` and `rh1_phosphine_5plus2_cycloaddition_v1`, reason `"v0.7.0 (TJ Q2-A)"`);
    - each v0.6.0 core of mission §5.3 (`diels_alder_c6_4plus2_v1`, `pd0_pph3x2_arcl_oa_v1`) is **either** a template **or** a gap, never both, and no other id appears;
    - every template carries a `computed` record, and every v0.6.0 gap has a non-empty string `reason`. The reason text is **not** pinned (item 5 does not fix it), and the test does not pin which core shipped;
    - `CoreTable.empty()`'s line is kept as it is.

## 3. Implementation Plan (Task List)

- [x] Write the isoprene + ethylene generator; run it; write its margin and diff tests.
- [x] Write `tools/check_cores.py` (`derive`, `check`, `rerun`) and its synthetic unit cases.
- [x] Write `template.json` for both cores.
- [x] Run the two host jobs (item 3).
- [x] Run `derive`; build `conserved_cores.json` and its gaps; commit the artifacts of the shipped cores.
- [x] Write `test_shipped_cores.py`.
- [x] Write `test_ac1_core_xtb.py`.
- [x] R7: items 10–11 in `projection.py` and `universal.py`; `tests/unit/test_core_match_rule.py`; item 13's test rewrite.
- [x] Run gate steps 1, 3 and 4 and record the lines (steps 3 and 4 after R7); run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** type a core coordinate, frequency or sha by hand. `check_cores derive` writes them.
- **DO NOT** ship a core whose run did not converge, verify by IRC, match its reaction, or pass `check`. It is a gap.
- **DO NOT** tune 0.08, `CORE_FIT_RMSD_MAX_ANG`, `CORE_RERUN_TOL_ANG`, `FMAX_*`, trust radii or any default to make AC1 or a re-run pass. **DO NOT** downgrade the GFN2 AC1 test to observed (TJ's F10-A).
- **DO NOT** record `ETA_TSOPT_XTB` or any absolute or home path in a record, `template.json` or `result.json`. Commands are run from the repo root with relative paths.
- **DO NOT** run a GFN2 job outside the host queue (process rule), or project a core onto its own parent (always `--no-cores` for core runs).
- **DO NOT** set `approved=True`.
- **DO NOT** edit audited files or slices 01–04's modules beyond a bug fix the audit is told about, and beyond R7's named edits: items 10 (`projection.py`), 11 (`router/universal.py`) and 13 (one function of `test_core_schema.py`). Each holds only that change, adds no constant and tunes nothing. No other audited test is edited. **DO NOT** commit `research/cores/` directories of failed runs.
- **DO NOT** read Sella's or ASE's source, nMAP code, or anything in the legacy Eta scripts folder under `~/Documents/GitHub`.

## Proof contract

- [ ] `tests/unit/test_shipped_cores.py::test_shipped_cores_table` and `::test_shipped_cores_match_own_reactant` PASSED, with the `CORE` lines, recorded as qa proof.
- [ ] `check_cores check` prints `CORES … computed=<c> … failures=0` with c ≥ 1, the DA core among them.
- [ ] `tests/acceptance/test_ac1_core_xtb.py::test_ac1_core_gfn2` PASSED through the host queue: `1 passed`, no `skipped`, `exit: 0`, and the `AC1gfn2` line, recorded by the builder and the auditor.
- [ ] `check_cores rerun` passes through the host queue (`RERUN … ok` per shipped core, `exit: 0`).
- [ ] The whole-tree home-path scan (mission §5.12 step 1) prints no line.
- [ ] R7: `tests/unit/test_core_match_rule.py` (a)–(d) PASSED. The step-3 `AC1gfn2` line and the step-4 `RERUN` line are from runs **after** items 10–11.
- [ ] R7: `git diff 1118fbf -- src/eta_tsopt/library/projection.py` shows only item 10; `git diff 1118fbf -- src/eta_tsopt/router/universal.py` only item 11; `git diff 1118fbf -- tests/unit/test_core_schema.py` only item 13's function.
- [ ] The oracle exits 0: `uv run pytest tests/unit tests/integration/test_universal_router.py`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §2.1 (Q1-A, Q2-A, F10-A, verbatim), §5.3, §5.8, §5.12; findings F6, F10, F14, F18.
- Fixtures: `tests/data/diels_alder/` (ADR-0034), `tests/data/pd_phcl/` (ADR-0041).
- R7: mission §2.4 R7; ADR-0052 (amends ADR-0045's F1 bullet; ADR-0046 stands); code at `1118fbf`: `library/projection.py` (`match_core`, `project_conserved_core`), `router/universal.py` (`_eligibility`, `_tier1`), `library/cores.py` (`_REQUIRED`), `tests/unit/test_core_schema.py:233-241`.
- Earlier acceptance tests as patterns: `tests/acceptance/test_ac1_sn2_xtb.py`, `tests/acceptance/test_ac3_tier15_xtb.py`.
- Prototype: `$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/p1_snap.out` (PROTOTYPE; the two atom maps).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.6 (06-core-record-hardening, replan R1): the `inputs`/`env` path and shape rules every
  record written here must pass.
- OPR.0.6.0.4 (04-cli): the `route` command, `--no-cores` and `--no-stage`, which produce the core runs and their `command`. Through it, slices 01–03 (`CoreTable`, `match_core`, the router).
