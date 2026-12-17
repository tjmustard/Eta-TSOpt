---
id: OPR.0.7.0.49
slice: 49-r43-heldout-diag-tools
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-16 against scaffold (hyper_scope slice create)"
created: "2026-12-16"
intent: "Diagnose slice 46's Pd held-out FAIL (N-Pd formed in the reactant relax) by a rule declared and committed before any run, one relax-only GFN2 job of the start and three starts with the Pd(PH3)2 fragment turned 15, 25 and 35 degrees about C1-C6 away from N; on BUILD ERROR adopt the first clean start in the generator (r_run only) and re-run only the held-out, on REAL MINIMUM stop for TJ; and fix check_cores.py to read .gz frames decompressed and skip __pycache__, and make_core_template.py's refine to take the smallest order of an equal-fit cycle, so slice 46 can resume at its item 6."
depends_on: [OPR.0.7.0.38, OPR.0.7.0.44]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [missions/release-0.7.0/slices/49-r43-heldout-diag-tools/ACCEPTANCE-DECLARED.md, "research/cores/v0.7.0/heldout-diag/**", "research/cores/v0.7.0/heldout/pd/**", research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/make_core_template.py, tools/check_cores.py, tests/data/heldout/pd/r_run.xyz, tests/unit/test_metal_fixtures.py, tests/unit/test_r43_tools.py, tests/unit/test_measure_r14.py, tests/unit/test_measure_r19.py, tests/unit/test_measure_r21.py, tests/unit/test_measure_r22.py, tests/unit/test_measure_r23.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The Pd held-out's N–Pd contact, diagnosed by a rule declared first, and the two core-tool fixes slice 46 needs (R43)

## Intent

Slice 46 stopped at item 6 (builder hand-back row `qitem-20261216064108-e92f241b`; `slices/46-r32-panel-rerun/PROOF.md`):
- **Held-out FAIL `band:relax_graph_changed`.** In `research/cores/v0.7.0/heldout/pd/band/band.json`, the reactant relax formed `[[2, 11]]` `N-Pd`, the product end did not change, and both relaxes converged (r 89, p 97 gradient calls). The first panel's held-out PASS came before slice 44's guard existed.
- **Blocker 1:** `make_core_template.py --run runs2/pd_re_arn/H`, on a PASS run, raises `ValueError: no fixed-point atom order`.
- **Blocker 2:** `check_cores.py check` reports 61 `FAIL:home_path`, all on packed `.xyz.gz` frames, plus 2 gitignored `.pyc` files.

TJ answered **"A"** (advisor row `qitem-20261216064244-46a5c53b`): "Diagnose the held-out first: is the N-Pd contact a build error in the held-out start (as Ar-N was in slice 44) or a real GFN2 minimum? If a build error, fix the start and rerun only the held-out (~20 min host time). Fix the two tool bugs ... in the same small replan, with the spec edit it needs. Then finish 46, then 47 and 17. If the contact turns out to be a REAL GFN2 minimum, stop and row me before choosing B or C."

This slice does three things:
- **(a)** It diagnoses the held-out by a rule that is declared and committed before any run (items 1–3).
- **(b)** On a build error, it fixes the start and re-runs only the held-out (items 4–5).
- **(c)** It fixes the two tools, with tests (item 6). Item 6 does not depend on the diagnosis.

Slice 46 then resumes at its item 6 from the preserved tree (R43).

Mission §2.4 R43; slice 44 (`arn-fix/ARN_FIX.md` and `ACCEPTANCE-DECLARED-R41.md`: the precedent for a placement diagnosis declared first); ADR-0063 (the η² construction rule); ADR-0075 (the end-relax cap).

## 1. The Confidence Mandate

**Score: 9/10.**
- **The held-out facts were measured by resolve with no calculator** (`covalent_graph` radii, `COVALENT_FACTOR = 1.30`), on `tests/data/heldout/pd/` at HEAD `0810b24` and on slice 46's uncommitted `heldout/pd/band/` (backup `~/.hacf/ts-hacf/backups/slice46-stop-20261216/`):

  | geometry | Pd–N | Pd–C1 | Pd–C6 | Pd–Cl | C1–Cl |
  |---|---|---|---|---|---|
  | `r_run.xyz` | 2.584 | 1.950 | 1.950 | 2.822 | 1.715 |
  | `band/r_relaxed.xyz` | 2.377 | 2.217 | 3.115 | 2.545 | 1.745 |
  | `p_run.xyz` | 2.829 | 1.950 | 2.882 | 2.190 | 2.932 |
  | `band/p_relaxed.xyz` | 2.614 | 1.977 | 3.098 | 2.275 | 2.915 |

  The Pd–N graph threshold is 1.30 × (1.20 + 0.71) = **2.483 Å**. The start puts N **0.10 Å outside** it.
  - **The builder followed its own rule.** `build_oa_arcl` takes the C ortho, not N (`ortho = min(i … if sym == "C")`), and places Pd η² over C1–C6 at the radius sum (ADR-0063). Pd is also kept 2.82 Å from Cl, inside the 2.847 Å threshold, so the Pd–Cl contact is in the start's graph.
  - **The geometry forces the contact.** N is C1's other ring neighbour, so an η²(C1, C6) Pd at this height sits about 2.6 Å from N.
  - **The relax moved Pd to C1=N.** Pd went from η²(C1, C6) to Pd–C1 2.22 Å and Pd–N 2.38 Å, with C6 released.
  - **The C8 guard counts this slide** because metal–N bonds are in its scope. The same slide onto a C–H ortho in the panel's `pd_oa_arcl` is a metal–C contact, which C8 ignores.
- **What decides build error against real minimum:** whether a start built by the same rule (ADR-0063: η² through C1 and C6, both contacts at the radius sum), with Pd turned away from N, still relaxes into N–Pd. That is the slice 44 test. Resolve measured the three starts with no calculator: turning the Pd(PH₃)₂ fragment rigidly about the C1–C6 axis by 15°, 25° and 35° away from N gives:

  | turn | Pd–N | Pd–Cl | Pd–C1, Pd–C6 |
  |---|---|---|---|
  | 15° | 2.78 | 2.56 | 1.95 |
  | 25° | 2.90 | 2.39 | 1.95 |
  | 35° | 3.00 | 2.21 | 1.95 |

  Turning further puts Pd on Cl and on H10.
  - The rotation keeps both η² contacts at the radius sum, so ADR-0063's rule is kept.
  - Only `r_run.xyz` would change. `r_key.xyz` (and so AC2's key end points, slice 17), `p_run.xyz`, `p_key.xyz` and `fixture.json` keep their bytes.
- **Blocker 1 is a tie, not a bad run.** Resolve traced `refine` on `runs2/pd_re_arn/H` in-process, with no write:
  - The matcher alternates between `[0, 1, 16, 21, 25, 2, 6, 15, 12]` and `[0, 1, 16, 21, 25, 2, 6, 12, 15]` on every step, until `REFINE_MAX = 8`.
  - Atoms 12 and 15 are the pyrrolyl α-carbons. Both placements fit with `fit_rmsd` 0.8148396991499929 and 0.814839699149993: equal to 1.1e-16 Å.
  - So both orders are optimal on the relaxed reactant, and the fixed-point rule cannot choose between them.
  - `pd_oa_arcl/H`, `pd_oa_arbr/H` and `pd_oa_ari/H` reach a fixed point at the first step, so the fix does not change them.
  - `check_cores.py derive` never re-matches the reactant. It reads `atom_map` and Kabsch-fits (`tools/check_cores.py:239, 471`), so a tied order derives a core.
- **Blocker 2 is a reading error, not a dirty file.**
  - `_home_paths()` (`tools/check_cores.py:326–343`) reads every file under `research/cores` as text with `errors="replace"`, so gzip bytes contain `~/` by chance. Decompressed, the flagged file has no home path (slice 46's PROOF).
  - The `.pyc` files are under `__pycache__/`, which git ignores (`.gitignore` line 11), so they are never committed.
  - No test pins `tools/check_cores.py` or `make_core_template.py` (neither is in a `FROZEN` or `R32_EDITABLE` tuple).
- **Below 10:** the diagnosis outcome is measured here, and a real minimum is a stop for TJ.

## Mini-requirements

1. **Start.** Record `executing` with the Start sha. Copy slice 46's preserved tree as it stands to a scratch directory outside the repository, and work only from that copy for every local read of `runs2/` and `heldout/pd/`. Never move, rewrite or delete a slice 46 file in the working tree except as item 5 says.
   - **(S1) Fixture drift.** Regenerate the Pd held-out into a scratch directory with `make_metal_fixtures.py --rxn pd_oa_arcl --sub heldout --out <scratch>`. All five files must be byte-identical to `tests/data/heldout/pd/`. If they differ, stop: it is a build error of another kind, and it goes back to the lead with the diff.

2. **The declaration, committed before any GFN2** (`missions/release-0.7.0/slices/49-r43-heldout-diag-tools/ACCEPTANCE-DECLARED.md`, committed by explicit path as the slice's first commit). It holds the following, each figure computed by a script with no calculator:
   - **The declared graph facts:**
     - the C8 `scoped_graph` of `r_run`, `r_key`, `p_run` and `p_key`, none holding a Pd–N edge;
     - `fixture.json`'s `active_atoms` `[0, 1, 11]` and `eta2_atoms` `[1, 6]`.

     So N is not meant to coordinate in the declared reaction.
   - **The start facts:** the table of the Confidence Mandate, recomputed.
   - **The candidates.** Each is the generated `r_run` with its metal fragment (Pd and both PH₃, atoms 11–19) turned rigidly about the axis through C1 and C6 by θ. θ takes the sign that increases d(Pd, N), and its magnitudes are **15°, 25° and 35°, in that order**.
     - The function that turns the fragment is written once, in the job script, and the job's files are written with the generator's own `.8f` writer.
     - Per candidate the declaration lists Pd–N, Pd–Cl, Pd–C1, Pd–C6 (the last two within 1e-6 Å of 1.95) and the sha256 of its `r_run` bytes.
   - **The precheck.** A candidate whose `scoped_graph` differs from today's `r_run`'s is dropped and named, and it is not relaxed.
   - **The control.** Today's `r_run` is relaxed as `run_band` relaxes it.
     - It must give 89 gradient calls, coordinates within 1e-6 Å (largest absolute difference) of slice 46's `heldout/pd/band/r_relaxed.xyz`, and `relax_graph_guard` `formed` `[[2, 11]]`.
     - The reference is the copy from item 1, and its sha256 is quoted with the backup's.
   - **The relax** is `run_band`'s end-point relax at the declaration commit: `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=END_RELAX_MAX_STEPS)`. Both names are read from `band_guess.py`, loaded by path, and the script asserts the cap is 500 before any relax. The guard is `band_guess.relax_graph_guard(symbols, start, relaxed)`.
   - **The verdict rule:**
     - **BUILD ERROR:** the control reproduces, and at least one candidate converges with `relax_graph_guard` `None`. The first such candidate in the declared order is adopted.
       - Converged means `relax_converged` true, below `END_RELAX_MAX_STEPS + 1` gradient calls.
     - **REAL MINIMUM:** the control reproduces, at least two candidates were relaxed, and every relaxed candidate converged with `formed` holding the pair `[2, 11]` (`N-Pd`). This is a **stop for TJ** (item 3). No fix is made.
     - **OTHER:** anything else is a stop, and the record goes back to the lead. This covers a control mismatch, a capped relax, another bond change, a calculator error, and fewer than two candidates left after the precheck.
   - **What follows each outcome:** item 4 for BUILD ERROR; item 3's stop for REAL MINIMUM and OTHER.
   - **sha256 of the inputs:** `band_guess.py`, `make_metal_fixtures.py`, the job script, the report script, and the control reference.

3. **The diagnosis job,** `ts-v070-slice49-diag`.
   - **Form:** `hacf-host.py job run --job ts-v070-slice49-diag --ram-mb 2048`, with `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf` and `ETA_TSOPT_XTB` set to eta's xtb 6.8.0. It runs in a clean clone of the declaration commit.
   - **Scripts:** the job script and the report script live under `~/.hacf/ts-hacf/runs/v0.7.0/slice49/`, outside the repository, as in slice 44.
   - **Budget:** at most 4 relaxes (the control and up to 3 candidates), and a wall cap of 1200 s set as the job's limit and checked in the script. Hitting the cap is OTHER.
   - **Resubmission:** nothing is resubmitted after a result. A crash before the first relax that comes from the builder's own setup may be resubmitted once unchanged, and is named as a deviation.
   - **The record:** under `research/cores/v0.7.0/heldout-diag/`, committed, small, deterministic, with no home path.
     - Per case (`control`, `t15`, `t25`, `t35`): its start `r_run.xyz` and its `r_relaxed.xyz`.
     - `HELDOUT_DIAG.md`: the declared facts, then one line per case, `DIAG <case> theta=<deg> start_PdN=<Å> conv=<yes|cap> grads=<n> relaxed_PdN=<Å> relaxed_PdC1=<Å> relaxed_PdCl=<Å> guard=<ok|formed=…;broken=…>`, then `VERDICT <BUILD ERROR|REAL MINIMUM|OTHER> adopted=<case|none>`, the job id, its wall time and its gradient count.
   - **On REAL MINIMUM or OTHER:**
     - Commit the record and the tool fixes (item 6).
     - Record `blocked`, then hand back on the row with `HELDOUT_DIAG.md`'s lines. The lead takes REAL MINIMUM to TJ, who chooses B or C.
     - Items 4–5 are not done, and nothing in slice 46's tree is touched.

4. **BUILD ERROR: the fix,** with no hand edit.
   - **The generator.** `research/cores/v0.7.0/tools/make_metal_fixtures.py` gains a module constant `HELDOUT_PD_TURN_DEG = <the adopted θ>`, with a comment naming R43 and `HELDOUT_DIAG.md`, and the job script's turn function, copied verbatim.
     - In `build_oa_arcl`, only when `metal == "Pd"` and `sub == HELDOUT`, and only after `r_key = separated(...)`, `r_run`'s metal fragment is turned by it.
     - Nothing else changes, Ni's held-out included.
   - **Regenerate** with the command in `tests/data/heldout/pd/fixture.json`.
     - Only `r_run.xyz` changes. Its sha256 must equal the adopted candidate's in the declaration.
     - `git diff --exit-code <Start> -- tests/data/heldout ':!tests/data/heldout/pd/r_run.xyz'` exits 0, and `git diff --exit-code <Start> -- tests/data/metal` exits 0.
   - **Tests:**
     - `tests/unit/test_metal_fixtures.py` gains one test, `test_heldout_pd_turn`: Pd–C1 and Pd–C6 at the radius sum within 1e-6 Å, `scoped_graph(r_run)` equal to the unturned start's, and Pd–N equal to `HELDOUT_DIAG.md`'s adopted `start_PdN` to 1e-3 Å. Its goldens are unchanged.
     - `make_metal_fixtures.py` is in `R32_EDITABLE`, so the five files that define `R32_TAGS` (`tests/unit/test_measure_r14.py`, `test_measure_r19.py`, `test_measure_r21.py`, `test_measure_r22.py` and `test_measure_r23.py`) change that one line to `R32_TAGS = ("(OPR.0.7.0.34)", *(f"(OPR.0.7.0.{n})" for n in (*range(38, 48), 49)))`, and the comment above it gains "49 (R43)".
     - Nothing else in those files changes.
     - These edits and the generator are one commit whose subject ends `(OPR.0.7.0.49)`.

5. **BUILD ERROR: the one held-out re-run,** `ts-v070-slice49-heldout`.
   - **Move the old record out first.** Slice 46's FAIL record `research/cores/v0.7.0/heldout/pd/` moves to `~/.hacf/ts-hacf/runs/v0.7.0/slice49/heldout-pd-start0/`, kept, with its sha256 list, as slice 46 kept its killed `pd_oa_ari` partial. `HELDOUT_DIAG.md` quotes its `band.json` facts.
   - **The job:** slice 46 item 4's held-out line (`run_metal.py --heldout pd`, no `--root`, the same env), run in a clean clone of item 4's commit. Its run directory is placed at `research/cores/v0.7.0/heldout/pd/`.
   - **Pack:** `uv run --frozen python -I research/cores/v0.7.0/tools/traj_pack.py research/cores/v0.7.0/heldout/pd`, exit 0. A `TRAJ_CAP` line is a stop, as in slice 46 item 5.
   - **One attempt.** The verdict is recorded as it reads, `soft_mode_along_active` included. A FAIL is not this slice's stop: slice 46's stall rule (its item 6) reads it.
   - **Not committed here.** The new `heldout/pd/` stays in the tree, packed, for slice 46 item 10 to commit with the panel. Committing it here would break `test_check_heldout_planted_and_rerun` before slice 46 item 9 re-expresses that pin.
   - **Quoted in `HELDOUT_DIAG.md` and PROOF.md:** the job id, its wall time, its exit, the `RUN` line, `verdict.json`'s verdict and reason, and `check_heldout.py`'s Pd line.

6. **The two tool fixes,** with tests in a new `tests/unit/test_r43_tools.py`, done whatever the diagnosis gives.

   **6a. `tools/check_cores.py`, `_home_paths()`:**
   - A file whose name ends `.gz` is read through `gzip.open` and tested on its decompressed text (`utf-8`, `errors="replace"`). A `.gz` that does not decompress is reported as dirty, never skipped.
   - A path with a `__pycache__` component is skipped. **Why:** git ignores it (`.gitignore` line 11) and it is never committed; the check guards committed records.
   - Every other file is read as today. `_HOME_PARTS`, the template-record test and every other check are unchanged.
   - **Tests:**
     - a `.gz` whose decompressed text holds `/home/` is flagged;
     - a `.gz` whose compressed bytes hold `~/` but whose text holds no home part is not flagged. The bytes are found deterministically in the test, from `gzip.compress(..., mtime=0)` over a fixed seed range;
     - an undecompressable `.gz` is flagged;
     - a home path under `__pycache__/` is not flagged, and the same file outside it is.

     Each test monkeypatches the module's `CORES_DIR` to `tmp_path`.

   **6b. `research/cores/v0.7.0/tools/make_core_template.py`, `refine`.** The fixed-point rule stays, and `REFINE_MAX` stays 8. One case is added.
   - **The tie.** When the matcher returns an order already visited, the orders from that visit to now form a cycle. If every match inside the cycle has the same `fit_rmsd` to within `TIE_RMSD_ANG = 1e-9` (a module constant), `refine` returns the lexicographically smallest order of the cycle.
   - **Why:** each such order is a placement the matcher finds optimal on the run's own reactant, which is what the tie-break asks for, and the smallest one is deterministic.
   - **Otherwise:** a cycle with unequal fits, or no fixed point within `REFINE_MAX`, still raises `ValueError("no fixed-point atom order")`.
   - **The module docstring's Tie-break bullet** gains that sentence.
   - **Tests** use a stub matcher with no calculator:
     - a fixed point returns as today;
     - a 2-cycle with equal fits returns the smaller order;
     - a 2-cycle with fits 1e-6 apart raises.
   - **Proof on real data,** from the scratch copy only:
     - `template_of` on `pd_re_arn/H` returns `atom_map` `[0, 1, 16, 21, 25, 2, 6, 12, 15]`;
     - on `pd_oa_arcl/H`, `pd_oa_arbr/H` and `pd_oa_ari/H`, its JSON is byte-identical to the `template.json` slice 46 wrote there.

   **Commits.** Both fixes and `tests/unit/test_r43_tools.py` are one commit whose subject ends `(OPR.0.7.0.49)`.

7. **The oracle** runs in a clean clone of the slice's last commit, not in the working tree. Slice 46's uncommitted records and merged `motif_priors.json` are not in that clone (slice 46's PROOF: they turn the oracle red until its pins land).

## 3. Implementation Plan (Task List)

- [ ] Item 1: `executing`, the scratch copy, the drift check (S1).
- [ ] Item 2: write the job and report scripts and the declaration; commit the declaration first.
- [ ] Item 6: both fixes and their tests; commit them (tagged).
- [ ] Item 3: the diagnosis job; write `heldout-diag/`; judge by the declared rule; commit the record.
- [ ] REAL MINIMUM or OTHER: record `blocked`, then hand back. BUILD ERROR: item 4 (commit, tagged), then item 5.
- [ ] Item 7: the oracle in a clean clone; `executed`; hand back.

## 4. The Negative Space (Constraints)

- **DO NOT** run any GFN2 before the declaration commit exists, or outside the host queue.
- **DO NOT** run more than the two jobs named here (the diagnosis job, ≤ 4 relaxes and ≤ 1200 s; then, only on BUILD ERROR, the one held-out job). Do not add a candidate, change θ, retry a relax, or resubmit after a result.
- **Host window:** tj-intel reboots 15:00–17:00Z on 2026-12-16, and every job must end by 14:30Z.
  - The diagnosis job's latest start is 14:10Z.
  - The held-out job's latest start is 13:50Z: slice 46's took 19.5 min, and the rest is margin.
  - A job that cannot start by then is not submitted, and the builder waits for the advisor's all-clear.
- **DO NOT** fix the start on any outcome but BUILD ERROR, or choose between TJ's B and C.
- **DO NOT** change `r_key.xyz`, `p_run.xyz`, `p_key.xyz` or `fixture.json` of any held-out, any panel fixture, Ni's held-out, ADR-0063's radius-sum contact, the C8 guard's scope, `END_RELAX_MAX_STEPS`, or any relax setting.
- **DO NOT** loosen either tool beyond item 6. That rules out a `REFINE_MAX` change, a cycle accepted with unequal fits, a gap for a PASS run, a `_HOME_PARTS` change, and skipping any file that is not a `.gz` or under `__pycache__`.
- **DO NOT** commit anything under `research/cores/v0.7.0/runs2/` or `heldout/pd/`, `motif_priors.json`, or a slice 46 file (`PROOF.md`, `PROGRESS.md`). Never stage another seat's file, and never use `git add -A`.
- **DO NOT** edit `src/`, `run_metal.py`, `band_guess.py`, `panel_report.py`, `build_core_table.py`, `traj_pack.py`, or slice 46's tests.
- **DO NOT** read the first panel's backup as a result, or `spec/archive/` or `tests/candidate_outputs/`.
- **DO NOT** write an absolute or home path into a committed file.

## Proof contract

- [ ] Item 1's drift check: the five regenerated files byte-identical (sha256 quoted).
- [ ] **The declaration came first:** the commit adding `ACCEPTANCE-DECLARED.md` is an ancestor of the diagnosis job's start, named by sha, and the job script's sha256 at the run equals the declared one.
- [ ] The diagnosis job: id, wall time (≤ 1200 s), relax count (≤ 4), every `DIAG` line and the `VERDICT` line quoted from `HELDOUT_DIAG.md`.
- [ ] On BUILD ERROR: `r_run.xyz`'s sha256 equals the adopted candidate's; item 4's two `git diff --exit-code` commands exit 0; `test_heldout_pd_turn` and `test_changed_only_by_r32_slices` (all five files) PASSED; the held-out job's id, wall time, exit, `RUN` line, verdict and `check_heldout.py` Pd line; `traj_pack.py` exit 0 and `heldout/pd/traj/MANIFEST.json`'s sha256.
- [ ] On REAL MINIMUM or OTHER: `blocked` recorded, the `VERDICT` line quoted, and `git status --short -- research/cores/v0.7.0/heldout/pd tests/data` unchanged from the Start.
- [ ] `tests/unit/test_r43_tools.py` PASSED, every test named; the `pd_re_arn/H` `atom_map` and the three byte-identical templates quoted.
- [ ] `check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json`, run on the working tree with slice 46's records present: zero `FAIL:home_path` (quoted). Other `FAIL` lines from the unbuilt Pd table are slice 46's and are only listed.
- [ ] `git diff --exit-code <Start> -- src/ research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/panel_report.py research/cores/v0.7.0/tools/build_core_table.py` exits 0.
- [ ] The slice oracle exits 0 in a clean clone of the last commit.

## Source material

- Mission §2.4 R43 (this replan); R32 (C8), R40, R41 (ADR-0075), R42; slice 46's PROOF.md (uncommitted, backup `~/.hacf/ts-hacf/backups/slice46-stop-20261216/`, `SHA256SUMS` inside).
- TJ's "A" (advisor row `qitem-20261216064244-46a5c53b`); the lead's stage row `qitem-20261216064346-416f95890dc57772`; the builder's hand-back row `qitem-20261216064108-e92f241b`.
- Slice 44: `research/cores/v0.7.0/arn-fix/ARN_FIX.md` (the three placements, then the donor), `slices/44-r32-arn-fixtures-guard/ACCEPTANCE-DECLARED-R41.md` (the declaration's form).
- ADR-0063 (η² through the two named atoms at the radius sum; the Pd–Cl capture), ADR-0060 (the held-out rule, F27), ADR-0075.
- Code: `research/cores/v0.7.0/tools/make_metal_fixtures.py` (`build_oa_arcl`, `eta2_place`, `separated`, `write`), `band_guess.py` (`run_band`, `scoped_graph`, `relax_graph_guard`, `END_RELAX_MAX_STEPS`), `make_core_template.py` (`refine`, `REFINE_MAX`), `tools/check_cores.py` (`_home_paths`, `_has_home_part`); `src/eta_tsopt/coords/constants.py` (`COVALENT_FACTOR`, radii).
- **Licence:** all inputs are this project's own code and generated structures; no third-party code or data is read.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R43, 2026-12-16). Stop points: S1 fixture drift; the declared verdict REAL MINIMUM (TJ: B or C) or OTHER; a job that cannot end by 14:30Z on 2026-12-16 (wait for the advisor's all-clear); the held-out pack's `TRAJ_CAP`.

## Dependencies

- OPR.0.7.0.38 (38-r32-panel-tooling): `make_core_template.py`, the generator's Pd builders and the fixtures this slice reads.
- OPR.0.7.0.44 (44-r32-arn-fixtures-guard): the C8 guard (`relax_graph_guard`, `scoped_graph`), `END_RELAX_MAX_STEPS = 500` (ADR-0075), the pyrrolyl `pd_re_arn` template row, and the declared-first diagnosis this slice follows.
- Reads slice 46's uncommitted tree (`runs2/`, `heldout/pd/`) from a scratch copy only; slice 46 depends on this slice (R43).
