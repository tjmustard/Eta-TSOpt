# PROOF - OPR.0.7.0.26 TS-computed values replace the Kubelka and PNAS cited values: the `computed_ts` scheme, one SN2 GFN2 run, the DA value from TS's own core run (R15)

> Execute's evidence, by Proof-contract item. Start `bbfbcea6dcfd64f666396f46514e7b830bc71e6c`; tools commit `e8684b9`; data commit `681e393`. Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **Tools committed before the host job.** `e8684b9` holds the code, tests and the limits table; `research/priors/own/sn2_cl_ch3cl/` did not exist then. The table is `research/priors/own/LIMITS_sn2_cl_ch3cl.md` (Deviation 1). Every value of item 4's table held; only line numbers moved (listed in the file).
- **Host job.** `ts-v07x-own-sn2`, one attempt, waited about 13 minutes on another rig's lock, final `exit: 0` (never 75). Route line: `ROUTE tier=1.5 converged=True irc=True grad=70 hess=2 learned=off match=True`. `result.json`: converged, irc_verified, `irc_reaction_match` true, one mode below the cutoff, charge -1. xtb `6.8.0` from `$ETA_TSOPT_XTB --version`. Recorded in `research/priors/own/sn2_cl_ch3cl.run.json`.
- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_computed_ts.py tests/unit/test_sources.py tests/unit/test_shipped_priors.py tests/unit/test_motif_schema.py tests/unit/test_library_tools.py tests/unit/test_shipped_cores.py tests/unit/test_tier15_seed.py`: 178 passed, exit 0.
- **check_priors.** `python -I tools/check_priors.py --table ... --sources ~/.hacf/ts-hacf/sources/v0.5.0 --mined ~/.hacf/ts-hacf/mined/v0.5.0`, exit 0:
  - `PRIOR key=C_sp2_cn3--forming:ring6--C_sp2_cn3 scheme=computed_ts+source check=pass`
  - `PRIOR key=C_sp3_cn4--breaking:acyclic--Cl_term_cn1 scheme=computed_ts+source check=pass`
  - `PRIOR key=C_sp3_cn4--forming:acyclic--Cl_none_cn0 scheme=computed_ts+source check=pass`
  - `PRIORS entries=273 lit=3 mined=267 by_eye=3 gaps=3 failures=0`
- **Values (measured, none typed).** DA key: atoms `[[0,5],[3,4]]`, values 2.314871 and 2.315259, median 2.315065 (matches the resolver's prototype). SN2 forming (atoms `[[0,5]]`) and breaking (`[[0,1]]`) both 2.209113 (symmetric TS).
- **Backfill and validate.** `backfill_sources.py --check`: `SOURCES items=274 failures=0`, exit 0. `library validate --categories --list-approved` exit 0. `library validate --commercial` exit 0:
  - `COMMERCIAL drop C_sp2_cn3--forming:ring6--C_sp2_cn3 doi=10.1073/pnas.1209316109 reasons=licence:none-stated`
  - `COMMERCIAL drop C_sp3_cn4--breaking:acyclic--Cl_term_cn1 doi=10.1021/acs.jpca.6b12240 reasons=nc,nd,licence:LicenseRef-ACS-AuthorChoice-CC-BY-NC-ND`
  - `COMMERCIAL drop C_sp3_cn4--forming:acyclic--Cl_none_cn0 doi=10.1021/acs.jpca.6b12240 reasons=nc,nd,licence:LicenseRef-ACS-AuthorChoice-CC-BY-NC-ND`
  - `COMMERCIAL drop diels_alder_c6_4plus2_v1 doi=10.1073/pnas.1209316109 reasons=licence:none-stated`
  - `COMMERCIAL dropped entries=3 cores=1 kept entries=270 cores=0`
- **Reproduction.** The three files at `bbfbcea` copied to a scratch directory, then `uv run --frozen python -I research/priors/own/write_r15_entries.py --table <copy>/motif_priors.json --cores <copy>/conserved_cores.json --sources <copy>/sources.json`: exit 0; `diff` of each of the three copies against the committed file: exit 0, 0, 0.
- **Untouched paths.** `git diff --exit-code bbfbcea -- research/priors/snapshots research/cores tests/data src/eta_tsopt/library/data/conserved_cores.json` exit 0 (the backfill changed no core record).
- **Full oracle once** (`PYTHONDONTWRITEBYTECODE=1`): `pytest tests/unit tests/integration` 1655 passed, 2 skipped; `ruff check .` exit 0; `ruff format --check .` 586 files formatted, exit 0; `mypy` 52 source files clean.
- **Licence checks:** no third-party code was read. The Kubelka and Black numbers reached TS only through the committed snapshot (TJ's D3 start constraints).

## Deviations for the auditor to rule on

1. **LIMITS location.** The slice asks for `<sn2>/LIMITS.md`. `route --out` must be new or empty (`cli.py:157`) and item 4 says `<sn2>` must not exist before the job, so a file inside it would make the run refuse. It sits at `research/priors/own/LIMITS_sn2_cl_ch3cl.md`.
2. **Error message.** Item 1 says the message becomes "needs a lit, mined or computed_ts record". `test_motif_schema_r1.py:125,130`, `test_sources.py:310` and `test_shipped_priors.py:297` match "needs a lit or mined record", and the spec allows no edit to them. The message is "needs a lit or mined record, or a computed_ts record", which keeps those lines passing.
3. **env.** `ETA_TSOPT_XTB` is a home path, which the record's env rule refuses. The record's `env` is `{"OMP_NUM_THREADS": "1"}` (as the DA core's); the xtb version is recorded.
4. **Added `computed_ts` to two sets in `tools.py`** the spec does not name: the `validate` uncited set (`_check_motif`, else a `computed_ts` entry is reported uncited), `commercial_findings`' "cites a source" set, and the sign-off citing set of `approve_motif`. Helpers `reaction_bond_atoms` and `measure_bonds` were added to `tools.py` for the shared measurement.
5. **Ledger.** `spec/compiled/architecture.yml` is tracked and committed (the updater flagged `library`, radius `router`); it is not in the name-only list. `ensure-node` skipped the glob touch `research/priors/own/**`; `unmapped` lists mission PROGRESS/SPEC files and `spec/archive/` (pre-existing untracked).

## Residue / caveats

- The SN2 TS is GFN2 at 2.209 A against Kubelka's 2.351 A (ZORA-OLYP); the table now holds TS's own value. The Kubelka cap n=2 and the snapshot `688ac00e...a2ad.json` stay open with TJ.
- Two untracked paths predate this slice and were not staged: `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` and `spec/archive/`.

## Artifacts

- proof/26-qa.md - qa PASS: three computed_ts priors check=pass; commercial drops 3 entries + DA core; full oracle 1655 passed
