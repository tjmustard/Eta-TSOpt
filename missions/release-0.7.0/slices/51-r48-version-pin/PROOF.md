# PROOF - OPR.0.7.0.51 pin the package version to 0.7.0 before the release push

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

[Each Proof contract item, mapped to the artifact that demonstrates it]

## Artifacts

- proof/51-qa.md - qa PASS: clean-clone oracle at 2bf1040 2158 passed 2 skipped, ruff/format/mypy 0; uv lock --check 0; licence base/dev 0; homescan exit 1

## Residue / caveats

Start (execute): `ce79ada`. The four `0.6.0` lines at Start (`grep -n`):
- `pyproject.toml:7: version = "0.6.0"`
- `src/eta_tsopt/__init__.py:13: __version__ = "0.6.0"`
- `tests/unit/test_package.py:18: assert eta_tsopt.__version__ == "0.6.0" == importlib.metadata.version("eta-tsopt")`
- `uv.lock:69` (under `name = "eta-tsopt"`): `version = "0.6.0"`

Acceptance results are in the execute handoff; the audit seat writes the C1 artifacts.
