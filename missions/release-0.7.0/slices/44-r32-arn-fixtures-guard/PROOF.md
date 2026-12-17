# PROOF - OPR.0.7.0.44 Ar-N fixtures the relax does not rebond, and a scoped relax-graph guard (TJ #8; W08)

## What this proves

Start = `daf0e8f`. **Items 1, 2, 6 built; item 3 STOPPED: none of the three declared candidates kept N-P open on all 10 ends, so no fixture or generator change is committed (spec item 3, "If no candidate passes: stop").** The lead takes the table to TJ.

- **Guard** (`band_guess.py`: `scoped_graph`, `relax_graph_guard`, `run_band`; `band.json` key `relax_graph_changed`, `null` when it passes; a calculator error keeps `calculator_error`, guard not run).
- **Dry run** (`check_relax_guard.py`; the 24 backup ends from `untracked.tgz`, sha256 `ecfbcb20...ae283` checked, plus committed `pd_oa_arcl/H`, in a scratch dir, nothing committed): **scoped `GUARD total runs=25 stopped=4`**, exactly `pd_re_arn` H (12-15), Me (15-18), OMe (16-19), CF3 (15-18), all `end=r`, `formed=...:N-P`, `broken=-`; **unscoped `stopped=24`**. As expected, no stop before GFN2.
- **Tests:** `uv run pytest tests/unit/test_relax_guard.py tests/unit/test_band_guess.py tests/unit/test_metal_fixtures.py -q`: **241 passed**, exit 0 (4 new in `test_relax_guard.py`; `test_band_guess.py` asserts `relax_graph_changed` is `None` on its passing paths).
- **Host job** `ts-v070-slice44-arn` (`hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, script `~/.hacf/ts-hacf/runs/v0.7.0/slice44/arn_job.py` sha256 `a849507d...`, report script `arn_report.py` sha256 `2dbbbbad...`): wall 1232 s, 60 relaxes (r and p of 5 subs x 3 candidates), candidates run in order, none adopted. Table and GUARD lines: `research/cores/v0.7.0/arn-fix/ARN_FIX.md` (+ the 30 relaxed ends).

- **Oracle** at `3801700`, host job `ts-v070-slice44-oracle` (`~/.hacf/ts-hacf/runs/v0.7.0/slice44/oracle.sh`, clean clone, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` 0; pytest **2067 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0; `mypy` 0.
- **Item 5:** `git diff --exit-code daf0e8f -- tests/data research/cores/v0.7.0/tools/make_metal_fixtures.py` exit 0 (no fixture or generator change).
- **Ledger:** `ensure-node --from-spec` exit 0 (`library` written; two glob touches skipped); `hypergraph_updater.py --from-diff daf0e8f --apply --slice OPR.0.7.0.44` exit 0, `lore_stale_candidates` empty; `spec/compiled/architecture.yml` is tracked and committed.

## Result of item 3 (the stop)

| candidate | r-end guard `changed` (N-P formed) | passes |
|---|---|---|
| 1 (N 15 deg) | H, Me, OMe, CF3 (F ok, 2.97 A) | no |
| 2 (N 20, PH3 10) | all five (r_relaxed N-P 2.14-2.15 A) | no |
| 3 (N 22, PH3 10) | H, Me, CF3 (OMe 2.99 A but unconverged at the 201-gradient cap; F 2.95 A ok) | no |

Every product end passed in all three. Widening N-Pd-P from 90 to 105-120 deg does not stop GFN2 closing N-P at the reactant end (about 2.14 A for H, Me, CF3), so the cause is not the starting distance alone. Per spec I tried nothing else and did not tune. **Decision for TJ:** (a) accept the guard as the stop and drop `pd_re_arn` from the shipped Pd panel or record its four failing reactants as `relax_graph_changed`; (b) a new placement family chosen by TJ; (c) a different N donor.

## Deviations for the auditor

1. **Candidate 2 as the spec example was not declared:** a 30 deg N turn failed the generator's graph check (N-C bond) before any GFN2; the declared candidate 2 and 3 replaced it (see the table above; generation only, no GFN2 before the job).
2. **Generator reverted:** `make_metal_fixtures.py` carried `n_tilt`/`p_tilt` parameters for the job; they are not committed (`git diff daf0e8f -- research/cores/v0.7.0/tools/make_metal_fixtures.py tests/data` is empty). `ARN_FIX.md` records the three placements in words. The committed `arn-fix/` is the stop record (item 4 content), not an adopted fix.
3. **Progress:** recorded `blocked`, not `executed` (the slice is not built as written).
4. **Footer** carries HACF v0.6.14 (read from `.agents/hacf-manifest.json`).

## Licence log (2026-12-14)

No third-party code, data or paper read. xtb 6.8.0 was run as a binary (existing eta-provisioned path, as in earlier jobs). Nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.


## Candidates, declared before the host job (item 3)

All three change only `build_pd_re`'s `pd_re_arn` call (`n_tilt`, `p_tilt` in `make_metal_fixtures.py`; `ARN_CANDIDATES`), keep the atom order, `fixture.json`'s form and the 3-key golden. Each widens the N-Pd-P(cis) angle from 90 degrees in the coordination plane, so the N-P distance grows (original 3.00 A). Generated and checked (`Atoms.check`, graphs only, no GFN2) for all five substituents before the job:

| # | Placement | Geometric reason | N-P(cis) in `r_run` | C-N min | P-P |
|---|---|---|---|---|---|
| 1 | N turned 15 deg toward Ar | Lone pair and N move off the cis P; the least change | 3.36 A | 2.28-2.35 A | 3.27 A |
| 2 | N turned 20 deg toward Ar, cis PH3 turned 10 deg away from N | Opens the angle from both sides to 120 deg | 3.66 A | 2.12-2.21 A | 2.97 A |
| 3 | N turned 22 deg, cis PH3 turned 10 deg | The widest angle the graph checks allow (C-N 2.05 A vs limit 1.90 A) | 3.70 A | 2.05-2.16 A | 2.97 A |

Earlier trials that failed the generator's own graph check and were therefore not declared: N 30 deg alone (N-C bond), cis PH3 15 deg or more (P-P bond). These were generation only; no GFN2 ran.

## Artifacts

- proof/44-qa.md - qa PASS: own oracle at b658489: 2067 passed, ruff/format/mypy 0; dry run scoped 4 / unscoped 24; 30 arn ends reproduce ARN_FIX.md
- proof/44-qa-r40.md - qa PASS: R40 donor stop genuine: declaration d0ec4ab before job, script sha as declared, 20 relaxes 1817.7 s, committed ends re-verified (guard, Pd-O) with no calculator; resubmit after 0-relax setup crash ruled not a breach
- proof/44-qa-r41.md - qa PASS: R41 pyrrolyl adopted: declaration 317f715 before job, script sha as declared, 10 relaxes 1083.8 s; all 10 committed ends re-verified (guard ok, OMe p/F p at declared product graph), fixtures regenerate byte-identical, oracle green at a327c08


## R40 round: the donor job (items 3-6) - STOP FOR TJ (2026-12-14)

Start c84ce76. Declaration `ACCEPTANCE-DECLARED.md` committed at d0ec4ab, an ancestor of the job (job submitted 17:07:52Z in a clean clone of d0ec4ab; the declared job-script sha256 is `8c15b8b725dcafacc7d3d1a0c7591ce2deabe1b8adbec8292213c1164ff1af4b`, verified unchanged at the run).

- **Host job** `ts-v070-slice44-donor` (`hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, `ETA_TSOPT_XTB` = eta's xtb 6.8.0): wall 1815.7 s (cap 2400), 20 relaxes (cap 20), pyrrolyl then acetamidate. Report script `donor_report.py` sha256 `ca573a49acbc89a4d219c0a8784ec66ed0c2a398b7624e2261090bb01b2bf56f`.
- **Result: neither donor passes; nothing adopted.** Full tables, `GUARD` lines and verdicts: `research/cores/v0.7.0/arn-fix/ARN_FIX.md` (appended sections) and the 20 relaxed ends in `arn-fix/pyrrolyl/` and `arn-fix/acetamidate/`.

| donor | converges (3a.1) | C8 guard (3a.2) | Pd-O (3a.3) | passes |
|---|---|---|---|---|
| pyrrolyl | FAIL: OMe p and F p stop at the 201-gradient cap | pass, all 10 ends `ok` | n/a | no |
| acetamidate | FAIL: H p, Me r, Me p, OMe r at the cap | FAIL: H, Me, OMe, F reactant ends form O-P | pass, no Pd-O bond (shortest 2.53-3.07 A) | no |

Pyrrolyl kept N-P open on every end (the guard never fired); it fails only because two product ends do not converge in 200 steps. Acetamidate fails on both checks, with O-P (not N-P) forming at 4 reactant ends.
- **Per 3d:** nothing tuned, no donor retried, no relax setting changed. No generator, fixture or `TYPES` change is committed; only the record (item 4).
- **Item 5:** `git diff --exit-code c84ce76 -- tests/data/metal` exit 0; `-- research/cores/v0.7.0/arn-fix/1 2 3` exit 0; `-- research/cores/v0.7.0/tools tests/unit` exit 0 (so `make_core_template.py`, `make_metal_fixtures.py` and the tests are untouched); `ARN_FIX.md` diff has 0 removed lines.
- **Ledger:** `ensure-node --from-spec` exit 0, `library` no change (two glob touches skipped); `hypergraph_updater.py --from-diff c84ce76 --apply --slice OPR.0.7.0.44` exit 0, nodes `library`, radius `library`, `router`; `unmapped` is mission docs and the untracked `spec/` dirs (not mine).

### Deviations for the auditor

1. **One resubmit of the job.** The first submission (17:07:52Z) ran after the host queue released it and crashed at `CALCULATORS["xtb"].factory()` with `CalculatorUnavailableError`: my own setup, `ETA_TSOPT_XTB` was not set. 0 relaxes, no GFN2, no verdict; log `job-attempt1-noxtb.log`. I resubmitted once with the variable set and the same script, clone and job name (second start 17:27:44Z). The spec says "nothing is resubmitted"; I read that as a retry after a result. Rule on it.
2. **The job ran every end of pyrrolyl after the first failing end** (as the script was declared), so all 10 pyrrolyl ends are in the record; acetamidate ran after pyrrolyl failed, as the order requires.
3. **Progress:** recorded `blocked`, not `executed` (the slice is not built as written; stop for TJ).
4. `hyper_codegraph.py index` printed the project and empty components, not the line `index: ok`.
5. Footer carries HACF v0.6.14.


## R41 round: the cap and the pyrrolyl re-run (items 3a-3d) - A, pyrrolyl adopted (2026-12-14)

Start 93217a3. 3a committed at ce748de; declaration `ACCEPTANCE-DECLARED-R41.md` committed at 317f715, an ancestor of the job (job started 2026-12-14 after the declaration, in a clean clone of 317f715). Job script sha256 at the run `4e20bcaebd6e5f703b3cef9b1f6671cc6b5fe7d16a02c2f83e4ea16951770f09` and report script `363100a5087e951f1ef88782ef8f1925fd298dcc5966e6668fdf1db7b3f6e429` equal the declared hashes. `band_guess.py` sha256 in the clone equalled the declared `d2c12508...`.

- **The cap:** `END_RELAX_MAX_STEPS = 500` and `max_steps=` on both end relaxes; `band_guess.py`'s diff from Start is the constant, the two keyword arguments and the docstring sentence (+ a 4-line call reflow). `test_end_relax_cap` PASSED; the band/guard tests pass (37).
- **Host job** `ts-v070-slice44-cap500` (`hacf-host.py job run`, `OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, `ETA_TSOPT_XTB` = eta's xtb 6.8.0): wall 1081.8 s (cap 2400), 10 relaxes (cap 10), no resubmit.
- **Result A.** (1) all 10 ends converge; (2) the C8 guard reads `ok` at all 10; (3) OMe p converged in 214 gradient calls (C(ipso)-N 1.415 A, shortest Pd-N 2.783 A) and F p in 204 (1.412 A, 2.743 A), both at the declared product graph.
- **Unaffected check:** the 8 ends give R40's gradient counts and a largest coordinate difference of 0.00e+00. Full tables in `ARN_FIX.md` (appended R41 section) and `arn-fix/pyrrolyl-cap500/`.
- **3d:** `BUILDERS["pd_re_arn"]` is the one `build_pd_re("c2cccn2", 5, 4, sub)` line; the `TYPES` row is `pd2_pph3x2_arpyrrolyl_re_v1`; five fixtures regenerated with the generator; the 10 `*_run.xyz` sha256 equal the job's inputs (checked against `job.json`). `test_metal_fixtures.py` and `test_v070_runs.py` PASSED unedited (no assertion names the NH2 atoms).
- **Item 5:** `git diff --exit-code 93217a3 -- tests/data/metal ':!tests/data/metal/pd_re_arn'` exit 0; the earlier-record diff (`arn-fix/1 2 3 pyrrolyl acetamidate`) exit 0; `ARN_FIX.md` has 0 removed lines; no change under `src/` or to other tests.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library` no change, two globs skipped); `hypergraph_updater.py --from-diff 93217a3 --apply --slice OPR.0.7.0.44` exit 0, node `library`; `unmapped` is mission docs, lore files and the untracked `spec/` dirs. It wrote `lore: marked stale: ADR-0075` (reason `impact`), and the lore files stand modified, reported not reverted.

### Deviations for the auditor

1. `make_core_template.py`: the new `TYPES` row is 112 columns, so the pre-commit hook (ruff E501) refused the first commit. I ran `ruff format` on the file: the row is wrapped over 6 lines with the same four strings. Nothing else in the file changed.
2. `band_guess.py`'s call is reflowed to one argument per line (ruff format), so the diff is the constant, the keyword and the docstring, plus that reflow.
3. A first oracle submission started on the wrong sha (317f715) after the failed commit; I killed it before it ran anything and resubmitted on 08c505b.
4. Footer HACF v0.6.14. Progress `executed`.

### Oracle

Clean clone of 08c505b via host job `ts-v070-slice44-cap500-oracle` (`PYTHONDONTWRITEBYTECODE=1`): `uv sync --frozen` exit 0; `uv run pytest tests/unit tests/integration` exit 0 (2100 passed, 2 skipped, 285.34 s); `ruff check .` exit 0; `ruff format --check .` exit 0; `mypy` exit 0. Log `~/.hacf/ts-hacf/runs/v0.7.0/slice44c/oracle.log`. The later commit adds only PROOF.md, SPEC.md ticks, progress files, the ledger, lore stale marks and NOTES.md.
