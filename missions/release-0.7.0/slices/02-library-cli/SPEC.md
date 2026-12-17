---
id: OPR.0.7.0.2
slice: 02-library-cli
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add the library subcommand group to python -m eta_tsopt with validate and inspect over slice 01's functions, exiting 0 on success, 1 on a finding, 2 on a bad argument or unreadable table with no traceback, proven by test_cli_library.py."
depends_on: [OPR.0.7.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: router
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/cli.py, tests/unit/test_cli_library.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The library CLI group: validate and inspect

## Intent

Add a `library` subcommand group to `python -m eta_tsopt` with `library validate` and `library inspect`, thin wrappers over slice 01's `validate_library` and `inspect_reaction_priors` that print their lines and exit 0 on success, 1 on a finding, 2 on a bad argument or an unreadable table, with no traceback, proven by `tests/unit/test_cli_library.py`.

Mission `release-0.7.0` §5.5; finding F18 (mission §2.3). The sign-off subcommands and `--list-approved` are slice 04's.

## 1. The Confidence Mandate

**Score: 9/10.**
- `cli.py` at `5c833e9` already has the pattern: `_parser()` builds `route` and a `learned` group with sub-actions; `main(argv) -> int` dispatches; `__main__.py` calls `cli.main()`. This slice adds one group the same way.
- Exit codes follow v0.6.0 F17/R5 (0, 1, 2; argument and file errors on stderr, exit 2, no traceback).
- Below 10: the builder confirms that adding a group leaves `route` and `learned` help and behaviour unchanged (their tests are the check).

## Mini-requirements

1. **`library validate [--motifs PATH] [--cores PATH] [--categories]`** prints `validate_library(...).lines(categories=…)`, one per line, to stdout. Exit **0** when `ok`, **1** when any finding, **2** when the call raises one of slice 01's raise-list errors (`OSError`, `ValueError`): one stderr line `library validate: <message>`, no traceback.
2. **`library inspect --reactant R.xyz --product P.xyz [--motifs PATH] [--cores PATH] [--delta-e-eh E] [--max-level {1,2,3}]`** prints `PriorReport.lines()`. Exit **0** (a miss is not an error), **2** on a bad argument: a missing or unreadable file, a mismatched element sequence (`ValueError`), a non-finite `--delta-e-eh`; one stderr line, no traceback.
3. **No calculator, no write:** neither subcommand constructs a calculator or writes a file; a test runs both with a `tmp_path` cwd and asserts the directory is unchanged.
4. **`python -m eta_tsopt.library`** stays the miner (`library/__main__.py` untouched).
5. **The existing `route` and `learned` subcommands are unchanged** (their tests pass unmodified).
6. **`--help`** lists `library` with `validate` and `inspect`.

## 3. Implementation Plan (Task List)

- [x] Read `src/eta_tsopt/cli.py` (`_parser`, `main`, the `learned` group, the exit-2 helpers) and `tests/unit/test_cli.py`, `test_cli_exits.py`.
- [x] Add the `library` group, `_library_validate`, `_library_inspect`.
- [x] Write `tests/unit/test_cli_library.py` with `no_network` and `guard_home`.
- [x] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** change `route` or `learned` behaviour, arguments or output.
- **DO NOT** print a traceback for any argument or file error.
- **DO NOT** add `approve-*` or `--list-approved` here (slice 04).
- **DO NOT** edit `library/__main__.py`, `tools.py` (beyond nothing), or any audited module other than `cli.py` (and `__main__.py` only if dispatch needs it; it should not).

## Proof contract

- [ ] `tests/unit/test_cli_library.py::test_library_exit_codes` PASSED: `validate` on the shipped tables exits 0 and prints `VALIDATE counts organic=267`; `validate --motifs <synthetic bad table>` exits 1 with a `VALIDATE finding` line; `validate --motifs <missing file>` and `--motifs <not JSON>` exit 2 with one stderr line and no `Traceback`; `inspect` on `tests/data/diels_alder` R/P exits 0 with `PRIOR bond` lines; `inspect` with a product whose atom count differs from the reactant's exits 2.
- [ ] `::test_library_writes_nothing` PASSED (item 3).
- [ ] `::test_library_help` PASSED (item 6).
- [ ] The existing `tests/unit/test_cli.py` and `tests/unit/test_cli_exits.py` pass unchanged (`git diff --exit-code <start> -- tests/unit/test_cli.py tests/unit/test_cli_exits.py` exits 0).
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `src/eta_tsopt/cli.py`, `tests/unit/test_cli_library.py` and this slice's spec and proof files.

## Source material

- Mission §5.5, §2.3 F18; slice 01's `tools.py`.
- `src/eta_tsopt/cli.py`, `src/eta_tsopt/__main__.py`, `tests/unit/test_cli.py`, `tests/unit/test_cli_exits.py`.
- Lore: ADR-0059, ADR-0051 (exit-code conventions), ADR-0045.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.7.0.1 (01-library-validate-inspect): `validate_library`, `inspect_reaction_priors` and their report types.
