---
id: OPR.0.7.0.37
slice: 37-r31-commercial-unsteered
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make library validate --commercial accept an item whose only records are TS's own computed kinds and that no source steered (no citing and no source record), with backfill_sources.py --check as the proof on the release checklist, per TJ's Option A, keeping every citing-item finding and every restricted drop unchanged, with four tests on synthetic tables and one LICENSING.md sentence."
depends_on: [OPR.0.7.0.25, OPR.0.7.0.11, OPR.0.7.0.35]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/tools.py, tests/unit/test_commercial_unsteered.py, docs/LICENSING.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The commercial filter accepts an unsteered computed item, proven by the steering check (TJ: "Option A")

## Intent

`library validate --commercial` fails on any item that has a `computed` or `computed_ts` record and no `source` record (`library/tools.py:749`, slice 25's "never passes by omission"). That rule assumed every computed item was steered by some source.

The Pd panel (slice 12, halted at `30dbd2b`) produced the first computed items that **no** source steered:
- the computed entry `C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd`;
- the core `pd0_pph3x2_arcl_oa_v1`.

Their runs pinned snapshot `688ac00…`, which has no Pd `lit` rows. §5.21's derivation gives them no DOI, and `backfill_sources.py --check` reads both as `ok`. Under the current rule they can never pass.

TJ, verbatim: **"Option A"** (relay row `qitem-20261214024545-f903b939`, answering `qitem-20261213132423-b4395150c0fed0ed`). The recap he was given: "accept a computed item with no source only when a check proves no paper steered it."

This slice makes that rule:
- **The filter (`validate --commercial`, `commercial_findings`)** stops flagging an item whose records are only TS's own computed kinds (`computed`, `computed_ts`), with no citing record (`lit`, `mined`) and no `source` record.
- **The proof** is `tools/backfill_sources.py --check`. It re-derives every item's steering set from its runs and snapshot, so an item a source did steer, but which lacks its `B_facts` record, fails there. It fails closed when the snapshot is absent (resolve's run, 2026-12-14: every computed item `FAIL:[Errno 2] …`, exit 1). Mission §5.16 step 1 gains it as an explicit line (R31), so it is on the release checklist and cannot pass by a skip.
- **Unchanged:**
  - an item with a citing record and no `source` record is still a finding;
  - every restricted drop (2 Kubelka, the DA C–C entry, the DA core) is unchanged;
  - `drop_nc` is unchanged.

Mission §5.21, §5.16 (R31); slice 25 item 6 (the rule replaced here); mission §2.4 R31.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The change is one condition** in `commercial_findings` (`tools.py:749`): `schemes & {"lit", "mined", "computed", "computed_ts"}` becomes `schemes & {"lit", "mined"}`. It also brings the `drop_nc` docstring (`:684-685`) and `docs/LICENSING.md` "The one filter" into line.
- **Proved by resolve** in a clean clone at `30dbd2b` with that one-line change (1917 passed, 2 skipped, exit 0; mission §2.4 R31). In the scratch copy holding slice 12's halted tables, the same change made `library validate --commercial` exit 0, with the same four `COMMERCIAL drop` lines.
- **No existing test asserts** that a citing-free computed item with no `source` record is a finding: `git grep` over `tests/` for `commercial_findings`, `has no source record` and `"commercial"` found only citing items (`test_sources.py:556-559`, `:648-651`).
- **Below 10:** `computed_ts` is included in the exemption. Every shipped `computed_ts` item carries `source` records today (slice 26: steered by Kubelka or Black), so nothing shipped changes. A future unsteered `computed_ts` would pass the filter and still be checked by `backfill_sources.py --check`.

## Mini-requirements

1. **`src/eta_tsopt/library/tools.py`.**
   - **The rule.** In `commercial_findings`, an item with a `lit` or `mined` record and no `source` record is the finding `cites a source but has no source record` (unchanged text). An item whose records include none of `lit`, `mined` or `source` is no finding, whatever computed records it has.
   - **The `_restricted_sources` check** is unchanged.
   - **Docstrings.** `commercial_findings`'s and `drop_nc`'s say the new rule in one sentence each, naming `backfill_sources.py --check` as the check that proves an unsteered computed item has no steering source. No other function changes.

2. **Tests, a new file `tests/unit/test_commercial_unsteered.py`,** on synthetic tables (`allow_synthetic=True`) and the shipped ledger, writing only to `tmp_path`:
   - **`test_unsteered_computed_passes`:** a synthetic `computed` motif entry and a synthetic `computed` core, each with no citing and no `source` record, give no `commercial` finding. `commercial_report` on tables holding them returns `ok` and keeps both.
   - **`test_citing_without_source_still_fails`:** a `lit` entry with no `source` record is still the finding, and so is a `lit` + `computed` entry with no `source` record.
   - **`test_steered_computed_without_source_fails_the_check`:** a synthetic computed core that a synthetic ledger row did steer, with its `source` record removed, passes `commercial_findings` but fails `backfill_sources.py --check` (`SOURCES item=<id> FAIL:…`, exit 1). Build it on the fixtures slice 25's and slice 11's tests already use (`test_sources.py`'s `_copy_stripped`, or `test_computed_priors.py`'s steered snapshot at `:631`), with the snapshot under a tmp `ETA_TSOPT_HELDOUT_DIR`. This is the proof that the exemption is safe only with the check.
   - **`test_check_fails_closed_without_snapshot`:** with `ETA_TSOPT_HELDOUT_DIR` set to an empty tmp directory, `--check` on a table holding an unsteered computed item exits 1 and prints a `FAIL` for that item.
   - **Restricted drops unchanged:** `tests/unit/test_sources.py` and `tests/unit/test_computed_priors.py` pass unedited.

3. **`docs/LICENSING.md`,** "The one filter" only. The sentence "It fails if anything restricted remains, or if an item that cites a source has no `source` record." gains:

   > "An item computed by Eta-TSOpt that no source steered carries no `source` record and passes; `tools/backfill_sources.py --check`, part of the release gate, proves for every computed item that its steering sources are exactly its `source` records (TJ, "Option A")."

   Nothing else in the file changes.

4. **Nothing else changes.** No shipped table, ledger, `SOURCES.md`, tool, run record or other test. Slice 12's uncommitted tree is not read, edited, staged or relied on.

5. **Committing beside slice 12's halted tree** (as slice 36 item 11): commit through a temporary index, by explicit path; never stash, checkout, reset, `git add -A` or `git commit -a`.

## 3. Implementation Plan (Task List)

- [x] Write item 2's tests first, and see `test_unsteered_computed_passes` fail at Start.
- [x] Make item 1's change; run the new file, `test_sources.py` and `test_computed_priors.py`.
- [x] Edit `docs/LICENSING.md` (item 3).
- [x] Run the oracle once in a clean clone of the commit (host job), and commit by item 5.

## 4. The Negative Space (Constraints)

- **DO NOT** change which items `drop_nc` drops, the restricted definition, `COMMERCIAL_SAFE_LICENCES`, the ledger, the shipped tables or `SOURCES.md`.
- **DO NOT** exempt an item that has a `lit` or `mined` record.
- **DO NOT** edit `tests/unit/test_sources.py` or `tests/unit/test_computed_priors.py`.
- **DO NOT** touch slice 12's uncommitted files, and **DO NOT** stash, checkout or reset.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [x] `git diff 30dbd2b..HEAD -- src/` shows only `commercial_findings`'s condition and the two docstrings.
- [x] `tests/unit/test_commercial_unsteered.py`: the four tests PASSED. `PROOF.md` quotes `test_unsteered_computed_passes` FAILED at Start (the test file applied alone).
- [x] `tests/unit/test_sources.py` and `tests/unit/test_computed_priors.py` PASSED, unedited (`git diff --exit-code 30dbd2b -- tests/unit/test_sources.py tests/unit/test_computed_priors.py`).
- [x] `uv run --frozen python -m eta_tsopt library validate --commercial; echo $?` prints the same four `COMMERCIAL drop` lines as at Start, and exit 0.
- [x] `git diff --name-only 30dbd2b..HEAD` lists only `src/eta_tsopt/library/tools.py`, `tests/unit/test_commercial_unsteered.py`, `docs/LICENSING.md` and this slice's spec files. `git status --porcelain` shows slice 12's files as at Start.
- [x] The slice oracle exits 0 in a clean clone of the commit (`git clone`, `uv sync --frozen`, the four oracle commands), as one host job.

## Source material

- TJ's answer (relay `qitem-20261214024545-f903b939`) and the question (`qitem-20261213132423-b4395150c0fed0ed`).
- The resolve stop report (`qitem-20261213132355-b1f0257a`).
- Mission §5.21 and §5.16; slice 25 item 6.
- `src/eta_tsopt/library/tools.py` (`commercial_findings`, `drop_nc`), `src/eta_tsopt/library/sources.py` (`derive_source_records`, `panel_steering_dois`, `steering_dois`) and `tools/backfill_sources.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R31)

## Dependencies

- OPR.0.7.0.25 (25-library-provenance): the `source` record, the ledger, `commercial_findings` and `backfill_sources.py`.
- OPR.0.7.0.11 (11-computed-scheme-comparisons): `panel_steering_dois` and the computed `source` derivation.
- OPR.0.7.0.35: the last audited slice, as ordering only.
