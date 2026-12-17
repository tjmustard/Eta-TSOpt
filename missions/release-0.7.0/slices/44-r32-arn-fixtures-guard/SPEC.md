---
id: OPR.0.7.0.44
slice: 44-r32-arn-fixtures-guard
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Add to band_guess.py a relax-graph guard scoped as TJ chose (C8: bonds with neither atom the metal plus the metal's P, N and halide bonds, metal-carbon contacts ignored) that stops a run before the band with relax_graph_changed, prove it on the first panel's ends with no calculator (exactly the four N-P runs stop), then (R41, TJ A) raise band_guess.py's end-point relax cap to 500 (END_RELAX_MAX_STEPS, ADR-0075) and re-run pd_re_arn's pyrrol-1-yl donor in one GFN2 host job of at most 10 relaxes and 2400 s, adopting it when all 10 ends converge, pass the guard and the two ends capped before reach the declared product graph (regenerating the five fixtures with their 3-key golden kept and renaming the type's template in make_core_template.py), else keeping NH2 and the guard and committing only the record (TJ's B)."
depends_on: [OPR.0.7.0.38]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/band_guess.py, research/cores/v0.7.0/tools/make_metal_fixtures.py, research/cores/v0.7.0/tools/make_core_template.py, research/cores/v0.7.0/tools/check_relax_guard.py, "tests/data/metal/pd_re_arn/**", "research/cores/v0.7.0/arn-fix/**", tests/unit/test_relax_guard.py, tests/unit/test_band_guess.py, tests/unit/test_metal_fixtures.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Ar-N fixtures the relax does not rebond, and a scoped relax-graph guard on every run (TJ #8; W08)

## Intent

TJ, decision 8: the Ar-N fixtures must be built so that the relax does not invent an N–P bond.

Every `pd_re_arn` fixture puts N 3.00 Å from a cis P (`r_run.xyz`). After the first panel's GFN2 relax, 4 of 5 reactants had N–P 2.14–2.26 Å (H, Me, OMe 2.14; CF3 2.26; F 2.96). Those four runs carried an `N–P` change in their run diff (the draft §1 and §5.7). `build_pd_re` puts Ar on +x and NH₂ on +y, and the phosphines on −x and −y. So N sits at 90° to a P, at `√(r_PdN² + r_PdP²)` ≈ 3.0 Å.

This slice does three things:
- adds a **relax-graph guard** to `band_guess.py`, scoped as TJ chose (C8, TQ2 A): every bond with neither atom the metal, plus the metal's P, N and halide bonds, with metal–carbon contacts ignored. A run whose relax changes a scoped bond stops before the band;
- proves the guard on the first panel's ends with no calculator;
- **(R40, R41)** replaces the `pd_re_arn` donor with pyrrol-1-yl and regenerates its 5 fixtures, if pyrrolyl passes with the end relax at 500 steps; otherwise keeps NH₂ and the guard (TJ's B).

**Items 1–2 are built and closed** (built at `3801700`, audited PASS at `19a9978`, `proof/44-qa.md`). The first item 3, three NH₂ placements in host job `ts-v070-slice44-arn`, stopped: none kept N–P open on all 10 ends (`arn-fix/ARN_FIX.md`). TJ chose "D: Different N donor" (advisor row `qitem-20261214154803-055e03b0`), then, on the proposal `missions/release-0.7.0/R44_arn_donor_proposal.md` (`300ae01`), **"A: Pyrrolyl, then acetamidate (Rec)"** (advisor row `qitem-20261214155153-8d41230c`). **R40** recompiled items 3–6 to that choice.

**The R40 donor job stopped** (`ts-v070-slice44-donor`, `c38b6ca`; `ARN_FIX.md`, sections "Donor pyrrolyl" and "Donor acetamidate"):
- **pyrrolyl:** the C8 guard read `ok` on all 10 ends, but OMe p and F p stopped at 201 gradient calls, the end relax's 200-step cap (`GeodesicMinimizer`'s default, which `band_guess.py` takes);
- **acetamidate:** O–P formed at 4 reactant ends, and 4 ends stopped at the cap. **It is closed and not retried.**

TJ then answered, verbatim, **"A: Pyrrolyl, cap 500 (Rec)"** (advisor row `qitem-20261214190343-64d03a9a`). **R41** recompiles items 3–6 to that choice: one declared host job re-runs the 10 pyrrolyl ends with `band_guess.py`'s end-relax cap at 500. If it fails, TJ's B follows with no new question: NH₂ and the guard stay, and `pd_re_arn`'s four N–P reactants report `relax_graph_changed` in slice 46's panel.

**Why the donor, not the placement:** bound to Pd, the amido N of `Pd–NH₂` keeps a free, localised, unhindered lone pair 3 Å from the cis P, and GFN2 closes the Pd–N–P ring wherever the relax starts. Pyrrol-1-yl has no free N lone pair once bound (it is in the aromatic sextet). NMe₂, NPh₂ and carbazol-9-yl are ruled out (R44 §1).

**The modelled reaction changes on a pass** (TJ's choice): primary-amine Buchwald–Hartwig C–N reductive elimination (ArNH₂) becomes N-aryl-pyrrole formation. The reaction id `pd_re_arn` and its fixture paths stay; the template id and model change (item 3d). Under B the model stays ArNH₂.

Mission §2.4 R32 (C8, F1), R33, R40 and **R41**; the draft §5.7, read through R32; R44 §1–§4; ADR-0074 and **ADR-0075** (PROPOSED).

## 1. The Confidence Mandate

**Score: 9/10.**
- **The guard's scope is measured** by resolve at `67f6e71` with no calculator, using `covalent_graph` (the rule `band_guess.py` uses for its graphs) on each `tests/data/metal/<rxn>/<sub>/{r,p}_run.xyz` against the first panel's `band/{r,p}_relaxed.xyz` (the slice 12 backup's 24, and the committed `pd_oa_arcl/H`):
  - **unscoped** (the draft's guard): 24 of 25 runs stop, as the red team found (F1);
  - **scoped (C8): exactly 4 stop,** `pd_re_arn` H, Me, OMe and CF3, each on one N–P bond formed at the reactant end. `pd_oa_arcl/H` passes both ends.

  Built and confirmed (items 1–2, QA PASS).
- **(R41) The cap leaves every converged end alone.** Read by resolve at `8f3e131`: in `GeodesicMinimizer.minimize` (`src/eta_tsopt/opt/minimize.py:319–323`) `max_steps` is tested only after the convergence test, and the failed-relax frames (`_record_failed`) and `band.json` record no `max_steps`. So an end that converged within 200 steps takes the same path and writes the same files under 500. Item 3 tests this with no calculator, and the job checks it on the 8 pyrrolyl ends that converged under 200 (item 3b).
- **(R41) The blast radius is one research tool.** `band_guess.py` is not in the wheel (`pyproject.toml`: `packages = ["src/eta_tsopt"]`), so no library or eta caller sees the cap. Its callers are `run_metal.py` (slice 46's re-run) and closed slices' measure tools, which are not re-run. Of the 11 tracked `band.json` records, only `research/cores/v0.7.0/ru_22_form/H` hit the old cap (both ends 201), and it is not re-run in v0.7.0. Both test stand-ins for `GeodesicMinimizer` in `band_guess.py` (`test_relax_guard.py`'s `_Closer`, `test_band_guess.py`'s `capped`) take keyword arguments, so passing `max_steps=` breaks neither. `band_guess.py` is in `R32_EDITABLE`, and a subject ending `(OPR.0.7.0.44)` is one of `R32_TAGS`, so no pin changes.
- **(R40) Pyrrolyl builds** to today's 3-key golden diff on all 5 substituents, with N–P 3.00 Å in `r_run` (R44 §2; 29–33 atoms). The R40 job kept its N off the cis P on all 10 ends.
- **The job's success is not known in advance:** whether OMe p and F p converge within 500 steps, and to the product. Slice 36 saw capped constrained relaxations converge in 209–283 steps (ADR-0074). The slice bounds it (one job, 10 relaxes, 2400 s), and B is written out, so a fail needs no question.
- **Below 10:** item 3b's outcome.

## Mini-requirements

1. **The guard** (`research/cores/v0.7.0/tools/band_guess.py`).
   - **`relax_graph_guard(symbols, fixture_x, relaxed_x) -> dict | None`** returns `None` when the scoped graphs are equal. Otherwise it returns `{"formed": [[i, j], …], "broken": […]}`, sorted, with each pair also named by its symbols (`"N-P"`).
   - **Scope (C8):** a bond of `covalent_graph` counts when neither atom is a metal (`TRANSITION_Z`), or when one atom is a metal and the other is P, N, F, Cl, Br or I. Metal–C and metal–H contacts are ignored. **Why:** η¹↔η² Pd–aryl slides are ordinary chemistry that `covalent_graph` cannot tell from bond changes, and they stopped 2 of the 3 verified runs (F1).
   - **In `run_band`:** after both end-point relaxes, and before the same-graph check, each relaxed end is compared with its input (`--reactant`, `--product`, the run's `r_run`/`p_run`). On any change, `failure: "relax_graph_changed"` and exit 1, with no band. `band.json` gains `relax_graph_changed: {"r": …, "p": …}`, `null` when the guard passes. Every other key and failure is unchanged.
   - **A calculator error in the relax** keeps today's `calculator_error` path; the guard does not run then.

2. **The dry run** (`research/cores/v0.7.0/tools/check_relax_guard.py`, new; no calculator).
   - `--runs <root> --fixtures tests/data/metal` prints one line per run and end, `GUARD <rxn>/<sub> end=<r|p> ok`, or `… changed formed=<i-j:N-P,…> broken=<…>`, then `GUARD total runs=<n> stopped=<k>`.
   - `--unscoped` compares whole graphs, to reproduce the red team's count.
   - **Its proof input:** the 24 relaxed ends extracted from the slice 12 backup (`untracked.tgz`, sha256 checked as slice 38 item 1, members `research/cores/v0.7.0/runs/pd_*/*/band/*_relaxed.xyz`) into a scratch directory, plus the committed `pd_oa_arcl/H`. **Expected:** scoped `stopped=4`, exactly arn H, Me, OMe and CF3 at `end=r` with `formed=…:N-P`; unscoped `stopped=24`. A different result is a stop: the slice halts and reports, before any GFN2.

3. **The end-relax cap and the pyrrolyl re-run (R41; TJ "A: Pyrrolyl, cap 500 (Rec)"; ADR-0075, PROPOSED).**

   **3a. The cap** (`research/cores/v0.7.0/tools/band_guess.py`; committed before the declaration, subject ending `(OPR.0.7.0.44)`).
   - A module constant `END_RELAX_MAX_STEPS = 500`, in the form of the file's other constants (`BAND_K = 9`), with a comment naming R41 and ADR-0075.
   - In `run_band`, the two end-point `GeodesicMinimizer(...)` calls gain `max_steps=END_RELAX_MAX_STEPS`. Nothing else in the call changes.
   - The module docstring gains one sentence: each end-point relaxation may take `END_RELAX_MAX_STEPS` (500) steps (R41, ADR-0075); a relaxation that stops at the cap is recorded as before.
   - **Not changed:** `GeodesicMinimizer`'s default (200), `MAX_RELAX_STEPS` (ADR-0074; not imported here, so the two constants stay independent), `FMAX_PHYSICAL`, the band, the zoom, the guard, every `band.json` key and every exit. Nothing under `src/` changes.
   - **Why a constant here, not the package's:** TJ's cap is for this tool's end relax. The package's minimiser default serves every other caller, and ADR-0074 keeps it at 200.

   **3b. The one host job,** `ts-v070-slice44-cap500`: `hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, `ETA_TSOPT_XTB` set to eta's xtb 6.8.0, run in a clean clone of the declaration commit (3c). It has the same form as `ts-v070-slice44-donor`. Its script and report script live outside the repository, under `~/.hacf/ts-hacf/runs/v0.7.0/`.
   - **Donor:** pyrrol-1-yl only, `build_pd_re("c2cccn2", 5, 4, sub)`, for H, Me, OMe, F and CF3. The 5 fixtures are generated with the generator's own `build_pd_re` and writer into a scratch directory, never into `tests/data`.
   - **The relax:** each `r_run` and `p_run` is relaxed as `run_band` relaxes it at the declaration commit: `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL, max_steps=<band_guess>.END_RELAX_MAX_STEPS)`. The script reads the constant from `band_guess.py`, loaded by path, and asserts it is 500 before any relax.
   - **Budget:** 10 relaxes at most, and a **wall cap of 2400 s**, set as the job's own limit and checked in the script. Hitting the cap is a fail (3e), not a retry. Nothing is resubmitted after a result. A crash before the first relax, caused by the builder's own setup, may be resubmitted once with the same script and clone, and is named as a deviation.
   - **The pass rule (A).** Pyrrolyl passes when all of these hold:
     1. **All 10 ends converge:** each relax stops `converged`. An end that stops at `END_RELAX_MAX_STEPS` (501 gradient calls) fails, even when its guard reads `ok`.
     2. **The C8 guard** (`relax_graph_guard`) returns `None` at all 10 ends, so each `GUARD` line reads `ok`.
     3. **The two ends capped before (OMe p and F p) reach the declared product graph,** not a stalled geometry. The declared product graph is `scoped_graph(p_run)` of that substituent's generated `p_run`: it holds the formed aryl C–N bond and no Pd–N bond. The end passes when it converged (check 1) **and** `scoped_graph(p_relaxed)` equals it. For each of the two ends, the record quotes its gradient count, its C(ipso)–N distance and its shortest Pd–N distance. (This is check 2 on those two ends, stated alone because TJ's terms name it.)
   - **The unaffected check (not part of the pass rule).** The 8 ends that converged under 200 in the R40 job (H r/p, Me r/p, OMe r, F r, CF3 r/p) must give the gradient count in `ARN_FIX.md`'s "Donor pyrrolyl" table, and coordinates within 1e-6 Å (largest absolute difference) of the committed `research/cores/v0.7.0/arn-fix/pyrrolyl/<sub>/<end>_relaxed.xyz`. The slice 44 QA reproduced 30 NH₂ ends from the record in the same way. **A mismatch is neither A nor B:** stop, adopt nothing, commit the record and hand back to the lead with the numbers.

   **3c. The declaration, committed before the job.** `missions/release-0.7.0/slices/44-r32-arn-fixtures-guard/ACCEPTANCE-DECLARED-R41.md`, outside `proof/`, committed by explicit path after 3a's commit and before the job is submitted. `ACCEPTANCE-DECLARED.md` (R40's) is not edited. It holds:
   - Start, the job name, the budget and the donor call;
   - 3b's pass rule and the unaffected check, copied;
   - what follows each outcome: A (3d), B (3e), a mismatch (3b);
   - sha256 of the inputs, at the declaration commit: `band_guess.py` (after 3a), `make_metal_fixtures.py` (unchanged since `c84ce76`, `53db4743…`), the job script and the report script, and the 8 reference ends under `arn-fix/pyrrolyl/`.

   **3d. A: on a pass, with no hand edits:**
   - `BUILDERS["pd_re_arn"]` in `research/cores/v0.7.0/tools/make_metal_fixtures.py` becomes `lambda sub: build_pd_re("c2cccn2", 5, 4, sub)`. Nothing else in the generator changes. The placement, `fixture.json`'s form, the charge and multiplicity (`RXNS["pd_re_arn"]`) and the 3-key golden diff (`KEY_GOLDEN["pd_re_arn"]`, `RUN_GOLDEN = KEY_GOLDEN`, `test_gate_run_diffs_golden`'s `["CN"]`) stay;
   - the 5 fixtures are regenerated in place with `uv run python research/cores/v0.7.0/tools/make_metal_fixtures.py --rxn pd_re_arn --sub H Me OMe F CF3 --out tests/data/metal`. Each regenerated `r_run.xyz` and `p_run.xyz` has the sha256 of the job's input for that end, as the record lists it;
   - `research/cores/v0.7.0/tools/make_core_template.py`'s `TYPES` row for `pd_re_arn` becomes `("pd", "pd_re_arn", "pd2_pph3x2_arpyrrolyl_re_v1", "cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2")`. No other row or line of the file changes.

   **3e. B: on a fail** (check 1, 2 or 3 fails, or the wall cap is hit), with no new question (TJ's terms):
   - NH₂ and the guard stay. `make_metal_fixtures.py`, `make_core_template.py`, `tests/data/metal/` and `test_metal_fixtures.py` are not changed.
   - The cap (3a) stays committed: it is TJ's chosen end-relax setting and is the code ADR-0075 describes. Reverting it is a spec edit through the lead, made only if TJ rejects ADR-0075.
   - Only the record (item 4) is committed. Nothing is tuned, the donor is not retried, no relax setting changes, and acetamidate is not run.
   - **The slice is built as written,** and it goes to audit (`executed`), not `blocked`. Downstream, slice 46 runs `pd_re_arn` on the NH₂ fixtures: H, Me, OMe and CF3 end `band:relax_graph_changed`, and the panel reports them as they read. Slice 17's sixth CHANGELOG line is the NH₂ variant.

   **Acetamidate is closed** (R40 job: O–P at 4 reactant ends). It is not run, and its record stays as it is.

4. **The record** (`research/cores/v0.7.0/arn-fix/`, committed, small, deterministic, with no home path).
   - **Every earlier record stays byte-identical:** `1/`, `2/`, `3/`, `pyrrolyl/`, `acetamidate/`, and `ARN_FIX.md` up to its end.
   - This job's ends go to `pyrrolyl-cap500/<sub>/{r,p}_relaxed.xyz`.
   - **`ARN_FIX.md` gains one section, appended,** "Donor pyrrolyl, end-relax cap 500 (R41)", in the "Donor pyrrolyl" section's form: its table with `conv r/p` (`yes` or `cap`) and `grads r/p`, then the `GUARD` lines.
   - **After the section:**
     - the verdict by 3b's three checks, with check 3's figures for OMe p and F p;
     - the unaffected check: per end, the gradient count then and now, and the largest coordinate difference;
     - the outcome: `Adopted donor: pyrrolyl (end-relax cap 500)`, or `Adopted donor: none; B: NH2 and the guard kept`, or `Stop: unaffected check mismatch`;
     - `END_RELAX_MAX_STEPS`'s value;
     - the job's id, wall time and gradient count, and the sha256 of each job input (5 `r_run`, 5 `p_run`).

5. **Unchanged:**
   - every fixture except `pd_re_arn`'s five, and those five too under B (`git diff --exit-code <Start> -- tests/data/metal ':!tests/data/metal/pd_re_arn'`; under B, `git diff --exit-code <Start> -- tests/data/metal`);
   - the earlier records (`git diff --exit-code <Start> -- research/cores/v0.7.0/arn-fix/1 research/cores/v0.7.0/arn-fix/2 research/cores/v0.7.0/arn-fix/3 research/cores/v0.7.0/arn-fix/pyrrolyl research/cores/v0.7.0/arn-fix/acetamidate`, and `ARN_FIX.md`'s diff only appends);
   - `band_guess.py` apart from 3a (its diff from Start is the constant, the two keyword arguments and the docstring sentence); `check_relax_guard.py` and `test_relax_guard.py`; `test_band_guess.py` apart from item 6's test;
   - `make_core_template.py` apart from 3d's one row (none under B); the `pd_oa_arcl` held-out; `run_metal.py`; everything under `src/`; the band and route settings.

6. **Tests:**
   - **`tests/unit/test_band_guess.py` gains one test, `test_end_relax_cap`** (no calculator, the file's LEPS surrogate):
     - `END_RELAX_MAX_STEPS == 500`;
     - `run_band` passes `max_steps=END_RELAX_MAX_STEPS` to both end relaxes (a keyword-recording wrapper around the real `GeodesicMinimizer`, as `test_failed_end_relax_is_recorded` wraps it);
     - **the unaffected check:** run once as committed and once with the wrapper forcing `max_steps=200`. `r_relaxed.xyz` and `p_relaxed.xyz` are byte-identical, and `band.json`'s `relax_converged` and `relax_grad_calls` are equal.

     No other test in the file changes.
   - **On A:** `tests/unit/test_metal_fixtures.py` passes on the regenerated `pd_re_arn` fixtures, with its goldens unchanged. It is edited only if an assertion names the NH₂ donor's atoms or a coordinate literal, and then the edit is named in PROOF.md. `tests/unit/test_v070_runs.py` passes: it reads `make_core_template.TYPES`.
   - **On B:** neither file changes, and both pass as they are.

## 3. Implementation Plan (Task List)

- [x] Items 1–2 and the guard tests; the dry run quoted (scoped `stopped=4`, unscoped `stopped=24`). Built and closed.
- [x] R40 donor job (`ts-v070-slice44-donor`, `c38b6ca`): neither donor passed; record committed.
- [x] Record `executing` with the new Start, and check that the tree has no uncommitted change to `band_guess.py`, the generator or `make_core_template.py`.
- [x] 3a: the cap and `test_end_relax_cap`; commit them by explicit path (subject ending `(OPR.0.7.0.44)`).
- [x] 3c: write the job and report scripts, then commit `ACCEPTANCE-DECLARED-R41.md` with the input hashes.
- [x] 3b: run the one host job.
- [x] Judge 3b's checks. A: 3d, then regenerate. B: 3e, nothing beyond the record. Mismatch: stop.
- [x] Item 4: write `arn-fix/pyrrolyl-cap500/` and append to `ARN_FIX.md`.
- [x] Commit by explicit path with the subject ending `(OPR.0.7.0.44)` (`band_guess.py`, `make_metal_fixtures.py` and `test_metal_fixtures.py` are in `R32_EDITABLE`, slice 38 item 4). Then run the oracle. Record `executed` on A or B, `blocked` on a mismatch.

## 4. The Negative Space (Constraints)

- **DO NOT** run acetamidate or any donor but pyrrolyl, retry pyrrolyl, change a relax setting other than 3a's cap, or move the placement (R40, R41).
- **DO NOT** run more than 10 relaxes, go past 2400 s, or resubmit the job after a result.
- **DO NOT** run a band or a route, or any GFN2 outside the one host job.
- **DO NOT** change `GeodesicMinimizer`'s default, `MAX_RELAX_STEPS`, or anything under `src/`.
- **DO NOT** hand-edit a fixture coordinate, or change any fixture but `pd_re_arn`'s five (and those only on A).
- **DO NOT** change a `make_core_template.py` row other than `pd_re_arn`'s, or the reaction id `pd_re_arn`, its fixture paths, `RXNS`, or a golden.
- **DO NOT** change items 1–2's code or tests beyond 3a and item 6, or any earlier record under `arn-fix/`, or `ACCEPTANCE-DECLARED.md`.
- **DO NOT** edit `CHANGELOG.md` (slice 17 writes the model line), the mission spec, `lore/`, or slice 46's or slice 48's files.
- **DO NOT** commit the extracted backup ends or any slice 12 run record.
- **DO NOT** stage another seat's file (slice 48 is built in the same tree), or write a home path into a committed file.

## Proof contract

- [x] The dry run, quoted: scoped `stopped=4`, exactly arn H, Me, OMe and CF3 on N–P at `end=r`; unscoped `stopped=24` (items 1–2, QA PASS).
- [x] `tests/unit/test_relax_guard.py`: every test PASSED (items 1–2, QA PASS).
- [x] **(R41) The cap:** `band_guess.py`'s diff from Start is 3a's, and `test_end_relax_cap` PASSED.
- [x] **The declaration came first:** the commit that adds `ACCEPTANCE-DECLARED-R41.md` is an ancestor of the job's start, named by sha, and the job script's sha256 at the run equals the declared one.
- [x] **The job:** its id, wall time (≤ 2400 s) and relax count (≤ 10) are quoted.
- [x] **`ARN_FIX.md`** holds the R41 section: the table with `conv r/p`, the `GUARD` lines, the verdict by 3b's three checks with OMe p's and F p's figures, the unaffected check for the 8 ends, and the outcome line.
- [x] **On A:** `test_metal_fixtures.py` and `test_v070_runs.py` PASSED on the regenerated fixtures; the fixtures' sha256 equal the job's inputs; `make_core_template.py`'s diff from Start is 3d's one `TYPES` row, and `make_metal_fixtures.py`'s is the one `BUILDERS` line. **On B:** PROOF.md says B, and item 5's B command exits 0.
- [x] Item 5's `git diff --exit-code` commands exit 0, and `ARN_FIX.md`'s diff from Start only appends.
- [x] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (C8, F1), R33 (TQ2 "A: yes (Rec)"), R40 (TJ "A: Pyrrolyl, then acetamidate (Rec)"), **R41** (TJ "A: Pyrrolyl, cap 500 (Rec)", advisor row `qitem-20261214190343-64d03a9a`).
- ADR-0074 (CANON) and **ADR-0075** (PROPOSED, the end-relax cap; R41).
- `missions/release-0.7.0/R44_arn_donor_proposal.md` (`300ae01`): §1 (the donors and why), §2 (the no-calculator build), §3 (the pass rule and the job).
- `research/cores/v0.7.0/arn-fix/ARN_FIX.md` (`c38b6ca`): the NH₂ stop and the R40 donor job; `arn-fix/pyrrolyl/` (the 8 reference ends).
- `spec/active/Draft_PRD.md` §5.7; `spec/active/RedTeam_Report.md` §5.7 (F1's table) and TQ2.
- `research/cores/v0.7.0/tools/band_guess.py` (`run_band`, `relax_graph_guard`, `scoped_graph`), `make_metal_fixtures.py` (`build_pd_re`, `BUILDERS`), `make_core_template.py` (`TYPES`), `tests/unit/test_metal_fixtures.py` (`KEY_GOLDEN`, `RUN_GOLDEN`), `tests/unit/test_band_guess.py` (`test_failed_end_relax_is_recorded`); `src/eta_tsopt/opt/minimize.py` (`GeodesicMinimizer.minimize`); `eta_tsopt.library.covalent_graph`.
- The slice 12 backup (`~/.hacf/ts-hacf/backups/slice12-halt-20261214/untracked.tgz`), for item 2's proof input only.
- **Licence:** pyrrolyl's fixtures are our own generated structures (RDKit embeds a SMILES we wrote; our generator places it). No literature geometry, data or code is used (R44 §5).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 1)
- executed items 1–2 (guard, dry run, tests; QA PASS); item 3 stopped on the NH₂ donor, host job `ts-v070-slice44-arn` (2026-12-14, `3801700`)
- R40 (2026-12-14): items 3–6 recompiled for TJ's donor choice, "A: Pyrrolyl, then acetamidate (Rec)", from `R44_arn_donor_proposal.md`. Clauses changed: the intent; the Intent section; the Confidence Mandate (the donor build); items 3, 4, 5 and 6; `hacf_touches` gains `make_core_template.py`; the task list; the negative space; the proof contract; Source material. Items 1–2 are unchanged and closed. `depends_on` is unchanged.
- R41 (2026-12-14): items 3–6 recompiled for TJ's "A: Pyrrolyl, cap 500 (Rec)" (advisor row `qitem-20261214190343-64d03a9a`) after the R40 donor job stopped (`c38b6ca`). Clauses changed: the intent; the Intent section; the Confidence Mandate (the cap's effect and blast radius); items 3, 4, 5 and 6 (3a the cap `END_RELAX_MAX_STEPS = 500`, 3b the pyrrolyl-only job and its pass rule, 3c the declaration, 3d A, 3e B; acetamidate closed); the task list; the negative space; the proof contract; Source material. Items 1–2 are unchanged and closed. `depends_on` and `hacf_touches` are unchanged.

## Dependencies

- OPR.0.7.0.38 (38-r32-panel-tooling): the `pd_re_arn` builder, fixtures and goldens this slice changes; the pin rule.
