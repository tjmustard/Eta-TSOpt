---
id: OPR.0.7.0.26
slice: 26-own-ts-replacements
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-09 against scaffold (hyper_scope slice create)"
created: "2026-12-09"
intent: "Replace the three shipped lit priors from restricted sources (the two Kubelka SN2 C-Cl values, CC-BY-NC-ND, and the PNAS Diels-Alder C-C value, no stated licence) with TS-computed computed_ts values, one bond length measured on one IRC-verified GFN2 transition state that TS found itself (one SN2 host job on the committed fixture reading the pre-v0.7.0 snapshot, and the DA value from TS's own v0.6.0 core run), each re-checked by check_priors and flagged by its source records so the commercial filter still drops it, with every run limit named, no gate change and no Phase G work."
depends_on: [OPR.0.7.0.25, OPR.0.7.0.6, OPR.0.7.0.23]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/schema.py, src/eta_tsopt/library/sources.py, src/eta_tsopt/library/tools.py, tools/check_priors.py, src/eta_tsopt/library/data/motif_priors.json, src/eta_tsopt/library/data/sources.json, src/eta_tsopt/library/data/conserved_cores.json, "research/priors/own/**", tests/unit/test_computed_ts.py, tests/unit/test_motif_schema.py, tests/unit/test_shipped_priors.py, tests/unit/test_sources.py, SOURCES.md]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0068]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: TS-computed values replace the Kubelka and PNAS cited values: the `computed_ts` scheme, one SN2 GFN2 run, the DA value from TS's own core run (R15)

## Intent

TJ, D3 verbatim (advisor row `qitem-20261209164642-2cccc6d3`): **"C: A + redo Kubelka"**. That is: NC facts are only start constraints for TS's own runs; the shipped value is TS's own, still flagged; and the two Kubelka values are redone that way. The advisor's DO 2, verbatim: **"Redo the 2 Kubelka values (10.1021/acs.jpca.6b12240, SN2 C–Cl) as TS-computed values. The PNAS 10.1073/pnas.1209316109 Diels–Alder value has no stated licence: handle it the same way (treat it as unknown = not safe) and say so on your row."**

Today three shipped `lit` priors carry restricted numbers:

| key | value | source |
|---|---|---|
| `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` | 2.351 | Kubelka 2017, CC-BY-NC-ND |
| `C_sp3_cn4--forming:acyclic--Cl_none_cn0` | 2.351 | Kubelka 2017, CC-BY-NC-ND |
| `C_sp2_cn3--forming:ring6--C_sp2_cn3` | 2.27 | Black 2012 (PNAS), no licence stated |

This slice replaces each with a **TS-computed** value: one bond length measured on one GFN2-xTB transition state that TS found and IRC-verified itself. The new provenance scheme is `computed_ts`.
- **SN2 (Kubelka): one new host job.** `route` on the committed `sn2_cl_ch3cl` fixture reads the pre-v0.7.0 snapshot, so its Tier 1.5 seeds include Kubelka's numbers as start constraints (D3-A).
- **DA (PNAS): no new run.** TS's own v0.6.0 DA core run (`research/cores/v0.6.0/diels_alder_c6_4plus2_v1/`, IRC-verified, Tier 1.5) read the same snapshot, so its start was steered by the PNAS number. Its `ts.xyz` gives the value.

Each new entry carries `source` records (slice 25) flagging what steered it, so `--commercial` still drops all three, and `SOURCES.md` says in plain words what was done. **No cited restricted number stays in the shipped tables.**

Mission `release-0.7.0` §2.4 R15, §5.21, §6 (the limits rule); slice 25.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The DA value is measured** (resolver's throwaway prototype at `11c7407`, through the package's own `diff_reactant_product` on `tests/data/diels_alder/{reactant,product_nearest}.xyz`): the forming key `C_sp2_cn3--forming:ring6--C_sp2_cn3` is atoms (0, 5) and (3, 4). On the committed `ts.xyz` (sha256 `76cd1b26…7eb9`, the core record's `ts_sha256`) they are **2.314871** and **2.315259 Å**, median **2.315065**. The builder's tool recomputes them; these figures are prototype figures.
- **The SN2 keys are measured** the same way on `tests/data/sn2_cl_ch3cl/{reactant,product}.xyz`: forming `C_sp3_cn4--forming:acyclic--Cl_none_cn0` is atoms (0, 5); breaking `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` is atoms (0, 1). Both equal the shipped Kubelka keys.
- **Every limit the SN2 run can use is named** in item 4's table. It was traced from `cli.py` through `router/universal.py` into each optimiser at `11c7407`, with file:line for every value.
- **Read:** `schema.py` (`:36-45`, `:230-297`, `:409-440`), `tools.py` `SCHEME_FLOORS` (`:62-65`), `tools/check_priors.py` (`:39-45`, `:107-160`; the summary line `test_check_priors_tool` asserts), `tools/check_cores.py` (`:199-210`, `_verdict_failure`, the verification rule), `cli.py` (`:126-129`: `route --out` writes `ts.xyz` and `result.json`; `:342`: `--out` must be new or empty), `router/universal.py:312-317,638` (priors are read only by Tier 1.5, so the DA hard gate's Tier 1 path does not read this table), `tests/unit/test_shipped_priors.py`, `test_tier15_seed.py` (it reads the synthetic test table, not the shipped one).
- **Below 10:** the SN2 run's outcome is unknown until it runs. Gas-phase Cl⁻ + CH₃Cl is a small, closed-shell organic SN2, so a verified TS is likely, not certain. A failure is recorded, never retried, and the two keys become gaps (item 5); the hand-back says so.

## Mini-requirements

**Words used below:**
- **`<snap>`:** `research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json` (`PRE_V070_SNAPSHOT`, the table the DA core run read).
- **`<sn2>`:** `research/priors/own/sn2_cl_ch3cl/`, the SN2 run's directory. **`<da>`:** `research/cores/v0.6.0/diels_alder_c6_4plus2_v1/`, never edited.
- **verified:** the four checks of `_verdict_failure` (`tools/check_cores.py:199-210`) on a `result.json`: `converged` true, `irc_verified` true, `diagnostics.irc.irc_reaction_match` true, and one imaginary mode below the cutoff. Use one implementation: import or move it, never copy it.

1. **The `computed_ts` scheme (`schema.py`):**
   - `PROVENANCE_SCHEMES` gains `"computed_ts"` (appended after slice 25's `"source"`).
   - **`_REQUIRED["computed_ts"]`:** `theory`, `calculator`, `xtb_version`, `eta_tsopt_version`, `charge`, `multiplicity`, `run_dir`, `command`, `env`, `inputs`, `ts_sha256`, `result_sha256`, `snapshot`, `atoms`, `values` and `rule`.
   - **Field rules:**
     - `theory == "GFN2-xTB"` and `calculator == "xtb"`;
     - `run_dir` is repo-relative, with no `..` and no home path;
     - `command` is the recorded argv list and `env` the recorded environment dict;
     - `inputs` is `{reactant, product, guess}`, each `{path, sha256}`, repo-relative;
     - `snapshot` matches the sha256 pattern;
     - `atoms` is a list of 0-based `[i, j]` pairs and `values` a same-length list of floats at 6 decimals;
     - `rule == "median of the key's bonds on one TS"`;
     - `charge` is an int and `multiplicity` an int ≥ 1.
   - **Entry rules:** `primitive_kind == "bond"`; `sample_count == 1` (one TS); `iqr_val == 0.0`; both bounds `None`; `median_val` equals `statistics.median(values)` rounded to 6 decimals; `hammond_slope == 0.0`; `approved` is false.
   - **`computed_ts` is a citing scheme** for "needs a lit or mined record". The message becomes "needs a lit, mined or computed_ts record".
2. **The count floor (`tools.py`):** `SCHEME_FLOORS["computed_ts"] = 1` [resolve]. Why: one IRC-verified TS replaces one cited TS value one for one, so the key counts as it did. `MIN_SHIPPED_COMPUTED_SAMPLES` and the `computed` floor of 3 (slice 11) are untouched.
3. **`tools/check_priors.py` checks `computed_ts`.** For each `computed_ts` record, with paths resolved against the repository root (not the working directory):
   - `<run_dir>/ts.xyz` and `<run_dir>/result.json` exist, and their sha256s equal the record's;
   - each `inputs` file's sha256 equals the record's;
   - the run is verified;
   - `diff_reactant_product` on the inputs emits the entry's key at exactly `atoms`;
   - the bond lengths re-measured on `ts.xyz` equal `values` to 6 decimals;
   - `<snapshot>` exists and hashes to `snapshot`.

   It prints `PRIOR key=<k> scheme=computed_ts check=pass|FAIL:<why>` (`run_missing`, `ts_sha`, `result_sha`, `input_sha`, `not_verified`, `key`, `values`, `no_snapshot`, `snapshot_sha`). `check_entry`'s `FAIL:uncited` test admits `computed_ts`.
   - **Kept as is:** the `PRIORS …` summary line's format (asserted by `test_check_priors_tool`), the command-line flags, the `lit` check and the `mined` check.
4. **The SN2 run: one host job, one attempt.**
   - **Before submitting,** check that `<sn2>` does not exist; if it does, stop and hand back.
   - **The command:**
   ```sh
   python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v07x-own-sn2 --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -m eta_tsopt route --guess tests/data/sn2_cl_ch3cl/reactant.xyz --reactant tests/data/sn2_cl_ch3cl/reactant.xyz --product tests/data/sn2_cl_ch3cl/product.xyz --calc xtb --charge -1 --mult 1 --no-cores --no-stage --priors research/priors/snapshots/688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad.json --out research/priors/own/sn2_cl_ch3cl
   ```
   - **Recording:** log its exit (`exit: 75` = busy: wait and re-run; that is not an attempt) and the xtb version from `$ETA_TSOPT_XTB --version`, as `check_cores derive` records it.
   - **One attempt:** never re-run, resume, delete or edit `<sn2>` once the route has started.
   - **Every limit this run can use** (mission §6). "default" means the package default, unchanged. No flag in the command changes any of them, and `--max-grad-calls` is not passed, so there is no gradient budget (`cli.py:182`, `universal.py:377-396`).

     | Stage (order) | Component | Limit | Value | Source |
     |---|---|---|---|---|
     | 1, 2:projected | core projection | **skipped** | `--no-cores` → empty core table | `cli.py:177`; `universal.py:519-523` |
     | 1.5 | `seed_tier15` | `max_fallback_level`; `hammond_shift`; seed relax `fmax`, `max_steps` | 1; False (no ΔE passed); `FMAX_PHYSICAL` ≈ 7.350e-4 Eh/Å, 200 | `seed.py:203-206`; `universal.py:639` |
     | | seed `IDPPInterpolator` | `n_images`, `gtol`, `maxiter` | 1, 1e-6, 2000 | `seed.py:395`; `neb_idpp.py:49-52,158-159` |
     | | seed `GeodesicMinimizer` | trust initial/max/min; start Hessian | 0.15 / 0.15 / 1e-10 Å; identity | `minimize.py:36,39,225-227` |
     | 1.5 and 2:direct (only one probes) | `Subspace2NProber` | `mode`; `fmax`; `max_relax_steps`; deltas; `slip_rmsd`; `max_slip_halvings`; curvature threshold | `relaxed` (set by route); `FMAX_PROBE` ≈ 7.350e-6; 200 per relax; 0.03 Å / 0.05 rad; 0.25 Å; 3; 1e-3 Eh/Å² | `universal.py:611`; `subspace_2n.py:51-72,435-442,920-923` |
     | | probe Case A jump | trust; rescales | 0.15 Å; 5 | `subspace_2n.py:75,78` |
     | | probe Case B scanner | `BracketedBisectionScanner()` defaults (as `scan` below) | — | `subspace_2n.py:777` |
     | | probe P-RFO | `trust_radius`; `fmax`; `max_steps`; `max_hessian_refreshes` | 0.15 Å; `FMAX_PHYSICAL`; 100; **3** (default; the route's 33 does not apply here) | `prfo.py:90-93`; `universal.py:617` |
     | `guess`, `scan` | route P-RFO | `max_hessian_refreshes`; `max_steps`; `trust_radius`; `fmax`; refresh radius / streak / negative eigenvalue; `initial_mode` | **33 (set by route)**; 100; 0.15 Å; `FMAX_PHYSICAL`; 1e-3 Å / 3 / −1e-6; reaction direction (set by route) | `universal.py:85,696-726`; `prfo.py:35-37,90-92` |
     | `scan` | `BracketedBisectionScanner` | `initial_step`; `contraction`; `max_total_disp`; `max_points`; `uphill_tolerance`; point `fmax`; `max_relax_steps`; wall / cleave factors | max(0.1, 2 × cutoff) (the run records the resolved value); 0.5; 0.85; 60; 1e-6 Eh; `FMAX_SCAN` ≈ 7.350e-5; 200; 1.55 / 1.38 | `bisection.py:45-51,99-105,272-274`; `universal.py:746` |
     | 3 | `GeodesicLanczosRFO` | `max_steps`; trust; `fmax`; `max_lanczos`; HVP epsilons; rejections; exact Hessians | 200; 0.15 Å (min 1e-10); `FMAX_PHYSICAL`; 6; 1e-4 / 1e-4; 8; 0 | `lanczos.py:40-58,301-308,476` |
     | IRC check | `IRCVerifier` | mode; exact Hessians; displacement; `imag_cutoff_cm1`; `distinct_tol`; end relax `fmax` / `max_steps` / trust | `frequencies` (CLI default); 1; 0.15 Å·√amu; −50.0; 0.1 Å; `FMAX_PHYSICAL` (set by route) / 200 / 0.15 Å | `cli.py:181,334`; `irc.py:183-188,248`; `universal.py:784-795`; `minimize.py:224-227` |
     | every stage | `XTBCliCalculator()` | `timeout_s`; `--acc`; `--etemp`; finite-difference Hessian step | 3600 s per xtb call; 1.0; 300.0; 0.005 Bohr | `xtb_cli.py:37,104,141-144,230` |

     **At the build's start,** the builder re-reads each cited line at `Start` and records the table, with any line that moved, in `<sn2>/LIMITS.md` before the job. A value that differs from this table stops the slice before the job (hand back; do not run).
5. **Writing the entries: `research/priors/own/write_r15_entries.py`** (new, committed, deterministic, one-shot):
   - **Pre-state check:** the shipped table must hold exactly the three `lit` entries above with those DOIs, else it refuses (exit 1, nothing written).
   - **The DA entry, from `<da>`:**
     - `command`, `env`, `inputs`, `xtb_version` (6.8.0), `eta_tsopt_version` (0.6.0), `charge` (0), `multiplicity` (1), `ts_sha256`, `result_sha256` and `snapshot` (the core record's `priors_sha256`) all come from the DA core's `computed` record;
     - `atoms` `[[0, 5], [3, 4]]`, with the `values` measured on `ts.xyz`.
   - **The SN2 entries, from `<sn2>`, only if it is verified:**
     - `command` and `env` exactly as submitted after `uv run --frozen`;
     - `inputs` are the three fixture files with their sha256s; `snapshot` is `<snap>`'s sha;
     - `xtb_version` is recorded, `eta_tsopt_version` is the package version at `Start`, `charge` −1 and `multiplicity` 1;
     - forming `atoms` `[[0, 5]]` and breaking `[[0, 1]]`, each with its measured value.
   - **If `<sn2>` is not verified,** the two Kubelka entries become gaps instead. Kind `bond`, reason `"R15: TS's own GFN2 SN2 run did not verify (<the failed check or route stop>); research/priors/own/sn2_cl_ch3cl"`. TJ's D3 does not let the cited values stay.
   - **Each new entry replaces its `lit` entry at the same key.** Nothing else in the table changes.
   - It then runs slice 25's `derive_source_records` through `backfill_sources.py` write mode. Each new entry gets `B_facts` records for the DOIs that steered its run: Kubelka (`derived_from_nc: true, nd: true`) for the SN2 entries, Black (`none-stated`) for the DA entry, and Transition1x if a mined key seeded it. The ledger's `taken` figures are updated. Slice 25's derivation is extended to `computed_ts` the same way as a core's `computed` record (its `snapshot` and `inputs`).
6. **Regenerate `SOURCES.md`** with `library sources`. The Kubelka and Black sections now read `B_facts`: start constraints for TS's own runs, no structure copied, and the shipped values are TS's own.
7. **Tests, `tests/unit/test_computed_ts.py`** (new; `no_network`, `guard_home`, `tmp_path` only, synthetic run directories built from the committed DA files):
   - `test_computed_ts_record_rules`: field and entry rules, including a refused bound, IQR and `sample_count`;
   - `test_computed_ts_check`: `check_priors` passes a good synthetic run, and fails `ts_sha`, `values`, `not_verified`, `key`, `snapshot_sha` and `run_missing` each by name;
   - `test_computed_ts_floor`: a `computed_ts` halide key counts at n = 1 in `validate`;
   - `test_shipped_replacements`:
     - no shipped `lit` record cites `10.1021/acs.jpca.6b12240` or `10.1073/pnas.1209316109`;
     - each of the three keys is a `computed_ts` entry (or, for SN2 after a failed run, a gap with item 5's reason);
     - each `computed_ts` entry's key is emitted by its own `inputs`;
     - `--commercial` drops each of them, and the DA core.
8. **Audited test edits (F30), each for this reason:**
   - `tests/unit/test_motif_schema.py:217` (`test_constants`): the scheme tuple gains `"computed_ts"` after slice 25's `"source"`.
   - `tests/unit/test_shipped_priors.py:79`: `schemes & {"lit", "mined", "computed_ts"}`.
   - `tests/unit/test_shipped_priors.py:122-123` (`test_shipped_keys_match_fixtures`): the `black_gap` expression becomes `assert lit_entries == 3` (the three Vermeeren values). `FIXTURES` is not edited.
   - `tests/unit/test_sources.py`: only if the SN2 run fails, the shipped commercial expectation (two Kubelka gaps, not entries).

   `test_shipped_priors.py:81-82` and `test_shipped_cores.py:83` are not edited (F24d).

## 3. Implementation Plan (Task List)

- [x] Record `Start` (HEAD). Re-read item 4's cited lines and write `<sn2>/LIMITS.md`. A difference stops the slice here.
- [x] Write the scheme, the floor, the `check_priors` check, `write_r15_entries.py` and `tests/unit/test_computed_ts.py`, tests first. Run the targeted tests and the oracle.
- [x] Commit the code and `<sn2>/LIMITS.md` alone, by explicit path: that is `<tools>`. No host job before this commit.
- [x] Submit the SN2 host job and log its exit.
- [x] Run `write_r15_entries.py`, then `backfill_sources.py --check`, `library sources > SOURCES.md` and `check_priors`. Make the item 8 edits.
- [x] Commit `<sn2>`, the tables, the ledger and `SOURCES.md` by explicit path. Run the tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** run any GFN2 job other than item 4's, or run it twice. **DO NOT** run the DA again: its value comes from the committed `<da>` files, which are never edited.
- **DO NOT** change any setting in item 4's table, pass `--max-grad-calls`, or route without `--priors <snap>`.
- **DO NOT** keep a `lit` value from Kubelka or Black in any shipped table or `comparisons`, whatever the SN2 outcome.
- **DO NOT** type a coordinate, distance or statistic by hand. `write_r15_entries.py` measures every value.
- **DO NOT** change any other shipped entry, gap or core, a table tag, a snapshot, `research/cores/v0.6.0/`, `tests/data/`, or the release gate (§5.16).
- **DO NOT** edit `seed.py`, `matcher.py`, `miner.py`, `universal.py`, `merge_priors.py`, `check_cores.py` or `cores.py`. Importing `check_cores.py`'s verification rule without changing it is allowed. **DO NOT** add the `computed` scheme (slice 11's).
- **DO NOT** edit an audited test line beyond item 8.
- **DO NOT** write a home path, or bytecode under `research/`, into a committed file.
- **DO NOT** read third-party code (rule 9), OIN material (D1), or anything under `~/Documents/GitHub/Eta_Scripts/`.

## Proof contract

- [ ] `<tools>` (code, tests, `<sn2>/LIMITS.md`) is committed before the host job's log is opened, and `LIMITS.md` matches item 4's table.
- [ ] The host job's exit and log path are recorded; the exit is not 75 at the end.
- [ ] `PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/unit/test_computed_ts.py tests/unit/test_sources.py tests/unit/test_shipped_priors.py tests/unit/test_motif_schema.py tests/unit/test_library_tools.py tests/unit/test_shipped_cores.py tests/unit/test_tier15_seed.py -v` PASSES.
- [ ] `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources "$HOME/.hacf/ts-hacf/sources/v0.5.0" --mined "$HOME/.hacf/ts-hacf/mined/v0.5.0"; echo $?` prints a `scheme=computed_ts check=pass` line for each new entry and 0.
- [ ] `backfill_sources.py --check` (slice 25's command) prints `failures=0` and exits 0; `library validate --categories --list-approved` exits 0; `library validate --commercial` drops the three keys (or the one DA key, with two gaps) and the DA core, and exits 0.
- [ ] `uv run --frozen python -I research/priors/own/write_r15_entries.py --table <tmp copy of Start's motif_priors.json> …` reproduces the committed table byte for byte (the exact command and `diff` exit 0 in `PROOF.md`).
- [ ] `git diff --exit-code <Start> -- research/priors/snapshots research/cores tests/data src/eta_tsopt/library/data/conserved_cores.json` exits 0. That holds unless the backfill changed only the DA core's `source` records, which `PROOF.md` then shows.
- [ ] **Name-only:** `git diff --name-only <Start>..HEAD` lists only:
  - `src/eta_tsopt/library/{schema,sources,tools}.py`, `tools/check_priors.py`;
  - `src/eta_tsopt/library/data/{motif_priors.json,sources.json,conserved_cores.json}`;
  - paths under `research/priors/own/`;
  - `tests/unit/{test_computed_ts,test_motif_schema,test_shipped_priors,test_sources}.py`;
  - `SOURCES.md`;
  - this slice's `PROGRESS.md` and `PROOF.md`, and `missions/release-0.7.0/PROGRESS.md`.
- [ ] **Homescan:** `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/priors/own SOURCES.md src/eta_tsopt/library tests/unit/test_computed_ts.py; echo "homescan exit: $?"` prints `exit: 1` only. `find research -name '*.pyc' | wc -l` prints 0.
- [ ] The slice oracle exits 0 (with `PYTHONDONTWRITEBYTECODE=1`).
- [ ] The hand-back quotes the three `PRIOR … computed_ts` lines (or the gap lines) and the `COMMERCIAL` summary verbatim.

## Source material

- TJ D3 and the advisor's DO 2: advisor row `qitem-20261209164642-2cccc6d3`; the stage row `qitem-20261209183223-2519d66d`.
- Mission §2.4 R15, §5.6 (snapshots), §5.21, §6 (the limits rule, Values); slice 25.
- The shipped `lit` records for the three keys; the DA core record and `<da>` files; `tests/data/sn2_cl_ch3cl/` (`generate.py`, `meta.json`: charge −1, multiplicity 1).
- `cli.py:64,126-129,176-186,334,342`; `router/universal.py` (`_STAGES`, `_next_stage`, `_route_prfo`, the IRC check); `tools/check_cores.py:199-210`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R15, spec-only): TJ's D3-C and the advisor's PNAS ruling. The `computed_ts` scheme, one SN2 GFN2 host job, the DA value from TS's own v0.6.0 run, and the three restricted `lit` values replaced. No gate change, no Phase G work.

## Dependencies

- OPR.0.7.0.25 (25-library-provenance): the ledger, the `source` records, the derivation, `drop_nc` and `SOURCES.md`.
- OPR.0.7.0.6 (06-priors-snapshot-pin): `route --priors` and the committed snapshot the SN2 run reads.
- OPR.0.7.0.23 (23-route-wiring): the route the SN2 run uses, with its `guess` and `scan` stages.
