---
id: OPR.0.7.0.3
slice: 03-priors-footprint-pin
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Make a computed core's rerun pin the priors its route reads (the priors footprint) instead of the whole motif_priors.json sha, migrate the shipped Diels-Alder record to carry its footprint before any priors write, and add the US-007 test that a rerun keeps the caller's xtb setting."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: [tools/check_cores.py, src/eta_tsopt/library/data/conserved_cores.json, tests/unit/test_shipped_cores.py, tests/unit/test_priors_footprint.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-07"
---

# MiniPRD: The priors footprint pin for core reruns (F1) and the rerun-xtb test (US-007)

## Intent

Make a computed core's rerun pin the priors its route actually reads (its priors footprint) instead of the whole `motif_priors.json` sha, so a write to unrelated priors or a sign-off never stales the Diels-Alder core while a change to what it reads still does; migrate the shipped DA record to carry its footprint before any priors write; and add the US-007 unit test that a rerun keeps the caller's xtb setting.

Mission `release-0.7.0` §5.6; finding F1 (blocker), US-007, US-008; ADR-0053 (amends ADR-0043's pin clause and ADR-0049's rerun rule).

## 1. The Confidence Mandate

**Score: 9/10.**
- The pin is `tools/check_cores.py:73-76` (`_priors_sha256`, whole file), written by `derive` (`:154`) and compared by `_rerun_one` (`:318`, `priors == "stale"` → `FAIL:stale_priors` before the command runs).
- What a route reads from the priors is exact: `router/universal.py:582` calls `seed_tier15(objective, reactant, product, self._priors, hammond_shift=…, delta_e_rxn_eh=…)` with the defaults `max_fallback_level=1`, `require_approved=False`; `seed_tier15` (`library/seed.py:315-333`) looks up every bond, angle and dihedral of `diff_reactant_product(symbols, R, P)` at level 1 and reads `median_val`, `hammond_slope`, `min_bound`, `max_bound` of each hit.
- Measured (prototype P1, mission §5.17): the DA record's route reads `C_sp2_cn3--forming:ring6--C_sp2_cn3` (two bonds, a hit) and `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3` (two dihedrals, a miss).
- `cores.py`'s record parser checks only that required keys are present (`cores.py:144`), so an added record key needs no `cores.py` change.
- Below 10: the canonical JSON form is stated here; the builder keeps floats exactly as the table stores them (6 decimals) so the hash is stable.

## Mini-requirements

1. **`priors_footprint(reactant_path, product_path, table_path=None) -> str`** in `tools/check_cores.py`. It reads both XYZ files, takes `diff_reactant_product(symbols, x_r, x_p)`, and for every primitive in the order bonds, angles, dihedrals (the diff's own order within each) builds a row: `[kind, key, "miss"]` when `MotifTable.lookup(key, max_level=1).entry is None`, else `[kind, key, median_val, min_bound, max_bound, hammond_slope]` from the hit entry. It returns `sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()`. `table_path=None` = the shipped file via `importlib.resources`; the table loads with `MotifTable.load`.
2. **`derive`** adds `"priors_footprint_sha256": priors_footprint(<inputs.reactant.path>, <inputs.product.path>)` to the record; `priors_sha256` is still written (history).
3. **`check`** fails a `computed` record without `priors_footprint_sha256` (or not 64 lowercase hex): `CORE <id> FAIL:no_footprint`. It does not recompute it.
4. **`rerun`**: `priors=same` iff `priors_footprint(<record inputs>) == record["priors_footprint_sha256"]`, else `priors=stale` and `FAIL:stale_priors` with no command run (as today). A record without the field is `FAIL:no_footprint`, nothing run. The whole-file sha is no longer compared.
5. **`footprint --table T`** (the migration): for each `computed` record, if `record["priors_sha256"] == <current whole-file sha>` the record gains `priors_footprint_sha256` computed now; the command prints the whole updated table exactly as `CoreTable`'s byte-deterministic `to_json()` gives it, to stdout, exit 0. Any record whose sha moved prints `FOOTPRINT <id> FAIL:sha_moved` to stderr, the table is not printed, exit 1. A record that already has the field is left as is.
6. **Migrate the shipped DA record** in this slice, from item 5's output: `src/eta_tsopt/library/data/conserved_cores.json` changes only by the added `priors_footprint_sha256` in `diels_alder_c6_4plus2_v1`'s record. `motif_priors.json` is not touched.
7. **US-007:** a unit test patches `check_cores.subprocess.run` and asserts that `rerun` calls it with `env` containing the caller's `ETA_TSOPT_XTB` (set by `monkeypatch.setenv`) and the record's `OMP_NUM_THREADS=1`, and with the record's command except the `--out` value (replaced by the work directory) and `sys.executable` for `python`.
8. **Footprint tests** (`tests/unit/test_priors_footprint.py`), on `tmp_path` copies of the shipped motif table and the DA record's committed inputs (`tests/data/diels_alder/reactant.xyz`, `product_nearest.xyz`):
   - (a) the DA footprint computed on the unmodified shipped table equals the migrated record's field;
   - (b) unchanged after a write to an unrelated key (a synthetic-free edit of an entry the DA diff does not read, e.g. a mined N–H row's median, through the table's own `dump`);
   - (c) unchanged after a sign-off-shaped edit of the DA-read entry (`approved: true` plus an `approved` record; values untouched);
   - (d) changed when `C_sp2_cn3--forming:ring6--C_sp2_cn3`'s `median_val` changes;
   - (e) changed when an entry appears on the missed dihedral key (an entry on that key whose provenance is a copy of an existing shipped `lit` record string, with the gap removed, since a gap key may not also be an entry);
   - (f) `rerun` on a record whose footprint does not match prints `priors=stale` and `FAIL:stale_priors`, and creates no work subdirectory.
9. **Audited test edits (named):** `tests/unit/test_shipped_cores.py`: the `toy` fixture's record gains a `priors_footprint_sha256`, and `test_rerun_stale_priors` sets a wrong footprint instead of a wrong `priors_sha256`; add `test_check_no_footprint` (a record without the field fails `check` with `FAIL:no_footprint`). No other line of that file changes.

## 3. Implementation Plan (Task List)

- [ ] Read `tools/check_cores.py`, `tests/unit/test_shipped_cores.py` (the `toy` fixture, the rerun tests), `seed.py:300-335`, `router/universal.py:575-597`.
- [ ] Add `priors_footprint`, wire `derive`, `check`, `rerun`; add the `footprint` subcommand.
- [ ] Run `python -I tools/check_cores.py footprint --table src/eta_tsopt/library/data/conserved_cores.json > <tmp>`; check stderr is empty and exit 0; write it over the shipped `conserved_cores.json`; `git diff` shows one added key.
- [ ] Edit the `toy` fixture and `test_rerun_stale_priors`; add `test_check_no_footprint`.
- [ ] Write `tests/unit/test_priors_footprint.py` (items 7, 8) with `no_network`, `guard_home`, `monkeypatch.chdir` to the repo root where the inputs are read.
- [ ] Run `check_cores check` on the shipped table (expect `CORE diels_alder_c6_4plus2_v1 ok`, `CORES … failures=0`), the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** write `src/eta_tsopt/library/data/motif_priors.json`.
- **DO NOT** change any field of the DA record except adding `priors_footprint_sha256`; **DO NOT** hand-type the hash (item 5 writes it).
- **DO NOT** edit `cores.py`, `seed.py`, `universal.py` or `schema.py`.
- **DO NOT** run `check_cores rerun` or any GFN2 job in this slice (the GFN2 proof is slice 06's, after the first priors write).
- **DO NOT** include `approved`, provenance, `iqr_val`, `sample_count` or `theory` in the footprint rows.
- **DO NOT** edit `tests/unit/test_shipped_cores.py` beyond item 9.

## Proof contract

- [ ] `tests/unit/test_priors_footprint.py::test_footprint_same_after_unrelated_write`, `::test_footprint_same_after_signoff`, `::test_footprint_stale_when_read_key_changes`, `::test_footprint_stale_when_missed_key_appears`, `::test_shipped_da_footprint_matches`, `::test_rerun_stale_runs_nothing` and `::test_rerun_env_keeps_xtb` each PASSED.
- [ ] `tests/unit/test_shipped_cores.py::test_check_no_footprint` and the edited `::test_rerun_stale_priors` PASSED; every other test in that file passes unchanged.
- [ ] `uv run python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` prints `CORE diels_alder_c6_4plus2_v1 ok` and `CORES entries=1 computed=1 lit=0 gaps=3 failures=0`, exit 0.
- [ ] `git diff <start> -- src/eta_tsopt/library/data/conserved_cores.json` shows exactly one added `priors_footprint_sha256` key inside the DA record's provenance string; `git diff --exit-code <start> -- src/eta_tsopt/library/data/motif_priors.json` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `tools/check_cores.py`, `src/eta_tsopt/library/data/conserved_cores.json`, `tests/unit/test_shipped_cores.py`, `tests/unit/test_priors_footprint.py` and this slice's spec and proof files.

## Source material

- Mission §2.3 F1, §5.6, §5.17 (P1); `$HOME/.hacf/ts-hacf/drafts/release-0.7.0/proto/p1_footprint.out`.
- `tools/check_cores.py`, `src/eta_tsopt/library/seed.py`, `src/eta_tsopt/router/universal.py`, `src/eta_tsopt/library/cores.py:130-160`, `tests/unit/test_shipped_cores.py`.
- Lore: ADR-0053 (this decision), ADR-0043, ADR-0049.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- None in this mission. It must land before OPR.0.7.0.6 (the first write to `motif_priors.json`); the mission's order puts it third.
