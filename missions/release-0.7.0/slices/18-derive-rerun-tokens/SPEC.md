---
id: OPR.0.7.0.18
slice: 18-derive-rerun-tokens
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-08 against scaffold (hyper_scope slice create)"
created: "2026-12-08"
intent: "Make tools/check_cores.py derive refuse a recorded command with no priors token (FAIL:priors_path), treat --out tokens as slice 06 treats priors tokens (derive and check require every one to name the record's artifact directory, FAIL:out_path; rerun strips them all and inserts one --out <work dir>), and add the missing check cases and non-vacuous derive tests, before any metal core is derived or rerun."
depends_on: [OPR.0.7.0.7]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [tools/check_cores.py, tests/unit/test_priors_snapshot.py, tests/unit/test_shipped_cores.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0061, ADR-0043, ADR-0049]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: `check_cores` derives only a run that named its snapshot and its own `--out`, and reruns write only to the work directory

## Intent

Close the two gaps that slice 06's audit left open in `tools/check_cores.py`, before any metal core is derived (slice 12) or rerun (mission §5.16 step 4). First, `derive` refuses a recorded command that carries no priors token (`FAIL:priors_path`), so `priors_sha256` is always the sha of the snapshot the run was told to read and never the shipped table's sha at derive time. Second, `--out` tokens are handled the way slice 06 item 2 handles priors tokens (argparse abbreviations and the `=` form included): `derive` and `check` require every out token to name the record's own artifact directory (`FAIL:out_path`), and `rerun` removes every out token and inserts exactly one `--out <work dir>`, so a rerun never writes to a path the record names. Add the two missing `check` cases (`./` and absolute) and make the derive tests non-vacuous under the new rule.

Mission `release-0.7.0` §2.4 R5, §5.6, §5.16 step 4; F1, F10-A (TJ's DA hard gate: `priors=same` is never claimed about bytes not read); ADR-0061 (unchanged: `rerun` still inserts the snapshot into a token-free v0.6.0 command such as the DA record's). Sources: slice 06's audit (row `qitem-20261208013924-8c21f6fb`, notes a and b, and its mutation 2) and slice 07's audit (row `qitem-20261208025821-87888865`, `test_derive_needs_the_shipped_snapshot`).

## 1. The Confidence Mandate

**Score: 9/10.**
- Measured at `c157b70`: `_derived_priors_sha256` holds the only token-free branch (`if not tokens: sha = _priors_sha256()`); `_rerun_one` holds the only `--out` handling (`"--out" not in command[:-1]` → `FAIL:command`, then `command.index("--out") + 1` replaced); `check`'s per-record chain ends with the `priors_path` test. All three changes are local to `tools/check_cores.py`.
- `route`'s parser (`cli.py` `_parser`) leaves `allow_abbrev` on and has no other option starting with `--o`, so `--o`, `--ou` and `--out` (space or `=` form) all reach `--out`, and argparse keeps the last one.
- Consumers grepped (all of `tests/`, `research/`, `src/`, `tools/`): `check_cores` is called only by `tests/unit/test_priors_snapshot.py`, `tests/unit/test_shipped_cores.py` and `research/cores/v0.6.0/build_table.py`. The `toy` fixture of `test_shipped_cores.py` derives a token-free command and must gain `--priors <its snapshot>` (item 5). The shipped DA record has no priors token and `--out research/cores/v0.6.0/diels_alder_c6_4plus2_v1`, which equals its `artifact_dir`, so it still passes `check` under items 1–3. No test asserts `FAIL:command` text; `FAIL:no_snapshot`, `FAIL:snapshot_sha` and `FAIL:priors_path` assertions keep their meaning.
- Below 10: the out-token scan treats an item as a token by its text alone (as slice 06 item 2 does for priors), so a value of another option that happens to start with `--o` would be read as a token; no recorded or planned command has one.

## Mini-requirements

1. **Token-free `derive` is refused.** In `derive`, the priors reasons (slice 06 item 4) become, in this order, each printing `DERIVE <id> FAIL:<reason>`, exit 1, no entry:
   - `priors_path` when the command has **no** priors token, or has a priors token that is not exactly `--priors` or `--priors=…`, has no value, or has a value different from another priors token's value;
   - `no_snapshot` when no file is at the priors tokens' value (for example `--priors research/priors/snapshots/<64 zeros>.json`);
   - `priors_path` when the value is not exactly `snapshot_path(<sha256 of that file's bytes>).as_posix()`.

   Otherwise `priors_sha256` is the sha256 of the value's file. The default "else the shipped file" is gone: `derive` never records the shipped table's sha. `_priors_sha256()` is no longer called by `derive` and stays in the module (tests read it). `check` and `rerun` are unchanged for a token-free record: it passes `check`'s `priors_path` test (slice 06 item 5), and `rerun` inserts its snapshot (ADR-0061). The shipped DA record is such a record and is not migrated.
2. **Out tokens.** In a command, an item is an *out token* when its text before the first `=` (all of it when there is no `=`) is at least 3 characters long and is `--out` or a prefix of it (`--o`, `--ou`, `--out`). Its value is the text after the first `=`, else the next item, and it has none when it is the space form and the last item. A command's out tokens are *own* for a directory text `D` when the command has at least one out token and every out token is exactly `--out <D>` or `--out=<D>`, compared as text. The scan is the one slice 06 item 2 uses for priors tokens; one helper parametrised by the option name may serve both.
3. **`derive` and `check` (`out_path`).**
   - `derive`: after the priors reasons, `DERIVE <id> FAIL:out_path` (exit 1, no entry) unless the command's out tokens are own for `Path(<--run>).as_posix()`, the `artifact_dir` that `derive` records.
   - `check`: for every `computed` record, after `priors_path` (which keeps precedence, as do the reasons before it), `CORE <id> FAIL:out_path` unless the record's `command` has out tokens that are own for `record["artifact_dir"]`.
4. **`rerun`.** After the two snapshot checks (unchanged), the command run is built from the record's command as follows:
   - remove every priors token and every out token (any spelling, any count) and, for a space-form token that has one, its value item;
   - `RERUN <id> … FAIL:command`, nothing run, when the result does not start with `python -m eta_tsopt`, or the record's command has no out token with a value;
   - otherwise insert `--priors <snapshot_path(record["priors_sha256"]).as_posix()>` and then `--out <work>/<template_id>` at the position where the record's first out token stood (the number of kept items before it), and replace `python` by `sys.executable` (today).

   For the DA record this argv is the same as today's. The rerun never writes to or reads from a path the record names. `rerun` does not add `out_path` (that is `check`'s); a record that fails it is still run, on its snapshot and into the work directory.
5. **Audited test edits (named):**
   - `tests/unit/test_shipped_cores.py`, the `toy` fixture: its spec's `command` becomes `["python", "-m", "eta_tsopt", "route", "--priors", snapshot.as_posix(), "--out", ARTIFACTS.as_posix()]` (`snapshot` is the fixture's own local). No other line of that file changes; every test in it passes, `test_rerun_stale_priors` included.
   - `tests/unit/test_priors_snapshot.py::test_derive_priors_path`: the case `([], None)` becomes `([], "priors_path")`; add the case `(["--priors", f"research/priors/snapshots/{'0' * 64}.json"], "no_snapshot")`; `_write_current_snapshot()` is called before `derive` in **every** case, so no case is refused for a missing shipped-table snapshot (a mutant that restores the shipped-sha default then derives exit 0 on `[]` and fails it); the expected sha of every passing case is `FIRST`.
   - `tests/unit/test_priors_snapshot.py::test_derive_needs_the_shipped_snapshot` is **replaced** by `test_derive_refuses_token_free` (its premise, a token-free derive that succeeds when the snapshot exists, no longer holds). With the current-sha snapshot written (`_write_current_snapshot()`), `derive` on the committed DA `template.json` (token-free) prints exactly `DERIVE diels_alder_c6_4plus2_v1 FAIL:priors_path`, exit 1; then, as its positive control in the same test, that template with `--priors <SNAPSHOT>` inserted after `route` derives with exit 0 and `priors_sha256 == FIRST`.
   - `tests/unit/test_priors_snapshot.py::test_check_priors_path`: add `[f"--priors=./{SNAPSHOT.as_posix()}"]` → `FAIL:priors_path`; `["--priors", f"./{SNAPSHOT.as_posix()}"]` → `FAIL:priors_path`; `--priors=<absolute path of the snapshot in the temp repo>` → `FAIL:priors_path`; and `--priors <that absolute path>` (space form) → `FAIL:home_path`, which `check`'s earlier home-path test gives any absolute command item. The absolute path is known only at run time: the parameter carries a placeholder (for example `{abs}`) that the test formats with `repo / SNAPSHOT`. The existing six cases stay.

   No other test in either file changes, except the new tests of item 6. The other `test_priors_snapshot.py` tests (`test_rerun_inserts_priors`, `test_rerun_replaces_other_priors`, `test_rerun_env_keeps_xtb`, `test_shipped_table_write_does_not_stale`, the snapshot and route tests) pass unchanged.
6. **New tests** (`tests/unit/test_priors_snapshot.py`, the file's existing `no_network` and `guard_home` marks, `tmp_path` only, `subprocess.run` patched in every rerun test, no GFN2 or xtb). A private helper that edits the DA record's command in place (beside `_write_command`) may serve them.
   - `test_derive_out_path`: on the DA template with `--priors <SNAPSHOT>` after `route` and `--run research/cores/v0.6.0/diels_alder_c6_4plus2_v1` (`D`): `--out D` replaced by `--ou D`, by `--o D`, by `--out ./D`, by `--out elsewhere`; `--ou elsewhere` appended after `--out D`; `--out=elsewhere` appended; and `--out D` removed → each `DERIVE <id> FAIL:out_path`, exit 1. `--out D` replaced by `--out=D` → exit 0.
   - `test_check_out_path`: on the `tmp_path` DA record: `--ou elsewhere`, `--o elsewhere` or `--out=elsewhere` appended after `--out D`, or `--out D` replaced by `--out elsewhere`, or removed → `CORE <id> FAIL:out_path`, exit 1; as shipped, or `--out D` replaced by `--out=D` → `ok`, exit 0.
   - `test_rerun_out_tokens`: on the DA record: `--ou elsewhere`, `--o elsewhere` or `--out=elsewhere` appended after `--out D`, or `--out D` replaced by `--out=D` → the run argv equals the DA command's run argv (`_expected` with `--priors <SNAPSHOT>` before `--out`): exactly one out token, `--out <work>/diels_alder_c6_4plus2_v1`, and no item equal to or containing `elsewhere`; the line reads `priors=same`.
   - `test_rerun_out_command`: a record whose command has no out token, or ends with a valueless `--out`, prints `RERUN <id> … FAIL:command`, exit 1, and nothing runs.
7. **Stated meaning,** in the module docstring and `derive`'s and `_rerun_one`'s docstrings: `derive` records only a run whose command named its own snapshot and its own artifact directory; a rerun reads only the record's snapshot and writes only under the work directory.

## 3. Implementation Plan (Task List)

- [x] Read `tools/check_cores.py` (`_priors_tokens`, `_canonical_priors`, `_without_priors`, `_derived_priors_sha256`, `_derive_entry`, `check`, `_rerun_one`), `tests/unit/test_priors_snapshot.py` and `tests/unit/test_shipped_cores.py` (`toy`).
- [x] Item 1 in `_derived_priors_sha256`; the out-token helper (item 2); `out_path` in `_derive_entry` and `check` (item 3); the strip-and-insert in `_rerun_one` (item 4); docstrings (item 7).
- [x] The named test edits (item 5) and the new tests (item 6).
- [x] Run `uv run python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` (expect `CORE diels_alder_c6_4plus2_v1 ok`, exit 0), the two targeted test files, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** write `src/eta_tsopt/library/data/` (either table) or `research/` (the snapshot, `research/cores/v0.6.0/`, `build_table.py`); the DA record is not migrated or re-derived. A re-derive of the DA template is now refused (`FAIL:priors_path`) by design; `build_table.py` is v0.6.0's one-off step and is not run.
- **DO NOT** edit `src/` (`cli.py`'s `route` parser included: its abbreviation handling stays, and items 2 and 4 cover it).
- **DO NOT** rewrite a record's `command` in `derive` or `check`: `derive` refuses, `check` fails, and only `rerun`'s run-time copy is changed.
- **DO NOT** make `check` fail a token-free record: the DA record's v0.6.0 command has none, and ADR-0061 keeps it valid.
- **DO NOT** edit `tests/unit/test_shipped_cores.py` beyond the `toy` fixture's `command`, or `tests/unit/test_priors_snapshot.py` beyond items 5 and 6.
- **DO NOT** run `rerun` for real or any GFN2/xtb job.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] `tests/unit/test_priors_snapshot.py::test_derive_refuses_token_free` PASSED (the refusal with the current-sha snapshot present, and the positive control with `--priors <SNAPSHOT>`).
- [ ] `::test_derive_priors_path` PASSED with `[]` → `FAIL:priors_path` and the canonical-shaped missing snapshot → `FAIL:no_snapshot`; `test_derive_needs_the_shipped_snapshot` no longer exists.
- [ ] `::test_check_priors_path` PASSED with the `./` (both forms), absolute `=` form (`FAIL:priors_path`) and absolute space form (`FAIL:home_path`) cases.
- [ ] `::test_derive_out_path`, `::test_check_out_path`, `::test_rerun_out_tokens`, `::test_rerun_out_command` PASSED.
- [ ] `test_priors_snapshot.py` and `test_shipped_cores.py` PASSED as wholes; `git diff <start> -- tests/unit/test_shipped_cores.py` changes only the `toy` fixture's `command` line(s).
- [ ] `uv run python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` prints `CORE diels_alder_c6_4plus2_v1 ok` and `CORES entries=1 computed=1 lit=0 gaps=3 failures=0`, exit 0.
- [ ] `git diff --exit-code <start> -- src/ research/` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `tools/check_cores.py`, `tests/unit/test_priors_snapshot.py`, `tests/unit/test_shipped_cores.py` and this slice's spec and proof files.

## Source material

- Mission §2.4 R3, R4, R5; §5.6; §5.16 step 4.
- Slice 06 (`missions/release-0.7.0/slices/06-priors-snapshot-pin/SPEC.md`, items 2, 4–6; audited, not edited) and its audit (row `qitem-20261208013924-8c21f6fb`); slice 07 item 6 and its audit (row `qitem-20261208025821-87888865`).
- `tools/check_cores.py`, `tests/unit/test_priors_snapshot.py`, `tests/unit/test_shipped_cores.py` (`toy`), `src/eta_tsopt/cli.py` (`_parser`, `route`).
- Lore: ADR-0061, ADR-0043, ADR-0049.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R5)

## Dependencies

- OPR.0.7.0.7 (07-metal-context-keys): its edits to `test_priors_snapshot.py` (`_write_current_snapshot`, the `([], …)` case) are the base items 5 and 6 edit. Builds on slice 06's audited rules.
- Must land before slice 12's first `check_cores.py derive` and before mission §5.16 step 4's `rerun`. It is built after slice 08 and before slice 09, which depends on it (slice 09 reads and imports from `tools/check_cores.py`, so it sees the final rules).
