# PROOF - OPR.0.7.0.49 The Pd held-out's N-Pd contact, diagnosed by a rule declared first, and the two core-tool fixes (R43)

> **STATE: BLOCKED on the declared verdict REAL MINIMUM (a stop for TJ: B or C).** Start sha `16a4849`. Commits: `7b49a18` (declaration), `b28df1b` (tool fixes and tests), `f4c75e7` (diagnosis record). Evidence is quoted below; the job logs and scripts are in `~/.hacf/ts-hacf/runs/v0.7.0/slice49/` (not placed with `hyper_spec.py proof`).

## What this proves

- **Item 1, drift check (S1):** `make_metal_fixtures.py --rxn pd_oa_arcl --sub heldout --out <scratch>` exit 0. All five files byte-identical to `tests/data/heldout/pd/`: `fixture.json` 7d4d8075..., `p_key.xyz` and `p_run.xyz` 2c80c2de..., `r_key.xyz` 971e51ee..., `r_run.xyz` be590e21... (full sha256 in the scratch copy's `tree46.sha256` and the declaration). The preserved copy of slice 46's tree matches the working tree byte for byte (515 files); the control reference `r_relaxed.xyz` is `417ae91356fc92f1b01ec7b87558ffce784b9a97e331225f9a5bc91b3c1bd304`, equal to the backup's.
- **The declaration came first:** `7b49a18` (06:59Z) is an ancestor of the job's start (06:59:29Z, `diag.start`), and of HEAD. The job script's sha256 at the run, `4c1e415a2bdf6d0009d6409561f98bee9b938d07660caa27c794a7a8ff56358e`, equals the declared one; `band_guess.py` d2c12508... and `make_metal_fixtures.py` d51d84fb... in the clone equal the declared hashes.
- **The diagnosis job** `ts-v070-slice49-diag`: 06:59:29Z to 07:01:02Z, wall 91.4 s (cap 1200), 3 relaxes (cap 4), 266 gradient calls, job exit 0, not resubmitted. From `HELDOUT_DIAG.md`:
  - `DIAG control theta=+0 start_PdN=2.584 conv=yes grads=89 relaxed_PdN=2.377 relaxed_PdC1=2.217 relaxed_PdCl=2.545 guard=formed=N-Pd;broken=none`
  - `DIAG t15 theta=-15 start_PdN=2.780 conv=yes grads=91 relaxed_PdN=2.368 relaxed_PdC1=2.216 relaxed_PdCl=2.560 guard=formed=N-Pd;broken=none`
  - `DIAG t25 theta=-25 start_PdN=2.897 conv=yes grads=86 relaxed_PdN=2.376 relaxed_PdC1=2.207 relaxed_PdCl=2.558 guard=formed=N-Pd;broken=none`
  - `DROP t35 theta=-35 start_PdN=3.001 reason=scoped_graph_differs` (a Cl-P edge; named in the declaration's precheck, not relaxed)
  - Control: 89 gradient calls (declared 89), max abs diff to the reference 0.0 A (declared <= 1e-6), guard `formed [[2, 11]]`.
  - **`VERDICT REAL MINIMUM adopted=none`**
- **On REAL MINIMUM:** `blocked` recorded (`hyper_spec.py progress --event blocked`, exit 0). Items 4 and 5 not done. `git status --short -- research/cores/v0.7.0/heldout/pd tests/data` prints only `?? research/cores/v0.7.0/heldout/pd/` (slice 46's untracked FAIL record, unchanged from the Start); the preserved tree copy still matches it byte for byte.
- **Item 6, the two fixes:** `PYTHONDONTWRITEBYTECODE=1 uv run --frozen pytest tests/unit/test_r43_tools.py` 10 passed: `test_gz_with_home_text_is_flagged`, `test_gz_with_tilde_slash_bytes_only_is_not_flagged`, `test_undecompressable_gz_is_flagged`, `test_pycache_is_skipped_and_the_same_file_elsewhere_is_not`, `test_settle_fixed_point_returns_as_before`, `test_settle_two_cycle_with_equal_fits_returns_the_smaller_order`, `test_settle_cycle_not_through_the_start_uses_the_cycle_only`, `test_settle_two_cycle_with_unequal_fits_raises`, `test_settle_without_a_cycle_or_fixed_point_raises`, `test_tie_constant_and_cap`.
  - **Real data, from the scratch copy only:** `template_of` on `pd_re_arn/H` returns `atom_map` `[0, 1, 16, 21, 25, 2, 6, 12, 15]`. On `pd_oa_arcl/H`, `pd_oa_arbr/H` and `pd_oa_ari/H` its JSON is byte-identical to the `template.json` slice 46 wrote.
- **`check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json`** on the working tree with slice 46's records present: exit 0, **0 `FAIL:home_path`** (`CORES entries=1 computed=1 lit=0 gaps=3 failures=0`; the Pd table is unbuilt, so no other FAIL line either).
- **`git diff --exit-code 16a4849 HEAD -- src/ run_metal.py band_guess.py panel_report.py build_core_table.py`** exit 0. (Against the working tree it exits 1 only on slice 46's uncommitted `src/eta_tsopt/library/data/motif_priors.json`, which is not this slice's.)
- **`ruff check .`, `ruff format --check .`, `mypy`:** exit 0 in the working tree and in the oracle clone.

## The oracle: RED, 15 failures, none from this slice

`ts-v070-slice49-oracle` (host job, clean clone of `f4c75e7`, 07:01:57Z to 07:06:50Z, job exit 1): `uv sync` exit 0; pytest exit 1 (`15 failed, 2099 passed, 2 skipped in 288.78s`); `ruff check` exit 0; `ruff format --check` exit 0; `mypy` exit 0. All 15 failures are in `tests/unit/test_measure_r28.py` (`test_input_check` x4, `test_inputs_pass_unchanged`, `test_router_gets_cli_args_plus_reach` x2, `test_route_args_replace_only_priors_and_out`, `test_reach_refuted` x5, `test_reach_record_header`, `test_home_scrubbed`). The same 15 fail in a clean clone of `7b49a18` (only `ACCEPTANCE-DECLARED.md` added to `16a4849`) and in the working tree, so they predate this slice's code. Example: `assert 'MEASURE ni-r...reason=command' == 'MEASURE ni-r...apshot:ABSENT'`. I did not touch `test_measure_r28.py` or `measure_r28.py` (not in the touches), and I did not investigate the cause. The slice's own tests pass. This leaves the proof-contract oracle item unmet.

## Deviations for the auditor

- The oracle is red from 15 failures in `test_measure_r28.py` that I did not cause and did not fix (above). It needs a ruling.
- The report script `diag_report.py` had its stdout filter fixed (`lstrip`) before the declaration commit, so its declared hash is the fixed file's (`04cee4da...`). The job and report scripts did not change after the declaration.
- The declaration shows t35 dropped by the precheck, which the SPEC allows (item 2); two candidates remained.
- `PROGRESS.md` and `SPEC.md` of the slice and the mission's `PROGRESS.md` carry the progress events and are uncommitted, like slice 46's.
- No third-party code or data was read (the SPEC's licence line holds).

## Residue / caveats

Stop for TJ: the N-Pd contact is a real GFN2 minimum for the held-out's pyridine-N start, so B or C is TJ's choice. Slice 46 resumes at its item 6 on his answer; its blockers 1 and 2 are fixed here.

## Artifacts

- proof/49-qa.md - qa PASS: VERDICT REAL MINIMUM recomputed from the committed record; tool fixes and 10 tests pass; oracle red only from pre-existing 0810b24 r28 regression (lead exception, R44)
