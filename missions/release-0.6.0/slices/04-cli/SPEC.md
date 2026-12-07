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
hacf_status: executed
node_id: router
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/cli.py, src/eta_tsopt/__main__.py, tests/unit/test_cli.py, src/eta_tsopt/router/universal.py, src/eta_tsopt/library/overlay.py, tests/unit/test_learned_paths.py]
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
   - **`--learned` is optional, and the first review (before any merge) omits it,** because `review` raises on a missing learned file. The `--help` text says so.
   - **A missing or unreadable file** prints one stderr line, `learned review: <message>`, where the message is the `ValueError`'s text, and exits 2. A missing `--learned` file adds ` (omit --learned before the first merge)`. **No traceback** is printed for any `ValueError` from `review` or `merge_candidates` (replan R4).
6. **`learned merge CANDIDATES --into LEARNED.json --accept ID[,ID...]|all`** calls `merge_candidates`:
   - on `merged`: prints `MERGED n=<a> keys=<k> remaining=<r>`, exit 0;
   - on `refused`: prints one `REFUSED <id> <reason>` per refusal, exit 1;
   - on a lock or IO outcome: prints `SKIPPED <status>`, exit 1;
   - on a `ValueError` or a missing `--into`: exit 2.
7. **The `theory` path check (replan R4, slice 03 audit point 8; the lead's option A).** It enforces slice 03's Negative Space and mission §6 (no absolute or home path in any file of the learned loop). Its code edits are limited to these two checks:
   - **(a) In the router** (`router/universal.py`, constructor): if `learned_staging_path` is set and `theory` is a string for which `overlay`'s existing R5-P predicate (`_has_path`: `^(/|~|[A-Za-z]:)`, or a string containing `/home/`, `/Users/`, `/root/`, `~/` or `$HOME`); no new regex is true, raise `ValueError("theory must not be a path when learned staging is on")`. This happens before any call. With staging off, `theory` is not checked (it is written nowhere).
   - **(b) In `stage_candidates`** (`library/overlay.py`), as defence in depth: if `_has_path` is true for any candidate, the call writes nothing and returns the bare status `refused_path`, which the router records as `skipped:refused_path`. It never raises. The constructor check covers the one caller-supplied string, `theory`; this one covers every other provenance field (for example a calculator type name) without trusting the router.
   - **(c) At the CLI:** the CLI has no `--theory` argument; `theory` comes from `--calc` (`"GFN2-xTB"` or `"LEPS"`). A path-bearing theory reaching the constructor is item 3's last case (exit 2, no call).
8. **Duplicate keys in a learned file (replan R4, slice 03 audit point 3).** A learned file holding two entries with the same `key` is `unreadable`:
   - `merge_candidates` returns `status="unreadable"`, writes nothing, and leaves both files byte-identical;
   - `review(..., learned_path)` raises `ValueError` (`unreadable: …`).

   Without the check, merge would collapse the duplicates by key and could drop a hand-approved entry, breaking F12. The edit is limited to that check, in `overlay.py`'s learned-file read.
9. **The `.lock` sidecar is documented behaviour.** The F11 writer leaves `<path>.lock` (empty) beside each file it locks, also after a skip such as `skipped:locked`. It is reused by the next call and never removed, because removing a lock file that another process may hold races. The `learned` help text and `overlay.py`'s module docstring say so. No code change.
10. **Tests** (`tests/unit/test_cli.py`; `no_network`, `guard_home`; LEPS and the surrogate only):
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
   - **(g)** `learned review` with `--learned` naming a missing file exits 2, prints the one stderr line with the omit hint, and prints no `Traceback`. Without `--learned`, the same candidates review exits 0.
   - **(h)** At the CLI, with the `leps` factory's theory monkeypatched to `"/" + "home/someone/basis"`, `route` with R+P exits 2, makes no calculator call and creates no `--out`.
   - **New module `tests/unit/test_learned_paths.py`** (`no_network`, `guard_home`; the audited `test_overlay.py` is not edited):
     - **(i)** `UniversalTSRouter(theory="/" + "home/someone/basis", learned_staging_path=tmp_path/"c.json")` raises `ValueError`, as do `"~/basis"` and `"$HOME/basis"`. The same theories with `learned_staging_path=None` construct.
     - **(j)** A clean theory (`"GFN2-xTB"`, and `"B3LYP/def2-SVP"`, which holds a `/` but is not a path) stages on the surrogate (`learned == "staged:8"`), and the file holds the theory string.
     - **(k)** `stage_candidates` with one candidate whose provenance `calculator` is `"/" + "home/x"` returns `refused_path`, creates no file, and does not raise.
     - **(l)** A learned file with two entries of one key, one `approved: true`: merging a candidate of that key, and in a second case a candidate of another key, each returns `unreadable` with both files byte-identical. `review` with that `learned_path` raises `ValueError`.

## 3. Implementation Plan (Task List)

- [x] Write the argparse tree and the XYZ reader/writer.
- [x] Write the `route` validation (exit 2) and the router call.
- [x] Write the JSON converter, the outputs, and the exit codes.
- [x] Write `learned review` and `learned merge`.
- [x] Write the tests; run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** write outside `--out` from `route`, or default any path to `$HOME`.
- **DO NOT** overwrite a non-empty `--out`.
- **DO NOT** add a console-script entry or a dependency.
- **DO NOT** add a calculator beyond `xtb` and `leps`.
- **DO NOT** run xtb in a unit test.
- **DO NOT** run `learned merge` in any test against a real home path, or from a seat on TJ's behalf.
- **DO NOT** edit audited files, or slice 01–03 modules, beyond items 7(a), 7(b) and 8 (replan R4) or a bug fix the audit is told about. Each of those edits is the named check and nothing else, and slice 02/03 tests are not edited.
- **DO NOT** add a `--theory` argument, or a regex other than `overlay`'s R5-P predicate.

## Proof contract

- [ ] `tests/unit/test_cli.py` passes, including (a) the `ROUTE` line, (b) `null` for NaN, (c) every exit-2 case with zero calls, (e) review and merge, (g) no traceback, and (h) the theory refusal.
- [ ] `tests/unit/test_learned_paths.py` (i)–(l) passes, and the audited slice 02/03 tests still pass unchanged.
- [ ] `git diff b042fe8 -- src/eta_tsopt/router/universal.py src/eta_tsopt/library/overlay.py` holds only items 7(a), 7(b), 8 and 9's docstring.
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

- OPR.0.6.0.3 (03-learned-overlay): `learned_staging_path`, `review` and `merge_candidates`. Through it, slice 02's router. Items 7–9 amend both (replan R4).
