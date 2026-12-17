# PROOF - OPR.0.7.0.50 the R43 tool tests build their home-path bytes, so the release homescan passes

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Start `816687f`; build commit `15e8483`.

- **Start homescan** (`git grep -nIE '<§5.16 regex>' HEAD -- .` at `816687f`): three lines, then `homescan exit: 0`. Name part elided as `/home/…` (R20 form):
  - `tests/unit/test_r43_tools.py:60`: `gzip.compress(b"1\nx /home/…/run\nH 0 0 0\n", mtime=0)`
  - `tests/unit/test_r43_tools.py:85`: `.write_bytes(b"\x00/home/…/x\x00")` (under `__pycache__`)
  - `tests/unit/test_r43_tools.py:87`: `.write_bytes(b"\x00/home/…/x\x00")`
- **Diff:** `git diff 816687f 15e8483 -- tests/unit/test_r43_tools.py` shows only the `_HOME_U` constant with its comment and the three literals rebuilt from it (line 60 wrapped by `ruff format`).
- **Homescan at the commit:** the same `git grep` over `15e8483` prints no line, then `homescan exit: 1`.
- **Targeted:** `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_r43_tools.py`: 10 passed, exit 0. `ruff check` on the file passed.
- **Oracle:** host job `ts-v070-oracle-s50` (2048 MB, 06:13:48Z to 06:18:20Z, accepted first submit), clean clone of `15e8483`: `uv sync --frozen` exit 0; pytest `2158 passed, 2 skipped` exit 0 (equals the gate log); `ruff check` exit 0; `ruff format --check` exit 0 (776 files); `mypy` exit 0 (55 files); job exit 0. Log: `~/.hacf/ts-hacf/runs/v0.7.0/slice50/oracle.log`.
- No third-party code or data was read.

## Artifacts

None placed with `hyper_spec.py proof`.
- proof/50-qa.md - qa PASS: homescan exit 1 at 58c6a95; clean-clone oracle 2158 passed 2 skipped, ruff/format/mypy 0

## Residue / caveats

- `git diff --name-only 816687f 15e8483` also lists `spec/compiled/architecture.yml` (tracked ledger, dirty flags from `hypergraph_updater.py`, staged with the code per the execute guidance). Auditor to rule.
- The slice's `PROGRESS.md`, `SPEC.md`, the mission's `PROGRESS.md` and `NOTES.md` are uncommitted, as in slice 49.
- The updater's `unmapped` list holds only mission progress files and `spec/active`, `spec/archive` files; no node was invented.
