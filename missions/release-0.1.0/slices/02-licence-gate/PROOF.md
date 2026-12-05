# PROOF - OPR.0.1.0.2 Exact licence gate (release gate on the `base` and `dev` profiles)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

[Each Proof contract item, mapped to the artifact that demonstrates it]

## Artifacts

- proof/01-guard.md - guard CLEAR: base 11 packages 0 failures; dev 23 packages 0 failures with pathspec 1.1.1 exempt; 361 passed; ruff, format, mypy exit 0
- proof/02-qa.md - qa PASS: auditor re-ran: base 11 pkgs 0 fail; dev 23 pkgs 0 fail, pathspec 1.1.1 exempt; 361 passed; ruff, format, mypy exit 0

## Residue / caveats

[What is not covered, and where it is tracked]
