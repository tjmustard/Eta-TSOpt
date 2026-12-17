# PROOF - OPR.0.7.0.38 Slice 12's reusable panel tooling, restored from its halt backup, and the frozen-tool pins re-expressed for the R32 slices (12a)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start = `b43b6ca` on `feature/v0.7.0-library-expansion`. Code commit `45e322c` (items 2-4 and this slice's spec files); then the audit-ready commit (this file, progress, ticked SPEC, note, ledger).

- **Item 1:** `untracked.tgz` sha256 `ecfbcb204fc0635906bcb823cdd45fd4056e1b4b998a828ce79162bd172ae283` and `tracked.patch` sha256 `c54a256a9c079170edfab27fc5ed32529776eb91759543755b3c4328895af009`: both match.
- **Item 2:** base blobs at Start `56139ac` (`make_metal_fixtures.py`), `c050d61` (`test_metal_fixtures.py`), `8a532ab` (`test_v070_runs.py`): match. `git apply --include` x3 exit 0. After: `53db4743...702c`, `c36996dc...3a17`, `9b157f7d...192f`: all three match the spec.
- **Item 3:** `tar xzf` of the named members exit 0. `build_core_table.py` `42ced22ec31757e61492c66c2df935f472ffbb786104dc0b40ea2888ebc8a8d7`, `make_core_template.py` `f89c142e56a0a4e86878c5d572e813b68e49cda5c14b33df353ebfc29bebdefd`, `panel_report.py` `0a8023a262bffacabaf701eb5edb23e3cd766c3ddf537eb0a37b1c4dd89f8236`: match. The `find ... | sort | xargs sha256sum` listing is 100 lines, sha256 `901447b7c8cf520e283d8b08310fb1152821442e40a4aac766c113a3c402726a`: match.
- **Before item 4:** `PYTHONDONTWRITEBYTECODE=1 uv run pytest` on `test_metal_fixtures.py`, `test_v070_runs.py` and r14/r19/r21/r22/r23: **10 failed, 424 passed**; the ten are `test_frozen_tools_unchanged[research/cores/v0.7.0/tools/make_metal_fixtures.py]` and `[tests/unit/test_metal_fixtures.py]` in each of `test_measure_r14.py`, `_r19`, `_r21`, `_r22`, `_r23`.
- **Item 4:** `FROZEN`/`R32_EDITABLE`/`R32_TAGS`/`test_changed_only_by_r32_slices` as written in all five files (`run_metal.py` also left FROZEN in r19, r21, r22, r23). `ruff check` and `ruff format --check` pass; the pre-commit hook linted the 11 staged `.py` files.
- **After, committed at `45e322c`:** the seven files above plus `test_band_guess.py`, `test_measure_2r.py`, `test_measure.py`: **497 passed**, exit 0.
- **Oracle,** host job `ts-v070-slice38-oracle2` (`--ram-mb 4096`), clean clone of `45e322c` (`oracle.sh`, sha256 `bc2506f791c6360aa1b72d2edbad19a420538aa0cd0afbdd9c65ba9c83c6cf10`): `uv sync --frozen` 0; pytest **2011 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (692 files); `mypy` 0 (54 files); job exit 0. Job 1 (`ts-v070-slice38-oracle`) exited 75 (host busy for the whole 3000 s wait): not a verdict, resubmitted.
- **Stat:** `git show --stat 45e322c` lists the 3 tracked files, the 3 tools, the 100 fixture files, the five pin files, and this slice's SPEC/PROGRESS plus mission PROGRESS: 114 files. Nothing from item 5.
- **Status:** at the audit-ready commit `git status --porcelain` shows only `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`, `spec/active/`, `spec/archive/` untracked, as at Start. No stash, checkout, reset, `-a` or `add -A`.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library: written`; `build_core_table.py`, `make_core_template.py`, `panel_report.py` added, none dropped; four glob touches skipped, `tests/data/metal/**` already on the node). `hypergraph_updater.py --from-diff b43b6ca --apply --slice OPR.0.7.0.38 --json` exit 0: `library` dirty, `router` needs_review; `lore_stale_candidates` empty; unmapped: mission/slice progress files, `spec/**`, the ledger. Code-graph `stale_index` (reported, not blocking). Ledger tracked and staged.
- **Licence log (2026-12-14):** no third-party code, dataset or paper read; the restored files are this rig's own slice 12 work. Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. **Docstring wording:** the renamed test's docstring reads "only R32 slices changed it (R34)" instead of "(R26, R27, R34)" so the line fits ruff's 100 columns; no behaviour differs.
2. **`R32_EDITABLE` order:** the paths that left `FROZEN` follow the old `SLICE_34` entries in `FROZEN`'s order (`make_metal_fixtures.py`, `run_metal.py`, `test_metal_fixtures.py`).
3. **`--event executing`** was recorded before any edit, with `escape_tracking: v1`.


## Artifacts

- proof/01-qa.md - qa PASS: clean-clone oracle at b66ed42: 2011 passed 2 skipped, ruff/format/mypy 0; 103 restored files and 3 patched files byte-identical to the slice 12 backup

## Residue / caveats

Slice 12's run results, shipped tables and spec hunks are not restored (item 5); slice 46 re-runs the panel. A later R32 slice that edits an `R32_EDITABLE` path commits with its own tag before its oracle (check 3).
