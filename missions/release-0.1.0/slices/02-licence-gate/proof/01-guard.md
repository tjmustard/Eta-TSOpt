---
slice: OPR.0.1.0.2
candidate_sha: 6e02a4358880619c7c0b47b054c7f7c7cae3614b
artifact_type: guard
verdict: CLEAR
money_evidence: base 11 packages 0 failures; dev 23 packages 0 failures with
  pathspec 1.1.1 exempt; 361 passed; ruff, format, mypy exit 0
---

# Builder run evidence: OPR.0.1.0.2 (not an audit verdict)

Run by build-execute as one host job (hacf-host.py job run --job ts02-oracle) on the work tree
whose slice files are the candidate snapshot, before the commit. HEAD then held the other seats'
docs and spec commits (e8992ca, ced0de2, fbc9ce8); none changes code or this slice's files.

## Proof contract
- US-004 cases and ported eta cases: `uv run pytest -q tests/unit/test_licence_gate.py`, 50 passed, exit 0
- `uv run mypy` (covers tools/), `ruff check .`, `ruff format --check .`: exit 0
- US-005 base: `UV_PROJECT_ENVIRONMENT=<tmp>/venv uv sync --frozen --no-dev` then `<tmp>/venv/bin/python -I tools/licence_gate.py --profile base`: 11 packages, 0 failures, exit 0, no pathspec, no exemption
- US-005 dev: `uv sync --frozen && .venv/bin/python -I tools/licence_gate.py --profile dev`: 23 packages, 0 failures, exit 0, pathspec 1.1.1 exempt
- Oracle `uv run pytest tests/unit`: 361 passed, exit 0

## Output of the run
```
== uv run pytest tests/unit
........................................................................ [ 19%]
........................................................................ [ 39%]
........................................................................ [ 59%]
........................................................................ [ 79%]
........................................................................ [ 99%]
.                                                                        [100%]
361 passed in 6.90s
exit: 0
== uv run ruff check .
All checks passed!
exit: 0
== uv run ruff format --check .
139 files already formatted
exit: 0
== uv run mypy
Success: no issues found in 19 source files
exit: 0
== dev gate: uv sync --frozen && .venv/bin/python -I tools/licence_gate.py --profile dev
Checked 24 packages in 0.21ms
licence gate, profile dev, python /home/tjmustard/PROJECTS/eta-tsopt/.venv/bin/python
annotated-types              0.8.0                  expression    MIT                                                            pass
ast_serialize                0.13.1                 expression    MIT                                                            pass
iniconfig                    2.3.1                  expression    MIT                                                            pass
librt                        0.17.0                 expression    MIT                                                            pass
mypy                         2.4.1                  expression    MIT                                                            pass
mypy_extensions              1.2.0                  expression    MIT                                                            pass
networkx                     3.7                    expression    BSD-3-Clause                                                   pass
numpy                        2.5.5                  expression    BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0             pass
packaging                    26.4                   expression    Apache-2.0 OR BSD-2-Clause                                     pass
pathspec                     1.1.1                  classifier    Mozilla Public License 2.0 (MPL 2.0)                           exempt (TJ: One pinned dev-only exemption (Rec) (qitem-20261205032148-a6f01a9e))
pillow                       13.0.0                 expression    MIT-CMU                                                        pass
pluggy                       1.7.0                  classifier    MIT License                                                    pass
pydantic                     2.14.4                 expression    MIT                                                            pass
pydantic_core                2.50.5                 expression    MIT                                                            pass
Pygments                     2.21.0                 expression    BSD-2-Clause                                                   pass
pytest                       9.2.0                  expression    MIT                                                            pass
PyYAML                       6.0.4                  classifier    MIT License                                                    pass
rdkit                        2026.9.3               license-field BSD-3-Clause                                                   pass
ruff                         0.17.6                 expression    MIT                                                            pass
scipy                        1.18.1                 classifier    BSD License [BSD (variant not stated)]                         pass
types-PyYAML                 6.0.12.20261122        expression    Apache-2.0                                                     pass
typing_extensions            4.16.0                 expression    PSF-2.0                                                        pass
typing-inspection            0.4.5                  expression    MIT                                                            pass
23 packages, 0 failures
exit: 0
== base gate: throwaway --no-dev env
Using CPython 3.12.16
Creating virtual environment at: /tmp/tmp.EmwbD10Nqv/venv
warning: Failed to hardlink files; falling back to full copy. This may lead to degraded performance.
         If the cache and target directories are on different filesystems, hardlinking may not be supported.
         If this is intentional, set `export UV_LINK_MODE=copy` or use `--link-mode=copy` to suppress this warning.
Installed 12 packages in 251ms
 + annotated-types==0.8.0
 + eta-tsopt==0.1.0 (from file:///home/tjmustard/PROJECTS/eta-tsopt)
 + networkx==3.7
 + numpy==2.5.5
 + pillow==13.0.0
 + pydantic==2.14.4
 + pydantic-core==2.50.5
 + pyyaml==6.0.4
 + rdkit==2026.9.3
 + scipy==1.18.1
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
licence gate, profile base, python /tmp/tmp.EmwbD10Nqv/venv/bin/python
annotated-types              0.8.0                  expression    MIT                                                            pass
networkx                     3.7                    expression    BSD-3-Clause                                                   pass
numpy                        2.5.5                  expression    BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0             pass
pillow                       13.0.0                 expression    MIT-CMU                                                        pass
pydantic                     2.14.4                 expression    MIT                                                            pass
pydantic_core                2.50.5                 expression    MIT                                                            pass
PyYAML                       6.0.4                  classifier    MIT License                                                    pass
rdkit                        2026.9.3               license-field BSD-3-Clause                                                   pass
scipy                        1.18.1                 classifier    BSD License [BSD (variant not stated)]                         pass
typing_extensions            4.16.0                 expression    PSF-2.0                                                        pass
typing-inspection            0.4.5                  expression    MIT                                                            pass
11 packages, 0 failures
exit: 0
```
