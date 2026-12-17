---
id: OPR.0.7.0.48
slice: 48-r37-backfill-comparisons
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make tools/backfill_sources.py treat each motif-table comparison as an item exactly as it treats an entry (a SOURCES item=comparison:<key> line in --check, its source records derived and rewritten in write mode, the comparisons kept, and taken counted over entries, comparisons and cores as validate counts it), so that TJ's Option A backstop also proves an unsteered computed comparison and slice 46 can write the Pd comparisons, with four tests on synthetic tables and nothing shipped changed."
depends_on: [OPR.0.7.0.37, OPR.0.7.0.38]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [tools/backfill_sources.py, tests/unit/test_backfill_comparisons.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: `backfill_sources.py` covers `comparisons`, so Option A's backstop holds for them

## Intent

`commercial_findings` passes an item with only computed records and no `source` record, including a computed-only comparison (slice 37, `tools.py:745`, `(*motifs.entries, *motifs.comparisons)`). TJ's Option A accepts such an item **only when a check proves no source steered it**. That check is `tools/backfill_sources.py --check`, and today it reads `motifs.entries` and `cores.templates` only (`backfill_sources.py:137`, `:75-80`). The mission names the gap as a follow-on: "`backfill_sources.py` ignores comparisons" (R17, R24); slice 37's audit found that Option A makes it reachable (R37).

Resolve's scratch run at `b43b6ca` (the shipped tables plus the first `lit` Pd entry copied into `comparisons`) shows three faults:
- **`--check` skips comparisons:** exit 0, `SOURCES items=274 failures=0`, with no line for the comparison. A steered computed comparison with no `source` record would pass it, and pass `--commercial`.
- **Write mode refuses any table with comparisons:** `SOURCES refused: the motif table would change beyond its source records`, exit 1. `_plan` rebuilds `MotifTable(entries, motifs.gaps)` and drops them. Slice 46 item 9 runs write mode after moving the three Pd `lit` values into `comparisons`, so it would halt there.
- **The `taken` count disagrees with `validate`:** the tool counts entries and templates (`:83`, `:143`), while `validate` counts entries, comparisons and templates (`tools.py:537`).

This slice makes the tool treat a comparison exactly as it treats an entry. Mission §5.21 already says the `source` record is on "every motif entry, comparison and core" and is checked by `backfill_sources.py --check`, so this brings the tool into line with the spec. It changes no rule.

## 1. The Confidence Mandate

**Score: 9/10.**
- **One file of code.** `derive_source_records` already takes any `MotifEntry`, computed comparisons included (`sources.py:457`; the `computed` branch calls `panel_steering_dois`). `MotifTable` already takes `comparisons=` (`schema.py:735`). The change is in `tools/backfill_sources.py` alone.
- **Nothing shipped changes.** The shipped motif table has 0 comparisons, so `--check` still prints `SOURCES items=274 failures=0` and write mode still reproduces the three shipped files byte for byte. `tests/unit/test_sources.py::test_shipped_sources_derived` pins both and must pass unedited.
- **Below 10:** `MotifTable` sorts comparisons by `(key, provenance)`. Two comparisons on one key whose non-`source` records are equal could reorder when their `source` records change. The no-other-change check refuses that case rather than writing it, and no table has such a pair.

## Mini-requirements

1. **`tools/backfill_sources.py`. A comparison is an item, like an entry:**
   - **`--check`:** the items are `[*motifs.entries, *motifs.comparisons, *cores.templates]`.
     - Each comparison gets one `SOURCES item=comparison:<motif_key> ok|FAIL:<why>` line, judged by `_item_verdict` unchanged. The `comparison:` prefix is `drop_nc`'s naming (`tools.py:711`). Entries and cores keep `item_id`'s names.
     - The summary's `items=` counts all three.
     - Each ledger row's `taken` is compared with `source_counts` over all three, as `validate` counts it (`tools.py:537`).
   - **Write mode:**
     - each comparison's `source` records are replaced by `derive_source_records`, appended after the others (`_with_source`);
     - the new table is `MotifTable(entries, motifs.gaps, comparisons=comparisons)`;
     - the ledger's `taken` comes from `source_counts` over all three;
     - the no-other-change check strips `source` records from `comparisons` as well as from `entries`. A table without `comparisons` compares as before.
   - **The module docstring** says comparisons are items, and names the `comparison:<key>` line.
   - **Nothing else changes:** no other function, no exit code, no other output line. `library/sources.py` is not edited.

2. **Tests, in a new file `tests/unit/test_backfill_comparisons.py`,** on synthetic tables, writing only to `tmp_path`, with any snapshot under a tmp `ETA_TSOPT_HELDOUT_DIR`. Reuse the existing fixtures (`test_computed_priors.py`'s `build_panel`, `panel` and `_steering_snapshot`; `test_sources.py`'s or `test_commercial_unsteered.py`'s ledger helpers) and do not copy them.
   - **`test_check_lists_comparisons`:** a table with a `lit` comparison whose `source` record is correct gives `SOURCES item=comparison:<key> ok`, and `items=` counts entries, comparisons and templates. With that comparison's `source` record removed, it gives `FAIL:` and exit 1.
   - **`test_steered_computed_comparison_without_source_fails`:** a computed comparison from a panel steered by `_steering_snapshot`'s DOI, with no `source` record, gives no `commercial` finding from `commercial_findings` (Option A) and gives `SOURCES item=comparison:<key> FAIL:…`, exit 1, from `--check`. This is the gap slice 37's audit named, now closed.
   - **`test_write_keeps_comparisons`:** write mode on a table with comparisons (their `source` records stripped) exits 0. It restores each comparison's records, keeps the comparisons, sets `taken` over all three, and a second run changes no byte. `--check` then exits 0, and `validate_library` on the written files (with `--sources`) has no `ledger` finding.
   - **`test_write_refuses_comparison_change`:** a comparison whose non-`source` content would change is refused (exit 1, nothing written), as entries are.
   - **Unedited:** `tests/unit/test_sources.py`, `tests/unit/test_commercial_unsteered.py` and `tests/unit/test_computed_priors.py` pass unedited.

3. **Nothing else changes.** No shipped table, ledger, `SOURCES.md`, `src/` file, run record, or other test. §5.16 step 1 already runs `--check`. Its grep (`^SOURCES items`) needs no change.

4. **Committing beside another seat's work:** stage only this slice's paths, by explicit path; never stash, checkout, reset, `git add -A` or `git commit -a`.

## 3. Implementation Plan (Task List)

- [x] Write item 2's tests first, and see `test_check_lists_comparisons` and `test_write_keeps_comparisons` fail at Start.
- [x] Make item 1's change; run the new file, `test_sources.py`, `test_commercial_unsteered.py` and `test_computed_priors.py`.
- [x] Run `--check` and write mode (into a tmp copy) on the shipped tables; both unchanged.
- [x] Run the oracle once in a clean clone of the commit (host job), and commit by item 4.

## 4. The Negative Space (Constraints)

- **DO NOT** change `commercial_findings`, `drop_nc`, the restricted definition, `derive_source_records` or `source_counts`.
- **DO NOT** change a shipped table, `sources.json` or `SOURCES.md`.
- **DO NOT** edit `tests/unit/test_sources.py`, `tests/unit/test_commercial_unsteered.py` or `tests/unit/test_computed_priors.py`. Slice 46 edits `test_sources.py` after this slice.
- **DO NOT** make a comparison pass `--check` by being absent: every comparison is a line.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [x] `git diff --name-only <Start>..HEAD` lists only `tools/backfill_sources.py`, `tests/unit/test_backfill_comparisons.py` and this slice's spec files.
- [x] `tests/unit/test_backfill_comparisons.py`: the four tests PASSED. `PROOF.md` quotes `test_check_lists_comparisons` and `test_write_keeps_comparisons` FAILED at Start (the test file applied alone).
- [x] `tests/unit/test_sources.py`, `test_commercial_unsteered.py` and `test_computed_priors.py` PASSED, unedited (`git diff --exit-code <Start> -- <the three>`).
- [x] On the shipped tables, with the local snapshot: `tools/backfill_sources.py … --check` prints `SOURCES items=274 failures=0`, exit 0; write mode into a tmp copy exits 0 and `cmp` finds the three files byte-identical to the shipped ones.
- [x] The slice oracle exits 0 in a clean clone of the commit (`git clone`, `uv sync --frozen`, the four oracle commands), as one host job.

## Source material

- Mission §2.4 R37 (this slice), R31 (Option A), R17 and R24 (the named follow-on); §5.21, §5.16 step 1.
- Slice 37's spec and audit (row `qitem-20261214075452-05f6a9fa`, "can the narrowing let a steered item through?").
- `tools/backfill_sources.py`; `src/eta_tsopt/library/sources.py` (`derive_source_records`, `source_counts`, `item_id`); `src/eta_tsopt/library/tools.py` (`commercial_findings`, `drop_nc`, the `taken` count at `:537`); `src/eta_tsopt/library/schema.py` (`MotifTable.comparisons`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R37)

## Dependencies

- OPR.0.7.0.37 (37-r31-commercial-unsteered): Option A, which makes this check the only backstop for an unsteered computed comparison.
- OPR.0.7.0.38 (38-r32-panel-tooling): ordering only. It is being built in the same tree, and one builder works at a time.
