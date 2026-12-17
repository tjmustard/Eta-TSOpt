# PROOF - OPR.0.7.0.25 Library provenance: the source ledger, per-entry source records, the commercial filter and the generated credits (R15, no shipped value changed)

> Execute's evidence, by Proof-contract item. Start `c7517c11c8ac917d6acc050ae2788127e829c7f9`; WIP `a31d881`; fix round on `627e6a6` (R16). Audit evidence goes under `proof/` through `hyper_spec.py proof`.

## What this proves

- **Targeted tests.** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_sources.py tests/unit/test_motif_schema.py tests/unit/test_shipped_priors.py tests/unit/test_shipped_cores.py tests/unit/test_library_tools.py tests/unit/test_priors_snapshot.py -q` (host job `ts-tests-25`): 219 passed, exit 0. The audited-test diff is two edits, see Deviation 1.
- **Backfill check.** `backfill_sources.py ... --check`: `SOURCES items=274 failures=0`, exit 0.
- **Backfill counts (what the run added):** Transition1x `10.6084/m9.figshare.19614657.v4` A_stats 267; Vermeeren `10.1038/s41598-018-28998-3` A_direct 3; Kubelka `10.1021/acs.jpca.6b12240` A_direct 2; Black `10.1073/pnas.1209316109` A_direct 1 and B_facts 1 (the DA core; Transition1x did not seed it). Ledger `taken`: 267, 3, 2, 2, and 0 for Martinez (held out).
- **Validate counts unchanged.** `library validate --categories --list-approved` exits 0; `VALIDATE counts organic=267 organometallic=5 organometallic_bonds=5 cores=0 families=0` at `Start` (a detached worktree at c7517c1) and at HEAD alike.
- **Commercial.** `library validate --commercial` exits 0 with the four expected drops (the two Kubelka entries, the DA C-C entry, `diels_alder_c6_4plus2_v1`) and `COMMERCIAL dropped entries=3 cores=1 kept entries=270 cores=0`.
- **check_priors / check_cores.** `PRIORS entries=273 lit=6 mined=267 by_eye=4 gaps=3 failures=0`, exit 0. `CORES entries=1 computed=1 lit=0 gaps=3 failures=0`, exit 0.
- **No value changed.** The script (below) loads the `Start` and HEAD tables and shows every item equal once `source` records are removed: both tables `equal_after_removing_source_records`, exit 0. `git diff --exit-code c7517c1 -- research/priors/` exit 0.
- **Homescan.** `git grep -nIE '/home/...|/Users/...' HEAD -- SOURCES.md docs/LICENSING.md src/eta_tsopt/library tools/backfill_sources.py tests/unit/test_sources.py` prints nothing, `exit: 1`.
- **Captures read for item 1** (licence and front matter only; from `sources.json` `licence_read`): `datacite_t1x_v4.json` rightsList, 2026-12-07; `vermeeren2018_PMC6048108.xml` license element, 2026-12-06; `kubelka2017_PMC5330660.xml` license element, 2026-12-06; `black2012_pnas.pdf` with the shipped lit record's licence field, 2026-12-07; Martinez from eta `case.yaml` licence block at eta `61b4a7e` (`git show`, read-only), 2026-12-05. No row names `4155601`.
- **Full oracle once** (host job `ts-v070-s25-fullcheck`, with the fix in place): `pytest tests/unit tests/integration` 1650 passed, 2 skipped; `ruff check .` all passed, exit 0; `ruff format --check .` 582 files formatted, exit 0; `mypy` 52 source files clean, exit 0.
- **Fix round 2 (audit Unmet: `ruff format --check` on PROOF.md).** `uv run ruff format` applied to the `python` script block in this file (formatting only, no code change). Oracle rerun once (host job `ts-v070-s25-fullcheck2`, `PYTHONDONTWRITEBYTECODE=1`): pytest 1650 passed, 2 skipped, exit 0; `ruff check .` exit 0; `ruff format --check .` 582 files already formatted, exit 0; `mypy` 52 source files clean, exit 0.

### No-value-changed script

```python
import json, subprocess, sys

START = sys.argv[1]  # c7517c1
D = "src/eta_tsopt/library/data/"


def show(rev, name):
    return json.loads(subprocess.check_output(["git", "show", f"{rev}:{D}{name}"]))


def strip(obj):
    if isinstance(obj, dict):
        return {
            k: (
                [p for p in v if json.loads(p).get("scheme") != "source"]
                if k == "provenance"
                else strip(v)
            )
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [strip(x) for x in obj]
    return obj


ok = True
for name in ("motif_priors.json", "conserved_cores.json"):
    same = show(START, name) == strip(show("HEAD", name))
    ok &= same
    print(name, "equal_after_removing_source_records" if same else "DIFFERS")
sys.exit(0 if ok else 1)
```

## Deviations for the auditor

1. **`test_priors_snapshot.py:45` is three lines, not the spec's one.** The spec's line is 105 characters; the project's limit is 100 and `ruff format --check` (in the oracle) rewrites it. The same statement is committed as ruff formats it. The diff is one removed line and three added. Meaning is the one the spec gives.
2. **The updater (`--apply`) also changed `lore/MAP.md`, `lore_hypergraph.yml` and `spec/compiled/architecture.yml`, and marked ADR-0067 and ADR-0068 stale.** These are the framework scripts' writes, so the name-only list gains them. Not hand edits.
3. **Martinez row** reads and names eta `61b4a7e` (settled by the lead). The audited `tests/data/heldout/ru/SOURCES.md` citation of `4155601` is untouched, as ordered.

## Residue / caveats

- Open with TJ, not blocking: the Kubelka cap `n=2` (its basis is his D3-C answer, which names two values and no number), and whether the restricted-number snapshot stays in the public repository (mission 2.2).
- `ensure-node` skipped `cli.py` (owned by `router`) and `README.md` (owned by `core_contract`); node `library` written. The updater reports the nodes `core_contract`, `library`, `router`.

## Artifacts

- proof/25-qa.md - qa PASS: c7517c1..5dc721a: oracle exit 0 (1650 passed/2 skipped; ruff check, format --check 582, mypy 52 clean); iteration-1 format Unmet fixed
