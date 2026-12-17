---
id: OPR.0.7.0.11
slice: 11-computed-scheme-comparisons
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add the computed provenance scheme (GFN2-xTB panel statistics with charge, multiplicity, snapshot and per-run observations, shipped at n >= 3 and IQR > 0) and the optional never-seeded, never-counted comparisons list to the motif table, write derive_panel_priors.py, and extend merge_priors (F28: computed seeds a metal key and lit moves to comparisons, never averaged), check_priors (re-derivation) and validate/inspect, with no shipped value changed."
depends_on: [OPR.0.7.0.7, OPR.0.7.0.4, OPR.0.7.0.25, OPR.0.7.0.26]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/schema.py, src/eta_tsopt/library/tools.py, src/eta_tsopt/library/sources.py, src/eta_tsopt/library/__init__.py, tools/derive_panel_priors.py, tools/merge_priors.py, tools/check_priors.py, tests/unit/test_computed_priors.py, tests/unit/test_motif_schema.py, tests/unit/test_shipped_priors.py, tests/unit/test_library_tools.py, "tests/data/computed/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The `computed` prior scheme, `comparisons`, and the panel deriver

## Intent

Teach the motif table a third citing scheme, `computed`. This is TJ's Q2-C: "our own IRC-verified GFN2 panel priors … labelled GFN2-xTB … every value `approved=false`".

The table also gains an optional `comparisons` list, which holds a second-source value on a key side by side with the seeding value. It is never averaged, never seeded and never counted.

The slice writes `tools/derive_panel_priors.py`, which turns verified panel runs into candidate entries. It extends three tools:
- `merge_priors.py` merges those candidates under F28's precedence;
- `check_priors.py` re-derives every computed entry from its committed runs;
- `validate_library` and `inspect_reaction_priors` show `comparisons`.

No GFN2 is run and no shipped table is written. The panels (12–16) use this.

Mission `release-0.7.0` §5.3, §5.4, §5.11, §5.21; findings F9, F14, F15, F28, F29, F30; ADR-0066. Replan R1, batch 2; recompiled by R15 (item 8 and the line references), after slices 25 and 26.

**F28, the lead's ruling, for the release page.** The ruling was made on stage row `qitem-20261207234058-b051701a` and is not TJ's science. When a `computed` and a `lit` value share a metal-context key, the `computed` entry seeds and the `lit` value moves to `comparisons`. With no computed entry, the `lit` row seeds.
- **Why:** the router runs GFN2, and every own held-out is GFN2, so the seed's theory equals the run's theory.
- **Never averaged:** TJ's Q2-C, "both", side by side.
- **No shippable lit priors:** draft §1.2.1 found none.
- **Supersedes:** ADR-0058's no-precedence line is withdrawn by ADR-0066 (PROPOSED).

## 1. The Confidence Mandate

**Score: 9/10.**
- The record fields, ship rule, floor, gaps, precedence, `comparisons` shape and tag behaviour are all fixed in mission §5.11, and the tests are named in §5.16 ("Q2-C").
- The statistics are the miner's own (`miner._statistics`, `library/miner.py:358`), imported and never re-implemented. So median, IQR, bounds and the `insufficient` slope label below `MIN_SLOPE_SAMPLES = 30` (`miner.py:61`) behave exactly as for mined rows.
- The schema surface was read at `ae413b5`:
  - `PROVENANCE_SCHEMES` (`schema.py:35`);
  - `_REQUIRED` (`:187`) and `parse_provenance` (`:220-297`);
  - the shipping floor branch (`:374-390`);
  - `MotifTable.load`'s exact key-set check (`:532`) and `to_json` (`:504`);
  - `merge_priors.py`'s `--mined` path and its `miner` version check (`:109`).
- Below 10: `derive_panel_priors.py` first meets real GFN2 runs in slice 12. Here it runs on synthetic run directories.

## Mini-requirements

1. **The `computed` scheme (`library/schema.py`):**
   - **Registration.** `PROVENANCE_SCHEMES` gains `"computed"`, appended after slice 26's `"computed_ts"` (R15). `MIN_SHIPPED_COMPUTED_SAMPLES: Final = 3` [resolve], exported beside `MIN_SHIPPED_MINED_SAMPLES`.
   - **Required fields.** `_REQUIRED["computed"]` is `theory`, `calculator`, `xtb_version`, `eta_tsopt_version`, `deriver`, `charge`, `multiplicity`, `n`, `stats_rule`, `bounds_rule`, `slope`, `snapshot` and `observations`.
   - **Field rules:**
     - `theory == "GFN2-xTB"` and `calculator == "xtb"`;
     - `deriver == "tools/derive_panel_priors.py"`;
     - `charge` is an int and `multiplicity` an int ≥ 1, never defaulted;
     - `n` is an int ≥ 1 and equals `len(observations)`;
     - `slope` is `theil_sen` or `insufficient`;
     - `snapshot` matches the sha256 pattern;
     - each observation is `{run_dir, ts_sha256, result_sha256, atoms, kind}`, with a repo-relative `run_dir` and 0-based int `atoms` whose length matches `kind`.
   - **Shipping floor.** An entry citing `computed` ships only at `sample_count >= MIN_SHIPPED_COMPUTED_SAMPLES` and `sample_count == n`. The existing floor branch gains the `computed` case; `mined` (10) and `lit` are unchanged.
2. **`comparisons` (F29).** `MotifTable` takes an optional `comparisons` list of entries, validated by the same entry and record checks, and exposes `MotifTable.comparisons`.
   - **Loading.** `load` accepts a file whose keys are `{schema, entries, gaps}` or `{schema, entries, gaps, comparisons}`, with anything else refused as today. `comparisons` present and not a list is a `ValueError`.
   - **Writing.** `to_json` emits `comparisons` only when it is non-empty, so a table without it is byte-identical to today's. The shipped table and every snapshot load unchanged, and the tag stays `eta_tsopt.motif_priors/1`.
   - **Never seeded.** `lookup` never reads `comparisons`.
   - **No key collisions.** A comparison key must equal an entry key, and is never a gap key.
3. **`tools/derive_panel_priors.py --runs <glob> --out <candidates.json>`:**
   - **Inputs.** It reads each run directory matched by `<glob>` (`run.json` paths). It keeps only runs whose `verdict.json` says `PASS` and prints `SKIP <run> reason=<reason>` for the rest.
   - **Measuring.** Each run's keys and primitive atoms come from its key fixture (`r_key.xyz`, `p_key.xyz`, named in `run.json`) through `diff_reactant_product`, never from the run geometry. Each primitive is measured on `route/ts.xyz` with `GeodesicInternals`, which works because the fixtures share one atom order.
   - **Grouping.** Observations are grouped by motif key. Statistics come from `miner._statistics`, rounded to 6 decimals; `hammond_slope` is 0.0 with `slope: "insufficient"` whenever n < 30.
   - **Output.** It writes a candidate table (the motif table format) of `computed` entries. Each carries `charge` and `multiplicity` from `run.json`, `snapshot` from `run.json`, `xtb_version` and `eta_tsopt_version` from the runs (refused if they differ across a key's runs), `stats_rule` and `bounds_rule` naming the miner functions, `approved: false`, and `empirical_k_eff: null`.
   - **Gaps.** A key with n < 3 becomes the gap `below_floor: n=<n>`. A key with IQR 0 at 6 decimals becomes the gap `degenerate_panel: n=<n> iqr=0` (F14).
   - **Hygiene.** Byte-deterministic, with repo-relative paths. A home path anywhere is a refusal (exit 1).
4. **`tools/merge_priors.py`** takes exactly one of `--mined M` (today's behaviour, byte-for-byte) or `--computed C`. The computed merge:
   - **Refusals.** It refuses a computed key that is a mined key or a gap key in `--table` (`REFUSED key=<k> on=<mined|gap>`). It refuses any key whose merge would make one value from two sources, such as a statistic over lit + computed (`REFUSED key=<k> averaged`).
   - **Precedence (F28).** On a metal-context key with a `lit` entry, the computed entry becomes the entry and the `lit` entry moves to `comparisons` unchanged (`MOVED key=<k> lit->comparisons`). Otherwise it is added (`ADDED key=<k> n=<n>`).
   - **Gaps.** Candidate gaps are added to the table's gaps.
   - **Output.** It prints `MERGE added=<a> moved=<m> gaps=<g> refused=<r>`. Exit 0 ok, 1 refused (nothing written), 2 bad arguments. `comparisons` already in `--table` are kept.
5. **`tools/check_priors.py`** re-derives every computed entry (and every comparison citing `computed`) from its observations:
   - each `ts_sha256` and `result_sha256` matches the committed files;
   - the run's `verdict.json` is `PASS`;
   - the re-measured values reproduce `median_val`, `iqr_val`, `min_bound` and `max_bound` to 6 decimals.

   It prints one line per entry in the format every scheme shares, `PRIOR key=<k> scheme=<s> check=pass|FAIL:<reason>`, where `<s>` is the entry's record schemes, sorted and joined by `+` (for example `computed+source`). A comparison citing `computed` prints `PRIOR key=<k> scheme=comparison:computed check=…`. The computed `FAIL:` reasons are `ts_sha`, `result_sha`, `not_verified`, `values` and `missing_run`. `lit`, `mined` and `computed_ts` (slice 26) checking is unchanged, and so is the `PRIORS …` summary line. (R17 addendum: one line format across schemes, the lead's ruling after audit iteration 1.)
6. **`library/tools.py`:**
   - `validate_library` adds finding kinds `comparison` (a bad comparison entry, or a comparison key with no entry) and `degenerate` (a computed entry with IQR 0), and never counts a comparison.
   - `inspect_reaction_priors` adds, per primitive row, every comparison on that key (`COMPARE <key> scheme=<s> theory=<t> median=<v> n=<n>`).
   - Approving a key keeps its comparisons byte-identical.
7. **Tests.**
   - **New, `tests/unit/test_computed_priors.py`** (`no_network`, `guard_home`, `tmp_path` only, synthetic run directories built from a committed small fixture):
     - `test_computed_rederive`;
     - `test_comparisons_round_trip`: load → `to_json` → load is equal, and a table without comparisons is byte-identical to today's;
     - `test_comparisons_never_seeded`: `lookup` returns the entry's `median_val`, never a comparison;
     - `test_merge_never_averages`;
     - `test_computed_floor_and_gaps`: n = 2 is `below_floor` and IQR 0 is `degenerate_panel`;
     - `test_merge_precedence`: lit → comparisons, computed seeds; refused on a mined key or a gap key;
     - `test_derive_skips_failed_runs`.
   - **New, in `tests/unit/test_library_tools.py`** [replan R2]: `test_approve_keeps_comparisons`. On a `tmp_path` table with a comparison on the approved key, `approve_motif` (with `row` and `commit`, never `in_checkout`) succeeds and the table's `comparisons` are byte-identical before and after. It lives here, not in `test_computed_priors.py`, because slice 04's guard (a) lets only `test_library_tools.py` and `test_cli_library.py` call `approve_motif` (TJ: "no seat, test or script may call approve_motif"; the tools' own tests are the one exemption).
   - **Audited edits (F30), each for this reason:**
     - `tests/unit/test_motif_schema.py:217`: the scheme tuple gains `"computed"` after `"computed_ts"` (R15);
     - `tests/unit/test_shipped_priors.py:79`: `schemes & {"lit", "mined", "computed_ts", "computed"}` (R15: slice 26 added `computed_ts`);
     - `tests/unit/test_library_tools.py`: finding kinds `comparison` and `degenerate`, plus the `COMPARE` line.

8. **Source records for `computed` (R15; slice 25's ledger and derivation, mission §5.21):**
   - **The derivation.** `library/sources.py`'s `derive_source_records` is extended to the `computed` record. It gives one `B_facts` record for every DOI that steered any of the entry's observation runs. For each run, the steering rule is slice 25's: `inspect_reaction_priors(reactant, product, motif_path=<the snapshot named by the record's snapshot>, max_level=1)`, with the reactant and product the run's route command read, as its `run.json` names them. The derivation takes the union over the observations.
   - **The merge.** `merge_priors.py --computed` writes those `source` records on every entry it adds, and the ledger's `taken` is then brought up to date with `tools/backfill_sources.py`. A `lit` entry moved to `comparisons` keeps its `source` records byte-identical.
   - **`validate`, `drop_nc` and the ledger count** treat a comparison as an item. A comparison carrying a restricted `source` record is dropped by `--commercial`. A comparison still never counts toward any target.
   - **Tests, in `tests/unit/test_computed_priors.py`:**
     - `test_computed_source_records`: a synthetic panel steered by a synthetic NC row carries `B_facts` records with `derived_from_nc: true`;
     - `test_commercial_drops_comparisons`.
   - `tests/unit/test_sources.py` (slice 25) is not edited.

## 3. Implementation Plan (Task List)

- [x] Read `schema.py` (`PROVENANCE_SCHEMES`, `_REQUIRED`, `parse_provenance`, the floor branch, `MotifTable.load`/`to_json`/`lookup`), `miner.py` (`_statistics`), `tools/merge_priors.py`, `tools/check_priors.py`, and slice 01's and slice 04's `tools.py`, plus slice 09's `run.json` and `verdict.json` fields.
- [x] Schema first (scheme, floor, `comparisons`), then the deriver, merge, check and `tools.py`.
- [x] Write the tests and make the two audited test edits. Run the targeted tests, then the oracle once. Confirm the shipped table's bytes are unchanged and that it loads.

## 4. The Negative Space (Constraints)

- **DO NOT** write `src/eta_tsopt/library/data/*` or any snapshot. No shipped value changes in this slice.
- **DO NOT** average, pool or combine a `lit` and a `computed` value into one value, anywhere [architect: stricter than TJ's "Don't average them silently"].
- **DO NOT** let `lookup`, the router or `seed.py` read `comparisons`. **DO NOT** edit `seed.py`, `universal.py`, `miner.py` or `cores.py`.
- **DO NOT** count a comparison or a gap toward any total.
- **DO NOT** change the `mined` or `lit` floors, the merge's `--mined` behaviour, or the table tag.
- **DO NOT** edit `test_shipped_priors.py:81-82` or `test_shipped_cores.py:83` (F24d), or any audited test line beyond item 7's three.
- **DO NOT** set `approved=True` anywhere, except through `approve_motif` on the `tmp_path` table of `test_approve_keeps_comparisons`.
- **DO NOT** take keys from a run geometry.

## Proof contract

- [ ] `tests/unit/test_computed_priors.py::test_computed_rederive`, `::test_comparisons_round_trip`, `::test_comparisons_never_seeded`, `::test_merge_never_averages`, `::test_computed_floor_and_gaps`, `::test_merge_precedence`, `::test_derive_skips_failed_runs`, `::test_computed_source_records`, `::test_commercial_drops_comparisons` PASSED.
- [ ] `tests/unit/test_sources.py` and `tests/unit/test_computed_ts.py` (slices 25, 26) PASSED, unchanged.
- [ ] `tests/unit/test_library_tools.py::test_approve_keeps_comparisons` PASSED.
- [ ] `tests/unit/test_library_tools.py` and `tests/unit/test_motif_schema.py` PASSED with the item-7 edits.
- [ ] `tests/unit/test_approve_guards.py` PASSED: no call of `approve_motif` outside its exempt files.
- [ ] `git diff --exit-code <start> -- src/eta_tsopt/library/data/ research/priors/` exits 0, so no shipped value or snapshot changed.
- [ ] `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources "$HOME/.hacf/ts-hacf/sources/v0.5.0" --mined "$HOME/.hacf/ts-hacf/mined/v0.5.0"; echo $?` prints 0, as before the slice.
- [ ] `git diff <start> -- tests/unit/test_shipped_priors.py` shows only line 79's change.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `src/eta_tsopt/library/{schema,tools,sources,__init__}.py`, `tools/{derive_panel_priors,merge_priors,check_priors}.py`, `tests/unit/{test_computed_priors,test_motif_schema,test_shipped_priors,test_library_tools}.py`, any new small fixture under `tests/data/computed/`, and this slice's spec and proof files.

## Source material

- Mission §5.3, §5.4, §5.7 (approve keeps comparisons), §5.11, §5.16 (Q2-C ids), §6 (Values, Counts).
- TJ Q2-C (row `qitem-20261207225731-3a0a5ae6`).
- The lead's F28 ruling (stage row `qitem-20261207234058-b051701a`).
- Draft §1.2.1.
- Red team: F9, F14, F15, F28, F29, F30.
- Lore: ADR-0066 (PROPOSED; supersedes ADR-0058 at TJ's approval).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 2); replanned R2 (2026-12-08): `test_approve_keeps_comparisons` moved to `tests/unit/test_library_tools.py`
- replanned R15 (2026-12-09): after slices 25 and 26; item 8 (source records for `computed` and comparisons, the commercial filter over comparisons); scheme tuple and line-79 edits follow slice 26's `computed_ts`

## Dependencies

- OPR.0.7.0.7 (07-metal-context-keys): the `@<M>` key context that the precedence and the deriver read.
- OPR.0.7.0.25 (25-library-provenance): the ledger, the `source` record and `derive_source_records`, which item 8 extends.
- OPR.0.7.0.26 (26-own-ts-replacements): the `computed_ts` scheme that item 1's tuple and item 7's line-79 edit follow.
- OPR.0.7.0.4 (04-library-signoff): `approve_motif`, which `tests/unit/test_library_tools.py::test_approve_keeps_comparisons` exercises; slice 01's `tools.py` comes in through 07's dependency.
