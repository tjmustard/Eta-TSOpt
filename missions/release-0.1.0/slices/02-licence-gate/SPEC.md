---
id: OPR.0.1.0.2
slice: 02-licence-gate
mission: release-0.1.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Port eta's exact licence gate (exact SPDX, classifier and name evaluation, no substring matching, version-pinned exemptions) to tools/licence_gate.py under [tool.eta-tsopt.licence-gate], and run it as TS's release gate on the base and dev profiles."
depends_on: [OPR.0.1.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: licence_gate
parent: eta_tsopt
hacf_touches: [tools/licence_gate.py, pyproject.toml, tests/unit/test_licence_gate.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy], [sh, "-c", "uv sync --frozen && .venv/bin/python -I tools/licence_gate.py --profile dev"], [sh, "-c", "D=$(mktemp -d) && UV_PROJECT_ENVIRONMENT=$D/venv uv sync --frozen --no-dev && $D/venv/bin/python -I tools/licence_gate.py --profile base; rc=$?; rm -rf \"$D\"; exit $rc"]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Exact licence gate (release gate on the `base` and `dev` profiles)

## Intent

Port eta's exact licence gate to TS: exact SPDX, classifier and name evaluation, no substring matching, and exemptions pinned to a version and a profile, configured under `[tool.eta-tsopt.licence-gate]`. Then run it as TS's release gate on the `base` and `dev` environments.

**Ledger node:** `licence_gate` (Module, parent `eta_tsopt`). Its file: `tools/licence_gate.py`. It also writes the `[tool.eta-tsopt.licence-gate]` tables in `pyproject.toml` (a `core_contract` file) and its tests.

## 1. The Confidence Mandate

**Score: 9/10.** The gate is a port of eta's `tools/licence_gate.py` and its tests at a pinned sha (ADR-0013 in eta). The person set the licence ("Let's match the license between ETA and TS", lead's row `qitem-20261205013456-12acd265`).

While compiling this slice, resolve found that the dev tool mypy depends on `pathspec`, whose only licence metadata is the classifier "Mozilla Public License 2.0 (MPL 2.0)". That is off the allow-list. TJ decided how to handle it: **"One pinned dev-only exemption (Rec)"** (answer row `qitem-20261205032148-a6f01a9e` (answering `qitem-20261205020459-8807a65e026d2342`)). This is option A: one exemption for `pathspec`, pinned to its locked version and to the `dev` profile only, in the shape of eta's ADR-0014. `base` stays exemption-free. Every other planned dependency was checked against its cached wheel metadata on 2026-12-05 and is on the allow-list: numpy, scipy (by its "BSD License" classifier), pydantic, pydantic-core, annotated-types, typing-inspection, pyyaml, rdkit (`License: BSD-3-Clause`), pillow (MIT-CMU), networkx, pytest, pluggy, iniconfig, packaging, pygments, ruff, mypy, mypy-extensions, librt, ast-serialize, typing-extensions, types-PyYAML.

The point below 10: `uv lock` may resolve newer versions than the ones checked. A new transitive dependency with an off-list licence fails the gate. That is the gate working, and the builder stops and reports it; it is never silently exempted.

Questions to reach 10: none open.

## Mini-requirements

1. US-001 (port): `tools/licence_gate.py` is a port of eta `tools/licence_gate.py`, with the same evaluation order and semantics:
   1. `License-Expression` parsed as SPDX (`AND` needs every term allowed, `OR` needs one, `WITH` needs an allowed exception; a parse error fails).
   2. Otherwise the `License ::` classifiers, each mapped exactly; several are alternatives.
   3. Otherwise the `License` field, matched exactly (case-insensitive) against `names`, the allowed ids, or a single-line SPDX expression of allowed ids.
   4. Anything else (empty, `UNKNOWN`, multi-line, full text) is unrecognised and fails.

   There is **no substring matching** anywhere. The TS changes:
   - `PROFILES = ("base", "dev")`;
   - `SKIPPED = frozenset({"eta-tsopt", "pip"})`;
   - the config table is `[tool.eta-tsopt.licence-gate]`;
   - `DEFAULT_CONFIG` is the repository's `pyproject.toml`;
   - the `nvidia-rule` table is optional; TS configures none.

   The exit codes are eta's: 0 pass, 1 fail, 2 usage or config error. The CLI is eta's: `--profile`, `--config` (hidden) and `--path` (the test hook).
2. US-002 (config): `pyproject.toml` gains these tables:
   - `[tool.eta-tsopt.licence-gate]`: `allowed` and `allowed-exceptions` exactly as eta's;
   - `[tool.eta-tsopt.licence-gate.classifiers]`, `.names` and `.labels`, copied from eta's tables at `3b6d17b`;
   - exactly one `[[tool.eta-tsopt.licence-gate.exempt]]` entry, which is TJ's decision:
     `package = "pathspec"`, `version = "1.1.1"` (the version locked in `uv.lock` at slice 01's commit `060cb3d`; if `uv.lock` holds a different version when this slice is built, pin that one and say so in the proof), `profiles = ["dev"]`, `licence = "MPL-2.0 (classifier: Mozilla Public License 2.0 (MPL 2.0))"`, `pulled-in-by = "mypy (dev group)"`, `reason = "dev-only, unmodified transitive dependency of mypy; never in the base env or the wheel; never imported by TS"`, `decision = "TJ: One pinned dev-only exemption (Rec) (qitem-20261205032148-a6f01a9e)"`.

   Nothing else in `pyproject.toml` changes, and no dependency is added.
3. US-003 (exemptions): an exemption is pinned to an exact package version and to its profiles, and records `licence`, `pulled-in-by`, `reason` and `decision`. An exemption whose package is not installed at that version in a profile it names is **stale and fails**, as in eta.
4. US-004 (synthetic tests): the tests build `*.dist-info` folders under `tmp_path` and pass them with `--path`, against a test config written to `tmp_path`. They never install a package. Required cases, with exit codes:
   - an MIT `License-Expression` package → 0;
   - an LGPL-3.0-only package → 1;
   - an MPL-2.0 classifier package → 1;
   - a package with no licence metadata (`UNKNOWN`) → 1;
   - an allowed-name package whose `License` field contains the substring "GPL" inside a longer, non-matching string (for example `"Not GPL, see LICENSE"`) → 1 (no substring match);
   - a package named in an exemption but installed at a different version → 1 (stale exemption);
   - the same package at the exempted version in the exempted profile → 0, and in a non-exempted profile → 1;
   - `MIT OR GPL-3.0-only` → 0, `MIT AND GPL-3.0-only` → 1, `Apache-2.0 WITH LLVM-exception` → 0;
   - a malformed SPDX expression → 1;
   - a missing config table → 2;
   - an unknown profile → 2.

   eta's own test module `tests/unit/tools/test_licence_gate.py` is ported for the rest of its cases, with eta-only profiles removed.
5. US-005 (release gate runs):
   - `base`: in a throwaway env, `UV_PROJECT_ENVIRONMENT=<tmp>/venv uv sync --frozen --no-dev`, then `<tmp>/venv/bin/python -I tools/licence_gate.py --profile base`.
   - `dev`: `uv sync --frozen`, then `.venv/bin/python -I tools/licence_gate.py --profile dev`.

   Both exit 0. The builder records both commands, their package counts and their exit codes in the slice's proof.
6. US-006 (typing): `tools/licence_gate.py` passes `mypy --strict`: `[tool.mypy] files` becomes `["src/eta_tsopt", "tools"]`. It also passes ruff.

## 3. Implementation Plan (Task List)

- [x] Read eta's gate and its tests with `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:tools/licence_gate.py` and `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:tests/unit/tools/test_licence_gate.py`, and eta's `[tool.eta-rxncat.licence-gate*]` tables in `pyproject.toml`.
- [x] Port the gate to `tools/licence_gate.py` with the §5.10 port header: `from Eta-RxnCat tools/licence_gate.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: profiles base/dev, eta-tsopt config table, nvidia rule optional`. Strip eta-internal references (R-numbers, mission ids, TJ timestamps).
- [x] Add the config tables to `pyproject.toml` (US-002), and add `"tools"` to `[tool.mypy] files`.
- [x] Port and extend the tests into `tests/unit/test_licence_gate.py` (US-004). The test imports the gate by file path (`importlib.util.spec_from_file_location`) or calls it as a subprocess with `sys.executable`; `tools/` is not a package.
- [x] Run the oracle, then the two US-005 gate runs.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to.
- **DO NOT** write, run tests in, `uv sync` or run any writing tool in `~/PROJECTS/eta-rxncat`. Read eta only through `git show 3b6d17b:<path>`.
- **DO NOT** match licences by substring, and **DO NOT** add a deny-list. The allow-list is the rule.
- **DO NOT** add an exemption beyond the `pathspec` one this slice names, and **DO NOT** exempt a package without an exact version and profile. If the gate fails on any other package, stop and report it to the lead (the licence is TJ's decision).
- **DO NOT** install a package in a test, or add a dependency or optional extra to `pyproject.toml`.
- **DO NOT** run the `base` gate in the project `.venv`. It needs its own `--no-dev` env, so the dev env is not torn down.

## Proof contract

- [ ] `tests/unit/test_licence_gate.py`: every US-004 case, with its exit code, passes, plus the ported eta cases.
- [ ] `uv run mypy` covers `tools/` and exits 0. `uv run ruff check .` and `uv run ruff format --check .` exit 0.
- [ ] US-005 `base`: the throwaway `--no-dev` env, then `<tmp>/venv/bin/python -I tools/licence_gate.py --profile base` exits 0, with the output's package count recorded.
- [ ] US-005 `dev`: `.venv/bin/python -I tools/licence_gate.py --profile dev` exits 0, with the package count and the output line showing `pathspec` 1.1.1 as exempt recorded. `base`'s output lists no `pathspec` and no exemption.
- [ ] The oracle exits 0: `uv run pytest tests/unit`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §5.9 (packaging, gate), §5.10 (copy rules), §2.1 (licence decision), §2.3 F8/F12/F27, §6.
- eta @ `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`, via `git show`: `tools/licence_gate.py`, `tests/unit/tools/test_licence_gate.py`, `pyproject.toml` (`[tool.eta-rxncat.licence-gate*]`), and `lore/ADRs/ADR-0013-…` and `ADR-0014-…` (context only).
- TS lore: ADR-0002 (no `uma` extra, copyleft-free).
- The person's decision on the dev-profile exemption: TJ, "One pinned dev-only exemption (Rec)", answer row `qitem-20261205032148-a6f01a9e` (answering `qitem-20261205020459-8807a65e026d2342`).
- Slice 01 provides `pyproject.toml`, `uv.lock` and the ruff and mypy config.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.1 (01-core-contract)
