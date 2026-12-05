Planned: slice 04-scanners (OPR.0.2.0.4), US-002, rejected an explicit initial_step only when it was literally below the step cutoff, so that an explicit 0.1 raised against a carbon-carbon cutoff of 0.10 Å.

What forced the replan: the build halted on 04. compute_step_cutoff([24.0]) returns 2.4/24.0 = 0.09999999999999999, so the literal rule let an explicit 0.1 through, against TJ's C–C = 0.10 (Q1) and the proof contract.

What changed: the lead ruled a rounding-safe comparison. Slice 04 US-002 now rejects an explicit initial_step when initial_step <= step_cutoff or math.isclose(initial_step, step_cutoff, rel_tol=1e-12, abs_tol=0.0). One proof case was added: an explicit 0.0999 with carbon-carbon masses also raises. Slices 01 to 03 are unchanged, and compute_step_cutoff is not rounded.

Source: commit 74dd7ee (HACF-Replan-Of OPR.0.2.0.4), R2 in missions/release-0.2.0/SPEC.md section 2.4.
