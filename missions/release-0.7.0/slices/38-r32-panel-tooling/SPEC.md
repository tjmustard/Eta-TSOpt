---
id: OPR.0.7.0.38
slice: 38-r32-panel-tooling
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Restore slice 12's reusable Pd panel tooling (the generator's four new Pd builders, the core-template, core-table and panel-report tools, the 20 Pd fixtures and their tests) by byte copy from the halt backup with every sha256 checked, and re-express the ten frozen-tool pins (plus run_metal.py's four) in test_measure_r14-r23 so that only commits of slices 34 and 38-47 may change those paths, restoring nothing else of slice 12's tree."
depends_on: [OPR.0.7.0.35]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/build_core_table.py, research/cores/v0.7.0/tools/make_core_template.py, research/cores/v0.7.0/tools/panel_report.py, "tests/data/metal/pd_oa_arbr/**", "tests/data/metal/pd_oa_ari/**", "tests/data/metal/pd_re_arar/**", "tests/data/metal/pd_re_arn/**", tests/unit/test_metal_fixtures.py, tests/unit/test_v070_runs.py, tests/unit/test_measure_r14.py, tests/unit/test_measure_r19.py, tests/unit/test_measure_r21.py, tests/unit/test_measure_r22.py, tests/unit/test_measure_r23.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Slice 12's reusable panel tooling, restored from its halt backup, and the frozen-tool pins re-expressed for the R32 slices (12a)

## Intent

Slice 12 ran the first Pd panel and halted uncommitted (mission §2.4 R31). Its run results are superseded (R32 F7), but its tooling is reused by every R32 slice: the four new Pd fixture types, the generator's builders for them, the core-template, core-table and panel-report tools, and their tests. The lead restored the live tree to HEAD after taking a backup.

This slice restores that tooling **by byte copy from the backup, with sha256 checks**, and nothing else of slice 12's tree. It also re-expresses the pins that make those files unchangeable, so that slices 39–47 can edit `make_metal_fixtures.py`, `band_guess.py`, `run_metal.py` and `test_metal_fixtures.py` without halting on an earlier slice's test (the R26/R27 trap).

Mission §2.4 R32 (F7, the slice table: "12a panel tooling … the ten frozen-tool pins") and R34; the resolve stop report `qitem-20261213132355-b1f0257a` ("test_measure_r14/r19/r21/r22/r23 (10)").

## 1. The Confidence Mandate

**Score: 9/10.**
- **Proved by resolve at `67f6e71`,** in a scratch clone with items 1–4 applied exactly as written here:
  - before item 4, `pytest` on `test_metal_fixtures.py`, `test_v070_runs.py` and `test_measure_r14/r19/r21/r22/r23.py` gave **10 failed, 424 passed**. The 10 were exactly `test_frozen_tools_unchanged[make_metal_fixtures.py]` and `[test_metal_fixtures.py]` in each of the five files;
  - with item 4 applied and the whole committed as one `(OPR.0.7.0.38)` commit, those files plus `test_band_guess.py`, `test_measure_2r.py` and `test_measure.py` gave **497 passed**; `ruff check` and `ruff format` passed on every touched file. The full-suite result is in R34.
- **The backup is intact:** `untracked.tgz` sha256 `ecfbcb20…ae283` (as the lead's row states) and `tracked.patch` sha256 `c54a256a9c079170edfab27fc5ed32529776eb91759543755b3c4328895af009`.
- **Below 10:** item 4's third check (working tree equals HEAD) fails while an R32 slice's edit to one of these paths is uncommitted. That is R27's existing behaviour; such a slice runs its oracle after committing (stated in item 4).

## Mini-requirements

1. **Check the backup first.** In `~/.hacf/ts-hacf/backups/slice12-halt-20261214/`:
   - `untracked.tgz` sha256 = `ecfbcb204fc0635906bcb823cdd45fd4056e1b4b998a828ce79162bd172ae283`;
   - `tracked.patch` sha256 = `c54a256a9c079170edfab27fc5ed32529776eb91759543755b3c4328895af009`.

   On a mismatch, stop: nothing is restored.

2. **Restore three tracked files from `tracked.patch`,** with `git apply --include=<path>` for exactly these paths, and only if each blob at Start is the patch's base:

   | path | base blob at Start | sha256 after |
   |---|---|---|
   | `research/cores/v0.7.0/tools/make_metal_fixtures.py` | `56139ac` | `53db47436bd5be82107848aeb1e02aa1d7d797d33399c6257908260d48fb702c` |
   | `tests/unit/test_metal_fixtures.py` | `c050d61` | `c36996dcaf55154df9753274f5fc86665c5b11f373acf6ea5fdc16fe091b3a17` |
   | `tests/unit/test_v070_runs.py` | `8a532ab` | `9b157f7dd4d720c8cb6f4389de1758525988e1d77901f3c795b18c6dcecd192f` |

   The generator gains `pd_oa_arbr`, `pd_oa_ari`, `pd_re_arar` and `pd_re_arn` (`build_oa_arcl`'s halide argument, `build_pd_re`, `_fragment`, `NO_HELDOUT`, the sorted `subset` bond pairs). `test_metal_fixtures.py` gains their key and run goldens. `test_v070_runs.py` gains slice 12's six tool tests (core template rule, SMARTS, template of the committed `pd_oa_arcl/H` run, the stall verdict, the core-table merge, the panel-record regeneration).

3. **Restore by `tar xzf` of named members from `untracked.tgz`:**
   - `research/cores/v0.7.0/tools/build_core_table.py`, sha256 `42ced22ec31757e61492c66c2df935f472ffbb786104dc0b40ea2888ebc8a8d7`;
   - `research/cores/v0.7.0/tools/make_core_template.py`, sha256 `f89c142e56a0a4e86878c5d572e813b68e49cda5c14b33df353ebfc29bebdefd`;
   - `research/cores/v0.7.0/tools/panel_report.py`, sha256 `0a8023a262bffacabaf701eb5edb23e3cd766c3ddf537eb0a37b1c4dd89f8236`;
   - `tests/data/metal/pd_oa_arbr/`, `pd_oa_ari/`, `pd_re_arar/` and `pd_re_arn/`: 4 types × 5 substituents × 5 files = **100 files**. From the repository root, `find tests/data/metal/pd_oa_arbr tests/data/metal/pd_oa_ari tests/data/metal/pd_re_arar tests/data/metal/pd_re_arn -type f | sort | xargs sha256sum` gives a 100-line listing whose own sha256 is `901447b7c8cf520e283d8b08310fb1152821442e40a4aac766c113a3c402726a`.

4. **Re-express the pins** (R26/R27's form, widened; R34). Each of `tests/unit/test_measure_r14.py`, `_r19`, `_r21`, `_r22` and `_r23.py` changes as follows:
   - **`FROZEN`:** `make_metal_fixtures.py` and `test_metal_fixtures.py` leave it, and so does `run_metal.py` where it is listed (r19, r21, r22, r23). They are the ten frozen-tool pins, plus four on `run_metal.py`.
   - **`SLICE_34` becomes `R32_EDITABLE`:** its existing paths plus the ones that left `FROZEN`.
   - **`R32_TAGS`** is added: `("(OPR.0.7.0.34)", *(f"(OPR.0.7.0.{n})" for n in range(38, 48)))`.
   - **`test_changed_only_by_slice_34` becomes `test_changed_only_by_r32_slices`,** parametrized over `R32_EDITABLE`, with R26's three checks:
     - the blob at that file's Start equals the blob at `d57b3d8`;
     - every commit in `d57b3d8..HEAD` touching the path has a subject ending in one of `R32_TAGS`;
     - the working tree equals HEAD.

   **Why:** the pins protect that each earlier slice's runs were made by the tool at its Start, and the first check still proves it. The commit rule names the slices R32 reserved because 39, 40 and 44 edit `band_guess.py`, `make_metal_fixtures.py` and `test_metal_fixtures.py`, and 46 will likely edit `run_metal.py`. Each of them would otherwise halt on these tests, as slices 34 and 12 did. This slice also edits r14–r22, which later files pin; the same rule covers that.

   **For later slices:** a slice that edits a path in `R32_EDITABLE` commits with its own tag, then runs its oracle (the third check fails while the edit is uncommitted).

5. **Not restored** (superseded, or slice 46's):
   - the shipped tables (`conserved_cores.json`, `motif_priors.json`);
   - the hunks of `test_computed_priors.py`, `test_core_schema.py` and `test_shipped_priors.py`;
   - every run record (`research/cores/v0.7.0/runs/pd_*`, `heldout/pd/`), `STALL.md` and `PANEL.md`;
   - slice 12's spec and progress hunks, `docs/ROADMAP.md`, `lore/MAP.md` and ADR-0071 (other seats' work).

6. **Commit by explicit path** (as slice 37 item 5). The tree holds other seats' uncommitted `docs/ROADMAP.md`, `lore/MAP.md`, ADR-0071, `spec/` and `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`. Never stage them, and never stash, checkout, reset, `git add -A` or `git commit -a`.

## 3. Implementation Plan (Task List)

- [x] Item 1: both sha256 checks. Quote them in PROOF.md.
- [x] Item 2: `git rev-parse HEAD:<path>` for the three bases, `git apply --include=…`, then the three sha256s.
- [x] Item 3: `tar xzf … <members>`, then the three tool sha256s and the 100-file listing's sha256.
- [x] Run the restored tests and see exactly the ten `test_frozen_tools_unchanged` failures.
- [x] Item 4 in the five files. `ruff format`, then commit by item 6.
- [x] Run the oracle on the committed tree (host job), and record the counts.

## 4. The Negative Space (Constraints)

- **DO NOT** restore anything item 5 lists, or any path not named in items 2–3.
- **DO NOT** edit a restored file's bytes: the sha256s in items 2–3 are the oracle. Formatting differences are a stop, not a fix.
- **DO NOT** run a calculator, GFN2 or `run_metal.py`.
- **DO NOT** change any test in r14–r23 other than item 4's tuples and the one renamed test.
- **DO NOT** stage another seat's file.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [x] Both backup sha256s match (item 1), quoted.
- [x] The three base blobs, the three post-apply sha256s, the three tool sha256s and the listing sha256 `901447b7…726a` match, quoted.
- [x] Before item 4: exactly the ten `test_frozen_tools_unchanged` failures in r14–r23, quoted by id.
- [x] After item 4, committed: `test_metal_fixtures.py`, `test_v070_runs.py`, `test_measure_r14/r19/r21/r22/r23.py` and `test_band_guess.py` pass. The full oracle exits 0.
- [x] `git show --stat HEAD` lists only items 2–4's paths and this slice's spec files.
- [x] `git status --porcelain` shows the other seats' files as at Start.

## Source material

- The backup: `~/.hacf/ts-hacf/backups/slice12-halt-20261214/` (`tracked.patch`, `untracked.tgz`, `untracked.list`, `status.txt`).
- Mission §2.4 R26, R27, R31, R32 and R34; the stop report `qitem-20261213132355-b1f0257a`.
- `tests/unit/test_measure_r14.py`, `_r19`, `_r21`, `_r22`, `_r23.py` (`FROZEN`, `SLICE_34`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 1, R34)

## Dependencies

- OPR.0.7.0.35: the last audited slice, as ordering only (R32's table: after 35). Slice 12 stays blocked and is closed when slice 46 compiles (R32).
