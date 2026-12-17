# Phase G measurements (not a gate attempt)

<!-- BEGIN GENERATED: measure -->
```text
MEASURE 1 pd_oa_arcl exit=0 stop=max_hessian_refreshes outcome=not_verified:not_converged grad=11 hess=4 fd_grad=504 wall_s=14.447
  declared_reaction_match=null
  irc=null
  irc_reaction_match=null
  prfo.converged=false
  prfo.energy_ha=-32.6164
  prfo.error=null
  prfo.followed_eigenvalue.n=11 prfo.followed_eigenvalue.last=-0.0133495
  prfo.n_hessian_refreshes=3
  prfo.n_negative_eigenvalues.n=12 prfo.n_negative_eigenvalues.last=2
  prfo.n_steps=11
  prfo.stop_reason=max_hessian_refreshes
  prfo.trust_radius_final=0.15
MEASURE 1 rh_52_re exit=0 stop=max_hessian_refreshes outcome=not_verified:not_converged grad=25 hess=4 fd_grad=744 wall_s=36.815
  declared_reaction_match=null
  irc=null
  irc_reaction_match=null
  prfo.converged=false
  prfo.energy_ha=-49.6645
  prfo.error=null
  prfo.followed_eigenvalue.n=25 prfo.followed_eigenvalue.last=-0.0115849
  prfo.n_hessian_refreshes=3
  prfo.n_negative_eigenvalues.n=26 prfo.n_negative_eigenvalues.last=2
  prfo.n_steps=25
  prfo.stop_reason=max_hessian_refreshes
  prfo.trust_radius_final=0.15
MEASURE 2 pd_oa_arcl exit=0 stop=relaxation_failed outcome=scan:relaxation_failed grad=666 hess=0 fd_grad=0 wall_s=248.26
  scan.actives=[{action:breaking,atoms:[0,1]},{action:breaking,atoms:[2,12]}]
  scan.best_displacement=-0.4
  scan.best_energy_eh=-32.6064
  scan.best_index=7
  scan.bracket=[-0.5,-0.3]
  scan.bystander_pair=null
  scan.converged=false
  scan.direction=[0.707107,0.707107]
  scan.error=null
  scan.final_step=0.1
  scan.initial_step_resolved=0.1
  scan.n_records=9
  scan.q0_active_values=[1.74282,3.01391]
  scan.records.n=9
  scan.step_cutoff=0.0203556
  scan.stop_reason=relaxation_failed
MEASURE 2 ni_oa_arcl exit=0 stop=relaxation_failed outcome=scan:relaxation_failed grad=836 hess=0 fd_grad=0 wall_s=277.036
  scan.actives=[{action:forming,atoms:[0,12]},{action:breaking,atoms:[0,1]},{action:breaking,atoms:[2,12]}]
  scan.best_displacement=0.7
  scan.best_energy_eh=-32.8443
  scan.best_index=7
  scan.bracket=[0.6,0.8]
  scan.bystander_pair=null
  scan.converged=false
  scan.direction=[-0.57735,0.57735,0.57735]
  scan.error=null
  scan.final_step=0.1
  scan.initial_step_resolved=0.1
  scan.n_records=9
  scan.q0_active_values=[2.25432,1.73825,2.32285]
  scan.records.n=9
  scan.step_cutoff=0.0258331
  scan.stop_reason=relaxation_failed
MEASURE 2 rh_52_re exit=0 stop=bystander_bond_cleaved outcome=scan:bystander_bond_cleaved grad=299 hess=0 fd_grad=0 wall_s=187.619
  scan.actives=[{action:forming,atoms:[0,12]},{action:breaking,atoms:[0,27]},{action:breaking,atoms:[12,27]}]
  scan.best_displacement=0.1
  scan.best_energy_eh=-49.6844
  scan.best_index=1
  scan.bracket=[0,0.2]
  scan.bystander_pair=[1,27]
  scan.converged=false
  scan.direction=[-0.57735,0.57735,0.57735]
  scan.error=null
  scan.final_step=0.1
  scan.initial_step_resolved=0.1
  scan.n_records=3
  scan.q0_active_values=[3.55166,2.07384,1.98152]
  scan.records=[{active_values:[3.55166,2.07384,1.98152],displacement:0,energy_eh:-49.6868,outcome:start,phase:pre_relax,relax_converged:true,step_idx:0},{active_values:[3.49393,2.13157,2.03925],displacement:0.1,energy_eh:-49.6844,outcome:uphill,phase:valley_climb,relax_converged:true,step_idx:1},{active_values:[3.43619,2.18931,2.09699],displacement:0.2,energy_eh:-49.6789,outcome:stopped,phase:peak_bracket,relax_converged:true,step_idx:2}]
  scan.step_cutoff=0.0208867
  scan.stop_reason=bystander_bond_cleaved
MEASURE 3 rh_52_re exit=0 stop=max_steps outcome=relaxation_failed grad=402 hess=0 fd_grad=0 wall_s=256.522
  actives=[{action:forming,atoms:[0,12]},{action:forming,atoms:[13,27]},{action:forming,atoms:[26,27]},{action:breaking,atoms:[1,27]}]
  probe.converged=false
  probe.decision=null
  probe.error=relaxation stopped on max_steps, gradient max 8.064e-05
  probe.failed_task=x0
  probe.n_grad_calls=201
  probe.stop_reason=relaxation_failed
  product_active_values=[1.51028,1.84109,1.68337,3.65999]
  relax.converged=false
  relax.energy_eh=-49.665
  relax.error=null
  relax.gradient_max=8.0639e-05
  relax.n_rejected=4
  relax.n_steps=200
  relax.stop_reason=max_steps
  relax.trust_radius_final=0.0153693
  relax.trust_radius_initial=0.15
MEASURE 4 pt_oa_sih exit=0 stop=converged outcome=falls_to_product grad=117 hess=0 fd_grad=0 wall_s=43.316
  actives=[{atoms:[0,7]}]
  constructed_si_h_ang=1.7
  distances.frozen.m_h.ang=1.56117
  distances.frozen.m_h.atoms=[15,7]
  distances.frozen.m_h.ratio=0.774774
  distances.frozen.m_si.ang=2.35656
  distances.frozen.m_si.atoms=[15,0]
  distances.frozen.m_si.ratio=0.758468
  distances.frozen.si_h.ang=1.7
  distances.frozen.si_h.atoms=[0,7]
  distances.frozen.si_h.ratio=0.883576
  distances.released.m_h.ang=1.52177
  distances.released.m_h.atoms=[15,7]
  distances.released.m_h.ratio=0.755221
  distances.released.m_si.ang=2.33542
  distances.released.m_si.atoms=[15,0]
  distances.released.m_si.ratio=0.751664
  distances.released.si_h.ang=2.69206
  distances.released.si_h.atoms=[0,7]
  distances.released.si_h.ratio=1.3992
  distances.set.m_h.ang=1.51327
  distances.set.m_h.atoms=[15,7]
  distances.set.m_h.ratio=0.751001
  distances.set.m_si.ang=2.39
  distances.set.m_si.atoms=[15,0]
  distances.set.m_si.ratio=0.769231
  distances.set.si_h.ang=1.7
  distances.set.si_h.atoms=[0,7]
  distances.set.si_h.ratio=0.883576
  frozen.converged=true
  frozen.energy_eh=-31.3074
  frozen.error=null
  frozen.gradient_max=0.000723316
  frozen.n_rejected=0
  frozen.n_steps=51
  frozen.stop_reason=converged
  frozen.trust_radius_final=0.15
  frozen.trust_radius_initial=0.15
  released.converged=true
  released.energy_eh=-31.3345
  released.error=null
  released.gradient_max=0.000702106
  released.n_rejected=0
  released.n_steps=64
  released.stop_reason=converged
  released.trust_radius_final=0.15
  released.trust_radius_initial=0.15
  released_vs_p_run.gained=[]
  released_vs_p_run.lost=[]
  released_vs_r_run.gained=[]
  released_vs_r_run.lost=[[0,7]]
MEASURE 5 ni_oa_arcl exit=1 stop=calculator_error outcome=calculator_error grad=10697 hess=0 fd_grad=0 wall_s=247.568
  band.climb_started_at=null
  band.climbing_index=null
  band.converged=false
  band.guess_image=4
  band.image_energies_eh.n=11 band.image_energies_eh.last=-32.8572
  band.max_perp_force_last=0.323728
  band.n_grad_calls=10694
  band.n_iter=1188
  band.seed_method=per_image
  band.stop_reason=calculator_error
  guess_vs_r_relaxed.gained=[[6,12]]
  guess_vs_r_relaxed.lost=[[2,12],[13,14],[17,18]]
MEASURE 5 ru_22_form exit=1 stop=calculator_error outcome=calculator_error grad=11058 hess=0 fd_grad=0 wall_s=541.215
  band.climb_started_at=null
  band.climbing_index=null
  band.converged=false
  band.guess_image=5
  band.image_energies_eh.n=11 band.image_energies_eh.last=-71.6408
  band.max_perp_force_last=0.605436
  band.n_grad_calls=11054
  band.n_iter=1228
  band.seed_method=per_image
  band.stop_reason=calculator_error
  guess_vs_r_relaxed.gained=[[6,13],[6,19],[6,25]]
  guess_vs_r_relaxed.lost.n=12 guess_vs_r_relaxed.lost.last=[27,28]
MEASURE 6 pd_oa_arcl exit=0 stop=max_steps outcome=max_steps grad=2061 hess=0 fd_grad=0 wall_s=171.628
  lanczos.converged=false
  lanczos.energy_ha=-32.6142
  lanczos.error=null
  lanczos.lambda_2.n=201 lanczos.lambda_2.last=0.274596
  lanczos.lambda_min.n=201 lanczos.lambda_min.last=-0.0205348
  lanczos.lanczos_converged.n=201 lanczos.lanczos_converged.last=false
  lanczos.lanczos_iterations.n=201 lanczos.lanczos_iterations.last=6
  lanczos.lanczos_residual.n=201 lanczos.lanczos_residual.last=0.000433906
  lanczos.n_hvp_gradient_calls.n=201 lanczos.n_hvp_gradient_calls.last=12
  lanczos.n_steps=200
  lanczos.stop_reason=max_steps
  lanczos.trust_radius_final=0.0375
MEASURE 7 ru_22_form exit=0 stop=compared outcome=compared grad=0 hess=0 fd_grad=0 wall_s=0
  compare.differ.TS_cis=[]
  compare.differ.TS_trans=[]
  compare.fixture.nhc.formula=C5H10N2
  compare.fixture.nhc.n_h_on_n=0
  compare.fixture.s_ligand.formula=C7H8N4S2
  compare.fixture.s_ligand.h_per_n_and_s=[0,0,0,0,1,1]
  compare.fixture.s_ligand.n_h_on_n=2
  compare.fixture.s_ligand.n_h_on_s=0
  compare.fixture.system.charge=0
  compare.fixture.system.electrons=232
  compare.fixture.system.formula=C15H24N6Ru1S2
  compare.fixture.system.multiplicity_1_consistent=true
  compare.fixture.system.parity=even
  compare.model=N-methyl for N-aryl and H for the alkylidene substituent are modelled differences, expected
  compare.source.TS_cis.nhc.formula=C21H26N2
  compare.source.TS_cis.nhc.n_h_on_n=0
  compare.source.TS_cis.s_ligand.formula=C7H8N4S2
  compare.source.TS_cis.s_ligand.h_per_n_and_s=[0,0,0,0,1,1]
  compare.source.TS_cis.s_ligand.n_h_on_n=2
  compare.source.TS_cis.s_ligand.n_h_on_s=0
  compare.source.TS_cis.system.charge=0
  compare.source.TS_cis.system.electrons=416
  compare.source.TS_cis.system.formula=C40H50N6O1Ru1S2
  compare.source.TS_cis.system.multiplicity_1_consistent=true
  compare.source.TS_cis.system.parity=even
  compare.source.TS_trans.nhc.formula=C21H26N2
  compare.source.TS_trans.nhc.n_h_on_n=0
  compare.source.TS_trans.s_ligand.formula=C7H8N4S2
  compare.source.TS_trans.s_ligand.h_per_n_and_s=[0,0,0,0,1,1]
  compare.source.TS_trans.s_ligand.n_h_on_n=2
  compare.source.TS_trans.s_ligand.n_h_on_s=0
  compare.source.TS_trans.system.charge=0
  compare.source.TS_trans.system.electrons=416
  compare.source.TS_trans.system.formula=C40H50N6O1Ru1S2
  compare.source.TS_trans.system.multiplicity_1_consistent=true
  compare.source.TS_trans.system.parity=even
MEASURE totals grad_calls=26172 hess_calls=8 fd_gradient_runs=1248 wall_s=2024.426 pairs=11/11
```
<!-- END GENERATED: measure -->

## Reading

None of these runs is a gate attempt. Each ran once and nothing was tuned. The cause numbers are DIAGNOSIS.md's ranked list [confidence: high; source: research/cores/v0.7.0/DIAGNOSIS.md:108-117 @ a579453]: 1 no exact-Hessian search on the guess, 2 GFN2 turns the Pt reactant into the product, 3 poor guess, 4 relaxed ends are not the intended reaction, 5 probe relaxation too demanding, 6 default step caps too small.

**For TJ: one thing item 3 could not record.** The package reports only the minimiser's first and last trust radius. Item 3 records those two, plus the distance between successive evaluated geometries, which is a proxy and not the trust radius. A per-step history needs a `src/` change, which this slice did not make. [confidence: high; source: research/cores/v0.7.0/measure/3-probe/rh_52_re/run.json @ 9cc44f3; research/cores/v0.7.0/measure/3-probe/rh_52_re/history.json @ 9cc44f3]

### Item 1: P-RFO from the band's guess (Pd, Rh)

- Neither reaction was verified: both stopped at `max_hessian_refreshes` without converging (Pd after 11 steps, Rh after 25), so no IRC ran. [confidence: high; source: research/cores/v0.7.0/measure/1-prfo-guess/pd_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/1-prfo-guess/rh_52_re/run.json @ 9cc44f3]
- Pd ended with 2 negative eigenvalues. Rh had 1 for most steps and 2 at the end. [confidence: high; source: research/cores/v0.7.0/measure/1-prfo-guess/pd_oa_arcl/run.json#prfo.n_negative_eigenvalues @ 9cc44f3; research/cores/v0.7.0/measure/1-prfo-guess/rh_52_re/run.json#prfo.n_negative_eigenvalues @ 9cc44f3]
- **Cause 1:** not ruled out. By the fixed rule, two failures point to **causes 3 and 4**. [confidence: medium; source: research/cores/v0.7.0/measure/1-prfo-guess/pd_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/1-prfo-guess/rh_52_re/run.json @ 9cc44f3]
- The rules that need IRC ends (Pd for cause 3, Rh for cause 4) could not be applied.

### Item 2: A2 scanner, then P-RFO (Pd, Ni, Rh)

- No scan bracketed a ridge it could hand on, so no P-RFO ran and no saddle was verified. [confidence: high; source: research/cores/v0.7.0/measure/2-a2-prfo/pd_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/2-a2-prfo/ni_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/2-a2-prfo/rh_52_re/run.json @ 9cc44f3]
- **Pd** (`relaxation_failed`): the three forward points were walls, the scan restarted backward and its relaxation failed at -0.5. It never moved in the reaction's direction. [confidence: high; source: research/cores/v0.7.0/measure/2-a2-prfo/pd_oa_arcl/run.json#scan.records @ 9cc44f3]
- **Ni** (`relaxation_failed`): uphill from 0.1 to 0.7, then the relaxation failed at 0.8 before any downhill point. [confidence: high; source: research/cores/v0.7.0/measure/2-a2-prfo/ni_oa_arcl/run.json#scan.records @ 9cc44f3]
- **Rh** (`bystander_bond_cleaved`): the scan stopped at 0.2 when the bond between atoms 1 and 27 (C1-Rh) passed the cleave limit. [confidence: high; source: research/cores/v0.7.0/measure/2-a2-prfo/rh_52_re/run.json#scan.bystander_pair @ 9cc44f3]
- **Causes 1 and 3:** no support from this item, and neither is ruled out. As run here, with the fixture's declared bonds, A2 is not shown to work as a cascade tier for these three complexes. [confidence: medium; source: research/cores/v0.7.0/measure/2-a2-prfo/pd_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/2-a2-prfo/ni_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/2-a2-prfo/rh_52_re/run.json @ 9cc44f3]
- Slice 22 (item 2r) re-ran the Pd scan with actives and direction from the relaxed end points; it bracketed, and P-RFO did not converge. [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json @ 9755bf5]

### Item 3: the Rh probe and its pre-relax

- The probe stopped `relaxation_failed` at its first point, and the pre-relax run alone stopped at `max_steps` (200 steps, 4 rejected). [confidence: high; source: research/cores/v0.7.0/measure/3-probe/rh_52_re/run.json @ 9cc44f3]
- It ended with a gradient maximum of 8.06e-5 Eh/Å, about 11 times the probe's threshold, and the trust radius at 0.0154 Å (from 0.15), far above its floor. [confidence: high; source: research/cores/v0.7.0/measure/3-probe/rh_52_re/run.json#relax @ 9cc44f3]
- The energy was still falling, very slowly, in the last steps. [confidence: high; source: research/cores/v0.7.0/measure/3-probe/rh_52_re/history.json @ 9cc44f3]
- **Causes 5 and 6:** the fixed rule is only half decidable. The stop is `max_steps`, not `min_trust_radius`, but the constrained gradient per step is not recorded, so "falling" and "stalled" cannot be told apart. The full gradient in `history.json` rises, but it includes the frozen directions. Neither cause is established. [confidence: medium; source: research/cores/v0.7.0/measure/3-probe/rh_52_re/run.json @ 9cc44f3; research/cores/v0.7.0/measure/3-probe/rh_52_re/history.json @ 9cc44f3]

### Item 4: Pt with Si-H frozen, then released

- `falls_to_product`: the frozen relax converged at Si-H 1.7 Å; once released it converged with Si-H at 2.69 Å and exactly the product's bonding. [confidence: high; source: research/cores/v0.7.0/measure/4-pt-frozen/pt_oa_sih/run.json @ 9cc44f3]
- **Cause 2:** supported. By the fixed rule GFN2 has no reactant of the assumed kind here, and what to do is TJ's call. [confidence: medium; source: research/cores/v0.7.0/measure/4-pt-frozen/pt_oa_sih/run.json @ 9cc44f3]

### Item 5: Ni and Ru bands at max_iter 5000

- Neither band converged. Both stopped `calculator_error`: Ni in iteration 1189 at image 4, Ru in iteration 1229 at image 5, each the highest-energy image. Neither started climbing. [confidence: high; source: research/cores/v0.7.0/measure/5-band-iter/ni_oa_arcl/run.json @ 9cc44f3; research/cores/v0.7.0/measure/5-band-iter/ru_22_form/run.json @ 9cc44f3]
- **The error's own message is not recorded:** the band keeps no text of it, so SCF non-convergence and a geometry blow-up cannot be told apart. The failing geometry is not saved either. [confidence: high; source: src/eta_tsopt/opt/neb_idpp.py:938-939 @ dc2c614]
- Last completed Ni band: image 4 shows no collapsed pair (closest C3-H8, 1.08 Å), while image 1 has H16-H18 at 0.729 Å. [confidence: high; source: research/cores/v0.7.0/measure/5-band-iter/ni_oa_arcl/band_final.xyz @ 9cc44f3]
- Last completed Ru band: the only N-H (N37-H47) is intact in every image (0.99 to 1.02 Å), and no H-H pair is under 1.0 Å. [confidence: high; source: research/cores/v0.7.0/measure/5-band-iter/ru_22_form/band_final.xyz @ 9cc44f3]
- **Cause 6:** not decided. The runs ended long before 5000, with the perpendicular force still at 0.32 (Ni) and 0.61 (Ru) Eh/Å. [confidence: medium; source: research/cores/v0.7.0/measure/5-band-iter/ni_oa_arcl/run.json#band @ 9cc44f3; research/cores/v0.7.0/measure/5-band-iter/ru_22_form/run.json#band @ 9cc44f3]
- **Cause 3:** supported. Both guesses still break ligand bonds against the relaxed reactant (Ni two P-H bonds; Ru several, including C-H). [confidence: medium; source: research/cores/v0.7.0/measure/5-band-iter/ni_oa_arcl/run.json#guess_vs_r_relaxed @ 9cc44f3; research/cores/v0.7.0/measure/5-band-iter/ru_22_form/run.json#guess_vs_r_relaxed @ 9cc44f3]

### Item 6: Lanczos alone on the Pd guess

- Stopped at `max_steps` (200), not converged, with the trust radius at 0.0375 Å. [confidence: high; source: research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/run.json @ 9cc44f3]
- `lambda_min` was negative in all of the last 50 steps (-0.022 to -0.020). [confidence: high; source: research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/curvature_history.json @ 9cc44f3]
- The gradient was **not** falling over that stretch: its block median rose from about 0.0017 to 0.0033 Eh/Å. [confidence: medium; source: research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/history.json @ 9cc44f3]
- The Lanczos iteration itself reported convergence in only 15 of the last 50 steps. [confidence: high; source: research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/run.json#lanczos.lanczos_converged @ 9cc44f3]
- **Causes 6 and 3:** neither branch of the fixed rule is met. The negative mode is stable, so the rule for a poor starting point does not apply; the gradient is not slowly falling, so more steps are not shown to help. [confidence: medium; source: research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/curvature_history.json @ 9cc44f3; research/cores/v0.7.0/measure/6-lanczos/pd_oa_arcl/history.json @ 9cc44f3]

### Item 7: Ru ligand hydrogens and charge against the source TSs

- The counts match. The fixture's S ligand and both source TSs have the same formula, two N-H, no S-H, and no id that differs. All three systems are neutral with even electron counts. [confidence: high; source: research/cores/v0.7.0/measure/7-ru-nh/ru_22_form/compare.json @ 9cc44f3]
- **Cause 4 (Ru):** by the fixed rule the fixture's hydrogens are not the error; GFN2 moves a real proton, and the Ru model needs TJ's decision. TJ confirms; no fixture is changed. [confidence: medium; source: research/cores/v0.7.0/measure/7-ru-nh/ru_22_form/compare.json @ 9cc44f3]
