---
id: OPR.0.7.0.34
slice: 34-phase-g2-diagnosis
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-11 against scaffold (hyper_scope slice create)"
created: "2026-12-11"
intent: "Read the second Phase G's committed records with no calculator and write research/cores/v0.7.0/DIAGNOSIS2.md (per failed family the tier-by-tier stop reasons as recorded, the cause in one line and the candidate change for a third attempt with its evidence; for Ru what the record shows and cannot show), and make band_guess.py record the band's calculator error, failing image and its coordinates and the relax's error, tested on a patched calculator, with no rerun."
depends_on: [OPR.0.7.0.33]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/DIAGNOSIS2.md, research/cores/v0.7.0/tools/band_guess.py, tests/unit/test_band_guess.py, tests/unit/test_measure_r14.py, tests/unit/test_measure_r19.py, tests/unit/test_measure_r21.py, tests/unit/test_measure_r22.py, tests/unit/test_measure_r23.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The second Phase G's four FAILs, read from the record (no calculator), and the band error record

## Intent

The second Phase G gave **1/5** (slice 33, audited PASS at `3a3340e`; record `research/cores/v0.7.0/GATE2.md`). Pd passed. Ni, Pt and Rh failed `route_exit_1` after tier 3. Ru failed `band:calculator_error`, and the cause was not recorded: `ClimbingImageNEB.optimize` returns `NEBResult.error`, `failing_image` and `failing_coords`, but `band_guess.py` never writes them. That is stall point 1 again.

TJ chose, verbatim, **"A: diagnose first (Rec)"** (relay row `qitem-20261211072542-e6d9ba63`, answering `qitem-20261211050436-f0c606eb8c28e767`; mission §2.4 R25).

This slice does two things, and runs nothing:
1. **The reading.** `research/cores/v0.7.0/DIAGNOSIS2.md` says, per failed family, the tier-by-tier stop reasons as recorded, the cause in one line, and the candidate change for a third attempt with its evidence. For Ru it says what the record shows and what it cannot show. It is the shortest reading that lets TJ decide between a third attempt with named changes, a re-scope to Pd, and a ship.
2. **The record fix.** `band_guess.py` writes the band's calculator error, its failing image and that image's coordinates, so the next calculator error is recorded. Tests prove it on a patched calculator. No run is repeated.

Slice 19's `DIAGNOSIS.md` (attempt 1) is the precedent. This report reuses its form and cites it; it does not re-derive what it established.

What follows it is not this slice's: the lead sends the report to the advisor, and TJ decides. **Not chosen by TJ:** a Pd panel build now, or a waiver of "all five". Slices 12–17 stay blocked as they are.

**What the five runs ended as** (`GATE2.md` at `3a3340e`; this slice explains these, it does not re-measure them):

| family | rxn | item | reason | band | band_grad | route tiers | route_grad | route_hess |
|---|---|---|---|---|---|---|---|---|
| pd | `pd_oa_arcl` | PASS | ok | converged | 1784 | 1.5, 2:direct, guess, scan | 2036 | 52 |
| ni | `ni_oa_arcl` | FAIL | `route_exit_1` | **not converged** | 9002 | 1.5, 2:direct, guess, scan, 3 | 2589 | 34 |
| ptir | `pt_oa_arh` | FAIL | `route_exit_1` | converged | 1838 | 1.5, 2:direct, guess, scan, 3 | 2866 | 34 |
| rh | `rh_52_re` | FAIL | `route_exit_1` | converged | 5186 | 1.5, 2:direct, guess, scan, 3 | 2745 | 34 |
| ru | `ru_ins_ch3` | FAIL | `band:calculator_error` | stopped | 4241 | none | — | — |

## 1. The Confidence Mandate

**Score: 9/10.**
- The inputs are committed and fixed: the five run directories under `research/cores/v0.7.0/runs/<rxn>/H/`, `GATE2.md`, `GATE2_LIMITS.md`, `GATE2_READING.md`, the fixtures, `src/` and the tools at `3a3340e`. The five gate-2 logs are outside the repository and named in slice 33's `PROOF.md`.
- The escalation records already hold each tier's stop reason (`route/result.json` `diagnostics.escalations`, e.g. Ni `guess` `max_steps`, `scan` `scan:displacement_limit`, `3` `max_steps`; Pt `guess` `max_hessian_refreshes`, `scan` `scan:relaxation_failed`). The reading is a transcription plus one cause line, not new analysis.
- The code fix is small and its contract is the existing `NEBResult` docstring (`src/eta_tsopt/opt/neb_idpp.py:673-699`); slice 09's test `test_band_stops_calculator_error` already patches a failing calculator in the band.
- **Below 10:** Ru's cause may not be decidable from the record (the error text was not kept). Item 2 requires saying so rather than guessing, and its candidate change may only be "rerun with the record fix", which is TJ's call.

## Mini-requirements

1. **Inputs, and only these** (slice 19 item 1's rule, with attempt 2's paths).
   - **Allowed reads:** `research/cores/v0.7.0/runs/{pd_oa_arcl,ni_oa_arcl,pt_oa_arh,rh_52_re,ru_ins_ch3}/H/` (every file), `GATE2.md`, `GATE2_LIMITS.md`, `GATE2_READING.md`, `DIAGNOSIS.md`, `MEASURE.md` and the `measure*` records under `research/cores/v0.7.0/`; the fixtures under `tests/data/metal/<rxn>/H/`; the five gate-2 logs in `$HOME/.hacf/ts-hacf/runs/v0.7.0/` (`gate2-pd-20261211T012353Z.log`, `gate2-ni-20261211T015538Z.log`, `gate2-ptir-20261211T020959Z.log`, `gate2-rh-20261211T023623Z.log`, `gate2-ru-20261211T034323Z.log`); TS's own code (`src/`, `research/cores/v0.7.0/tools/`, `tests/`) and the mission's and slices' SPECs and proofs; published papers and documentation (xtb's docs only).
   - **Not allowed:** xtb's, Sella's or ASE's source; anything the clean room forbids (TS rule 1) or a listing or search of `~` or `~/Documents`; `spec/archive/`, `tests/candidate_outputs/`, the untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`; any third-party code before its licence is read and found safe (TS rule 9).

2. **`research/cores/v0.7.0/DIAGNOSIS2.md`,** with exactly these eight `##` headings, in this order (heading 3 is three headings):
   1. `## Summary for TJ` — at most 10 lines, plain words: what failed, the cause per family in one line each, the candidate changes, and what the record cannot show for Ru. Each line points to the section that evidences it.
   2. `## Tier by tier` — one table, a row per **routed** run (pd as the passing comparator, then ni, ptir, rh): for each stage in `diagnostics.escalations` order (1.5, 2:direct, guess, scan, 3), its recorded stop reason and detail as written (e.g. `probe:probe_not_converged (relaxation_failed)`, `not_converged (max_steps)`, `scan:displacement_limit`), plus where Pd's route ended (the stage and `method_used` it converged in). Then one line per family on what changed since attempt 1 (`DIAGNOSIS.md` per-run table; slices 23 and 29 added `guess` and `scan` and replaced the Pt item).
   3. `## ni`, `## ptir`, `## rh` — each with three labelled lines and nothing longer:
      - `Recorded:` the stage that came closest (from `diagnostics.per_stage`, `guess.prfo`, `scan`, and the band record), with the numbers that show it — e.g. P-RFO's followed eigenvalue sign over its steps, the scan's bracket or the limit it hit, the band's convergence;
      - `Cause:` one line, labelled with its confidence;
      - `Candidate change for a third attempt:` one named change (a file, setting or limit, with its value now and proposed), the evidence for it, and what result would refute it. If the record supports none, say `none supported by the record` and why.
   4. `## ru` — four labelled lines:
      - `Recorded:` the band's `failure`, `n_grad_calls`, `image_energies_eh` profile (and its highest image against both ends), the relaxed ends' convergence and run diff against the declared E diff, the log's last lines before the stop;
      - `Not recorded:` what the record cannot show (the exception type and text, the failing image's row, its geometry), and why (`band_guess.py`'s lines that drop `NEBResult.error`, `failing_image`, `failing_coords`);
      - `Cause:` the strongest statement the record supports, labelled with its confidence; if it cannot decide between candidates, it lists them, each with what would decide it;
      - `Candidate change for a third attempt:` as in heading 3. Rerunning the band under the record fix (item 6) is a valid candidate here, named as such.
   5. `## Candidate changes` — one table: family, change, evidence (section), what refutes it, rough cost in host jobs and wall (from `GATE2.md`'s walls and call counts). Each change is a candidate for TJ, not a decision. It must not propose lowering a count, dropping a family, or changing the gate's PASS rule; if the evidence points there, it says so in plain words and proposes no change.
   6. `## Reproduce` — every scratch command whose output the report quotes (item 4), numbered `R<n>`, plus the licence log's one-line summary.

3. **The claim rule** is slice 19's item 3, with the sha `3a3340e` and log citations `log <file name>:<line>`: every factual claim ends with `[confidence: high|medium|low; source: …]`. A claim already established in `DIAGNOSIS.md` is cited as `DIAGNOSIS.md#<section> @ 3a3340e`, not re-derived. No absolute or home path anywhere in the file.

4. **Scratch analysis, not committed** (slice 19 item 4): pure-Python reads of committed JSON and geometries, scripts and output in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis2/`, run as `uv run --frozen python -I <script> …` from the project root, each script's sha256 in `PROOF.md`. **No calculator of any kind** is constructed or called (no xtb, GFN2, UMA, LEPS or surrogate; no single point).

5. **The report is short.** `DIAGNOSIS2.md` is at most 150 lines, `wc -l` checked. The tag rule makes lines long; it does not license more of them.

6. **The record fix in `research/cores/v0.7.0/tools/band_guess.py`.**
   - `band.json` gains three keys, always present: `band_error` (`NEBResult.error`, a string, else `null`), `band_failing_image` (`NEBResult.failing_image`, an int row 0…K+1 of the band, else `null`), and `relax_error` (`{"r": <str|null>, "p": <str|null>}`, the relax's `diagnostics["error"]` when its `stop_reason` is `calculator_error`, else `null`). Both paths end as `failure: calculator_error`, so recording only the band's would leave the relax path as unrecorded as Ru's band was.
   - On a band calculator error, `NEBResult.failing_coords` is written as `band/failing_image.xyz`, by the tool's own `write_xyz`, comment `failing image=<row>`. An XYZ file is the form every other geometry in the run directory takes; a coordinate list inside `band.json` would be the only one. No `failing_image.xyz` is written otherwise.
   - The error text is stored as `NEBResult` gives it, except that every occurrence of the running user's home directory (`str(Path.home())`) is replaced by `~`, so no committed run record can carry a home path. No other change to the text.
   - Nothing else in the tool changes: the exit codes, `failure` values, the guess choice, the relax and band settings, and the other keys and their values. `run_metal.py`, `gate_report.py` and `src/` are not edited. `GATE.md` and `GATE2.md` regenerate byte-identical from the unchanged records.

7. **Tests,** in `tests/unit/test_band_guess.py`, on a patched calculator only (as `test_band_stops_calculator_error` does):
   - a band calculator error at a known row writes `band_error` with the exception's type and text, `band_failing_image` = that row, and `failing_image.xyz` whose coordinates equal the coordinates the calculator was sent, to the written precision;
   - a relax calculator error writes `relax_error` for that end and `null` for the other, and no `failing_image.xyz`;
   - a run with no error writes the three keys as `null` and no `failing_image.xyz`;
   - an error text containing `str(Path.home())` is written with `~` in its place, and the written `band.json` contains no home path;
   - the existing tests pass, updated only for the three new keys.

8. **Nothing else changes.** The slice adds or edits only `research/cores/v0.7.0/DIAGNOSIS2.md`, `research/cores/v0.7.0/tools/band_guess.py`, `tests/unit/test_band_guess.py`, the five frozen-tool tests below (their `band_guess.py` check only), this slice's `PROGRESS.md`, `PROOF.md` and `proof/` files, the generated mission `PROGRESS.md` table, and the ledger (`spec/compiled/architecture.yml`, through the audit's scripts only). No run directory, fixture, gate record, gate or PASS rule, limit, default, shipped table or `src/` file changes. No gate attempt, no rerun.
   - **The five frozen-tool pins (R26, R27).** `tests/unit/test_measure_r14.py` (`FROZEN_AT` `83c772e`), `test_measure_r19.py` (`START` `b5b2576`), `test_measure_r21.py` (`6fc76ea`), `test_measure_r22.py` (`9801e3a`) and `test_measure_r23.py` (`945092b`) each assert `git rev-parse <START>:<path> == git hash-object <path>` over a `FROZEN` tuple. All five pin `research/cores/v0.7.0/tools/band_guess.py`, and r19–r23 also pin the earlier of these test files (r19 → r14; r21 → r14, r19; r22 → r14, r19, r21; r23 → r14, r19, r21, r22). So item 6 fails 5 tests and this pin change fails 10 more. In each file, and in nothing else of it:
     - A module tuple `SLICE_34`, placed right after `FROZEN`, lists `f"{CORES}/tools/band_guess.py"` and then, in r19–r23, the earlier pinned test files above, in that order. Those paths leave `FROZEN`. Every other `FROZEN` entry and every other test stays byte-identical. In r14, `SLICE_34 = (f"{CORES}/tools/band_guess.py",)`, as ruff formats it.
     - One new test, `@pytest.mark.parametrize("path", SLICE_34)` on `def test_changed_only_by_slice_34(path: str) -> None`, replaces R26's `test_band_guess_changed_only_by_slice_34`. It asserts three things for each path: (1) `git rev-parse <START>:<path>` equals `git rev-parse d57b3d8:<path>`; every Start holds slice 34's Start blobs (`band_guess.py` `1aa62bd`, r14 `6c19a6e`, r19 `7ab533f`, r21 `29713da`, r22 `ef0a592`). (2) Every commit in `git log --format=%s d57b3d8..HEAD -- <path>` has a subject ending `(OPR.0.7.0.34)`. (3) `git hash-object <path>` equals `git rev-parse HEAD:<path>` (no uncommitted edit). The test uses the file's own `git` helper (in r14, the helper nested in `test_frozen_tools_unchanged`, repeated in the new test) and its `START` (or `FROZEN_AT`).
     - **Why:** what those tests protect is that each earlier slice's recorded runs were made, and checked, by the files at its Start. Git proves that whatever HEAD holds. The "unchanged at HEAD" form over-reaches once a later slice is specified to change the file. Check (2) keeps the pin's purpose: any later edit outside slice 34 still fails until a replan names it.
     - **Searched (R27):** nothing else under `tests/` names `band_guess.py`, the five test files, `DIAGNOSIS2.md`, `test_band_guess.py` or this slice's files, by path, blob or hash. `test_v070_runs.py::test_no_home_path_in_runs` scans `band_guess.py`'s bytes for a home path. That is item 7's rule, not a pin. With this change applied and committed on `130fdb5`, `pytest tests/unit` gave 1865 passed, exit 0 (R27, mission §2).

9. **Hand-back.** The builder hands back to the lead with the commit sha, `## Summary for TJ` verbatim, and the `## Candidate changes` table. The lead sends it to `advisor-lead@kernel` as TJ's fresh decision: a third attempt with named changes, a re-scope to Pd, or a ship.

## 3. Implementation Plan (Task List)

- [x] Record HEAD as Start. Read `GATE2.md`, `GATE2_LIMITS.md`, `GATE2_READING.md`, slice 33's SPEC and `PROOF.md`, and `DIAGNOSIS.md`'s per-run table and sections (c) and (d).
- [x] Write the record fix and its tests (items 6–7); run `uv run pytest tests/unit/test_band_guess.py` (patched calculator, not a host job). Commit the tool and test by explicit path.
- [x] Write the scratch reader in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis2/` over the four routed `route/result.json` files and Ru's `band.json`; fill `## Tier by tier`.
- [x] Write `## ni`, `## ptir`, `## rh`, `## ru`, `## Candidate changes`, then the summary.
- [x] Make item 8's pin change in the five `test_measure_r*.py` files (R26, R27); run ruff on them and `uv run pytest` on the five files (not a host job). Commit them by explicit path in one commit whose subject ends `(OPR.0.7.0.34)`. Item 8's check (3) fails until that commit exists.
- [x] Run the proof contract's greps and counts, then the oracle once as a host job, log in `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
- [x] Commit `DIAGNOSIS2.md` and the slice's files by explicit path.

## 4. The Negative Space (Constraints)

- **DO NOT** call xtb, GFN2, UMA or any calculator outside a unit test's patched one: no single point, relax, band, route or measurement, and no host job other than the oracle.
- **DO NOT** rerun, retry or prototype anything, even in a scratch directory; **DO NOT** start a gate attempt or a Pd panel run.
- **DO NOT** edit `src/`, `run_metal.py`, `gate_report.py`, any other tool, any run directory, fixture, `GATE.md`, `GATE2*.md` or `DIAGNOSIS.md`.
- **DO NOT** change a gate rule, the PASS rule, a limit, a default, a count or a family, or propose lowering a count, dropping a family or changing the PASS rule.
- **DO NOT** re-derive in `DIAGNOSIS2.md` what `DIAGNOSIS.md` established; cite it.
- **DO NOT** write an absolute or home path into any committed file, or commit a scratch script or its output.
- **DO NOT** read anything item 1 forbids, or third-party code before its licence is read and found safe.
- **DO NOT** stage `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` or `spec/archive/`.
- **DO NOT** change anything in the five `test_measure_r*.py` files beyond item 8's pin change, or move any path but item 8's `SLICE_34` paths out of a `FROZEN` tuple.

## Proof contract

- [ ] `git diff --name-only <start>..HEAD` lists only item 8's files.
- [ ] `git diff --exit-code 3a3340e -- src/ research/cores/v0.7.0/runs/ research/cores/v0.7.0/GATE.md research/cores/v0.7.0/GATE2.md research/cores/v0.7.0/GATE2_LIMITS.md research/cores/v0.7.0/GATE2_READING.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/gate_report.py tests/data/; echo $?` prints 0.
- [ ] `gate_report.py` regenerates `GATE2.md` (`--attempt 2`) and `GATE.md` byte-identical to the committed files, compared in a scratch directory.
- [ ] `grep -nE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' research/cores/v0.7.0/DIAGNOSIS2.md research/cores/v0.7.0/tools/band_guess.py; echo $?` prints only `1`.
- [ ] `grep -n '^## ' research/cores/v0.7.0/DIAGNOSIS2.md` shows exactly these eight headings in order: `Summary for TJ`, `Tier by tier`, `ni`, `ptir`, `rh`, `ru`, `Candidate changes`, `Reproduce`. `wc -l` prints at most 150.
- [ ] `## Tier by tier` has four rows (pd, ni, ptir, rh) whose stop reasons match each `route/result.json` `diagnostics.escalations` entry verbatim; each of `## ni`, `## ptir`, `## rh` has `Recorded:`, `Cause:` and `Candidate change for a third attempt:`; `## ru` has `Recorded:`, `Not recorded:`, `Cause:` and `Candidate change for a third attempt:`.
- [ ] Every factual claim carries a `[confidence: …; source: …]` tag. **The auditor re-checks every `high` claim's source** and samples a third of the rest; a `high` claim its source does not show fails the slice.
- [ ] In each of the five `test_measure_r*.py` files, `git diff <start>..HEAD` shows only item 8's `SLICE_34` paths leaving `FROZEN`, the `SLICE_34` tuple and `test_changed_only_by_slice_34` added (R26, R27), and the five files pass.
- [ ] `uv run pytest tests/unit/test_band_guess.py` exits 0, and `PROOF.md` names item 7's four new tests and the existing test each one extends or sits beside.
- [ ] `PROOF.md` has the licence log and each scratch script's name and sha256.
- [ ] No host job other than the oracle since Start (host job history).
- [ ] The slice oracle exits 0.
- **The audit verdict is on whether the report is evidenced and faithful to its sources, and the record fix meets item 6, not on whether the chemistry is right.**

## Source material

- Mission §2.4 R25 (TJ's answer and both rows), R24, R9; §5.8, §5.12.
- Slice 33 (`missions/release-0.7.0/slices/33-phase-g-gate-2/`: SPEC, `PROOF.md`, `proof/33-qa.md`; audited, not edited), whose audit traced Ru's label: `src/eta_tsopt/opt/neb_idpp.py:844-852` → `:980-981`; `research/cores/v0.7.0/tools/band_guess.py:120-121`; `research/cores/v0.7.0/tools/run_metal.py:72-73`.
- Slice 19 (`19-phase-g-diagnosis`, the form) and `research/cores/v0.7.0/DIAGNOSIS.md`.
- `research/cores/v0.7.0/GATE2.md`, `GATE2_LIMITS.md`, `GATE2_READING.md` and `runs/` at `3a3340e`.
- TJ's decision: relay row `qitem-20261211072542-e6d9ba63` (answering `qitem-20261211050436-f0c606eb8c28e767`); lead's stage row `qitem-20261211072617-31d5f8e8`.

## Intent visual

N/A (non-visual slice; the report is Markdown, published as a page by the advisor).

## Status

- compiled (R25)
- replanned (R26): five frozen-tool pins in the touches, item 8
- replanned (R27): the test-file cross-pins join item 8's `SLICE_34`

## Dependencies

- OPR.0.7.0.33 (33-phase-g-gate-2): the five committed runs and `GATE2.md` this slice reads. Slices 12–17 stay blocked behind a passing gate (mission §5.12); this slice does not open them.
