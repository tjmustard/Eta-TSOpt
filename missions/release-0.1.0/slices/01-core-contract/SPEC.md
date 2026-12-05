---
id: OPR.0.1.0.1
slice: 01-core-contract
mission: release-0.1.0
status: done
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Stand up the eta_tsopt package and its eta-compatible core contract (Molecule, InternalPrimitive, EvalResult, TSResult, units, elements, errors) with a committed eta-contract fixture pinned to Eta-RxnCat 3b6d17b."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: core_contract
parent: eta_tsopt
hacf_touches: [pyproject.toml, uv.lock, ".python-version", README.md, src/eta_tsopt/__init__.py, src/eta_tsopt/py.typed, src/eta_tsopt/types.py, src/eta_tsopt/units.py, src/eta_tsopt/elements.py, src/eta_tsopt/errors.py, tests/unit/conftest.py, tests/unit/test_package.py, tests/unit/test_units.py, tests/unit/test_elements.py, tests/unit/test_errors.py, tests/unit/test_molecule.py, tests/unit/test_internal_primitive.py, tests/unit/test_eval_result.py, tests/unit/test_ts_result.py, tests/unit/test_eta_contract.py, "tests/data/eta_contract/*"]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Core contract (package scaffold, units, elements, errors, types, eta fixture)

## Intent

Stand up the `eta_tsopt` package and its eta-compatible core contract: the `Molecule`, `InternalPrimitive`, `EvalResult` and `TSResult` types, units, elements and errors, plus the committed eta-contract fixture that pins them to Eta-RxnCat `3b6d17b`.

**Ledger node:** `core_contract` (Module, parent `eta_tsopt`). This slice also creates `src/eta_tsopt/__init__.py`, which belongs to the parent node `eta_tsopt`.

## 1. The Confidence Mandate

**Score: 9/10.** Every field, validator and unit is pinned to a named eta file at a fixed sha, and the person decided the contract (TJ Q1 "eta's real contract (Rec)", row `qitem-20261205013912-bdd39fa7`). The one point not fully determined: pydantic reports a model-level validator error with `loc == ()`. So for the invalid cases that come from eta's `_check_state` (parity, duplicate active index), the fixture pins the message fragment. That rule is written below, so nothing is left to the builder's taste.

Questions to reach 10: none open.

## Mini-requirements

1. US-001 (package): `pyproject.toml` builds a hatchling wheel of `src/eta_tsopt` that includes `py.typed`. `requires-python = ">=3.12,<3.14"`. Runtime deps are exactly `numpy>=1.26`, `scipy>=1.12`, `pydantic>=2.6`, `pyyaml>=6.0`, `rdkit>=2024.3` and `networkx>=3.2`. The dev group (`[dependency-groups] dev`) is `pytest`, `ruff`, `mypy` and `types-PyYAML`. There are **no** `[project.optional-dependencies]`. `uv.lock` is committed. `eta_tsopt.__version__ == "0.1.0" == importlib.metadata.version("eta-tsopt")`.
2. US-002 (units): `eta_tsopt.units` is a verbatim copy of eta `src/eta_rxncat/engines/units.py` (CODATA 2018: `BOHR_ANGSTROM = 0.529177210903`, `HARTREE_EV = 27.211386245988`, `HARTREE_KCAL_MOL = 627.5094740631`, and its six scalar conversion functions), plus four TS numpy helpers. `forces_bohr_to_gradient_ang(f) = -f / BOHR_ANGSTROM` (Eh/Bohr forces → Eh/Å gradient) and its inverse `gradient_ang_to_forces_bohr(g) = -g * BOHR_ANGSTROM`. `hessian_bohr2_to_ang2(h) = h / BOHR_ANGSTROM**2` and its inverse `hessian_ang2_to_bohr2(h) = h * BOHR_ANGSTROM**2`. Each helper returns a new array and never mutates its input.
3. US-003 (elements): `eta_tsopt.elements` is a verbatim copy of eta `src/eta_rxncat/core/elements.py` (`ELEMENT_SYMBOLS`, `ATOMIC_NUMBERS`, Z 1–118).
4. US-004 (errors): `eta_tsopt.errors` defines `TSOptError(Exception)`. Under it, `CalculatorError(TSOptError)` with subclasses `CalculatorUnavailableError` and `CalculatorRunError`, and `CoordinateError(TSOptError)` with subclass `CoordinateRankError`. `CoordinateRankError(expected: int, actual: int)` stores both as attributes and names both in its message.
5. US-005 (`Molecule`): a port of eta `MolecularState` (`src/eta_rxncat/core/models.py`, the `CoreModel` base, the `MolecularState` class and its helpers `_duplicates`). Its fields are exactly `symbols`, `coordinates`, `charge`, `spin_multiplicity`, `active_atom_indices` and `metadata`, with eta's types (`list[str]` min length 1, `list[list[FiniteFloat]]`, `StrictInt`, `PositiveInt`, `list[StrictInt]`, `dict[str, str|int|float|bool]`). The config is `extra="forbid"`, `frozen=True`. The validator is eta's `_check_state` + `_check_electrons`, the same checks and messages. `charge` and `spin_multiplicity` have no default. On top of that: `coords_array() -> NDArray[float64]` returns a new `(N, 3)` array, `n_atoms` is a property, and `with_coordinates(x)` takes `(N,3)` or `(3N,)` and returns a new validated `Molecule` with every other field equal. Neither ever mutates the caller's model or array.
6. US-006 (`InternalPrimitive`): a frozen pydantic model with `kind: Literal["bond","angle","dihedral","linear_bend"]`, `atoms: tuple[int, ...]` (length 2, 3, 4 or 3 respectively, distinct and ≥ 0), `weight: float` (finite, > 0) and `axis: int | None` (0 or 1 iff `kind == "linear_bend"`, else `None`). It rejects any violation with `ValidationError`.
7. US-007 (`EvalResult`): a frozen pydantic model (`arbitrary_types_allowed`) with `energy_hartree: float` (finite), `forces_hartree_per_bohr: NDArray (N,3) | None`, `hessian_hartree_per_bohr2: NDArray (3N,3N) | None` (index `3*atom+axis`), `hessian_method: Literal["analytic","finite_difference"] | None`, `hessian_max_asymmetry: float | None` (finite, ≥ 0) and `fd_gradient_runs: int = 0` (≥ 0). Validation:
   - inputs may be lists or arrays; they are copied to float64 and stored read-only (`flags.writeable is False`);
   - a non-finite value anywhere is rejected;
   - forces must be `(N,3)` with N ≥ 1, and the Hessian `(3N,3N)`;
   - when both are present their N must agree;
   - the Hessian must be exactly symmetric (`np.array_equal(H, H.T)`);
   - `hessian_method` and `hessian_max_asymmetry` must both be set when the Hessian is set, and both be None when it is not.
8. US-008 (`TSResult`): a pydantic model with exactly the fields `converged: bool`, `method_used: str`, `tier_used: str`, `ts_molecule: Molecule`, `energy_ha: float`, `imaginary_freq_cm1: float | None`, `irc_verified: bool`, `n_grad_calls: int` (≥ 0), `n_hess_calls: int` (≥ 0), `wall_time_sec: float` (≥ 0) and `diagnostics: dict[str, Any]`. `extra="forbid"`.
9. US-009 (eta fixture, forward): `tests/data/eta_contract/molecular_state_valid.json` holds ≥ 3 eta-shaped dumps: closed-shell water (charge 0, mult 1); a doublet radical (for example OH, charge 0, mult 2); and a molecule with non-empty `active_atom_indices` and scalar `metadata` of all four scalar types. Each validates as `Molecule` and round-trips: `Molecule.model_validate(d).model_dump(mode="json") == d`.
10. US-010 (eta fixture, invalid): `tests/data/eta_contract/molecular_state_invalid.json` holds ≥ 6 cases, each `{"name", "data", "expect_loc", "expect_msg_fragment"}`. The cases are: missing `charge`; missing `spin_multiplicity`; a parity violation (for example water with mult 2); an unknown key; non-scalar `metadata` (a list value); a duplicate active index. Each raises `pydantic.ValidationError`. The **first** error's `loc` equals `expect_loc` (as a list; for example `["charge"]`, or `[]` for a model-level check), and its `msg` contains `expect_msg_fragment`. The fragments come from eta's own messages at `3b6d17b` (for example `"is impossible with"` and `"duplicate active_atom_indices"`).
11. US-011 (drift and reverse): `tests/data/eta_contract/PROVENANCE.md` records the eta path `src/eta_rxncat/core/models.py`, the full sha `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`, eta's `MolecularState` field list (in order) and the refresh procedure. That procedure is: re-read `git -C ~/PROJECTS/eta-rxncat show <sha>:src/eta_rxncat/core/models.py`, hand-edit the JSON, bump the sha. Eta is never imported or run. The drift test parses the field list out of `PROVENANCE.md` and asserts it equals `list(Molecule.model_fields)`. The reverse test dumps a TS `Molecule` and asserts that exact key set, then round-trips it.
12. US-012 (tooling): ruff (line length 100, `select = ["E","F","W","I","D"]`, `pydocstyle.convention = "google"`) and `mypy` (`strict = true`, the pydantic plugin, `files = ["src/eta_tsopt"]`). `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy` all exit 0.
13. US-013 (`ase` guard): `tests/unit/conftest.py` has a session-finish hook that fails the session if `"ase" in sys.modules`.

## 3. Implementation Plan (Task List)

- [x] Fill in the existing `pyproject.toml`. Keep its `name`, `description`, `license = "MIT"`, `license-files` and `authors`. Set `version = "0.1.0"` and `requires-python = ">=3.12,<3.14"`. Replace the placeholder comment and add the runtime deps, `[dependency-groups] dev`, `[tool.hatch.build.targets.wheel] packages = ["src/eta_tsopt"]`, `[tool.ruff]`, `[tool.mypy]` (`plugins = ["pydantic.mypy"]`) and `[tool.pytest.ini_options] testpaths = ["tests"]`. Do **not** add `[tool.eta-tsopt.licence-gate]`: slice 02 owns it.
- [x] Write `.python-version` containing `3.12` (a uv-managed CPython 3.12 is installed on this host), then `uv lock` and `uv sync`.
- [x] Copy `units.py` and `elements.py` with `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`. Add the §5.10 verbatim header line to each module docstring: `from Eta-RxnCat <path> @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT)`. Then add the four numpy helpers to `units.py` below the copied block, marked as TS additions.
- [x] Write `errors.py`.
- [x] Port `MolecularState` → `Molecule` in `types.py` with the port header `from Eta-RxnCat src/eta_rxncat/core/models.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: MolecularState renamed Molecule; numpy accessors added`. Strip eta-internal references (R-numbers, mission ids, `StageKind`/`EngineTag`, the other models).
- [x] Add `InternalPrimitive`, `EvalResult` and `TSResult` to `types.py`.
- [x] Write `src/eta_tsopt/__init__.py`: `__version__ = "0.1.0"`, and re-export `Molecule`, `InternalPrimitive`, `EvalResult`, `TSResult` and the error classes. Write an empty `src/eta_tsopt/py.typed`.
- [x] Hand-write the three fixture files from eta's `models.py` at `3b6d17b` (read with `git show`, never by importing eta).
- [x] Write the tests listed in the Proof contract, and a short `README.md` (what TS is, MIT, sister of Eta-RxnCat, `uv sync`, `uv run pytest`).
- [x] Run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to.
- **DO NOT** write, branch, commit, run tests, `uv sync` or run any writing tool in `~/PROJECTS/eta-rxncat`. Read it only through `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`, never from its working tree.
- **DO NOT** import `eta_rxncat` or `ase` from any TS module or test.
- **DO NOT** default `charge` or `spin_multiplicity`, and **DO NOT** loosen any eta validator. `StrictInt` stays strict (`True`, `"1"` and `1.0` are rejected).
- **DO NOT** add optional extras, or any dependency beyond the six runtime deps and four dev deps above.
- **DO NOT** add `[tool.eta-tsopt.licence-gate]` (slice 02), or any calculator, coordinate or optimizer code (slices 03–07).
- **DO NOT** mutate a caller's `Molecule` or array. `EvalResult` arrays are read-only copies.
- **DO NOT** copy eta code without the §5.10 header, and **DO NOT** copy eta's third-party material under another licence.

## Proof contract

- [ ] `tests/unit/test_package.py`: `__version__` equals the installed metadata version, and the built wheel (`uv build --wheel` into a temp dir) contains `eta_tsopt/py.typed`. The test skips with a reason if `uv` is not on PATH.
- [ ] `tests/unit/test_units.py`: the constants equal eta's exact values. `forces_bohr_to_gradient_ang([[1,0,0]])` equals `[[-1/0.529177210903, 0, 0]]`. Each of the two inverse pairs round-trips to 1e-15 relative. Inputs are unchanged after the call.
- [ ] `tests/unit/test_elements.py`: `len(ELEMENT_SYMBOLS) == 118`, `ATOMIC_NUMBERS["H"] == 1`, `ATOMIC_NUMBERS["Og"] == 118`.
- [ ] `tests/unit/test_errors.py`: the hierarchy (`issubclass` checks), and that the `CoordinateRankError(6, 5)` attributes and message contain 6 and 5.
- [ ] `tests/unit/test_molecule.py`: water validates; `charge=True`, `charge="0"` and `charge=0.0` are rejected; NaN or inf coordinates are rejected; a `(2,3)` coordinates array for 3 symbols is rejected. `coords_array()` is a copy (mutating it leaves the model unchanged). `with_coordinates` accepts `(N,3)` and `(3N,)`, returns a new object, and rejects a wrong shape. Assigning to a field raises (frozen).
- [ ] `tests/unit/test_internal_primitive.py`: one valid case per kind; a wrong atom count, duplicate atoms, `weight=0`, `axis=None` on a `linear_bend` and `axis=0` on a `bond` are each rejected.
- [ ] `tests/unit/test_eval_result.py`: lists and arrays are accepted and stored read-only (writing raises `ValueError`); the caller's array is unchanged and not aliased. Rejected: a non-finite energy, forces or Hessian; forces `(2,2)`; a Hessian `(6,5)`; an N mismatch; a Hessian with H[0,1] ≠ H[1,0] by 1e-12; a Hessian without `hessian_method`; `hessian_method` without a Hessian. `fd_gradient_runs` defaults to 0.
- [ ] `tests/unit/test_ts_result.py`: the field set equals the eleven names above; an unknown key and a negative `n_grad_calls` are rejected.
- [ ] `tests/unit/test_eta_contract.py`: US-009, US-010 and US-011 (forward, invalid, drift and reverse) against `tests/data/eta_contract/`.
- [ ] `tests/unit/conftest.py`: the `ase` session guard (US-013).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §5.1 (core contract), §5.9 (packaging), §5.10 (copy rules), §5.12 (handoff vs eta), §2.1 (TJ Q1).
- eta @ `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`, read with `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`: `src/eta_rxncat/engines/units.py`, `src/eta_rxncat/core/elements.py`, `src/eta_rxncat/core/models.py`, `pyproject.toml` (the ruff and mypy sections, for reference).
- Lore: ADR-0001 (call shape), ADR-0006 (working units), ADR-0010 (requires-python).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- (none)
