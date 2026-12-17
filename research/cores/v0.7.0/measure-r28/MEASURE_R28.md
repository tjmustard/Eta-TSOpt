# R28 measurements: Ni/Rh scan reach and Ru band rerun (not a gate attempt)

<!-- BEGIN GENERATED: measure-r28 -->
```text
MEASURE ni-reach reach=1.11 scan=displacement_limit bracket=0.9999999999999999,none scan_prfo=none refuted=true route_exit=1 tier=3 grad=2736 hess=34 wall_s=618.133
MEASURE rh-reach reach=2.56 scan=converged bracket=1.25,1.2999999999999998 scan_prfo=max_hessian_refreshes refuted=true route_exit=1 tier=3 grad=3340 hess=68 wall_s=1681.046
MEASURE ru-band failure=calculator_error cause=exit_nonzero image=5 refuted=false grad=4241 wall_s=755.231
```
<!-- END GENERATED: measure-r28 -->

## ni-reach

- With the reach at 1.11 Å, the scan still stopped `displacement_limit`: 12 points, bracket `[1.0, null]`, highest point at 1.1 Å, the last one under the reach; it bracketed no maximum, so no scan P-RFO ran. [confidence: high; source: research/cores/v0.7.0/measure-r28/ni-reach/run.json#scan @ 06f9c8b]
- Attempt 2, at 0.85 Å, stopped the same way after 9 points with bracket `[0.7, null]` and its highest point at 0.8 Å. [confidence: high; source: research/cores/v0.7.0/DIAGNOSIS2.md#ni @ c0039b1]
- The route went on to tier `3` (`lanczos_rfo`), which stopped `max_steps`: not converged, IRC not verified, `route_exit` 1, 2736 gradients, 618 s. [confidence: high; source: research/cores/v0.7.0/measure-r28/ni-reach/run.json#escalations @ 06f9c8b]
- DIAGNOSIS2's "refuted by": "scan still brackets no maximum, or its P-RFO does not converge". This run refutes the Ni candidate (`refuted_by` `scan_no_bracket:displacement_limit`): the energy was still rising at the full |Δq|. [confidence: high; source: research/cores/v0.7.0/measure-r28/ni-reach/run.json#refuted_by @ 06f9c8b; research/cores/v0.7.0/DIAGNOSIS2.md#candidate-changes @ c0039b1]

## rh-reach

- With the reach at 2.56 Å, the scan converged: 18 points, a maximum bracketed in `[1.25, 1.30]` Å, best point at 1.275 Å, about half of the 2.555 Å |Δq|. [confidence: high; source: research/cores/v0.7.0/measure-r28/rh-reach/run.json#scan @ 6ca6161]
- Its P-RFO from the bracket stopped `max_hessian_refreshes` after 96 steps (the route's limit is 33 refreshes). [confidence: high; source: research/cores/v0.7.0/measure-r28/rh-reach/run.json#scan.prfo @ 6ca6161; src/eta_tsopt/router/universal.py:85 @ 133a49a]
- The route went on to tier `3` (`lanczos_rfo`), which stopped `max_steps`: not converged, IRC not verified, `route_exit` 1, 3340 gradients, 68 Hessians, 1681 s. [confidence: high; source: research/cores/v0.7.0/measure-r28/rh-reach/run.json#escalations @ 6ca6161]
- DIAGNOSIS2's "refuted by" is the same as Ni's. This run refutes the Rh candidate on its second half (`refuted_by` `scan_prfo:max_hessian_refreshes`): the extended reach fixed the bracket (attempt 2 had `[0.7, null]`), but P-RFO from it did not converge. [confidence: high; source: research/cores/v0.7.0/measure-r28/rh-reach/run.json#refuted_by @ 6ca6161; research/cores/v0.7.0/DIAGNOSIS2.md#rh @ c0039b1]

## ru-band

- `failure` is `calculator_error` again, `converged` false, 4241 gradients, the same count as attempt 2; all 11 image energies equal attempt 2's (0, 74.6, 177.0, 525.2, 97.7, 433.8, 125.1, 98.8, 53.3, 30.5, −3.3 kcal from r). [confidence: high; source: research/cores/v0.7.0/measure-r28/ru-band/band/band.json#image_energies_eh @ 133a49a; research/cores/v0.7.0/DIAGNOSIS2.md#ru @ c0039b1]
- `band_error`'s first line: `CalculatorRunError: xtb exited with 128`. xtb's own text says `scf: Self consistent charge iterator did not converge`, with an HOMO-LUMO gap of 0.0378 eV in its last printout. [confidence: high; source: research/cores/v0.7.0/measure-r28/ru-band/band/band.json#band_error @ 133a49a]
- The failing image is row 5, +433.8 kcal above r and +437.1 above p, the second-highest image; its coordinates are in `band/failing_image.xyz`. Both ends relaxed and converged, and `relax_error` is null. [confidence: high; source: research/cores/v0.7.0/measure-r28/ru-band/run.json#band_failing_image @ 133a49a; research/cores/v0.7.0/measure-r28/ru-band/band/band.json#relax_converged @ 133a49a]
- `cause_class` is `exit_nonzero` (`xtb_cli.py`'s "xtb exited with"). DIAGNOSIS2's Ru candidate is **not** refuted: the rerun names one of its candidates (`xtb_cli.py:191`), an SCC failure at a +434 kcal image. [confidence: high; source: research/cores/v0.7.0/measure-r28/ru-band/run.json#cause_class @ 133a49a; src/eta_tsopt/calculators/xtb_cli.py:184-203 @ 133a49a]

## For TJ

- Ni: at the full 1.11 Å reach the scan was still climbing at its last point; the reach candidate is refuted. [confidence: high; source: research/cores/v0.7.0/measure-r28/ni-reach/run.json#refuted_by @ 06f9c8b]
- Rh: the 2.56 Å reach found a maximum at 1.275 Å, but its P-RFO used up its 33 Hessian refreshes; the route still failed, so the candidate is refuted. [confidence: high; source: research/cores/v0.7.0/measure-r28/rh-reach/run.json#refuted_by @ 6ca6161]
- Ru: the band failed in the same place, and now we know why: xtb's SCC did not converge at image 5 (+434 kcal, gap 0.04 eV), so xtb exited 128. [confidence: high; source: research/cores/v0.7.0/measure-r28/ru-band/run.json#cause_class @ 133a49a]
- Pt: the scan now records its relax's own stop reason (`relax_stop_reason`); there was no Pt run. [confidence: high; source: src/eta_tsopt/scan/bisection.py @ 2301129]
- The lead's choice for you: A (Pd only), a third attempt (it still needs a Pt waiver), or C.
