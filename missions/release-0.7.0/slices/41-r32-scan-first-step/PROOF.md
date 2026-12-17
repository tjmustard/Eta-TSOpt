# PROOF - OPR.0.7.0.41 Heavier elements start the scan with a smaller step (TJ #5; ADR-0072)

## What this proves

Start = `11aa468`. Code commit `df16256` (src: `cutoff.py`, `bisection.py`, `universal.py`; tests: new `test_scan_initial_step.py`, `test_router_wiring.py`; SPEC/PROGRESS; ledger). Then the audit-ready commit (this file, notes).

- **Oracle** at `df16256`, host job `ts-v070-slice41-oracle` (`~/.hacf/ts-hacf/runs/v0.7.0/slice41/oracle.sh`, clean clone, `TMPDIR=/var/tmp/ts-hacf`): `uv sync --frozen` 0; pytest **2063 passed, 2 skipped**, exit 0; `ruff check .` 0; `ruff format --check .` 0 (704 files); `mypy` 0 (55 files).
- **Item 5 tests:** `tests/unit/test_scan_initial_step.py` all PASSED. The ordering test `test_halide_order_and_formula` FAILED at Start (items 1 only added): `assert 0.1 == 0.0781673188229244 ± 1.0e-12`.
- **Panel values** (router `_reaction` on `pd_oa_ar{cl,br,i}/H` `r_run`/`p_run`): Cl 0.0782 (m_w 74.20 Da), Br 0.0569 (101.88), I 0.0446 (130.00) A; each asserted equal to `min(today, 5.8 / m_w)` computed in the test, no anchor value (R34).
- **Unedited tests:** `git diff --exit-code 11aa468 -- tests/unit/test_bisection_scanner.py tests/unit/test_scan_acceptance.py` exit 0; both PASSED in the oracle.
- **R39:** `git diff --exit-code 11aa468 -- research/cores/v0.7.0/` exit 0.
- **Re-expressed tests:** none. `test_router_wiring.py:175` (`>= 0.1`) passes unedited on the light surrogate; I added two assertions after it (`k_init_ang_da == 5.8`, `m_w_da > 0`).
- **ADR:** cites ADR-0072 (= ADR-W05, CANON). No lore filed.
- **Ledger:** `ensure-node --from-spec` exit 0 (`library` written; scanner/router files skipped, owned elsewhere). `hypergraph_updater.py --from-diff 11aa468 --apply --slice OPR.0.7.0.41` exit 0: library, router, scanner dirty; blast radius adds probe. `unmapped`: mission/slice PROGRESS and SPEC, `spec/active`, `spec/archive`, `spec/compiled/architecture.yml`.
- **Licence log (2026-12-14):** no third-party code, data or paper read; nothing under `spec/archive/`, `tests/candidate_outputs/` or the clean-room path.

## Deviations for the auditor

1. **Commit footer version:** `df16256` says `HACF v0.6.12`; `.agents/hacf-manifest.json` reads 0.6.14. I did not amend. The audit-ready commit carries 0.6.14.
2. **`initial_step_mass` normalises** `unit` by its squared norm (the scanner passes an already-unit vector), so it is correct for any non-zero scale.
3. **Guard** sits in the default path after the `min` (explicit path unchanged); it raises the same message.
4. A first draft of `test_explicit_step_wins` used 0.0999 as the below-cutoff step; Pd-I's cutoff is ~0.010 so it is legal. Test corrected to 0.005 before commit.

## Residue

No scan, GFN2 or panel run. Out-of-sample evidence for K_INIT is the Pd held-out, reported later.

## Artifacts

- proof/41-qa.md - qa PASS: own oracle at c177526: 2063 passed, ruff/format/mypy 0; Cl 0.0782 > Br 0.0569 > I 0.0446 A
