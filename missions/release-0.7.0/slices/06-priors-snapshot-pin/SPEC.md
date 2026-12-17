---
id: OPR.0.7.0.6
slice: 06-priors-snapshot-pin
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Commit every priors table a GFN2 run reads as research/priors/snapshots/<sha256>.json, add route --priors, and make check_cores check the snapshot and rerun each computed core against it, so no write to the shipped motif table stales a core; add the US-007 test that a rerun keeps the caller's xtb setting."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: router
parent: eta_tsopt
hacf_touches: ["research/priors/snapshots/*.json", tools/check_cores.py, src/eta_tsopt/cli.py, tests/unit/test_shipped_cores.py, tests/unit/test_priors_snapshot.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0061, ADR-0043, ADR-0049]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Core reruns read a committed priors snapshot (`route --priors`)

## Intent

Make every computed core's rerun read the exact motif table its run read: commit that table as `research/priors/snapshots/<sha256>.json`, add `route --priors PATH`, and make `tools/check_cores.py` check the snapshot (present, bytes match the record's sha, and the record's command names no other priors path) and rerun the recorded command with its own `--priors` removed and `--priors <snapshot>` put in, so that the bytes a rerun reads are always the snapshot the record's `priors_sha256` names, and that no write to the shipped table (re-keys, panel priors, `comparisons`, approvals) ever stales a core. Add the US-007 test that a rerun keeps the caller's xtb setting.

Mission `release-0.7.0` §5.6; findings F1, F31 (moot), US-007, US-008; ADR-0061 (proposed to supersede ADR-0053). **Replan R1:** replaces the closed slice 03 (the footprint pin), which nothing built. **Replan R3:** a recorded command's own `--priors` is never trusted (items 2, 4–6); as first built, a command naming another path was rerun on that path while `check` and `priors=same` looked at the snapshot.

## 1. The Confidence Mandate

**Score: 9/10.**
- Measured by the red team (pass 2 §0 F1) and re-measured here: `UniversalTSRouter` already takes `priors: MotifTable | None` (`router/universal.py:201`) and loads the shipped file only when it is `None` (`:263-267`); the DA record's `priors_sha256` is `688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad`, which is `sha256sum src/eta_tsopt/library/data/motif_priors.json` at `f0f706a`; `pyproject.toml` ships only `src/eta_tsopt`, so `research/` is outside the wheel.
- `check_cores.py` reads the shipped sha in one place (`_priors_sha256`, used by `_derive_entry` and `_rerun_one`), so the change is local.
- Below 10: the builder confirms where `check`'s per-record loop is the right place for the snapshot checks without changing other `CORE` failure orders (R3: item 5 now fixes the order).
- R3 re-measured: `route`'s parser leaves argparse's `allow_abbrev` on (`cli.py` `_parser`), so `--pri X` and `--pri=X` reach `--priors`; item 2's priors token covers them.

## Mini-requirements

1. **The first snapshot:** `research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json`, a byte copy of `src/eta_tsopt/library/data/motif_priors.json` as of this slice's start (`cp`, then `sha256sum` must print the name). This slice writes no other snapshot and does not touch the shipped table.
2. **`SNAPSHOT_DIR: Final = Path("research/priors/snapshots")`** in `check_cores.py` (repo-relative, resolved against the current directory as the record paths already are) and `snapshot_path(sha) -> Path` = `SNAPSHOT_DIR / f"{sha}.json"`. **Priors tokens (R3):** in a command (a list of strings), an item is a *priors token* when its text before the first `=` (all of it when there is no `=`) is at least 3 characters long and is `--priors` or a prefix of it (`--p`, `--pr`, `--pri`, `--prio`, `--prior`, `--priors`), because `route`'s parser accepts argparse abbreviations. Its *value* is the text after the first `=` (the `=` form), else the next item (the space form), and it has no value when it is the space form and the last item. A priors token is *canonical* when it is exactly `--priors` with a value, or starts with `--priors=`, and the value is exactly the string `snapshot_path(sha).as_posix()` for the record's (or derived) sha: repo-relative, no `./`, no absolute path, compared as text.
3. **`route --priors PATH`** (`cli.py`, router node): optional; when given, `MotifTable.load(PATH)` is passed as `UniversalTSRouter(priors=…)`; an unreadable or invalid table is exit 2 with one stderr line (as `route`'s other file errors). Without the flag, `route`'s behaviour and output are unchanged.
4. **`derive` (R3):** a run spec's `command` either has no priors token or names the run's own snapshot. The reasons, checked in this order, each print `DERIVE <id> FAIL:<reason>`, exit 1, and print no entry:
   - `priors_path` when the command has a priors token that is not exactly `--priors` or `--priors=…`, has no value, or has a value different from another priors token's value;
   - `no_snapshot` when the command has priors tokens and no file is at their value, or has none and `snapshot_path(<sha256 of the shipped file>)` does not exist;
   - `priors_path` when the command has priors tokens and their value is not exactly `snapshot_path(<sha256 of that file's bytes>).as_posix()`. The shipped table's path, a copy of the snapshot anywhere else, `./research/…` and an absolute path are all refused.

   Otherwise `priors_sha256` is the sha256 of the value's file, or of the shipped file when the command has no priors token (today's behaviour). The existing reasons (`no_result`, the verdict, `imag_freq`, `core_symbols`) keep their place before these.
5. **`check`:** for every `computed` record, after the existing `_check_computed` reasons (which keep precedence), in this order: `CORE <id> FAIL:no_snapshot` when `snapshot_path(record["priors_sha256"])` is absent; `CORE <id> FAIL:snapshot_sha` when its bytes do not hash to that sha; and (R3) `CORE <id> FAIL:priors_path` when the record's `command` has any priors token that is not canonical (item 2) for `record["priors_sha256"]`. A command with no priors token passes this check (the DA record's v0.6.0 command has none).
6. **`rerun`:** the two snapshot checks first (`RERUN <id> priors=missing … FAIL:no_snapshot` / `priors=mismatch … FAIL:snapshot_sha`, nothing run, no work subdirectory made). Otherwise `priors=same`, and (R3) the command run is built from the record's as follows: remove every priors token (item 2, any spelling, any count) and, for a space-form token that has one, its value item; then the existing `FAIL:command` check (`python -m eta_tsopt` and a non-final `--out`) runs on the result; then `--out`'s value is replaced by the work directory (today) and exactly one `--priors <snapshot_path(record["priors_sha256"]).as_posix()>` is inserted immediately before `--out`. The rerun never reads a path the record names; `priors=same` is therefore true of the bytes it reads. `rerun` does not add `priors_path` (that is `check`'s); a record that fails it is still run, on its snapshot. The comparison against the current shipped file's sha is removed (`_priors_sha256` stays for `derive`'s default).
7. **Stated meaning** in `rerun`'s docstring and the module docstring: a rerun proves the record is reproducible on the table its run read; it does not show that the current shipped table re-finds the core (ADR-0043's "same priors sha").
8. **US-007:** a unit test patches `check_cores.subprocess.run` and asserts that `rerun` calls it with `env` holding the caller's `ETA_TSOPT_XTB` (set by `monkeypatch.setenv`) and the record's `OMP_NUM_THREADS=1`, and with the record's command except `sys.executable` for `python`, the work directory for `--out`'s value, and `--priors <snapshot path>` before `--out`.
9. **Audited test edits (named, `tests/unit/test_shipped_cores.py`):** the `toy` fixture (line ~152) also copies the shipped motif table to `tmp_path / research/priors/snapshots/<sha>.json` so its records' snapshot exists under its `chdir`; `test_rerun_stale_priors` (line ~295) keeps its wrong `priors_sha256 = "b" * 64` and now asserts `FAIL:no_snapshot` and that nothing ran. No other line of that file changes.
10. **New tests** (`tests/unit/test_priors_snapshot.py`, `no_network`, `guard_home`, writes only to `tmp_path`): items 1–6, 8. R3: each of items 4, 5 and 6 is tested with a command naming another priors path in the space form (`--priors P`), the `=` form (`--priors=P`) and an abbreviation (`--pri P`); `subprocess.run` is patched in every rerun test, and no GFN2 or xtb job runs.

## 3. Implementation Plan (Task List)

- [x] Read `tools/check_cores.py` (`_priors_sha256`, `_derive_entry`, `check`, `_rerun_one`, `rerun`), `tests/unit/test_shipped_cores.py` (`toy`, the rerun tests), `src/eta_tsopt/cli.py` (`route`), `router/universal.py:195-270`.
- [x] Copy the snapshot (item 1); check its sha.
- [x] Add `route --priors`; add the snapshot checks and the insertion to `check_cores.py`.
- [x] Edit the `toy` fixture and `test_rerun_stale_priors` (item 9).
- [x] Write `tests/unit/test_priors_snapshot.py`.
- [x] Run `uv run python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` (expect `CORE diels_alder_c6_4plus2_v1 ok`), the targeted tests, then the oracle once.
- [x] R3: add the priors-token helper (item 2), `derive`'s and `check`'s `priors_path` (items 4, 5) and `rerun`'s remove-and-insert (item 6); replace `test_derive_records_the_table_read` and edit `test_rerun_inserts_priors`; add the R3 tests of the proof contract; rerun the targeted tests, the shipped-table `check`, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** write `src/eta_tsopt/library/data/motif_priors.json` or `conserved_cores.json`; the DA record is not migrated (its `priors_sha256` already names the first snapshot).
- **DO NOT** run `rerun` or any GFN2 job in this slice.
- **DO NOT** edit `universal.py`, `seed.py`, `cores.py` or `schema.py`.
- **DO NOT** edit `tests/unit/test_shipped_cores.py` beyond item 9.
- **DO NOT** add a footprint field or any whole-table comparison.
- **DO NOT** write an absolute or home path into the snapshot or a record.
- **DO NOT** change `route`'s argument parsing beyond adding `--priors` (its abbreviation handling stays; item 2 covers it), and **DO NOT** rewrite a record's `command` in `derive` or `check`: `derive` refuses, `check` fails, and only `rerun`'s run-time copy is changed.

## Proof contract

- [ ] `tests/unit/test_priors_snapshot.py::test_snapshot_first_is_da_table` PASSED: the committed snapshot's sha256 equals its file name and the DA record's `priors_sha256`.
- [ ] `::test_snapshot_missing_fails` PASSED: `check` and `rerun` on a record naming an absent snapshot print `FAIL:no_snapshot`; `rerun` makes no work subdirectory.
- [ ] `::test_snapshot_sha_mismatch_fails` PASSED: a snapshot file whose bytes were changed gives `FAIL:snapshot_sha` in both.
- [ ] `::test_rerun_inserts_priors` PASSED: with `subprocess.run` patched, the DA record's command gains `--priors research/priors/snapshots/688ac00e….json` before `--out`; a record whose command already has `--priors <its snapshot path>` is run with that one token, not two.
- [ ] `::test_rerun_replaces_other_priors` PASSED (R3, item 6): with `subprocess.run` patched and the record's snapshot present, a record whose command names another path P (the shipped table's path) as `--priors P`, as `--priors=P`, as `--pri P`, and as two tokens at once is run with an argv that holds exactly one priors token, `--priors research/priors/snapshots/<record sha>.json` immediately before `--out`, and no item equal to P or starting with `--priors=`; the line reads `priors=same`.
- [ ] `::test_derive_priors_path` PASSED (R3, item 4): with the snapshot present, `derive` on a run spec whose command has `--priors P` or `--priors=P` (P the shipped table's path), `--pri <snapshot path>`, a final valueless `--priors`, or two different `--priors` values prints `DERIVE <id> FAIL:priors_path`, exit 1, and no entry; `--priors <snapshot path>` and `--priors=<snapshot path>` derive (exit 0) with `priors_sha256` = the snapshot's sha; a `--priors` naming a missing file prints `FAIL:no_snapshot`. (It replaces the first build's `test_derive_records_the_table_read`, which recorded the sha of a non-snapshot path.)
- [ ] `::test_check_priors_path` PASSED (R3, item 5): `check` on a `tmp_path` copy of the DA record (snapshot and artifacts present) whose command is given `--priors P`, `--priors=P` (P the shipped table's path) or `--pri <snapshot path>` prints `CORE <id> FAIL:priors_path`, exit 1; given `--priors <its snapshot path>` or no priors token it prints `ok`.
- [ ] `::test_rerun_env_keeps_xtb` PASSED (item 8).
- [ ] `::test_route_priors_flag` PASSED: `route --priors <tmp table>` passes that table to the router (patched `UniversalTSRouter` records the `priors` argument); a bad `--priors` path exits 2 with one stderr line; without the flag `priors` is `None`.
- [ ] `::test_shipped_table_write_does_not_stale` PASSED: after a `tmp_path` copy of the shipped table is changed, `check` on a `tmp_path` copy of the DA record (with its snapshot present) still prints `ok`.
- [ ] `tests/unit/test_shipped_cores.py::test_rerun_stale_priors` PASSED (edited); every other test in that file passes unchanged.
- [ ] `uv run python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json` prints `CORE diels_alder_c6_4plus2_v1 ok` and `CORES entries=1 computed=1 lit=0 gaps=3 failures=0`, exit 0.
- [ ] `git diff --exit-code <start> -- src/eta_tsopt/library/data/` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json`, `tools/check_cores.py`, `src/eta_tsopt/cli.py`, `tests/unit/test_shipped_cores.py`, `tests/unit/test_priors_snapshot.py` and this slice's spec and proof files.

## Source material

- Mission §2.3 F1, §5.6, §5.16 step 4; red team pass 2 §0 F1 (conditions a–c).
- `tools/check_cores.py`, `tests/unit/test_shipped_cores.py`, `src/eta_tsopt/cli.py`, `src/eta_tsopt/router/universal.py:195-270`.
- Lore: ADR-0061 (this decision), ADR-0043, ADR-0049.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1)
- recompiled (R3): items 2, 4–6 and 10 and the proof contract; the first build (`33a59a8`) is reworked to them.

## Dependencies

- None. It builds on audited v0.6.0 code. It must land before slice 07, the first write to the shipped motif table.
