# Changelog

All notable changes to Eta-TSOpt are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.7.0] - 2026-12-17

### Added

- route --traj and a TrajectoryRecorder constructor keyword on the optimizers, scanners, prober, CI-NEB and router: every search path is saved as multi-frame XYZ. Off by default; a result is the same with it on or off.
- diagnostics["checks"]: one record per checked stage, naming the first failed test, the full frequency spectrum, each soft mode's overlap with the active bonds and each roll-down's outcome. diagnostics["irc"] is unchanged.
- route --only-stage and --max-grad-equiv (only_stage, max_grad_equiv): run one stage alone, under a hard search-only budget in gradient-equivalents; a refused stage ends with reason budget_exhausted.
- The Pd GFN2 panel passes 15 of 25 runs (the first panel passed 3 of 25). The release ships four Pd cores and the computed Pd priors from the passing runs (research/cores/v0.7.0/RELEASE.md).
- The method preview runs each search method alone on the Pd panel (research/cores/v0.7.0/PREVIEW.md; R46). Scan passed 14 of 24 cases, guess 3 of 24, 2:direct 2 of 24 and method 3 from x0 0 of 24; 1.5 has no prior on this panel, so it is n/a. re_arar passed 0 of 4 under every method. The 8000 gradient-equivalent budget never bound; the internal caps did.

### Changed

- The scan's default first step is the smaller of today's default and 5.8 / m_w for bond-only directions (ADR-0072): heavier pairs such as C-Br and C-I start smaller, and every pair lighter than Pd-Cl keeps today's step.
- Tier 3 starts from the best one-negative-mode step an earlier stage reached, recorded in diagnostics["tier3_start"], instead of the input geometry; with no such step it starts from the input geometry as before.
- The constrained relaxation in the scanners and Subspace2NProber may take 500 steps by default, not 200 (MAX_RELAX_STEPS; ADR-0074): Pd relaxations that stopped on the old cap now converge, and a relaxation that still fails costs up to 501 gradients. An explicit max_relax_steps is unchanged.

### Fixed

- `run_metal._commands` passes `--traj` through to the route command (research/cores/v0.7.0/tools/run_metal.py), which fixes the 15 `test_measure_r28` failures that came in with 0810b24.
- `check_cores` reads `.gz` files decompressed, so a compressed record is checked like a plain one.
- `make_core_template` treats a cycle of order matches whose fits all agree within 1e-9 Å as a tie, not a mismatch (R43).

Not promised:

- Metal coverage is Pd only. TJ waived the five-family gate for Pd alone: Pd passed the second Phase G and ships its GFN2 panel; Ni, Pt/Ir, Rh and Ru ship no metal prior or core in this release.
- The two Phase G records ship as measured: attempt 1 passed 0 of 5 (research/cores/v0.7.0/GATE.md, diagnosed in DIAGNOSIS.md) and attempt 2 passed 1 of 5, Pd (GATE2.md, diagnosed in DIAGNOSIS2.md, with the follow-up measurements in measure-r28/MEASURE_R28.md).
- Ni, Pt/Ir, Rh and Ru move to v0.8.0, starting from those measurements. AC2 does not test Ni, Pt/Ir or Rh in this release: their held-outs are run only with their panels.
- AC2 does not gate Ru in this release. No Ru [2+2] key ships in v0.7.0, so the Ru held-outs (two Martínez 2022 [2+2] transition states, kept local-only) cannot reach a level-1 prediction. Their accuracy is reported, not gated, and they are kept for when a Ru [2+2] key ships.
- AC1's metal targets are reported, not gated, in this release: v0.7.0 ships 12 organometallic/halide keys and 4 metal cores across 1 family (Pd), against the handoff's 40, 15 and five families. Those targets move to v0.8.0 with Ni, Pt/Ir, Rh and Ru. The organic target (150) and zero findings are gated.
- The Pd C-N reductive elimination type (pd_re_arn) models an N-aryl pyrrole forming, cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2, not primary-amine coupling (ArNH2): with an NH2 donor the GFN2 relax bonds the amido N to a cis PH3 (research/cores/v0.7.0/arn-fix/ARN_FIX.md).
- AC2 does not gate Pd in this release. The Pd held-out (2-chloropyridine oxidative addition) failed in its reactant relax: in GFN2 the pyridine N binds Pd, from the built start and from two starts turned away from it (research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md). With no held-out transition state, the Pd priors and cores have no out-of-sample test in this release; the AC2 prediction lines are reported. No AC2 case is gated in v0.7.0.

## [0.6.0] - 2026-12-07

### Added

- Conserved-core templates, `CoreTemplate3D` and `CoreTable`. A template holds a 3D reaction core, its active bonds and its provenance. Each record is `computed`, `lit`, `synthetic` or `approved`. Every load goes through one parser, which refuses local and home paths in a computed record.
- Core projection, `match_core` and `project_conserved_core`. They fit a template to each reactant fragment, carry the anchors, relax with the core frozen, and gate the result at a 0.5 Å fit ceiling. Tier 1 chooses a match by its active bonds first, then by fit (ADR-0052).
- Universal router, `UniversalTSRouter`. It runs the stages 1, 2:projected, 1.5, 2:direct and 3 in order. A stage succeeds when its search converges, the IRC verifies the saddle, and, when reactant and product are given, the IRC ends match the reaction (ADR-0050).
- Learned overlay. A run stages its candidate priors to a file in its output directory and writes nothing to a home directory. A person reviews them with `learned review` and adds them with `learned merge`.
- CLI: `python -m eta_tsopt route` runs a search into a new `--out` directory. `python -m eta_tsopt learned review` and `learned merge` handle the staged candidates. Exit codes: a route with a False reaction match exits 1; a missing xtb binary, or a `learned merge` with no candidates file, exits 2.
- Shipped core `diels_alder_c6_4plus2_v1`, from a GFN2 run and IRC-verified. Its artifacts are in `research/cores/v0.6.0/`.
- `tools/check_cores.py`, with the `derive`, `check` and `rerun` commands.

Not promised:

- Every core is `approved=false` until the maintainer approves it.
- One core ships. Three are gaps with no value: `pd0_pph3x2_arcl_oa_v1` (the v0.6.0 GFN2 route did not converge), and `pd0_biarylphosphine_arbr_oa_v1` and `rh1_phosphine_5plus2_cycloaddition_v1` (both v0.7.0).
- The Diels-Alder core fits isoprene at 0.43 Å, against the 0.5 Å ceiling. Substituted substrates may fall outside Tier 1.
- The router's success depends on IRC verification, and a False reaction match exits 1.
- `empirical_k_eff` is null on every learned candidate in this release.

This release makes no benchmark claims. The v0.9.x series will test the cores.

## [0.5.0] - 2026-12-07

### Added

- Motif-indexed prior table, `MotifTable`, with its key schema and lookup. Each entry gives a distance, angle or dihedral prior for one reaction motif. `MotifTable.load` and `dump` read and write it, and `allow_synthetic` controls whether synthetic entries load.
- Reactant-to-product graph diff, `diff_reactant_product`. It compares the two graphs and emits the motif keys that the prior table is indexed by. It was checked on SN2, Diels-Alder and Pd(PH3)2 + PhCl.
- Prior miner, `python -m eta_tsopt.library`. It reads xyz files and Transition1x-layout HDF5 files, and fits a Theil-Sen slope with per-key floors. `--energy-dataset` names the HDF5 energy dataset. Reactions it cannot use are counted and reported with a reason. Slopes from more than 2000 samples are fitted on a stated strided subsample. Dihedral statistics are taken on the circle.
- Tier 1.5 seeding, `seed_tier15`, in modes A6a and A6b. It seeds a transition-state search from the prior table.
- Shipped, cited prior table, `src/eta_tsopt/library/data/motif_priors.json`. It holds 273 entries: 6 from the literature and 267 mined from Transition1x. Every entry is `approved=false` until the maintainer approves it.
- `tools/check_priors.py`, which checks the citations in the shipped table.

Not promised:

- Every shipped entry is `approved=false` until the maintainer approves it.
- The Hammond slope was measured on small H/C/N/O molecules and may not transfer to Pd or other metals.
- Three keys ship as gaps with no value: the SN2 angle, the Diels-Alder dihedral, and the Pd + CH3Cl C–Cl breaking key.
- Three literature values are read from a figure (Vermeeren 2018, Fig. 4), and one is taken from a PDF table (Black 2012).

The priors are mined from Transition1x (Schreiner et al., DOI 10.1038/s41597-022-01870-w). This release makes no benchmark claims. The v0.9.4 benchmark will test the table.

## [0.4.0] - 2026-12-06

### Added

- Blind Hessian-free Lanczos-RFO saddle search, `GeodesicLanczosRFO` (B0). Each Hessian-vector product is taken internal-first, and a product whose back-transformation fails uses the Cartesian path alone. The diagnostics `hvp_paths` and `n_hvp_fallbacks` record which path each product used.
- Blind transition-state pipeline `find_ts_b1` (B1). It seeds with band IDPP (per-image IDPP when the band does not converge), runs CI-NEB, then P-RFO, then the IRC check.
- IDPP interpolation per image, `IDPPInterpolator`, with Kabsch alignment (`kabsch_align`), and as a band, `IDPPBandInterpolator`.
- `idpp_seed`, which chooses the band seed by default and falls back to per-image IDPP on non-convergence. The method used is logged.
- Stop vocabularies `LANCZOS_STOP_REASONS` and `NEB_STOP_REASONS`, so each run ends with one named reason.

Known limits, not promised:

- B0 reports `converged` when it finds at least one negative mode. The saddle's index is verified only by the IRC.
- The band IDPP does not converge on the all-CH2-swapped Diels-Alder map, and the per-image fallback runs there.
- The Diels-Alder collision test proves no collision only. It does not show that the path is chemically sensible.
- The P-RFO is weak from far collinear starts.

No benchmark results are claimed for this release.

## [0.3.0] - 2026-12-06

### Added

- 2N active-subspace Hessian probe, `Subspace2NProber`. It probes over active coordinates the caller chooses, with plus and minus displacements along each one.
- Two probe modes: `rigid` and `relaxed`. With `pre_relax=False` the caller must pass a relaxed x0, or the rotamer-slip guard stops the probe with `rotamer_slip_unresolved`.
- Active-subspace gradient and Hessian, with two diagnostics on each probe: `noise_estimate` and `decision_margin`.
- Parallel executors: serial, thread and process. All three give bit-identical results.
- Rotamer-slip guard. It stops with `rotamer_slip_unresolved` when a slip cannot be resolved.
- `Subspace2NProber.run()` takes one of three branches. `prfo_jump` takes a trust-limited subspace P-RFO jump (Case A). `scan` runs the bracketed scan and then P-RFO (Case B). `higher_order` is reported without a branch.
- Known limit, accepted by the maintainer: from some LEPS shoulder starts, the Case B scan follows the handoff's direction into the H–H wall and misses the saddle. The v0.9.2 benchmark will judge it.

No benchmark results are claimed for this release.

## [0.2.0] - 2026-12-05

### Added

- Mass-weighted step cutoff, `compute_step_cutoff`: 2.4 Å·Da divided by the sum of the two atomic masses, clipped to [0.008, 0.12] Å. A carbon–carbon bond gives 0.10 Å under the default masses.
- Two-phase bracketed bisection scanners: `BracketedBisectionScanner` (A2, geodesic internals) and `CartesianSingleCoordScanner` (A1, Cartesian coordinates plus one bond distance). Each brackets a ridge of the relaxed potential and returns the highest point of the final bracket.
- The scanners only bracket. They never call `GeodesicPRFOOptimizer`; the returned point is the starting guess for it.
- Dissociation wall: a step that lengthens an active bond past 1.55 × the sum of covalent radii is a turnaround, not a new anchor.
- Bystander bond guard: the scan stops with `bystander_bond_cleaved` when a bond outside the active set stretches past 1.38 × the sum of covalent radii.
- Stop reasons on every scan result: `converged`, `no_barrier_found`, `displacement_limit`, `bystander_bond_cleaved`, `relaxation_failed`, `max_points`, `calculator_error` (including a non-finite energy) and `coordinate_error`.
- Scan trajectory file: `ScanResult.write_trajectory` writes one XYZ frame per scan point, and `read_trajectory` reads it back.

## [0.1.0] - 2026-12-05

### Added

- Molecular contract: `Molecule`, `InternalPrimitive`, `EvalResult` and `TSResult`, with validated
  symbols, coordinates, charge and spin multiplicity, and units.
- Calculator protocol: every calculator exposes `evaluate(state, *, forces=True, hessian=False)`,
  and the `Objective` wrapper counts calls so the optimizers own the call budget.
- Müller-Brown and LEPS analytical surfaces, with known saddle points for testing.
- `XTBCliCalculator`, which runs GFN2-xTB as a subprocess.
- `UMARuntimeCalculator`, which runs UMA (`omol` task) through a `fairchem-core` you install yourself.
- `CartesianCoordinates` and `GeodesicInternals` behind one coordinate interface.
- Geodesic internals that build linear chains (alkynes and cumulenes), planar centres and separated
  fragments at any distance, and raise `CoordinateRankError` when the primitive set is incomplete.
- `GeodesicMinimizer`, which minimises in geodesic internals with frozen primitives.
- `GeodesicPRFOOptimizer`, a P-RFO saddle-point search with an index guard.
- `IRCVerifier`, which checks that a saddle point has exactly one imaginary mode and that relaxing down each side reaches two different minima below it. It is an end-point check, not an integration of the intrinsic reaction coordinate.
- Exact licence gate (`tools/licence_gate.py`) that checks dependencies against an SPDX allow-list.

No benchmark results are claimed for this release.
