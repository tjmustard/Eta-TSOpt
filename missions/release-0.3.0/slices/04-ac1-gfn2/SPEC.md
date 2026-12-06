---
id: OPR.0.3.0.4
slice: 04-ac1-gfn2
mission: release-0.3.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add AC1 (TJ Q2 B): Cl- + CH3Cl on GFN2-xTB, relaxed probe from a pinned symmetric start, v_min within 5 degrees of (1,-1)/sqrt2, as an acceptance_xtb test that fails without xtb at the release gate and is run through the host queue."
depends_on: [OPR.0.3.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: probe
parent: eta_tsopt
hacf_touches: [tests/acceptance/test_ac1_sn2_xtb.py, pyproject.toml]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: AC1 on GFN2-xTB: the release-gate acceptance test

## Intent

Add AC1 as TJ chose it (Q2 B: "SN2 on GFN2 only"): Cl⁻ + CH₃Cl on GFN2-xTB, relaxed probe, two
active C–Cl bonds from a pinned symmetric start, with `v_min` within 5° of (1, −1)/√2.
- It is a marked test outside `tests/unit`. It fails rather than skips when the release gate
  requires xtb.
- It is run once through the host queue as this slice's proof.

**Ledger node:** `probe`. This slice adds `tests/acceptance/test_ac1_sn2_xtb.py` and registers the
`acceptance_xtb` marker in `pyproject.toml`'s `[tool.pytest.ini_options]`. It changes no file in
`src/`. If AC1 fails, the fault is in slices 01–02 or in this plan, and it goes to the lead.

## 1. The Confidence Mandate

**Score: 9/10.** Resolve ran AC1's prototype through the host queue on xtb 6.8.0 (job
`ts-v030-resolve-ac1-proto`, exit 0; `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/p6_xtb.log`,
`EVIDENCE.md` P6).
- From the pinned start: λ = (−0.13116, 0.32186), `v_min` angle 0.0°.
- 26 gradient calls, 0.65 s.
- Every relaxation converged at `FMAX_PROBE`.

The point below 10: the shipped prober is not the prototype, and the host queue may delay the run
behind eta. Questions to reach 10: none.

## Mini-requirements

1. **The marker.** In `pyproject.toml` under `[tool.pytest.ini_options]`, add
   `markers = ["acceptance_xtb: AC1 on GFN2-xTB; the v0.3.0 release gate (ETA_TSOPT_REQUIRE_XTB=1 makes a missing xtb fail)"]`.
   Change nothing else in the file.
2. **The file.** `tests/acceptance/test_ac1_sn2_xtb.py`, one test function `test_ac1_sn2_gfn2`,
   decorated `@pytest.mark.acceptance_xtb`.
   - **The calculator.**
     - `XTBCliCalculator()` (GFN2, n_threads 1, gas phase).
     - On `CalculatorUnavailableError`: if `os.environ.get("ETA_TSOPT_REQUIRE_XTB") == "1"`,
       `pytest.fail("AC1 requires xtb (ETA_TSOPT_REQUIRE_XTB=1): " + message)`; otherwise
       `pytest.skip(message)`.
     - xtb is found by `resolve_binary` (the argument, `$ETA_TSOPT_XTB`, `$ETA_RXNCAT_XTB`, then
       PATH). The test never hard-codes a path.
   - **The molecule.** `Molecule(symbols=["C", "Cl", "Cl", "H", "H", "H"], charge=-1,
     spin_multiplicity=1)`. The pinned start, as literals in the test, from resolve's GFN2
     constrained relaxation at r(C–Cl) = 2.19 Å:
     - C (0.0, 0.0, 0.0);
     - Cl (0.0, 0.0, −2.19);
     - Cl (0.0, 0.0, 2.19);
     - H (1.068604, 0.0, 0.0);
     - H (−0.534302, 0.925438, 0.0);
     - H (−0.534302, −0.925438, 0.0).
   - **The probe.** Active `InternalPrimitive(kind="bond", atoms=(0, 1), weight=1.0)` and
     `(0, 2)`. `Subspace2NProber(mode="relaxed")` with every other default, then
     `.probe(Objective(calculator, molecule), x0, active)`.
   - **Assert.**
     - `result.converged`;
     - `result.decision == "prfo_jump"`;
     - `angle = degrees(arccos(min(1, |v_min · (1, −1)/√2|)))` ≤ 5.0 (TJ's tolerance; the
       prototype gave 0.0);
     - `result.diagnostics["slip_alignment"] == "no_heavy_spectators"`.
   - **The evidence line.** Before the asserts, `print` one line:
     `AC1 xtb=<version> angle_deg=<angle:.4f> eigenvalues=<λ1:.6f>,<λ2:.6f> decision=<decision> n_grad_calls=<n> margin=<decision_margin:.3g>`.
     `<version>` is the first line of `[str(calculator.binary), "--version"]` output that contains
     `version`, stripped. Use `subprocess.run(..., capture_output=True, text=True, timeout=60)`,
     no shell.
3. **Collection.** `uv run pytest tests/unit` does not collect it (path). A plain
   `uv run pytest` collects it and, without xtb on the path or in the environment, skips it.
   Neither is AC1 evidence.
4. **The gate run (the proof).** Run the mission's §5.10 command, verbatim, from the project root:

   ```sh
   cd /home/tjmustard/PROJECTS/eta-tsopt
   LOG="$HOME/.hacf/ts-hacf/release/v0.3.0/ac1-gate-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 /home/tjmustard/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v030-ac1-gfn2 --ram-mb 2048 --wait-s 21600 -- env ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=/home/tjmustard/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen pytest -m acceptance_xtb tests/acceptance/test_ac1_sn2_xtb.py -v -rA -p no:cacheprovider > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   grep -E "test_ac1_sn2_gfn2|AC1 |passed|skipped|failed|exit:" "$LOG"
   ```

   - **A pass** needs all four:
     - `tests/acceptance/test_ac1_sn2_xtb.py::test_ac1_sn2_gfn2 PASSED`;
     - a summary line with `1 passed` and no `skipped` or `failed`;
     - the `AC1 xtb=… decision=prfo_jump` line;
     - `exit: 0`.
   - **Not a pass.** `exit: 75` is "host busy": wait and re-run. A `SKIPPED` line is never a pass.
   - **Missing-xtb check.** Also run this once, directly, to show a missing xtb fails. No host job
     is needed, because no xtb is started; xtb is not on PATH on this host.
     `env ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=/nonexistent ETA_RXNCAT_XTB= uv run --frozen pytest -m acceptance_xtb tests/acceptance/test_ac1_sn2_xtb.py -v -rA -p no:cacheprovider`.
     Record that it reports `FAILED` with "AC1 requires xtb" and a non-zero exit.
   - The builder quotes both outputs in its handoff. The auditor re-runs the gate command and
     records it with `python3 .agents/scripts/hyper_spec.py proof --slice
     missions/release-0.3.0/slices/04-ac1-gfn2 --artifact-type qa --verdict PASS --candidate-sha
     <sha> --money-evidence "<PASSED line>; <summary line>; <AC1 line>" --file <log> --name
     04-qa.md`.

## 3. Implementation Plan (Task List)

- [x] Register `acceptance_xtb` in `pyproject.toml`.
- [x] Write `tests/acceptance/test_ac1_sn2_xtb.py` (skip/fail rule, pinned literals, evidence line,
  asserts).
- [x] Run the oracle, then the gate command (host queue) and the missing-xtb check, and quote both.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **The surface.** **DO NOT** add LEPS or any other surface to AC1 (TJ Q2 B), and do not put AC1
  under `tests/unit`.
- **Reporting.** **DO NOT** report AC1 as passed from a run in which it skipped, or from a run
  outside the host queue.
- **xtb.**
  - **DO NOT** write into `~/.local/share/eta-rxncat/` (read-only use).
  - **DO NOT** run xtb outside `hacf-host.py job run`.
- **The test.** **DO NOT** loosen 5°, change the pinned start or the active bonds, or hard-code
  the xtb path in the test.
- **Files.** **DO NOT** change `src/` or any `pyproject.toml` key other than the `markers` entry.

## Proof contract

- [ ] The gate command's log shows `tests/acceptance/test_ac1_sn2_xtb.py::test_ac1_sn2_gfn2 PASSED`,
  `1 passed`, no `skipped`, the `AC1 xtb=6.8.0 … decision=prfo_jump` line and `exit: 0`. The
  prototype gave angle 0.0° and λ = (−0.131, 0.322). The auditor's qa proof records it.
- [ ] The missing-xtb run with `ETA_TSOPT_REQUIRE_XTB=1` reports `FAILED` ("AC1 requires xtb"),
  not `SKIPPED`.
- [ ] `uv run pytest tests/unit` does not collect AC1, and `pytest --markers` lists
  `acceptance_xtb`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.3.0/SPEC.md` §2.1 Q2, §2.3 F1, §4 US-011, §5.9 (AC1), §5.10
  (the gate, verbatim), §5.11 P6.
- **Handoff.** `docs/handoff/v0.3.0.md` §4 AC1.
- **TJ.** Q2 relay row `qitem-20261206000645-dc7b28e6`.
- **Code.** `src/eta_tsopt/calculators/xtb_cli.py` (`resolve_binary`, `XTB_ENVS`),
  `tests/integration/test_xtb_smoke.py` (the skip pattern).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.3.0/proto/p6_xtb.py`, `p6_xtb.log`,
  `p6_xtb_result.json`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.3.0.2 (02-slip-guard)
