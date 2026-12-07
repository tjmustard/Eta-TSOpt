---
id: OPR.0.6.0.6
slice: 06-core-record-hardening
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Replan R1 of slice 01's audit: refuse a local, home or parent-relative path and a malformed shape in a computed record's inputs and env, fullmatch the template id, and report relax_converged truthfully when the gate's coordinate build fails after a converged relaxation, each proven by a new unit test."
depends_on: [OPR.0.6.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/cores.py, src/eta_tsopt/library/projection.py, tests/unit/test_core_hardening.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Core-record hardening (replan R1: slice 01 audit, dev 5 and dev 4)

## Intent

Close two items the slice 01 audit found (row qitem-20261207124732-89f4739b; the lead's ruling on row qitem-20261207124800-e3947f72):
- **Dev 5:** the `computed` parser checks `command` and `artifact_dir` for local paths, but not `inputs[*].path` or the shape of `inputs` that §5.3 defines.
- **Dev 4:** a `CoordinateError` from the gate's `coords.build` after a converged relaxation reports `relax_converged=False`.
- **The nit:** the `template_id` regex is applied with `re.match` and `$`, so a trailing newline passes.

**Why audited slice 01 code is edited here** (mission §2.4 R1). The parser in `cores.py` is the one choke point that every load goes through: `CoreTable.load`, `load_shipped` and slice 05's `check_cores`. A check only in `check_cores` would leave `CoreTable.load` accepting a home path in `inputs`. The `projection.py` fix is one value on one branch. Both edits get their own slice so that slices 02–04 stay unchanged and the audited diff is small and named.

## 1. The Confidence Mandate

**Score: 9/10.**
- Both defects and their fixes are stated by the auditor and ruled by the lead. The code is read at `92ed3fa`: `cores.py` lines 38–40 and 76–124, `projection.py` lines 377–399.
- **What holds it below 10:** the dev 4 branch is reachable only by fault injection (`opt/minimize.py:301-313`), so its test is a monkeypatch, not a physical case.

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
6. **Tests:** a new `tests/unit/test_core_hardening.py`, with `no_network` and `guard_home`. The audited `test_core_schema.py` and `test_core_projection.py` are not edited.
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

## 3. Implementation Plan (Task List)

- [ ] Add the `inputs` and `env` checks and `"${HOME}"` to `cores.py`, and update the docstring.
- [ ] Change the template id check to use `fullmatch`.
- [ ] Add the relaxation flag to `projection.py`.
- [ ] Write `tests/unit/test_core_hardening.py`.
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** change any other rule, constant, tolerance or behaviour in `cores.py` or `projection.py`, and **DO NOT** change the gate or the snap. This slice is the three named fixes.
- **DO NOT** edit the audited tests `test_core_schema.py`, `test_core_projection.py` or `core_surrogate.py`, or `conftest.py`.
- **DO NOT** touch the router, overlay or CLI (slices 02–04), or `conserved_cores.json`.
- **DO NOT** write an absolute home path in any file. The test strings use the literal patterns above.
- **DO NOT** read Sella's or ASE's source, nMAP code, or anything in the legacy Eta scripts folder under `~/Documents/GitHub`. Licence rule 9 applies.

## Proof contract

- [ ] `tests/unit/test_core_hardening.py` PASSED, every case named in item 6, recorded as qa proof.
- [ ] The slice 01 tests are still PASSED, unchanged (`tests/unit/test_core_schema.py`, `tests/unit/test_core_projection.py`).
- [ ] `git diff 92ed3fa -- src/eta_tsopt/library/` touches only `cores.py` and `projection.py`, and only the lines of items 1–5.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §2.4 R1, §5.3 (the records), §5.4, §6.
- The slice 01 audit: `missions/release-0.6.0/slices/01-core-projection/proof/01-qa.md` and row qitem-20261207124732-89f4739b (dev 4, dev 5).
- Code at `92ed3fa`: `src/eta_tsopt/library/cores.py`, `src/eta_tsopt/library/projection.py`, `src/eta_tsopt/opt/minimize.py:301-313`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.1 (01-core-projection, audited): the code this slice amends. It is independent of slices 02–04, and slice 05 depends on it.
