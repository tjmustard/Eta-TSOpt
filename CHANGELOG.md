# Changelog

All notable changes to Eta-TSOpt are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
