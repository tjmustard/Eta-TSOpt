# Item 2r: A2 on Pd with relaxed actives (not a gate attempt)

<!-- BEGIN GENERATED: measure-2r -->
```text
MEASURE 2r pd_oa_arcl exit=0 stop=max_hessian_refreshes outcome=not_verified:not_converged grad=1194 hess=4 fd_grad=504 wall_s=406.659
  actives=[{atoms:[0,1],label:C1-Cl,relaxed_diff_action:breaking},{atoms:[0,12],label:Pd-Cl,relaxed_diff_action:null},{atoms:[6,12],label:Pd-C6,relaxed_diff_action:breaking}]
  declared_reaction_match=null
  direction_raw=[1.20654,-0.306446,0.496285]
  direction_unit=[0.900316,-0.228668,0.370326]
  irc=null
  irc_reaction_match=null
  p_active_values=[2.94936,2.25771,2.95714]
  prfo.converged=false
  prfo.energy_ha=-32.6223
  prfo.error=null
  prfo.followed_eigenvalue.n=12 prfo.followed_eigenvalue.last=-0.153403
  prfo.n_hessian_refreshes=3
  prfo.n_negative_eigenvalues.n=13 prfo.n_negative_eigenvalues.last=2
  prfo.n_steps=12
  prfo.stop_reason=max_hessian_refreshes
  prfo.trust_radius_final=0.15
  r_active_values=[1.74282,2.56416,2.46086]
  scan.best_displacement=0.575
  scan.best_energy_eh=-32.6204
  scan.best_index=9
  scan.bracket=[0.55,0.6]
  scan.bystander_pair=null
  scan.converged=true
  scan.direction=[0.900316,-0.228668,0.370326]
  scan.error=null
  scan.final_step=0.0125
  scan.initial_step_resolved=0.1
  scan.n_records=11
  scan.q0_active_values=[1.74282,2.56416,2.46086]
  scan.records.n=11
  scan.step_cutoff=0.0170367
  scan.stop_reason=converged
  stages.prfo.fd_gradient_runs=504
  stages.prfo.grad_calls=12
  stages.prfo.hess_calls=4
  stages.prfo.stage_wall_s=15.289
  stages.prfo.stop_reason=max_hessian_refreshes
  stages.scan.fd_gradient_runs=0
  stages.scan.grad_calls=1182
  stages.scan.hess_calls=0
  stages.scan.stage_wall_s=391.36
  stages.scan.stop_reason=converged
```
<!-- END GENERATED: measure-2r -->

## Reading

Item 2r is a measurement, not a gate attempt. It was run once and nothing was tuned.

**Result: the scan bracketed a ridge, and P-RFO from its highest point did not converge** (`not_verified:not_converged`). No IRC and no reaction check ran, so the run does not show which reaction the ridge belongs to.

- The scan converged with the bracket at displacements 0.55 to 0.60. Its highest point is at 0.575, with C1-Cl 2.261 Å, Pd-Cl 2.433 Å and Pd-C6 2.674 Å. [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#scan @ 9755bf5]
- That point is 18.1 kcal/mol above the scan's start (-32.620416 against -32.649279 Eh). [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#scan.records @ 9755bf5]
- P-RFO stopped at `max_hessian_refreshes` after 12 steps and 4 exact Hessians. [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#prfo @ 9755bf5]
- It counted 2 negative eigenvalues at the first 9 of its 13 entries, then 1, 1, 1 and 2. A transition state has exactly 1. [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#prfo.n_negative_eigenvalues @ 9755bf5]

**Next to item 2's Pd result.**

- Every recorded point lies at a positive displacement, the climb was uphill to 0.60, and no point is a wall. By the rule fixed in advance, **the item 2 failure was the actives, not the scanner.** [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#scan.records @ 9755bf5]
- Item 2, with the fixture's declared bonds, hit walls, restarted backward and stopped `relaxation_failed` without moving in the reaction's direction. [confidence: medium; source: missions/release-0.7.0/slices/22-pd-a2-relaxed-actives/SPEC.md#Intent @ 8176cd0]
- The rule for a bracket followed by `not_verified` asks for the first failing condition: P-RFO did not converge. The rules for `verified` and for an IRC match against the declared bonds do not apply. [confidence: high; source: research/cores/v0.7.0/measure-2r/pd_oa_arcl/run.json#outcome @ 9755bf5]

**Not shown by this run:** that a Pd oxidative-addition saddle sits at this ridge, that P-RFO would converge with other settings, or anything about another reaction.

