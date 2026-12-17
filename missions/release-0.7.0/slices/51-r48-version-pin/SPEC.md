---
id: OPR.0.7.0.51
slice: 51-r48-version-pin
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-17 against scaffold (hyper_scope slice create)"
created: "2026-12-17"
intent: "Set the package version to 0.7.0 in pyproject.toml, src/eta_tsopt/__init__.py, tests/unit/test_package.py and the eta-tsopt entry of uv.lock (that one line, edited by hand and proved by uv lock --check), leaving every recorded run version unchanged, so the v0.7.0 tag names a package that reports 0.7.0."
depends_on: [OPR.0.7.0.50]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: eta_tsopt
parent: null
hacf_touches: [pyproject.toml, src/eta_tsopt/__init__.py, tests/unit/test_package.py, uv.lock]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy], [uv, lock, "--check", "--offline"]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: pin the package version to 0.7.0 before the release push

## Intent

TJ approved the push: "Squash commit push but tag it v0.7.0" (advisor row `qitem-20261217075535-b6c5fa6f`, on the lead's row `qitem-20261217075633-a3020da22484c5a6`). The release tree at `4c70a01`, where the §5.16 gate passed, still says 0.6.0 in four places:
- `pyproject.toml:7`, `version = "0.6.0"`;
- `src/eta_tsopt/__init__.py:13`, `__version__ = "0.6.0"`;
- `uv.lock`, the `eta-tsopt` package entry (editable), `version = "0.6.0"`;
- `tests/unit/test_package.py:18`, `assert eta_tsopt.__version__ == "0.6.0" == importlib.metadata.version("eta-tsopt")`.

No v0.7.0 slice pins the version, and the gate does not check it. A v0.7.0 tag must not ship on a package that reports 0.6.0. This slice sets those four lines to 0.7.0 and changes nothing else.

## 1. The Confidence Mandate

**Score: 10/10.**
- **Proved before compiling** (resolve, a scratch clone of `4c70a01` outside the repository):
  - Item 1's four one-line edits gave `git diff --numstat` of `1 1` for each of the four files.
  - `uv lock --check --offline` exited 0, `uv sync --frozen --offline` exited 0, and `tests/unit/test_package.py` gave 2 passed.
  - The tests that read a recorded or live version gave 235 passed: `test_computed_priors`, `test_computed_ts`, `test_merge_priors`, `test_shipped_priors_r5`, `test_measure`, `test_measure_r28`, `test_method_preview`, `test_library_tools`, `test_motif_miner`, `test_overlay` and `test_core_schema`.
- **Plain `uv lock` is not used.** In the same clone, `uv lock --offline` also added two rdkit `2026.9.3-1` macOS arm64 wheel rows. They come from the cached index, which changed after the lock was written, and they would break the "version line only" rule. The `uv.lock` edit in item 1 is the one line, and `uv lock --check` proves the lock still matches `pyproject.toml`.
- **No shipped data is compared with `__version__`** (resolve, `grep -rn __version__ src tools tests` at `4c70a01`):
  - **Recorded versions are pinned to constants:** `test_shipped_priors_r5.py:26` `MINED_BY = "eta_tsopt 0.5.0"` and `test_computed_priors.py:37` `COMPUTED_BY = "0.6.0"`. `test_computed_ts.py:86` is a literal record.
  - **Fresh outputs only:** every other `__version__` use writes the version into a fresh output (`subspace_2n`, `minimize`, `bisection`, `router/universal`, `miner`, `check_cores` derive), or asserts against a fresh output (`test_minimize`, `test_bisection_scanner`, `test_subspace_2n`, `test_motif_miner`, `test_overlay`, `test_merge_priors`). `test_measure.py:360` strips the version before comparing.
  - **One live check:** `tools/merge_priors.py:225` refuses a mined record whose `miner` is not `eta_tsopt <__version__>`. It reads the mined input it is given, never the shipped table, so a merge from now on needs a mine made by 0.7.0 code. That is the rule (v0.5.0 R5-V), not a defect.

## Mini-requirements

1. **The four lines, 0.6.0 → 0.7.0, and nothing else in them:**
   - `pyproject.toml:7`: `version = "0.7.0"`.
   - `src/eta_tsopt/__init__.py:13`: `__version__ = "0.7.0"`.
   - `tests/unit/test_package.py:18`: `assert eta_tsopt.__version__ == "0.7.0" == importlib.metadata.version("eta-tsopt")`.
   - **`uv.lock`:** edit by hand only the `version` line directly under `name = "eta-tsopt"` (line 69 at `4c70a01`). For example: `sed -i '/^name = "eta-tsopt"$/{n;s/^version = "0.6.0"$/version = "0.7.0"/}' uv.lock`. Then `uv lock --check --offline` must exit 0. **Do not run `uv lock`**: it adds the two rdkit wheel rows (see §1).
   - **Refresh the env:** `uv sync --frozen`, so that `importlib.metadata.version("eta-tsopt")` reads 0.7.0 in `.venv`.
2. **Recorded run versions stay as they are.** Leave alone:
   - `tests/unit/test_computed_priors.py:37` `COMPUTED_BY = "0.6.0"`;
   - `tests/unit/test_shipped_priors_r5.py:26` `MINED_BY`;
   - `tests/unit/test_computed_ts.py:86`;
   - every shipped or research JSON that records `eta_tsopt_version`, `ts_version`, `eta_tsopt` or `miner`.

   They describe the code that made those runs.
3. **Nothing else changes:** no other `src/`, tool, test, data or lock line, and not the ledger's `eta_tsopt` node text by hand (the audit reconciles it).
4. **Committing beside another seat's work:** stage only this slice's paths, by explicit path. Never stash, checkout, reset, `git add -A` or `git commit -a`.
5. **The release gate after this slice (R48 ruling):**
   - **The lead re-runs §5.16 step 1 on the final commit.**
   - **Step 2, the licence gate, runs for base and dev, because `uv.lock` changed.** This slice runs both as acceptance, and the lead's release run repeats them.
   - **Steps 3 and 4 do not re-run.** They do not read the version string: AC1 on GFN2 asserts on the route result and the xtb version, and `check_cores.py rerun` compares convergence, IRC verification, reaction match and core RMSD, never `eta_tsopt_version`. Their earlier passes stand.
   - **Step 5 is not run (R44).** Steps 6 and 7 and the squash line run as §5.16 says.

## 3. Implementation Plan (Task List)

- [x] On Start, record the four `0.6.0` lines (`grep -n`) in `PROOF.md`.
- [x] Make item 1's four edits, run `uv lock --check --offline` and `uv sync --frozen`, then run `tests/unit/test_package.py`.
- [x] Commit by item 4, then run the acceptance below.

## 4. The Negative Space (Constraints)

- **DO NOT** run `uv lock`, `uv lock --upgrade`, `uv add` or anything else that rewrites other lock entries.
- **DO NOT** change a recorded version, `COMPUTED_BY`, `MINED_BY` or any shipped record.
- **DO NOT** make a test compare shipped data with `__version__`.
- **DO NOT** tag, squash or push. That is the lead's job, after the audit.
- **DO NOT** write an absolute or home path into a committed file (the homescan covers `missions/`).

## Proof contract

- [ ] `git diff --name-only <Start>..HEAD` lists only `pyproject.toml`, `src/eta_tsopt/__init__.py`, `tests/unit/test_package.py`, `uv.lock` and this slice's own spec files.
- [ ] `git diff --numstat <Start>..HEAD` shows `1 1` for each of the four code files, and `git diff <Start>..HEAD -- uv.lock` shows only `-version = "0.6.0"` / `+version = "0.7.0"` under `name = "eta-tsopt"`.
- [ ] `uv lock --check --offline` exits 0 at the commit.
- [ ] `tests/unit/test_package.py`: PASSED.
- [ ] The slice oracle exits 0 in a clean clone of the commit (`git clone`, `uv sync --frozen`, the oracle commands), as one host job, with **2158 passed, 2 skipped** (the gate log's count). If the count differs, name each test that moved and why.
- [ ] `ruff check`, `ruff format --check` and `mypy` each exit 0.
- [ ] At the commit, §5.16's homescan (`git grep -nIE '/home/[A-Za-z0-9_][A-Za-z0-9_.-]*|/Users/[A-Za-z0-9_][A-Za-z0-9_.-]*' HEAD -- .; echo "homescan exit: $?"`) prints no line before `homescan exit: 1`.
- [ ] §5.16 step 2, as written there: base in a base-only env from `uv sync --frozen --offline --no-dev`, and dev from `.venv`. Both print `exit: 0`.

## Source material

- Mission §2.4 R48 (this slice), R22 (the squash route), R44 (step 5); §5.16 steps 1–4 and the push route.
- The lead's row `qitem-20261217075633-a3020da22484c5a6`, and TJ's advisor row `qitem-20261217075535-b6c5fa6f`.
- v0.6.0 slice 07 (`07-release-version-pin`), the precedent for `MINED_BY`.
- `tools/check_cores.py` (`_rerun_one`), `tools/merge_priors.py` (`_refusals`), `tests/unit/test_package.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R48)

## Dependencies

- OPR.0.7.0.50 (50-r47-homescan-fixtures): the release gate passed at its tree (`4c70a01`); audited, not reopened.
