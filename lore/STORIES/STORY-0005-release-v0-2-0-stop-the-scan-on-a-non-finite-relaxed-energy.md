Planned: slice 04-scanners (OPR.0.2.0.4), US-005 step 4, would hand a converged relaxation's energy straight to the ridge scan.

What forced the replan: the slice 02 audit (row qitem-20261205164619-cbec517c) found that RidgeScan.observe_point counts a NaN energy as downhill. A NaN anchor would therefore silently lose the barrier. No slice failed; this was found before the build of 04.

What changed: a converged relaxation whose energy is not finite now stops the scan with calculator_error before RidgeScan.observe_point or .start, the pre-relax included. The point is recorded as stopped, the records are kept and converged is False. One proof case was added, with the minimiser patched to return NaN at a converged point. Slices 01 to 03 are unchanged. Objective.at already rejects non-finite calculator output, so this guard is defence in depth.

Source: commit e4bb1fb (HACF-Replan-Of OPR.0.2.0.4), R1 in missions/release-0.2.0/SPEC.md section 2.4.
