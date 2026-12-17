---
id: OPR.0.7.0.19
slice: 19-phase-g-diagnosis
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-08 against scaffold (hyper_scope slice create)"
created: "2026-12-08"
intent: "Diagnose why each of the five Phase G runs failed, from the committed run records, the gate logs and TS's own code with no calculator call, and write research/cores/v0.7.0/DIAGNOSIS.md: a per-run table, TJ's four headings (end-point construction, the GFN2 relax changing the bonding, CI-NEB non-convergence, the route on TM complexes with route_hess=0 answered), where the 201 and 9002 gradient limits come from, the causes ranked by evidence, one proposed first change and an open list of experiments for TJ, every claim with a confidence and a source."
depends_on: [OPR.0.7.0.10]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/DIAGNOSIS.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Phase G diagnosis, why each of the five gate runs failed (research only, no calculator)

## Intent

Phase G ended **0/5 PASS** (slice 10, audited PASS at `2327af2`; record `research/cores/v0.7.0/GATE.md`, committed at `219dcb7`). That is stall point 1. TJ chose, verbatim, **"A: diagnose, then re-gate (Rec)"** (advisor row `qitem-20261208134210-2103c603`, answering `qitem-20261208115134-22798aa99d5e9bba`).

This slice is the "diagnose" half, and only that. It reads the five committed runs, the five gate logs and TS's own code, and writes one report, `research/cores/v0.7.0/DIAGNOSIS.md`. The report says why each run failed, with evidence. It ranks the causes and proposes **one** first change for TJ to decide on. It changes nothing, runs no calculator and attempts no fix.

What happens after it is not this slice's:
- The advisor publishes the report as a page for TJ.
- TJ decides what may change and writes the waiver of "one attempt".
- Only then does Phase G run again, as a new recorded attempt, under a later replan (not R9).

Mission `release-0.7.0` §2.4 R9, §5.8, §5.12 (stall point 1), §6. Lore: ADR-0064.

**What the five runs ended as** (from `GATE.md` at `219dcb7`; this slice explains these, it does not re-measure them):

| family | rxn | reason | band | relax_grad | band_grad | route_grad | route_hess |
|---|---|---|---|---|---|---|---|
| pd | `pd_oa_arcl` | `route_exit_1` | converged | 129 | 1784 | 2705 | 0 |
| ni | `ni_oa_arcl` | `route_exit_1` | **not converged** | 158 | **9002** | 1820 | 0 |
| ptir | `pt_oa_sih` | `band:endpoints_same_graph` | did not run | 127 | 0 | — | — |
| rh | `rh_52_re` | `route_exit_1` | converged | 259 | 5186 | 1930 | 0 |
| ru | `ru_22_form` | `route_exit_1` | **not converged** | 402 (**201 + 201**, both relaxes unconverged) | **9002** | 1290 | 0 |

The four routes ran tiers `1.5,2:direct,3` and none converged.

## 1. The Confidence Mandate

**Score: 9/10.**
- The inputs are committed and fixed: the five run directories under `research/cores/v0.7.0/<rxn>/H/`, `GATE.md`, the fixtures under `tests/data/metal/<rxn>/H/`, slice 09's tools and `src/` at `2327af2`. The five gate logs are outside the repository and named in slice 10's `PROOF.md`.
- What the report must contain is fixed by TJ's four headings and the lead's ruling (mission §2.4 R9), down to the section headings (item 2).
- The proof is mechanical: the diff limits, the home-path scan, the headings' presence, and the auditor re-checking every high-confidence claim's source against the file and line it names.
- The verdict judges whether the report is **evidenced and faithful**, not whether its chemistry is right.
- **Below 10:** what the evidence will show is unknown until it is read. Some causes may not be decidable without new computation. That is why item 2 requires the "Open, not measured" list instead of a guess.

## Mini-requirements

1. **Inputs, and only these.**
   - **Allowed reads:**
     - the five committed run directories `research/cores/v0.7.0/{pd_oa_arcl,ni_oa_arcl,pt_oa_sih,rh_52_re,ru_22_form}/H/` (`run.json`, `verdict.json`, `band/*`, `route/*`, Ni's `spin.json`) and `research/cores/v0.7.0/GATE.md`;
     - the fixtures these runs started from, `tests/data/metal/<rxn>/H/` (`r_run.xyz`, `p_run.xyz`, `r_key.xyz`, `p_key.xyz`, `fixture.json`);
     - the five gate logs in `$HOME/.hacf/ts-hacf/runs/v0.7.0/`: `gate-pd-20261208T075715Z.log`, `gate-ni-20261208T081702Z.log`, `gate-ptir-20261208T084506Z.log`, `gate-rh-20261208T084748Z.log`, `gate-ru-20261208T090047Z.log`;
     - TS's own code: `src/` and `research/cores/v0.7.0/tools/`, and the mission's and slices' SPECs;
     - eta-rxncat's own MIT code, read-only (`git -C $HOME/PROJECTS/eta-rxncat show <sha>:<path>`, `log`, `ls-files`), each read cited with eta's sha;
     - published papers and documentation, xtb's included (docs only).
   - **Not allowed:**
     - xtb's source (LGPL: its docs only), Sella's or ASE's source (clean room, mission §6), nMAP code, TJ's thesis code, `nPersistentOTS.py`, anything in the legacy Eta scripts folder under `~/Documents/GitHub`, or the Transition1x loader; listing or searching `~` or `~/Documents`;
     - `spec/archive/`, `tests/candidate_outputs/`, and the untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`;
     - any third-party code whose licence has not been read and found safe first (TS rule 9). Each licence check goes in `PROOF.md`'s licence log (item 5).

2. **`research/cores/v0.7.0/DIAGNOSIS.md`,** with exactly these `##` headings, in this order. Item 3's claim rule applies to every factual sentence under headings 2–10.
   1. `## Summary for TJ` — at most 12 lines, plain words: what failed, the top-ranked cause, the one proposed change and its cost. Each sentence points to the section that evidences it.
   2. `## Per-run table` — one row per run, in GATE.md's order: family, rxn, stop reason, where in the record it shows (file and line or JSON key at `2327af2`, and the gate log line), `relax_converged` r/p, `band converged`, `relax_grad` r/p, `band_grad`, `route_grad`, `route_hess`, tiers.
   3. `## (a) End-point construction` — per family: how `r_run.xyz` and `p_run.xyz` were built (slice 08's generator rules, `make_metal_fixtures.py` lines), their covalent graphs, and whether the constructed run diff is the reaction the gate type names (mission §5.10 table; slice 08 item 7's run goldens).
   4. `## (b) The GFN2 relax changes the bonding` — per family: the covalent graph of each constructed end point against its relaxed end point (`band/r_relaxed.xyz`, `band/p_relaxed.xyz`), every bond gained or lost, by atom indices and element, computed with the package's own bond rule (name the function and constant, file and line). It must cover **pt** (why the relaxed R and P have the same graph), **rh** and **ru** (their relaxed run diffs carry bonds the gate type does not name, `GATE.md`'s `run_diff`), and say for **pd** and **ni** whether the relaxed diff is the intended one.
   5. `## (c) CI-NEB band non-convergence` — for **ni** and **ru**: what stopped each band (the limit that was hit, heading 7), the image energies' profile (`band.json` `image_energies_eh`), whether the end points it ran between were converged minima, and what the band's climbing image was handed to the route as. For **pd** and **rh**, whose bands converged, one line each on whether the guess is plausible as the intended TS (e.g. its active distances against the run diff).
   6. `## (d) The route on TM complexes, and route_hess=0` — per routed family (pd, ni, rh, ru): what each tier did and why it stopped, from `route/result.json` (`tier_used`, `method_used`, `diagnostics.stages`, `diagnostics.escalations`, `diagnostics.budget`, `diagnostics.probe`, `diagnostics.tier1`, `n_grad_calls`, `n_hess_calls`) and the gate log. **`route_hess=0` answered directly:** the code path in `src/` that decides whether a Hessian is computed, requested or skipped (file and line), and for these runs whether a Hessian was **available, requested, or skipped**, and why.
   7. `## Where 201 and 9002 come from` — for each number: the exact file and line of the limit, whether it is a package default or a tool setting, and whether the run **passed** it or **defaulted** to it (the `band_command`, `route_command`, and the call chain in `band_guess.py` and `run_metal.py`). Then one paragraph, labelled `Finding about the spec, not a fix:`, that says whether this fits mission §5.8 / slice 09's "no gradient, step or wall cap" (F10) as written, or shows the spec was silent on caps built into package defaults (§5.8 states the relax "at its defaults" and the band "at `find_ts_b1`'s defaults").
   8. `## Causes ranked by evidence` — a numbered list, strongest first. Each cause names the families it explains, the sections that evidence it, and its confidence. Say which failures one cause could explain together and which need separate causes.
   9. `## Proposed first change` — **exactly one** change to test first, as a proposal for TJ, not a decision. It states: what changes (file, setting or rule); why this one first (which ranked causes it tests, and why testing it isolates them); what result would confirm it and what would refute it; and its rough cost in host jobs and wall time, estimated from `GATE.md`'s measured walls and call counts. It must not propose lowering a count, dropping a family, or changing the gate's PASS rule (those are TJ's alone and outside the standing grant); if the evidence points there, it says so in the ranking and proposes no change.
   10. `## Open, not measured` — every question the diagnosis could not settle without new computation. Each item: the question, the proposed experiment (inputs, command shape, host jobs and rough cost), and what each outcome would mean. These are **proposals for TJ to approve, not run**.
   11. `## Reproduce` — every scratch command whose output the report quotes (item 4), numbered so claims can cite them, plus the licence log's one-line summary.

3. **The claim rule.** Every factual claim ends with a tag in exactly this form:
   `[confidence: high|medium|low; source: <source>]`, where `<source>` is one or more, `;`-separated, of:
   - `<repo path>:<line>[-<line>] @ <sha>`, or for JSON `<repo path>#<json key path> @ <sha>`; the sha is `2327af2` unless the file changed after it (it must not, item 6);
   - `log <file name>:<line>` for a gate log, by file name only, never its directory;
   - `eta <path>:<line> @ <eta sha>`;
   - `doc <citation>` (author, title, year, and DOI, URL or section);
   - `cmd R<n>` for a result of the `## Reproduce` section's command `R<n>`, together with its input files' repo paths.

   **Confidence:** `high` = read directly at the cited source, or computed by a cited command from committed files; `medium` = an inference from cited evidence with one reasoning step the source does not show; `low` = plausible, not shown by the record. A claim that cannot carry a source is not made, or goes to `## Open, not measured`. No absolute or home path anywhere in the file.

4. **Scratch analysis, not committed.** Pure-Python analysis over committed geometries is allowed: distances, covalent graphs, comparing constructed and relaxed end points, reading JSON.
   - Scripts and their outputs live **outside the repository** in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis/`. They are cited by file name only, with each script's sha256 recorded in `PROOF.md` so the auditor can re-run it.
   - They may import `eta_tsopt` for its graph and geometry helpers (run as `uv run --frozen python -I <script> …` from the project root), but **never construct or call a calculator** of any kind (no xtb, no GFN2, no LEPS, no surrogate; no single point, energy or gradient).
   - `## Reproduce` quotes each command as `R<n>: uv run --frozen python -I <script name> <repo-relative args>` with the lines of output the report uses.

5. **`PROOF.md` licence log** (TS rule 9): every outside source consulted (a paper, a doc page, eta), with its licence or terms, where that was read, and the date. If no third-party code was opened, it says so. The slice's `proof/19-*.md` artifacts are written with `hyper_spec.py proof`.

6. **Nothing else changes.** The only files the slice adds or edits are `research/cores/v0.7.0/DIAGNOSIS.md`, this slice's `PROGRESS.md`, `PROOF.md` and `proof/` files, the generated mission `PROGRESS.md` table, and the ledger (`spec/compiled/architecture.yml`, through the audit's scripts only). No gate rule, PASS rule, fixture, default, tool, test or shipped table changes; no run directory is touched; no new gate attempt is made.

7. **Hand-back.** The builder hands back to the lead with the commit sha, the `## Summary for TJ` section verbatim, the proposed first change in one line, and the count of claims by confidence. The lead sends the report to `advisor-lead@kernel` for the page (TJ's row `qitem-20261208134210-2103c603`).

## 3. Implementation Plan (Task List)

- [x] Read slice 10's SPEC and `PROOF.md`, mission §5.8, §5.10, §5.12 and slices 08 and 09's SPECs for what each tool was meant to do. Record HEAD as Start.
- [x] Read the five run directories, `GATE.md` and the five gate logs; fill `## Per-run table`.
- [x] Trace the 201 and 9002 limits and the Hessian decision through `research/cores/v0.7.0/tools/band_guess.py`, `run_metal.py` and `src/` (the router, the minimiser and `find_ts_b1`'s band); write sections 6 (d) and 7.
- [x] Write the scratch graph comparison in `$HOME/.hacf/ts-hacf/runs/v0.7.0/diagnosis/`; write sections (a) and (b) from its output, recorded as `R<n>`.
- [x] Write (c), the ranking, the first change and the open list.
- [x] Run the home-path scan and the heading check (proof contract), then the oracle once as a host job, log in `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
- [x] Commit `DIAGNOSIS.md` and the slice's files by explicit path.

## 4. The Negative Space (Constraints)

- **DO NOT** call xtb, GFN2 or any calculator: no single point, energy, gradient, relax, band or route, and no host job other than the pytest oracle.
- **DO NOT** re-run, tune, "try" or prototype a fix, even in a scratch directory.
- **DO NOT** change a gate rule, the PASS rule, a fixture, a default, a band setting, a cap, a count or a family; **DO NOT** start a new gate attempt.
- **DO NOT** edit `src/`, `tools/`, `tests/`, `research/priors/`, `research/cores/v0.7.0/tools/`, any run directory or `GATE.md`.
- **DO NOT** commit a scratch script or its output, or `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/`; **DO NOT** read or commit `spec/archive/`.
- **DO NOT** read xtb's, Sella's or ASE's source, or any third-party code before its licence is read and found safe (rule 9); docs and papers only.
- **DO NOT** read anything the clean room forbids (item 1), or list or search `~` or `~/Documents`.
- **DO NOT** write an absolute or home path into `DIAGNOSIS.md` or any committed file; cite logs by file name only.
- **DO NOT** make a claim without a confidence and a source, or mark a claim `high` whose source does not show it directly.
- **DO NOT** propose more than one first change, or a change that lowers a count, drops a family or changes the PASS rule.
- **DO NOT** write to eta-rxncat or run anything there but read-only `git` commands.

## Proof contract

- [ ] `git diff --name-only <start>..HEAD` lists only `research/cores/v0.7.0/DIAGNOSIS.md`, this slice's `PROGRESS.md`, `PROOF.md` and `proof/` files, `missions/release-0.7.0/PROGRESS.md` and `spec/compiled/architecture.yml`. (`<start>` is this replan's commit, R9.)
- [ ] `git diff --exit-code 2327af2 -- src/ tools/ tests/ research/priors/ research/cores/v0.7.0/tools/ research/cores/v0.7.0/GATE.md research/cores/v0.7.0/pd_oa_arcl/H research/cores/v0.7.0/ni_oa_arcl/H research/cores/v0.7.0/pt_oa_sih/H research/cores/v0.7.0/rh_52_re/H research/cores/v0.7.0/ru_22_form/H; echo $?` prints 0.
- [ ] `grep -nE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' research/cores/v0.7.0/DIAGNOSIS.md; echo $?` prints only `1`.
- [ ] `grep -c '^## ' research/cores/v0.7.0/DIAGNOSIS.md` prints 11, and `grep -n '^## ' …` shows item 2's headings in order: `Summary for TJ`, `Per-run table`, `(a) End-point construction`, `(b) The GFN2 relax changes the bonding`, `(c) CI-NEB band non-convergence`, `(d) The route on TM complexes, and route_hess=0`, `Where 201 and 9002 come from`, `Causes ranked by evidence`, `Proposed first change`, `Open, not measured`, `Reproduce`.
- [ ] The `Per-run table` has five rows; (b) covers pt, rh and ru by name; (c) covers ni and ru; (d) states for `route_hess=0` whether a Hessian was available, requested or skipped, with a file and line in `src/`; the 201/9002 section names a file and line for each number and holds the `Finding about the spec, not a fix:` paragraph; `Proposed first change` names exactly one change with its confirm/refute result and cost; `Open, not measured` has at least one item, each with an experiment and a cost.
- [ ] Every factual sentence under headings 2–10 carries a `[confidence: …; source: …]` tag; `PROOF.md` gives the counts by confidence level.
- [ ] **The auditor independently re-checks every `high` claim's source** (opens the file at the sha and line, the log line, the doc, or re-runs the `R<n>` command from the script whose sha256 `PROOF.md` records) and samples at least a third of the `medium` and `low` claims. A `high` claim its source does not show fails the slice.
- [ ] `PROOF.md` has the licence log (item 5) and each scratch script's file name and sha256.
- [ ] No host job other than the oracle: the host job history since Start shows only the oracle's job for this slice.
- [ ] The slice oracle exits 0.
- **The audit verdict is on whether the report is evidenced and faithful to its sources, not on whether the chemistry is right.**

## Source material

- Mission §2.4 R9 (TJ's answer and both rows), §5.8, §5.10, §5.12, §6.
- Slice 10 (`missions/release-0.7.0/slices/10-phase-g-gate/SPEC.md`, `PROOF.md`, `proof/10-qa.md`; audited, not edited), slice 09 (`09-band-driver-tools`, the tools and the PASS rule), slice 08 (`08-metal-fixtures-heldouts`, the construction rules).
- `research/cores/v0.7.0/GATE.md` and the five `H/` run directories at `219dcb7`.
- TJ's decision: advisor row `qitem-20261208134210-2103c603` (answering `qitem-20261208115134-22798aa99d5e9bba`); lead's stage row `qitem-20261208134319-e6f7677ceec9ad28`.
- Lore: ADR-0064.

## Intent visual

N/A (non-visual slice; the report is Markdown, published as a page by the advisor).

## Status

- compiled (R9)

## Dependencies

- OPR.0.7.0.10 (10-phase-g-gate): the five committed runs and `GATE.md` this slice reads. Slices 11–17 stay behind a passing gate (mission §5.12, §5.20); this slice does not open them.
