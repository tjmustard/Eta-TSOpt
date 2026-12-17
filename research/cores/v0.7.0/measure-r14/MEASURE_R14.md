# R14 checks: Ru C7 methyl relax and Pt item 4 at UMA (not gate attempts)

<!-- BEGIN GENERATED: measure-r14 -->
```text
MEASURE rc ru_22_form_c7me exit=0 stop=max_steps/converged outcome=FAIL:proton_moved_r+proton_moved_p+diff grad=378 hess=0 fd_grad=0 wall_s=769.468
  checks.diff_exact=false
  checks.n29_h40_p=false
  checks.n29_h40_r=false
  relax.p.converged=true
  relax.p.energy_eh=-74.8423
  relax.p.error=null
  relax.p.gradient_max=0.000715131
  relax.p.graph_changes.gained=[[6,8],[6,29],[6,40],[6,48]]
  relax.p.graph_changes.lost=[[29,40]]
  relax.p.n_rejected=0
  relax.p.n_steps=176
  relax.p.relaxed.c0_c7=1.50498
  relax.p.relaxed.c7_c8=1.49695
  relax.p.relaxed.c7_h40=2.27438
  relax.p.relaxed.h40_nearest_heavy.ang=1.5068
  relax.p.relaxed.h40_nearest_heavy.atom=6
  relax.p.relaxed.h40_nearest_heavy.element=Ru
  relax.p.relaxed.n29_h40=2.51148
  relax.p.relaxed.ru6_c0=2.83694
  relax.p.relaxed.ru6_c1=2.10931
  relax.p.relaxed.ru6_h40=1.5068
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
  relax.r.energy_eh=-74.8047
  relax.r.error=null
  relax.r.gradient_max=0.00387268
  relax.r.graph_changes.gained=[[6,29],[6,40]]
  relax.r.graph_changes.lost=[[29,40]]
  relax.r.n_rejected=0
  relax.r.n_steps=200
  relax.r.relaxed.c0_c7=3.04275
  relax.r.relaxed.c7_c8=1.49155
  relax.r.relaxed.c7_h40=2.40955
  relax.r.relaxed.h40_nearest_heavy.ang=1.54012
  relax.r.relaxed.h40_nearest_heavy.atom=6
  relax.r.relaxed.h40_nearest_heavy.element=Ru
  relax.r.relaxed.n29_h40=2.76942
  relax.r.relaxed.ru6_c0=2.18591
  relax.r.relaxed.ru6_c1=2.21034
  relax.r.relaxed.ru6_h40=1.54012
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
  relaxed_diff.bonds=[{action:forming,atoms:[0,7],key:C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru},{action:forming,atoms:[6,8],key:C_sp3_cn4--forming:ring3--Ru_sd_cn7@Ru},{action:forming,atoms:[6,48],key:H_s_cn1--forming:ring3--Ru_sd_cn7@Ru},{action:breaking,atoms:[0,6],key:C_sp3_cn4--breaking:ring3--Ru_sd_cn7@Ru}]
  relaxed_diff.keys=[C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru,C_sp3_cn4--Ru_sd_cn7--C_sp3_cn4@Ru,C_sp3_cn4--Ru_sd_cn7--H_s_cn1@Ru,C_sp3_cn4--breaking:ring3--Ru_sd_cn7@Ru,C_sp3_cn4--forming:ring3--Ru_sd_cn7@Ru,H_s_cn1--forming:ring3--Ru_sd_cn7@Ru]
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=177
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=401.429
  stages.relax_p.stop_reason=converged
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=201
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=368.013
  stages.relax_r.stop_reason=max_steps
  verdict=FAIL:proton_moved_r+proton_moved_p+diff
MEASURE 4u pt_oa_sih exit=0 stop=converged outcome=falls_to_product grad=98 hess=0 fd_grad=0 wall_s=80.552
  actives=[{atoms:[0,7]}]
  calculator.checkpoint_sha256=b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce
  calculator.device=cuda
  calculator.fairchem_core_version=2.26.0
  calculator.inference_settings=high-precision
  calculator.model_name=uma-s-1p2p1
  calculator.task_name=omol
  calculator.torch_version=2.13.0
  constructed_si_h_ang=1.7
  distances.frozen.m_h.ang=1.63381
  distances.frozen.m_h.atoms=[15,7]
  distances.frozen.m_h.ratio=0.810823
  distances.frozen.m_si.ang=2.36
  distances.frozen.m_si.atoms=[15,0]
  distances.frozen.m_si.ratio=0.759576
  distances.frozen.si_h.ang=1.7
  distances.frozen.si_h.atoms=[0,7]
  distances.frozen.si_h.ratio=0.883576
  distances.released.m_h.ang=1.59473
  distances.released.m_h.atoms=[15,7]
  distances.released.m_h.ratio=0.791428
  distances.released.m_si.ang=2.35542
  distances.released.m_si.atoms=[15,0]
  distances.released.m_si.ratio=0.7581
  distances.released.si_h.ang=2.57672
  distances.released.si_h.atoms=[0,7]
  distances.released.si_h.ratio=1.33925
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
  frozen.energy_eh=-1328.5
  frozen.error=null
  frozen.gradient_max=0.000672704
  frozen.n_rejected=1
  frozen.n_steps=50
  frozen.stop_reason=converged
  frozen.trust_radius_final=0.15
  frozen.trust_radius_initial=0.15
  released.converged=true
  released.energy_eh=-1328.51
  released.error=null
  released.gradient_max=0.000687462
  released.n_rejected=0
  released.n_steps=46
  released.stop_reason=converged
  released.trust_radius_final=0.075
  released.trust_radius_initial=0.15
  released_vs_p_run.gained=[]
  released_vs_p_run.lost=[]
  released_vs_r_run.gained=[]
  released_vs_r_run.lost=[[0,7]]
  stages.frozen.fd_gradient_runs=0
  stages.frozen.grad_calls=51
  stages.frozen.hess_calls=0
  stages.frozen.stage_wall_s=50.666
  stages.release.fd_gradient_runs=0
  stages.release.grad_calls=47
  stages.release.hess_calls=0
  stages.release.stage_wall_s=15.746
```
<!-- END GENERATED: measure-r14 -->

## Reading

Neither run is a gate attempt. One attempt each, nothing retried or tuned.

### rc: the Ru relax check at CHCH3 (GFN2): FAIL

- **Verdict `FAIL:proton_moved_r+proton_moved_p+diff`.** H40 leaves N29 in both relaxed ends and sits on Ru. The substituent did not keep the proton on N29. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#checks @ ac1e13d]
- **Where H40 went.** Its nearest heavy atom is Ru6 in both ends: 1.540 Å in R, 1.507 Å in P. N29–H40 is 2.769 Å in R and 2.511 Å in P. C7–H40 is 2.410 Å in R and 2.274 Å in P, so it is not captured by C7 as in the CH2 build (1.094 Å). The proton now goes to the metal instead. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#relax.r.relaxed and #relax.p.relaxed @ ac1e13d]
- **Why `diff` also fails.** Both relaxed ends lose N29–H40 and gain Ru6–N29 and Ru6–H40 (the proton is on Ru in both), so the proton adds no bond to the diff. The extra diff bonds come from P alone: it also gains Ru6–C8 and Ru6–H48, the methyl agostic to Ru. The relaxed diff is {C0–C7 forming, C0–Ru6 breaking, Ru6–C8 forming, Ru6–H48 forming}, not the intended two bonds. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#relaxed_diff.bonds and #relax.p.graph_changes @ ac1e13d]
- **Convergence.** R stopped on `max_steps` (200 steps, 0 rejected) with a last gradient max of 3.87e-3 Eh/Å, above `FMAX_PHYSICAL` 7.35e-4. So relaxed R is not a converged minimum, and its geometry is the 200th step of a still-moving relax. P converged in 176 steps (gradient max 7.15e-4). [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#relax @ ac1e13d]
- **Plainly: the check failed with the substituent.** The methyl removed the C7 capture and exposed a second route, onto Ru. Question for TJ, not a fix: the committed alkylidene lies in the Ru–C7–C0 plane (slice item 1), and that orientation is an untested alternative cause. The slice stops here: no CHPh, no other diastereomer, no rotated alkylidene. [confidence: medium; source: research/cores/v0.7.0/measure-r14/ru-c7me/fixture/fixture.json#stereo @ ac1e13d]
- **Cost.** 378 gradient calls, 769 s wall, one host job. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#counts @ ac1e13d]

### 4u: Pt item 4 at UMA `uma-s-1p2p1` (omol), GPU: `falls_to_product`

- **Outcome `falls_to_product`.** Si–H was set to 1.700 Å, held through the frozen relax, and released to 2.577 Å. Both stages converged (released in 46 steps). [confidence: high; source: research/cores/v0.7.0/measure-r14/4u-pt-uma/pt_oa_sih/run.json#distances @ ac1e13d]
- **Graph changes.** Released against `r_run` the graph loses only the declared bond, no bond is gained. Released against `p_run` nothing changes: the released graph is the product's graph exactly. [confidence: high; source: research/cores/v0.7.0/measure-r14/4u-pt-uma/pt_oa_sih/run.json#released_vs_r_run and #released_vs_p_run @ ac1e13d]
- **Against GFN2 item 4.** GFN2 also gave `falls_to_product` (Si–H 2.69 Å released). UMA gives 2.577 Å, 0.11 Å shorter and the same outcome. Changing the level to UMA did not keep the Pt Si–H bond. R14 part 1 §0 expected this at a DFT-like level. [confidence: high; source: research/cores/v0.7.0/measure/4-pt-frozen/pt_oa_sih/run.json @ 83c772e]
- **Calculator.** `uma-s-1p2p1`, task `omol`, device `cuda`, checkpoint sha256 `b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce`, fairchem-core 2.26.0, torch 2.13.0, inference `high-precision`. 98 gradient calls, 80.6 s wall. [confidence: high; source: research/cores/v0.7.0/measure-r14/4u-pt-uma/pt_oa_sih/run.json#calculator @ ac1e13d]
- **Per the slice rule:** `falls_to_product` is recorded and the slice stops. No other level, setting or start geometry; the question goes back to TJ (change the reaction or drop Pt).
