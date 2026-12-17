# PROOF - OPR.0.7.0.37 The commercial filter accepts an unsteered computed item, proven by the steering check (TJ: "Option A")

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start = `5edbb28` on `feature/v0.7.0-library-expansion`. Code commit `f4ea923` (`tools.py`, `tests/unit/test_commercial_unsteered.py`, `docs/LICENSING.md`); then the audit-ready commit (this file, progress, ticked SPEC, mission progress and note, ledger).

- **Source diff:** `git diff 30dbd2b..f4ea923 -- src/` is `tools.py` only, 9 insertions and 5 deletions: the one condition (`{"lit", "mined"}`) and the two docstrings.
- **Start proof:** with the test file applied alone on `5edbb28`, `uv run --frozen pytest tests/unit/test_commercial_unsteered.py -q` printed `FAILED ...::test_unsteered_computed_passes`, `FAILED ...::test_steered_computed_without_source_fails_the_check`, `2 failed, 2 passed` (the second fails there because the old filter flags the steered core before the check is reached).
- **After the change:** the new file, `test_sources.py` and `test_computed_priors.py`: 29 passed. The four new tests PASSED.
- **Unedited tests:** `git diff --exit-code 30dbd2b -- tests/unit/test_sources.py tests/unit/test_computed_priors.py` exit 0.
- **Filter output:** `uv run --frozen python -m eta_tsopt library validate --commercial` printed the same four `COMMERCIAL drop` lines (`C_sp2_cn3--forming:ring6--C_sp2_cn3`, the two Kubelka entries, `diels_alder_c6_4plus2_v1`; see deviation 2), `dropped entries=3 cores=1 kept entries=270 cores=0`, exit 0.
- **File list:** `git diff --name-only 5edbb28..f4ea923` lists my three paths plus TJ's own lore approval commits (`lore/CANON.md`, `lore/MAP.md`, `lore/canon/ADR-0071..0073.md`, `lore_hypergraph.yml`); none mine. `git status --porcelain` shows only the audit-ready files, `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`, `spec/active/`, `spec/archive/` untracked.
- **Oracle,** host job `ts-v070-slice37-oracle2` (`--ram-mb 4096`), clean clone of `f4ea923` (`oracle.sh`, sha256 `bc2506f791c6360aa1b72d2edbad19a420538aa0cd0afbdd9c65ba9c83c6cf10`): `uv sync --frozen` 0; pytest **1921 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (683 files); `mypy` 0 (54 files); job exit 0, ended 07:34Z. Job 1 (`ts-v070-slice37-oracle`) exited 75 (host busy for the whole 3000 s wait): not a verdict, resubmitted.
- **Licence log (2026-12-14):** no third-party code, dataset or paper read. Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library: written`; `tests/unit/test_commercial_unsteered.py` added to its files, none dropped). `hypergraph_updater.py --from-diff 5edbb28 --apply --slice OPR.0.7.0.37 --json` exit 0: `library` dirty, `router` needs_review; `lore_stale_candidates` empty; unmapped: mission/slice progress files, the ledger, lore, `spec/**`, `docs/ROADMAP.md`. Code-graph `stale_index` (reported, not blocking). Ledger is tracked and staged.


## Deviations for the auditor

1. **Commit method:** a normal explicit-path `git add` and `git commit -o -- <paths>` instead of a temporary index (item 5): slice 12's tree had been restored by the lead, so nothing was left to commit around; no stash, checkout, reset or `-a`.
2. **Dropped-lines check:** the four `COMMERCIAL drop` lines are the three entries and the DA core that Start also printed (resolve's run at `30dbd2b` listed them the same way); I did not diff against a saved Start capture, only against the spec's description.
3. **Test 3 and 4 fixtures:** they use the shipped DA core minus its `source` records, with `--root` the repo (read only) and snapshots under tmp `ETA_TSOPT_HELDOUT_DIR`; the steering row is a safe (MIT) row, since an NC row with `taken>0` needs a cap in the ledger.
4. **`test_citing_without_source_still_fails`:** its `lit`+`computed` case is a core, because a motif entry cannot carry both (a `lit` entry needs `sample_count == 1`).
5. **`--event executing`** was recorded before any edit, with `escape_tracking: v1`.

## Artifacts

- proof/01-qa.md - qa PASS: clean-clone oracle at ff46d1a: 1921 passed 2 skipped, ruff/format/mypy 0; commercial drops identical to Start; backfill --check 0 failures

## Residue / caveats

[What is not covered, and where it is tracked]
