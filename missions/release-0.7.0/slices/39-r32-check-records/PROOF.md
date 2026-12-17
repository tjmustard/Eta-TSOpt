# PROOF - OPR.0.7.0.39 Every checked stage leaves one check record that names why it failed (TJ #3; W03)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start = `4add9ba` on `feature/v0.7.0-library-expansion`. Code commit `f0da754` (items 1-5); item 6 commit `a62131a` (R38 ruling (b)); then the audit-ready commit (this file, ticked SPEC, progress, notes, ledger).

- **Tests at Start (`4add9ba`, new file only):** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_check_records.py`: **11 failed**, including `FAILED tests/unit/test_check_records.py::test_cascade_keeps_both_records` (`TypeError: IRCReport.__init__() got an unexpected keyword argument 'soft_modes'`: the test's report helper builds a full report, which Start cannot).
- **Item 5 tests:** at `a62131a`, `test_check_records.py` + `test_irc.py`: **28 passed**. The new file's tests: cascade, lone soft mode (C5), `irc_end_not_converged` (patched and real verifier), exception mid-check, pass record, mismatch bonds, `checks` always present, overlap on a three-atom toy (1.0 and 0.0 to 1e-12), `keep_soft_modes` parity and `attach` unchanged, JSON plainness.
- **`test_irc.py`:** `git diff --exit-code 4add9ba -- tests/unit/test_irc.py` exit 0; PASSED.
- **Re-expressed existing tests:** `test_router.py::route_with_ends` (its fake `IRCVerifier.verify` returned a `SimpleNamespace`; the record reads the report's fields, so it returns a full `IRCReport`; same ends, same assertions). `test_router_wiring.py` unchanged. Item 6's `test_measure*.py` edits are listed below.
- **Targeted before the oracle:** `test_check_records`, `test_router`, `test_router_wiring`, `test_irc`, `test_cli`, `test_cli_exits`, `test_cli_library`: **135 passed** at `f0da754`.
- **Oracle at `f0da754`** (job `ts-v070-slice39-oracle2`; job 1 `ts-v070-slice39-oracle` exited 75, host busy for the whole wait: not a verdict): pytest **1 failed**, 2021 passed, 2 skipped; ruff, format, mypy 0. The one failure: `test_measure.py::test_settings_cover_signatures` ('keep_soft_modes' not in the frozen tool's record). Handed to the lead; resolve ruled R38 (b).
- **Item 6 (`a62131a`):** `_ADDED_AFTER = {"IRCVerifier": {"keep_soft_modes": False}}` in `test_measure.py` (default asserted, key dropped from `expected`); `test_slice21_tools_unchanged` drops `test_measure.py`; both files move from `FROZEN` to the end of `R32_EDITABLE` in `test_measure_r14/r19/r21/r22/r23.py`. `tests/unit/test_measure*.py`: **283 passed** (exit 0). `git diff --exit-code 4add9ba -- research/cores/v0.7.0/tools research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r` exit 0. Quoted PASSED: `test_measure.py::test_settings_cover_signatures`, and `test_changed_only_by_r32_slices[tests/unit/test_measure.py]` and `[tests/unit/test_measure_2r.py]` in each of r14, r19, r21, r22, r23.
- **Oracle,** host job `ts-v070-slice39-oracle3` (`--ram-mb 4096`), clean clone of `a62131a` (`oracle.sh`, sha256 `bc2506f791c6360aa1b72d2edbad19a420538aa0cd0afbdd9c65ba9c83c6cf10`): `uv sync --frozen` 0; pytest **2021 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (697 files); `mypy` 0 (54 files); job exit 0.
- **Stat:** `git show --stat f0da754`: irc.py, universal.py, test_check_records.py, test_router.py, this slice's SPEC/PROGRESS and mission PROGRESS (7 files). `git show --stat a62131a`: the seven `test_measure*.py` files. Nothing else.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library: written`; irc.py, universal.py, test_router*.py owned by `saddle_search`/`router`, skipped). `hypergraph_updater.py --from-diff 4add9ba --apply --slice OPR.0.7.0.39` exit 0 (twice, the second after item 6): `library`, `router`, `saddle_search` dirty, `probe` needs_review; `lore_stale_candidates` ADR-0025, ADR-0074 (marked stale; neither forbids anything built here). Unmapped: mission/slice progress and spec files, lore index files, `spec/**`. Progress `executed` recorded.
- **Licence log (2026-12-14):** no third-party code, dataset or paper read. Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. `--event executing` was recorded after the code was written (with `escape_tracking: v1`).
2. The cascade test fails at Start with a `TypeError` from the test's own helper, not a missing `checks` key.
3. Public read-only `IRCVerifier.cutoff` property added (used for the record's `cutoff`); no behaviour change.
4. `reaction_mismatch_bonds`: ADR-0050 does not define per-end "formed"/"broken"; `_mismatch_bonds`' docstring does (roles chosen to minimise violations, tie to forward product-like; bonds outside the changed set that differ between ends are listed at both ends).
5. With `irc=False` and a converged stage no record is written (no check ran); an unconverged stage still gets `not_converged`.
6. When `verify` raises, the record keeps `converged` and `optimizer_stop_reason` only; the spectrum is lost.
7. `_ADDED_AFTER` is written without the spec's type annotation and with different comment wording; behaviour as item 6 specifies.

## Artifacts

- proof/39-qa.md - qa PASS: auditor oracle on e95eced: 2021 passed, 2 skipped, ruff/format/mypy 0; 11 check-record tests PASSED; frozen tools byte-identical

## Residue / caveats

Soft-mode overlaps are recorded, not thresholded (slice 46 applies R31's 0.30 rule). Nothing here runs GFN2 or a gate; the records prove mechanics on test surfaces, not chemistry.
