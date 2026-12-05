---
id: OPR.0.1.0.4
slice: 04-external-calculators
mission: release-0.1.0
status: done
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Port eta's GFN2-xTB subprocess engine and fairchem UMA bridge to TS's calculator protocol with FD Hessians from forces, fake-binary and fake-fairchem unit tests, and smoke tests that skip cleanly when the binary or model is absent."
depends_on: [OPR.0.1.0.1, OPR.0.1.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: external_calculators
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/calculators/_fd.py, src/eta_tsopt/calculators/xtb_cli.py, src/eta_tsopt/calculators/uma_runtime.py, tests/unit/test_fd.py, tests/unit/test_xtb_cli.py, tests/unit/test_uma_runtime.py, tests/unit/test_no_ase.py, tests/integration/test_xtb_smoke.py, tests/integration/test_uma_smoke.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: External calculators (GFN2-xTB subprocess, UMA runtime)

## Intent

Port eta's GFN2-xTB subprocess engine and fairchem UMA bridge to TS's calculator protocol. Both take the eta call shape and give FD Hessians from forces, and they come with fake-binary / fake-fairchem unit tests and smoke tests that skip cleanly when the binary or model is absent.

**Ledger node:** `external_calculators` (Module, parent `eta_tsopt`). Its files: `src/eta_tsopt/calculators/xtb_cli.py` and `src/eta_tsopt/calculators/uma_runtime.py`. **This slice adds a third file, `src/eta_tsopt/calculators/_fd.py`** (a verbatim copy of eta's `fd.py`, shared by both calculators), which the ledger node does not yet list. The audit reconciles it.

## 1. The Confidence Mandate

**Score: 9/10.** Both modules are ports of named eta files at a pinned sha, and the person settled the packaging (P2 "No extra; copyleft-free (Rec)", row `qitem-20261205015442-c33f4629`). Every behaviour the tests check is listed below, and the fake-fairchem tests pin the port invariants without a GPU or a checkpoint. The point below 10: the real UMA path can only be judged where `fairchem-core` and the checkpoint are present. P2 A means TS never installs them, so the UMA smoke may honestly report `skipped`. That is the agreed outcome (mission AC4), not a gap in this slice.

Questions to reach 10: none open.

## Mini-requirements

1. US-001 (FD helper): `eta_tsopt.calculators._fd.fd_hessian(force_fn, coords_bohr, step_bohr) -> (hessian, max_asym)` is a verbatim copy of eta `src/eta_rxncat/engines/fd.py`: central differences of forces, 6N calls, H[i][j] = −(F_j(x+h eᵢ) − F_j(x−h eᵢ))/(2h), symmetrised, with the max pre-symmetrisation asymmetry. Its `ValueError`s are unchanged.
2. US-002 (xTB construction): `XTBCliCalculator(method="gfn2", solvent=None, n_threads=1, binary=None, timeout_s=3600.0)`.
   - The binary resolves at construction, in this order: the `binary` argument, then `$ETA_TSOPT_XTB`, then `$ETA_RXNCAT_XTB`, then `shutil.which("xtb")`. An empty env var is skipped. A candidate that is not an executable file is skipped, as in eta's `resolve_binary`.
   - When none resolves, `CalculatorUnavailableError` is raised, naming all four sources and eta's provisioning hint (xtb 6.8.0 under `~/.local/share/eta-rxncat/xtb/6.8.0/`).
   - `method` other than `"gfn2"` raises `ValueError`, and so does `timeout_s <= 0` or `n_threads < 1`.
3. US-003 (xTB run): each evaluation writes `input.xyz` into a fresh `tempfile.TemporaryDirectory()` and runs `subprocess.run(argv, cwd=tmp, env=env, capture_output=True, text=True, timeout=timeout_s, check=False)` with `shell=False`.
   - argv is eta's: `[binary, "input.xyz", "--gfn", "2", "--chrg", q, "--uhf", mult−1, "--acc", "1.0", "--etemp", "300.0"]`, plus `["--alpb", solvent, "gsolv"]` when `solvent` is set, then `"--grad"`.
   - env sets `OMP_NUM_THREADS` and `MKL_NUM_THREADS` to `n_threads` and `OMP_STACKSIZE="1G"`.
   - Energy and gradient are parsed with eta's `parse_energy` and `parse_gradient`. Forces are the negated gradient.
   - **Never** `--hess`.
4. US-004 (xTB Hessian): `hessian=True` runs `fd_hessian` on `--grad` forces with step 0.005 Bohr. That is 6N extra runs: `fd_gradient_runs=6N`, `hessian_method="finite_difference"`, and `hessian_max_asymmetry` set. The Hessian is exactly symmetric.
5. US-005 (xTB failures): each of these raises `CalculatorRunError`, with the stdout/stderr tail in the message:
   - a non-zero exit;
   - `subprocess.TimeoutExpired`;
   - an `OSError` launching the binary;
   - a missing `energy` or `gradient` file;
   - an unparsable file;
   - a non-finite value.

   A failure on any displaced point aborts the whole Hessian evaluation, and no partial result is returned. The temp dir is removed in every case.
6. US-006 (UMA construction): `UMARuntimeCalculator(model_name="uma-s-1p2p1", task_name="omol", device="auto", checkpoint=None)`.
   - `task_name != "omol"` raises `ValueError`, and so does `device` not in {auto, cpu, cuda}.
   - torch, omegaconf and fairchem are imported **inside functions only**, with `importlib.import_module`. Importing `eta_tsopt.calculators.uma_runtime` imports none of them.
   - A missing torch, fairchem or checkpoint raises `CalculatorUnavailableError`, whose hint says to install `fairchem-core` yourself (TS declares no extra). `device="cuda"` without CUDA raises the same error.
7. US-007 (UMA port invariants), each with its own unit test against a fake `fairchem`/`torch`/`omegaconf` injected into `sys.modules` (`monkeypatch.setitem`):
   - (a) The input is `fairchem.core.datasets.atomic_data.AtomicData` built directly, with eta's fields: identity cell, no PBC, no edges, zeros for tags and fixed, `dataset="omol"`. `fairchem.core.FAIRChemCalculator` is never touched.
   - (b) `charge = state.charge` and `spin = state.spin_multiplicity` are always set.
   - (c) `load_predict_unit` is called with `inference_settings="high-precision"`.
   - (d) Every Hugging Face download is called with `local_files_only=True`.
   - (e) A unit whose `model.module.backbone.regress_config.direct_forces` is True is refused with `CalculatorRunError` at construction.
   - (f) The conversions are energy eV → Eh (`/ HARTREE_EV`) and forces eV/Å → Eh/Bohr (`× BOHR_ANGSTROM / HARTREE_EV`).
   - (g) The Hessian is `fd_hessian` on forces at step 0.005 Bohr, with `fd_gradient_runs=6N` and `hessian_method="finite_difference"`.
8. US-008 (no `ase`): an AST scan of every `.py` file under `src/eta_tsopt` finds no `import ase`, no `from ase …` and no `importlib.import_module("ase…")` string literal. A source scan of `src/eta_tsopt` finds no `FAIRChemCalculator`.
9. US-009 (smoke, integration, skip-clean):
   - `tests/integration/test_xtb_smoke.py`: water (O 0,0,0.1173; H 0,0.7572,−0.4692; H 0,−0.7572,−0.4692 Å; charge 0, mult 1). The energy is finite, the forces are N×3 and finite, and the FD Hessian is 9×9, exactly symmetric, with `hessian_method="finite_difference"`.
   - `tests/integration/test_uma_smoke.py`: the same water, energy and forces finite.
   - Each smoke calls `pytest.skip("<reason>")` when its calculator raises `CalculatorUnavailableError` at construction. It **never** fails for an absent binary or model.

## 3. Implementation Plan (Task List)

- [x] Copy `fd.py` → `calculators/_fd.py` with `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:src/eta_rxncat/engines/fd.py`, and add the §5.10 verbatim header (`from Eta-RxnCat src/eta_rxncat/engines/fd.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT)`).
- [x] Port `engines/xtb_subprocess.py` → `calculators/xtb_cli.py`, with the port header `ported: Engine/StageConfig removed; TS calculator protocol; ETA_TSOPT_XTB first; --hess path dropped`. Keep `parse_energy`, `parse_gradient`, `resolve_binary` (extended with the TS env var) and the run/env logic. Drop keying, identity, `hessian_file`, `keep_failed`, the `calls` list and the alpb states other than `gsolv`.
- [x] Port `engines/_fairchem_bridge.py` + `engines/uma_direct.py` → `calculators/uma_runtime.py`, with the port header `ported: Engine/StageConfig/keying removed; TS calculator protocol; omol only; no extra`. Keep the offline checkpoint resolution (registry entry, `hf_hub_download(..., local_files_only=True)`, or the `checkpoint` path), `_load_unit`, `_check_unit`, `direct_forces`, `batch_fields`, `_atomic_data` and `_energy_forces`. Drop identity and sha keying.
- [x] Strip eta-internal references (R-numbers, TJ timestamps, mission ids, `StageConfig` keys) from both ports.
- [x] Do not change `calculators/__init__.py` to import these modules eagerly. Users import `eta_tsopt.calculators.xtb_cli` / `uma_runtime` directly.
- [x] Write the unit tests with a fake xtb binary: a small executable Python script written into `tmp_path`, which writes canned `energy` / `gradient` files, exits non-zero on request, or sleeps past a short timeout. Write the fake-fairchem tests and the AST scan, then the two smoke tests.
- [x] Run the oracle. Then, once, run the xTB smoke with `ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb` and record the command, path and outcome in the slice's proof. The UMA smoke records `verified` or `skipped: <reason>`.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, or ask any seat or tool to.
- **DO NOT** write, run tests in, `uv sync` or run any writing tool in `~/PROJECTS/eta-rxncat`. Read eta only through `git -C ~/PROJECTS/eta-rxncat show 3b6d17b:<path>`. Running eta's provisioned xtb **binary** by path is allowed; it writes only into TS's temp dirs.
- **DO NOT** use xtb's `--hess`, `shell=True`, or a working directory other than a fresh temp dir.
- **DO NOT** import `ase` from any TS module or test, and **DO NOT** use `fairchem.core.FAIRChemCalculator`. The UMA smoke does not assert `ase`'s absence (fairchem may load it in-process), and it lives under `tests/integration/`, outside the unit `ase` guard.
- **DO NOT** add `fairchem-core`, `torch` or any `uma`/optional extra to `pyproject.toml` (TJ P2 A), and **DO NOT** download at runtime.
- **DO NOT** copy eta's third-party material (for example `uma_LICENSE.txt`) or any file eta carries under another licence.
- **DO NOT** add call counters to either calculator. **DO NOT** return a partial FD Hessian.
- **DO NOT** mutate a caller's `Molecule` or array.

## Proof contract

- [ ] `tests/unit/test_fd.py`: on an analytic quadratic force field, the FD Hessian equals the exact matrix to 1e-8 and is symmetric. A non-positive step and a wrongly shaped force raise `ValueError`.
- [ ] `tests/unit/test_xtb_cli.py`, with a fake binary:
  - the resolution order: argument > `ETA_TSOPT_XTB` > `ETA_RXNCAT_XTB` > PATH, one test per rung, plus the "none resolves" `CalculatorUnavailableError` message naming all four;
  - the exact argv, with and without a solvent, and the env thread variables;
  - parsing a canned Turbomole `gradient` with `D` exponents;
  - `--hess` never appears in any argv;
  - `fd_gradient_runs == 6N` and `1 + 6N` fake-binary invocations for one `hessian=True` call;
  - each US-005 failure raises `CalculatorRunError`, including a failure on the k-th displaced run with no partial result;
  - temp dirs are gone afterwards.
- [ ] `tests/unit/test_uma_runtime.py`, with fake modules: US-006 (bad task, bad device, a missing module raising `CalculatorUnavailableError` with the `fairchem-core` hint, and the module importing without torch or fairchem present), and US-007 (a) through (g), one test each.
- [ ] `tests/unit/test_no_ase.py`: the US-008 AST and source scans.
- [ ] `tests/integration/test_xtb_smoke.py` and `tests/integration/test_uma_smoke.py`: US-009. In a bare environment (no xtb on PATH, env vars unset, no fairchem) both report SKIPPED, not FAILED.
- [ ] The oracle exits 0: `uv run pytest tests/unit tests/integration`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.
- [ ] Recorded once: `ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run pytest tests/integration/test_xtb_smoke.py -v` passes (not skipped). The UMA smoke outcome is recorded as `verified` or `skipped: <reason>`.

## Source material

- Mission `missions/release-0.1.0/SPEC.md` §5.2 (protocol, units), §5.2.4 (xTB), §5.2.5 (UMA), §5.8 (errors), §5.10 (copy rules), §5.12 (handoff vs eta), §8 AC4.
- eta @ `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`, via `git show`: `src/eta_rxncat/engines/fd.py`, `src/eta_rxncat/engines/xtb_subprocess.py`, `src/eta_rxncat/engines/_fairchem_bridge.py`, `src/eta_rxncat/engines/uma_direct.py`, `src/eta_rxncat/engines/units.py`.
- Lore: ADR-0001 (call shape), ADR-0002 (no `uma` extra).
- Slices 01 (types, units, errors) and 03 (`CalculatorProtocol`, `calculators/__init__.py`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.1.0.1 (01-core-contract)
- OPR.0.1.0.3 (03-calculator-protocol)
