---
id: OPR.0.6.0.6
slice: 06-core-record-hardening
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Replan R1 of slice 01's audit: refuse a local, home or parent-relative path and a malformed shape in a computed record's inputs and env, fullmatch the template id, and report relax_converged truthfully when the gate's coordinate build fails after a converged relaxation, each proven by a new unit test; and (replan R5, slice 04's audit) three CLI exit rules: learned merge on a missing CANDIDATES file exits 2, a missing xtb binary exits 2, and route exits 1 on a False reaction match with match= on the ROUTE line."
depends_on: [OPR.0.6.0.1, OPR.0.6.0.4]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/cores.py, src/eta_tsopt/library/projection.py, tests/unit/test_core_hardening.py, src/eta_tsopt/cli.py, tests/unit/test_cli_exits.py, tests/unit/test_core_schema.py, tests/unit/test_cli.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0051]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Core-record hardening (replan R1: slice 01 audit, dev 5 and dev 4) and CLI exit rules (replan R5)

## Intent

Close two items the slice 01 audit found (row qitem-20261207124732-89f4739b; the lead's ruling on row qitem-20261207124800-e3947f72):
- **Dev 5:** the `computed` parser checks `command` and `artifact_dir` for local paths, but not `inputs[*].path` or the shape of `inputs` that §5.3 defines.
- **Dev 4:** a `CoordinateError` from the gate's `coords.build` after a converged relaxation reports `relax_converged=False`.
- **The nit:** the `template_id` regex is applied with `re.match` and `$`, so a trailing newline passes.

**Why audited slice 01 code is edited here** (mission §2.4 R1). The parser in `cores.py` is the one choke point that every load goes through: `CoreTable.load`, `load_shipped` and slice 05's `check_cores`. A check only in `check_cores` would leave `CoreTable.load` accepting a home path in `inputs`. The `projection.py` fix is one value on one branch. Both edits get their own slice so that slices 02–04 stay unchanged and the audited diff is small and named.

**Replan R5 adds three CLI exit rules** (items 7–10) from slice 04's audit (row qitem-20261207161849-09f25bc5; the lead's rulings on row qitem-20261207161916-441904cb5c4684af). Slice 04 is audited and its requirements are not reopened. They land here because this is the next unbuilt slice and slice 05's host runs read `route`'s exit code, so the rules must hold before 05 is built. The `cli.py` edit is limited to these three rules.

## 1. The Confidence Mandate

**Score: 9/10.**
- Both defects and their fixes are stated by the auditor and ruled by the lead. The code is read at `92ed3fa`: `cores.py` lines 38–40 and 76–124, `projection.py` lines 377–399.
- **What holds it below 10:** the dev 4 branch is reachable only by fault injection (`opt/minimize.py:301-313`), so its test is a monkeypatch, not a physical case.
- **R5:** `cli.py` is read at `7afbce0` (`_search`, `_route`, `_merge`), along with `errors.py` (`CalculatorUnavailableError` ⊂ `CalculatorError` ⊂ `TSOptError`), `XTBCliCalculator.__init__` (it raises on a missing binary) and `router/universal.py` (`irc_reaction_match` ∈ {True, False, `"unchecked"`}). Like dev 4, the match cases are monkeypatched (a mismatch on LEPS H₃ is not a physical case), and no xtb runs in a unit test.

## Mini-requirements

1. **`inputs` in a `computed` record** (`parse_core_record`, in `cores.py`). It is refused with `ValueError` unless all of the following hold:
   - it is a JSON object whose keys are exactly `{"guess", "reactant", "product"}` (§5.3: "for the guess, reactant and product");
   - each value is an object with exactly the keys `path` and `sha256`;
   - `path` is a non-empty string; it is not a local path (`_is_local_path`: a leading `/` or `~`, a drive letter, or any home part); and it has no `..` segment (split on `/` and `\`);
   - `sha256` is 64 lowercase hex characters.

   The error names the role and the rule, for example `computed record: inputs['reactant'].path is absolute or a home path`.
2. **`env` in a `computed` record:** it must be an object of string → string, and no value may be a local path. A recorded `ETA_TSOPT_XTB` is caught by this.
3. **`_HOME_PARTS`** gains `"${HOME}"`. A leading `/`, a leading `~` and `$HOME` are already refused by `_is_local_path`; this adds the braced form. The docstring of `parse_core_record` lists every rule in items 1–2.
4. **The template id:** `_TEMPLATE_ID_RE.fullmatch(self.template_id)`, so `"abc_v1\n"` is refused. The pattern itself is unchanged.
5. **Dev 4** (`project_conserved_core`, `projection.py`):
   - a flag records that the frozen-core relaxation converged;
   - the `except CoordinateError` branch returns `result("coordinate_error", geometry, relax_converged=<that flag>)`;
   - a `CoordinateError` raised before or during the relaxation still reports `relax_converged=False`;
   - nothing else in the function changes, and `diagnostics["error"]` is still set.
6. **Tests:** a new `tests/unit/test_core_hardening.py`, with `no_network` and `guard_home`. The audited `test_core_projection.py` is not edited. The audited `test_core_schema.py` gets **exactly one edit** (replan R6), because its valid `COMPUTED` fixture has `"inputs": {}`, which item 1 refuses:
   - line 33, `"inputs": {},`, becomes `"inputs": {"guess": {"path": "research/cores/t_v1/guess.xyz", "sha256": "0" * 64}, "reactant": {"path": "research/cores/t_v1/reactant.xyz", "sha256": "0" * 64}, "product": {"path": "research/cores/t_v1/product.xyz", "sha256": "0" * 64}}`, on as many lines as `ruff format` makes of it;
   - no other line of that file changes.
   - **(a)** A valid `computed` record (built from the slice 01 test helper or written inline) loads. Then each of the following is refused, one at a time:
     - `inputs.reactant.path` set to `/abs/r.xyz`, `~/r.xyz`, `$HOME/r.xyz`, `${HOME}/r.xyz`, `C:/r.xyz` and `../r.xyz`;
     - an empty path;
     - a missing role, and an extra role;
     - an extra key in a role entry;
     - `sha256` set to 63 characters, to uppercase hex, or to a non-string;
     - `inputs` given as a list;
     - an `env` value set to `$HOME/xtb`.

     Each is refused through `parse_core_record`, and the same table is refused through `CoreTable.load(..., allow_synthetic=True)`.
   - **(b)** A `template_id` of `"abc_v1\n"` is refused.
   - **(c)** Dev 4, on the core surrogate:
     - monkeypatch so the **gate's** `coords.build`, the first build after `minimize` returns, raises `CoordinateError`. Assert `status == "coordinate_error"`, `relax_converged is True`, and that `diagnostics["error"]` is set;
     - a second case raises in the snap or the first build, and asserts `relax_converged is False`.
7. **`learned merge` on a missing CANDIDATES file** (R5, audit silence 1). Before calling `merge_candidates`, `_merge` checks that CANDIDATES is an existing regular file (`Path.is_file()`). If it is not, it prints one stderr line, `learned merge: no such file: <path>`, and exits 2. It writes nothing, and no `.lock` file or `--into` file is created. This matches `learned review` on the same path. An existing CANDIDATES file is handled exactly as before.
8. **`--calc xtb` with no xtb binary** (R5, audit silence 2). A `CalculatorUnavailableError` raised by the calculator's constructor (`backend.factory()` in `_search`) is a bad invocation:
   - one stderr line, `route: <message>`, with the error's own message (it names how to provision xtb);
   - exit 2, no traceback, no stdout, no calculator call, and no `--out` directory (the factory runs before `--out` is made, and that order is kept);
   - only the constructor call is covered. A `CalculatorError` raised during the search is still the router's (F3: caught in the stage and escalated).
9. **A reaction mismatch is not a successful route** (R5, audit silence 4; mission F17 as amended, ADR-0051). Let `match = result.diagnostics["irc"]["irc_reaction_match"]`:
   - **The exit rule** is one line: `return 0 if result.converged and (result.irc_verified or args.no_irc) and match is not False else 1`. Reverting to F17 as first written means deleting `and match is not False` and nothing else.
   - **`"unchecked"`** (no R+P given, or the IRC did not run or verify) keeps the earlier rule.
   - **The ROUTE line** gains ` match=<True|False>` at its end when `match` is a bool, and has no `match=` field when it is `"unchecked"`: `ROUTE tier=<t> converged=<b> irc=<b> grad=<n> hess=<n> learned=<…>[ match=<True|False>]`. The field is omitted for `"unchecked"` because slice 04's audited test (a) `fullmatch`es the line of an unchecked run (`--no-irc`, no product) against a regex ending at `learned=…$`. That test is not edited and must still pass. Slice 04's test (d) runs with R and P and a True match, so its two `endswith` expectations gain ` match=True` (item 10, replan R6).
   - `ts.xyz`'s comment line and `result.json` are unchanged.
10. **Tests** for items 7–9: a new `tests/unit/test_cli_exits.py` (`no_network`, `guard_home`; LEPS and monkeypatches only). The audited `tests/unit/test_cli.py` gets **exactly two edits** (replan R6), in test (d), whose surrogate runs have R and P and a True match:
    - line 240 becomes `assert capsys.readouterr().out.rstrip().endswith("learned=staged:8 match=True")`;
    - line 251 becomes `assert capsys.readouterr().out.rstrip().endswith("learned=off match=True")`;
    - no other line of that file changes, test (a)'s `ROUTE_LINE` included.
    - **(d)** `learned merge` with CANDIDATES naming a missing file, and in a second case a directory, exits 2. stderr is exactly one line, `learned merge: no such file: <path>`, with no `Traceback`. stdout is empty. The tmp tree is unchanged: no `--into` file and no `.lock` file.
    - **(e)** With `cli.CALCULATORS["xtb"]` monkeypatched (`setitem`) to a backend whose factory raises `CalculatorUnavailableError`, `route --calc xtb` on H₃ exits 2. stderr is one line starting `route: `, with no `Traceback`. stdout is empty and `--out` does not exist.
    - **(f)** `UniversalTSRouter.route` is monkeypatched to return a real LEPS H₃ result (from an unpatched route of the same input), with `model_copy` setting `converged=True`, `irc_verified=True` and the `irc` diagnostics' `irc_reaction_match` to each of the following, `route` run without `--no-irc`:
      - `False`: exit 1, and the line fullmatches `^ROUTE tier=\d converged=True irc=True grad=\d+ hess=\d+ learned=\S+ match=False$`;
      - `True`: exit 0, with `match=True` at the end;
      - `"unchecked"`: exit 0, and the line has no `match=` field.
    - **(g)** `tests/unit/test_cli.py` passes with only the two item-10 edits, including test (a)'s unedited `ROUTE_LINE` regex.

## 3. Implementation Plan (Task List)

- [ ] Add the `inputs` and `env` checks and `"${HOME}"` to `cores.py`, and update the docstring.
- [ ] Change the template id check to use `fullmatch`.
- [ ] Add the relaxation flag to `projection.py`.
- [ ] Write `tests/unit/test_core_hardening.py`.
- [ ] R5: the CANDIDATES check in `_merge`, the `CalculatorUnavailableError` → exit 2 at the factory call, the one-line exit rule and the ROUTE line's `match=` field in `cli.py`.
- [ ] R5: write `tests/unit/test_cli_exits.py`.
- [ ] R6: the one `COMPUTED` fixture edit in `test_core_schema.py` (item 6) and the two test (d) edits in `test_cli.py` (item 10).
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** change any other rule, constant, tolerance or behaviour in `cores.py` or `projection.py`, and **DO NOT** change the gate or the snap. This slice is the three named fixes.
- **DO NOT** edit the audited tests `test_core_projection.py` or `core_surrogate.py`, or `conftest.py`, or `test_core_schema.py` beyond item 6's one fixture edit.
- **DO NOT** touch the router, overlay or `conserved_cores.json`. The CLI (`cli.py`) is touched only for items 7–9 (R5), and `__main__.py` not at all.
- **DO NOT** edit `tests/unit/test_cli.py` beyond item 10's two lines, change the ROUTE line's existing fields or their order, or add a `match=` field to an unchecked run.
- **DO NOT** catch `CalculatorUnavailableError` beyond the factory call, catch `OSError` on writing `ts.xyz` or `result.json`, or change the `ValueError` → exit 2 rule (R5 FYIs, mission §2.4).
- **DO NOT** write an absolute home path in any file. The test strings use the literal patterns above.
- **DO NOT** read Sella's or ASE's source, nMAP code, or anything in the legacy Eta scripts folder under `~/Documents/GitHub`. Licence rule 9 applies.

## Proof contract

- [ ] `tests/unit/test_core_hardening.py` PASSED, every case named in item 6, recorded as qa proof.
- [ ] The slice 01 tests are still PASSED: `tests/unit/test_core_projection.py` unchanged, and `tests/unit/test_core_schema.py` with only item 6's fixture edit. `git diff f2cfc59 -- tests/unit/test_core_schema.py` holds only the `inputs` line(s) of `COMPUTED`.
- [ ] `git diff 92ed3fa -- src/eta_tsopt/library/` touches only `cores.py` and `projection.py`, and only the lines of items 1–5.
- [ ] R5: `tests/unit/test_cli_exits.py` (d)–(f) PASSED, and `tests/unit/test_cli.py` PASSED (g). `git diff f2cfc59 -- tests/unit/test_cli.py` holds only item 10's two lines (240 and 251).
- [ ] R5: `git diff 7afbce0 -- src/eta_tsopt/cli.py` holds only items 7, 8 and 9.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §2.4 R1, §5.3 (the records), §5.4, §6.
- The slice 01 audit: `missions/release-0.6.0/slices/01-core-projection/proof/01-qa.md` and row qitem-20261207124732-89f4739b (dev 4, dev 5).
- Code at `92ed3fa`: `src/eta_tsopt/library/cores.py`, `src/eta_tsopt/library/projection.py`, `src/eta_tsopt/opt/minimize.py:301-313`.
- R5: mission §2.3 F17, §2.4 R5, §5.9; ADR-0051; slice 04's audit (`missions/release-0.6.0/slices/04-cli/proof/04-qa.md`, row qitem-20261207161849-09f25bc5); code at `7afbce0`: `src/eta_tsopt/cli.py`, `src/eta_tsopt/errors.py`, `tests/unit/test_cli.py` (test (a)'s `ROUTE_LINE`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.1 (01-core-projection, audited): the code this slice amends. Slice 05 depends on this slice.
- OPR.0.6.0.4 (04-cli, audited): `cli.py`, which items 7–9 amend (R5).
