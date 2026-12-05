# PROOF - OPR.0.1.0.4 External calculators (GFN2-xTB subprocess, UMA runtime)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

[Each Proof contract item, mapped to the artifact that demonstrates it]

## Artifacts

- proof/01-guard.md - guard CLEAR: xTB smoke verified with eta's xtb 6.8.0; UMA smoke skipped (no fairchem); 217 passed, 2 skipped; ruff, format, mypy exit 0
- proof/02-qa.md - qa PASS: pytest unit+integration 217 passed 2 skipped; xTB smoke PASSED with eta xtb 6.8.0; ruff, format, mypy exit 0 at 6f0a02c

## Residue / caveats

[What is not covered, and where it is tracked]
