# PANEL pd_oa_arcl: written by panel_report.py. grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess.
RUN pd_oa_arcl/H verdict=PASS reason=ok band_converged=True band_grad=1784 relax_grad=129 band_wall_s=92.442 route_exit=0 route_grad=2537 route_hess=56 route_wall_s=1066.891 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_arcl/H levels=1 peak_ill_defined=false guess_level=0 grad_total=1784 grad_per_level=1784 margins_kcal=2.4636 thresholds_kcal=0.5000
CHECKS pd_oa_arcl/H 2:direct:not_converged,guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-32.64880257 e_last=-32.64080528 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=198 e_first=-32.56158728 e_last=-32.61361976 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=13 e_first=-32.61802371 e_last=-32.61045159 min_fmax_frame=0
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-32.61361976 e_last=-32.62837555 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-32.62243411 e_last=-32.62243411 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-32.64895901 e_last=-32.64895901 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-32.64066886 e_last=-32.64066886 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=9 e_first=-32.64934260 e_last=-32.62293687 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=61 e_first=-32.62232332 e_last=-32.62243411 min_fmax_frame=60
RUN pd_oa_arcl/Me verdict=FAIL reason=route_exit_1 band_converged=True band_grad=1613 relax_grad=145 band_wall_s=123.198 route_exit=1 route_grad=4499 route_hess=68 route_wall_s=1460.328 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_arcl/Me levels=1 peak_ill_defined=false guess_level=0 grad_total=1613 grad_per_level=1613 margins_kcal=2.1590 thresholds_kcal=0.5000
CHECKS pd_oa_arcl/Me guess:not_converged,scan:not_converged,3:not_converged  tier3_start=guess:0
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-35.81962949 e_last=-35.81138199 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=179 e_first=-35.71818019 e_last=-35.78177480 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=9 e_first=-35.80883247 e_last=-35.79184194 min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-35.78177480 e_last=-35.78476773 min_fmax_frame=5
TRAJ route/traj/guess.prfo.xyz.gz frames=66 e_first=-35.78177480 e_last=-35.78171477 min_fmax_frame=0
TRAJ route/traj/scan.points.xyz.gz frames=9 e_first=-35.82027121 e_last=-35.79377779 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=102 e_first=-35.79293252 e_last=-35.79273966 min_fmax_frame=101
RUN pd_oa_arcl/OMe verdict=FAIL reason=route_exit_1 band_converged=True band_grad=803 relax_grad=152 band_wall_s=83.01 route_exit=1 route_grad=3530 route_hess=44 route_wall_s=1515.244 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_arcl/OMe levels=1 peak_ill_defined=false guess_level=0 grad_total=803 grad_per_level=803 margins_kcal=2.9077 thresholds_kcal=0.5000
CHECKS pd_oa_arcl/OMe guess:not_converged,scan:reaction_mismatch,3:not_converged  tier3_start=scan:29
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-39.88122887 e_last=-39.87318782 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=89 e_first=-39.78459664 e_last=-39.84094751 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=9 e_first=-39.87031604 e_last=-39.85360136 min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-39.85367577 e_last=-39.85367347 min_fmax_frame=52
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-39.84094751 e_last=-39.84904591 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-39.85368483 e_last=-39.85368483 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-39.87952888 e_last=-39.87952888 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-39.87276727 e_last=-39.87276727 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=9 e_first=-39.88158463 e_last=-39.85479624 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=39 e_first=-39.85395326 e_last=-39.85368483 min_fmax_frame=38
RUN pd_oa_arcl/F verdict=PASS reason=ok band_converged=True band_grad=1973 relax_grad=143 band_wall_s=89.792 route_exit=0 route_grad=3431 route_hess=56 route_wall_s=1302.008 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_arcl/F levels=1 peak_ill_defined=false guess_level=0 grad_total=1973 grad_per_level=1973 margins_kcal=0.7378 thresholds_kcal=0.5000
CHECKS pd_oa_arcl/F 2:direct:not_converged,guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-36.87763947 e_last=-36.87072938 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=219 e_first=-36.77803245 e_last=-36.84239130 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=10 e_first=-36.83041252 e_last=-36.82611981 min_fmax_frame=0
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=17 e_first=-36.87015477 e_last=-36.84028135 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=105 e_first=-36.84239130 e_last=-36.72099307 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-36.85144434 e_last=-36.85144434 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-36.87766617 e_last=-36.87766617 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-36.87063386 e_last=-36.87063386 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=9 e_first=-36.87773541 e_last=-36.85181981 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=54 e_first=-36.85119758 e_last=-36.85144434 min_fmax_frame=53
RUN pd_oa_arcl/CF3 verdict=PASS reason=ok band_converged=True band_grad=6482 relax_grad=141 band_wall_s=215.737 route_exit=0 route_grad=5989 route_hess=51 route_wall_s=2375.916 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_arcl/CF3 levels=1 peak_ill_defined=false guess_level=0 grad_total=6482 grad_per_level=6482 margins_kcal=5.9193 thresholds_kcal=0.5000
CHECKS pd_oa_arcl/CF3 guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-48.50091442 e_last=-48.49382996 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=720 e_first=-48.40064766 e_last=-48.46909444 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=119 e_first=-48.46909444 e_last=-48.47386208 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-48.47627645 e_last=-48.47627645 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-48.50092707 e_last=-48.50092707 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-48.49385363 e_last=-48.49385363 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=10 e_first=-48.50163525 e_last=-48.47624723 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=48 e_first=-48.47601632 e_last=-48.47627645 min_fmax_frame=47
PANEL totals rxn=pd_oa_arcl wall_s=8324.566 grad_calls=33351 hess_calls=275 passed=3/5
KEY C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd n=3 median=2.172209 iqr=0.027421 theory=GFN2-xTB
KEY C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.021644 iqr=0.006493 theory=GFN2-xTB
KEY Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.311653 iqr=0.010352 theory=GFN2-xTB
CORE pd0_pph3x2_arcl_oa_v1 atoms=8 imag_freq_cm1=-239.03543572243586 approved=False
