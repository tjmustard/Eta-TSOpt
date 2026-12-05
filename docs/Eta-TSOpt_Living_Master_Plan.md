# Eta-TSOpt_Living_Master_Plan.md

## Project Objectives
* Build `Eta-TSOpt` (`github.com/tjmustard/Eta-TSOpt`), a standalone, MIT-licensed, clean-room transition state (TS) guess generator, saddle-point optimizer, and benchmarking suite.
* Outperform existing single-algorithm TS methods across known, shifted, and unknown reactions by combining 3D conserved-core templates, motif-indexed TS distance/angle/dihedral priors, Morse-weighted geodesic internal coordinates, relaxed 2N adiabatic subspace Hessian probing, and clean-room bracketed bisection scanning.
* Benchmark all methods systematically across 40 IRC-verified reactions on GFN2-xTB and UMA (OMol25), publish findings as a ChemRxiv preprint, and ship `v1.0.0` as an agnostic universal TS solver imported cleanly by `Eta-RxnCat` and ADA.

## Current Hypotheses & Architecture
* **Hypothesis 1 (Conserved-Core Projection):** Reactions sharing a mechanistic motif conserve their active-site TS geometry; 3D core projection plus geodesic spectator relaxation places the guess inside the quadratic saddle basin (~10-20 gradient calls).
* **Hypothesis 2 (Motif-Indexed Statistical Priors + Hammond Shift):** Indexing TS bond distances, angles, and dihedrals by 1-shell reaction-center hybridization/coordination and ring topology (mined from Transition1x and organometallic SI) enables accurate initial geometry seeding from Reactant/Product connectivity diffs alone.
* **Hypothesis 3 (Morse-Weighted Geodesic Internals + Relaxed 2N Subspace Hessian):** Geodesic redundant internals prevent disconnected-fragment singularities and cyclic ring-closure lockups. Parallel constrained optimizations at +/- delta along N active coordinates produce the exact N x N adiabatic subspace Hessian H_active, enabling direct P-RFO jumps or curvature/mass-scaled bracketed bisection along v_min.
* **Hypothesis 4 (Two-Phase State Machine & Topology Watchdogs):** Pre-relaxing spectators at q_0 plus requiring an uphill climb phase (`valley_climb`) before arming peak turnaround (`peak_bracket`), paired with covalent-radii dissociation watchdogs, eliminates manual expert overrides.

## Actionable Steps
1. Execute `v0.1.0`: Scaffold repo, borrow `Eta-RxnCat` external UMA/xTB calculator adapter conventions (zero copyleft dependencies), implement geodesic internal coordinates, constrained minimizer, P-RFO, and IRC validator.
2. Execute `v0.2.0`: Implement clean-room two-phase bracketed bisection scanner (`A1` Cartesian/Z-matrix and `A2` Geodesic) with mass/curvature step floors and topology watchdogs.
3. Execute `v0.3.0`: Implement parallel rigid (`A3`) and relaxed (`A4`) 2N subspace Hessian probes with spectator RMSD rotamer-slip checks.
4. Execute `v0.4.0`: Implement blind geodesic Lanczos-RFO (`B0`) and IDPP + Climbing-Image NEB (`B1`).
5. Execute `v0.5.0` - `v0.7.0`: Build motif prior table (`A6a`/`A6b`), 3D conserved-core projector (`Tier 1`), initial router (`A5`), and expand the organometallic/organic TS library. Dataset leads for the expansion are in `research/open-ts-datasets.md`; they are unverified, and each dataset's licence is checked before use.
6. Execute `v0.8.0` - `v0.9.9`: Curate 40 IRC-verified TSs on xTB and UMA, run point-release benchmarks `v0.9.1` through `v0.9.8`, and draft the ChemRxiv paper (`v0.9.9`). Candidate sources for the 40-reaction curation are in `research/open-ts-datasets.md`; they are unverified leads, and each dataset's licence is checked before use.
7. Execute `v1.0.0`: Ship optimal data-driven method selector and finalize `Eta-RxnCat` integration.

## Known Constraints & Open Questions
* **Constraint:** Clean-room implementation only; never inspect or copy legacy `Eta_Scripts`.
* **Constraint:** MIT License; zero copyleft dependencies (`ase`, GPL, AGPL, LGPL strictly excluded). External calculators (`fairchem-core`, `xtb`) are invoked lazily at runtime and never bundled.
* **Constraint:** Distill only aggregated statistical descriptors (`median`, `IQR`, `k_eff`, Hammond slope) from third-party datasets into `motif_priors.json`.
* **Technical Risk:** Rotamer slip during relaxed 2N constrained optimizations; mitigated via identical `q_0` seeding, small `delta` (0.02-0.05 A), and spectator RMSD checks.

## The Graveyard
* **Iterative Davidson/Lanczos Full-Space Hessian Diagonalization inside Stage 2 (discarded for Tier 2, 2026-12-04):** Redundant when active coordinates are known; retained strictly for blind Tier 3 (`B0`).
* **Unstratified Element-Pair TS Distance Table (discarded, 2026-12-04):** Excessive variance (>0.5 A) across mechanisms; replaced by 1-shell reaction-center hybridization/coordination + ring-topology motif keys.

## Custom Commands
* None yet.

## Change Log
* **2026-12-04:** Created Master Handoff and complete v0.1.0 - v1.0.0 specification suite for HACF software factory execution.
* **2026-12-05:** Added `research/open-ts-datasets.md` (TJ's open TS dataset directory, unverified leads) and cited it from steps 5 and 6.
