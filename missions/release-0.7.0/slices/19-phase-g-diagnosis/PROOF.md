# PROOF - OPR.0.7.0.19 Phase G diagnosis, why each of the five gate runs failed (research only, no calculator)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start `b33fc1d`. The report is `research/cores/v0.7.0/DIAGNOSIS.md`. No calculator was constructed or called.
Claim tags: high 83, medium 24, low 2 (iteration 3, after the re-audit).

Scratch scripts (outside the repository, under the run directory's `diagnosis/` folder):

- `diag_graphs.py`: `0e0e9a8c00d5aa0245f35dfe7c7d82a225850c210e40facc553c45e233133c16`
- `make_report.py`: `cd6e6b943f9c7b726344a073051fe6be8dbf2092d7d841e310d18cf188c8f579`
- `show_sources.py`: `4328a13033249b831beecd93a9f1f79c1ec939b02dfd511214eca70673d51296`
- `untagged.py`: `b996e27376488ef4494b3ab70f6556d9a209c0771303207f5f1e2f7a30c0405b`
- `fixups.py`: `535cd118a997fc82917a2dd15d816c5068ddeac416276f83c045c88060e39e87`
- `fix2.py` (iteration 2 text edits): `fad5e95e3ad7332c022a3d01db89e4a50b576f1e0db0821e8d9d3f852d89d456`
- `fix3.py` (iteration 3 text edit): `12caee2d49b80d833dca5a302bf30474bc5d08791d1c280c5ac2ac3a603eda53`
- `fix4.py` (iteration 3b text edit): `9d98c8db2edc33f37083f533955b58fb1753d02b2176383d277e51274767a543`

`diag_graphs.py` produces R1. The others only build and check the report's text.

Full check (2026-12-08, all exit 0): `ruff check .`; `ruff format --check .` (534 files); `mypy` (50 source files);
`pytest tests/unit tests/integration` as a host job: 1544 passed, 2 skipped.

## Licence log (TS rule 9, 2026-12-08)

- No third-party code was opened. No outside paper or documentation page was consulted. eta-rxncat was not read.
- xtb, Sella and ASE sources: not opened. `numpy` was imported by the scratch script, not read.
- Code read was TS's own (MIT, the repository's `LICENSE`).

## Artifacts

- proof/19-qa.md - qa PASS: All 83 high claims re-checked at source; R1 re-run byte-identical; oracle 1544 passed exit 0

## Residue / caveats

- No cause is tested by computation; the open experiments are in the report's `## Open, not measured`.
- The `route_hess=0` and 201/9002 answers rest on code and records; the relaxations' stop reasons were not saved by the runs.
- The report does not read `tests/data/heldout/` (not in the SPEC's input list), so Ru's ligand protonation is left open.
