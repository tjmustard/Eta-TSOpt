# PROOF - OPR.0.7.0.11 The `computed` prior scheme, `comparisons`, and the panel deriver

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

> Execute's evidence, by Proof-contract item. Start `7b01247bd73a135aaf002c223a7994b87c85afba`; code commit `546547c`. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **Item tests.** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_library_tools.py tests/unit/test_motif_schema.py tests/unit/test_shipped_priors.py tests/unit/test_computed_priors.py tests/unit/test_sources.py tests/unit/test_computed_ts.py tests/unit/test_approve_guards.py`: 174 passed, exit 0. That covers the nine named `test_computed_priors.py` tests, `test_approve_keeps_comparisons`, `test_approve_guards.py`, and slices 25 and 26 unchanged.
- **No shipped value changed.** `git diff --exit-code 7b01247 -- src/eta_tsopt/library/data/ research/priors/` exit 0. The shipped table round-trips byte-identically (`test_comparisons_round_trip`).
- **check_priors.** `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources ~/.hacf/ts-hacf/sources/v0.5.0 --mined ~/.hacf/ts-hacf/mined/v0.5.0` exit 0: `PRIORS entries=273 lit=3 mined=267 by_eye=3 gaps=3 failures=0`.
- **test_shipped_priors.py** diff against the start is line 79 only.
- **Full oracle once** (`PYTHONDONTWRITEBYTECODE=1`, host job `ts-v070-s11-check`): `pytest tests/unit tests/integration` 1669 passed, 2 skipped, exit 0; `ruff check .` exit 0; `ruff format --check .` exit 0 (run after this file was written); `mypy` 53 files clean.
- **Ledger.** `ensure-node --from-spec` exit 0, `library` files unchanged (83 before and after; glob `tests/data/computed/**` was already on the node). `hypergraph_updater.py --from-diff 7b01247... --apply --slice OPR.0.7.0.11 --json` exit 0: nodes `library`, radius `library, router`; `unmapped` is mission PROGRESS/SPEC files and pre-existing `spec/archive/`. `lore_stale_candidates` empty.
- **Licence checks:** no third-party code was read.

## Deviations for the auditor to rule on

1. **`PRIOR` line format.** The spec writes `PRIOR <key> ok|FAIL:<reason>`. I kept the existing line format (`PRIOR key=<k> scheme=<s> check=pass|FAIL:<reason>`), since computed_ts checking and the summary line are stated unchanged. A comparison citing `computed` prints `scheme=comparison:computed`.
2. **Key fixture.** `run.json` of slice 09 does not name `r_key.xyz`/`p_key.xyz`. The deriver takes them from the directory of `fixture.reactant`, or from optional `fixture.key_reactant`/`key_product`.
3. **Added options.** `--root` on `derive_panel_priors.py`, `check_priors.py` and `merge_priors.py`; `--sources` (ledger) on `merge_priors.py`. Defaults are the repository root and the shipped ledger; the tests need them for `tmp_path` runs.
4. **`averaged` refusal scope.** Beyond a candidate citing two sources, it is also printed for an existing `computed`/`computed_ts` entry on the key and for a `lit` entry on a key with no metal context (F28 covers metal-context keys only). The spec does not say what to do there. A candidate that cites lit and computed does not load at all (`REFUSED input=`).
5. **Candidate gaps** on a key that holds an entry are skipped, since a gap beside an entry fails validate (`gap_collision`).
6. **Dropped comparison on a dropped entry.** `drop_nc` also drops a comparison whose entry was dropped (`comparison:<key>`, reason `no-entry`), since a comparison needs an entry. `COMMERCIAL dropped` gains ` comparisons=<n>` only when n > 0.
7. **`test_validate_count_rules`** used a bare `{"motif_key": ...}` as a comparison; it is now a valid entry (an audited edit under item 7, since a bad comparison is now a finding).
8. **Inspect keys.** `COMPARE` lines match the primitive's query key, not the key of a level-2 or level-3 hit.

## Residue / caveats

- **`tools/backfill_sources.py` (slice 25, not in this slice's touches) does not know `comparisons`.** It rebuilds `MotifTable(entries, gaps)` and counts only entries, so on a table holding comparisons its no-other-change check refuses, and `taken` would not count them. `validate` counts comparisons as items. It needs a follow-on before panels 12-16 merge. Field note in NOTES.md.
- `derive_panel_priors.py` has only run on synthetic runs; real GFN2 runs first arrive in slice 12.
- Known follow-ons from the slice 26 audit are untouched (`approve_motif` on a `computed_ts` entry; `LIMITS_sn2_cl_ch3cl.md`).
- Two untracked paths predate this slice and were not staged: `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`, `spec/archive/`.

## Artifacts

- proof/11-qa.md - qa PASS: check_priors prints PRIOR key=<k> scheme=<s> check=pass (R17); oracle 1669 passed, ruff/format/mypy 0; shipped table unchanged, check_priors exit 0

## Fix round 1

Audit iteration 1 failed on the `check_priors.py` line format. Lead ruling: keep the code. Resolve amended MR5 in 096397b to `PRIOR key=<k> scheme=<s> check=pass|FAIL:<reason>`. `tools/check_priors.py:328` and `:335` print exactly that, unchanged since 546547c. No code change.
