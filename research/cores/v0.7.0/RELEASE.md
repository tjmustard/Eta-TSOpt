# RELEASE v0.7.0: the release record (release_report.py)

Generated from the shipped tables and the committed records; repo-relative paths only.

## Library counts

VALIDATE counts organic=267 organometallic=12 organometallic_bonds=12 cores=4 families=1
VALIDATE targets organic=met organometallic=unmet cores=unmet families=unmet
AC1 organic=267 organometallic=12 organometallic_bonds=12 cores=4 families=1 metal_gated=false
- AC1's metal targets are reported, not gated, in this release: v0.7.0 ships 12 organometallic/halide keys and 4 metal cores across 1 family (Pd), against the handoff's 40, 15 and five families. Those targets move to v0.8.0 with Ni, Pt/Ir, Rh and Ru. The organic target (150) and zero findings are gated.

## Shipped metal cores

CORE template_id=pd0_pph3x2_arbr_oa_v1 reaction_class=pd_oa_arbr (model: Pd(PH3)2 + ArBr -> cis-Pd(Ar)(Br)(PH3)2, GFN2-xTB) theory=GFN2-xTB xtb_version=6.8.0 eta_tsopt_version=0.6.0
CORE template_id=pd0_pph3x2_arcl_oa_v1 reaction_class=pd_oa_arcl (model: Pd(PH3)2 + ArCl -> cis-Pd(Ar)(Cl)(PH3)2, GFN2-xTB) theory=GFN2-xTB xtb_version=6.8.0 eta_tsopt_version=0.6.0
CORE template_id=pd0_pph3x2_ari_oa_v1 reaction_class=pd_oa_ari (model: Pd(PH3)2 + ArI -> cis-Pd(Ar)(I)(PH3)2, GFN2-xTB) theory=GFN2-xTB xtb_version=6.8.0 eta_tsopt_version=0.6.0
CORE template_id=pd2_pph3x2_arpyrrolyl_re_v1 reaction_class=pd_re_arn (model: cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2, GFN2-xTB) theory=GFN2-xTB xtb_version=6.8.0 eta_tsopt_version=0.6.0

## Shipped computed priors

COMPUTED key=Br_term_cn1--breaking:ring3--C_sp2_cn3@Pd n=5 median=2.360787 iqr=0.018199 theory=GFN2-xTB
COMPUTED key=Br_term_cn1--forming:ring3--Pd_sd_cn2@Pd n=5 median=2.470555 iqr=0.005337 theory=GFN2-xTB
COMPUTED key=C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd n=3 median=2.172209 iqr=0.027421 theory=GFN2-xTB
COMPUTED key=C_sp2_cn3--breaking:ring3--I_term_cn1@Pd n=3 median=2.466984 iqr=0.007626 theory=GFN2-xTB
COMPUTED key=C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd n=4 median=2.027067 iqr=0.006584 theory=GFN2-xTB
COMPUTED key=C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd n=4 median=1.998421 iqr=0.005426 theory=GFN2-xTB
COMPUTED key=C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd n=11 median=2.011807 iqr=0.004490 theory=GFN2-xTB
COMPUTED key=Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.311653 iqr=0.010352 theory=GFN2-xTB
COMPUTED key=I_term_cn1--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.640371 iqr=0.003232 theory=GFN2-xTB
COMPUTED key=N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd n=4 median=1.992604 iqr=0.004560 theory=GFN2-xTB

## Comparisons

COMPARISON key=C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd scheme=lit theory=ZORA-BLYP/TZ2P median=2.090000 n=1
COMPARISON key=C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd scheme=lit theory=ZORA-BLYP/TZ2P median=2.200000 n=1
COMPARISON key=Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd scheme=lit theory=ZORA-BLYP/TZ2P median=2.520000 n=1

## Gaps

GAP motifs key=C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3 kind=dihedral reason=No cited dihedral for the Diels-Alder transition state.
GAP motifs key=C_sp3_cn4--breaking:ring3--Cl_term_cn1@Pd kind=bond reason=No verified source for the C–Cl distance in the Pd + CH3Cl insertion.
GAP motifs key=Cl_none_cn0--C_sp3_cn4--Cl_term_cn1 kind=angle reason=No cited angle: Kubelka et al. print no Cl–C–Cl angle for the SN2 transition state.
GAP cores template_id=pd0_biarylphosphine_arbr_oa_v1 reason=v0.7.0 (TJ Q2-A)
GAP cores template_id=pd2_pph3x2_arar_re_v1 reason=v0.7.0 GFN2 run: route_exit_1
GAP cores template_id=rh1_phosphine_5plus2_cycloaddition_v1 reason=v0.7.0 (TJ Q2-A)

## Phase G and the stall record

GATE totals wall_s=3795.908 grad_calls=33794 hess_calls=0 passed=0/5
GATE totals wall_s=4923.961 grad_calls=33231 hess_calls=154 passed=1/5
STALL2 family=pd S=12 R=0 C=4 T=0 core=4 heldout=FAIL verdict=continue reason=S+R<40,C+T<15,heldout=FAIL

## Panel re-run (runs2/SUMMARY.md)

PANEL2 passed=15/25
HELDOUT pd verdict=FAIL reason=band:relax_graph_changed
The Pd held-out is the only out-of-sample evidence for K_INIT (ADR-0072) and ΔE_ill (ADR-0073); the 25 panel runs are in-sample for both, because both were chosen on the first panel.

## Method preview (PREVIEW.md)

Job 1 (`ts-v070-preview-2direct`) ran `2:direct` alone; job 2 (`ts-v070-preview-rest`) ran `guess`, `scan`, `3 (from x0)` and `1.5` together, as four processes at once. Wall times are not comparable across those two jobs, and within job 2 only between runs of the same method; gradients and Hessians are the primary cost.
METHOD 1.5 rxn=pd_oa_arcl passed=n/a (no prior) grad=0 hess=0 geq=0 check_geq=0 wall_s=2.520 median_wall_s=0.504
METHOD 1.5 rxn=pd_oa_arbr passed=n/a (no prior) grad=0 hess=0 geq=0 check_geq=0 wall_s=2.522 median_wall_s=0.502
METHOD 1.5 rxn=pd_oa_ari passed=n/a (no prior) grad=0 hess=0 geq=0 check_geq=0 wall_s=2.574 median_wall_s=0.515
METHOD 1.5 rxn=pd_re_arar passed=n/a (no prior) grad=0 hess=0 geq=0 check_geq=0 wall_s=2.045 median_wall_s=0.511
METHOD 1.5 rxn=pd_re_arn passed=n/a (no prior) grad=0 hess=0 geq=0 check_geq=0 wall_s=2.563 median_wall_s=0.513
METHOD 2:direct rxn=pd_oa_arcl passed=0/5 grad=10050 hess=8 geq=11058 check_geq=0 wall_s=3434.218 median_wall_s=471.573
METHOD 2:direct rxn=pd_oa_arbr passed=0/5 grad=8789 hess=4 geq=9365 check_geq=0 wall_s=3019.715 median_wall_s=695.621
METHOD 2:direct rxn=pd_oa_ari passed=0/5 grad=9066 hess=0 geq=9066 check_geq=0 wall_s=3172.688 median_wall_s=659.201
METHOD 2:direct rxn=pd_re_arar passed=0/4 grad=7315 hess=11 geq=9433 check_geq=329 wall_s=5260.731 median_wall_s=1183.236
METHOD 2:direct rxn=pd_re_arn passed=2/5 grad=7171 hess=14 geq=9727 check_geq=722 wall_s=4710.467 median_wall_s=861.416
METHOD guess rxn=pd_oa_arcl passed=0/5 grad=398 hess=169 geq=23732 check_geq=0 wall_s=804.955 median_wall_s=149.495
METHOD guess rxn=pd_oa_arbr passed=1/5 grad=402 hess=152 geq=21576 check_geq=575 wall_s=858.897 median_wall_s=174.012
METHOD guess rxn=pd_oa_ari passed=0/5 grad=440 hess=151 geq=21506 check_geq=126 wall_s=870.975 median_wall_s=182.864
METHOD guess rxn=pd_re_arar passed=0/4 grad=224 hess=84 geq=17276 check_geq=656 wall_s=957.016 median_wall_s=237.393
METHOD guess rxn=pd_re_arn passed=2/5 grad=356 hess=123 geq=23270 check_geq=693 wall_s=1175.522 median_wall_s=235.298
METHOD scan rxn=pd_oa_arcl passed=3/5 grad=6353 hess=94 geq=19313 check_geq=1125 wall_s=3115.919 median_wall_s=690.693
METHOD scan rxn=pd_oa_arbr passed=5/5 grad=6455 hess=35 geq=11435 check_geq=1550 wall_s=3152.545 median_wall_s=654.439
METHOD scan rxn=pd_oa_ari passed=3/5 grad=5158 hess=17 geq=7558 check_geq=1439 wall_s=2517.269 median_wall_s=485.772
METHOD scan rxn=pd_re_arar passed=0/4 grad=6120 hess=56 geq=17220 check_geq=1408 wall_s=4894.550 median_wall_s=1210.711
METHOD scan rxn=pd_re_arn passed=3/5 grad=8490 hess=60 geq=19956 check_geq=1465 wall_s=6371.425 median_wall_s=1337.251
METHOD 3 (from x0) rxn=pd_oa_arcl passed=0/5 grad=9875 hess=0 geq=9875 check_geq=0 wall_s=972.660 median_wall_s=202.538
METHOD 3 (from x0) rxn=pd_oa_arbr passed=0/5 grad=6379 hess=0 geq=6379 check_geq=0 wall_s=837.315 median_wall_s=171.168
METHOD 3 (from x0) rxn=pd_oa_ari passed=0/5 grad=6259 hess=0 geq=6259 check_geq=0 wall_s=824.095 median_wall_s=181.858
METHOD 3 (from x0) rxn=pd_re_arar passed=0/4 grad=4982 hess=0 geq=4982 check_geq=0 wall_s=1310.867 median_wall_s=296.233
METHOD 3 (from x0) rxn=pd_re_arn passed=0/5 grad=5471 hess=0 geq=5471 check_geq=0 wall_s=1433.283 median_wall_s=279.817

## Stated

The open-shell Ni radical alkyl-aryl reductive elimination is out of scope (mission section 3.2).
AC2 tests one new substrate class per family at level 1; Ru compares GFN2-derived priors with a DFT geometry (the advisor's ~0.1 A note); a miss is reported with its number, never tuned.
Every shipped value is approved=false (TJ Q2).
AC2[Ru] is reported, not gated, in v0.7.0: no Ru [2+2] key ships, so the two Martinez 2022 [2+2] held-outs cannot reach a level-1 hit; they are kept, local-only, for when one ships.
AC2[Pd] is reported, not gated, in v0.7.0: the Pd held-out (2-chloropyridine) failed in its reactant relax, where GFN2 binds the pyridine N to Pd (research/cores/v0.7.0/heldout-diag/HELDOUT_DIAG.md), so there is no held-out TS and the Pd priors and cores have no out-of-sample test in this release.
- Metal coverage is Pd only. TJ waived the five-family gate for Pd alone: Pd passed the second Phase G and ships its GFN2 panel; Ni, Pt/Ir, Rh and Ru ship no metal prior or core in this release.
- The two Phase G records ship as measured: attempt 1 passed 0 of 5 (research/cores/v0.7.0/GATE.md, diagnosed in DIAGNOSIS.md) and attempt 2 passed 1 of 5, Pd (GATE2.md, diagnosed in DIAGNOSIS2.md, with the follow-up measurements in measure-r28/MEASURE_R28.md).
- Ni, Pt/Ir, Rh and Ru move to v0.8.0, starting from those measurements. AC2 does not test Ni, Pt/Ir or Rh in this release: their held-outs are run only with their panels.
- AC1's metal targets are reported, not gated, in this release: v0.7.0 ships 12 organometallic/halide keys and 4 metal cores across 1 family (Pd), against the handoff's 40, 15 and five families. Those targets move to v0.8.0 with Ni, Pt/Ir, Rh and Ru. The organic target (150) and zero findings are gated.
AC1 organic=267 organometallic=12 organometallic_bonds=12 cores=4 families=1 metal_gated=false
