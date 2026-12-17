# R19 checks: Ru CHPh in the [2+2] orientation and Pt(dhpe) + benzene (not gate attempts)

<!-- BEGIN GENERATED: measure-r19 -->
```text
MEASURE ph ru_22_form_chph exit=0 stop=max_steps/converged outcome=FAIL:proton_moved_r+diff grad=367 hess=0 fd_grad=0 wall_s=929.754
  checks.diff_exact=false
  checks.n29_h40_p=true
  checks.n29_h40_r=false
  orientation.axis=[6,7]
  orientation.dihedral=[0,6,7,8]
  orientation.ring_plane=carbene plane (Ru6, C7, C8)
  orientation.rotated=[8,9]
  orientation.signed_volume.p_run=-3.55867
  orientation.signed_volume.r_key=-15.2902
  orientation.signed_volume.r_run=-4.89785
  orientation.start_deg.r_key=-180
  orientation.start_deg.r_run=-180
  orientation.target_deg=90
  phenyl_h40_min_ang.p.relaxed=2.51381
  phenyl_h40_min_ang.p.start=2.84317
  phenyl_h40_min_ang.r.relaxed=3.5415
  phenyl_h40_min_ang.r.start=5.14733
  relax.p.converged=true
  relax.p.energy_eh=-86.5116
  relax.p.error=null
  relax.p.gradient_max=0.000616283
  relax.p.graph_changes.gained=[[6,8],[6,52]]
  relax.p.graph_changes.lost=[]
  relax.p.n_rejected=0
  relax.p.n_steps=165
  relax.p.relaxed.c0_c7=1.51623
  relax.p.relaxed.c7_c8=1.4635
  relax.p.relaxed.c7_h40=3.92458
  relax.p.relaxed.h40_nearest_heavy.ang=1.0216
  relax.p.relaxed.h40_nearest_heavy.atom=29
  relax.p.relaxed.h40_nearest_heavy.element=N
  relax.p.relaxed.n29_h40=1.0216
  relax.p.relaxed.ru6_c0=2.76272
  relax.p.relaxed.ru6_c1=2.10922
  relax.p.relaxed.ru6_h40=2.41356
  relax.p.start.c0_c7=1.5
  relax.p.start.c7_c8=1.5
  relax.p.start.c7_h40=2.98185
  relax.p.start.h40_nearest_heavy.ang=1.01469
  relax.p.start.h40_nearest_heavy.atom=29
  relax.p.start.h40_nearest_heavy.element=N
  relax.p.start.n29_h40=1.01469
  relax.p.start.ru6_c0=2.78334
  relax.p.start.ru6_c1=2
  relax.p.start.ru6_h40=2.53155
  relax.p.stop_reason=converged
  relax.p.trust_radius_final=0.15
  relax.p.trust_radius_initial=0.15
  relax.r.converged=false
  relax.r.energy_eh=-86.5335
  relax.r.error=null
  relax.r.gradient_max=0.00427616
  relax.r.graph_changes.gained=[[6,29],[6,40]]
  relax.r.graph_changes.lost=[[29,40]]
  relax.r.n_rejected=0
  relax.r.n_steps=200
  relax.r.relaxed.c0_c7=3.28888
  relax.r.relaxed.c7_c8=1.44703
  relax.r.relaxed.c7_h40=2.37674
  relax.r.relaxed.h40_nearest_heavy.ang=1.54402
  relax.r.relaxed.h40_nearest_heavy.atom=6
  relax.r.relaxed.h40_nearest_heavy.element=Ru
  relax.r.relaxed.n29_h40=2.58905
  relax.r.relaxed.ru6_c0=2.21485
  relax.r.relaxed.ru6_c1=2.23288
  relax.r.relaxed.ru6_h40=1.54402
  relax.r.start.c0_c7=2.30834
  relax.r.start.c7_c8=1.5
  relax.r.start.c7_h40=3.97356
  relax.r.start.h40_nearest_heavy.ang=1.01469
  relax.r.start.h40_nearest_heavy.atom=29
  relax.r.start.h40_nearest_heavy.element=N
  relax.r.start.n29_h40=1.01469
  relax.r.start.ru6_c0=2
  relax.r.start.ru6_c1=2
  relax.r.start.ru6_h40=2.53155
  relax.r.stop_reason=max_steps
  relax.r.trust_radius_final=0.15
  relax.r.trust_radius_initial=0.15
  relaxed_diff.bonds=[{action:forming,atoms:[0,7],key:C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru},{action:forming,atoms:[6,8],key:C_sp2_cn3--forming:ring3--Ru_sd_cn7@Ru},{action:forming,atoms:[6,52],key:C_sp2_cn3--forming:ring3--Ru_sd_cn7@Ru},{action:forming,atoms:[29,40],key:H_s_cn1--forming:ring3--N_sp2_cn3@Ru},{action:breaking,atoms:[0,6],key:C_sp3_cn4--breaking:ring3--Ru_sd_cn7@Ru},{action:breaking,atoms:[6,29],key:N_sp2_cn3--breaking:ring3--Ru_sd_cn7@Ru},{action:breaking,atoms:[6,40],key:H_s_cn1--breaking:ring3--Ru_sd_cn7@Ru}]
  relaxed_diff.keys.n=15 relaxed_diff.keys.last=N_sp2_cn3--breaking:ring3--Ru_sd_cn7@Ru
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=166
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=436.845
  stages.relax_p.stop_reason=converged
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=201
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=492.899
  stages.relax_r.stop_reason=max_steps
  verdict=FAIL:proton_moved_r+diff
MEASURE pa pt_oa_arh exit=0 stop=converged/converged outcome=PASS grad=80 hess=0 fd_grad=0 wall_s=39.972
  checks.diff_exact=true
  checks.p_graph_kept=true
  checks.r_converged=true
  checks.r_graph_kept=true
  reaction_source.doi=10.1021/ja0396908
  reaction_source.ruling=TJ (i), advisor row qitem-20261209223858-7c25fc87
  reaction_source.taken=reaction identity only; no number, structure or SI
  relax.p.converged=true
  relax.p.energy_eh=-33.8696
  relax.p.error=null
  relax.p.gradient_max=0.000601462
  relax.p.graph_changes.gained=[]
  relax.p.graph_changes.lost=[]
  relax.p.n_rejected=0
  relax.p.n_steps=41
  relax.p.relaxed.c0_c1=1.3928
  relax.p.relaxed.c0_h6=2.39009
  relax.p.relaxed.h6_nearest_heavy.ang=1.52195
  relax.p.relaxed.h6_nearest_heavy.atom=12
  relax.p.relaxed.h6_nearest_heavy.element=Pt
  relax.p.relaxed.pt12_c0=2.00915
  relax.p.relaxed.pt12_c1=2.9362
  relax.p.relaxed.pt12_h6=1.52195
  relax.p.relaxed.pt12_p13=2.33325
  relax.p.relaxed.pt12_p16=2.30094
  relax.p.start.c0_c1=1.39483
  relax.p.start.c0_h6=2.51454
  relax.p.start.h6_nearest_heavy.ang=1.55
  relax.p.start.h6_nearest_heavy.atom=12
  relax.p.start.h6_nearest_heavy.element=Pt
  relax.p.start.pt12_c0=1.98
  relax.p.start.pt12_c1=2.93729
  relax.p.start.pt12_h6=1.55
  relax.p.start.pt12_p13=2.34
  relax.p.start.pt12_p16=2.34
  relax.p.stop_reason=converged
  relax.p.trust_radius_final=0.15
  relax.p.trust_radius_initial=0.15
  relax.r.converged=true
  relax.r.energy_eh=-33.8674
  relax.r.error=null
  relax.r.gradient_max=0.000577505
  relax.r.graph_changes.gained=[]
  relax.r.graph_changes.lost=[]
  relax.r.n_rejected=0
  relax.r.n_steps=37
  relax.r.relaxed.c0_c1=1.4326
  relax.r.relaxed.c0_h6=1.09001
  relax.r.relaxed.h6_nearest_heavy.ang=1.09001
  relax.r.relaxed.h6_nearest_heavy.atom=0
  relax.r.relaxed.h6_nearest_heavy.element=C
  relax.r.relaxed.pt12_c0=2.1472
  relax.r.relaxed.pt12_c1=2.14318
  relax.r.relaxed.pt12_h6=2.7433
  relax.r.relaxed.pt12_p13=2.33032
  relax.r.relaxed.pt12_p16=2.32756
  relax.r.start.c0_c1=1.39483
  relax.r.start.c0_h6=1.08673
  relax.r.start.h6_nearest_heavy.ang=1.08673
  relax.r.start.h6_nearest_heavy.atom=0
  relax.r.start.h6_nearest_heavy.element=C
  relax.r.start.pt12_c0=1.98
  relax.r.start.pt12_c1=1.98
  relax.r.start.pt12_h6=2.42059
  relax.r.start.pt12_p13=2.34
  relax.r.start.pt12_p16=2.34
  relax.r.stop_reason=converged
  relax.r.trust_radius_final=0.15
  relax.r.trust_radius_initial=0.15
  relaxed_diff.bonds=[{action:forming,atoms:[6,12],key:H_s_cn1--forming:ring3--Pt_sd_cn4@Pt},{action:breaking,atoms:[0,6],key:C_sp3_cn4--breaking:ring3--H_s_cn1@Pt},{action:breaking,atoms:[1,12],key:C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt}]
  relaxed_diff.keys=[C_sp3_cn4--Pt_sd_cn4--H_s_cn1@Pt,C_sp3_cn4--breaking:ring3--H_s_cn1@Pt,C_sp3_cn4--breaking:ring3--Pt_sd_cn4@Pt,H_s_cn1--forming:ring3--Pt_sd_cn4@Pt]
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=42
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=19.85
  stages.relax_p.stop_reason=converged
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=38
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=20.114
  stages.relax_r.stop_reason=converged
  verdict=PASS
```
<!-- END GENERATED: measure-r19 -->

## Reading

Neither run is a gate attempt. One attempt each, nothing retried or tuned. Both ran at slice 24 item 2's settings (`measure.settings_record("rc")`), GFN2, charge 0, multiplicity 1.

### ph: the Ru relax check, C7 as CHPh in the [2+2] orientation: FAIL

- **Verdict `FAIL:proton_moved_r+diff`.** H40 leaves N29 in the relaxed reactant and stays on N29 in the relaxed product. The diff is not the intended two bonds. [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#checks @ c95365d]
- **Where H40 went.** In R its nearest heavy atom is Ru6 at 1.544 Å. N29–H40 is 2.589 Å and C7–H40 is 2.377 Å, so the proton went to the metal, not to C7. In P it stays on N29 (1.022 Å, Ru6–H40 2.414 Å). [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#relax.r.relaxed and #relax.p.relaxed @ c95365d]
- **The forming and breaking pair.** In R, C0–C7 opens from 2.308 Å to 3.289 Å and Ru6–C0 goes from 2.000 Å to 2.215 Å, so the olefin stays on Ru and moves away from the carbene carbon. In P, C0–C7 is 1.516 Å and Ru6–C0 is 2.763 Å, so the product C–C bond is kept. [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#relax.r and #relax.p @ c95365d]
- **Why `diff` also fails.** R gains Ru6–N29 and Ru6–H40 and loses N29–H40. P gains Ru6–C8 and Ru6–C52: the phenyl's ipso and one ortho carbon bind Ru (η²-aryl). The relaxed diff is {C0–C7, Ru6–C8, Ru6–C52, N29–H40 forming; C0–Ru6, Ru6–N29, Ru6–H40 breaking}, not {C0–C7 forming, C0–Ru6 breaking}. [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#relaxed_diff.bonds and #relax.p.graph_changes @ c95365d]
- **`phenyl_h40_min_ang`.** R: 5.147 Å at the start, 3.541 Å relaxed. P: 2.843 Å at the start, 2.514 Å relaxed. The phenyl closes in on H40 in both ends. [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#phenyl_h40_min_ang @ c95365d]
- **Convergence.** R stopped on `max_steps` (200 steps, 0 rejected) with a last gradient max of 4.28e-3 Eh/Å, above `FMAX_PHYSICAL` 7.35e-4. So relaxed R is not a converged minimum, and its geometry is the 200th step of a still-moving relax. P converged in 165 steps (gradient max 6.16e-4). [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#relax @ c95365d]
- **Against slice 24's rc (CHCH3, in-plane).** There H40 sat on Ru at both ends (`FAIL:proton_moved_r+proton_moved_p+diff`, Ru6–H40 1.540 Å in R and 1.507 Å in P). With CHPh in the [2+2] orientation it stays on N29 in P but still goes to Ru in R, and P gains a new η²-aryl contact. Substituent and orientation changed together, so this does not separate the two causes. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#relax @ ac1e13d]
- **Per the advisor's DO, the slice stops here.** It goes to the advisor with C/D, not to a fix. No other orientation, no syn phenyl, no in-plane CHPh, no other substituent, no setting change and no R-only rerun. [confidence: high; source: missions/release-0.7.0/slices/29-r19-ru-chph-pt-arh/SPEC.md#6 @ a495f79]
- **Cost.** 367 gradient calls, 929.8 s wall, one host job. [confidence: high; source: research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#counts @ c95365d]

### pa: the Pt(dhpe) + benzene relax check: PASS

- **Verdict `PASS`.** R converged with its graph kept, P kept its graph, and the relaxed diff is exactly {C0–H6 breaking, H6–Pt12 forming, C1–Pt12 breaking}. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/relax/run.json#checks and #relaxed_diff.bonds @ c95365d]
- **The η² reactant.** Pt12–C0 2.147 Å and Pt12–C1 2.143 Å relaxed (1.980 Å at the start). C0–C1 lengthens from 1.395 Å to 1.433 Å. C0–H6 is 1.090 Å, H6's nearest heavy atom is C0, and Pt12–H6 is 2.743 Å. The η² stays on C0=C1: no slip, no η¹, and no C–H cleavage. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/relax/run.json#relax.r.relaxed @ c95365d]
- **The product.** Pt12–C0 2.009 Å, Pt12–H6 1.522 Å (H6's nearest heavy atom), C0–H6 2.390 Å and Pt12–C1 2.936 Å. It stays cis hydrido-phenyl with no graph change. Pt–P is 2.333 Å and 2.301 Å. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/relax/run.json#relax.p.relaxed @ c95365d]
- **Convergence.** R converged in 37 steps (gradient max 5.78e-4 Eh/Å) and P in 41 steps (6.01e-4). Neither end gained or lost a bond against its start. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/relax/run.json#relax @ c95365d]
- **What it does not say.** It is TS's own build at GFN2. Nothing from Reinhold, McGrady & Perutz 2004 beyond the reaction's identity is used or compared (TJ's (i)). Placing `pt_oa_arh` in the gate is R14 part 3's job, with the Pt/Ir held-out replan. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/fixture/fixture.json#reaction_source @ a495f79]
- **Cost.** 80 gradient calls, 40.0 s wall, one host job. [confidence: high; source: research/cores/v0.7.0/measure-r19/pt-arh/relax/run.json#counts @ c95365d]
