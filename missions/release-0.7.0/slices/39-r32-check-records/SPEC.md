---
id: OPR.0.7.0.39
slice: 39-r32-check-records
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make the router keep one check record per checked stage in diagnostics[\"checks\"], built on the stage's outcome and appended in a finally so no later stage or exception overwrites it, naming the first failing test (with irc_end_not_converged for an unconverged roll-down), the full frequency spectrum, each soft mode's Cartesian overlap with the active bonds (from an opt-in IRCVerifier flag, off by default), each roll-down's result or why it did not run, and the reaction-match bonds, with a lone soft mode kept a mode_count FAIL and no roll-downs after a failed mode count (TJ's C5, C6), and diagnostics[\"irc\"], TSResult and attach unchanged."
depends_on: [OPR.0.7.0.38]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/opt/irc.py, src/eta_tsopt/router/universal.py, tests/unit/test_check_records.py, tests/unit/test_router.py, tests/unit/test_router_wiring.py, tests/unit/test_measure.py, tests/unit/test_measure_2r.py, tests/unit/test_measure_r14.py, tests/unit/test_measure_r19.py, tests/unit/test_measure_r21.py, tests/unit/test_measure_r22.py, tests/unit/test_measure_r23.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Every checked stage leaves one check record that names why it failed (TJ #3; W03)

## Intent

TJ, decision 3: every rejection must say why. Today only the returned stage's check survives. `UniversalTSRouter._result` builds `diagnostics["irc"]` from `returned` (`router/universal.py:808-845`), and every other stage's `_Outcome.report` is dropped. In `pd_oa_arbr/F` the guess stage converged and its check refused it with `n_below_cutoff: 0`. Tier 3 then returned an unconverged geometry, so `diagnostics["irc"]` was all `None`, and the guess check's frequencies were lost.

This slice makes `_check` build one record per checked stage and keep every record in `diagnostics["checks"]`, in stage order, never overwritten. The record names the one test that failed, carries the full frequency spectrum and the soft modes' overlap with the active bonds, and says for each roll-down whether it ran and, if not, why. It uses TJ's settled answers:
- **C5 (Q5 A):** a lone soft mode stays a FAIL `mode_count`, recorded in full, with no cutoff change and no third verdict.
- **C6 (Q6 A):** no roll-downs after a failed mode count, recorded as `not_run (mode_check)` with every frequency.

Mission §2.4 R32 (C5, C6, F10) and R33; the architect's draft §5.2, read through R32.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Every field but one is already computed.** `IRCReport` holds the verdict's parts (`opt/irc.py:108-155`), `_check` holds the stage's result, and the route holds the actives. The exception is `soft_mode_overlaps`, which needs the Hessian's eigenvectors. `_Spectrum` keeps only the displacement along the lowest mode (`irc.py:160-167`). Item 1 is the small, stated change R32 F10 rules: an optional constructor flag, off by default.
- **The loss path is known.** `_run_stage` rewrites `outcome.reason` to `exception:…` and clears `detail` (`universal.py:550-554`). Building the record on the `_Outcome` and appending it in a `finally` keeps a half-built record.
- **Eta compatibility:** `TSResult`, `IRCReport`'s existing fields, `attach`'s output and every `optimize(objective, x0)` are unchanged. `diagnostics` gains one key.
- **Below 10:** some existing tests may compare a route's whole `diagnostics` or `result.json`; `git grep` found no exact key-set pin on `diagnostics` (`test_router_wiring.py` pins `GUESS_FIELDS`, `SCAN_FIELDS` and `PRFO_FIELDS` only). A test that fails only because `checks` appeared is re-expressed to ignore that key, and named in PROOF.md.

## Mini-requirements

1. **`IRCVerifier` keeps the soft modes when asked** (`src/eta_tsopt/opt/irc.py`).
   - The constructor gains `keep_soft_modes: bool = False`.
   - `IRCReport` gains a last field `soft_modes: tuple[tuple[float, Vector], ...] | None = None`. In `"frequencies"` mode with the flag on, it holds `(frequency_cm1, cartesian_mode)` for every mode with `imag_cutoff_cm1 <= ν < 0`. `cartesian_mode` is the mass-weighted eigenvector mapped back to Cartesians (`inverse_root * (complement @ v)`) and normalised to 1. It is `None` with the flag off or in `"eigenvalues"` mode.
   - `soft_modes` joins `_NOT_SCALAR`, so `IRCVerifier.attach`'s output is unchanged.
   - No other behaviour changes: the same Hessian, mode count, displacement and roll-downs.

2. **One record per check** (`src/eta_tsopt/router/universal.py`).
   - `_Outcome` gains `check: dict[str, Any] | None = None`.
   - `_check` creates the record first and fills it as each test runs.
   - `_run_stage` appends `outcome.check` to `run.diagnostics["checks"]` in a `finally`, for every stage whose `_check` started.
   - `diagnostics["checks"]` is always present: a list, empty when no check ran. Router failures before `_check` (`probe:*`, `scan:*`, `seed:*`, an `exception:*` in the search) add no record. Their escalation reason is their record (R32 F10).
   - The router's verifier is built with `keep_soft_modes=True`.

3. **The record** (keys and meanings fixed here; values JSON-plain, units in the key names):

   | key | value |
   |---|---|
   | `stage` | the stage name |
   | `test_failed` | the first failing test in the order below, else `null` |
   | `failed_detail` | for `irc_end_not_converged`: `{"side": "forward"\|"backward", "stop_reason": …}` (the first side that failed, forward first); for `exception`: `{"error": "<Type>: <message>"}`; else `null` |
   | `converged`, `optimizer_stop_reason` | the stage's `TSResult.converged` and its `stop_reason` |
   | `mode`, `cutoff` | `"frequencies"` with `imag_cutoff_cm1`, or `"eigenvalues"` with `eig_cutoff` |
   | `n_below_cutoff`, `n_modes_total` | from the report; `n_modes_total` is the spectrum's length |
   | `frequencies_cm1` / `eigenvalues` | **the full spectrum** (C6 "with every frequency"; ≤ 3N−6 floats), the other key `null` |
   | `imaginary_cm1`, `soft_imaginary_cm1` | the modes below the cutoff; the negative modes at or above it |
   | `soft_mode_overlaps` | per soft mode: `{"freq_cm1": ν, "active": [[i, j, overlap], …]}`, over the route's active bonds (none → `[]`) |
   | `hessian_error` | the report's `error` |
   | `forward`, `backward` | `{"ran": false, "why": "mode_check"\|"hessian_error"\|"not_converged"\|"exception"}`, or `{"ran": true, "converged", "stop_reason", "energy_eh", "rmsd_to_ts_ang", "bonds_vs_reactant", "bonds_vs_product"}` |
   | `distinct`, `both_below_ts` | from the report, `null` when the ends did not run |
   | `reaction_match` | `null` (no reactant and product, or not reached), `true`, or `false` |
   | `reaction_mismatch_bonds` | on `false`: the bonds at each end that break ADR-0050's rule, as `{"forward": {"formed": […], "broken": […]}, "backward": …}`; else `null` |
   | `energy_ts_eh`, `n_grad_calls`, `n_hess_calls` | from the report (zeros when no Hessian was taken) |

   - **The test order** (the verifier's own): `not_converged`, `hessian_error`, `mode_count`, `irc_end_not_converged`, `not_distinct`, `not_below_ts`, `reaction_mismatch`; then `exception` when the check raised. **Why `irc_end_not_converged`:** `not_converged` is the search's reason (`universal.py:785-787`). Reusing it for an IRC end would merge two different failures (R32 F10).
   - **Overlap:** for mode `d` (unit Cartesian) and bond `(i, j)`, `b` is `+e` on atom `i` and `−e` on atom `j`, with `e = (x_i − x_j)/|x_i − x_j|` at the checked geometry, normalised to 1, and `overlap = |d · b|`. This is TJ's R23 measure (slice 32). This slice **records** it and applies no threshold; slice 46 applies R31's 0.30 rule.
   - **`bonds_vs_reactant` / `bonds_vs_product`:** `{"formed": [[i, j], …], "broken": […]}` from `covalent_graph` of the end against the caller's reactant or product, sorted; `null` without them.
   - **Escalations:** an escalation whose stage left a record gains `detail["check_index"]`, its index in `checks`, set after `_run_stage` returns (so the exception path's cleared `detail` still gets it).

4. **Unchanged:** `diagnostics["irc"]` (the returned stage's check, the same four keys), `TSResult`, `IRCReport`'s existing fields, `attach`, the stage order, every reason string already emitted, and the IRC behaviour. C5: there is no cutoff change and no new verdict. C6: no roll-down is run after a failed mode count.

5. **Tests, a new file `tests/unit/test_check_records.py`,** on the test surfaces (the router tests' surrogate and patched verifiers), with no GFN2:
   - **The cascade (US-W03):** `guess` converges and fails `mode_count`, and Tier 3 fails `not_converged`. `checks` holds both records in order; the guess record has `forward == backward == {"ran": false, "why": "mode_check"}` and its full spectrum; the escalation from guess carries `check_index` 0.
   - **A lone soft mode (C5):** a spectrum whose only negative mode is above the cutoff gives `test_failed: "mode_count"`, `n_below_cutoff: 0`, the mode in `soft_imaginary_cm1`, and one `soft_mode_overlaps` entry.
   - **`irc_end_not_converged`:** a patched minimiser that does not converge forward gives that value, with side and stop reason.
   - **An exception mid-check:** a roll-down that raises `TSOptError` leaves the half-built record with `test_failed: "exception"`, and the escalation reason is still `exception:…`.
   - **The overlap:** on a three-atom toy whose soft mode is a pure i–j stretch, the overlap is 1.0 on that bond and 0.0 on an orthogonal one (to 1e-12).
   - **Parity:** `IRCVerifier(…, keep_soft_modes=False)` gives an `IRCReport` equal to today's field by field, and `attach`'s output is unchanged.
   - **A pass:** a verified route's record has `test_failed: null`, both ends `ran: true`, and `reaction_match: true`.
   - `tests/unit/test_irc.py` passes unedited.

6. **The frozen measurement tools' signature check (mission R38).** `tests/unit/test_measure.py::test_settings_cover_signatures` compares the live signature of each SETTINGS target with the frozen `research/cores/v0.7.0/tools/measure.py`'s record, so item 1's `keep_soft_modes` fails it (oracle at `f0da754`: 1 failed, 2021 passed). The test is re-expressed; the tool and its records are not edited.
   - **`test_measure.py`:** a module table, above the test,
     ```python
     # Parameters the library gained after slice 21 measured (R38), by the target's
     # ``__qualname__``: no committed run set them, and each default is the behaviour measured.
     _ADDED_AFTER: dict[str, dict[str, Any]] = {"IRCVerifier": {"keep_soft_modes": False}}
     ```
     In `test_settings_cover_signatures`, after `expected` is built: for each `key, measured` in `_ADDED_AFTER.get(target.__qualname__, {})`, assert `parameters[key].default == measured`, then remove the table's keys from `expected`. No other line of the file changes.
   - **`test_measure_2r.py`:** `test_slice21_tools_unchanged` drops `"tests/unit/test_measure.py"` from its list (it pins that file's blob to `dc2c614`). `measure.py` and `measure_report.py` stay in it.
   - **The five pin files** (`test_measure_r14.py`, `_r19`, `_r21`, `_r22`, `_r23`): `"tests/unit/test_measure.py"` and `"tests/unit/test_measure_2r.py"` leave `FROZEN` and join the end of `R32_EDITABLE`, whose existing test makes R34's three checks per path. Nothing else in them changes.
   - These are the only pins on the two files (R38's search: 11). `measure.py`, `measure_report.py`, `measure_2r.py` and every committed `run.json` stay byte-identical.

## 3. Implementation Plan (Task List)

- [x] Write item 5's tests; see the cascade test fail at Start.
- [x] Item 1 in `irc.py`; run `test_irc.py`.
- [x] Items 2–3 in `universal.py`; run the new file, `test_router.py`, `test_router_wiring.py` and `test_cli*.py`.
- [x] Commit by explicit path (slice 38 item 6), then run the oracle (host job).
- [x] Item 6 (R38), on top of `f0da754`: the table and the re-expressed test, `test_measure_2r.py`'s list, the five `R32_EDITABLE` moves. Run `test_measure*.py`, commit by explicit path with a subject ending `(OPR.0.7.0.39)`, then run the oracle on that commit.

## 4. The Negative Space (Constraints)

- **DO NOT** change a verdict, a reason string already emitted, the cutoff (ADR-0009), the stage order or the IRC's behaviour. Add no third verdict (TJ #9).
- **DO NOT** run roll-downs after a failed mode count (C6).
- **DO NOT** apply a soft-mode threshold here (slice 46 does).
- **DO NOT** change `TSResult`, `Molecule`, any `optimize` signature or `diagnostics["irc"]`.
- **DO NOT** evaluate the calculator for a record: every value comes from the check's own Hessian, roll-downs and geometry.
- **DO NOT** touch trajectories or geometry files (slice 40).
- **DO NOT** stage another seat's file.
- **DO NOT** edit `measure.py`, `measure_report.py`, `measure_2r.py` or any committed measurement record, and do not drop `keep_soft_modes` from the constructor (R38).

## Proof contract

- [x] `tests/unit/test_check_records.py`: every test in item 5 PASSED. PROOF.md quotes the cascade test FAILED at Start.
- [x] `git diff --exit-code <Start> -- tests/unit/test_irc.py` exits 0, and `test_irc.py` PASSED.
- [x] Any re-expressed existing test is named in PROOF.md with its one-line reason; otherwise none changed.
- [x] The oracle exits 0 on the committed tree.
- [x] `git show --stat` of each slice commit since Start (`f0da754` and item 6's) lists only this slice's touches and spec files.
- [x] Item 6: `git diff --exit-code <Start> -- research/cores/v0.7.0/tools research/cores/v0.7.0/measure research/cores/v0.7.0/measure-2r` exits 0, and `test_measure.py`, `test_measure_2r.py` and `test_measure_r14–r23.py` PASSED, `test_settings_cover_signatures` and every `test_changed_only_by_r32_slices[tests/unit/test_measure.py]` / `[…_2r.py]` quoted.

## Source material

- Mission §2.4 R32 (C5, C6, F10), R33; slice 32 (TJ's R23 overlap measure); ADR-0009, ADR-0013, ADR-0050.
- `spec/active/Draft_PRD.md` §5.2 and `spec/active/RedTeam_Report.md` §5.2 (F10), as R32 rules them.
- `src/eta_tsopt/router/universal.py` (`_Outcome`, `_run_stage`, `_check`, `_result`, `_reaction_match`) and `src/eta_tsopt/opt/irc.py` (`IRCReport`, `_Spectrum`, `_frequencies`, `attach`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 1)
- replanned R38 (2026-12-14): item 6, the frozen tools' signature check re-expressed; touches widened by the seven `test_measure*.py` files

## Dependencies

- OPR.0.7.0.38 (38-r32-panel-tooling): R32's build order; the pin rule every R32 slice commits under.
