---
id: OPR.0.7.0.20
slice: 20-ru-heldout-local
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-08 against scaffold (hyper_scope slice create)"
created: "2026-12-08"
intent: "Move the six Ru held-out geometry files (eta's two Martinez 2022 TSs and their derived key end points) out of the repository to a local held-out root named by ETA_TSOPT_HELDOUT_DIR (default under Path.home()), keep SOURCES.md with each file's relative path and sha256 and TJ's local-only decision, and read them only through one sha256-checking helper, so absent files skip the unit tests that need them but FAIL check_heldout.py and AC2, a mismatch always FAILs, and a guard test proves no .xyz is tracked there."
depends_on: [OPR.0.7.0.8, OPR.0.7.0.9]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: ["tests/data/heldout/ru/**", tests/unit/test_heldout.py, research/cores/v0.7.0/tools/ru_heldout.py, research/cores/v0.7.0/tools/build_ru_heldout.py, research/cores/v0.7.0/tools/check_heldout.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The Ru held-out TSs become local-only (never in a pushed commit)

## Intent

TJ's Q5 (row `qitem-20261207230515-d3794274`, "A: commit, held-out only (Rec)") put eta's two Ru Martínez 2022 TSs under `tests/data/heldout/ru/` (slice 08, `174f48c`). TJ amended it **for the file location only**, verbatim: **"A: hold TS, audit eta (Rec)"** (advisor row `qitem-20261208143028-6beb33c61aff053e`). The two TSs stay held-out only, and **must not reach the public repo**.

This slice moves the six Ru geometry files out of the repository to a local held-out root, keeps `SOURCES.md` in the repository as the record of what they are and where they belong, and makes every tool and test that reads them go through **one helper that checks each file's sha256**:

- **absent** is a named result, `ABSENT`: unit tests that need the files **skip**, naming `SOURCES.md`; the release checks (`check_heldout.py`, slice 17's AC2) **FAIL**;
- **present with the wrong sha256** is always a **FAIL**, never a skip.

Spec-side, mission `release-0.7.0` §2.4 R10 records the ruling, and §5.16 step 7 states the push guard. **How the pushed history excludes the files is TJ's push decision, not this slice's.** This slice never rewrites history.

Mission `release-0.7.0` §2.1 (Q5 and its amendment), §2.4 R10, §5.10 (the Ru held-out), §5.16 (step 7 and the held-out ids), §6. Slice 08 (audited) is not edited: R10 amends it through this slice and the R-row.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Which files move: all six.** `build_ru_heldout.py` (read for this slice) builds `r_key` and `p_key` from the TS's own coordinates: `r_key` is the TS with the ethylene unit (C94, C95 and their H) moved 4.0 Å out, and `p_key` is the TS with the ring carbons and their H moved. Each file moves 6 atoms (two carbons and their four H) and keeps the other 94 of 100 at the paper's SI coordinates. Neither is built independently of the SI geometry, so both derived pairs move with the TSs.
- **The bytes are fixed now.** The six files are tracked at HEAD (`f1e1b8a`); their sha256 values are measured below and are the goldens. The derived files are deterministic: `build_ru_heldout.py --out <tmp>` regenerates them byte for byte from the TSs, and the proof checks that.
- **No calculator, no science change.** No geometry, rule, key, descriptor or tolerance changes; only where the bytes live and how a reader finds them.
- **Below 10:** `guard_home` points `HOME` at `tmp_path` in every test that uses it, so `Path.home()` inside a test is not the real home. Item 4 settles it (the root is resolved once, at module import); the builder confirms it holds under the oracle.

**The six files** (relative to the held-out root; sha256 of the bytes tracked at `f1e1b8a`; git blob ids for §5.16 step 7):

| relative path | sha256 | blob |
|---|---|---|
| `ru/TS_trans.xyz` | `f325eca08e8434d6805347dfeed09a6e879934513b953dc14d2863070f095469` | `9c3cadbba7625ebb4cfbc50bf9487a5cec6ded35` |
| `ru/TS_cis.xyz` | `b4cea60998ba1b84615f33f4c2f7ca172cf3445ce6674c6b39fe5b1ac1dd4f54` | `b2e127e524d7ea590cd5c7b057b17e1add3e129e` |
| `ru/TS_trans/r_key.xyz` | `d45408a383f4cb04a3711fef373e33c563fadeb7f3f030e8003cd9ecccad443a` | `f1ed424df0c3506ed3abb1298efe6db84c0dc6b6` |
| `ru/TS_trans/p_key.xyz` | `860e21eb43c9f2014058b6e9c48d4152ff083efd6420eea93daa3042ee347f18` | `1174fb0cd1de961df440f68cd6d4ebd2002fdabe` |
| `ru/TS_cis/r_key.xyz` | `6bc08391f93182b4af2e57c0be19eb623b19fb54002fa5a5c1c7b6aa71ac3f8f` | `698bf7ee8ab77abfb1a9cd7a436c8119783544d0` |
| `ru/TS_cis/p_key.xyz` | `54677f1b26cd0e04e476e3a6bf88f9f7c63f38b83480dbcc0f218e81bcb920b0` | `f4c1aea66d637a05ff58acdfdd961bc8f5838c27` |

## Mini-requirements

1. **The held-out root.**
   - It is the directory named by the environment variable **`ETA_TSOPT_HELDOUT_DIR`** when that is set and non-empty (`Path(value).expanduser()`), else **`Path.home() / ".hacf" / "ts-hacf" / "heldout"`**. The Ru files sit under `<root>/ru/` in the layout of the table above, the same layout they had under `tests/data/heldout/`.
   - No committed file holds a literal home path (§5.16 step 1's homescan). The default is computed, never written out.
   - The four own held-outs (`pd`, `ni`, `ptir`, `rh`) stay in `tests/data/heldout/` and are not affected.

2. **The helper, `research/cores/v0.7.0/tools/ru_heldout.py`** (new; the one reader of the Ru files):
   - `ENV = "ETA_TSOPT_HELDOUT_DIR"`; `heldout_root() -> Path` (item 1's rule, read at call time);
   - `SOURCES = REPO / "tests/data/heldout/ru/SOURCES.md"`; `expected() -> dict[str, str]` parses `SOURCES.md`'s **Files** table into `{relative path: sha256}` and raises `ValueError` unless it holds exactly the six paths of §1;
   - `status(root: Path | None = None) -> dict[str, str]`, per relative path one of `"ok"`, `"ABSENT"` (no file at `<root>/<path>`) or `"FAIL:sha256"` (a file whose sha256 differs). `root=None` means `heldout_root()`;
   - `path(rel: str, root: Path | None = None) -> Path`, the file's path when its status is `ok`; it raises `RuHeldoutAbsent` (status `ABSENT`) or `RuHeldoutMismatch` (status `FAIL:sha256`), two exception classes defined in the helper, each naming the relative path and `tests/data/heldout/ru/SOURCES.md` in its message.
   - **Loading.** `python -I` does not put a script's directory on `sys.path`, so the tools load the helper by file path the way `tests/unit/test_heldout.py`'s `_tool` does (read the source, `exec(compile(...))` into a new module), never writing bytecode (`check_cores` scans `research/cores`).

3. **The tools** read the Ru files only through the helper.
   - **`build_ru_heldout.py`:** `build(case, root=None)` reads `<root>/ru/<case>.xyz` through `path()` (absent or mismatched: the helper's exception propagates) and the pairing from the repository's `SOURCES.md` (unchanged). `main --out` defaults to `heldout_root() / "ru"`. `main` prints `RU <case> ABSENT` or `RU <case> FAIL:sha256` and exits 1 when a TS is not `ok`; otherwise it is unchanged. `DIRECTORY` no longer names `tests/data/heldout/ru` as the TS source.
   - **`check_heldout.py`:** gains `--ru-root PATH` (default: `heldout_root()`); `check(metal, heldout, ru_root=None)`. The four own held-outs are read from `--heldout` as today. For each Ru case, the case's three files (`ru/<case>.xyz`, `ru/<case>/r_key.xyz`, `ru/<case>/p_key.xyz`) are checked through `status()`:
     - all `ok` → the line is computed as today (`signature(<ru_root>/ru/<case>)`);
     - any `FAIL:sha256` → `HELDOUT Ru <case> FAIL:sha256`;
     - otherwise any `ABSENT` → `HELDOUT Ru <case> FAIL:absent`.

     Either FAIL line makes the exit 1. **Absence is never a skip and never `ok`.** The module docstring states both lines. `rerun` is unchanged (Ru has no own held-out run).
   - `make_metal_fixtures.py` and `run_metal.py` are not edited (neither reads the Ru files).

4. **`tests/unit/test_heldout.py`** (the only test file that reads the Ru files):
   - **The root in tests.** `guard_home` sets `HOME` to `tmp_path/home`, so `Path.home()` inside a test is not the real home. The module resolves `RU_ROOT = <helper>.heldout_root()` **once, at import** (before any fixture), and passes it explicitly to every present-path call. A comment says why.
   - **`require_ru(root) -> Path`**, a test-module function: if every file is `ok`, return `root`; if any is `FAIL:sha256`, `pytest.fail(...)` naming the file; else `pytest.skip("Ru held-out TSs absent under <root>/ru (local-only; see tests/data/heldout/ru/SOURCES.md)")`. Mismatch never skips.
   - **Need the files** (call `require_ru(RU_ROOT)` first, then run exactly as today, reading from `RU_ROOT / "ru"`): `test_ru_heldout_is_cn3[TS_cis|TS_trans]`, `test_ru_heldout_graphs[TS_cis|TS_trans]` (its `tool.build(case, RU_ROOT)`), and `test_check_heldout_all_ok` (six `ok` lines and exit 0 with `--ru-root RU_ROOT`).
   - **`test_ru_heldout_sources`** (always runs, no file needed): `SOURCES.md` keeps every needle it has today, and `expected()` equals §1's table exactly (the six paths and sha256 values as literals in the test); `SOURCES.md` contains `ETA_TSOPT_HELDOUT_DIR`, `local-only` and `qitem-20261208143028-6beb33c61aff053e`; no `/home/`. The two TS byte checks move to `test_ru_heldout_bytes` (needs the files; `require_ru` first).
   - **New, always run** (each with a tmp root, never the real one):
     - `test_ru_root_env`: with `ETA_TSOPT_HELDOUT_DIR` set to a tmp dir, `heldout_root()` is that dir; unset (monkeypatched), it is `Path.home() / ".hacf/ts-hacf/heldout"`; set to `""`, the default.
     - `test_ru_absent_is_named`: an empty tmp root gives `ABSENT` for all six; `path()` raises `RuHeldoutAbsent`.
     - `test_ru_sha_mismatch_fails`: a tmp root with the six paths holding other bytes gives `FAIL:sha256` for all six; `path()` raises `RuHeldoutMismatch`; `require_ru` **fails** (assert it raises `pytest.fail.Exception`, not `pytest.skip.Exception`).
     - `test_ru_absent_skips`: on the empty tmp root, `require_ru` raises `pytest.skip.Exception` whose message contains `tests/data/heldout/ru/SOURCES.md`. This is the proof that an absent root skips rather than passing silently.
     - `test_check_heldout_ru_absent`: `check_heldout.main(["--ru-root", <empty tmp>])` exits 1; the first four lines are the four own `… ok` lines; the last two are exactly `HELDOUT Ru TS_trans FAIL:absent` and `HELDOUT Ru TS_cis FAIL:absent`.
     - `test_check_heldout_ru_mismatch`: with the mismatched tmp root, the two Ru lines are `HELDOUT Ru TS_trans FAIL:sha256` and `HELDOUT Ru TS_cis FAIL:sha256`; exit 1.
     - `test_check_heldout_planted_and_rerun`: today's planted-`pd` and `rerun` halves of `test_check_heldout_all_ok`, moved here unchanged except `--ru-root <empty tmp>` on the planted call (its first line is still `… neighbourhood=SAME FAIL`, exit 1).
     - **`test_ru_heldout_not_tracked`** (the guard): `git ls-files -- tests/data/heldout/ru` (run with `cwd=REPO`) lists exactly `tests/data/heldout/ru/SOURCES.md`; no `.xyz`.
   - `tests/unit/test_band_guess.py`'s `check_heldout` rerun tests run unchanged and pass.

5. **`tests/data/heldout/ru/SOURCES.md`** keeps everything it has (eta path and commit `4155601`, the DOI, CC BY 4.0, the SI note, TJ's Q5 row and "held-out use only", the theory, the pages, charge/multiplicity, the forming-bonds lines `build_ru_heldout.py` parses, the derived-files note). It gains:
   - one line: the files are **local-only by TJ's decision of 2026-12-08, "A: hold TS, audit eta (Rec)" (advisor row `qitem-20261208143028-6beb33c61aff053e`)**, and are never committed to a branch that is pushed;
   - the held-out root rule (item 1) by name: `ETA_TSOPT_HELDOUT_DIR`, default `~/.hacf/ts-hacf/heldout` written with `~` (never an absolute path);
   - the **Files** table becomes the six rows of §1 (relative path under the root, sha256), which `expected()` parses;
   - **Restore:** the TSs are eta's bytes at `4155601` (`git -C <eta checkout> show 4155601:tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/<case>.xyz`), and the four derived files are `build_ru_heldout.py`'s output from them; each must match its sha256.

6. **The move, in this order, stopping at the first failure** (every path by name; nothing else is deleted):
   1. Write items 2–5 (the helper, the two tools, the tests, `SOURCES.md`).
   2. `mkdir -p "$HOME/.hacf/ts-hacf/heldout/ru/TS_trans" "$HOME/.hacf/ts-hacf/heldout/ru/TS_cis"` and copy each of the six tracked files to its path under `$HOME/.hacf/ts-hacf/heldout/`, never overwriting an existing file whose sha256 differs (stop and hand back if one exists).
   3. Verify each copy's sha256 against `SOURCES.md` (through the helper: `status()` is `ok` for all six) **and** against §1's table.
   4. Only then `git rm -- tests/data/heldout/ru/TS_trans.xyz tests/data/heldout/ru/TS_cis.xyz tests/data/heldout/ru/TS_trans/r_key.xyz tests/data/heldout/ru/TS_trans/p_key.xyz tests/data/heldout/ru/TS_cis/r_key.xyz tests/data/heldout/ru/TS_cis/p_key.xyz`.
   5. Regenerate the derived files from the local TSs with `build_ru_heldout.py --out <tmp>`; each of the four is byte-equal to its local copy.

   The commit contains the deletions and items 2–5; the local copies are outside the repository and are not committed. **Never amend, rebase, filter or otherwise rewrite history**: the files stay in `174f48c`'s history on this local branch, and §5.16 step 7 governs any push.

## 3. Implementation Plan (Task List)

- [x] Read `build_ru_heldout.py`, `check_heldout.py`, `tests/unit/test_heldout.py`, `tests/unit/v060_guards.py` and `SOURCES.md`.
- [x] Write the helper and its tests (item 4's always-run tests first, on tmp roots).
- [x] Route `build_ru_heldout.py` and `check_heldout.py` through it; split the existing tests as item 4 says.
- [x] Rewrite `SOURCES.md` (item 5).
- [x] Do item 6's move; run `tests/unit/test_heldout.py` and `tests/unit/test_band_guess.py` with the files present, then with `ETA_TSOPT_HELDOUT_DIR` pointing at an empty tmp dir; then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** change a geometry, a byte of the six files, a key, a descriptor, a rule, a tolerance or the pairing.
- **DO NOT** commit any of the six files, or a copy of them under any path; **DO NOT** add an `.xyz` under `tests/data/heldout/ru/`.
- **DO NOT** rewrite history (no amend, rebase, filter-repo, filter-branch, squash or force), and **DO NOT** push. How a pushed history excludes the files is TJ's (§5.16 step 7).
- **DO NOT** let an absent file pass: absent is a skip only in the unit tests of item 4 that need the files, and a FAIL in `check_heldout.py` and slice 17's AC2. A sha256 mismatch is a FAIL everywhere.
- **DO NOT** write an absolute or home path into a committed file; the default root is computed from `Path.home()`.
- **DO NOT** edit `run_metal.py`, `make_metal_fixtures.py`, `band_guess.py`, `spin_check.py`, `gate_report.py`, `src/`, `tools/`, the four own held-outs, or any run record.
- **DO NOT** read or write eta beyond `git show` for item 5's restore line; eta is read-only.
- **DO NOT** run a calculator or a host job.

## Proof contract

- [ ] Item 6 recorded in `PROOF.md`: the six local sha256 values (`sha256sum` output with the paths shown relative to the held-out root), each equal to §1's; the `git rm` line; the regenerated derived files byte-equal (`cmp` exit 0, four times).
- [ ] `git ls-files -- tests/data/heldout/ru` prints only `tests/data/heldout/ru/SOURCES.md`.
- [ ] `git show --stat HEAD` lists the six deletions and no added `.xyz`.
- [ ] With the files present: `uv run --frozen pytest tests/unit/test_heldout.py tests/unit/test_band_guess.py -v -rA -p no:cacheprovider` shows every test `PASSED` and none `SKIPPED`; `uv run --frozen python -I research/cores/v0.7.0/tools/check_heldout.py` prints six `ok` lines, exit 0.
- [ ] With `ETA_TSOPT_HELDOUT_DIR` set to an empty tmp dir: the same pytest run shows `test_ru_heldout_is_cn3[*]`, `test_ru_heldout_graphs[*]`, `test_ru_heldout_bytes` and `test_check_heldout_all_ok` `SKIPPED` with the `SOURCES.md` reason, every other test `PASSED`, `failed` absent; `check_heldout.py` prints the two `HELDOUT Ru <case> FAIL:absent` lines, exit 1.
- [ ] The new tests named in item 4 PASSED: `::test_ru_heldout_sources`, `::test_ru_root_env`, `::test_ru_absent_is_named`, `::test_ru_sha_mismatch_fails`, `::test_ru_absent_skips`, `::test_check_heldout_ru_absent`, `::test_check_heldout_ru_mismatch`, `::test_check_heldout_planted_and_rerun`, `::test_ru_heldout_not_tracked`.
- [ ] `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- .` prints nothing (exit 1).
- [ ] `git diff --exit-code <start> -- src/ tools/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/make_metal_fixtures.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/spin_check.py research/cores/v0.7.0/tools/gate_report.py tests/data/heldout/pd tests/data/heldout/ni tests/data/heldout/ptir tests/data/heldout/rh tests/unit/test_band_guess.py` exits 0.
- [ ] The slice oracle exits 0 (run once, files present).

## Source material

- Mission §2.1 (Q5 and its amendment), §2.4 R10, §5.10, §5.16 (step 1's homescan, step 7, the held-out ids), §6.
- Slice 08 (audited; the import, `build_ru_heldout.py`, `check_heldout.py`), slice 09 (audited; `check_heldout.py rerun`).
- TJ's rows: `qitem-20261207230515-d3794274` (Q5), `qitem-20261208143028-6beb33c61aff053e` (the amendment). Stage row `qitem-20261208154711-4926ecbce5360055`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R10)

## Dependencies

- OPR.0.7.0.8 (08-metal-fixtures-heldouts): the files, `build_ru_heldout.py`, `check_heldout.py`, `test_heldout.py`.
- OPR.0.7.0.9 (09-band-driver-tools): `check_heldout.py rerun` and its tests.
- Build order (mission §5.20): after 19, before 12. Slices 16 and 17 depend on it.
