---
id: OPR.0.6.0.7
slice: 07-release-version-pin
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Replan R8: the 0.6.0 release bump breaks the audited v0.5.0 hygiene test, so test_shipped_priors_r5.py line 62 asserts each mined record's miner against one stated constant, the release that mined the shipped table (eta_tsopt 0.5.0), instead of the current __version__, with no code, data or other test changed."
depends_on: [OPR.0.6.0.5]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [tests/unit/test_shipped_priors_r5.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration/test_universal_router.py], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Release version pin (replan R8: the 0.6.0 bump vs an audited v0.5.0 test)

## Intent

Replan R8 (the lead's row qitem-20261207205650-a49bd9c2b43042c3). The release bump to 0.6.0 at `623f1e6` breaks one audited v0.5.0 test:
- `tests/unit/test_shipped_priors_r5.py:62` asserts, for every mined record of the shipped `motif_priors.json`, `record["miner"] == f"eta_tsopt {__version__}"`.
- At 0.6.0 it fails with `'eta_tsopt 0.5.0' == 'eta_tsopt 0.6.0'` (host run `ts-v060-bump-unit`: 1 failed, 1275 passed).

**Why the test is wrong, not the table.** TJ's v0.5.0 decision is that a mined record carries the version that mined it, and the shipped table was mined at 0.5.0: all 267 of its mined records read `"eta_tsopt 0.5.0"` (counted at `623f1e6`). The test pins the *current* version instead, so it breaks on every release bump.

**Why not re-mine.** A re-mine changes the priors sha, which `check_cores rerun` requires (`priors_sha256`), and so cascades into the shipped Diels-Alder core. The lead ruled the fix mechanical: the test pins the mining version.

This is a new slice because slices 01–06 are audited. It is ordered after slice 05 (the release bump is the last commit on that work).

## 1. The Confidence Mandate

**Score: 10/10.**
- The defect, its cause and the fix are stated by the lead with the failing assertion's text and the host run. The test file is read at `623f1e6`: `__version__` appears on line 15 (the import) and line 62 (the assertion) only.
- The lead's resume row qitem-20261207210136-1c9497ff (TJ's "A" on advisor row qitem-20261207210125-2ccaee7a) also allows the test's docstring on line 48, which says "every mined record names this version" and would read wrong after the change.
- Resolve's own grep of `tests/` and `tools/` for `__version__`, `eta_tsopt_version` and `"miner"` at `623f1e6` finds no other line that pins **shipped** data to the current version:
  - `test_motif_miner.py:245`, `test_merge_priors.py:92`, the `ts_version` diagnostics checks (`test_minimize.py:283`, `test_subspace_2n.py:609`, `test_bisection_scanner.py:306`) and `test_overlay.py:164` check freshly produced output;
  - `test_core_schema.py:32`, `test_motif_schema.py:73` and `test_shipped_priors.py:255` are fixed test strings;
  - `test_package.py:18` checks the package version itself, and holds at 0.6.0;
  - `test_shipped_cores.py` and `tools/check_cores.py` compare no version (`check_cores.py:149` writes `eta_tsopt_version` at derive time);
  - `tools/merge_priors.py:109` requires the current version, but only of a **fresh** mine being merged. That is correct and stays.
- No question is open.

## Mini-requirements

1. **The mining version is one stated constant.** `tests/unit/test_shipped_priors_r5.py` gains a module-level constant, placed with the file's other constants:
   ```python
   MINED_BY = "eta_tsopt 0.5.0"  # the release that mined the shipped table (v0.5.0 R5-V)
   ```
   A future re-mine changes this constant in the same commit as the table.
2. **Line 62 asserts against it:** `assert record["miner"] == MINED_BY, entry.motif_key`.
3. **The import goes:** line 15, `from eta_tsopt import __version__`, is removed, since nothing else in the file uses it (ruff F401 would fail otherwise).
4. **The docstring follows** (line 48, `test_shipped_table_hygiene`): `"""No shipped provenance holds a local path, and every mined record names MINED_BY."""`.
5. **Nothing else in that file changes.** `git diff 623f1e6 -- tests/unit/test_shipped_priors_r5.py` shows exactly the added constant, the removed import, the changed docstring on line 48 and the changed line 62.
6. **The data is untouched:** `src/eta_tsopt/library/data/motif_priors.json` and `src/eta_tsopt/library/data/conserved_cores.json` are byte-identical to `623f1e6`.

## 3. Implementation Plan (Task List)

- [ ] Add `MINED_BY` after the file's existing module-level constants, with the comment of item 1.
- [ ] Change line 62 to compare with `MINED_BY`, change the line 48 docstring, and remove the line 15 import.
- [ ] Run `uv run ruff format` on that file only, then confirm the proof line (item 5) still shows only the four changes.
- [ ] Run the light gate (mission §5.12 step 1) and record each exit.

## 4. The Negative Space (Constraints)

- **DO NOT** re-mine, re-merge or edit `motif_priors.json` or `conserved_cores.json`, and do not re-derive any core record.
- **DO NOT** change `tools/merge_priors.py:109`. Requiring the current version of a fresh mine is correct.
- **DO NOT** edit any other line of `test_shipped_priors_r5.py` (the module docstring and the other test's docstring included), or any other test or any source file.
- **DO NOT** pin the version by reading it from the table itself: the test must state the mining release as a constant, so a silent re-mine fails it.
- **DO NOT** change `__version__` or `pyproject.toml`.

## Proof contract

- [ ] The light gate (mission §5.12 step 1) passes as §5.12 states: pytest, mypy, ruff check, ruff format, priors and cores each exit 0, and the home scan prints `homescan exit: 1` with no matching line before it (git grep exits 1 when nothing matches).
- [ ] `git diff 623f1e6 -- tests/unit/test_shipped_priors_r5.py` shows only the added `MINED_BY` constant, the removed `__version__` import, the changed line 48 docstring and the changed assertion.
- [ ] `git diff --exit-code 623f1e6 -- src/eta_tsopt/library/data/motif_priors.json src/eta_tsopt/library/data/conserved_cores.json` exits 0.
- [ ] `git diff --name-only 623f1e6..HEAD` lists no file outside this slice's `hacf_touches` and the mission's own spec and proof files.

## Source material

- The lead's row qitem-20261207205650-a49bd9c2b43042c3 (the defect, the host run `ts-v060-bump-unit` and the ruling).
- `tests/unit/test_shipped_priors_r5.py` at `623f1e6` (lines 15, 48 and 62).
- The lead's resume row qitem-20261207210136-1c9497ff and TJ's advisor row qitem-20261207210125-2ccaee7a.
- `src/eta_tsopt/library/data/motif_priors.json` at `623f1e6` (267 mined records, all `"eta_tsopt 0.5.0"`).
- Mission §2.4 R8 and §5.14 R8.

## Intent visual

N/A: non-visual slice.

## Status

- compiled

## Dependencies

- OPR.0.6.0.5 (05-shipped-cores, audited): the last slice before the release bump at `623f1e6`, which exposed this defect. No code of slice 05 is changed.
