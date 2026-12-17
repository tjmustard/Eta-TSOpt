# PROOF - OPR.0.7.0.36 Why the constrained relaxation fails on Pd (2:direct and the scan), measured on three runs

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start (HEAD) = `9eee820` on `feature/v0.7.0-library-expansion`. Commits: `038ec55` (`DIAGNOSIS3.md`, the only file); then the audit-ready commit (this file, progress, ticked SPEC, mission progress and note, ledger). Scratch dir (outside the repo): `.hacf/ts-hacf/runs/v0.7.0/diagnosis3/` under the host state root; no path of it is in any committed file.

- **Item 1, inputs (sha256, copied before any job; `sha256sum -c` re-run before the report: 0 mismatches; each copy `cmp`-equal to its source at copy time):**
```
4fd473ef3da555f0526dd29d713a3658c86f2b34c4e7f14a30d158ae98912cec  ./pd_oa_arbr/H/band/guess.xyz
af2d4a500902f6832e26a8f4e2dce760a2d5ad1b9323f957fc1528afe4150c9e  ./pd_oa_arbr/H/band/p_relaxed.xyz
4ccf98fd23e0f3e73dcd240cecc63ae7e1e767e4915bce1152bb09654d7447c4  ./pd_oa_arbr/H/band/r_relaxed.xyz
c12611bab0781eaecb36f9a97e3b6a0be07a97948de87797cb51a0ad5c563ea5  ./pd_oa_arbr/H/route/result.json
7d790d4cac1925bff8d8d456aff57d1683a3899f398a8b84b16af074b88f18a6  ./pd_oa_arbr/H/run.json
46f5c9733ff00ec8c71923f5bc2f7fb107ffe770d769b158b6da51a614f387fa  ./pd_oa_arcl/Me/band/guess.xyz
624e8dd05f503cff60d20f5c94a0a62b8bde0281daac66d8a3061dabd31fd456  ./pd_oa_arcl/Me/band/p_relaxed.xyz
69ad77b98fb137ed5daa30fa05f01472d02bd16d3b4a43f094b564d9b441af4e  ./pd_oa_arcl/Me/band/r_relaxed.xyz
7219ae31dec0219749e998b89d933af2acd22eb4dd49c3388026b0b0a250bafe  ./pd_oa_arcl/Me/route/result.json
5b31132656175f4c42d634982de68f20e8d3d53ea6c0f0dc6724d4bb4fd2f53e  ./pd_oa_arcl/Me/run.json
21c13ae8954321b3d956ea4c302f963d90d5e624935504a2e6d7aaef4f3966ab  ./pd_oa_ari/H/band/guess.xyz
5828ccaa0105bc884ba2946f03969d8b33494ef5610c27ffb2d9eef04c6303d5  ./pd_oa_ari/H/band/p_relaxed.xyz
0a893435f0af52c237ddbca7eeaf4bb863759bd67b70ea9cf75c3582579cfb34  ./pd_oa_ari/H/band/r_relaxed.xyz
75a5272ab0cb79b8cadbfa8e64ed271f11274a2497f028b8e7858961ba4e9c7f  ./pd_oa_ari/H/route/result.json
ad7a569789c2886960fab362fdd37c6adb2933e299fda56f4610da5e75343615  ./pd_oa_ari/H/run.json
```
  Item 3's other 21 untracked panel rows and the held-out were read from the lead's backup archive (sha256 prefix `ecfbcb204fc0`, verified by the lead's value), extracted read-only; the three pinned runs' `run.json` are byte-equal to it.
- **Host jobs** (`heavy-job.log`): `ts-v070-diag3-pd_oa_arcl-Me` attempt 1 03:17:27-03:25:47Z exit 1 (scratch-script bug, below), attempt 2 03:26:01-03:44:10Z exit 0, 3035 gradients / 2 Hessians; `ts-v070-diag3-pd_oa_arbr-H` 04:52:25-05:07:43Z exit 0, 2976 / 2; `ts-v070-diag3-pd_oa_ari-H` 05:23:05-05:35:50Z exit 0, 2554 / 2. All within 8000 gradients and 7 Hessians; none tripped the budget; no `exit: 75`.
- **Fidelity (item 4):** every figure matches the record on all three runs, both stages (`R3_*.md` fidelity lines: probe gradients 201 / 201 / 558 and outcome `probe_not_converged`; scan gradients 953 / 1128 / 610, `relaxation_failed`, `max_steps`, records 7 / 9 / 5, brackets equal). No variant is `unanchored`.
- **Report shape:** `grep -n '^## ' research/cores/v0.7.0/DIAGNOSIS3.md` lists the nine headings in item 7's order; `wc -l` 154 (145 before audit fix 1). `## The record` has 25 Pd rows (23 panel runs from the backup, the committed `pd_oa_arcl/H` contrast, the held-out) plus the Ni, Pt, Rh and two `measure-r28` lines. `## Variants` has 33 rows (6 relaxations x V0-V5, V3 probe only); no V6. Every claim line carries a `[confidence; source]` tag; the record table carries one tag for its rows. No home or absolute path: `grep -nE '/home/|~/' research/cores/v0.7.0/DIAGNOSIS3.md` prints nothing.
- **Nothing else changed:** `git diff --name-only 0733f67..038ec55` prints only `research/cores/v0.7.0/DIAGNOSIS3.md`. (`9eee820..038ec55` also lists the lead's own replan and lore commits, 49 other paths, none mine; `git diff 9eee820..038ec55 -- src tests` is empty.) Slice 12's uncommitted files were restored by the lead mid-run, so `git status --porcelain` no longer equals the Start listing (`status-at-start-slice36.txt`): the difference is exactly those files, now committed by the lead under `closed/`; I never edited, staged or committed any of them.
- **Oracle,** host job `ts-v070-diag3-oracle` (`--ram-mb 4096`), 05:44:34-05:49:21Z, in a clean clone of `038ec55` (`oracle.sh`): `uv sync --frozen` 0; `uv run pytest tests/unit tests/integration -q -p no:cacheprovider` **1917 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (678 files); `mypy` 0 (54 files); job exit 0.
- **Scratch scripts** (not committed):
  - `diag3.py` sha256 `2d3bf8260c02429db384bc654f828d7179a191afdd3aed2557639ec2ab56a07a`
  - `read_record.py` sha256 `264d6db08a68d6b8eebf019018eef4c6930d5aa1dbdb9f77542aad339d82221a`
  - `read_trace.py` sha256 `a24a86f59083cfd19895c9782dd8a8425a943dd4d963a4bf2d8573125e13ee9f`
  - `read_variants.py` sha256 `f10f763bcfb23fa4535033f5ae41822d2ca9b576baab98b8ebbb4d4f0a48222f`
  - `make_tables.py` sha256 `204213efaa1e14f00e124764664fcd7d8b96e84adc193cb417ea24ce3c22bec2`
  - `feas.py` sha256 `f80f26607eb513f3f42cc79a0039bca7ca4718a2f5c15eac7336117a00b064fe`
  - `build_report.py` sha256 `5e916e0d8bb999e13123118e82fb7b073f3b7bd0ecda242d80b090888f5c8039`
  - `oracle.sh` sha256 `bc2506f791c6360aa1b72d2edbad19a420538aa0cd0afbdd9c65ba9c83c6cf10`
- **Licence log.** No third-party code, dataset or paper was read (2026-12-14). xtb 6.8.0 ran as a binary; numpy and this project's own package were imported, not read. Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.
- **Ledger.** `ensure-node --from-spec` exited 0 (`library: written`; `DIAGNOSIS3.md` added to its files). `hypergraph_updater.py --from-diff 9eee820 --apply --slice OPR.0.7.0.36 --json` exited 0: `library` dirty, `router` needs_review (flagged from the range, which holds the lead's commits; I changed no `src/`); unmapped paths were the slice and mission progress files, the ledger, `spec/archive/**`. Code-graph status `stale_index` (reported, not blocking).

## Deviations for the auditor

1. **Backup reads (lead-caused).** Item 3's 21 untracked panel rows and the held-out were read from the lead's backup archive, because the lead's restore removed the live run directories at 03:03Z after verifying the tree equal to the backup. The lead approved it by message.
2. **Job 1 attempt 1 exited 1** on a bug in my scratch script (`list.index` on dicts holding numpy arrays) after the probe replay finished and was saved. I fixed that line and resubmitted; the script resumed, the probe replay was not rerun, and the scan replay ran once more. The lost scan replay's calculator time was spent twice; no variant setting changed. Setup failure, not a product defect.
3. **Progress events late.** `--event executing` was recorded after the work (detail says so), then `executed`.
4. **Proof-contract item 9 reads `30dbd2b..HEAD`;** I used `0733f67..038ec55` (my commit) because `30dbd2b..HEAD` holds later commits of the lead.
5. **Ratio rule vs reading.** The 2:direct probe on `pd_oa_ari/H` reads "rising" by item 6's rule (ratio 135) because of a transient spike at the cap; it converges in 277 steps under V1. The report says so.
6. **`docs/ROADMAP.md`** has an uncommitted change that is not mine; not staged.

## Artifacts

- proof/36-qa.md - qa PASS: Replays match the record on 3 runs; the 200-step cap stops all 6 relaxations and V1 converges them; R1/R3 re-run identical

## Residue / caveats

- Only the first failing relaxation per stage was varied; displaced probe tasks and later scan points on these runs, and the 21 other Pd runs, are untested under the proposed 500-step cap.
- The proposed unit test pins the setting only; convergence is proven by the GFN2 acceptance in the fix slice.
- Untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/active/`, `spec/archive/` are not this slice's and were left alone.

## Audit fix, iteration 1

`## Trace` now lists each relaxation's five top primitives with type, atoms, value and F/H/S flags (data from `R2_*.json`); Summary line 4 corrected (a torsion through a frozen atom is in all six lists); `## Proposed fix`'s test now reads the two constructors' `max_relax_steps` defaults with `inspect.signature` (no diagnostics key, fix = the two defaults only); `## Reproduce` says `read_record.py` takes the project root. `DIAGNOSIS3.md` is now 154 lines, nine headings in order, no home path. Markdown only: the oracle was not rerun (`src/`, `tests/` unchanged; `038ec55` oracle stands).
