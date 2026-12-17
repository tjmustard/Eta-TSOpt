---
id: OPR.0.7.0.5
slice: 05-metal-gate
mission: release-0.7.0
status: closed-superseded
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Build the metal half's gate and run it once: a seeded generator for the Pd(PH3)2 + PhCl key geometry and eta-2 run geometry, a deterministic band-guess script, a run driver, and one GFN2 host job with a pass condition fixed in advance, recording the verdict and cost and, on FAIL, the Pd core gap's reason."
depends_on: [OPR.0.7.0.3]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: superseded
node_id: library
parent: eta_tsopt
hacf_touches: ["research/cores/v0.7.0/**", "tests/data/metal/**", tests/unit/test_metal_fixtures.py, tests/unit/test_band_guess.py, src/eta_tsopt/library/data/conserved_cores.json]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
closed-on: "2026-12-07"
---

# MiniPRD: The metal gate: Pd(PH3)2 + PhCl fixtures, band guess and one GFN2 run (F3, F4)

## Intent

Build the metal half's gate and run it once: a seeded in-repo generator for the Pd(PH3)2 + PhCl key geometry (separated end points) and run geometry (eta-2 pre-complex), a deterministic band-guess script (IDPP + CI-NEB at existing defaults), a run driver, and one GFN2 host job whose PASS/FAIL condition is fixed here in advance; record the verdict and its cost, and on FAIL update the Pd core gap's reason, so the lead can decide whether the metal slices proceed.

Mission `release-0.7.0` §5.8, §5.10; findings F3 (run vs key geometry), F4 (the gate), F10 (no cap), F11 (cost), F16 (stated charge and multiplicity); ADR-0055, ADR-0056.

## 1. The Confidence Mandate

**Score: 9/10.**
- The recipe exists and is this rig's own code: `tests/data/pd_phcl/generate.py` (v0.5.0; RDKit ETKDG + MMFF for PhCl and PH₃, every Pd contact at the covalent-radius sum from `COVALENT_RADII_ANG`, PH₃ placed along a unit direction, Pd 4.0 Å above C ipso in R, margins printed). The new generator copies that recipe (attribution in its header) and adds the η² run geometry.
- The band API exists: `opt/neb_idpp.py` `idpp_seed`, `ClimbingImageNEB().optimize(calculator, template, seed.path)`, and the image `find_ts_b1` picks (`neb_idpp.py:1044-1050`).
- The route command, its `--out` rule and `result.json` fields are v0.6.0's (`cli.py`; `tools/check_cores.py` `_verdict_failure`).
- The pass condition is stated before the run (below) and is not changed after it.
- Below 10: whether GFN2 converges is the question the slice measures; either verdict completes the slice.

## Mini-requirements

1. **Generator** `research/cores/v0.7.0/tools/make_metal_fixtures.py` (header: "recipe copied from tests/data/pd_phcl/generate.py, this repository, release-0.5.0"). Run as `uv run python research/cores/v0.7.0/tools/make_metal_fixtures.py --rxn pd_oa_arcl --sub H`; seed `FIXTURE_SEED = 20261207`; writes `tests/data/metal/pd_oa_arcl/H/` `r_key.xyz`, `p_key.xyz`, `r_run.xyz`, `p_run.xyz` and `meta.json` (seed, rdkit version, generator path, charge 0, multiplicity 1, the margins), deterministically (a second run is byte-identical). The reaction list is a dict keyed by `rxn` so slices 08/09 add entries; this slice implements `pd_oa_arcl` with `sub` in `PANEL_SUBSTITUENTS = ("H", "Me", "OMe", "F", "CF3", "CN")` accepted but only `H` generated and committed here.
2. **Key geometry** (ADR-0041 pattern): `r_key` = separated Pd(PH₃)₂ and PhCl, Pd at `SEPARATION_ANG = 4.0` Å above C ipso along the ring normal; `p_key` = cis-Pd(PH₃)₂(Ph)Cl. All Pd contacts at the covalent-radius sum. Atom order: PhCl atoms in RDKit order of `Chem.AddHs(Chem.MolFromSmiles("Clc1ccccc1"))`, then Pd, then each PH₃ (P, H, H, H).
3. **Run geometry:** `r_run` = the η² pre-complex: Pd placed on the ring-normal side, equidistant from C ipso (C1) and the lower-index ortho carbon, each Pd–C distance `COVALENT_RADII_ANG["Pd"] + COVALENT_RADII_ANG["C"]`, the two PH₃ carried rigidly with Pd and rotated so P–Pd–P lies in the plane through Pd perpendicular to the C1–C_ortho bond; `p_run` = `p_key` byte for byte (OA's product needs no complex).
4. **Fixture test** `tests/unit/test_metal_fixtures.py` (reads the committed files; never runs the generator): same element sequence and count across the four files; `diff_reactant_product(r_key, p_key)` gives forming {Pd–C1, Pd–Cl} and breaking {C1–Cl} exactly; `covalent_graph(r_run)` holds Pd–C1 and Pd–C_ortho and not Pd–Cl; `covalent_graph(r_key)` holds no Pd–C or Pd–Cl edge; `meta.json` says charge 0, multiplicity 1.
5. **Band** `research/cores/v0.7.0/tools/band_guess.py --reactant R --product P --calc {xtb,leps} --charge Q --mult M --out DIR`: builds the calculator as `route` does (`xtb` = `XTBCliCalculator()`; `leps` = `LEPSCalculator()`, 3 atoms only), `idpp_seed(x_r, x_p)` and `ClimbingImageNEB().optimize(...)` at their defaults, picks the image `find_ts_b1` would (climbing index, else highest finite interior energy, else the middle image), writes `DIR/guess.xyz` and `DIR/band.json` (`converged`, `stop_reason`, `n_iter`, `n_grad_calls`, `climbing_index`, `energies_eh`, `wall_s`; `json.dumps(sort_keys=True, indent=1, allow_nan=False)`, NaN as `null`). `DIR` must not exist or be empty (exit 2 otherwise). Exit 0 when the guess is written, 2 on bad arguments. No random input.
6. **Band test:** `tests/unit/test_band_guess.py` runs `band_guess.main([...])` with `--calc leps` on the collinear H₃ end points the existing B1 tests use (the builder finds them in `tests/unit/`), into `tmp_path`, and asserts `guess.xyz` equals the image `find_ts_b1`'s rule picks from the same band (computed in the test with the same `ClimbingImageNEB`), and that `band.json` parses.
7. **Driver** `research/cores/v0.7.0/tools/run_metal.py --rxn R --sub S [--dry-run]`: from the repo root, writes `research/cores/v0.7.0/R/S/run.json` (`rxn`, `sub`, `charge`, `multiplicity` from `meta.json`, the four fixture paths, the band command and the route command as argv lists with repo-relative paths, the route command beginning `python -m eta_tsopt route`), then runs `band_guess.py` into `…/R/S/band` and `route` (as `sys.executable -m eta_tsopt route …`) into `…/R/S/route`, with `OMP_NUM_THREADS=1`, **no `--max-grad-calls`**, `--no-cores --no-stage`. It prints one line: `RUN R/S verdict=<PASS|FAIL> reason=<ok|band_exit_<n>|route_exit_<n>|not_converged|irc_not_verified|reaction_mismatch|n_imaginary> band_converged=<b> band_grad=<n> band_wall_s=<s> route_exit=<e> route_grad=<n> route_hess=<n> route_wall_s=<s> tiers=<a,b,…>` and exits 0 on PASS, 1 on FAIL. `--dry-run` writes only `run.json` and prints the two commands (the unit test uses it, with `tmp_path` as cwd copy of the fixture tree).
8. **The pass condition (fixed here, F4):** PASS iff `route` exits 0 and its `result.json` has `converged` true, `irc_verified` true, `diagnostics.irc.irc_reaction_match` true and `diagnostics.irc.n_below_cutoff == 1` (exactly `check_cores._verdict_failure(result) is None` plus route exit 0). Anything else is FAIL with the first failing reason in item 7's order.
9. **The gate run:** one host job, exactly
   `python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v070-gate-pd --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I research/cores/v0.7.0/tools/run_metal.py --rxn pd_oa_arcl --sub H`
   (exit 75 = the host is busy: wait and retry the same command; never change it). Run once. A FAIL is not rerun with other settings.
10. **The record:** commit `research/cores/v0.7.0/pd_oa_arcl/H/` (`run.json`, `band/`, `route/`) and `GATE.md` there, holding the `RUN` line verbatim as `GATE pd_oa_arcl …`, the job name, the date, the xtb version (`xtb --version`), the `eta_tsopt` version, and on PASS the key-geometry active distances (Pd–C1, Pd–Cl, C1–Cl) measured on `route/ts.xyz`, labelled **prototype** (slice 08 derives the values). No absolute or home path in any committed file (the release homescan regex `/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+`).
11. **On FAIL only:** `conserved_cores.json`'s gap `pd0_pph3x2_arcl_oa_v1` reason becomes `"v0.7.0 gate (run geometry + band guess, GFN2): <reason>; v0.6.0: route exit 1, not converged (tier 1.5 probe_not_converged, tier 3 max_steps)"`, written by loading with `CoreTable.load` and dumping with `CoreTable.dump` (nothing else changes). On PASS the table is not touched.
12. **Hand-off line:** the slice's final report states `GATE verdict=<PASS|FAIL>` and the cost figures for the lead (F11), who decides on slices 06–10.

## 3. Implementation Plan (Task List)

- [ ] Read `tests/data/pd_phcl/generate.py`, `opt/neb_idpp.py` (`idpp_seed`, `ClimbingImageNEB`, `find_ts_b1:1036-1060`), `cli.py` (`route`, calculator construction), `tools/check_cores.py` (`_verdict_failure`).
- [ ] Write the generator; run it for `pd_oa_arcl/H`; check the margins it prints; commit the fixture files.
- [ ] Write `band_guess.py` and its LEPS test; `run_metal.py` and its `--dry-run` test; `test_metal_fixtures.py`.
- [ ] Run the targeted tests and the oracle.
- [ ] Run the gate host job (item 9), once. Write `GATE.md`; on FAIL apply item 11.
- [ ] Commit; report the verdict line and cost.

## 4. The Negative Space (Constraints)

- **DO NOT** pass `--max-grad-calls`, change a band default, a P-RFO/Lanczos setting, the multiplicity or the construction rule after seeing a result; **DO NOT** run the gate twice with different inputs.
- **DO NOT** take keys or AC fixtures from `r_run`/`p_run`.
- **DO NOT** write `motif_priors.json`; **DO NOT** add a core to `conserved_cores.json` (cores are slice 08's); on PASS **DO NOT** touch `conserved_cores.json`.
- **DO NOT** run GFN2 outside the host queue; **DO NOT** run it in a unit test.
- **DO NOT** edit any existing module under `src/` or any existing test.
- **DO NOT** write an absolute or home path into a committed file or record.

## Proof contract

- [ ] `tests/unit/test_metal_fixtures.py::test_pd_oa_arcl_h_geometries` PASSED (item 4).
- [ ] `tests/unit/test_band_guess.py::test_band_guess_leps_pick` PASSED (item 6).
- [ ] `tests/unit/test_band_guess.py::test_run_metal_dry_run` PASSED: `run.json` holds charge 0, multiplicity 1, the four paths, a route command starting `python -m eta_tsopt route` with `--no-cores --no-stage` and without `--max-grad-calls`; no other file written.
- [ ] Re-running the generator leaves `git status --porcelain tests/data/metal` empty.
- [ ] The gate's host-job log shows exactly one `RUN pd_oa_arcl/H verdict=…` line, copied verbatim into `research/cores/v0.7.0/pd_oa_arcl/H/GATE.md`.
- [ ] On FAIL: `git diff <start> -- src/eta_tsopt/library/data/conserved_cores.json` changes only that gap's reason, and `check_cores check` still prints `CORES … failures=0`. On PASS: `git diff --exit-code <start> -- src/eta_tsopt/library/data/` exits 0.
- [ ] `git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- research/cores/v0.7.0 tests/data/metal` exits 1.
- [ ] The slice oracle exits 0.
- [ ] `git diff --name-only <start>..HEAD` lists only `research/cores/v0.7.0/**`, `tests/data/metal/**`, `tests/unit/test_metal_fixtures.py`, `tests/unit/test_band_guess.py`, (on FAIL) `src/eta_tsopt/library/data/conserved_cores.json`, and this slice's spec and proof files.

## Source material

- Mission §2.3 F3, F4, F10, F11, F16; §5.8; §5.10.
- `tests/data/pd_phcl/generate.py` (this repository's own MIT code, release-0.5.0); `src/eta_tsopt/opt/neb_idpp.py`; `src/eta_tsopt/cli.py`; `tools/check_cores.py`; `research/cores/v0.6.0/pd0_pph3x2_arcl_oa_v1/result.json` (the v0.6.0 failure, for comparison).
- Lore: ADR-0055, ADR-0056, ADR-0041, ADR-0050.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.7.0.3 (03-priors-footprint-pin): the gate may write `conserved_cores.json` (a gap reason on FAIL) only after the DA record carries its footprint.
