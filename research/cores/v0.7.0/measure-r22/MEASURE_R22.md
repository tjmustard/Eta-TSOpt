# R22 check: Ru CH3 insertion product at UMA, relax and frequencies (not a gate attempt)

<!-- BEGIN GENERATED: measure-r22 -->
```text
MEASURE me-uma ru_ins_ch3 exit=0 stop=converged outcome=PASS grad=83 hess=1 fd_grad=294 wall_s=169.253
  calculator.checkpoint_sha256=b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce
  calculator.device=cuda
  calculator.fairchem_core_version=2.26.0
  calculator.inference_settings=high-precision
  calculator.model_name=uma-s-1p2p1
  calculator.task_name=omol
  calculator.torch_version=2.13.0
  checks.converged=true
  checks.graph_expected=true
  checks.no_imaginary=true
  electronic_state.charge=1
  electronic_state.multiplicity=1
  electronic_state.reason=TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)
  eta_tsopt_tree_sha256=7a83c872c7f305e700cc34a6e4a10dc06b9887fcc5ea7ed638a53ef5ef8ffa74
  expected_product.added=[[0,6],[3,6]]
  expected_product.base=covalent_graph(p_run)
  expected_product.ruling=TJ, 'I agree with your recommendation of E + UMA' (advisor relay row qitem-20261210225339-d693f363): the CH3 gate item's expected product is the beta-agostic Ru(II) alkyl, Ru6-H3 and Ru6-C0 both declared; a ruling after slice 30's FAIL:diff, not a pass
  freq.at_stationary_point=true
  freq.frequencies_cm1=141
  freq.hessian_method=finite_difference
  freq.lowest_cm1=[-17.8927,15.2238,24.3432,30.6662,35.6012,49.0662,62.9374]
  freq.masses_source=rdkit-most-common-isotope
  freq.n_imaginary=0
  freq.n_modes=141
  freq.soft_negative_cm1=[-17.8927]
  gfn2_reference.contacts.ru6_c7=3.28582
  gfn2_reference.contacts.ru6_close=[[0,C,2.33361],[1,C,2.03143],[3,H,1.7503],[16,C,1.99336]]
  gfn2_reference.contacts.ru6_hn=4.08964
  gfn2_reference.relaxed.c0_c7=1.52342
  gfn2_reference.relaxed.c7_c8=1.08828
  gfn2_reference.relaxed.c7_h40=5.68785
  gfn2_reference.relaxed.h40_nearest_heavy.ang=1.01477
  gfn2_reference.relaxed.h40_nearest_heavy.atom=29
  gfn2_reference.relaxed.h40_nearest_heavy.element=N
  gfn2_reference.relaxed.n29_h40=1.01477
  gfn2_reference.relaxed.ru6_c0=2.33361
  gfn2_reference.relaxed.ru6_c1=2.03143
  gfn2_reference.relaxed.ru6_h40=2.72722
  gfn2_reference.source=research/cores/v0.7.0/measure-r21/ru-ch3/relax/run.json
  relax.contacts.relaxed.ru6_c7=3.40744
  relax.contacts.relaxed.ru6_close=[[0,C,2.30289],[1,C,2.01014],[3,H,1.78677],[16,C,1.93262]]
  relax.contacts.relaxed.ru6_hn=4.22405
  relax.contacts.start.ru6_c7=3.28582
  relax.contacts.start.ru6_close=[[0,C,2.33361],[1,C,2.03143],[3,H,1.7503],[16,C,1.99336]]
  relax.contacts.start.ru6_hn=4.08964
  relax.converged=true
  relax.energy_eh=-1806.16
  relax.error=null
  relax.gradient_max=0.000670183
  relax.graph_vs_expected.gained=[]
  relax.graph_vs_expected.lost=[]
  relax.n_rejected=1
  relax.n_steps=82
  relax.relaxed.c0_c7=1.52128
  relax.relaxed.c7_c8=1.08998
  relax.relaxed.c7_h40=6.21661
  relax.relaxed.h40_nearest_heavy.ang=1.0055
  relax.relaxed.h40_nearest_heavy.atom=29
  relax.relaxed.h40_nearest_heavy.element=N
  relax.relaxed.n29_h40=1.0055
  relax.relaxed.ru6_c0=2.30289
  relax.relaxed.ru6_c1=2.01014
  relax.relaxed.ru6_h40=3.20204
  relax.start.c0_c7=1.52342
  relax.start.c7_c8=1.08828
  relax.start.c7_h40=5.68785
  relax.start.h40_nearest_heavy.ang=1.01477
  relax.start.h40_nearest_heavy.atom=29
  relax.start.h40_nearest_heavy.element=N
  relax.start.n29_h40=1.01477
  relax.start.ru6_c0=2.33361
  relax.start.ru6_c1=2.03143
  relax.start.ru6_h40=2.72722
  relax.stop_reason=converged
  relax.trust_radius_final=0.15
  relax.trust_radius_initial=0.15
  stages.freq.fd_gradient_runs=294
  stages.freq.grad_calls=0
  stages.freq.hess_calls=1
  stages.freq.stage_wall_s=2.789
  stages.relax_p.fd_gradient_runs=0
  stages.relax_p.grad_calls=83
  stages.relax_p.hess_calls=0
  stages.relax_p.stage_wall_s=157.882
  verdict=PASS
```
<!-- END GENERATED: measure-r22 -->

## Reading

This run is not a gate attempt. Slice 31 made one attempt. Nothing was retried, resumed or tuned. The start was slice 30's GFN2-relaxed CH3 product (`measure-r21/ru-ch3/relax/p_relaxed.xyz`, unchanged). It was relaxed once at UMA `uma-s-1p2p1` (omol) on `cuda`, at charge 1 and multiplicity 1, both set explicitly. Then one finite-difference Hessian was taken at the relaxed geometry. The rule is `verdict_uma`: (a) the relax converged; (b) no frequency below −50 cm⁻¹; (c) the relaxed covalent graph is exactly E, which is `covalent_graph(p_run)` plus Ru6–C0 and Ru6–H3 (TJ's E + UMA ruling, not a pass).

- **Verdict: PASS.** All three checks are true: `converged`, `no_imaginary` and `graph_expected`. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#checks and #verdict @ a20e36b]
- **Convergence.** The relax converged in 82 steps (1 rejected). The last gradient max was 6.70e-4 Eh/Å, below `FMAX_PHYSICAL` 7.35e-4. It made 83 gradient calls in 157.9 s, model load included. The whole run took 169.3 s. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#relax and #stages @ a20e36b]
- **Key distances, GFN2 start → UMA relaxed.** Ru6–H3 1.750 → 1.787 Å. Ru6–C0 2.334 → 2.303 Å. C0–H3 1.194 → 1.211 Å. C0–C7 1.523 → 1.521 Å. N29–H40 1.015 → 1.006 Å (H40 stays on N29). C0–H3 was read from the two XYZ files; the others are recorded fields. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#relax.start and #relax.relaxed, research/cores/v0.7.0/measure-r22/ru-ch3-uma/p_uma_relaxed.xyz, research/cores/v0.7.0/measure-r21/ru-ch3/relax/p_relaxed.xyz @ a20e36b]
- **Ru6 contacts (`ru6_close`), relaxed.** C0 2.303 Å, C1 2.010 Å, H3 1.787 Å and C16 1.933 Å. At the start they were C0 2.334 Å, C1 2.031 Å, H3 1.750 Å and C16 1.993 Å. The same four atoms are close at both ends, and no new H or C comes within the cutoffs. Ru6–C7 is 3.407 Å and Ru6–Hn 4.224 Å. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#relax.contacts @ a20e36b]
- **The graph against E.** No edge is gained or lost. Both Ru6–H3 and Ru6–C0 are kept, and C0–H3 stays bonded, so there is no β-H transfer. UMA keeps the β-agostic Ru(II) alkyl. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#relax.graph_vs_expected @ a20e36b]
- **Frequencies.** There are 141 modes. `n_imaginary` is 0. There is one soft negative mode at **−17.89 cm⁻¹**. It is inside [−50, 0), so it is not a failure under resolve's reading of R22. It is named here for the lead and the advisor: a stricter cutoff (any negative frequency) would read this run as `imaginary`, and every frequency is recorded in `run.json`, so that can be re-read without a rerun. The lowest seven are −17.89, 15.22, 24.34, 30.67, 35.60, 49.07 and 62.94 cm⁻¹, and the highest is 3665.2 cm⁻¹. The Hessian is `finite_difference` at the converged point (`at_stationary_point` true), with 294 force evaluations in 2.8 s. [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#freq and #stages.freq @ a20e36b]
- **Calculator.** `cuda`, `uma-s-1p2p1` / omol, `high-precision`, with checkpoint sha256 `b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce`. fairchem-core 2.26.0 and torch 2.13.0 are the versions whose licences slice 24 read. The installed `eta_tsopt` tree matched `src/` (tree sha256 `7a83c872…`). [confidence: high; source: research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json#calculator and #eta_tsopt_tree_sha256 @ a20e36b]
- **What follows.** The lead rows the advisor with the result. Under mission §5.12, the second Phase G may then be compiled with `ru_ins_ch3` as the Ru item under the ruling. This slice does not place a fixture or start a Phase G. Slice 30's `FAIL:diff` records are unchanged. [confidence: high; source: missions/release-0.7.0/slices/31-r22-ru-ch3-uma-check/SPEC.md#5 @ 9801e3a]
