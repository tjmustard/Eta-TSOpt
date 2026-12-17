---
id: OPR.0.7.0.28
slice: 28-r18-snapshot-local
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Move the pre-v0.7.0 priors snapshot (688ac00e...a2ad.json) out of the repository into the local-only held-out root under priors/, read it everywhere through one sha256-checked resolver while every record keeps its logical name, skip the unit tests that need it and FAIL the release tools when it is absent, extend the mission push guard to its path, record it in docs/LICENSING.md, point the Kubelka cap at TJ's confirmation, and fold in eta 4155601 -> a47e3fd"
depends_on: [OPR.0.7.0.26, OPR.0.7.0.11]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/snapshots.py, src/eta_tsopt/library/sources.py, src/eta_tsopt/library/data/sources.json, tools/check_cores.py, tools/check_priors.py, research/cores/v0.7.0/tools/run_metal.py, research/priors/own/write_r15_entries.py, "research/priors/snapshots/**", ".gitignore", docs/LICENSING.md, tests/data/heldout/ru/SOURCES.md, "tests/unit/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: R18 the priors snapshot moves to the local-only root, the push guard covers it, and the Kubelka cap cites TJ's confirmation

## Intent

TJ's answer on the old priors snapshot, carried out without rewriting history.

- **TJ, verbatim** (advisor row `qitem-20261209220440-3ce3f1ac`): snapshot **"C: move out of repo"** (the option read: "keep it in a local-only root (like the Ru held-outs). Fits your data-guard rule; the DA rerun record still works locally."); Kubelka cap **"A: confirm 2 (Rec)"**.
- **The lead's rulings** (stage row `qitem-20261209220541-19bbbb0d`): no local history rewrite; the advisor's DO 2 is met by **extending mission §5.16 step 7's push guard** to the snapshot; one local-only root and one sha256 check; absent skips where slice 20's rule allows a skip and FAILs where the release needs the file.
- **This slice** moves `research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json` (**`<S>`** below; sha256 = its stem) to `<root>/priors/<S>.json`, gives every reader one resolver, keeps every record's text unchanged, extends the push guard, records it in `docs/LICENSING.md`, and points the Kubelka cap at TJ's confirmation.

Mission `release-0.7.0` §2.4 R18, §5.6, §5.16 steps 1, 4 and 7, §5.21; slice 20 (`20-ru-heldout-local`, the model); slices 06, 25 and 26, whose code this slice adapts.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Fixed in advance:** the root and layout; the resolver's names and results; the logical name every record keeps; which readers skip and which FAIL; the guard lines; the ledger value; the doc text's content.
- **Measured by the resolver at `50bffd7` (read-only, except one reversible experiment):**
  - **Readers of the file** (`grep -rn "snapshots\|688ac00e"` over `src tools tests research`): `tools/check_cores.py` (`SNAPSHOT_DIR`, `snapshot_path`, `_snapshot_failure`, `_derived_priors_sha256`, `_rerun_one`), `tools/check_priors.py:56,202` (the `computed_ts` snapshot check), `src/eta_tsopt/library/sources.py:396` (`_snapshot_path`, read by `steering_dois` and `panel_steering_dois`, so by `derive_source_records`, `tools/backfill_sources.py` and `tools/merge_priors.py`), `research/cores/v0.7.0/tools/run_metal.py:27-28`, `research/priors/own/write_r15_entries.py:51,241`, and the tests below. The shipped `library validate` does not read it (`grep` of `src/`: only the `snapshot` **field** in `schema.py`).
  - **The experiment:** with `<S>` moved aside, `uv run --frozen pytest tests/unit -q` gave `6 failed, 1604 passed, 54 errors`: failed `test_library_tools.py::test_validate_counts_context`, `test_priors_snapshot.py::test_snapshot_first_is_da_table`, `::test_route_priors_flag`, `test_shipped_cores.py::test_shipped_cores_table`, `test_sources.py::test_old_tables_load`, `::test_shipped_sources_derived`; the 54 errors are all `test_priors_snapshot.py` fixtures (they copy `ROOT / SNAPSHOT` into a tmp repo). The file was put back; `sha256sum` matched and `git status` was clean.
  - **The bytes are already public.** `git hash-object <S>` is `f31819a5674d595f12d7cbb81542953b978ffb12`, the blob of `src/eta_tsopt/library/data/motif_priors.json` on `origin/main` (`5c833e9`, added `f053e43`). The **path** is not public: `git rev-list --objects origin/main | grep -c research/priors/snapshots` is 0, and no remote branch or tag contains `33a59a8`.
  - **Consequence for the guard:** a blob line over the full `<ref>` prints `f31819a…` on every ref, `origin/main` included, and could only pass by rewriting published history, which is forbidden. The blob line is therefore scoped to `origin/main..<ref>`, where `rev-list` drops objects reachable from `origin/main`; for this blob it can never fire. **The path line is the operative guard.** The advisor's DO 3 ("no pushed ref reaches a blob with those numbers") cannot be met by any ref while `origin/main` holds the v0.6 table; the lead has put that fact to TJ (row `qitem-20261209220512-c1cc91ad2fa900ba`).
- **Below 10:** the test rewrites in item 4 are mechanical but touch about 60 test cases; the exact helper shape is the builder's.

## Mini-requirements

**Words used below:**
- **`<S>`:** `688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad`.
- **the root:** slice 20's held-out root, the same rule: `ETA_TSOPT_HELDOUT_DIR` when set and non-empty (`Path(value).expanduser()`), else `Path.home() / ".hacf" / "ts-hacf" / "heldout"`. **Why one root, not a sibling:** one variable to set on another machine, one directory to back up and one rule to test. The priors sit under `priors/`, apart from slice 20's `ru/`.
- **the logical name:** `research/priors/snapshots/<sha>.json`, the string the five metal `H/run.json` files (`snapshot`, `route_command`) and slice 26's SN2 record command already hold; the shipped DA core names its snapshot by `priors_sha256` only (its `command` has no `--priors`; `rerun` inserts it). **It stays a name, not a location:** no record, shipped table or audited run file changes.

0. **No edit:** `src/eta_tsopt/library/data/motif_priors.json`, `conserved_cores.json`, every `research/cores/**/run.json`, `research/cores/v0.7.0/tools/ru_heldout.py`, `lore/ADRs/*`, any other slice's `SPEC.md`.

1. **The resolver, `src/eta_tsopt/library/snapshots.py`** (new; in `src/` because `sources.py` needs it):
   - `ENV = "ETA_TSOPT_HELDOUT_DIR"`; `local_root() -> Path`, the root rule above, read at call time;
   - `LOGICAL_DIR = "research/priors/snapshots"`; `logical_name(sha) -> str` returns `f"{LOGICAL_DIR}/{sha}.json"`;
   - `snapshot_file(sha, root=None) -> Path` returns `<root>/priors/<sha>.json`;
   - `snapshot_status(sha, root=None) -> str` returns `ok`, `ABSENT` or `FAIL:sha256` (the sha256 of the bytes against `sha`);
   - `require_snapshot(sha, root=None) -> Path` returns the file when `ok`, raises `SnapshotAbsent(FileNotFoundError)` or `SnapshotMismatch(ValueError)`, each message naming `<root>/priors/<sha>.json` as `<root>/priors/…` and `docs/LICENSING.md`. No absolute path in a message string written by the module.
   - The module docstring states: local-only, the root rule, the logical name, and that absence is the caller's to judge (item 3).

2. **The readers use it:**
   - **`tools/check_cores.py`:** `_canonical_priors` and `_derived_priors_sha256` compare against `logical_name(sha)` (unchanged meaning); `_snapshot_failure` reads `snapshot_status` (`ABSENT` → `no_snapshot`, `FAIL:sha256` → `snapshot_sha`: the existing reason strings); `_rerun_one` **executes** with `--priors <snapshot_file(sha)>` and **prints and writes** the logical name wherever it records a command today. Every `CORE`, `CORES` and `RERUN` line format is unchanged. The module docstring's "committed as `research/priors/snapshots/<sha256>.json`" becomes the local-only rule.
   - **`tools/check_priors.py`:** the `computed_ts` check reads `snapshot_status(rec["snapshot"])`; `FAIL:no_snapshot` and `FAIL:snapshot_sha` unchanged. `_SNAPSHOTS` goes.
   - **`src/eta_tsopt/library/sources.py`:** `_snapshot_path` returns `snapshot_file(pinned)`; the `repo_root` arguments keep their other uses. Docstrings that say where the snapshot sits follow.
   - **`research/cores/v0.7.0/tools/run_metal.py`:** `SNAPSHOT` and the recorded commands keep the logical name; the **actual** route command (the existing recorded/actual split) carries `snapshot_file(PRE_V070_SNAPSHOT)`, and a run refuses to start (before any `run.json` is written) unless `snapshot_status` is `ok`.
   - **`research/priors/own/write_r15_entries.py`:** reads through `require_snapshot`; the recorded command at line 87 keeps the logical name.

3. **Absent and mismatched, decided:**
   - **Unit tests that need the bytes skip** when `ABSENT`, with a reason containing `docs/LICENSING.md` and `ETA_TSOPT_HELDOUT_DIR`; **a mismatch fails**, never skips (slice 20's rule). They are exactly: `test_library_tools.py::test_validate_counts_context`, `test_priors_snapshot.py::test_snapshot_first_is_da_table`, `::test_route_priors_flag`, every `test_priors_snapshot.py` test whose fixture uses the real bytes, `test_shipped_cores.py::test_shipped_cores_table`, `test_sources.py::test_old_tables_load`, `::test_shipped_sources_derived`. A `test_priors_snapshot.py` test that only checks path or token logic may instead use synthetic bytes in a tmp root (then it never skips); the builder's call, named in `PROOF.md`.
   - **Release tools FAIL** when `ABSENT`: `check_cores.py check` (`CORE … FAIL:no_snapshot`, so §5.16 step 1 `cores exit` ≠ 0), `check_cores.py rerun` (`RERUN <id> priors=missing … FAIL`, so **step 4's DA rerun FAILs**), `check_priors.py` (`FAIL:no_snapshot`, step 1 `priors exit` ≠ 0), `backfill_sources.py` and `merge_priors.py` (the `OSError` they already document). Absence is never `ok` and never a skip in a tool.

4. **Tests** (in the files named, plus one new file `tests/unit/test_snapshot_local.py`):
   - **`test_snapshot_local.py`:**
     - `test_root_rule`: env set to a tmp dir → `local_root()` is it; unset or `""` → `Path.home() / ".hacf/ts-hacf/heldout"`; and in each case `local_root()` equals `ru_heldout.heldout_root()` (loaded by path, no bytecode): **one rule**.
     - `test_status_and_require`: tmp root empty → `ABSENT`, `SnapshotAbsent`; other bytes at the path → `FAIL:sha256`, `SnapshotMismatch`; the right bytes (`b"x"` named by its sha256) → `ok`, the path.
     - `test_logical_name`: `logical_name(<S>) == "research/priors/snapshots/<S>.json"`, each of the five `research/cores/v0.7.0/*/H/run.json` `snapshot` fields equals it, and the shipped DA core's `priors_sha256` is `<S>` (records unchanged).
     - `test_snapshot_not_tracked`: `git ls-files research/priors/snapshots` prints nothing, and `.gitignore` holds the line `/research/priors/snapshots/`.
     - `test_skip_vs_fail`: the shared test helper on an empty tmp root raises `pytest.skip.Exception` whose message has `docs/LICENSING.md`; on mismatched bytes raises `pytest.fail.Exception`.
     - `test_tools_fail_absent`: with the env pointing at an empty tmp root, `check_cores.main(["check", "--table", <shipped>])` returns 1 and prints a `FAIL:no_snapshot` line for the DA core; `check_priors` on the shipped table prints `FAIL:no_snapshot` for the SN2 `computed_ts` record and exits non-zero.
   - **Adapted:** the tests of item 3 read the bytes through one shared helper (`tests/unit/` module or `conftest.py`) built on `snapshot_status`; `test_priors_snapshot.py`'s fixtures point `ETA_TSOPT_HELDOUT_DIR` at a tmp root (via `monkeypatch`) and place the file at `<tmp root>/priors/<sha>.json`; `test_computed_ts.py` and `test_computed_priors.py`, which build their own snapshots under a tmp `research/priors/snapshots/`, build them under a tmp root instead. **Test ids are kept**; an assertion changes only where it named the old location (for example `test_rerun_inserts_priors` now expects the resolved file in the executed argv and the logical name in what is recorded).

5. **The move**, on the build host, in this order: copy `<S>` to `<root>/priors/<S>.json` (default root), check its sha256 equals `<S>`, then `git rm` the repository file; add `/research/priors/snapshots/` to `.gitignore` (outside the HACF managed block). Record the copy command and the `sha256sum` line in `PROOF.md` with the root written `<root>/`.

6. **`docs/LICENSING.md`:**
   - "Where restricted numbers still sit" is rewritten: the snapshot is the run input of the Diels–Alder core and its rerun, and of the v0.7.0 metal runs and the SN2 `computed_ts` run; it is a byte copy of the shipped table as it stood at slice 06; **it is not in the repository**: it lives in the local-only root (`ETA_TSOPT_HELDOUT_DIR`, default `~/.hacf/ts-hacf/heldout`, written with `~`), at `priors/<sha256>.json`, checked by sha256; records keep the name `research/priors/snapshots/<sha256>.json`; without the file the unit tests that need it skip and the release checks fail. Why: TJ's "C: move out of repo", row `qitem-20261209220440-3ce3f1ac`. The push guard (mission §5.16 step 7) keeps the path out of every pushed commit.
   - One sentence states that the same numbers are in the shipped table of the released versions up to v0.6.x (public history, unchanged), and that v0.7.0 replaced them (slice 26).
   - The cap paragraph: the number 2 is confirmed by TJ (row `qitem-20261209220440-3ce3f1ac`), first set under D3 (`qitem-20261209164642-2cccc6d3`). "TJ has not yet confirmed the number 2" and "Whether it may stay in the public repository is open with TJ" go.

7. **The ledger** (`src/eta_tsopt/library/data/sources.json`, the Kubelka row `10.1021/acs.jpca.6b12240`): `cap.n` stays `2`; `cap.row` becomes `qitem-20261209220440-3ce3f1ac`; `cap.basis` becomes `TJ confirmed 2 ("A: confirm 2 (Rec)"); first set under D3-C "A + redo Kubelka" (qitem-20261209164642-2cccc6d3): the two values named in the gap analysis section 4`. `Cap` takes one `row` (`extra="forbid"`), so the D3 row lives in `basis`; **no schema change**. Anything generated from the ledger (the generated `SOURCES.md`, if it prints the cap) is regenerated with its existing tool, and its currency test passes.

8. **The R16 follow-on, folded in (same kind of file, mechanical):** eta `4155601` does not exist; `a47e3fd` restores the recorded bytes (resolver, read-only: `git -C ~/PROJECTS/eta-rxncat show a47e3fd:tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/<case>.xyz | sha256sum` gives `f325eca0…` and `b4cea609…`, `SOURCES.md`'s values). In `tests/data/heldout/ru/SOURCES.md` lines 3, 53 and 54, and in `tests/unit/test_heldout.py` line 21 (comment) and the needle at line 99, `4155601` becomes `a47e3fd`. Nothing else in those files changes.

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD).
- [x] Item 5's copy and sha check (the file stays in the repository until the code reads the root).
- [x] Items 1, 2 and 4: the resolver, the readers, the tests, tests first. Run `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit -q -p no:cacheprovider` with the file in the root.
- [x] Item 5's `git rm` and `.gitignore`. Run the same pytest again (file in the root: nothing in item 3's list `SKIPPED`), then with `ETA_TSOPT_HELDOUT_DIR` set to an empty tmp dir (item 3's list `SKIPPED`, nothing `FAILED`).
- [x] Items 6, 7 and 8. Run `check_cores.py check`, `check_priors.py` (§5.16 step 1's arguments) and `backfill_sources.py --check` on the shipped files.
- [x] Commit by explicit paths, then the guard lines and the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** amend, rebase, filter or reset any local branch, force-push, or push. Never touch a published ref.
- **DO NOT** edit any file in item 0's list, or change any record's logical name, `priors_sha256`, `snapshot` field or `command`.
- **DO NOT** change any shipped value, any `CORE`/`CORES`/`RERUN`/`PRIOR` line format, or any reason string.
- **DO NOT** let an absent snapshot pass a tool or a release check, or let a mismatch skip.
- **DO NOT** run a GFN2 job, `check_cores.py rerun` on the shipped table, or any host job: this slice runs no calculator.
- **DO NOT** write an absolute or home path into a committed file or a message string; write the root as `<root>/` or `~/.hacf/ts-hacf/heldout`.
- **DO NOT** delete `<S>` from the repository before its copy in the root has been sha-checked; never delete the root copy.
- **DO NOT** add a second root variable, or a dependency.
- **DO NOT** edit eta-rxncat: item 8 reads it with `git show` only.

## Proof contract

- [ ] `sha256sum <root>/priors/<S>.json` prints `<S>` (quoted with the root as `<root>/`).
- [ ] With the file in the root: `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit tests/integration -v -rA -p no:cacheprovider` shows `failed` absent and none of item 3's ids `SKIPPED`; every item 4 test `PASSED`.
- [ ] With `ETA_TSOPT_HELDOUT_DIR` set to an empty tmp dir: the same run shows item 3's ids `SKIPPED` with the `docs/LICENSING.md` reason, `failed` absent, and `::test_tools_fail_absent` `PASSED`.
- [ ] `uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json; echo "cores exit: $?"` prints `exit: 0`, and `uv run --frozen python -I tools/check_priors.py` with §5.16 step 1's arguments prints `exit: 0` and no `FAIL`.
- [ ] `git ls-files research/priors/snapshots | wc -l` prints 0; `git show HEAD:.gitignore | grep -x '/research/priors/snapshots/'` prints the line.
- [ ] `git diff --exit-code <Start> -- src/eta_tsopt/library/data/motif_priors.json src/eta_tsopt/library/data/conserved_cores.json research/cores lore/ADRs` exits 0, except `research/cores/v0.7.0/tools/run_metal.py`, which is the only `research/cores` path in the name-only list.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only: `src/eta_tsopt/library/snapshots.py`, `src/eta_tsopt/library/sources.py`, `src/eta_tsopt/library/data/sources.json`, `tools/check_cores.py`, `tools/check_priors.py`, `research/cores/v0.7.0/tools/run_metal.py`, `research/priors/own/write_r15_entries.py`, `research/priors/snapshots/<S>.json` (deleted), `.gitignore`, `docs/LICENSING.md`, a regenerated ledger-derived file if item 7 needs one, `tests/data/heldout/ru/SOURCES.md`, `tests/unit/test_snapshot_local.py`, the test files item 4 adapts and one shared helper, this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **The guard lines of mission §5.16 step 7, run over `<Start>..HEAD`** (this slice adds no guarded object): the Ru path and blob lines and the two snapshot lines each print nothing and `exit: 1`. **Run over the full branch `feature/v0.7.0-library-expansion`,** the snapshot path line prints the `33a59a8` objects and exits 0: quoted in `PROOF.md` as the expected record that the branch is not pushable as is (the same standing as the Ru files).
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- .; echo "homescan exit: $?"` prints `exit: 1` only.
- [ ] `uv run --frozen mypy`, `uv run --frozen ruff check .` and `uv run --frozen ruff format --check .` exit 0, and the slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).

## Source material

- Mission §2.4 R10, R15, R16 and R18; §5.6; §5.16 steps 1, 4 and 7; §5.21.
- TJ: advisor row `qitem-20261209220440-3ce3f1ac`; the question `qitem-20261209184754-966c7a23e1620bd5`; the lead's stage row `qitem-20261209220541-19bbbb0d`; the lead's note to TJ `qitem-20261209220512-c1cc91ad2fa900ba`.
- Slice 20 (audited): `research/cores/v0.7.0/tools/ru_heldout.py` (`heldout_root`, `status`, `path`), `tests/unit/test_heldout.py` (`require_ru`).
- Slice 06 (audited): `tools/check_cores.py`, `tests/unit/test_priors_snapshot.py`. Slices 25 and 26 (audited): `src/eta_tsopt/library/sources.py`, `tools/check_priors.py`, `research/priors/own/write_r15_entries.py`, `docs/LICENSING.md`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R18, spec-only): TJ's "C: move out of repo" and "A: confirm 2". The snapshot moves to the local-only root behind one resolver, records keep their names, the push guard gains the snapshot's path, and the Kubelka cap cites TJ's confirmation. No calculator, no history rewrite.

## Dependencies

- OPR.0.7.0.26 (26-own-ts-replacements): audited; its `computed_ts` check and `write_r15_entries.py` are adapted.
- OPR.0.7.0.11 (11-computed-scheme-comparisons): audited; it is the last writer of `check_priors.py` and the ledger before this slice.
- **Build order:** after slice 27 closes (one build at a time; the lead dispatches). Slice 27 touches none of this slice's files.
