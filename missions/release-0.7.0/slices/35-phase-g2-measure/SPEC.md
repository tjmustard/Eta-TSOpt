---
id: OPR.0.7.0.35
slice: 35-phase-g2-measure
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-11 against scaffold (hyper_scope slice create)"
created: "2026-12-11"
intent: "Measure DIAGNOSIS2's candidates with one GFN2 host job each and no other setting changed (the route scan's max_total_disp at 1.11 A for Ni and 2.56 A for Rh on attempt 2's committed band outputs, and Ru's band rerun under slice 34's record fix to learn its calculator error's cause), record each under research/cores/v0.7.0/measure-r28/ against DIAGNOSIS2's refuted-by column, and make the scan record its constrained relax's own stop reason for Pt with no Pt run, resumable mid-run and with no gate, PASS rule, fixture or panel change."
depends_on: [OPR.0.7.0.34]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/bisection.py, src/eta_tsopt/router/universal.py, tests/unit/test_bisection_scanner.py, tests/unit/test_router_wiring.py, research/cores/v0.7.0/tools/measure_r28.py, tests/unit/test_measure_r28.py, "research/cores/v0.7.0/measure-r28/**"]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Three measurements after DIAGNOSIS2 (Ni/Rh scan reach, Ru band rerun) and the Pt scan-relax stop reason (not a gate attempt)

## Intent

Slice 34 (audited PASS at `4f64bd7`) read the second Phase G's four FAILs in `research/cores/v0.7.0/DIAGNOSIS2.md` and named one candidate per family (its "Candidate changes" table). TJ chose, verbatim, **"B: measure first"** (relay row `qitem-20261211152337-474bc02e`, answering `qitem-20261211105729-70f76ad12c8a9e11`; mission §2.4 R28). There are three measurements, then the data goes to TJ:

1. **Ni and Rh, with the route scan's reach extended** to the full active-bond change: `max_total_disp` **1.11 Å for Ni, 2.56 Å for Rh** (DIAGNOSIS2's |Δq|, 1.109 and 2.555 Å), against the package default 0.85 Å. One route each, on attempt 2's own committed inputs, with nothing else changed.
2. **Ru's band, rerun under slice 34's record fix** (`band_guess.py` at `8d10cd0`), **to learn the cause** of its `calculator_error`. It is not a fix, and no route follows it.
3. **A record-only change for Pt:** the scan keeps its constrained relax's own stop reason, so the next `relaxation_failed` says whether it was the 200-step limit or a trust-radius collapse. **There is no Pt run.** TJ authorized none; the change's first use is a later run.

Each measurement is read against DIAGNOSIS2's "refuted by" column. The lead then sends the data to TJ with the choice between A (Pd only), a third attempt (which still needs a Pt waiver) and C.

**This is not a gate attempt.** No PASS rule, gate, fixture, panel, limit or count changes; `GATE.md`, `GATE2*.md` and every run directory under `research/cores/v0.7.0/runs/` stay byte-identical; slices 12–17 stay blocked.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The inputs are committed and fixed.** For Ni and Rh, attempt 2's band outputs (`runs/<rxn>/H/band/{guess,r_relaxed,p_relaxed}.xyz`) and its recorded route command (`runs/<rxn>/H/run.json` `route_command`). For Ru, its fixture ends and recorded band command. Their sha256 are pinned in item 2.
- **The one change is already a constructor argument.** `UniversalTSRouter(scanner_kwargs=…)` passes straight to `BracketedBisectionScanner(max_total_disp=…)` (`src/eta_tsopt/router/universal.py:299`, `src/eta_tsopt/scan/bisection.py:101`). The tool runs the CLI's own `route` path (`eta_tsopt.cli._search`) with only that argument added, so no CLI flag and no product change is needed. A test proves the router receives exactly the CLI's arguments plus `scanner_kwargs`.
- **The Pt change is six lines in two files.** `GeodesicMinimizer` already returns its `stop_reason` (`src/eta_tsopt/opt/minimize.py:42-50`, `STOP_REASONS`), and `_make_point` reads it and then drops it (`bisection.py:447-453`).
- **The pins were searched and proved (R28).** With the Pt change applied in a throwaway clone at `4f64bd7`, the full unit suite was run as host job `ts-r28-check`; the result is in mission §2.4 R28.
- **Below 10:** GFN2 may not end where DIAGNOSIS2 expects. A reach run can stop on `max_points` (60) before it brackets a maximum, and Ru's band may complete without an error this time. Each of those is a recorded result under item 5, not a reason to tune or rerun.

## Mini-requirements

**Words used below:**
- **`<m>`:** `research/cores/v0.7.0/measure-r28/`, the new measure root (slices 21 and 22's precedent). Its three run directories are `<m>ni-reach/`, `<m>rh-reach/` and `<m>ru-band/`. No `H/` level: `tests/unit/test_snapshot_local.py:89` counts exactly five `research/cores/v0.7.0/*/H/run.json`, and nothing under `<m>` may match that glob.
- **`<runs>`:** `research/cores/v0.7.0/runs/`, attempt 2's run directories. **Read only.**
- **`<Start>`:** HEAD when the builder starts, recorded in `PROOF.md`.

**Units** are the package's: Å, Hartree, Eh/Å.

0. **The Pt record change, built and committed first** (its own commit). It is in `src/`, so through the editable install it is also live in the Ni and Rh runs. That is intended: their scan records gain the key as well, and no setting changes.
   - **`src/eta_tsopt/scan/bisection.py`:**
     - `_Point` gains `relax_stop_reason: str | None = None`.
     - In `_make_point`, when the relaxation did not converge (`not relaxed.converged`), `relax_stop_reason` is `relaxed.diagnostics["stop_reason"]` (one of `minimize.py`'s stop reasons). Otherwise it is `None`. The existing `stop_reason` and `error` logic is unchanged, byte for byte in behaviour: `relaxation_failed` still covers `max_steps`, `min_trust_radius` and the rest.
     - In `_result`, `diagnostics["relax_stop_reason"]` is **always present**: `failure.relax_stop_reason` when `failure` is not `None`, else `None`.
     - Both scanners (A1 and A2) get it, because both use `_BracketedScanner._make_point`.
   - **`src/eta_tsopt/router/universal.py`, `_scan`:** the route's scan record gains `"relax_stop_reason": scan.diagnostics.get("relax_stop_reason")`, right after `"error"`. Nothing else in the record changes.
   - **No other `src/` edit:** no CLI flag, no default, no limit, no version bump.

1. **The tool and its test, committed before any host job.** Their commit's sha is `<tools>` in `PROOF.md`. From then on they are frozen for this slice.
   - **`research/cores/v0.7.0/tools/measure_r28.py`:**
     - `--item ni-reach`, `--item rh-reach` and `--item ru-band` each run one measurement (items 3 and 4);
     - `--report` writes the report (item 6);
     - any other argument exits 2.
   - **`tests/unit/test_measure_r28.py`** (item 7).
   - **The tool reads, and never edits,** `run_metal.py` (loaded by file path with `compile` and `exec`, no bytecode, for `PRE_V070_SNAPSHOT`, `_xtb_version_line` and `_call`) and `band_guess.py` (run as a subprocess).
   - **Driver behaviour, every item:**
     - **Refusal.** If `<m><item>/run.json` exists, whatever its status, print `MEASURE <item> REFUSED reason=exists` and exit 2, before any calculator is built.
     - **Input check** (item 2), before anything is written. A failure prints `MEASURE <item> INPUT reason=<…>` and exits 4. Nothing is written, and it is not an attempt.
     - **Record first.** `run.json` is written with `status: "started"` before the calculator runs, then rewritten with `status: "finished"` and the result.
     - **The `run.json` header:**
       - `item`, `command` (`["python", "research/cores/v0.7.0/tools/measure_r28.py", "--item", "<item>"]`), `status`;
       - `inputs` (each input's repo-relative path and sha256), `source_run` (`<runs><rxn>/H/run.json` and its sha256);
       - `head` (`git rev-parse HEAD`), `xtb_version` (`run_metal._xtb_version_line()`), `eta_tsopt_version`;
       - `blobs`: `git hash-object` of `band_guess.py`, `run_metal.py`, `src/eta_tsopt/cli.py`, `src/eta_tsopt/router/universal.py` and `src/eta_tsopt/scan/bisection.py` at run time;
       - `changed` (item 3 or 4's one change, with TJ's words);
       - `electronic_state` (charge and multiplicity from the source `run.json`).
     - **Exit codes:** 0 when the measurement finished and was recorded, whatever it found; 1 on an uncaught calculator or coordinate error (still recorded, with the scrubbed error text); 2 refused or a bad argument; 4 the input check failed.
     - **The `MEASURE` line** on stdout: `MEASURE <item> <key>=<value> …` with item 3's or 4's summary fields, in a fixed order.
     - **No committed file holds an absolute or home path.** Every error text and every file the tool writes has `str(Path.home())` replaced by `~` (slice 34's ruling 3). The route's `result.json` is rewritten after `cli._write_result` with that replacement and no other change.

2. **Input check** (each failure is `INPUT reason=<…>`, exit 4):
   - the inputs' sha256 equal these literals (`reason=sha256:<path>`):
     - `runs/ni_oa_arcl/H/band/guess.xyz` `a102007089087f3918fa08d878366e5fe072fb52d520c8dccd1bb3793b9ca590`, `r_relaxed.xyz` `8d1b8034d1da1d8b82295d1ae7e25965342f6b55d6959ebb8becf89ea057edf6`, `p_relaxed.xyz` `723bda52834da34181dda7957428d4ce7c729c8065376938fc3c680d284fd5f9`, `run.json` `fae01bf08ce3f2fed8ece1c3afbaba6380bb35758b2dbfb5d9ba41a3157cec85`;
     - `runs/rh_52_re/H/band/guess.xyz` `97aed32ab6835034b7bcd41c494cb13f153a3167d7c31e02a1c9279fb98fa15e`, `r_relaxed.xyz` `9835610a88dc5360615a1ddb9d5094011107e4d013d6f9ce74fc7fde63d2f11c`, `p_relaxed.xyz` `072e1118f11d7a05f697926e42141b42a556c4b1810b2e56b3026cda5d1484e3`, `run.json` `67c878ddbee53e5b9dc8bd29cf1e5c66b1ac695aaa68caf20560c6f83ecabf43`;
     - `tests/data/metal/ru_ins_ch3/H/r_run.xyz` `69db01084896014f4122786a2d1697975351dfbe65baf128492f3c030aed4cd5`, `p_run.xyz` `3d4aa267c9fe9c23f6db5036f839ec16fc64ad75131a021d55008cc80971db22`, `runs/ru_ins_ch3/H/run.json` `a7bd058ffc4550233b0b5645796bdc45992baedf2631ed7c675a42e20217aa33`;
   - the source `run.json`'s `route_command` (Ni, Rh) or `band_command` (Ru) is the one item 3 or 4 rewrites, and it names those input files (`reason=command`);
   - the priors snapshot resolves and matches (`snapshot_file(PRE_V070_SNAPSHOT)`, as `run_metal.py` resolves it; `reason=snapshot:<error>`), for Ni and Rh;
   - the xtb binary answers `--version` (`reason=xtb:<error>`).

3. **`ni-reach` and `rh-reach` (one GFN2 host job each).**
   - **The one change:** `scanner_kwargs={"max_total_disp": 1.11}` for Ni and `{"max_total_disp": 2.56}` for Rh, module literals `REACH = {"ni-reach": 1.11, "rh-reach": 2.56}`. `changed` records `{"setting": "UniversalTSRouter.scanner_kwargs.max_total_disp", "was": 0.85, "now": <value>, "why": "TJ, 'B: measure first' (relay row qitem-20261211152337-474bc02e): the route scan's reach extended to the run's |dq| (DIAGNOSIS2.md, Candidate changes)"}`.
   - **Everything else is attempt 2's.** The tool parses the source `run.json`'s `route_command[3:]` (from `route` on) with the CLI's own parser (`eta_tsopt.cli._parser()`), replaces only `--priors` with the resolved snapshot file (as `run_metal.py` does) and `--out` with `<m><item>/route`, and calls `eta_tsopt.cli._search(args)`. For that call only, `eta_tsopt.cli.UniversalTSRouter` is bound to `functools.partial(UniversalTSRouter, scanner_kwargs={"max_total_disp": <value>})`, and the original is restored in a `finally`. The guess and both ends are attempt 2's band outputs: **the band is not rerun**. `--no-cores`, `--no-stage`, the IRC check, `max_points` 60, every P-RFO, prober and Lanczos setting stay as attempt 2 ran them.
   - **The route's exit** is computed as `eta_tsopt.cli._route` computes it (converged, IRC verified, no `match` false) and recorded as `route_exit` (0 or 1). `result.json` and `ts.xyz` go to `<m><item>/route/` through `cli._write_result`.
   - **Recorded in `run.json`:** `route_exit`, `tier_used`, `method_used`, `converged`, `irc_verified`, `n_grad_calls`, `n_hess_calls`, `wall_s`, `stages` and `escalations` (from `diagnostics`), and `scan`, a copy of the route's scan record without `records` (`converged`, `stop_reason`, `n_records`, `bracket`, `best_displacement`, `best_energy_eh`, `settings`, `relax_stop_reason`, and `prfo.stop_reason`/`prfo.n_steps` when present).
   - **`refuted`**, DIAGNOSIS2's column applied mechanically: `false` iff the scan converged (a bracketed maximum) **and** its P-RFO's `stop_reason` is `converged`; otherwise `true`, with `refuted_by` naming the first that failed: `scan_no_bracket:<scan stop_reason>` or `scan_prfo:<prfo stop_reason>`. Whether the whole route then passed is recorded beside it (`route_exit`), not mixed into it.
   - **No spin check, no `verdict.json`, no PASS rule:** this is a measurement, not a gate run.
   - **The `MEASURE` line:** `MEASURE <item> reach=<value> scan=<stop_reason> bracket=<a>,<b> scan_prfo=<stop|none> refuted=<bool> route_exit=<0|1> tier=<tier_used> grad=<n> hess=<n> wall_s=<s>`.
   - **Bound:** one route each. Attempt 2's walls were 581 s (Ni) and 1172 s (Rh), plus the extra scan points; **expect ≈ 10–30 min each**.

4. **`ru-band` (one GFN2 host job).**
   - **The one change is the tool version:** `band_guess.py` as it stands at `<tools>` (slice 34's record fix, `8d10cd0`), which writes `band_error`, `band_failing_image`, `relax_error` and `band/failing_image.xyz`. `changed` records `{"setting": "band_guess.py", "was": "<blob at 3a3340e>", "now": "<blob now>", "why": "TJ, 'B: measure first': Ru's band rerun under the record fix (8d10cd0) to learn the cause; not a fix"}`.
   - **The command** is the source `run.json`'s `band_command` with only `--out` replaced by `<m>ru-band/band`, run through `run_metal._call` (the same interpreter and environment as the gate). Same ends, charge 1, multiplicity 1, same settings. **No route follows,** whether or not the band completes.
   - **Recorded in `run.json`:** `band_exit`, and from `band.json`: `failure`, `converged`, `n_grad_calls`, `band_error`, `band_failing_image`, `relax_error`, `relax_converged`, `image_energies_eh`, `wall_s`; and `failing_image_xyz` (whether `band/failing_image.xyz` exists).
   - **`cause_class`**, read mechanically from `band_error` against `src/eta_tsopt/calculators/xtb_cli.py:184-203`'s messages, first match by `in`: `"xtb timed out"` → `timeout`; `"cannot run "` → `launch`; `"xtb exited with"` → `exit_nonzero`; `"xtb wrote no"` → `no_file`; `"cannot parse xtb output"` → `unparsable`; `"xtb returned a non-finite value"` → `non_finite`; any other text → `other`; `band_error` null → `none`. The same is done for each `relax_error` end.
   - **`refuted`**, DIAGNOSIS2's column: `true` iff `cause_class` is `none` or `other` (the rerun did not name a candidate); `false` otherwise. A completed band (`band_error` null) is a result: the error did not recur.
   - **The `MEASURE` line:** `MEASURE ru-band failure=<failure|none> cause=<cause_class> image=<row|none> refuted=<bool> grad=<n> wall_s=<s>`.
   - **Bound:** one band. Attempt 2's band ran 818 s before it stopped; a band that runs to its 1000-iteration limit costs about 9 × 1000 gradients. **Expect ≈ 15–35 min.**

5. **The host jobs: three, one attempt each, one at a time,** after `<tools>`, from the project root, in the order `ni-reach`, `rh-reach`, `ru-band`. Each is run in the background (it outlasts a foreground shell call):
   ```sh
   LOG="$HOME/.hacf/ts-hacf/runs/v0.7.0/r28-<item>-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-r28-<item> --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/measure_r28.py --item <item> > "$LOG" 2>&1; echo "exit: $?" | tee -a "$LOG"
   ```
   - **`exit: 75`** (host busy) and **exit 4** (input check) are not attempts. On 75, run the same command again. On 4, stop and hand back with the reason; do not edit anything to make it pass.
   - **Any other exit** is that item's result and is recorded.
   - **The outcome rules are fixed now.** Every result, whatever `refuted` says, is recorded and goes to the lead. **Nothing is retried, tuned, resumed inside a run, deleted or edited after a result.** Never, without TJ: another reach, `max_points` or any other setting; a band rerun for Ni or Rh; a route after Ru's band; any Pt or Pd run.
   - **Resumable (usage is at 98%; TJ: "keep running and pause if the limit hits").** A resumed builder re-derives where it is from files, never from memory:
     1. `git log --oneline <Start>..HEAD` tells whether the Pt change and `<tools>` are committed.
     2. For each item in order: if `<m><item>/run.json` has `status: "finished"`, **that host job finished and is never rerun**; go to the next item.
     3. If `run.json` exists with `status: "started"`, find its log (`r28-<item>-*.log`) and the host job (`hacf-host.py job list`). If the job is still running, wait for it. If the log ends `exit: <n>`, the run ended: record what is there. If the job is gone with no `exit:` line (killed, host restart), **stop and hand back to the lead**; the lead decides whether that counts as the run. The builder never deletes `run.json` to rerun.
     4. If there is no `run.json`, the item has not started: run it (item 5's command).
     The tool's refusal (item 1) makes a rerun of a started item impossible by accident.

6. **The report: `measure_r28.py --report`** writes `<m>MEASURE_R28.md`.
   - **The generated block** sits between `<!-- BEGIN GENERATED: measure-r28 -->` and `<!-- END GENERATED: measure-r28 -->` and is byte-deterministic: one `MEASURE` line per item in item 5's order, or `MEASURE <item> missing` when its `run.json` is absent or not `finished`. **Exit** 0 when all three are present and finished, else 1. Text outside the block is kept byte for byte. A missing file starts as `# R28 measurements: Ni/Rh scan reach and Ru band rerun (not a gate attempt)` with the two markers.
   - **The reading,** written by the builder below the block, at most 60 lines, one `##` section per item (`## ni-reach`, `## rh-reach`, `## ru-band`) and `## For TJ`:
     - **Ni and Rh:** where the scan stopped and its bracket against the reach; whether its P-RFO converged; where the route ended (tier, `route_exit`, IRC); the line from DIAGNOSIS2's "refuted by" column and whether this run refutes it.
     - **Ru:** `failure`, `band_error`'s first line (scrubbed), the failing image's row and its energy against both ends, `cause_class`, and whether DIAGNOSIS2's Ru candidate is refuted; if the band completed, say so plainly.
     - **`## For TJ`:** at most 8 lines: the three results in plain words and the choice the lead puts to him (A: Pd only; a third attempt, which still needs a Pt waiver; C). It recommends nothing about counts, families or the PASS rule.
     - Every factual claim carries slice 19's tag, `[confidence: <high|medium|low>; source: <path>[:lines|#field] @ <sha>]`.

7. **Tests.**
   - **`tests/unit/test_bisection_scanner.py`** (Pt, item 0), beside `test_an_unconverged_relaxation_stops_the_scan`:
     - with `max_relax_steps=1`, A1 and A2 stop `relaxation_failed` and record `diagnostics["relax_stop_reason"] == "max_steps"`;
     - a relaxation that stops on `min_trust_radius` (a patched minimizer result) stops the scan `relaxation_failed` with `relax_stop_reason == "min_trust_radius"`;
     - a converged scan records `relax_stop_reason` as `None`, and the key is present;
     - a relaxation calculator error records `relax_stop_reason == "calculator_error"`, and `stop_reason` and `error` are as before.
   - **`tests/unit/test_router_wiring.py`:** `SCAN_FIELDS` gains `"relax_stop_reason"`, and nothing else in it changes. One new test: a route whose scan stops `relaxation_failed` carries `relax_stop_reason` in `diagnostics["scan"]`, equal to the scanner's.
   - **`tests/unit/test_measure_r28.py`,** with `no_network`, `guard_home` and `tmp_path`; no GFN2, the calculator a stub or a monkeypatched constructor:
     - `test_refuses_existing`: an existing `run.json` (started or finished) gives exit 2, stays byte-identical, and no calculator is built;
     - `test_input_check`: a changed input sha256, a source command naming another file, an unresolvable snapshot and an xtb that fails `--version` each give exit 4 with nothing written;
     - `test_router_gets_cli_args_plus_reach`: with `UniversalTSRouter` replaced by a spy, the keyword arguments the tool's run gives equal those `cli._search` gives for the same recorded command, plus exactly `scanner_kwargs={"max_total_disp": REACH[item]}`; `eta_tsopt.cli.UniversalTSRouter` is the original afterwards, also when the route raises; `REACH` is `{"ni-reach": 1.11, "rh-reach": 2.56}`;
     - `test_reach_refuted`: from given scan records, `refuted`/`refuted_by` for: bracketed + P-RFO converged (`false`); `displacement_limit` (`scan_no_bracket:displacement_limit`); `max_points`; `relaxation_failed`; bracketed + P-RFO `max_steps` (`scan_prfo:max_steps`);
     - `test_ru_band_command`: the band subprocess gets the source `band_command` with only `--out` changed, and no route is called;
     - `test_ru_cause_class`: each of `xtb_cli.py`'s six messages gives its class, other text gives `other`, null gives `none`; `refuted` follows item 4;
     - `test_home_scrubbed`: an error text and a `result.json` holding `str(Path.home())` are written with `~`;
     - `test_report_regenerates`: the block is byte-stable across two runs, text after it is kept, a missing item gives `MEASURE <item> missing` and exit 1;
     - `test_committed_runs`: each tracked `<m><item>/run.json` is `finished` and holds item 1's header and item 3's or 4's fields; no tracked file under `<m>` holds a home path; none matches `research/cores/v0.7.0/*/H/run.json`. With no run committed, it holds vacuously and its docstring says so.
   - **No new blob pin (R28 ruling 4).** `test_measure_r28.py` has no `FROZEN` tuple and no `git hash-object` check of another file. Provenance is in each `run.json` (`head` and `blobs`).

8. **Nothing else changes.** The slice adds or edits only:
   - `src/eta_tsopt/scan/bisection.py`, `src/eta_tsopt/router/universal.py` (item 0);
   - `tests/unit/test_bisection_scanner.py`, `tests/unit/test_router_wiring.py` (item 7);
   - `research/cores/v0.7.0/tools/measure_r28.py`, `tests/unit/test_measure_r28.py`;
   - everything under `<m>`;
   - this slice's `PROGRESS.md`, `PROOF.md` and `proof/` files, the generated mission `PROGRESS.md` table, and the ledger (`spec/compiled/architecture.yml`, through the audit's scripts only).
   - **The pins, all found by R28** (every path above against `tests/` and `research/cores/v0.7.0/tools/`: path literals, `FROZEN` and `SLICE_34` tuples, blob ids, sha256 and exact key sets):
     - **one exact set to edit:** `tests/unit/test_router_wiring.py` `SCAN_FIELDS` (`:54-69`), asserted with `==` at `:172`; item 7 adds the key;
     - **subset checks, no edit:** `test_bisection_scanner.py` `DIAGNOSTIC_KEYS` (`<=` only, `:347-536`), `test_measure_2r.py:281` (`>=`);
     - **a count, kept by layout:** `test_snapshot_local.py:89` (five `*/H/run.json`); `<m>` has no `H/` level;
     - **no blob, hash or path pin** on any file this slice touches. The `FROZEN`/`SLICE_34` tuples in `test_measure_2r.py` and `test_measure_r14`–`r23.py` pin only tools and tests this slice does not edit (`band_guess.py` and `run_metal.py` are read and run, never edited).

## 3. Implementation Plan (Task List)

- [x] Record HEAD as `<Start>`. Read DIAGNOSIS2.md (ni, rh, ru sections and "Candidate changes"), mission §2.4 R28, `src/eta_tsopt/cli.py` (`_parser`, `_search`, `_route`, `_write_result`), `run_metal.py`, `band_guess.py`.
- [x] Item 0 and its tests (item 7, first two bullets). `uv run pytest tests/unit/test_bisection_scanner.py tests/unit/test_router_wiring.py` (not a host job). Commit the four files by explicit path.
- [x] Write `measure_r28.py` and `test_measure_r28.py`; ruff, mypy if the oracle covers them, and `uv run pytest tests/unit/test_measure_r28.py`. Commit both by explicit path: that sha is `<tools>`.
- [x] Run the three host jobs one at a time (item 5), in the background, checking each log's `exit:` line. After each finished item, commit `<m><item>/` by explicit path, so a pause loses nothing.
- [x] `measure_r28.py --report`, then write the reading (item 6). Commit `MEASURE_R28.md`.
- [x] Run the proof contract's checks, then the oracle once as a host job, log in `$HOME/.hacf/ts-hacf/runs/v0.7.0/`.
- [ ] Hand back to the lead: the shas, the three `MEASURE` lines and `## For TJ` verbatim.

## 4. The Negative Space (Constraints)

- **DO NOT** run more than the three host jobs of item 5 and the oracle: no Pt run, no Pd run, no band for Ni or Rh, no route after Ru's band, no retry, no second reach, no prototype run even in a scratch directory.
- **DO NOT** change any setting but item 3's `max_total_disp` (Ni, Rh) and item 4's tool version (Ru): not `max_points`, `max_relax_steps`, any P-RFO, prober, Lanczos, IRC or band setting, the priors, charge, multiplicity, xtb binary or thread count.
- **DO NOT** change a default, limit, CLI flag or the version in `src/`; item 0 adds a record key and nothing else.
- **DO NOT** edit `run_metal.py`, `band_guess.py`, `gate_report.py`, any other tool, any `test_measure*.py` but the new one, any fixture, anything under `<runs>`, `GATE.md`, `GATE2*.md`, `DIAGNOSIS.md` or `DIAGNOSIS2.md`.
- **DO NOT** change a gate rule, the PASS rule, a count or a family, or start a gate attempt or a panel.
- **DO NOT** add a `FROZEN` tuple or any blob or hash pin on another file (R28 ruling 4).
- **DO NOT** delete or edit a run directory under `<m>` once written, or rerun an item whose `run.json` exists.
- **DO NOT** write an absolute or home path into any committed file.
- **DO NOT** read third-party code before its licence is read and found safe (TS rule 9), or anything the clean room forbids (TS rule 1).
- **DO NOT** stage `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/` or `spec/archive/`.

## Proof contract

- [x] `git diff --name-only <Start>..HEAD` lists only item 8's files.
- [x] `git diff --exit-code <Start> -- research/cores/v0.7.0/runs/ research/cores/v0.7.0/GATE.md research/cores/v0.7.0/GATE2.md research/cores/v0.7.0/GATE2_LIMITS.md research/cores/v0.7.0/GATE2_READING.md research/cores/v0.7.0/DIAGNOSIS.md research/cores/v0.7.0/DIAGNOSIS2.md research/cores/v0.7.0/tools/run_metal.py research/cores/v0.7.0/tools/band_guess.py research/cores/v0.7.0/tools/gate_report.py tests/data/; echo $?` prints 0.
- [x] `git diff <Start>..HEAD -- src/` shows only item 0's additions; `git diff <Start>..HEAD -- tests/unit/test_router_wiring.py` shows only the `SCAN_FIELDS` key and the new test.
- [x] The host job history since `<Start>` shows exactly `ts-v070-r28-ni-reach`, `ts-v070-r28-rh-reach`, `ts-v070-r28-ru-band` (each once, `exit: 75` retries aside) and the oracle; each log ends `exit: <n>`.
- [x] Each `<m><item>/run.json` is `finished` (or recorded as item 5 step 3 says), with item 1's header; Ni's and Rh's `changed.now` are 1.11 and 2.56, and their route `scan.settings.max_total_disp` equals it; every other key in their `scan.settings` equals attempt 2's (`<runs><rxn>/H/route/result.json`), compared by a scratch script whose sha256 is in `PROOF.md`.
- [x] `measure_r28.py --report` exits 0 and regenerates the block byte-identical; the reading has the four sections and is at most 60 lines.
- [x] `grep -rnE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' research/cores/v0.7.0/measure-r28 research/cores/v0.7.0/tools/measure_r28.py; echo $?` prints only `1`.
- [x] `uv run pytest tests/unit/test_bisection_scanner.py tests/unit/test_router_wiring.py tests/unit/test_measure_r28.py tests/unit/test_snapshot_local.py` exits 0, and `PROOF.md` names item 7's new tests.
- [x] `PROOF.md` has the licence log (no third-party code is expected) and each scratch script's name and sha256.
- [x] The slice oracle exits 0.
- **The audit verdict is on whether the three measurements were run as specified, recorded faithfully and read against DIAGNOSIS2's column, and the Pt change records the stop reason and nothing more; not on whether the chemistry passes.**

## Source material

- Mission §2.4 R28 (TJ's answer and the rows), R25–R27; §5.8, §5.12.
- `research/cores/v0.7.0/DIAGNOSIS2.md` (slice 34, audited PASS at `4f64bd7`): ni, ptir, rh, ru and "Candidate changes".
- Slice 34's record fix: `research/cores/v0.7.0/tools/band_guess.py` at `8d10cd0`.
- Precedent: slices 21 and 22 (measure roots), 31 (driver behaviour, refusal, record first, host job form), 33 (the gate's host job environment).
- Code: `src/eta_tsopt/cli.py` (`_parser`, `_search`, `_route`, `_write_result`), `src/eta_tsopt/router/universal.py:240-300`, `:733-770`, `src/eta_tsopt/scan/bisection.py:96-145`, `:418-468`, `:484-535`, `src/eta_tsopt/opt/minimize.py:42-50`, `src/eta_tsopt/calculators/xtb_cli.py:184-203`.
- TJ's decision: relay row `qitem-20261211152337-474bc02e` (answering `qitem-20261211105729-70f76ad12c8a9e11`); lead's stage row `qitem-20261211152414-104a4615`.

## Intent visual

N/A (non-visual slice; the report is Markdown).

## Status

- compiled (R28)

## Dependencies

- OPR.0.7.0.34 (34-phase-g2-diagnosis): DIAGNOSIS2.md's candidates and `band_guess.py`'s record fix. Slices 12–17 stay blocked behind a passing gate (mission §5.12); this slice does not open them.
