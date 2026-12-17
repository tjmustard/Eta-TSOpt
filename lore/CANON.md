<!-- lore:ADR-0071 -->
**Context.** TJ's intent for how the TS methods are benchmarked and ordered (advisor row qitem-20261214022545-898035422b1ae9a2, 12-14). TJ, verbatim: "My understanding of the versions plan was each version would implement one method, then test each against each other to determine which is best for each chemistry/reaction type. Or what order the approaches should run in. Balancing the cheapest and likely least likely to find the TS and the more expensive but more likely to find the TS. The order could change due to chemistry/reaction. Likely the mapped TS will be best and fastest, but if the TS isn't known then the others would try." Asked whether to send it to TS as an intent record: "Yes send it."

The advisor's findings that motivate it (12-14, from the v2 Pd export and the router source): the Pd panel ran the fallback cascade, not a head-to-head, so it cannot rank methods; 2:direct failed with relaxation_failed in 26/26 runs in the v0.6.0 standard router; most Br/I scans also failed with relaxation_failed, probably from the frozen-primitive constrained relaxation used by the prober (relaxed mode) and the A2 scanner.

**Decision (PROPOSED, orch-lead handoff qitem-20261214022619-5a6f02e5).**
- **One method per version, each benchmarked alone.** Same start, same budget, same success test.
- **guess and scan count as methods** (added in v0.7.0 by OPR.0.7.0.23, c1c3891). Both are named in v0.9.6 (Expanded Library Impact), each run alone. TJ, 12-14 ~02:35Z: "Fold into v0.9.6 (Rec)". No new v0.9.x versions are added, and the numbering is unchanged.
- **The mapped TS (Tier 1 template) runs first when a template exists.**
- **The router's stage order becomes per reaction class**, chosen by measured success rate against cost (gradients, Hessians and wall time). The cheap, less likely methods run before the expensive, more likely ones. This uses the v0.9.8 decision-boundary result.
- **v1.0.0 ships that adaptive order.** The order is hard-coded today; the roadmap now says the router will use the v0.9.8 result.

**Why:** TJ, verbatim above (12-14 ~02:40Z). The benchmark has to rank methods head-to-head per chemistry before any router order can be justified by measurement.

**Consequences.** v0.9.6 names guess and scan runs; v1.0.0 carries the adaptive router order (docs/ROADMAP.md). No code changes follow from this record. The v0.7.0 corrections (relaxation_failed, the two irc_not_verified near-misses, re_arar, re_arn) are not in scope here and come as TJ's separate decisions.
<!-- /lore:ADR-0071 -->
<!-- lore:ADR-0072 -->
**Scan initial step scales inversely with the mass of the elements in the step.**

TJ, verbatim (2026-12-14, decision 5): "Initial step sizes need to be inversely proportional to mass of elements involved in the steps. Heavier elements (I and Br) need to start with smaller step sizes than lighter elements (Cl and F)."

**Rule.** With no caller `initial_step` and a direction over bonds only:

`s0 = min(max(0.1, 2 × step_cutoff), K_INIT / m_w)`

- `m_w = Σ u_i² (m_a + m_b)_i` over the active bonds, on ADR-0017's isotopic mass basis.
- `K_INIT = 5.8 Å·Da`. TJ: Q1 "A: yes (Rec)", TQ1 "A: smaller of the two (Rec)".
- On the first v0.7.0 Pd panel's relaxed run diffs this gives C–Cl OA 0.10 Å, C–Br 0.061 Å and C–I 0.043 Å.
- Every pair lighter than the Pd–Cl anchor keeps today's step.
- A direction with an angle or dihedral keeps today's default.

Amends ADR-0017's default initial step. ADR-0017's cutoff is unchanged.

**Why.** Every v0.7.0 Pd scan started at the 0.1 Å floor whatever the halide (all 23 records, `initial_step_resolved: 0.1`).

K_INIT is anchored, not fitted to outcomes: the C–Cl OA keeps the 0.10 Å where its verified runs started. It was chosen on this panel, so the panel re-run is in-sample for it. The Pd held-out is reported on its own line as the out-of-sample evidence.

Source: mission release-0.7.0 §2.4 R32 (C1, F3, F12, F15), R33, R34; slice OPR.0.7.0.41 item 4.
<!-- /lore:ADR-0072 -->
<!-- lore:ADR-0073 -->
**The band stays sparse; a zoom band is added only when its peak is ill-defined.**

TJ, verbatim (2026-12-14, decision 7): "More images only if the energy surface is too flat. If a peak is not easy to determine from a sparse NEB add more images."

**The test, at refinement level L,** on a converged band with K interior images:
- **Peak:** the highest interior image `p`.
- **Ill-defined** when either of these holds:
  - **edge:** `p` is the first or last interior image and the adjacent end is the original reactant or product. A zoom's window end that is a parent image is not an original end, and there the margin alone decides;
  - **margin:** `E[p] − max(E[p−1], E[p+1]) < ΔE_ill(L)`, with `ΔE_ill(L) = max(0.5 × (Δs_L / Δs_0)², 0.005)` kcal/mol. Δs is the level's mean arc-length spacing between adjacent images (Å, the band's own Cartesian rows), and Δs_0 is the first band's.
- TJ's answers: Q2 "A: 0.5 kcal/mol + edge (Rec)", Q3 + TQ3 "Zoom band + scaled", TQ6 "A" (floor 0.005 kcal/mol, at most 2 zooms).

**The zoom.** When the peak is ill-defined, a new CI-NEB runs only between the peak's two neighbouring images:
- the two neighbours are held fixed and not relaxed;
- K = 9 interior images are placed by arc length along p−1, p, p+1;
- the climbing image is on, at the driver's existing settings;
- at most `BAND_MAX_REFINEMENTS = 2` zooms run;
- an edge peak zooms between the band end and the peak's inner neighbour.

**The hand-off** is the climbing image of the last converged level, else its highest image. The profile, the barrier and `image_energies_eh` stay the first band's. A band still ill-defined after two zooms is recorded `peak_ill_defined: true`, not hidden.

**Why these numbers.**
- **0.5 kcal/mol** was measured on the 24 converged first-panel Pd bands. The three verified runs have peak-minus-neighbour 2.46, 0.74 and 0.76 kcal/mol, so 0.5 refines none of them. It flags arbr/F (0.29), ari/H (0.06), and arar/F and arar/H (edge peaks at 0.38 and 0.23).
- **The spacing scale:** near a smooth top the margin falls with the square of the image spacing. A fixed 0.5 would therefore fail every zoomed band by construction (red team F2, Appendix A1).
- **The floor, 0.005 kcal/mol** (about 8e-6 Eh, roughly 8× GFN2's SCC energy convergence at `--acc 1.0`), keeps a second zoom from calling a peak clear on energy noise (TQ6).
- **What it means:** a smooth, genuinely flat top fails at every level and ends `peak_ill_defined: true`, as TJ's "too flat" should. A one-image spike is not flagged.

**Stated limits.**
- The threshold was chosen on the same panel the re-run scores, so the 25 runs are in-sample for it. The Pd held-out, reported on its own line, is the out-of-sample evidence (red team F12).
- The zoom is local: a lower hump elsewhere on the band is never refined.

Source: mission release-0.7.0 §2.4 R32 (C2, C3, F2, F12, F17), R33, R35; slice OPR.0.7.0.43.
<!-- /lore:ADR-0073 -->
<!-- lore:ADR-0074 -->
**A constrained relaxation in the probe and the scan may take 500 steps, not 200.**

TJ, verbatim (2026-12-14, decision 1): "Diagnose + fix in v0.7.0 (Rec)".

**Rule.** The step cap of each constrained relaxation (the active primitives frozen) is a single named constant, `MAX_RELAX_STEPS = 500` in `eta_tsopt.scan.bisection` and exported from `eta_tsopt.scan`.

- It is the default `max_relax_steps` of the scanners (`_BracketedScanner.__init__`, so both A1 and A2) and of `Subspace2NProber.__init__`. Its every default caller takes it: the router's `2:direct` and `scan` stages, Case B's default scanner and Tier 1.5's seed handoff.
- A caller's explicit `max_relax_steps` still wins.
- `GeodesicMinimizer`'s own default `max_steps` (200) is unchanged, as are the thresholds (`FMAX_SCAN`, `FMAX_PROBE`), the trust radius, the identity start Hessian and the frozen constraint.

Amends ADR-0019's "at most `max_relax_steps` (200)" to 500. Everything else in ADR-0019 is unchanged, and a relaxation that hits the cap still stops the scan with `relaxation_failed`.

**Why.** `DIAGNOSIS3.md` (slice 36, audited PASS at `dfff3c7`) replayed the first failing relaxation of the probe and of the scan on `pd_oa_arcl/Me`, `pd_oa_arbr/H` and `pd_oa_ari/H`, and every figure matched the record.

- All six stop on the 200-step cap (`max_steps`) with gmax still above threshold.
- With a 1000-step cap and nothing else changed, all six converge, in 209 to 283 steps, on the same path for the first 200 steps.
- Raising the threshold or starting from an exact Hessian does not fix all six.
- Dropping the constraint converges them too, but leaves the constrained surface (1e-3 to 2.5e-2 Eh lower), so the constraint is kept.
- 500 is above the largest count seen (283) with room for displaced probe tasks and later scan points, which were not replayed.

**Cost.** A relaxation that still fails now spends up to 501 gradients instead of 201.

**Refuted if** a relaxation on the v0.7.0 Pd panel re-run (slice 46) needs more than 500 steps or does not converge. That is a question for TJ. The cap is not raised again without his decision.

Source: mission release-0.7.0 §2.4 R31, R32 (slice 45, W01), R36; slice OPR.0.7.0.45; `research/cores/v0.7.0/DIAGNOSIS3.md` @ `dfff3c7`.
<!-- /lore:ADR-0074 -->
<!-- lore:ADR-0075 -->
**The band's end-point relaxation may take 500 steps, not 200 (amends ADR-0074's scope).**

TJ, verbatim (2026-12-14, advisor row `qitem-20261214190343-64d03a9a`): "A: Pyrrolyl, cap 500 (Rec)".

**Rule.** The step cap of each end-point relaxation in `research/cores/v0.7.0/tools/band_guess.py` (`run_band`, the reactant and the product relax before the band) is a single named constant, `END_RELAX_MAX_STEPS = 500`, in that file, passed as `max_steps=` to those two `GeodesicMinimizer`s.

- It is a research tool's setting. The package (`src/eta_tsopt`, the only thing the wheel ships) is unchanged, so no library or eta caller sees it.
- `GeodesicMinimizer`'s own default `max_steps` (200) is unchanged, as are `FMAX_PHYSICAL`, the trust radius, the start Hessian and every other caller.
- `MAX_RELAX_STEPS` (ADR-0074, the constrained relaxation in the probe and the scan) stays a separate constant. The two are equal today; a change to one does not move the other.

Amends ADR-0074, whose rule covered the probe and the scan only and kept every other relaxation at 200. Everything else in ADR-0074 is unchanged. An end relaxation that still hits the cap is recorded as today (`relax_converged: false`, its path in `r.relax.xyz` or `p.relax.xyz`); the band still runs.

**Why.** Slice 44's donor job (`ts-v070-slice44-donor`, `research/cores/v0.7.0/arn-fix/ARN_FIX.md`, section "Donor pyrrolyl") kept the pyrrolyl N off the cis P on all 10 `pd_re_arn` ends (C8 guard `ok`), but OMe p and F p stopped at 201 gradient calls, the 200-step cap. The same cap stopped the constrained relaxations ADR-0074 fixed, and those converged in 209–283 steps. TJ chose to re-run pyrrolyl with the end relax at 500.

**What it does not change.** `max_steps` is tested only after the convergence test (`src/eta_tsopt/opt/minimize.py`, the step loop), and appears in no frame and no `band.json` key. An end that converged within 200 steps takes the same path and writes the same files. Slice 44 checks this with no calculator (a unit test, cap 200 against 500) and in its GFN2 job (the 8 pyrrolyl ends that converged under 200 reproduce their gradient counts and coordinates).

**Cost.** An end relaxation that still fails now spends up to 501 gradients instead of 201. Of the 11 tracked `band.json` records, only `ru_22_form/H` (a closed Ru record, both ends at 201) hit the old cap.

**Refuted if** an end relaxation on the v0.7.0 Pd panel re-run (slice 46) stops at 500. Slice 46 names each such end; it is a question for TJ, and the cap is not raised again without his decision.

Source: mission release-0.7.0 §2.4 R41; slice OPR.0.7.0.44 (items 3–6, R41); `research/cores/v0.7.0/arn-fix/ARN_FIX.md` @ `c38b6ca`.
<!-- /lore:ADR-0075 -->
