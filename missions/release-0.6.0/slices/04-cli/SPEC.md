---
id: OPR.0.6.0.4
slice: 04-cli
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add cli.py and __main__.py: python -m eta_tsopt route over XYZ files (xtb or leps, staging into the fresh --out directory by default, strict JSON, exit 0/1/2 with every bad argument refused before any calculator call) and learned review/merge for the person approval step."
depends_on: [OPR.0.6.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: router
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/cli.py, src/eta_tsopt/__main__.py, tests/unit/test_cli.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration/test_universal_router.py], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The CLI: route and learned review/merge

## Intent

Add `src/eta_tsopt/cli.py` and `src/eta_tsopt/__main__.py`:
- `python -m eta_tsopt route` runs `UniversalTSRouter` on XYZ files and writes `ts.xyz`,
  `result.json` and (by default) `learned_candidates.json` into a fresh `--out` directory;
- `python -m eta_tsopt learned review|merge` is the person's approval step of TJ's Q3-D.

Exit codes are 0/1/2, and the JSON is strict.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The surface is small and fully specified** (mission §5.9, F17), and every behaviour is a deterministic test on `LEPSCalculator` and the surrogate.
- **The xtb path** constructs `XTBCliCalculator()` (its signature was read: `method="gfn2"`, `n_threads=1`, `binary=None`), but it is exercised only by slice 05's host runs.
- **What holds it below 10:** `--calc xtb` is untested here by design (no xtb in unit tests).

## Mini-requirements

1. **`__main__.py`:** `raise SystemExit(cli.main())`. `cli.main(argv: Sequence[str] | None = None) -> int` uses argparse subcommands `route` and `learned` (with `review` and `merge`). There is no console-script entry in `pyproject.toml`.
2. **`route` arguments:**

   ```
   --guess G.xyz (required)  [--reactant R.xyz --product P.xyz]  [--active SPEC]...
   --calc {xtb,leps} (required)  --charge INT (required)  --mult INT (required)
   [--irc-mode {frequencies,eigenvalues}] (default frequencies)  [--no-irc]  [--no-cores]
   [--no-stage]  [--max-grad-calls N]  --out DIR (required)
   ```

   - **`--active`** takes comma-separated `bond:i-j`, `angle:i-j-k` or `dihedral:i-j-k-l` (0-based), and may repeat. Each becomes `InternalPrimitive(weight=1.0)`.
   - **XYZ files:** standard XYZ (count, comment, then `symbol x y z` lines, Å).
   - **The calculators:** `xtb` → `XTBCliCalculator()`, `theory="GFN2-xTB"`; `leps` → `LEPSCalculator()`, `theory="LEPS"`.
   - **`--no-cores`** → `cores=CoreTable.empty()`.
   - **Staging:** unless `--no-stage`, `learned_staging_path = DIR/"learned_candidates.json"` (TJ's Q3-D as the draft designs it). The CLI writes nothing outside DIR.
3. **Exit 2** (a message on stderr, **no calculator call**) on:
   - an argparse error;
   - a missing or unparseable XYZ;
   - only one of `--reactant` and `--product`;
   - `--product` together with `--active`;
   - guess, R and P with different element sequences or atom counts;
   - `--calc leps` with an atom count other than 3;
   - a malformed `--active`;
   - `--out` existing and not an empty directory;
   - a `ValueError` from the router's constructor or its up-front validation.
4. **Output:**
   - **`DIR/ts.xyz`:** the result's `ts_molecule`, comment line `tier=<t> converged=<True|False> irc=<True|False> energy_ha=<value|nan>`, coordinates `%.10f`.
   - **`DIR/result.json`:** `result.model_dump(mode="python")` through a converter that maps numpy scalars and arrays to plain Python, tuples to lists, and non-finite floats to `None`; then `json.dumps(sort_keys=True, indent=1, allow_nan=False) + "\n"`.
   - **stdout,** exactly one line: `ROUTE tier=<t> converged=<b> irc=<b> grad=<n> hess=<n> learned=<diagnostics["learned"]>`.
   - **Exit codes:** 0 iff `converged` and (`irc_verified` or `--no-irc`); 1 otherwise.
5. **`learned review CANDIDATES [--learned LEARNED.json]`** prints `review(...)`'s lines. Exit 0; exit 2 on a `ValueError` (a missing or unreadable file). It writes nothing.
6. **`learned merge CANDIDATES --into LEARNED.json --accept ID[,ID...]|all`** calls `merge_candidates`:
   - on `merged`: prints `MERGED n=<a> keys=<k> remaining=<r>`, exit 0;
   - on `refused`: prints one `REFUSED <id> <reason>` per refusal, exit 1;
   - on a lock or IO outcome: prints `SKIPPED <status>`, exit 1;
   - on a `ValueError` or a missing `--into`: exit 2.
7. **Tests** (`tests/unit/test_cli.py`; `no_network`, `guard_home`; LEPS and the surrogate only):
   - **(a)** `main(["route", ...])` on LEPS H₃ near its saddle with `--no-irc --out tmp/o`:
     - exit 0;
     - `ts.xyz` parses back to 3 atoms;
     - `result.json` loads with `json.loads` and round-trips through `TSResult.model_validate` after `None`→NaN for `energy_ha`;
     - the `ROUTE` line matches `^ROUTE tier=3 converged=True irc=False grad=\d+ hess=\d+ learned=(off|skipped:no_reactant_product)$` (no product given, so staging is `skipped:no_reactant_product`).
   - **(b)** A failing route (`--max-grad-calls 1`) exits 1. A NaN energy writes `null`: `"NaN"` is absent from the file text.
   - **(c)** Each item-3 case exits 2 with no calculator call (spy on `LEPSCalculator.evaluate`) and creates no `--out`.
   - **(d)** The surrogate with R+P through `main` (the surrogate is injected by monkeypatching the `leps` factory to the slice 01 surrogate; documented in the test). It writes `DIR/learned_candidates.json`, and `--no-stage` writes none.
   - **(e)** `learned review` prints one line per candidate and changes nothing. `learned merge --accept all` prints `MERGED …`, exit 0. A refused id prints `REFUSED <id> unknown_id`, exit 1, nothing written.
   - **(f)** One subprocess smoke test: `sys.executable -m eta_tsopt route --help` exits 0.

## 3. Implementation Plan (Task List)

- [ ] Write the argparse tree and the XYZ reader/writer.
- [ ] Write the `route` validation (exit 2) and the router call.
- [ ] Write the JSON converter, the outputs, and the exit codes.
- [ ] Write `learned review` and `learned merge`.
- [ ] Write the tests; run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** write outside `--out` from `route`, or default any path to `$HOME`.
- **DO NOT** overwrite a non-empty `--out`.
- **DO NOT** add a console-script entry or a dependency.
- **DO NOT** add a calculator beyond `xtb` and `leps`.
- **DO NOT** run xtb in a unit test.
- **DO NOT** run `learned merge` in any test against a real home path, or from a seat on TJ's behalf.
- **DO NOT** edit audited files, or slice 01–03 modules beyond a bug fix the audit is told about.

## Proof contract

- [ ] `tests/unit/test_cli.py` passes, including (a) the `ROUTE` line, (b) `null` for NaN, (c) every exit-2 case with zero calls, and (e) review and merge.
- [ ] `python -m eta_tsopt route --help` exits 0.
- [ ] The oracle exits 0: `uv run pytest tests/unit tests/integration/test_universal_router.py`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §5.7, §5.9; findings F17, F20; TJ's Q3-D (§2.1).
- Code: `calculators/xtb_cli.py` (`XTBCliCalculator`), `calculators/analytical.py` (`LEPSCalculator`), `types.py` (`TSResult`), slice 02/03's router and `overlay.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.3 (03-learned-overlay): `learned_staging_path`, `review` and `merge_candidates`. Through it, slice 02's router.
