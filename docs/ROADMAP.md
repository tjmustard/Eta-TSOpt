# Roadmap

The version specs are in `docs/handoff/`, and the living plan is
`docs/Eta-TSOpt_Living_Master_Plan.md`.

## Built

- v0.1.0: Foundation, Calculators & Geodesic P-RFO Core
- v0.2.0: Clean-Room Persistent OTS Bracketed Bisection Scanner
- v0.3.0: Parallel 2N Active-Subspace Hessian Probing
- v0.4.0: Blind Full-Space Geodesic Lanczos-RFO & IDPP CI-NEB
- v0.5.0: Motif-Indexed TS Distance/Angle/Dihedral Prior Table
- v0.6.0: Conserved-Core 3D Template Projection & Initial Router
- v0.7.0: Comprehensive TS Library Expansion & Geometric Tooling (Pd metal panel only; Ni, Pt/Ir, Rh and Ru move to v0.8.0)

## Planned

- v0.8.0: Ni, Pt/Ir, Rh & Ru Metal Panels; Curating & Verifying the 40-Reaction Benchmark Suite
  - Parallel bands: a `--workers N` option (default 1, today's behaviour) in the preview and panel tools, outside the package code. The one-attempt file is created atomically. A job declares about 512 MB + 384 MB per worker. Longest cases run first. A ~25-min proof job runs short cases serially and in parallel and requires byte-for-byte identical results, wall-time fields aside. Expected 4-7x with 8 workers.
    - Source: the lead's read-only feasibility study, 2026-12-16 (local research record parallel-bands/REPORT.md).
  - TS inspection and batch review report (REQ-001): static, local-first HTML plus a CLI (e.g. `review-batch`). Views: a batch pass/fail table; a 3D viewer with the imaginary mode animated and active/spectator atoms marked; trajectory playback; active-coordinate tables compared across methods; side-by-side failure inspection; and an exported approve/reject/flag decision file. It is the tool for v0.8.0's own per-case TJ approvals (the TS-check rules) and new metal panels, and it replaces the hand-built verdict pages; the open-library sibling (under v1.0.0) reuses it. Fit check (viewer licence, overlap, decision file, size) is still owed; the line promises no viewer library.
    - Requested by the open library (Eta-OTSLib, a sibling project, not a dependency of Eta-TSOpt). Source: TJ's planning handoff TSOpt_Review_UI_Handoff.md (2026-12-16).
  - Bounded execution, clean interrupt and resume, and deterministic failure reason codes (REQ-003). Parallel bands needs the same bounds and clean stop, and both can share one slice.
    - Requested by the open library (Eta-OTSLib, a sibling project, not a dependency of Eta-TSOpt). Source: TJ's planning note Eta-TSOpt_Requests_from_OTSLib.md (2026-12-16).
  - An active-atom imaginary-mode localization metric, plus helpers to compare methods (REQ-004). The review report shows active and spectator atoms and compares methods across runs, and v0.8.0's check-rule review needs the same measure; any threshold is still approved by TJ case by case.
    - Requested by the open library (Eta-OTSLib, a sibling project, not a dependency of Eta-TSOpt). Source: TJ's planning note Eta-TSOpt_Requests_from_OTSLib.md (2026-12-16).
  - Review of three TS-check rules that rejected real-looking saddles on the v0.7.0 Pd panel (v0.7.0 still reports these runs as FAIL):
    - A tolerance band on the metal-C bond cutoff in the IRC reaction match: pd_oa_arcl/OMe's saddle (-233.7 cm-1) failed because a Pd-C contact at the IRC end was 2.53506 A against the 2.535 A cutoff (1.30 x covalent radii).
    - Accepting a pi-complex isomer of the declared product: pd_re_arar/F, pd_re_arar/CF3, pd_re_arn/Me and pd_re_arar/H gave single-imaginary saddles (-176 to -243 cm-1) whose IRC ended at a different Pd pi-complex of the right product.
    - A distinctness rule scaled to the surface for near-barrierless cases: pd_oa_ari/Me, pd_oa_ari/F and pd_re_arar/OMe failed because an IRC end lay within 0.1 A of the saddle (0.0096, 0.009 and 0.0991 A).
    - Each loosened rule needs TJ's approval case by case (no fixed floors) and a held-out check, so it is not tuned on the runs that failed. Work starts only after v0.7.0 ships.
    - Source: the lead's check of TJ's notes on the Pd panel, 2026-12-16 (local research record tj-notes-check-20261216.md).
  - Open from v0.7.0 (reported, not fixed in that release):
    - Two Pd cores are `eligible=False` on their own reactant, so the router will not use them as Tier 1 templates: pd0_pph3x2_arcl_oa_v1 (fit 0.59 A) and pd2_pph3x2_arpyrrolyl_re_v1 (fit 0.81 A), against the 0.5 A fit ceiling (CORE_FIT_RMSD_MAX_ANG).
    - The pd_re_arn/H refine is a 2-cycle with no fixed point (the R45 settle rule).
    - ARAR blocks print `lowest6=none`, because every arar case fails.
    - The 14 `probe:*` limits name the probe's outcome, not its cap, because the router's probe record holds no relax_stop_reason. Fixing it needs router recording and reruns.
    - The Pd held-out (2-chloropyridine oxidative addition) has no transition state, because GFN2 binds the pyridine N to Pd in its reactant relax. v0.8.0 needs a held-out that relaxes, before any Pd prior or core is gated.
    - A tighter-convergence test, parked for v0.8.0. It is costed first: a frequency calculation may cost more than the optimization it checks.
- v0.9.0: Benchmark Harness, Telemetry & Ablation Infrastructure
  - Requested by the open library (Eta-OTSLib, a sibling project, not a dependency of Eta-TSOpt), REQ-005: a standard export of trajectories, Hessians, normal modes and optional wavefunction data. Reason: the benchmark harness and telemetry need one export format. Source: TJ's planning note Eta-TSOpt_Requests_from_OTSLib.md (2026-12-16).
- v0.9.1: Benchmark Run: Persistent OTS Scanner (v0.2.0 Methods)
- v0.9.2: Benchmark Run: 2N Subspace Probing (v0.3.0 Methods)
- v0.9.3: Benchmark Run: Blind Baselines (v0.4.0 Methods)
- v0.9.4: Benchmark Run: Motif Table Seeding (v0.5.0 Methods)
- v0.9.5: Benchmark Run: Conserved-Core & Full Pipeline (v0.6.0 Methods)
- v0.9.6: Benchmark Run: Expanded Library Impact (v0.7.0 Methods: guess and scan, each run alone)
- v0.9.7: Cross-Regime Sensitivity & Failure-Mode Stress Tests
- v0.9.8: Comparative Statistical Synthesis & Decision Boundary Modeling
- v0.9.9: Publication-Grade ChemRxiv Manuscript & Technical Blog Draft
- v1.0.0: Production Universal TS Optimizer & Eta-RxnCat Integration; the router's stage order is chosen per reaction class from measured success against cost (gradients, Hessians, wall time), using the v0.9.8 decision-boundary result, with the mapped TS (Tier 1 template) first when a template exists
  - Requested by the open library (Eta-OTSLib, a sibling project, not a dependency of Eta-TSOpt), REQ-002: seeded TS search from SMARTS/SMIRKS reaction templates plus distance priors. Reason: v1.0.0's router chooses per reaction class and uses the mapped template first; template seeding belongs with it. Source: TJ's planning note Eta-TSOpt_Requests_from_OTSLib.md (2026-12-16).
  - Then, as a separate sibling project: an open transition-state library built on TS (feasibility study first; TJ decides whether it is created). TS stays the tool for finding transition states; the library is its own project.
