# PROOF - OPR.0.7.0.29 R19 checks: the Ru gate item with C7 as CHPh in the [2+2] orientation, and Pt(dhpe) + benzene C–H oxidative addition, one GFN2 relax check each (no gate attempt)

> Execute's evidence, by Proof-contract item. Start `b5b2576`. `<tools>` is `a495f79`, the run commit `c95365d`; the audit-ready commit adds the reading, this file and progress. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **`<tools>` before either job.** `a495f79` holds the four tools, `<ph>`'s and `<pa>`'s five files each and `docs/LICENSING.md`, and nothing else. The first host-job log, `~/.hacf/ts-hacf/runs/v0.7.0/r19-pt-arh-20261210T005058Z.log`, was opened after that commit.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_measure_r19.py tests/unit/test_measure_r14.py tests/unit/test_measure.py tests/unit/test_measure_2r.py tests/unit/test_metal_fixtures.py -v`, run through the host queue: at `<tools>` **221 passed, exit 0**; at the end **221 passed, exit 0**. Every item 8 test is there (37 ids, parametrised included), and slices 08, 21, 22 and 24's tests are unchanged.
- **Builders regenerate.** `uv run --frozen python -I research/cores/v0.7.0/tools/build_ru_chph.py --out <tmp>`, then `diff -r <tmp> research/cores/v0.7.0/measure-r19/ru-chph/fixture`: `diff ph exit: 0`. The same for `build_pt_arh.py` and `pt-arh/fixture`: `diff pa exit: 0`.
- **Host jobs, one attempt each, neither 75 nor 4:**
  - `ts-v070-r19-pt-arh`: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r19-pt-arh-20261210T005058Z.log`.
  - `ts-v070-r19-ru-chph`: `exit: 0`, log `~/.hacf/ts-hacf/runs/v0.7.0/r19-ru-chph-20261210T011011Z.log`.
- **The two `MEASURE` lines, verbatim:**
  - `MEASURE ph ru_22_form_chph exit=0 stop=max_steps/converged outcome=FAIL:proton_moved_r+diff grad=367 hess=0 fd_grad=0 wall_s=929.754`
  - `MEASURE pa pt_oa_arh exit=0 stop=converged/converged outcome=PASS grad=80 hess=0 fd_grad=0 wall_s=39.972`
- **Report.** `uv run --frozen python -I research/cores/v0.7.0/tools/measure_r19.py --report; echo $?` prints both lines and `0`. A second run leaves the block byte-identical.
- **Run records.** `ru-chph/relax/run.json` and `pt-arh/relax/run.json` hold `status: finished`, both relax records, `checks` and `verdict`, with `orientation` (ph) or `reaction_source` (pa). `test_committed_runs` checks this.
- **LICENSING.** `git diff b5b2576 -- docs/LICENSING.md` adds the `## Reactions chosen from a restricted paper` section after `## TJ's decisions on the ingestion gap analysis (D1 to D7)`. In `## Where restricted numbers still sit` it replaces slice 28's one sentence ("The same numbers are in the shipped table of the released versions up to v0.6.x (public history, unchanged); v0.7.0 replaced them (slice 26).") with the released-history paragraph. That paragraph names v0.5.0 to v0.6.x, doi:10.1021/acs.jpca.6b12240 (CC-BY-NC-ND), doi:10.1073/pnas.1209316109 (no licence stated) and row `qitem-20261209225027-9b37e513`. Slice 28's snapshot paragraph is kept as it is.
- **Untouched.** item 0's long `git diff --exit-code b5b2576 -- src/ tools/ tests/data/ … missions/release-0.7.0/closed` exits 0 (`untouched exit: 0`). `test_frozen_tools_unchanged` (12 ids) and `test_frozen_measure_r14_unchanged` pass.
- **Name-only** `git diff --name-only b5b2576..c95365d`: the four tools, `docs/LICENSING.md` and 19 paths under `research/cores/v0.7.0/measure-r19/`. The audit-ready commit adds this slice's `PROGRESS.md`, `PROOF.md` and `SPEC.md` (status and ticks), `missions/release-0.7.0/PROGRESS.md`, `missions/release-0.7.0/NOTES.md` (two field notes), `spec/compiled/architecture.yml` (the ledger, tracked) and the reading in `MEASURE_R19.md` (Deviation 6).
- **Push guard over `b5b2576..HEAD`:** `guard path exit: 1`, `guard blob exit: 1`, `guard snapshot path exit: 1`, and `guard snapshot blob exit: 1` (`git rev-list --objects HEAD ^b5b2576 ^origin/main`, the form slice 28 used). All four printed nothing.
- **Homescan** over the slice's paths at HEAD: `homescan exit: 1`, no line. The pre-existing hit `missions/release-0.7.0/slices/25-library-provenance/PROOF.md:14` is outside this command's paths and was not touched (the lead's note).
- **Bytecode.** `git ls-files research/cores | grep -cE '__pycache__|\.pyc$'` printed 0, and `find research/cores/v0.7.0/measure-r19 research/cores/v0.7.0/tools -name '*.pyc' | wc -l` printed 0.
- **Oracle** (`PYTHONDONTWRITEBYTECODE=1`): at `<tools>`, pytest **1712 passed, 2 skipped, exit 0**, `ruff check` 0, `ruff format --check` 0 (610 files), `mypy` 0 (54 files). At the end: **pytest 1712 passed, 2 skipped, exit 0 (the two skips are the integration smoke tests, as before); `ruff check` 0; `ruff format --check` 0 (611 files); `mypy` 0 (54 files)**.
- **Ledger.** `ensure-node --from-spec`: exit 0 (`skipped glob touch research/cores/v0.7.0/measure-r19/**`). `library`'s `files` went from 88 to 92: the three tools and `tests/unit/test_measure_r19.py` were added and none dropped. The glob was left off the node, as slice 24 left `measure-r14/**`. `hypergraph_updater.py --from-diff b5b2576 --apply --slice OPR.0.7.0.29 --json`: exit 0, nodes `library`, radius `library` and `router`, `lore_stale_candidates` empty, code graph `ok` (re-indexed b5b2576 → c95365d). `unmapped`: the lead's uncommitted `lore/MAP.md` and `lore_hypergraph.yml`, the untracked `spec/archive/**` (names only, never read), the slice and mission progress files, `SPEC.md` and the ledger itself.
- **Licence checks.** No third-party code was read. The paper was not opened: only its identity, as recorded in R17 §1.

## Results (item 11)

- **ph, `FAIL:proton_moved_r+diff`.** The checks are `n29_h40_r` false, `n29_h40_p` true and `diff_exact` false.
  - R stopped on `max_steps` (200 steps, gradient max 4.28e-3 Eh/Å). H40's nearest heavy atom is Ru6 at 1.544 Å.
  - P converged (165 steps). H40 stays on N29 (1.022 Å), but P gains Ru6–C8 and Ru6–C52.
  - Per the advisor's DO this stops the Ru line: it goes to the advisor with C/D.
- **pa, `PASS`.** All four checks are true.
  - R converged (37 steps), with Pt12–C0 2.147 Å, Pt12–C1 2.143 Å and C0–H6 1.090 Å.
  - P converged (41 steps), with Pt12–C0 2.009 Å and Pt12–H6 1.522 Å.
  - The relaxed diff is exactly the C–H oxidative addition.

## Deviations for the auditor to rule on

1. **The Pt run golden is compared as bond keys.** `diff_reactant_product` always adds the angle H6–Pt12–C1 to the run diff (bonds (6,12) and (1,12) share Pt12, and C1–H6 is never bonded). So the full key set cannot equal `PT_RUN_GOLDEN`'s three bond keys. The builder and `test_pa_graphs` compare `{b.key for b in run.bonds}`, reading item 2's "bonds … with keys equal to `PT_RUN_GOLDEN`". The key diff equals `PT_KEY_GOLDEN` in full, with no angle or dihedral key.
2. **The product ring turn is φ = 29, not the prototype's 30.** The clearance rises to 1.2859 at φ = 29 and stays at that value from there on: the limiting pair does not depend on φ. "The first maximum wins, with a 1e-9 margin" therefore picks 29. The spec calls 30 an expectation, not an asserted value. The value matches the resolver's 1.286.
3. **Dihedral tolerance in `test_ph_orientation`.** On the built ends (`build_ru_chph.reactant`, in memory) the test asserts item 1's 1e-6°. On the committed 8-decimal files it allows 1e-5°, because writing to 8 decimals adds up to about 1e-6° (H9 reads 1.16e-6° from `r_run.xyz`; in memory it is 8.6e-7°, limited by `<H>`'s own 8-decimal input). The test also asserts that the files equal the built ends within 1e-8 Å.
4. **The `dhpe` record.** `order` holds final atom indices, `[13, 16]`. Item 2 gives one `conformer` and one `order` for both ends, so the builder asserts that the two ends chose the same ones (both chose conformer 9 and order [P13, P16]). `bite_deg` is per end (104.259883° at both). The builder rounds angles and volumes in `fixture.json` to 6 decimals.
5. **The `pa` input check** tests the four bonded and unbonded pairs per start in sorted order, so the "broken Pt12–C0" case is refused with `C0-Pt12 is not bonded in r_run`. The swapped-element cases change the element in both starts, so the element check refuses them rather than the atom-order read.
6. **Task order (as slice 24).** The run files and the generated `MEASURE_R19.md` were committed first (`c95365d`), and the reading was written under the block and committed with this file, so it can cite `@ c95365d`. The plan lists "write the reading" before that commit.
7. **Files outside the name-only list:** `SPEC.md` (status and ticks), `missions/release-0.7.0/NOTES.md` (the field notes) and the tracked ledger, which the rig commits with the slice, as slices 24 and 28 did.

## Residue / caveats

- The lead's uncommitted `lore/MAP.md` and `lore_hypergraph.yml` (ADR-0069/0070 stale marks) and the untracked `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/` were left as found and not staged.
- The Ru result separates neither the substituent from the orientation nor gives a converged R. Both are recorded, not acted on (no rerun).
- The optional `ir_oa_hh` / `ir_oa_ch` checks stay unbuilt (SPEC Dependencies).

## Artifacts

- proof/29-qa.md - qa PASS: ph FAIL:proton_moved_r+diff and pa PASS recorded once each and reproduced from committed geometries; suite 1712 passed exit 0
