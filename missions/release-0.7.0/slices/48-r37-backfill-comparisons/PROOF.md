# PROOF - OPR.0.7.0.48 `backfill_sources.py` covers `comparisons`, so Option A's backstop holds for them

Start = `c38b6ca`. Code commit `8f3e131` (`tools/backfill_sources.py`, `tests/unit/test_backfill_comparisons.py`, `spec/compiled/architecture.yml` via `hypergraph_updater.py`). Then the audit-ready commit (this file, progress, ticked SPEC).

## What this proves
- **Four tests.** At Start (test file applied alone, tool untouched, `uv run pytest tests/unit/test_backfill_comparisons.py`): `test_check_lists_comparisons` FAILED (`SOURCES ledger=10.0000/test FAIL:taken=2 but 1 items carry it`, no comparison line), `test_write_keeps_comparisons` FAILED (`SOURCES refused: the motif table would change beyond its source records`) and `test_steered_computed_comparison_without_source_fails` FAILED (exit 0, no comparison line); `test_write_refuses_comparison_change` PASSED at Start, but only because old write mode dropped comparisons and refused for that reason (3 failed, 1 passed). At `8f3e131`: 4 passed.
- **Unedited tests.** `git diff --exit-code c38b6ca -- tests/unit/test_sources.py tests/unit/test_commercial_unsteered.py tests/unit/test_computed_priors.py` exit 0; they pass with the new file (33 passed, local run).
- **Shipped tables, local snapshot.** `python -I tools/backfill_sources.py … --check`: `SOURCES items=274 failures=0`, exit 0. Write mode into a tmp copy: exit 0, `cmp` finds `motif_priors.json`, `conserved_cores.json`, `sources.json` identical to the shipped files.
- **Diff scope.** `git diff --name-only c38b6ca..8f3e131`: `spec/compiled/architecture.yml` (ledger script), `tests/unit/test_backfill_comparisons.py`, `tools/backfill_sources.py`.
- **Oracle.** Host job `ts-v070-slice48-oracle`, clean clone of `8f3e131` (`~/.hacf/ts-hacf/runs/v0.7.0/slice48/oracle.sh`, log `oracle.log` beside it, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` ok; pytest **2099 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (718 files); `mypy` 0 (55 files); job exit 0.

## Residue / caveats
- Refusal test passes for the right reason only after the change: it uses two comparisons on one key whose sort order would flip once a `source` record is added.
- `_check` names comparisons by object identity (`id`), so the `comparison:` prefix applies to `motifs.comparisons` only.

## Artifacts

- proof/48-qa.md - qa PASS: backfill --check lists comparison:<key>; 4 new tests pass, 2 named fail at Start; oracle 2099 passed exit 0 on 8f3e131
