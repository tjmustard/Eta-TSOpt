# Progress - 06-provenance-hygiene

> Current state and retained outcomes for this slice. `hyper_spec.py progress` regenerates
> "Current state" and appends to "Outcomes"; never rewrite an Outcomes line.

## Current state

<!-- BEGIN HACF GENERATED: current-state -->
- hacf_status: audited
- status: done
- last event: 2026-12-07T05:08:20+00:00 audited
<!-- END HACF GENERATED: current-state -->

## Outcomes

- 2026-12-07T04:34:17+00:00 compiled - created by hyper_scope.py slice create
- 2026-12-07T04:36:40+00:00 executing - escape_tracking: v1 Start: 2daf85c4452e718adfd226537374249dbe31bc0c part 1 (pre-mine) of slice 06
- 2026-12-07T04:47:31+00:00 executed - Start 2daf85c; part-1 commit 78bcfd3 (merge tool, 4 tests, guard test, Credits, addendum); part-2 commit = this slice's last commit. TJ licence answer (advisor row qitem-20261207044104-5415d158, relayed by orch-lead 12-07 04:41Z): "A: MIT is the licence (Rec)". --licence MIT passed. Re-mine: job ts-v050-t1x-remine exit 0 (2m47s incl. queue). MINER source=hdf5 triplets=10073 skipped=1 keys=267 sha256=6a20f8a3f49c50d462270d10d4c44ca102e788072e2096a91d70b5a0f598b629 / below_floor=297. FAITHFUL equal_after_normalising=command,miner keys=267 output_sha256 (mine output): a7d89f30ae4ee791a87a171b5dfcd4122778ffa3b57d7a75386a4bc4b40a10ca shipped table sha256: 688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad (351822 bytes) MERGE lit=6 mined=267 replaced=267 gaps=3 shadowed=0 filled=0 below_floor=0 (second run: bytes unchanged) check_priors exit 0: PRIORS entries=273 lit=6 mined=267 by_eye=4 gaps=3 failures=0 PASSED tests/unit/test_shipped_priors_r5.py::test_shipped_table_hygiene PASSED tests/unit/test_shipped_priors_r5.py::test_hygiene_rule_rejects_local_strings Page lines: Mined records store the miner's command with paths relative to the run root $HOME/.hacf/ts-hacf, and no absolute or home path; the input is also identified by its sha256. Miner version eta_tsopt 0.5.0. Licence finding (verbatim): MIT, single-source, uncontradicted. The only licence statement for the Transition1x data is DataCite's rightsList (MIT, SPDX mit), on both the version-4 DOI and the unversioned DOI. No source names any other licence. Figshare's own license field is empty on both API records, the Figshare article page could not be fetched, the paper names no data licence, and the loader repository has no LICENSE file. So MIT is stated at the DOI registry, and nothing corroborates or contradicts it. Whole-tree home-path scan at 78bcfd3 (before the part-2 commit; file:count): release-0.1.0 02-licence-gate proof/01-guard.md:2; release-0.1.0 04-external-calculators proof/01-guard.md:3; release-0.3.0 04-ac1-gfn2 proof/04-qa.md:2 and SPEC.md:2; release-0.3.0/SPEC.md:2; release-0.4.0/SPEC.md:1; release-0.5.0 05-shipped-priors/SPEC.md:2; release-0.5.0/SPEC.md:2; src/eta_tsopt/library/data/motif_priors.json:267 (cleared by this slice's commit). None of this slice's files. Shipped-surface scan: the SPEC command prints pre-existing literal "~/" lines (xtb_cli.py, test_xtb_cli.py, eta_contract PROVENANCE.md, slice 03/05 docstrings) and the tool's/guard's own marker strings; no /home/ or /Users/ path. See handoff deviation. Oracle: pytest tests/unit 1039 passed exit 0 (host job ts-v050-s06-unit2); ruff check 0; ruff format --check 0; mypy 0.
- 2026-12-07T05:08:20+00:00 audited
