<div align="center">
    <img src="./media/icons/web/icon-256.webp" alt="Eta-TSOpt logo" width="200" height="200"/>
    <h1>Eta-TSOpt</h1>
    <h3><em>Universal transition state locator</em></h3>
</div>

<p align="center"><img src="./media/banner/banner-1280x716.webp" alt="Eta-TSOpt banner" width="100%"/></p>

<!-- hacf:pitch -->
<p align="center">
    <strong>Eta-TSOpt is a transition-state search library: guess generation, saddle-point optimization and benchmarking. It is part of the Eta family of tools alongside Eta-RxnCat, which imports it, and it keeps its molecular contract and units compatible with Eta-RxnCat's.</strong>
</p>

- Ships the molecular contract, the calculators, geodesic coordinates, the licence gate, the P-RFO saddle search and the IRC verifier (v0.1.0);
- Adds two bracketed bisection scanners that bracket a relaxed-PES ridge to a mass-aware step cutoff and keep the scan trajectory (v0.2.0);
- Adds a parallel 2N active-subspace Hessian probe whose run() takes a P-RFO jump or a bracketed scan (v0.3.0);
- Adds two blind baselines: a Hessian-free geodesic Lanczos-RFO saddle search (B0) and a CI-NEB pipeline seeded by IDPP (B1) (v0.4.0);
- Adds a motif-indexed prior table, mined from Transition1x and seeding a Tier 1.5 search, with its reaction-graph diff (v0.5.0);
- Adds conserved-core 3D template projection, a universal router with a staged learned overlay, and one shipped Diels-Alder core (v0.6.0).
<!-- /hacf:pitch -->

> **Status: v0.6.0 is the current release.** It adds conserved-core template projection, the universal
> router, the learned overlay and the `route` and `learned` CLI to the v0.5.0 prior table, the v0.4.0 blind
> baselines B0 and B1, the v0.1.0 foundation, the v0.2.0 bracketed bisection scanners and the v0.3.0 2N
> active-subspace Hessian probing. Every shipped prior and core is unapproved until the maintainer approves
> it. There are still no benchmark results; those come in the v0.9.x series.

## Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Development](#development)
- [Roadmap](#roadmap)
- [Credits](#credits)
- [References](#references)
- [Licence](#licence)

## Features

### Foundation, Calculators & Geodesic P-RFO Core (v0.1.0)

- **Molecular contract.** `Molecule` (validated symbols, coordinates, charge and spin
  multiplicity), `InternalPrimitive`, `EvalResult` and `TSResult`, with units, elements and errors.
  Result field names follow Eta-RxnCat's `PotentialResult`.
- **Calculator protocol.** Every calculator exposes `evaluate(state, *, forces=True, hessian=False)`.
  The `Objective` wrapper counts calls, so the optimizers own the call budget.
- **Analytical surfaces.** `MullerBrownCalculator` and `LEPSCalculator`, with known saddle points for
  testing.
- **External calculators.** `XTBCliCalculator` runs GFN2-xTB as a subprocess. `UMARuntimeCalculator`
  runs UMA (`omol` task) through a `fairchem-core` you install yourself.
- **Coordinate systems.** `CartesianCoordinates` and `GeodesicInternals` share one interface. The
  geodesic internals are Morse-weighted, build connected-graph angles and dihedrals, replace
  near-linear angles with linear-bend coordinates, and raise `CoordinateRankError` when the
  primitive set is incomplete. They build alkynes, cumulenes, planar centres and fragments at any
  separation.
- **Licence gate.** `tools/licence_gate.py` checks every dependency against an exact SPDX allow-list,
  so a release fails if a copyleft dependency gets in.
- **Geodesic minimizer.** `GeodesicMinimizer` is an RFO minimizer in any coordinate system. Frozen
  primitives are projected out of each step and re-imposed on the new geometry.
- **Saddle search.** `GeodesicPRFOOptimizer` is a mode-following P-RFO saddle-point search. Its index
  guard rejects a step that lands on a point without exactly one negative eigenvalue.
- **IRC verifier.** `IRCVerifier` checks that a saddle point has exactly one imaginary mode, and that
  relaxing down each side reaches two different minima below it. It is an end-point check, not an
  integration of the intrinsic reaction coordinate.

### Clean-Room Persistent OTS Bracketed Bisection Scanner (v0.2.0)

- **Step cutoff.** `compute_step_cutoff` sets the bisection resolution from the two atoms of a bond: 2.4 Å·Da divided by their summed masses, clipped to [0.008, 0.12] Å. The masses default to the most common isotope and can be given by the caller.
- **Two-phase ridge scan.** The scan climbs the valley until the energy first rises, then brackets the highest point, turning back and shrinking the step at each downhill.
- **Two scanners.** `BracketedBisectionScanner` works in geodesic internals, and `CartesianSingleCoordScanner` works in Cartesian coordinates plus one bond distance. Each returns the highest point of the final bracket. The scanner only brackets: it never calls `GeodesicPRFOOptimizer`, so the returned point is the starting guess for it.
- **Watchdogs.** A dissociation wall stops a step that lengthens an active bond past 1.55 times the sum of covalent radii. A bystander guard stops the scan when a bond outside the active set has cleaved.
- **Stop reasons.** Every scan ends with one named reason, such as `converged`, `displacement_limit` or `calculator_error`.
- **Scan trajectory.** `ScanResult.write_trajectory` writes one XYZ frame per scan point, and `read_trajectory` reads the file back.

### Parallel 2N Active-Subspace Hessian Probing (v0.3.0)

- **2N probe.** `Subspace2NProber` probes over active coordinates the caller chooses, with plus and minus displacements along each one.
- **Two modes.** `rigid` and `relaxed`. With `pre_relax=False` the caller must pass a relaxed x0, or the probe stops with `rotamer_slip_unresolved`.
- **Subspace Hessian.** The active-subspace gradient and Hessian come with `noise_estimate` and `decision_margin` diagnostics.
- **Parallel executors.** Serial, thread and process executors give bit-identical results.
- **Rotamer-slip guard.** The probe stops with `rotamer_slip_unresolved` when a slip cannot be resolved.
- **run().** A `prfo_jump` takes a trust-limited subspace P-RFO jump. A `scan` runs the bracketed scan and then P-RFO. `higher_order` is reported without a branch.
- **Known limit.** From some LEPS shoulder starts, the Case B scan follows the handoff's direction into the H–H wall and misses the saddle. The v0.9.2 benchmark will judge it.

### Blind Full-Space Geodesic Lanczos-RFO & IDPP CI-NEB (v0.4.0)

- **B0 saddle search.** `GeodesicLanczosRFO` is a Hessian-free Lanczos-RFO search in full geodesic coordinates. Each Hessian-vector product is taken internal-first. A product whose back-transformation fails uses the Cartesian path alone. `hvp_paths` and `n_hvp_fallbacks` record which path each product used.
- **Saddle claim.** `converged` means the search found at least one negative mode. A second negative Ritz value stops it as `higher_order_saddle`. Only `IRCVerifier` verifies the index.
- **IDPP seeds.** `IDPPInterpolator` builds a per-image path after Kabsch alignment (`kabsch_align`). `IDPPBandInterpolator` builds a band. `idpp_seed` uses the band and falls back to per-image IDPP when the band does not converge, and it logs the method used.
- **B1 pipeline.** `find_ts_b1` seeds with `idpp_seed`, runs CI-NEB, then P-RFO, then the IRC check. `TSResult.converged` is the P-RFO's flag, so a verified transition state needs `converged` and the IRC check together.
- **Stop reasons.** `LANCZOS_STOP_REASONS` and `NEB_STOP_REASONS` name every stop.
- **Known limits.** The band IDPP does not converge on the all-CH2-swapped Diels-Alder map, and the per-image fallback runs there. The Diels-Alder test proves no collision only, not that the path is chemically sensible. The P-RFO is weak from far collinear starts.

### Motif-Indexed TS Prior Table (v0.5.0)

- **Prior table.** `MotifTable` holds distance, angle and dihedral priors indexed by reaction motif. `MotifTable.load` and `dump` read and write it, and `allow_synthetic` controls whether synthetic entries load.
- **Graph diff.** `diff_reactant_product` compares a reactant and a product graph and emits the motif keys the table is indexed by.
- **Miner.** `python -m eta_tsopt.library` reads xyz files and Transition1x-layout HDF5 files. `--energy-dataset` names the energy dataset. Skipped reactions are counted with a reason, and the slope is fitted with Theil-Sen.
- **Tier 1.5 seeding.** `seed_tier15` seeds a search from the prior table in modes A6a and A6b.
- **Shipped table.** `src/eta_tsopt/library/data/motif_priors.json` holds 273 entries: 6 from the literature and 267 mined from Transition1x. `tools/check_priors.py` checks their citations.
- **Known limits.** Every shipped entry is `approved=false` until the maintainer approves it. The Hammond slope was measured on small H/C/N/O molecules and may not transfer to Pd or other metals. Three keys ship as gaps with no value: the SN2 angle, the Diels-Alder dihedral, and the Pd + CH3Cl C–Cl breaking key.

### Conserved-Core 3D Template Projection & Initial Router (v0.6.0)

- **Core templates.** `CoreTemplate3D` and `CoreTable` hold 3D reaction cores with their active bonds and provenance. A record is `computed`, `lit`, `synthetic` or `approved`. Every load goes through one parser, which refuses local and home paths in a computed record.
- **Projection.** `match_core` and `project_conserved_core` fit a template to each reactant fragment, carry the anchors, relax with the core frozen, and gate the result at a 0.5 Å fit ceiling. Tier 1 chooses a match by its active bonds first, then by fit.
- **Universal router.** `UniversalTSRouter` runs stages 1, 2:projected, 1.5, 2:direct and 3 in order. A stage succeeds when its search converges, the IRC verifies the saddle, and, when reactant and product are given, the IRC ends match the reaction.
- **Learned overlay.** A run stages its candidate priors to a file in its output directory. A person reviews them with `learned review` and adds them with `learned merge`. Nothing is written to a home directory.
- **CLI.** `python -m eta_tsopt route` runs a search into a new output directory. `learned review` and `learned merge` handle the staged candidates. A route with a False reaction match exits 1; a missing xtb binary exits 2.
- **Shipped core.** `diels_alder_c6_4plus2_v1` is one core, derived from a GFN2 run and IRC-verified. `tools/check_cores.py` runs its `derive`, `check` and `rerun` commands.
- **Known limits.** Every core is `approved=false` until the maintainer approves it. Three cores ship as gaps with no value: `pd0_pph3x2_arcl_oa_v1` (its GFN2 route did not converge), and `pd0_biarylphosphine_arbr_oa_v1` and `rh1_phosphine_5plus2_cycloaddition_v1` (both v0.7.0). The Diels-Alder core fits isoprene at 0.43 Å, against the 0.5 Å ceiling, so substituted substrates may fall outside Tier 1. Learned candidates have a null `empirical_k_eff` in this release.

## Installation

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or 3.13.

```bash
uv sync
```

Eta-TSOpt has no `uma` extra. To use `UMARuntimeCalculator`, install `fairchem-core` yourself.
The xtb binary is an external program (LGPL-3.0) that Eta-TSOpt never ships: put `xtb` on `PATH`, or
name it with `binary=` or the `ETA_TSOPT_XTB` environment variable.

## Quick start

The analytical surfaces need no external program:

```python
from eta_tsopt import Molecule
from eta_tsopt.calculators import MullerBrownCalculator

state = Molecule(symbols=["H"], coordinates=[[0.0, 0.0, 0.0]], charge=0, spin_multiplicity=2)
result = MullerBrownCalculator().evaluate(state, forces=True)
print(result.energy_hartree, result.forces_hartree_per_bohr)
```

## Development

```bash
uv sync
uv run pytest
```

## Roadmap

The version specs are in [`docs/handoff/`](docs/handoff/), and the living plan is in
[`docs/Eta-TSOpt_Living_Master_Plan.md`](docs/Eta-TSOpt_Living_Master_Plan.md).

### Built

- v0.1.0: Foundation, Calculators & Geodesic P-RFO Core
- v0.2.0: Clean-Room Persistent OTS Bracketed Bisection Scanner
- v0.3.0: Parallel 2N Active-Subspace Hessian Probing
- v0.4.0: Blind Full-Space Geodesic Lanczos-RFO & IDPP CI-NEB
- v0.5.0: Motif-Indexed TS Distance/Angle/Dihedral Prior Table
- v0.6.0: Conserved-Core 3D Template Projection & Initial Router

### Planned

- v0.7.0: Comprehensive TS Library Expansion & Geometric Tooling
- v0.8.0: Curating & Verifying the 40-Reaction Benchmark Suite
- v0.9.0: Benchmark Harness, Telemetry & Ablation Infrastructure
- v0.9.1: Benchmark Run: Persistent OTS Scanner (v0.2.0 Methods)
- v0.9.2: Benchmark Run: 2N Subspace Probing (v0.3.0 Methods)
- v0.9.3: Benchmark Run: Blind Baselines (v0.4.0 Methods)
- v0.9.4: Benchmark Run: Motif Table Seeding (v0.5.0 Methods)
- v0.9.5: Benchmark Run: Conserved-Core & Full Pipeline (v0.6.0 Methods)
- v0.9.6: Benchmark Run: Expanded Library Impact (v0.7.0 Methods)
- v0.9.7: Cross-Regime Sensitivity & Failure-Mode Stress Tests
- v0.9.8: Comparative Statistical Synthesis & Decision Boundary Modeling
- v0.9.9: Publication-Grade ChemRxiv Manuscript & Technical Blog Draft
- v1.0.0: Production Universal TS Optimizer & Eta-RxnCat Integration

## Credits

- **Eta-RxnCat.** Eta-TSOpt is part of the same Eta family. The molecular contract, the result field names and the
  UMA call path are ported from Eta-RxnCat's MIT code at commit `3b6d17b`, with attribution in each
  ported module's header.
- **Transition1x.** The v0.5.0 priors are mined from Schreiner et al.'s Transition1x
  dataset (DOI 10.1038/s41597-022-01870-w).

## References

- Schreiner, M., Bhowmik, A., Vegge, T., Busk, J. & Winther, O. Transition1x - a dataset for building
  generalizable reactive machine learning potentials. *Scientific Data* 9, 779 (2022).
  DOI 10.1038/s41597-022-01870-w.

## Licence

MIT. See [LICENSE](LICENSE). The licence gate in `tools/licence_gate.py` checks every dependency
against an exact SPDX allow-list, and a release whose gate fails is not released.
