# Progress - 05-shipped-cores

> Current state and retained outcomes for this slice. `hyper_spec.py progress` regenerates
> "Current state" and appends to "Outcomes"; never rewrite an Outcomes line.

## Current state

<!-- BEGIN HACF GENERATED: current-state -->
- hacf_status: audited
- status: done
- last event: 2026-12-07T20:41:06+00:00 audited
<!-- END HACF GENERATED: current-state -->

## Outcomes

- 2026-12-07T12:07:21+00:00 compiled - created by hyper_scope.py slice create
- 2026-12-07T18:52:02+00:00 executing - escape_tracking: v1 Start: 1118fbf
- 2026-12-07T19:37:50+00:00 blocked - Halt: match_core tie on DA parent reactant picks the diene-reversed map (test 6b fails, audited projection/router), and audited test_core_schema.py::test_shipped_table_has_gaps_only asserts an empty shipped table.
- 2026-12-07T19:44:05+00:00 executing - escape_tracking: v1 Start: 1118fbf
- 2026-12-07T20:15:54+00:00 executed - Start: 1118fbf. Replan R7: f799973. motif_priors.json sha256 688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad. AC1gfn2 template=diels_alder_c6_4plus2_v1 fit_rmsd=0.43468634061101263 core_rmsd=2.286784589850983e-14 relax=True gate_norm=0.0032995472832012588 prfo_grad=1 core_rmsd_after_prfo=0.01106344174359638 irc=True match=True grad=135 hess=2 xtb=6.8.0 (1 passed, exit 0) RERUN diels_alder_c6_4plus2_v1 priors=same verified=True match=True core_rmsd=0.000000 ok (exit 0) CORE diels_alder_c6_4plus2_v1 n_matches=4 fit_rmsd=0.067768 eligible=True reason=None CORE diels_alder_c6_4plus2_v1 ok; CORES entries=1 computed=1 lit=0 gaps=3 failures=0 Pd core is a gap: DERIVE pd0_pph3x2_arcl_oa_v1 FAIL:not_converged (route exit 1). Gate step 1: 1276 passed; mypy/ruff/format/priors/cores exit 0; homescan exit 1, no match. SPEC item 1 product is 1-methylcyclohexene.
- 2026-12-07T20:41:06+00:00 audited
