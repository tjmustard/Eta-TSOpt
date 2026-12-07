# Progress - 05-shipped-priors

> Current state and retained outcomes for this slice. `hyper_spec.py progress` regenerates
> "Current state" and appends to "Outcomes"; never rewrite an Outcomes line.

## Current state

<!-- BEGIN HACF GENERATED: current-state -->
- hacf_status: audited
- status: done
- last event: 2026-12-07T03:50:07+00:00 audited
<!-- END HACF GENERATED: current-state -->

## Outcomes

- 2026-12-06T22:41:46+00:00 compiled - created by hyper_scope.py slice create
- 2026-12-07T01:10:11+00:00 executing - escape_tracking: v1 Start: a54fdd865faedcc5fd01fde79e58da0e429a01d7
- 2026-12-07T02:07:26+00:00 blocked - halt before mining: Transition1x energy dataset is wB97x_6-31G(d).energy (miner reads energy); spec silent; handed to lead, item 0 committed b96d638
- 2026-12-07T02:51:16+00:00 executing - escape_tracking: v1 resume after R4 f9996a3; Start a54fdd8
- 2026-12-07T03:21:57+00:00 executed
- 2026-12-07T03:45:50+00:00 audit_failed - audit FAIL iteration 1 of 5 (a54fdd8..cb65edf): records only. Progress lacks the item 1 values read with file+sha256, the item 9 page lines and the item 7(f) SHADOWED/FILLED lines; RUN.md lacks layout/posunit wall times and keeps a stale HALTED heading. Product verified correct.
- 2026-12-07T03:47:55+00:00 executing - escape_tracking: v1 fix round 1 after audit FAIL iter 1; records only
- 2026-12-07T03:47:55+00:00 executed - Fix round 1 (records only; audit FAIL iter 1). Code, table and tests unchanged since cb65edf. ITEM 1: values read from the captures in ~/.hacf/ts-hacf/sources/v0.5.0/ (all 8 sha256 re-hashed 2026-12-07 and equal to CAPTURE.md; values below are taken from the committed table motif_priors.json and CAPTURE.md): L1 (two entries, both 2.351 A, symmetric TS): C_sp3_cn4--breaking:acyclic--Cl_term_cn1 and C_sp3_cn4--forming:acyclic--Cl_none_cn0. Kubelka et al. 2017, DOI 10.1021/acs.jpca.6b12240; capture kubelka2017_PMC5330660.xml sha256 42fc1215a22adf29d58c7d7ffb13aee9a8b519f91193db27543b70a1ad4aa3ad; locator "Table 1, row A–Cl (TS), column CH3Cl"; theory ZORA-OLYP/TZ2P; read_from table_text (parsed from the XML by check_priors); licence CC-BY-NC-ND. L2: C_sp2_cn3--forming:ring6--C_sp2_cn3 = 2.27 A. Black et al. PNAS 2012, DOI 10.1073/pnas.1209316109; capture black2012_pnas.pdf sha256 82af44138d9f34724d4488c8e820f792b3b665373b79e5a1ebe9204e8c63a09e; locator "Table 1, row R1 (298 K), column C─C distance at saddle point (Å)"; theory B3LYP/6-31G(d); read_from table_text (CHECK-BY-EYE); licence none stated (PNAS; one numeric fact, F7-A); retrieved 2026-12-07. L3: C_sp2_cn3--breaking:ring3--Cl_term_cn1 = 2.09 A. Vermeeren et al. 2018, DOI 10.1038/s41598-018-28998-3; capture vermeeren2018_Fig4_HTML.png sha256 6e9db04662696c15b5ea47065b7e664388e99c03d59ac3c6ea8ac5ba8af050c2; locator "Fig. 4, row Pd(PH3)2, column C–Cl, label C–Cl"; theory ZORA-BLYP/TZ2P; read_from figure_image (CHECK-BY-EYE); licence CC-BY-4.0. L4: Cl_term_cn1--forming:ring3--Pd_sd_cn2 = 2.52 A. Same capture, sha256 and theory as L3; locator "Fig. 4, row Pd(PH3)2, column C–Cl, label Pd–Cl". L5: C_sp2_cn3--forming:ring3--Pd_sd_cn2 = 2.20 A. Same capture, sha256 and theory as L3; locator "Fig. 4, row Pd(PH3)2, column C–Cl, label Pd–C". ITEM 7(f): shadowed=0 (no mined key equals a literature key); filled=0 (no mined key equals a gap key). SHADOWED: none. FILLED: none. below_floor=297. ITEM 9, page lines (as in NOTES.md and the first handback): Credit: Schreiner et al. (Transition1x, DOI 10.1038/s41597-022-01870-w; dataset DOI 10.6084/m9.figshare.19614657.v4). Licences: data MIT (DataCite); paper CC BY 4.0; Kubelka 2017 CC-BY-NC-ND (one numeric fact, F7-A); Vermeeren 2018 CC-BY-4.0; Black 2012 PNAS none stated (one numeric fact, F7-A); Transition1x loader repository no licence (not used). Q3 caveat, verbatim: "the slope was measured on small H/C/N/O molecules and may not transfer to Pd or other metals." R3 rules: slopes above 2000 samples are fitted on a stated strided subsample; dihedral statistics are taken on the circle (largest-gap frame), with bounds clipped to [-pi, pi]; skipped reactions are counted, with their reasons (1 of 10073: coordinates, coordinate rank deficient: expected 33, got 32). R4: the energy unit is eV, source the Transition1x repository README capture (t1x_loader_README.md, sha256 7a42aa9a7e6aefb1241d9f3525c79049eac57d35759264cdeee34b9a6ae857a4); the README describes the loader's dictionary key of the same name as the HDF5 dataset wB97x_6-31G(d).energy. SHADOWED and FILLED lines: none.
- 2026-12-07T03:50:07+00:00 audited
