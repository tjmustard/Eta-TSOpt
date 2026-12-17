# SUMMARY pd panel re-run: written by panel_report.py.
PANEL2 passed=15/25
first panel (slice 12, uncommitted, R31): 3/25
HELDOUT pd verdict=FAIL reason=band:relax_graph_changed
The Pd held-out is the only out-of-sample evidence for K_INIT (ADR-0072) and ΔE_ill (ADR-0073); the 25 panel runs are in-sample for both, because both were chosen on the first panel.
The Pd held-out run failed (reason above), so in v0.7.0 K_INIT and ΔE_ill have no out-of-sample evidence (R44).
RECHECK pd_oa_arbr/F stage=guess test_failed=reaction_mismatch n_below_cutoff=1 imaginary_cm1=-141.0 soft_imaginary_cm1=none forward=true/converged backward=true/converged reaction_match=false
RECHECK pd_oa_arbr/F stage=scan test_failed=null n_below_cutoff=1 imaginary_cm1=-141.9 soft_imaginary_cm1=none forward=true/converged backward=true/converged reaction_match=true
RECHECK pd_oa_ari/F stage=guess test_failed=mode_count n_below_cutoff=0 imaginary_cm1=none soft_imaginary_cm1=-46.7 forward=false/None backward=false/None reaction_match=null
RECHECK pd_oa_ari/F stage=scan test_failed=not_distinct n_below_cutoff=1 imaginary_cm1=-103.8 soft_imaginary_cm1=none forward=true/converged backward=true/converged reaction_match=null
RECHECK pd_oa_ari/F stage=3 test_failed=not_converged n_below_cutoff=null imaginary_cm1=none soft_imaginary_cm1=none forward=false/None backward=false/None reaction_match=null
ARAR H verdict=FAIL reason=route_exit_1
BAND pd_re_arar/H levels=2 peak_ill_defined=false guess_level=1 grad_total=2101 grad_per_level=1496,605 margins_kcal=0.2259,0.5269 thresholds_kcal=0.5000,0.0234
CHECKS pd_re_arar/H 2:direct:not_converged,guess:reaction_mismatch,scan:not_distinct,3:not_distinct  tier3_start=guess:21
ARAR H lowest6=none
ARAR Me verdict=FAIL reason=band:calculator_error
BAND pd_re_arar/Me levels=1 peak_ill_defined=null guess_level=null grad_total=4223 grad_per_level=4223 margins_kcal=null thresholds_kcal=null
CHECKS pd_re_arar/Me none  tier3_start=none
ARAR Me lowest6=none
ARAR OMe verdict=FAIL reason=route_exit_1
BAND pd_re_arar/OMe levels=1 peak_ill_defined=false guess_level=0 grad_total=2594 grad_per_level=2594 margins_kcal=1.5506 thresholds_kcal=0.5000
CHECKS pd_re_arar/OMe guess:not_converged,scan:not_distinct,3:not_converged  tier3_start=guess:1
ARAR OMe lowest6=none
ARAR F verdict=FAIL reason=route_exit_1
BAND pd_re_arar/F levels=2 peak_ill_defined=false guess_level=1 grad_total=2218 grad_per_level=1613,605 margins_kcal=0.3777,0.3390 thresholds_kcal=0.5000,0.0238
CHECKS pd_re_arar/F 2:direct:reaction_mismatch,guess:reaction_mismatch,scan:reaction_mismatch,3:not_converged  tier3_start=guess:19
ARAR F lowest6=none
ARAR CF3 verdict=FAIL reason=route_exit_1
BAND pd_re_arar/CF3 levels=1 peak_ill_defined=false guess_level=0 grad_total=3260 grad_per_level=3260 margins_kcal=36.6409 thresholds_kcal=0.5000
CHECKS pd_re_arar/CF3 2:direct:not_converged,guess:not_converged,scan:reaction_mismatch,3:not_converged  tier3_start=scan:39
ARAR CF3 lowest6=none
