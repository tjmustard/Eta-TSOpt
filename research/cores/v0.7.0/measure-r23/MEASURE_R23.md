# R23 check: the character of the Ru CH3 product's soft mode at UMA (not a gate attempt)

<!-- BEGIN GENERATED: measure-r23 -->
```text
MEASURE me-mode ru_ins_ch3 exit=0 stop=completed outcome=PASS grad=0 hess=1 fd_grad=294 wall_s=38.279
  calculator.checkpoint_sha256=b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce
  calculator.device=cuda
  calculator.fairchem_core_version=2.26.0
  calculator.inference_settings=high-precision
  calculator.model_name=uma-s-1p2p1
  calculator.task_name=omol
  calculator.torch_version=2.13.0
  character=[{along_contact:false,freq_cm1:-17.8912,judged:true,overlap:{Ru6-C0:0.000790699,Ru6-H3:0.0019423},overlap_info:{C0-C7:7.83555e-05,C0-H3:0.000694751,Ru6-C1:0.000585178},overlap_mass_weighted:{Ru6-C0:0.00167199,Ru6-H3:0.00125221},share_ru6_c0_h3:0.00834658,top_atoms:[[26,H,0.104091],[24,H,0.0862939],[22,H,0.0797688],[21,H,0.0645516],[41,H,0.0530728]]}]
  checks.finite_difference=true
  checks.not_along_contact=true
  checks.reproduced=true
  condition=TJ, 'A: fail below -50 (Rec)' (relay row qitem-20261211003100-dad9c49d): each frequency in [-50, 0) is shown to be a rotor or ligand twist, not motion along Ru6...H3 / Ru6...C0; a soft mode along the agostic contact fails the check
  electronic_state.charge=1
  electronic_state.multiplicity=1
  electronic_state.reason=TJ A: H+ on C7, cation +1, closed-shell singlet (advisor row qitem-20261210165230-08d51d9e)
  eta_tsopt_tree_sha256=7a83c872c7f305e700cc34a6e4a10dc06b9887fcc5ea7ed638a53ef5ef8ffa74
  freq.at_stationary_point=true
  freq.frequencies_cm1=141
  freq.hessian_method=finite_difference
  freq.lowest_cm1=[-17.8912,15.2342,24.3499,30.6672,35.5825,49.071,62.9375]
  freq.masses_source=rdkit-most-common-isotope
  freq.n_imaginary=0
  freq.n_modes=141
  freq.soft_negative_cm1=[-17.8912]
  gradient.gradient_max_eh_per_ang=0.000670176
  gradient.reference_relax_gradient_max=0.000670183
  reference.run=research/cores/v0.7.0/measure-r22/ru-ch3-uma/run.json
  reference.sha256=6ce8cecdfbbc3527daf00aeeab982fbfd74e91bfab2bb20bcaea5cef0de1e979
  reference.verdict=PASS
  reproduction.max_abs_dev_cm1=0.0208587
  reproduction.n_imaginary=[0,0]
  reproduction.n_modes=[141,141]
  reproduction.n_soft=[1,1]
  reproduction.reproduced=true
  reproduction.soft_dev_cm1=0.00152007
  reproduction.tolerance_cm1=1
  stages.freq.fd_gradient_runs=294
  stages.freq.grad_calls=0
  stages.freq.hess_calls=1
  stages.freq.stage_wall_s=21.094
  verdict=PASS
```
<!-- END GENERATED: measure-r23 -->

## Reading

This run is not a gate attempt and not a new Ru run. It is the mode-character condition TJ attached to "A: fail below −50 (Rec)" (relay row `qitem-20261211003100-dad9c49d`), part of the frequency check TJ authorized for slice 31. Slice 32 made one attempt, the host job `ts-v070-r23-ru-ch3-mode`. Nothing was retried, resumed or tuned. One UMA `uma-s-1p2p1` (omol) finite-difference Hessian was taken on `cuda` at slice 31's committed `measure-r22/ru-ch3-uma/p_uma_relaxed.xyz`, exactly as read, at charge 1 and multiplicity 1, with no relax. The threshold (0.30), the contacts, the Cartesian projection and the 1.0 cm⁻¹ tolerance were fixed in the slice before the run.

- **Verdict: PASS.** All three checks are true: `finite_difference`, `reproduced` and `not_along_contact`. [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#checks and #verdict @ 7480c3a]
- **Reproduction.** The recomputed spectrum is the one slice 31 judged. It has 141 modes, `n_imaginary` 0 and one soft mode, all equal to slice 31's. The largest deviation over all 141 modes, compared in ascending order, is 0.021 cm⁻¹, and the soft mode moved by 0.0015 cm⁻¹ (−17.8912 against −17.8927). Both are far below the 1.0 cm⁻¹ tolerance. The gradient max at the geometry is 6.70176e-4 Eh/Å, against slice 31's last relax value of 6.70183e-4. [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#reproduction and #gradient @ 7480c3a]
- **The mode-character line:** soft mode −17.89 cm-1: overlap Ru6-H3 0.0019, Ru6-C0 0.0008 (threshold 0.30); top atoms 26 H 0.104, 24 H 0.086, 22 H 0.080, 21 H 0.065, 41 H 0.053; not along the agostic contact. [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#character @ 7480c3a]
- **What moves.** Ru6, C0 and H3 together carry 0.83 % of the mode's squared amplitude (`share_ru6_c0_h3` 0.0083). The top atoms are ligand hydrogens away from the agostic unit, read from the covalent graph of `p_uma_relaxed.xyz`:
  - H24 and H26 (shares 0.086 and 0.104, 0.190 together) are on C15, the N14 methyl of the N-heterocyclic carbene whose carbene carbon C16 is bonded to Ru6. C15 is 3.23 Å from Ru6.
  - H21 (on C12) and H22 (on C13), shares 0.065 and 0.080, are on the carbene's saturated N11–C12–C13–N14 backbone, about 4.2 Å from Ru6.
  - H41 (0.053) is the C30–H on the ring that carries N29–H40, 4.96 Å from Ru6.

  [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#character.top_atoms @ 7480c3a, research/cores/v0.7.0/measure-r22/ru-ch3-uma/p_uma_relaxed.xyz @ 945092b]
- **Rotor or twist.** The motion reads as a carbene-ligand twist: the N-methyl (C15) rotor together with the carbene's backbone CH2 groups, with a small part on the N29 ring. It is not motion of the agostic unit. The top five atoms hold only 0.39 of the amplitude, so the mode is spread over the ligand rather than being a single clean methyl rotor. Neither the mode vector nor the Hessian was committed (item 9), so this description rests on the top-atom shares and the graph, not on a view of the whole vector. [confidence: medium; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#character @ 7480c3a]
- **Information-only overlaps (not judged).** Cartesian: C0–H3 0.0007, Ru6–C1 0.0006, C0–C7 0.00008. Mass-weighted: Ru6–H3 0.0013, Ru6–C0 0.0017. Every one is below the ~0.08 expected of a random direction in 147 dimensions. [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#character.overlap_info and #character.overlap_mass_weighted @ 7480c3a]
- **Calculator.** `cuda`, `uma-s-1p2p1` / omol, `high-precision`, checkpoint sha256 `b2673b85037b075674c25f55c34ffe1ff1e15db924be977b10a184765df0d5ce`, fairchem-core 2.26.0 and torch 2.13.0. This record equals slice 31's exactly. The installed tree sha256 is `7a83c872…`, slice 31's. The Hessian took 294 FD gradient runs in 21.1 s, and the whole run took 38.3 s with the model load. [confidence: high; source: research/cores/v0.7.0/measure-r23/ru-ch3-mode/run.json#calculator, #eta_tsopt_tree_sha256 and #stages @ 7480c3a]
- **What follows.** The lead rows the advisor with the mode-character line. Under mission §5.12, R14 part 3 (the second Phase G) may then be compiled with `ru_ins_ch3` as the Ru item. This slice places no fixture and starts no Phase G. Slice 31's records are unchanged. [confidence: high; source: missions/release-0.7.0/slices/32-r23-ru-ch3-mode-character/SPEC.md#6 @ 945092b]
