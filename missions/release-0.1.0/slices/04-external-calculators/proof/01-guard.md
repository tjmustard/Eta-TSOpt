---
slice: OPR.0.1.0.4
candidate_sha: 6f0a02c945284ec2757174be152c9f5a3bffc13b
artifact_type: guard
verdict: CLEAR
money_evidence: xTB smoke verified with eta's xtb 6.8.0; UMA smoke skipped (no
  fairchem); 217 passed, 2 skipped; ruff, format, mypy exit 0
---

# Builder run evidence: OPR.0.1.0.4 (not an audit verdict)

Run by build-execute on the tree committed as the candidate sha, before the commit was made.
Pytest and mypy ran through `hacf-host.py job run`.

- xTB smoke with eta's provisioned binary `$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb`: **verified** (1 passed, not skipped).
- UMA smoke: **skipped: UMA unavailable: missing package (No module named 'fairchem')**. The real UMA path is not verified on this host.
- Bare environment (no xtb on PATH, env vars unset, no fairchem): both smokes SKIPPED, none failed.

## Output

```
$ uv run pytest tests/unit tests/integration
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /home/tjmustard/PROJECTS/eta-tsopt
configfile: pyproject.toml
collected 219 items

tests/unit/test_calculator_protocol.py ........                          [  3%]
tests/unit/test_elements.py .                                            [  4%]
tests/unit/test_errors.py .......                                        [  7%]
tests/unit/test_eta_contract.py .............                            [ 13%]
tests/unit/test_eval_result.py ......................                    [ 23%]
tests/unit/test_fd.py ...........                                        [ 28%]
tests/unit/test_internal_primitive.py ..................                 [ 36%]
tests/unit/test_leps.py .............                                    [ 42%]
tests/unit/test_molecule.py .................                            [ 50%]
tests/unit/test_muller_brown.py ......................                   [ 60%]
tests/unit/test_no_ase.py ....                                           [ 62%]
tests/unit/test_objective.py .................                           [ 69%]
tests/unit/test_package.py ..                                            [ 70%]
tests/unit/test_ts_result.py .....                                       [ 73%]
tests/unit/test_uma_runtime.py ..........................                [ 84%]
tests/unit/test_units.py ....                                            [ 86%]
tests/unit/test_xtb_cli.py ...........................                   [ 99%]
tests/integration/test_uma_smoke.py s                                    [ 99%]
tests/integration/test_xtb_smoke.py s                                    [100%]

=========================== short test summary info ============================
SKIPPED [1] tests/integration/test_uma_smoke.py:18: UMA unavailable: missing package (No module named 'fairchem'); install fairchem-core yourself (Eta-TSOpt declares no extra for it) and cache the gated checkpoint with a Hugging Face login, or pass checkpoint=...
SKIPPED [1] tests/integration/test_xtb_smoke.py:18: no executable xtb binary in the binary argument, $ETA_TSOPT_XTB, $ETA_RXNCAT_XTB or PATH; download xtb 6.8.0 (xtb-6.8.0-linux-x86_64-ifx-mkl.tar.xz) to ~/.local/share/eta-rxncat/xtb/6.8.0/ and pass binary=... or set ETA_TSOPT_XTB
======================== 217 passed, 2 skipped in 3.88s ========================
exit 0
$ uv run ruff check .
All checks passed!
exit 0
$ uv run ruff format --check .
111 files already formatted
exit 0
$ uv run mypy
Success: no issues found in 13 source files
exit 0
$ ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run pytest tests/integration/test_xtb_smoke.py -v
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /home/tjmustard/PROJECTS/eta-tsopt/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/tjmustard/PROJECTS/eta-tsopt
configfile: pyproject.toml
collecting ... collected 1 item

tests/integration/test_xtb_smoke.py::test_xtb_water PASSED               [100%]

============================== 1 passed in 0.36s ===============================
exit 0
```
