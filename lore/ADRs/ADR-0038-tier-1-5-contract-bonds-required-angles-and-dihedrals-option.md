**Context.** The handoff's Tier 1.5 (§3) holds the active primitives at q_target on the IDPP midpoint and hands the relaxed guess to Subspace2NProber. The red team found that the shipped table seeds none of the AC reactions if any coupled angle or dihedral miss is fatal (F1), that the prober raises on an active angle above 175° (F2), that the relaxation was unspecified (F8), and that collisions of bonded pairs went unchecked (F16).

**Decision (PROPOSED, resolve, release-0.5.0 §5.5).**
- A prior is required for every forming and breaking bond, else `no_prior` naming the keys. Coupled angles and dihedrals are seeded when a prior exists, otherwise left free and listed (`unseeded`).
- An angle is kept only if its target lies in (DELTA_ANGULAR_RAD, LINEAR_ANGLE_DEG − DELTA_ANGULAR_RAD], the prober's own constants; else `excluded: near_linear`. The audited probe guard is not changed.
- The seed relaxes on the caller's objective to FMAX_PHYSICAL with the active primitives frozen; the prober's default pre_relax tightens to FMAX_PROBE.
- Stated floors: non-bonded >= 1.2 Å, bonded >= 0.6 × covalent sum, active deviation <= 1e-6.
- Every failure is a stop reason in TIER15_STOP_REASONS (extending ADR-0008 as ADR-0030 did); only bad arguments raise.

**Consequences.** The cited bonds alone can seed SN2 and Pd; uncited angles never block or invent. TJ is told on an update row; he may make any angle miss fatal instead.
