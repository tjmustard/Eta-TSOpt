---
id: OPR.0.7.0.7
slice: 07-metal-context-keys
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Give every motif key of a reaction in which a transition metal touches an active bond an @<M> context suffix, parsed context-first so no lookup level crosses a context and emitted by diff_reactant_product, with organic keys byte-identical, and re-key the three shipped Pd lit keys, the Pd + CH3Cl gap and the test table's Pd keys to their @Pd form with a committed script."
depends_on: [OPR.0.7.0.6, OPR.0.7.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/schema.py, src/eta_tsopt/library/matcher.py, src/eta_tsopt/library/data/motif_priors.json, tests/data/motif_priors_test.json, research/cores/v0.7.0/tools/rename_metal_keys.py, tests/unit/test_motif_schema.py, tests/unit/test_motif_diff.py, tests/unit/test_motif_lookup.py, tests/unit/test_shipped_priors.py, tests/unit/test_tier15_seed.py, tests/unit/test_library_tools.py, tests/unit/test_priors_snapshot.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0062, ADR-0036, ADR-0060]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Metal-context keys (`@<M>`) and the re-key of the shipped Pd keys

## Intent

Give every motif key of a reaction in which a transition metal touches an active bond a metal-context suffix `@<M>[+<M>…]`, parsed context-first so no lookup level ever crosses a context, and emitted by `diff_reactant_product` whenever a transition metal is an atom of a forming or breaking bond or is bonded, in the reactant or the product, to one; organic keys stay byte-for-byte unchanged. Re-key the three shipped Pd `lit` keys, the Pd + CH₃Cl gap and the test table's Pd keys to their `@Pd` form with a committed script, values and records unchanged.

Mission `release-0.7.0` §5.9; findings F2, F25, F30, F32; US-009; ADR-0062 (proposed to supersede ADR-0054; amends ADR-0036). New in replan R1.

## 1. The Confidence Mandate

**Score: 9/10.**
- The grammar is batch 1's (red team pass 2 §0 F2: "fully specified"); the emission rule is widened per F25 so a run diff whose metal only touches the active atoms (a pre-complex, an RE) still carries the token.
- Measured (prototype P2, `$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/f23/`): through today's `diff_reactant_product`, `pd_phcl` emits exactly the three shipped `lit` keys; appending `@Pd` gives `C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd`, `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`, `Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd`.
- Every consumer of keys reads them through `parse_key` and `MotifTable.lookup` (`seed.py:257`, `universal.py:410`, `miner.py:410`), so the change is two functions plus the data.
- Below 10: the builder confirms the exact lines of `test_tier15_seed.py` (≈202–230) and `test_motif_diff.py` (≈117–135) that name the old Pd keys; the lists below are from a grep at `f0f706a`.

## Mini-requirements

1. **Grammar (`schema.py`):** a key is `<base>[@<ctx>]`; `ctx` matches `^[A-Z][a-z]?(\+[A-Z][a-z]?)*$`, every symbol a transition metal (Z 21–30, 39–48, 57–80, 89–112, via `ATOMIC_NUMBERS`), sorted, unique. `parse_key` splits at the **last** `@` first, validates `ctx` (`ValueError` naming it otherwise), then parses `<base>` exactly as today (descriptor regex, `A <= B`, `canonical_order`); `ParsedKey.context: str | None` (default `None`). Angle and dihedral reversal never moves the context (F32). An `@` with an empty or malformed context is `ValueError`.
2. **Levels:** `ParsedKey.without_ring()` and `element_cn()` append `@<ctx>` when set, so level-2 and level-3 forms of a context key only ever equal forms of the same context. `MotifTable.lookup` is not otherwise changed.
3. **Emission (`matcher.py`):** in `diff_reactant_product`, `ctx` = sorted unique transition-metal symbols over atoms `a` such that `a` is in a forming or breaking bond, or `a` is bonded in `graph_r` or in `graph_p` to an atom of a forming or breaking bond. When `ctx` is non-empty, every key it emits (bonds, angles, dihedrals) is `<key>@<ctx>`; `_active` validates the full key through `parse_key`. With no such metal the keys are byte-for-byte today's.
4. **`rename_metal_keys.py`** (`research/cores/v0.7.0/tools/`, committed, deterministic, repo-relative paths): `--table T [--check]` loads `T` with the table's own loader, renames exactly the map `RENAMES` = {`C_sp2_cn3--breaking:ring3--Cl_term_cn1`, `C_sp2_cn3--forming:ring3--Pd_sd_cn2`, `Cl_term_cn1--forming:ring3--Pd_sd_cn2`, gap `C_sp3_cn4--breaking:ring3--Cl_term_cn1`} → the same key + `@Pd`, for entries and gaps wherever present, and writes `T` with the table's own `to_json` (re-sorted). Values, provenance and `approved` are unchanged. It refuses (exit 1, nothing written) if any other key would change or a target key already exists; `--check` exits 0 iff `T` is already renamed.
5. **The re-key, run in this slice:** on `src/eta_tsopt/library/data/motif_priors.json` (3 entries + 1 gap) and `tests/data/motif_priors_test.json` (its 3 Pd-reaction entries; it has no such gap). The DA core is unaffected: its record names the pre-v0.7.0 snapshot (slice 06).
6. **Audited test edits (named, F30):**
   - `tests/unit/test_motif_schema.py`: golden keys with context added (bond, angle, dihedral; `@Pd`, `@Ir+Pt`), malformed contexts added to the reject list, a reversal test with context; no existing case removed.
   - `tests/unit/test_motif_diff.py`: `test_ac2_diff_pd_phcl` (≈117–135) expects the three `@Pd` keys; new `test_metal_context_emitted`, `test_context_on_touching_metal`, `test_organic_keys_unchanged`.
   - `tests/unit/test_shipped_priors.py:45` (`REQUIRED_GAPS`): the Pd + CH₃Cl gap key gains `@Pd`. Lines 40 (`FIXTURES`) and 105 (`test_shipped_keys_match_fixtures`) need no edit if the emitted and shipped keys both carry `@Pd`; if one does, it is only the expected key strings.
   - `tests/unit/test_tier15_seed.py` (≈202–230): the `missing_keys` tuples and the `table.get(…)`/`motif_key=` strings for the Pd keys gain `@Pd` (`…breaking:acyclic--Cl_term_cn1@Pd` for the moved key). No other line.
   - `tests/unit/test_library_tools.py` (slice 01's): add `test_validate_counts_context`.
   - `tests/unit/test_motif_diff.py::test_key_invariance` (R4; the bond loop's assert, `:227` at `4c3bd04`): `item.key.endswith(b)` becomes `item.key.rsplit("@", 1)[0].endswith(b)`, because a context key's base is what precedes its last `@` (item 1). `item.key.startswith(a)` and every other line of the test stay as they are.
   - `tests/unit/test_priors_snapshot.py` (slice 06's; R4). With no priors token, `derive` takes the sha of the **shipped** table, which item 5 changes. Two edits, nothing else in the file:
     - **`test_derive_priors_path`, the `([], None)` case:** before `derive`, the test writes the bytes of the shipped table (`DATA / "motif_priors.json"`) into its temp repo as `research/priors/snapshots/<sha>.json`, where `<sha>` is `check_cores._priors_sha256()`, and asserts `priors_sha256 == <sha>` for that case. The other `None` cases (an explicit `SNAPSHOT` token) still assert `FIRST`. The test then holds after any later write to the shipped table.
     - **`test_derive_needs_the_shipped_snapshot`:** `SNAPSHOT.unlink()` is replaced by writing the same current-sha snapshot and then unlinking it, so the removal is what makes `derive` print `FAIL:no_snapshot`. Without this, the test passes vacuously, because the `688ac00e` snapshot no longer matches the shipped table.
     - A private helper in that file that writes the current-sha snapshot and returns its sha may serve both tests. `tools/check_cores.py` is not edited, and the rule slice 06 audited is unchanged.
7. **Context counts (F26, completes slice 01):** `test_validate_counts_context`: a synthetic CHNO key with `@Pd` counts as organometallic, not organic; on the re-keyed shipped table `validate_library()` gives zero findings and the same `organic` and `organometallic` counts as before the re-key.

## 3. Implementation Plan (Task List)

- [x] Read `schema.py` (`ParsedKey`, `parse_key`, `canonical_order`, `without_ring`, `element_cn`, `lookup`), `matcher.py` (`diff_reactant_product`, `_active`), and the test files of item 6.
- [x] Add the context to `parse_key`/`ParsedKey`; the emission to `matcher.py`.
- [x] Write `rename_metal_keys.py`; run it on the two tables; `--check` both.
- [x] Make the named test edits; add the new tests.
- [x] Run the targeted tests (`test_motif_schema.py`, `test_motif_schema_r1.py`, `test_motif_lookup.py`, `test_motif_diff.py`, `test_tier15_seed.py`, `test_shipped_priors*.py`, `test_motif_miner*.py`, `test_library_tools.py`), then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** change any key of a reaction with no transition metal touching an active bond.
- **DO NOT** rename any shipped key or gap outside item 4's map; **DO NOT** change any value or record.
- **DO NOT** edit `seed.py`, `miner.py`, `universal.py`, `cores.py` or `check_cores.py`.
- **DO NOT** make a lookup level drop or ignore the context.
- **DO NOT** take keys from a run geometry anywhere (there is none yet).
- **DO NOT** edit an audited test beyond item 6.

## Proof contract

- [ ] `tests/unit/test_motif_schema.py::test_context_keys` PASSED: golden context keys of all three kinds parse with the right `context`; reversal keeps it; malformed contexts (`@`, `@pd`, `@C`, `@Pt+Ir`, `@Pd+Pd`) raise `ValueError`; `without_ring()`/`element_cn()` keep it.
- [ ] `tests/unit/test_motif_diff.py::test_metal_context_emitted` PASSED: `tests/data/pd_phcl` emits exactly the three `@Pd` keys.
- [ ] `::test_context_on_touching_metal` PASSED: on a synthetic pair whose only active bond is C–C while a Pd is bonded to one of its atoms in R (an RE-like run diff), every key carries `@Pd`.
- [ ] `::test_organic_keys_unchanged` PASSED: `diels_alder`, `sn2_cl_ch3cl` and `isoprene_ethylene` emit byte-identical keys to a golden list recorded from `f0f706a` in the test.
- [ ] `::test_ac2_diff_pd_phcl` PASSED (edited).
- [ ] A test (in `test_motif_lookup.py` or `test_motif_schema.py`) PASSED: a table holding only an organic `C_sp2_cn3--forming:ring3--C_sp2_cn3` row returns a miss at levels 1, 2 and 3 for `C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd`, and the reverse.
- [ ] `tests/unit/test_tier15_seed.py`, `tests/unit/test_shipped_priors.py` and `tests/unit/test_shipped_priors_r5.py` PASSED with only item 6's edits.
- [ ] `tests/unit/test_library_tools.py::test_validate_counts_context` PASSED (item 7).
- [ ] `tests/unit/test_motif_diff.py::test_key_invariance` PASSED for every parameter, `pd_phcl` included. `git diff <start> -- tests/unit/test_motif_diff.py` changes, in that test, only the expression that `.endswith(b)` is called on (plus item 6's other named edits to the file).
- [ ] `tests/unit/test_priors_snapshot.py` PASSED as a whole, including `test_derive_priors_path[extra10-None]`, which asserts the current shipped table's sha and not `FIRST`, and `test_derive_needs_the_shipped_snapshot`, which writes the current-sha snapshot before unlinking it. `git diff <start> -- tests/unit/test_priors_snapshot.py` touches only those two tests and the optional helper. `git diff --exit-code <start> -- tools/check_cores.py` exits 0.
- [ ] `uv run python -I research/cores/v0.7.0/tools/rename_metal_keys.py --table src/eta_tsopt/library/data/motif_priors.json --check; echo $?` prints 0, and the same for `tests/data/motif_priors_test.json`; `git diff <start> -- src/eta_tsopt/library/data/motif_priors.json` changes only those 4 key strings (and the resulting order).
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `src/eta_tsopt/library/schema.py`, `src/eta_tsopt/library/matcher.py`, `src/eta_tsopt/library/data/motif_priors.json`, `tests/data/motif_priors_test.json`, `research/cores/v0.7.0/tools/rename_metal_keys.py`, the test files of item 6 (`tests/unit/test_priors_snapshot.py` included) and this slice's spec and proof files.

## Source material

- Mission §2.3 F2, F25, F30, F32, §5.9; red team pass 2 §0 F2, F25, F32.
- `src/eta_tsopt/library/schema.py`, `matcher.py`; the tests named in item 6; prototype P2.
- Lore: ADR-0062 (this decision), ADR-0036.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1)
- replanned (R4): item 6 names `test_key_invariance` and the two `test_priors_snapshot.py` tests; `hacf_touches` and the proof contract follow.

## Dependencies

- OPR.0.7.0.6 (06-priors-snapshot-pin): the snapshot must exist before the first write to the shipped motif table, so the DA core's rerun stays `priors=same`.
- OPR.0.7.0.1 (01-library-validate-inspect): `test_library_tools.py` and `validate_library` (item 7).
