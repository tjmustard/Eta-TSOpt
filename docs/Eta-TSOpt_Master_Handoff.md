# Eta-TSOpt: Master Architecture & HACF Software Factory Handoff

## 1. Executive Summary & Mission
`Eta-TSOpt` is a standalone, MIT-licensed, clean-room Python library (`github.com/tjmustard/Eta-TSOpt`) that provides an agnostic, universal transition state (TS) guess generator, saddle-point optimizer, and benchmarking harness. It is engineered to be imported cleanly as a dependency by `Eta-RxnCat` (`github.com/tjmustard/Eta-RxnCat`) and ADA workflows.

The scientific goal of `Eta-TSOpt` is to outperform single-algorithm TS locators across all three mechanistic regimes:
1. **Known Transition States:** Rapidly solved via 3D conserved-core template projection, geodesic spectator relaxation, and direct Partitioned Rational Function Optimization (P-RFO) in ~10 to 20 gradient evaluations.
2. **Similar / Electronically or Sterically Shifted Transition States:** Solved via Morse-weighted geodesic redundant internal coordinates, parallel relaxed 2N active-subspace Hessian probing, and a clean-room two-phase bracketed bisection ridge scanner (`valley_climb` to `peak_bracket`) with reduced-mass and curvature-scaled step cutoffs.
3. **Completely Unknown Transition States:** Solved by either diffing Reactant and Product graphs against a motif-indexed statistical TS distance/angle/dihedral database (seeding a pseudo-similar TS guess) or falling back to blind full-space geodesic Lanczos-RFO / IDPP-seeded Climbing-Image NEB.

---

## 2. Hard Engineering, Licensing & Clean-Room Constraints

EVERY HACF agent, planner, coder, and PR reviewer operating on `Eta-TSOpt` MUST enforce these five rules without exception:

1. **Strict Permissive Licensing (MIT):**
   - `Eta-TSOpt` is licensed under the **MIT License**.
   - Permitted runtime and build dependencies: MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, ISC, PSF (e.g., `numpy`, `scipy`, `pydantic`, `pyyaml`, `rdkit`, `networkx`).
   - **FORBIDDEN dependencies in `pyproject.toml` and imports:** `ase` (LGPL-2.1+), `xtb-python` if GPL/LGPL-bound in static linking, or any GPL/AGPL/LGPL package.
2. **External Runtime Calculator Isolation (Borrowing from `Eta-RxnCat`):**
   - Inspect `Eta-RxnCat` (`github.com/tjmustard/Eta-RxnCat`) to mirror its exact data structures, molecule/XYZ schemas, and external calculator adapter patterns for **UMA (OMol25 via `fairchem-core`)** and **GFN2-xTB (`xtb` CLI binary or `tblite`)**.
   - Do **NOT** vendor, bundle, or hard-require `fairchem-core` or `xtb` inside `Eta-TSOpt` core dependencies. Implement runtime availability checks and lazy subprocess/dynamic-import adapters (with clear installation instructions if missing) so `Eta-TSOpt` installs cleanly anywhere without pulling copyleft packages into the repository.
   - Any MIT/BSD/Apache code snippets adapted from `Eta-RxnCat` must carry explicit attribution comments referencing `Eta-RxnCat`.
3. **Clean-Room Rule for Legacy `Eta_Scripts`:**
   - Do **NOT** inspect, read, copy, or reference legacy `Eta_Scripts` files. The bracketed bisection scanner (`eta_tsopt/scan.py`) is implemented purely from the mathematical specification in `v0.2.0.md`.
4. **Scientific Integrity & Verification:**
   - Every claimed TS convergence in benchmarks (`v0.8.0` and `v0.9.x`) must pass **three** checks: (a) gradient norm convergence ($f_{\max} < 0.02\text{ eV/\AA}$), (b) exactly **one** imaginary vibrational frequency ($\nu_{\text{imag}} < -50\text{ cm}^{-1}$), and (c) Intrinsic Reaction Coordinate (IRC) or mass-weighted mode-nudge descent connecting the intended Reactant and Product basins.
5. **Reproducibility & Determinism:**
   - All random seeds, convergence thresholds, step cutoffs, and calculator versions must be serialized into JSON/YAML run manifests.

---

## 3. Repository Layout

```text
Eta-TSOpt/
├── LICENSE                          # MIT License
├── pyproject.toml                   # uv / hatchling build config (zero copyleft deps)
├── README.md                        # Overview, architecture, installation, quickstart
├── docs/
│   ├── Eta-TSOpt_Living_Master_Plan.md
│   └── handoff/                     # Version handoff specs (v0.1.0 through v1.0.0)
├── src/
│   └── eta_tsopt/
│       ├── __init__.py
│       ├── types.py                 # Molecule, ReactionSystem, TSResult, MotifEntry schemas
│       ├── calculators/
│       │   ├── __init__.py
│       │   ├── base.py              # Abstract CalculatorProtocol (energy, gradient, hessian)
│       │   ├── analytical.py        # Muller-Brown & LEPS analytical 2D/3D test surfaces
│       │   ├── xtb_cli.py           # Subprocess GFN2-xTB adapter (Eta-RxnCat compatible)
│       │   └── uma_runtime.py       # Lazy fairchem-core UMA (OMol25) MLIPPredictUnit adapter
│       ├── coords/
│       │   ├── __init__.py
│       │   ├── constants.py         # Pyykko covalent radii, IUPAC atomic masses
│       │   └── geodesic.py          # Morse-weighted Wilson B-matrix, SVD B+, back-transform
│       ├── opt/
│       │   ├── __init__.py
│       │   ├── minimize.py          # Geodesic L-BFGS & constrained orthogonal relaxation
│       │   ├── prfo.py              # Partitioned Rational Function Optimization (P-RFO)
│       │   ├── lanczos.py           # Blind iterative Lanczos/Davidson lowest-eigenpair solver
│       │   ├── neb_idpp.py          # IDPP geodesic interpolation + Climbing-Image NEB
│       │   └── irc.py               # Mass-weighted Euler/Page-McIver IRC & mode-nudge verifier
│       ├── scan/
│       │   ├── __init__.py
│       │   └── bisection.py         # Clean-room 2-phase Persistent OTS bracketed bisection
│       ├── probe/
│       │   ├── __init__.py
│       │   └── subspace_2n.py       # Parallel rigid & relaxed 2N active-subspace Hessian probe
│       ├── library/
│       │   ├── __init__.py
│       │   ├── schema.py            # MotifEntry, CoreTemplate3D, StatisticalPrior schemas
│       │   ├── miner.py             # Offline Transition1x & literature SI statistical extractor
│       │   ├── matcher.py           # 1-shell reaction-center SMARTS/graph matcher + Hammond shift
│       │   ├── projection.py        # 3D conserved-core Kabsch/geodesic projector
│       │   └── data/
│       │       ├── motif_priors.json       # Aggregated statistical TS distances/angles/dihedrals
│       │       └── conserved_cores.json    # Curated 3D active-site TS templates
│       ├── router/
│       │   ├── __init__.py
│       │   └── universal.py         # Confidence-gated Tier 1 -> 1.5 -> 2 -> 3 universal solver
│       └── cli.py                   # Typer/argparse CLI for optimize, benchmark, and library-update
├── benchmarks/
│   ├── dataset/
│   │   ├── manifest.yaml            # 40-reaction 4-quadrant benchmark registry
│   │   └── structures/              # Reactant, Product, and reference TS XYZ files
│   ├── runner.py                    # Standardized benchmark harness & telemetry logger
│   ├── configs/                     # YAML configs for v0.9.1 through v0.9.8 runs
│   └── results/                     # Raw JSON telemetry, summary tables, ChemRxiv manuscript draft
└── tests/
    ├── unit/
    ├── integration/
    └── e2e/
```

---

## 4. Complete Version Roadmap

| Version | Title | Core Deliverable |
| :--- | :--- | :--- |
| **`v0.1.0`** | Foundation, Calculators & Geodesic P-RFO Core | Repo scaffolding, `Eta-RxnCat`-compatible `Molecule` & external `UMA`/`GFN2-xTB` adapters, analytical PES surfaces, Morse-weighted geodesic internals (`B`, `B+`, back-transform), constrained minimizer, P-RFO, and IRC validator. |
| **`v0.2.0`** | Clean-Room Persistent OTS Bracketed Bisection Scanner | Stateful two-phase (`valley_climb` to `peak_bracket`) ridge scanner, reduced-mass and curvature-scaled step floor, covalent-radii topology watchdogs, supporting both Cartesian/Z-matrix (**A1**) and Geodesic (**A2**) modes. |
| **`v0.3.0`** | Parallel $2N$ Active-Subspace Hessian Probing | Parallel rigid (**A3**) and relaxed (**A4**) $\pm\delta$ central-difference stencils in geodesic internals, $N\times N$ adiabatic subspace Hessian assembly, spectator RMSD rotamer-slip detector, and direct P-RFO jump vs. bisection branching. |
| **`v0.4.0`** | Blind Full-Space Geodesic Lanczos-RFO & IDPP CI-NEB | Blind single-ended iterative Lanczos/Davidson lowest-eigenpair RFO (**B0** / Tier 3) and double-ended IDPP geodesic interpolation + Climbing-Image NEB (**B1**). |
| **`v0.5.0`** | Motif-Indexed TS Distance/Angle/Dihedral Prior Table | 1-shell reaction-center graph/SMARTS indexer, offline statistical miner (Transition1x + organometallic SI), R/P graph-diff Tier 1.5 geometry seeding, and binary `hammond_shift` ablation toggle (**A6a** vs. **A6b**). |
| **`v0.6.0`** | Conserved-Core 3D Template Projection & Initial Router | 3D conserved-core alignment and geodesic spectator relaxation (**Tier 1**), post-IRC self-improving table update loop, and initial Tier 1 to 1.5 to 2 to 3 router (**A5**). |
| **`v0.7.0`** | Comprehensive TS Library Expansion & Geometric Tooling | Expanding `motif_priors.json` and `conserved_cores.json` across organic and transition-metal classes (Rh, Pd, Pt, Ir, Ru, Ni), adding angle/dihedral/ring-pucker priors and automated motif validation tools. |
| **`v0.8.0`** | Curating & Verifying the 40-Reaction Benchmark Suite | Assembling 40 diverse reactions across 4 quadrants, optimizing and IRC-verifying ground-truth reference TSs on both **GFN2-xTB** and **UMA (OMol25)**, and freezing `benchmarks/dataset/manifest.yaml`. |
| **`v0.9.0`** | Benchmark Harness, Telemetry & Ablation Infrastructure | Standardized multi-worker benchmark runner recording gradient calls, Hessian calls, parallel wall-clock time, convergence rate, TS heavy-atom RMSD, and IRC verification pass/fail. |
| **`v0.9.1`** | Benchmark Run: Persistent OTS Scanner (`v0.2.0` Methods) | Full 40-reaction x 2-calculator (xTB + UMA) evaluation of **A1** (Cartesian/Z-matrix bisection) and **A2** (Geodesic bisection). |
| **`v0.9.2`** | Benchmark Run: $2N$ Subspace Probing (`v0.3.0` Methods) | Full 40-reaction x 2-calculator evaluation of **A3** (Rigid $2N$ + bisection) and **A4** (Relaxed adiabatic $2N$ + P-RFO jump / bisection). |
| **`v0.9.3`** | Benchmark Run: Blind Baselines (`v0.4.0` Methods) | Full 40-reaction x 2-calculator evaluation of **B0** (Blind geodesic Lanczos-RFO) and **B1** (IDPP + CI-NEB). |
| **`v0.9.4`** | Benchmark Run: Motif Table Seeding (`v0.5.0` Methods) | Full 40-reaction x 2-calculator evaluation of **A6a** (Unshifted motif table seeding + Tier 2) and **A6b** (Hammond-shifted motif table seeding + Tier 2). |
| **`v0.9.5`** | Benchmark Run: Conserved-Core & Full Pipeline (`v0.6.0` Methods) | Full 40-reaction x 2-calculator evaluation of **Tier 1** (3D conserved-core projection) and **A5** (End-to-end universal cascade). |
| **`v0.9.6`** | Benchmark Run: Expanded Library Impact (`v0.7.0` Methods) | Re-running **A5** and **A6** with the expanded `v0.7.0` transition-metal and organic library to quantify coverage and speed gains from library growth. |
| **`v0.9.7`** | Cross-Regime Sensitivity & Failure-Mode Stress Tests | Stress testing rotamer slip, dissociated-fragment separation ($3.0\text{--}5.0\text{ \AA}$), high-strain metallacycles, and step-floor sensitivity across elements H through Au. |
| **`v0.9.8`** | Comparative Statistical Synthesis & Decision Boundary Modeling | Cross-method statistical aggregation across all `v0.9.1`–`v0.9.7` runs; deriving empirical regime boundaries (input metadata + molecular/electronic descriptors vs. optimal method). |
| **`v0.9.9`** | Publication-Grade ChemRxiv Manuscript & Technical Blog Draft | Generating publication-ready figures, summary tables, and complete Markdown manuscript suitable for ChemRxiv preprint submission and technical blog publication. |
| **`v1.0.0`** | Production Universal TS Optimizer & `Eta-RxnCat` Integration | Production release featuring the data-driven optimal method selector (trained/calibrated on `v0.9.8` empirical decision boundaries), CLI, full documentation, and clean `Eta-RxnCat` / ADA integration package. |

---

## 5. Living Master Plan (`docs/Eta-TSOpt_Living_Master_Plan.md`)

Maintain this exact file in `docs/Eta-TSOpt_Living_Master_Plan.md` and update it at the completion of every version milestone:

```markdown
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
5. Execute `v0.5.0` - `v0.7.0`: Build motif prior table (`A6a`/`A6b`), 3D conserved-core projector (`Tier 1`), initial router (`A5`), and expand the organometallic/organic TS library.
6. Execute `v0.8.0` - `v0.9.9`: Curate 40 IRC-verified TSs on xTB and UMA, run point-release benchmarks `v0.9.1` through `v0.9.8`, and draft the ChemRxiv paper (`v0.9.9`).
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
```
