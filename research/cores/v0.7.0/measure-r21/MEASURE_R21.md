# R21 checks: Ru alkyl at C7, olefin insertion at charge +1 (not gate attempts)

<!-- BEGIN GENERATED: measure-r21 -->
```text
MEASURE me ru_ins_ch3 exit=0 stop=converged/converged outcome=FAIL:diff grad=318 hess=0 fd_grad=0 wall_s=555.013
  checks.diff_exact=false
  checks.n29_h40_p=true
  checks.n29_h40_r=true
  contacts.p.relaxed.ru6_c7=3.28582
  contacts.p.relaxed.ru6_close=[[0,C,2.33361],[1,C,2.03143],[3,H,1.7503],[16,C,1.99336]]
  contacts.p.relaxed.ru6_hn=4.08964
  contacts.p.start.ru6_c7=4.18018
  contacts.p.start.ru6_close=[[1,C,2],[16,C,2]]
  contacts.p.start.ru6_hn=4.49626
  contacts.r.relaxed.ru6_c7=2.06335
  contacts.r.relaxed.ru6_close=[[0,C,2.16018],[1,C,2.17455],[7,C,2.06335],[16,C,1.99868]]
  contacts.r.relaxed.ru6_hn=2.42697
  contacts.r.start.ru6_c7=2
  contacts.r.start.ru6_close=[[0,C,2],[1,C,2],[7,C,2],[16,C,2]]
  contacts.r.start.ru6_hn=2.56349
  electronic_state.charge=1
  electronic_state.multiplicity=1
  electronic_state.reason=TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)
  rc_rule.checks.diff_exact=false
  rc_rule.checks.n29_h40_p=true
  rc_rule.checks.n29_h40_r=true
  rc_rule.rule=slice 24's metathesis rule (measure_r14.verdict_rc); not this slice's verdict
  rc_rule.verdict=FAIL:diff
  reaction.bonds.breaking=[[0,6],[6,7]]
  reaction.bonds.forming=[[0,7]]
  reaction.step=1,2-migratory insertion
  relax.p.converged=true
  relax.p.energy_eh=-71.7894
  relax.p.error=null
  relax.p.gradient_max=0.0006159
  relax.p.graph_changes.gained=[[0,6],[3,6]]
  relax.p.graph_changes.lost=[]
  relax.p.n_rejected=0
  relax.p.n_steps=187
  relax.p.relaxed.c0_c7=1.52342
  relax.p.relaxed.c7_c8=1.08828
  relax.p.relaxed.c7_h40=5.68785
  relax.p.relaxed.h40_nearest_heavy.ang=1.01477
  relax.p.relaxed.h40_nearest_heavy.atom=29
  relax.p.relaxed.h40_nearest_heavy.element=N
  relax.p.relaxed.n29_h40=1.01477
  relax.p.relaxed.ru6_c0=2.33361
  relax.p.relaxed.ru6_c1=2.03143
  relax.p.relaxed.ru6_h40=2.72722
  relax.p.start.c0_c7=1.5
  relax.p.start.c7_c8=1.07
  relax.p.start.c7_h40=5.6113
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
  relax.r.converged=true
  relax.r.energy_eh=-71.7841
  relax.r.error=null
  relax.r.gradient_max=0.000646499
  relax.r.graph_changes.gained=[]
  relax.r.graph_changes.lost=[]
  relax.r.n_rejected=0
  relax.r.n_steps=129
  relax.r.relaxed.c0_c7=2.82192
  relax.r.relaxed.c7_c8=1.09331
  relax.r.relaxed.c7_h40=2.71972
  relax.r.relaxed.h40_nearest_heavy.ang=1.01256
  relax.r.relaxed.h40_nearest_heavy.atom=29
  relax.r.relaxed.h40_nearest_heavy.element=N
  relax.r.relaxed.n29_h40=1.01256
  relax.r.relaxed.ru6_c0=2.16018
  relax.r.relaxed.ru6_c1=2.17455
  relax.r.relaxed.ru6_h40=2.97771
  relax.r.start.c0_c7=2.30834
  relax.r.start.c7_c8=1.07
  relax.r.start.c7_h40=3.97356
  relax.r.start.h40_nearest_heavy.ang=1.01469
  relax.r.start.h40_nearest_heavy.atom=29
  relax.r.start.h40_nearest_heavy.element=N
  relax.r.start.n29_h40=1.01469
  relax.r.start.ru6_c0=2
  relax.r.start.ru6_c1=2
  relax.r.start.ru6_h40=2.53155
  relax.r.stop_reason=converged
  relax.r.trust_radius_final=0.15
  relax.r.trust_radius_initial=0.15
  relaxed_diff.bonds=[{action:forming,atoms:[0,7],key:C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru},{action:forming,atoms:[3,6],key:H_s_cn1--forming:ring3--Ru_sd_cn5@Ru},{action:breaking,atoms:[6,7],key:C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru}]
  relaxed_diff.keys=[C_sp3_cn4--Ru_sd_cn5--H_s_cn1@Ru,C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru,C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru,H_s_cn1--forming:ring3--Ru_sd_cn5@Ru]
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=188
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=323.543
  stages.relax_p.stop_reason=converged
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=130
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=231.459
  stages.relax_r.stop_reason=converged
  verdict=FAIL:diff
MEASURE et ru_ins_c2h5 exit=0 stop=max_steps/max_steps outcome=FAIL:diff grad=402 hess=0 fd_grad=0 wall_s=773.843
  checks.diff_exact=false
  checks.n29_h40_p=true
  checks.n29_h40_r=true
  contacts.p.relaxed.ru6_c7=3.27375
  contacts.p.relaxed.ru6_close=[[0,C,2.32455],[1,C,2.03432],[3,H,1.72862],[16,C,1.99401]]
  contacts.p.relaxed.ru6_hn=4.1361
  contacts.p.start.ru6_c7=4.18018
  contacts.p.start.ru6_close=[[1,C,2],[16,C,2]]
  contacts.p.start.ru6_hn=4.49626
  contacts.r.relaxed.ru6_c7=2.02515
  contacts.r.relaxed.ru6_close=[[0,C,2.21728],[1,C,2.12915],[7,C,2.02515],[16,C,1.98878],[51,H,2.20905]]
  contacts.r.relaxed.ru6_hn=2.20905
  contacts.r.start.ru6_c7=2
  contacts.r.start.ru6_close=[[0,C,2],[1,C,2],[7,C,2],[16,C,2]]
  contacts.r.start.ru6_hn=2.56349
  electronic_state.charge=1
  electronic_state.multiplicity=1
  electronic_state.reason=TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)
  rc_rule.checks.diff_exact=false
  rc_rule.checks.n29_h40_p=true
  rc_rule.checks.n29_h40_r=true
  rc_rule.rule=slice 24's metathesis rule (measure_r14.verdict_rc); not this slice's verdict
  rc_rule.verdict=FAIL:diff
  reaction.bonds.breaking=[[0,6],[6,7]]
  reaction.bonds.forming=[[0,7]]
  reaction.step=1,2-migratory insertion
  relax.p.converged=false
  relax.p.energy_eh=-74.9558
  relax.p.error=null
  relax.p.gradient_max=0.000988475
  relax.p.graph_changes.gained=[[0,6],[3,6]]
  relax.p.graph_changes.lost=[]
  relax.p.n_rejected=0
  relax.p.n_steps=200
  relax.p.relaxed.c0_c7=1.5262
  relax.p.relaxed.c7_c8=1.52485
  relax.p.relaxed.c7_h40=5.65096
  relax.p.relaxed.h40_nearest_heavy.ang=1.01435
  relax.p.relaxed.h40_nearest_heavy.atom=29
  relax.p.relaxed.h40_nearest_heavy.element=N
  relax.p.relaxed.n29_h40=1.01435
  relax.p.relaxed.ru6_c0=2.32455
  relax.p.relaxed.ru6_c1=2.03432
  relax.p.relaxed.ru6_h40=2.72434
  relax.p.start.c0_c7=1.5
  relax.p.start.c7_c8=1.5
  relax.p.start.c7_h40=5.6113
  relax.p.start.h40_nearest_heavy.ang=1.01469
  relax.p.start.h40_nearest_heavy.atom=29
  relax.p.start.h40_nearest_heavy.element=N
  relax.p.start.n29_h40=1.01469
  relax.p.start.ru6_c0=2.78334
  relax.p.start.ru6_c1=2
  relax.p.start.ru6_h40=2.53155
  relax.p.stop_reason=max_steps
  relax.p.trust_radius_final=0.15
  relax.p.trust_radius_initial=0.15
  relax.r.converged=false
  relax.r.energy_eh=-74.9543
  relax.r.error=null
  relax.r.gradient_max=0.00101405
  relax.r.graph_changes.gained=[]
  relax.r.graph_changes.lost=[]
  relax.r.n_rejected=0
  relax.r.n_steps=200
  relax.r.relaxed.c0_c7=3.02409
  relax.r.relaxed.c7_c8=1.51206
  relax.r.relaxed.c7_h40=3.15483
  relax.r.relaxed.h40_nearest_heavy.ang=1.01285
  relax.r.relaxed.h40_nearest_heavy.atom=29
  relax.r.relaxed.h40_nearest_heavy.element=N
  relax.r.relaxed.n29_h40=1.01285
  relax.r.relaxed.ru6_c0=2.21728
  relax.r.relaxed.ru6_c1=2.12915
  relax.r.relaxed.ru6_h40=2.93917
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
  relaxed_diff.bonds=[{action:forming,atoms:[0,7],key:C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru},{action:forming,atoms:[3,6],key:H_s_cn1--forming:ring3--Ru_sd_cn5@Ru},{action:breaking,atoms:[6,7],key:C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru}]
  relaxed_diff.keys=[C_sp3_cn4--Ru_sd_cn5--H_s_cn1@Ru,C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru,C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru,H_s_cn1--forming:ring3--Ru_sd_cn5@Ru]
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=201
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=386.71
  stages.relax_p.stop_reason=max_steps
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=201
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=387.124
  stages.relax_r.stop_reason=max_steps
  verdict=FAIL:diff
MEASURE bn ru_ins_bn exit=0 stop=max_steps/max_steps outcome=FAIL:diff grad=402 hess=0 fd_grad=0 wall_s=990.66
  checks.diff_exact=false
  checks.n29_h40_p=true
  checks.n29_h40_r=true
  contacts.p.relaxed.ru6_c7=3.31771
  contacts.p.relaxed.ru6_close=[[0,C,2.35364],[1,C,2.03864],[3,H,1.77328],[16,C,1.99699]]
  contacts.p.relaxed.ru6_hn=4.05059
  contacts.p.start.ru6_c7=4.18018
  contacts.p.start.ru6_close=[[1,C,2],[16,C,2]]
  contacts.p.start.ru6_hn=4.49626
  contacts.r.relaxed.ru6_c7=2.0537
  contacts.r.relaxed.ru6_close=[[0,C,2.2101],[1,C,2.13488],[7,C,2.0537],[16,C,1.99475],[58,H,2.17444]]
  contacts.r.relaxed.ru6_hn=2.17444
  contacts.r.start.ru6_c7=2
  contacts.r.start.ru6_close=[[0,C,2],[1,C,2],[7,C,2],[16,C,2]]
  contacts.r.start.ru6_hn=2.56349
  electronic_state.charge=1
  electronic_state.multiplicity=1
  electronic_state.reason=TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)
  rc_rule.checks.diff_exact=false
  rc_rule.checks.n29_h40_p=true
  rc_rule.checks.n29_h40_r=true
  rc_rule.rule=slice 24's metathesis rule (measure_r14.verdict_rc); not this slice's verdict
  rc_rule.verdict=FAIL:diff
  reaction.bonds.breaking=[[0,6],[6,7]]
  reaction.bonds.forming=[[0,7]]
  reaction.step=1,2-migratory insertion
  relax.p.converged=false
  relax.p.energy_eh=-86.6687
  relax.p.error=null
  relax.p.gradient_max=0.00213935
  relax.p.graph_changes.gained=[[0,6],[3,6]]
  relax.p.graph_changes.lost=[]
  relax.p.n_rejected=0
  relax.p.n_steps=200
  relax.p.relaxed.c0_c7=1.5337
  relax.p.relaxed.c7_c8=1.50775
  relax.p.relaxed.c7_h40=5.66601
  relax.p.relaxed.h40_nearest_heavy.ang=1.01378
  relax.p.relaxed.h40_nearest_heavy.atom=29
  relax.p.relaxed.h40_nearest_heavy.element=N
  relax.p.relaxed.n29_h40=1.01378
  relax.p.relaxed.ru6_c0=2.35364
  relax.p.relaxed.ru6_c1=2.03864
  relax.p.relaxed.ru6_h40=2.78324
  relax.p.start.c0_c7=1.5
  relax.p.start.c7_c8=1.5
  relax.p.start.c7_h40=5.6113
  relax.p.start.h40_nearest_heavy.ang=1.01469
  relax.p.start.h40_nearest_heavy.atom=29
  relax.p.start.h40_nearest_heavy.element=N
  relax.p.start.n29_h40=1.01469
  relax.p.start.ru6_c0=2.78334
  relax.p.start.ru6_c1=2
  relax.p.start.ru6_h40=2.53155
  relax.p.stop_reason=max_steps
  relax.p.trust_radius_final=0.15
  relax.p.trust_radius_initial=0.15
  relax.r.converged=false
  relax.r.energy_eh=-86.6828
  relax.r.error=null
  relax.r.gradient_max=0.00203497
  relax.r.graph_changes.gained=[]
  relax.r.graph_changes.lost=[]
  relax.r.n_rejected=0
  relax.r.n_steps=200
  relax.r.relaxed.c0_c7=3.02284
  relax.r.relaxed.c7_c8=1.45677
  relax.r.relaxed.c7_h40=2.87923
  relax.r.relaxed.h40_nearest_heavy.ang=1.01347
  relax.r.relaxed.h40_nearest_heavy.atom=29
  relax.r.relaxed.h40_nearest_heavy.element=N
  relax.r.relaxed.n29_h40=1.01347
  relax.r.relaxed.ru6_c0=2.2101
  relax.r.relaxed.ru6_c1=2.13488
  relax.r.relaxed.ru6_h40=2.79723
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
  relaxed_diff.bonds=[{action:forming,atoms:[0,7],key:C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru},{action:forming,atoms:[3,6],key:H_s_cn1--forming:ring3--Ru_sd_cn5@Ru},{action:breaking,atoms:[6,7],key:C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru}]
  relaxed_diff.keys=[C_sp3_cn4--Ru_sd_cn5--H_s_cn1@Ru,C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru,C_sp3_cn4--forming:ring3--C_sp3_cn4@Ru,H_s_cn1--forming:ring3--Ru_sd_cn5@Ru]
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=201
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=490.06
  stages.relax_p.stop_reason=max_steps
  stages.relax_r.fd_gradient_runs=0
  stages.relax_r.grad_calls=201
  stages.relax_r.hess_calls=0
  stages.relax_r.stage_wall_s=500.591
  stages.relax_r.stop_reason=max_steps
  verdict=FAIL:diff
```
<!-- END GENERATED: measure-r21 -->

## Reading

None of the three runs is a gate attempt. Each item had one attempt, and nothing was retried or tuned. All three ran at slice 24 item 2's settings (`measure.settings_record("rc")`), GFN2, with charge 1 and multiplicity 1 set by the builder and asserted by the driver (TJ's A: the added H is H⁺). The rule is the insertion rule (`verdict_ins`): N29–H40 is kept in each relaxed end, and the relaxed diff is exactly {C0–C7 forming, Ru6–C0 breaking, Ru6–C7 breaking}. Contacts are named by SPEC item 6's rules.

### Summary: all three FAIL, each by `diff` alone

- **The verdicts.** `me`, `et` and `bn` each read `FAIL:diff`. H40 stays on N29 at both ends of all three items, so `n29_h40_r` and `n29_h40_p` are true and only `diff_exact` is false. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#checks, research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#checks, research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#checks @ fcbd0db]
- **The same failure in all three.** Each relaxed product gains Ru6–C0 and Ru6–H3 against its start and loses nothing. H3 stays on C0, so this is a β-agostic C0–H3 contact on the 14 e Ru(II) alkyl, not a β-H transfer. The relaxed diff therefore misses Ru6–C0 breaking and adds Ru6–H3 forming. C0–C7 forming and Ru6–C7 breaking are both present. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-*/relax/run.json#relaxed_diff.bonds and #relax.p.graph_changes @ fcbd0db]
- **The reactants keep their start graph.** No reactant end gains or loses a bond. Ru6–C7 stays bonded (2.03–2.06 Å), the ethylene stays η² (Ru6–C0 2.16–2.22 Å, Ru6–C1 2.13–2.18 Å), and C0–C7 stays open (2.82–3.02 Å). [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-*/relax/run.json#relax.r @ fcbd0db]
- **Per the advisor's DO, the slice stops here.** All three fail, so the result goes to the advisor with D (drop Ru), not to a fix. No other alkyl, charge or multiplicity, conformer, frame, Hn site or setting is tried, and there is no R-only or P-only rerun. The second Phase G waits until Ru passes or TJ rules otherwise. [confidence: high; source: missions/release-0.7.0/slices/30-r21-ru-alkyl-insertion/SPEC.md#5 @ 6fc76ea]

### me: C7 as CH3 (`ru_ins_ch3`): FAIL:diff

- **H40.** It stays on N29 at both ends. In R its nearest heavy atom is N29 at 1.013 Å and Ru6–H40 is 2.978 Å. In P it is N29 at 1.015 Å, with Ru6–H40 2.727 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#relax.r.relaxed and #relax.p.relaxed @ fcbd0db]
- **The bonds, relaxed.** In R: C0–C7 2.822 Å, Ru6–C0 2.160 Å, Ru6–C1 2.175 Å, Ru6–C7 2.063 Å. In P: C0–C7 1.523 Å, Ru6–C0 2.334 Å, Ru6–C1 2.031 Å, Ru6–C7 3.286 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#relax and #contacts @ fcbd0db]
- **Contacts.** R: Ru6 has no H within 2.30 Å. Ru6–Hn goes from 2.563 Å to 2.427 Å, so there is no α-agostic contact. The close carbons are C0, C1, C7 and C16, all bonded at the start. P: **β-agostic H3** at 1.750 Å, with Ru6–C0 2.334 Å. The other close carbons are C1 and C16. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#contacts @ fcbd0db]
- **Graph changes.** R: none. P: gained Ru6–C0 and Ru6–H3, lost none, so there is no β-H transfer. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#relax.r.graph_changes and #relax.p.graph_changes @ fcbd0db]
- **Convergence.** Both ends converged: R in 129 steps (gradient max 6.46e-4 Eh/Å) and P in 187 steps (6.16e-4). [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json#relax @ fcbd0db]

### et: C7 as CH2CH3 (`ru_ins_c2h5`): FAIL:diff

- **H40.** It stays on N29 at both ends. In R its nearest heavy atom is N29 at 1.013 Å and Ru6–H40 is 2.939 Å. In P it is N29 at 1.014 Å, with Ru6–H40 2.724 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#relax.r.relaxed and #relax.p.relaxed @ fcbd0db]
- **The bonds, relaxed.** In R: C0–C7 3.024 Å, Ru6–C0 2.217 Å, Ru6–C1 2.129 Å, Ru6–C7 2.025 Å. In P: C0–C7 1.526 Å, Ru6–C0 2.325 Å, Ru6–C1 2.034 Å, Ru6–C7 3.274 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#relax and #contacts @ fcbd0db]
- **Contacts.** R: **α-agostic Hn** (H51) at 2.209 Å, down from 2.563 Å at the start. The methyl hydrogens 48–50 are not within 2.30 Å, so there is no β-agostic contact in R. The close carbons are C0, C1, C7 and C16. P: **β-agostic H3** at 1.729 Å, with Ru6–C0 2.325 Å. The other close carbons are C1 and C16. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#contacts @ fcbd0db]
- **Graph changes.** R: none; the α contact at 2.209 Å is not a covalent-graph bond. P: gained Ru6–C0 and Ru6–H3, lost none, so there is no β-H transfer. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#relax.r.graph_changes and #relax.p.graph_changes @ fcbd0db]
- **Convergence.** Both ends stopped on `max_steps` (200 steps, 0 rejected). The last gradient max was 1.01e-3 Eh/Å in R and 9.88e-4 in P, both above `FMAX_PHYSICAL` 7.35e-4, so neither relaxed end is a converged minimum. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-et/relax/run.json#relax @ fcbd0db]

### bn: C7 as CH2Ph (`ru_ins_bn`): FAIL:diff

- **H40.** It stays on N29 at both ends. In R its nearest heavy atom is N29 at 1.013 Å and Ru6–H40 is 2.797 Å. In P it is N29 at 1.014 Å, with Ru6–H40 2.783 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#relax.r.relaxed and #relax.p.relaxed @ fcbd0db]
- **The bonds, relaxed.** In R: C0–C7 3.023 Å, Ru6–C0 2.210 Å, Ru6–C1 2.135 Å, Ru6–C7 2.054 Å. In P: C0–C7 1.534 Å, Ru6–C0 2.354 Å, Ru6–C1 2.039 Å, Ru6–C7 3.318 Å. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#relax and #contacts @ fcbd0db]
- **Contacts.** R: **α-agostic Hn** (H58) at 2.174 Å, down from 2.563 Å at the start. Neither C8 nor C48 or C52 is within 2.60 Å of Ru6, so there is **no η³-benzyl**. The close carbons are C0, C1, C7 and C16. P: **β-agostic H3** at 1.773 Å, with Ru6–C0 2.354 Å. The other close carbons are C1 and C16, and the phenyl makes no Ru contact. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#contacts @ fcbd0db]
- **Graph changes.** R: none. P: gained Ru6–C0 and Ru6–H3, lost none, so there is no β-H transfer. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#relax.r.graph_changes and #relax.p.graph_changes @ fcbd0db]
- **Convergence.** Both ends stopped on `max_steps` (200 steps, 0 rejected). The last gradient max was 2.03e-3 Eh/Å in R and 2.14e-3 in P, both above `FMAX_PHYSICAL` 7.35e-4, so neither relaxed end is a converged minimum. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-bn/relax/run.json#relax @ fcbd0db]

### Against slices 24 and 29

- **The proton.** In slice 24's rc (CHCH3, neutral), H40 sat on Ru6 at both ends (`FAIL:proton_moved_r+proton_moved_p+diff`, Ru6–H40 1.540 Å in R and 1.507 Å in P). In slice 29's ph (CHPh, neutral, [2+2]), it went to Ru6 in R (1.544 Å) and stayed on N29 in P (`FAIL:proton_moved_r+diff`). In all three R21 cations it stays on N29 at both ends: the named risk of a more acidic N29–H40 did not happen. [confidence: high; source: research/cores/v0.7.0/measure-r14/ru-c7me/relax/run.json#relax @ ac1e13d; research/cores/v0.7.0/measure-r19/ru-chph/relax/run.json#relax @ c95365d]
- **What fails instead.** The new failure is in the product: the unsaturated Ru(II) alkyl takes a β-agostic C0–H3 contact close enough (1.73–1.77 Å Ru6–H3, 2.33–2.35 Å Ru6–C0) that the covalent graph reads both as bonds. That is the second named risk in the Confidence Mandate. The rule's three intended bond changes are all present; the extra pair is what fails `diff`. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-*/relax/run.json#relaxed_diff.bonds @ fcbd0db]
- **Cost.** 1122 gradient calls and 2319.5 s wall in all, over three host jobs. [confidence: high; source: research/cores/v0.7.0/measure-r21/ru-*/relax/run.json#counts and #wall_s @ fcbd0db]
