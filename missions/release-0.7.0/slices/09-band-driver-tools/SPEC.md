---
id: OPR.0.7.0.9
slice: 09-band-driver-tools
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Write band_guess.py (GFN2-relaxed run end points, IDPP and CI-NEB at find_ts_b1's defaults, the climbing image as the guess), run_metal.py (one recorded run per directory, band then route on the pre-v0.7.0 priors snapshot, judged by a PASS rule fixed in advance and refusing any existing run directory), spin_check.py run inside every Ni run, and check_heldout.py's rerun mode, all proven on LEPS, the surrogate or a patched subprocess with no GFN2."
depends_on: [OPR.0.7.0.6, OPR.0.7.0.8, OPR.0.7.0.18]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [research/cores/v0.7.0/tools/band_guess.py, research/cores/v0.7.0/tools/run_metal.py, research/cores/v0.7.0/tools/spin_check.py, research/cores/v0.7.0/tools/check_heldout.py, tests/unit/test_band_guess.py, tests/unit/test_heldout.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Band, run-driver and spin tools

## Intent

Write the three research tools every v0.7.0 metal run goes through, plus the held-out rerun that slice 08 deferred here:
- `band_guess.py` relaxes the run end points with GFN2 and builds the CI-NEB guess;
- `run_metal.py` records and drives one run (band, then `route`), judges it by a rule fixed now and prints one `RUN` line;
- `spin_check.py` gives the Ni singlet/triplet single points.

Everything is proven on LEPS and the core surrogate. **No GFN2 is run in this slice**; Phase G (slice 10) is the first GFN2 use.

Mission `release-0.7.0` §5.8, §5.10, §5.12, §5.16 step 5; findings F3, F10, F16, F25; ADR-0063, ADR-0064. Replan R1, batch 2.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every command line, output file, field and verdict rule below is fixed in mission §5.8 and §5.12. The package pieces exist and were read at `ae413b5`:
  - `GeodesicMinimizer` (`opt/minimize.py:216`);
  - `idpp_seed`, `ClimbingImageNEB` and `find_ts_b1` (`opt/neb_idpp.py:527`, `:696`, `:985`). The guess is the image `find_ts_b1` hands its P-RFO: the climbing image, else the highest interior image;
  - `route`'s `--guess`, `--charge`, `--mult`, `--no-cores`, `--no-stage` (`cli.py:237-253`), and `route --priors` from slice 06;
  - `result.json`'s `converged`, `irc_verified`, `diagnostics.irc.irc_reaction_match` and `diagnostics.irc.n_below_cutoff` (`router/universal.py:660-667`).
- Two rulings by resolve, both mechanical:
  - (a) `run_metal.py` **refuses a run directory that already holds a `run.json`**. That is how "one attempt each, no retry" (§5.12) is enforced rather than trusted.
  - (b) `spin_check.py` runs **inside `run_metal.py` for every Ni run**, gate, panel and held-out alike, so F16's Ni spin rule is one verdict rule, not a gate-only step. The table in mission §5.10 marks the rule on `ni_oa_arcl`; applying it to every Ni run is the stricter reading, and it costs three single points per run.
- R7 (the lead's rulings, mid-build, mechanical): item 7 (the slice 08 stub test), S1–S4 (items 4, 1(d), 3 and 2), and the addendum's wall-clock comparison, relax settings and LEPS charge (items 1(e), 1(a), 6). S4 rejects recording the default-root form for a run made elsewhere: `run.json` records what ran.
- Below 10: the band on a 30–90-atom TM complex is measured only in Phase G. That is a measurement, not a question.

## Mini-requirements

1. **`research/cores/v0.7.0/tools/band_guess.py --reactant R --product P --calc <name> --charge Q --mult M --out DIR`:**
   - **Interface.** `--calc` takes a name from `eta_tsopt.cli.CALCULATORS`. The work is a function, `run_band(reactant, product, calculator, charge, mult, out)`, which the CLI calls and the tests call directly with LEPS (`calculators/analytical.py:124`, 3 atoms) or the core surrogate (`tests/unit/core_surrogate.py`).
   - **(a) Relax.** Relax each end point with `GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL)` (`coords/geodesic.py`, `opt/minimize.py`), every other argument at its class default. **(R7, addendum b)** The class has no default coordinates or `fmax`; this is exactly how the package relaxes toward a minimum itself, in the router's IRC (`router/universal.py:623`) and in `find_ts_b1`'s IRC (`irc_fmax=FMAX_PHYSICAL`). No step, call or wall cap is added (F10). A relax that does not converge is recorded in `relax_converged` and is not a stop. Write `DIR/r_relaxed.xyz` and `DIR/p_relaxed.xyz`.
   - **(b) Band.** Run `idpp_seed`, then `ClimbingImageNEB()`, at `find_ts_b1`'s defaults, between the relaxed end points.
   - **(c) Outputs.** Write `DIR/guess.xyz` (the climbing image, else the highest interior image) and `DIR/band.json` with:
     - `relax_converged` (`{"r": b, "p": b}`), `converged` and `n_grad_calls`;
     - `wall_s`, `image_energies_eh` and `charge`/`multiplicity`;
     - `run_diff`: the bonds and keys from `diff_reactant_product` on the relaxed pair;
     - `failure` (`null` or the reason).
   - **(d) Stops.** Each writes `band.json` with its `failure` and exits 1:
     - relaxed R and P with equal covalent graphs → `failure: "endpoints_same_graph"`, no band;
     - a relaxed run diff with no `@<M>` token on a metal fixture → `failure: "no_context"`;
     - **(R7, S2)** an `eta_tsopt.errors.CalculatorError` (any subclass) raised during the relax or the CI-NEB → `failure: "calculator_error"`, and no `guess.xyz`. `run_metal.py` then runs no route.
   - **(e) Hygiene.** Deterministic for a deterministic calculator: **(R7, addendum a)** every output file is byte-identical between two runs except `band.json`'s `wall_s`, a measurement; `band.json` is identical once `wall_s` is removed. Repo-relative paths in every file. No gradient cap of any kind (F10).

   `run_metal.py` always passes `xtb`.
2. **`research/cores/v0.7.0/tools/run_metal.py (--rxn RXN --sub SUB [--sub SUB …] | --heldout FAMILY) [--root DIR]`:**
   - **Paths.** For each run: the fixture is `tests/data/metal/<rxn>/<sub>/` or `tests/data/heldout/<family>/`. The run dir is `<root>/<rxn>/<sub>/` or `<root>/heldout/<family>/`, with `<root>` defaulting to `research/cores/v0.7.0`. Subs run serially, in the order given.
   - **Refusal (ruling a).** If the run dir already holds `run.json`, print `RUN <id> verdict=REFUSED reason=exists` and exit 2 before running anything.
   - **`run.json`, written first:**
     - the rxn, sub or family, the fixture paths, and `charge` and `multiplicity` with their reason, copied from the fixture's `fixture.json` (never defaulted);
     - `snapshot`: `research/priors/snapshots/<PRE_V070_SNAPSHOT>.json`, with `PRE_V070_SNAPSHOT = "688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad"`;
     - `root` (see "Recorded paths" below);
     - `driver_command` (this invocation, as run), `band_command` and `route_command`;
     - `eta_tsopt_version`, and the `xtb --version` line read from `ETA_TSOPT_XTB`;
     - for Ni, `spin_points: [1, 3]`.
   - **Recorded paths (R7, S4).** `run.json` records the commands that were actually run, and never an absolute or home path. "Inside the repo" means the resolved `--root` lies under the repository root (the default always does).
     - **Root inside the repo:** every path is its true repo-relative path, and `"root"` is the repo-relative root (`"research/cores/v0.7.0"` by default). The subprocesses run from the repository root on exactly these paths, so a default-root `route_command` carries `--out research/cores/v0.7.0/<rxn>/<sub>/route` (slice 12's `derive --run`).
     - **Root outside the repo** (for example `check_heldout.py rerun --work <tmp>`): every path under the root is written with the literal prefix `<root>/` (`<root>/heldout/ni/band/guess.xyz`), and `"root": "external"`. Fixture and snapshot paths stay repo-relative. The subprocesses run on the real paths; only the record substitutes `<root>`.
     - **`driver_command`:** no `--root` for the default; `--root <repo-relative root>` for another root inside the repo; `--root <root>` for an external one.
   - **Band.** Run `band_guess.py` into `<run dir>/band/`.
   - **Route.** Unless the band failed, run `python -m eta_tsopt route --guess <run>/band/guess.xyz --reactant <run>/band/r_relaxed.xyz --product <run>/band/p_relaxed.xyz --calc xtb --charge Q --mult M --priors <snapshot> --no-cores --no-stage --out <run>/route`. Subprocesses use `sys.executable` and the caller's environment. There is no `--max-grad-calls`.
   - **Ni (ruling b).** Run `spin_check.py --run-dir <run>`.
   - **`verdict.json`:** `verdict`, `reason`, and the `RUN` fields.
   - **Wall-clock fields (R7, addendum a).** The only ones are `band.json`'s `wall_s` and `band_wall_s`/`route_wall_s` in `verdict.json` and the `RUN` line; they are measurements, never compared. `run.json` and `spin.json` carry no wall-clock or date field. Every other field is a deterministic function of the inputs and the calculator's results; no test asserts byte-identity of `verdict.json`, and the rerun (item 5) compares only the verdict and `route/ts.xyz`.
   - **`RUN` line:** `RUN <id> verdict=<PASS|FAIL> reason=<…> band_converged=<b> band_grad=<n> band_wall_s=<s> route_exit=<e> route_grad=<n> route_hess=<n> route_wall_s=<s> tiers=<…> run_diff=<keys>`. Exit 0 iff every run was judged; a FAIL verdict is not an error exit.
3. **The PASS rule (mission §5.8, fixed now).** PASS iff:
   - the band's `failure` is `null`;
   - route exited 0;
   - `result.json` has `converged` true, `irc_verified` true, `diagnostics.irc.irc_reaction_match` true and `diagnostics.irc.n_below_cutoff == 1`;
   - for Ni, every `SPIN` line is `lower=1`.

   Otherwise FAIL, with the first failing reason, in this order:
   - `band:exit_<code>` **(R7, S3)**: `band_guess.py` exited, with any code, without writing `band.json`. No route runs;
   - `band:<failure>`: `band.json`'s `failure` is not `null`. No route runs;
   - `route_exit_<e>`, `not_converged`, `irc_not_verified`, `reaction_mismatch`, `n_below_cutoff_<n>`, `spin_state`.
4. **`research/cores/v0.7.0/tools/spin_check.py --run-dir DIR [--calc <name>]`:** `--calc` defaults to `xtb`. The tests pass a test calculator through a function interface, as for `run_band`.
   - It computes GFN2 single points at multiplicity 1 and 3, at the run's own charge, on `band/r_relaxed.xyz`, `band/p_relaxed.xyz` and `route/ts.xyz` (when present).
   - It prints `SPIN <file> e1=<Eh> e3=<Eh> lower=<1|3>` per file and writes `DIR/spin.json`. **(R7, S1)** `lower=1` only if `e1 < e3` strictly; a tie gives `lower=3`, so a tied Ni run FAILs `spin_state`.
   - It refuses (exit 2) a run dir whose `run.json` lacks `spin_points: [1, 3]` (mission §6 "Spin").
5. **`check_heldout.py rerun --work W`** (the mode slice 08 left at exit 2):
   - **Runs.** For each own held-out (pd, ni, ptir, rh) with a committed `research/cores/v0.7.0/heldout/<family>/run.json`, run `run_metal.py --heldout <family> --root W`.
   - **Comparison.** Compare the result with the committed run: the verdict PASS, and the aligned RMSD of `route/ts.xyz` over all atoms ≤ 0.01 Å. Use `eta_tsopt.opt.irc.kabsch_rmsd`, the function `tools/check_cores.py` uses for `core_rmsd`.
   - **Output.** Print `HELDOUT rerun <family> verdict=<v> ts_rmsd=<r> ok|FAIL:<reason>`. A family with no committed run prints `HELDOUT rerun <family> FAIL:no_run`. Lines go to stdout in the order pd, ni, ptir, rh. Exit 0 iff every line is `ok`; otherwise exit 1. The slice 08 stub (exit 2, `rerun: not available until slice 09`) is gone.
6. **Tests: `tests/unit/test_band_guess.py`,** with `no_network` and `guard_home`, writing only to `tmp_path`, and no GFN2:
   - the band on LEPS writes all outputs; on a second run into another directory, `r_relaxed.xyz`, `p_relaxed.xyz` and `guess.xyz` are byte-identical and `band.json` is equal as parsed JSON after `wall_s` is dropped from both; `guess.xyz` is the band's highest interior image;
   - `endpoints_same_graph`, `no_context` and `calculator_error` (a test calculator that raises `CalculatorRunError`) stop with exit 1;
   - `run_metal.py` with a patched `subprocess.run`:
     - its `run.json` fields, with `"root": "research/cores/v0.7.0"` and repo-relative commands for the default root;
     - an external root (`--root <tmp_path>`, `test_run_metal_external_root`): `"root": "external"`, every path under it recorded as `<root>/…`, `driver_command` ending in `--root <root>`, and neither `tmp_path`'s text nor any string value starting with `/` anywhere in `run.json`;
     - its route command, which has `--priors <snapshot>` and no `--max-grad-calls`;
     - the refusal of an existing run dir;
     - the PASS rule against one synthetic `result.json` per reason, including `band:exit_<code>` (no `band.json` written) and `band:calculator_error`, neither of which runs a route;
   - `spin_check.py` on LEPS at **charge +1 (R7, addendum c)**, since LEPS's three H atoms with charge 0 have an odd electron count and allow neither multiplicity 1 nor 3; the test's `run.json` states `charge: 1` and `spin_points: [1, 3]`; its refusal, and a tie (`e1 == e3`, through a test calculator) giving `lower=3`;
   - the rerun mode, with `run_metal.py` patched: `ok` and `FAIL:no_run`.
7. **(R7, Q1) The slice 08 stub test.** In `tests/unit/test_heldout.py::test_check_heldout_all_ok`, **replace** the last two lines
   ```python
   assert tool.main(["rerun", "--work", str(tmp_path)]) == 2
   assert "rerun: not available until slice 09" in capsys.readouterr().err
   ```
   with an assertion on the real repository, where no `research/cores/v0.7.0/heldout/<family>/run.json` is committed yet:
   ```python
   assert tool.main(["rerun", "--work", str(tmp_path)]) == 1
   assert capsys.readouterr().out.splitlines() == [
       f"HELDOUT rerun {family} FAIL:no_run" for family in ("pd", "ni", "ptir", "rh")
   ]
   ```
   No other line of `test_heldout.py` changes.

## 3. Implementation Plan (Task List)

- [x] Read `opt/minimize.py` (`GeodesicMinimizer`), `opt/neb_idpp.py` (`idpp_seed`, `ClimbingImageNEB`, `find_ts_b1`'s image choice), `cli.py` `route`, `opt/irc.py` (`kabsch_rmsd`), `tools/check_cores.py` (the rerun's env handling), slice 08's `tests/data/metal/` layout and `fixture.json`, and slice 06's `route --priors`.
- [x] Write `band_guess.py`, `spin_check.py`, `run_metal.py`, then `check_heldout.py rerun`.
- [x] Write `test_band_guess.py` and item 7's edit to `test_heldout.py`. Run them, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** run GFN2 or any host job in this slice; the tests use LEPS, the surrogate or a patched `subprocess.run`.
- **DO NOT** pass `--max-grad-calls` or add any gradient, step or wall cap (F10). **DO NOT** change a `GeodesicMinimizer`, IDPP, CI-NEB or P-RFO default.
- **DO NOT** let `run_metal.py` overwrite, resume or retry a run directory.
- **DO NOT** default a charge or multiplicity. Both come from `fixture.json`.
- **DO NOT** run a multiplicity that `run.json` does not state.
- **DO NOT** write an absolute or home path into any output file.
- **DO NOT** edit `src/`. **DO NOT** edit `tools/check_cores.py`: import from it.

## Proof contract

- [ ] `tests/unit/test_band_guess.py::test_band_outputs_deterministic` PASSED (three files byte-identical, `band.json` equal without `wall_s`).
- [ ] `::test_band_stops_same_graph` and `::test_band_stops_no_context` PASSED.
- [ ] `::test_run_metal_record_and_command` PASSED. `run.json` carries every field of item 2. The route command holds `--priors research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json`, `--no-cores` and `--no-stage`, and no `--max-grad-calls`.
- [ ] `::test_run_metal_refuses_existing` PASSED (exit 2, nothing run).
- [ ] `::test_pass_rule` PASSED: one case per FAIL reason of item 3, and one PASS.
- [ ] `::test_spin_check` PASSED (LEPS at charge +1: lines, `spin.json`, the tie giving `lower=3`, the refusal without `spin_points`).
- [ ] `::test_heldout_rerun_mode` PASSED (`ok` with RMSD 0, and `FAIL:no_run`).
- [ ] `::test_run_metal_external_root` PASSED (`"root": "external"`, `<root>/…` paths, no absolute path; item 6).
- [ ] `tests/unit/test_heldout.py::test_check_heldout_all_ok` PASSED with item 7's edit, and `git diff <start> -- tests/unit/test_heldout.py` shows only those two lines replaced.
- [ ] `git diff --exit-code <start> -- src/ tools/` exits 0.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `research/cores/v0.7.0/tools/{band_guess,run_metal,spin_check,check_heldout}.py`, `tests/unit/test_band_guess.py`, `tests/unit/test_heldout.py` and this slice's spec and proof files.

## Source material

- Mission §5.1 (`PRE_V070_SNAPSHOT`), §5.8, §5.10 (charge and multiplicity per type), §5.12 (one attempt, the Ni spin rule), §5.16 step 5, §6 (Tuning, Spin, Files).
- Red team pass 2: F3, F10, F16, F25.
- Lore: ADR-0063, ADR-0064.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R1, batch 2)
- replanned (R5): depends on slice 18, which changes `tools/check_cores.py`'s `derive`, `check` and `rerun` rules; nothing else in this slice changes.
- replanned (R7, mid-build, spec-only): item 7 replaces slice 08's rerun-stub assertion in `tests/unit/test_heldout.py` (now in `hacf_touches`); item 5 states exit 1; S1 strict spin `lower` (item 4), S2 `calculator_error` (item 1(d)), S3 `band:exit_<code>` (item 3), S4 recorded paths and `root` under any `--root` (item 2); addendum: (a) wall-clock fields and the determinism comparison (items 1(e), 2, 6), (b) the relax's coordinates and `fmax` (item 1(a)), (c) the LEPS spin test at charge +1 (item 6); item 6 and the proof contract gain the matching tests.

## Dependencies

- OPR.0.7.0.6 (06-priors-snapshot-pin): `route --priors` and the committed `PRE_V070_SNAPSHOT` file.
- OPR.0.7.0.8 (08-metal-fixtures-heldouts): the fixture layout, `fixture.json` and `check_heldout.py`.
- OPR.0.7.0.18 (18-derive-rerun-tokens): the final `tools/check_cores.py` this slice reads and imports from. `run_metal.py`'s recorded `route_command` already meets its rules: one `--priors <snapshot path>` and one `--out <run dir>/route`, repo-relative.
