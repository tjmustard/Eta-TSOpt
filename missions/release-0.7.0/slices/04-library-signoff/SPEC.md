---
id: OPR.0.7.0.4
slice: 04-library-signoff
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add TJ's sign-off tools approve_motif and approve_template under his Q4-B answer (reviewer defaults to tjmustard and maps to by TJ, row and commit required, a package table refused unless an explicit checkout mode names it inside a git working tree, byte-deterministic writes), their CLI subcommands and validate --list-approved, and four guard tests that detect any call, CLI use or approved-record literal outside the tools' own tmp_path tests, with the audited no-approved-entry tests left unchanged."
depends_on: [OPR.0.7.0.1, OPR.0.7.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/tools.py, src/eta_tsopt/library/__init__.py, src/eta_tsopt/cli.py, tests/unit/test_library_tools.py, tests/unit/test_cli_library.py, tests/unit/test_approve_guards.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0065, ADR-0037, ADR-0059]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: TJ's sign-off tools (Q4-B) and their guards

## Intent

Add `approve_motif` and `approve_template` to `src/eta_tsopt/library/tools.py` as TJ answered Q4 ("B: default 'tjmustard'"): `reviewer` defaults to `"tjmustard"` and writes the schema's existing `{"scheme": "approved", "by": "TJ", "commit", "row"}` record; `row` and `commit` are required; a path that is the installed package's table is refused unless an explicit checkout mode names it inside a git working tree; writes are byte-deterministic. Add the CLI subcommands, `library validate --list-approved`, and `tests/unit/test_approve_guards.py`, four guards that detect any call, CLI use or `approved` record literal outside the tools' own `tmp_path` tests. The audited "no shipped entry is approved" tests are **not** edited.

Mission `release-0.7.0` §5.5, §5.7, §5.16 step 6; findings F6, F18, F24; TJ Q2 and Q4 (row `qitem-20261207225731-3a0a5ae6`). **Replan R1:** recompiled from batch 1's Q4-A version (no default, two audited tests changed) to Q4-B with every guard of F24 kept.

## 1. The Confidence Mandate

**Score: 9/10.**
- TJ's words fix the behaviour: "B: default 'tjmustard'", mapped to `"by": "TJ"`; "no seat, test or script may call approve_motif, and approval stays TJ's alone"; "Keep the guard tests that check no code path or test calls it"; "Still record `row` and `commit`"; and Q2, "Every value stays `approved=false`".
- Every piece reuses existing code read at `5c833e9`: the `approved` record (`schema.py` `_REQUIRED["approved"]`, `by` must be `"TJ"`; `cores.py` the same), `overlay._locked` / `overlay._write`, `MotifTable.load`/`to_json`, `CoreTable.load`/`to_json`.
- The one exemption to "no test calls it" is the tools' own unit tests on `tmp_path` copies (item 9), as the draft (US-003) and the red team (F24) read TJ's words; nothing else may call them, and the guards enforce that by detection.
- Below 10: the guards detect; they cannot prevent a determined edit (stated, F24). That is the stated limit, not an open question.

## Mini-requirements

1. **Signatures:** `approve_motif(table_path, motif_key, *, reviewer="tjmustard", row, commit, in_checkout=False) -> SignOffOutcome` and `approve_template(table_path, template_id, *, reviewer="tjmustard", row, commit, in_checkout=False) -> SignOffOutcome`. `row` and `commit` are keyword-only with **no default**.
2. **The reviewer mapping:** `REVIEWERS: Final = MappingProxyType({"tjmustard": "TJ"})`. The record written is `json.dumps({"scheme": "approved", "by": REVIEWERS[reviewer], "commit": commit, "row": row}, sort_keys=True)`, appended to the entry's `provenance`, with `approved=True`. Any reviewer not in `REVIEWERS` is refused `bad_reviewer` (no schema change: the schema accepts only `"TJ"`).
3. **`commit` means** the 40-hex HEAD the approval is made on top of (`git rev-parse HEAD` when TJ runs it); a record cannot name the commit that contains it. The release checks it is an ancestor of HEAD (mission §5.16 step 6).
4. **Path rule (F24c, kept from batch 1), checked before reading:** the installed package tables are `Path(eta_tsopt.__file__).parent / "library" / "data" / "motif_priors.json"` and `… / "conserved_cores.json"`. If `table_path` exists and `os.path.samefile(table_path, <either>)`: raise `ValueError("package table: …")` **unless** `in_checkout` is true **and** `git -C <table's parent> rev-parse --show-toplevel` exits 0 **and** `Path(table_path).resolve() == Path(<toplevel>) / "src/eta_tsopt/library/data" / <file name>`. `samefile` catches hard links and symlinks.
5. **Content refusals** (nothing written; `SignOffOutcome(status="refused:<reason>")`): `missing_key`, `already_approved`, `synthetic` (the entry has a `synthetic` record), `uncited` (no citing record: `lit`, `mined` or `computed` for motifs, `computed`/`lit` for cores), `bad_row` (not `^qitem-[0-9]{14}-[0-9a-f]{8,}$`), `bad_commit` (not `^[0-9a-f]{40}$`), `bad_reviewer`.
6. **The write:** under `overlay._locked(table_path)`: load with the table's own loader (`MotifTable.load(path, allow_synthetic=True)` / `CoreTable.load(path, allow_synthetic=True)`, so synthetic test tables load and item 5 refuses them), replace the one entry, write `to_json()` through `overlay._write`. Success: `SignOffOutcome(status="approved", key=…)`. (Slice 11 adds `comparisons` to the table and a test that an approval keeps them.)
7. **Bytes:** after a sign-off, the file equals the original with only that entry's `approved` and `provenance` changed (compare the parsed JSON of every other entry, and the bytes against a re-dump of the original with that one entry patched).
8. **CLI** (`cli.py`'s `library` group): `library approve-motif TABLE KEY --row ROW --commit SHA [--reviewer tjmustard] [--in-checkout]` and `library approve-template TABLE ID --row ROW --commit SHA [--reviewer tjmustard] [--in-checkout]`. Prints `APPROVED <motif|core> <key> by=TJ row=<row> commit=<sha>`, exit 0; `REFUSED <reason>`, exit **1**, on a content refusal; exit **2** with one stderr line on a package path (item 4), a missing file or another bad argument (F18). No traceback.
9. **`library validate --list-approved`**: after the `VALIDATE` lines, one `APPROVED motif <key> row=<row> commit=<sha>` / `APPROVED core <id> row=<row> commit=<sha>` per signed-off entry (sorted), or `APPROVED none`. It does not change the exit code.
10. **The guards (F24a, `tests/unit/test_approve_guards.py`, with `no_network` and `guard_home`; files listed by `git ls-files` from the repo root, read-only):**
    - (a) `test_guard_ast_all_tracked`: parse **every tracked `.py`** (not only `src/`, `tools/`, `tests/`: also `research/**` and `.agents/**` scripts) with `ast`; fail on any `Name`, `Attribute` or `alias` named `approve_motif`/`approve_template`, and on any string constant equal to either name (catches `getattr`/`importlib`), outside: `src/eta_tsopt/library/tools.py` (definitions), `src/eta_tsopt/library/__init__.py` (export), `src/eta_tsopt/cli.py` (the handler), `tests/unit/test_library_tools.py`, `tests/unit/test_cli_library.py` and this guard file. The failure names file and line.
    - (b) `test_guard_cli_strings`: every tracked file outside `docs/`, `missions/`, `spec/`, `lore/` and `*.md`, read as text (skip files that are not UTF-8), must not contain `approve-motif` or `approve-template` outside `cli.py`, the two test files and this guard file (catches a subprocess or `cli.main([...])` call).
    - (c) `test_guard_record_literals`: for every tracked `.py`, count the matches of the regex `["']scheme["']\s*:\s*["']approved["']` in the file's text (`len(re.findall(...))`). Files exempt whole: `src/eta_tsopt/library/schema.py`, `cores.py`, `tools.py`, the two test files and this guard file. Every other file fails on any match, except the pre-existing negative and synthetic fixtures, which are pinned by **exact (file, match count)** [replan R2, lead ruling A]: `RECORD_LITERAL_PINS: Final = MappingProxyType({"tests/unit/test_core_schema.py": 2, "tests/unit/test_motif_lookup.py": 1, "tests/unit/test_shipped_priors.py": 1})` (today's lines: `test_core_schema.py:23` and `:169`, `test_motif_lookup.py:15`, `test_shipped_priors.py:289`). A pinned file fails when its count differs from its pin, so a new literal in it is still caught (and a removed one makes the pin stale, which is a spec change, not an edit to the pin). The pinned files are not exempt whole, and their literals are not edited. The failure names the file, the pinned and found counts, and the line of every match. (Catches writing the record without calling the tool.)
    - (d) `test_guard_checkout_flag`: in `tests/unit/test_library_tools.py` and `tests/unit/test_cli_library.py`, `in_checkout=True` and `--in-checkout` appear only inside a function named `test_signoff_checkout_mode` / `test_signoff_cli_checkout_mode` (AST: the enclosing `FunctionDef`).
    - Each guard's docstring says: **detection, not prevention**. Each is self-tested on a synthetic file list (a fake offender in `tmp_path` is caught) so a guard that finds nothing is not a guard that cannot find anything. Guard (c)'s self-test also writes, in `tmp_path`, a file at the relative path `tests/unit/test_core_schema.py` holding **three** literals and shows it is reported with its file and the line of each match; holding exactly two, it is not reported; and an unpinned file holding one literal is reported.
11. **The audited tests stay (F24d):** `tests/unit/test_shipped_priors.py:81-82` (`"approved" not in schemes`, `entry.approved is False`) and `tests/unit/test_shipped_cores.py:83` (`template.approved is False`) are **not edited**. TJ's Q2 keeps every shipped value `approved=false`; TJ's own approval commit, later, changes them.
12. **Exports:** `approve_motif`, `approve_template`, `SignOffOutcome`, `REVIEWERS` in `library/__init__.py`.

## 3. Implementation Plan (Task List)

- [x] Read `overlay.py` (`_locked`, `_write`, `_inside_package`), `schema.py` (`approved` record, `MotifTable.load/to_json`), `cores.py` (the same), slice 01's `tools.py`, slice 02's CLI group.
- [x] Add the two functions, `REVIEWERS` and `SignOffOutcome` to `tools.py`; the CLI subcommands; `--list-approved`.
- [x] Write the sign-off tests in `tests/unit/test_library_tools.py` and `tests/unit/test_cli_library.py`; the checkout-mode tests build a temporary git repository in `tmp_path` (`git init`, the `src/eta_tsopt/library/data/` layout, a copy of the shipped table, the package-table path monkeypatched there) and never touch the real package file.
- [x] Write `tests/unit/test_approve_guards.py` (item 10) with its self-tests.
- [x] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** run either tool, from code, test or shell, on the real `src/eta_tsopt/library/data/*.json`; tests use `tmp_path` copies only.
- **DO NOT** edit `tests/unit/test_shipped_priors.py` or `tests/unit/test_shipped_cores.py` (F24d).
- **DO NOT** edit `tests/unit/test_core_schema.py` or `tests/unit/test_motif_lookup.py`, and **DO NOT** exempt them or `test_shipped_priors.py` whole from guard (c); they are pinned by count (item 10(c), R2).
- **DO NOT** set `approved=True` anywhere except through item 6 on a `tmp_path` table in tests.
- **DO NOT** accept any reviewer other than `"tjmustard"`; **DO NOT** let `row` or `commit` default.
- **DO NOT** edit `overlay.py`, `schema.py` or `cores.py`; import the helpers.
- **DO NOT** make `--list-approved` change validate's exit code.
- **DO NOT** describe the guards as preventing a call; they detect one.

## Proof contract

- [ ] `tests/unit/test_library_tools.py::test_signoff_refusals` PASSED: each item-5 reason on a `tmp_path` table, file bytes unchanged after each.
- [ ] `::test_signoff_reviewer_mapping` PASSED: the default writes `"by": "TJ"` with the given `row` and `commit`; `reviewer="someone"` gives `refused:bad_reviewer` and no write; calling without `row` or `commit` is a `TypeError`.
- [ ] `::test_signoff_package_path_refused` PASSED: a symlink and a hard link (in `tmp_path`) to the installed package's motif table both raise `ValueError`, and the package file's bytes and mtime are unchanged.
- [ ] `::test_signoff_checkout_mode` PASSED: in a temporary git repository with the `src/eta_tsopt/library/data/` layout, `in_checkout=True` is required for a path `samefile` to the (monkeypatched) package table there, and succeeds with it.
- [ ] `::test_signoff_bytes_untouched` PASSED (item 7), for a motif and a core table.
- [ ] `tests/unit/test_cli_library.py::test_signoff_cli_exits` PASSED: 0 with the `APPROVED … by=TJ` line; 1 with `REFUSED already_approved` and with `REFUSED bad_reviewer`; 2 on a package path and on a missing file; no `Traceback` in stderr.
- [ ] `::test_signoff_cli_checkout_mode` PASSED (the CLI's `--in-checkout`, in a temporary git repository).
- [ ] `::test_validate_list_approved` PASSED: `APPROVED none` on the shipped tables; one `APPROVED motif …` line on a signed-off `tmp_path` table.
- [ ] `tests/unit/test_approve_guards.py::test_guard_ast_all_tracked`, `::test_guard_cli_strings`, `::test_guard_record_literals`, `::test_guard_checkout_flag` PASSED on the repository, and each guard's self-test PASSED (a planted offender in `tmp_path` is reported with its file and line); guard (c)'s self-test shows a third literal in a `tmp_path` `tests/unit/test_core_schema.py` is reported and that file at its pinned count of two is not.
- [ ] `git diff --exit-code <start> -- src/eta_tsopt/library/data/ tests/unit/test_shipped_priors.py tests/unit/test_shipped_cores.py tests/unit/test_core_schema.py tests/unit/test_motif_lookup.py` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `src/eta_tsopt/library/tools.py`, `src/eta_tsopt/library/__init__.py`, `src/eta_tsopt/cli.py`, `tests/unit/test_library_tools.py`, `tests/unit/test_cli_library.py`, `tests/unit/test_approve_guards.py` and this slice's spec and proof files.

## Source material

- Mission §2.1 (Q2, Q4), §2.3 F6, F18, F24, §5.5, §5.7, §5.16 step 6.
- `src/eta_tsopt/library/overlay.py`, `schema.py`, `cores.py`, `cli.py`; `tests/unit/test_shipped_priors.py`, `tests/unit/test_shipped_cores.py` (read, not edited).
- TJ's answer row `qitem-20261207225731-3a0a5ae6` (Q4-B, Q2-C).
- Lore: ADR-0065 (this decision; proposed to supersede ADR-0057), ADR-0037, ADR-0059.

## Intent visual

N/A (non-visual slice).

## Status

- compiled; recompiled R1 (2026-12-07); replanned R2 (2026-12-08): guard (c) pins the pre-existing record literals by file and count

## Dependencies

- OPR.0.7.0.1 (01-library-validate-inspect): `tools.py` and its exports.
- OPR.0.7.0.2 (02-library-cli): the `library` CLI group.
