# PANEL pd_re_arar: written by panel_report.py. grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess.
RUN pd_re_arar/H verdict=FAIL reason=route_exit_1 band_converged=True band_grad=2101 relax_grad=223 band_wall_s=188.357 route_exit=1 route_grad=3091 route_hess=27 route_wall_s=1961.283 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd,C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--C_sp2_cn3@Pd
BAND pd_re_arar/H levels=2 peak_ill_defined=false guess_level=1 grad_total=2101 grad_per_level=1496,605 margins_kcal=0.2259,0.5269 thresholds_kcal=0.5000,0.0234
CHECKS pd_re_arar/H 2:direct:not_converged,guess:reaction_mismatch,scan:not_distinct,3:not_distinct  tier3_start=guess:21
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-43.41300521 e_last=-43.48203975 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=166 e_first=-43.31773600 e_last=-43.41264523 min_fmax_frame=
TRAJ band/band/L1/band_final.xyz.gz frames=11 e_first=-43.41300521 e_last=-43.45287349 min_fmax_frame=
TRAJ band/band/L1/peak_per_iter.xyz.gz frames=67 e_first=-43.40516500 e_last=-43.41132173 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=17 e_first=-43.41266149 e_last=-43.41229463 min_fmax_frame=15
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=6 e_first=-43.41311034 e_last=nan min_fmax_frame=
TRAJ route/traj/3.check_ts.xyz.gz frames=1 e_first=-43.41222593 e_last=-43.41222593 min_fmax_frame=
TRAJ route/traj/3.irc_backward.xyz.gz frames=1 e_first=-43.41225640 e_last=-43.41225640 min_fmax_frame=
TRAJ route/traj/3.irc_forward.xyz.gz frames=1 e_first=-43.48248256 e_last=-43.48248256 min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=2 e_first=-43.41222752 e_last=-43.41222593 min_fmax_frame=1
TRAJ route/traj/guess.check_ts.xyz.gz frames=1 e_first=-43.41222971 e_last=-43.41222971 min_fmax_frame=
TRAJ route/traj/guess.irc_backward.xyz.gz frames=1 e_first=-43.41330302 e_last=-43.41330302 min_fmax_frame=
TRAJ route/traj/guess.irc_forward.xyz.gz frames=1 e_first=-43.48248724 e_last=-43.48248724 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=28 e_first=-43.41132173 e_last=-43.41222971 min_fmax_frame=27
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-43.41210281 e_last=-43.41210281 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-43.41213561 e_last=-43.41213561 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-43.48245023 e_last=-43.48245023 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=10 e_first=-43.41354059 e_last=-43.40561922 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=38 e_first=-43.40550550 e_last=-43.41210281 min_fmax_frame=37
RUN pd_re_arar/Me verdict=FAIL reason=band:calculator_error band_converged=False band_grad=4223 relax_grad=234 band_wall_s=291.775 route_exit=None route_grad=None route_hess=None route_wall_s=0.0 tiers=none run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd,C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--C_sp2_cn3@Pd
BAND pd_re_arar/Me levels=1 peak_ill_defined=null guess_level=null grad_total=4223 grad_per_level=4223 margins_kcal=null thresholds_kcal=null
CHECKS pd_re_arar/Me none  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-46.58329355 e_last=-46.65309624 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=469 e_first=-46.47615873 e_last=-45.05320649 min_fmax_frame=
RUN pd_re_arar/OMe verdict=FAIL reason=route_exit_1 band_converged=True band_grad=2594 relax_grad=266 band_wall_s=267.468 route_exit=1 route_grad=7338 route_hess=53 route_wall_s=4345.243 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd,C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--C_sp2_cn3@Pd
BAND pd_re_arar/OMe levels=1 peak_ill_defined=false guess_level=0 grad_total=2594 grad_per_level=2594 margins_kcal=1.5506 thresholds_kcal=0.5000
CHECKS pd_re_arar/OMe guess:not_converged,scan:not_distinct,3:not_converged  tier3_start=guess:1
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-50.64580982 e_last=-50.71583671 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=288 e_first=-50.53393925 e_last=-50.64247114 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=12 e_first=-50.64585454 e_last=-50.63156141 min_fmax_frame=
TRAJ route/traj/2_direct.scan.relax.xyz.gz frames=500 e_first=-50.62868370 e_last=-50.63156141 min_fmax_frame=296
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-50.64231734 e_last=-50.63840531 min_fmax_frame=20
TRAJ route/traj/guess.prfo.xyz.gz frames=112 e_first=-50.64247114 e_last=-50.55242116 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-50.64476177 e_last=-50.64476177 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-50.64579619 e_last=-50.64579619 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-50.71600196 e_last=-50.71600196 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=10 e_first=-50.64622366 e_last=-50.63660731 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=56 e_first=-50.63643043 e_last=-50.64476177 min_fmax_frame=55
RUN pd_re_arar/F verdict=FAIL reason=route_exit_1 band_converged=True band_grad=2218 relax_grad=235 band_wall_s=201.793 route_exit=1 route_grad=3828 route_hess=26 route_wall_s=2281.364 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd,C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--C_sp2_cn3@Pd
BAND pd_re_arar/F levels=2 peak_ill_defined=false guess_level=1 grad_total=2218 grad_per_level=1613,605 margins_kcal=0.3777,0.3390 thresholds_kcal=0.5000,0.0238
CHECKS pd_re_arar/F 2:direct:reaction_mismatch,guess:reaction_mismatch,scan:reaction_mismatch,3:not_converged  tier3_start=guess:19
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-47.64441305 e_last=-47.71245557 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=179 e_first=-47.55299083 e_last=-47.64381122 min_fmax_frame=
TRAJ band/band/L1/band_final.xyz.gz frames=11 e_first=-47.64441305 e_last=-47.68364605 min_fmax_frame=
TRAJ band/band/L1/peak_per_iter.xyz.gz frames=67 e_first=-47.63655007 e_last=-47.64244090 min_fmax_frame=
TRAJ route/traj/2_direct.check_ts.xyz.gz frames=1 e_first=-47.64353794 e_last=-47.64353794 min_fmax_frame=
TRAJ route/traj/2_direct.irc_backward.xyz.gz frames=1 e_first=-47.64489637 e_last=-47.64489637 min_fmax_frame=
TRAJ route/traj/2_direct.irc_forward.xyz.gz frames=1 e_first=-47.71274002 e_last=-47.71274002 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=13 e_first=-47.64391396 e_last=-47.64353794 min_fmax_frame=12
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=5 e_first=-47.64459004 e_last=-47.64407908 min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-47.64345064 e_last=-47.64338280 min_fmax_frame=0
TRAJ route/traj/guess.check_ts.xyz.gz frames=1 e_first=-47.64346223 e_last=-47.64346223 min_fmax_frame=
TRAJ route/traj/guess.irc_backward.xyz.gz frames=1 e_first=-47.64483115 e_last=-47.64483115 min_fmax_frame=
TRAJ route/traj/guess.irc_forward.xyz.gz frames=1 e_first=-47.71277732 e_last=-47.71277732 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=25 e_first=-47.64244090 e_last=-47.64346223 min_fmax_frame=24
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-47.64336529 e_last=-47.64336529 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-47.64466964 e_last=-47.64466964 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-47.71273624 e_last=-47.71273624 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=10 e_first=-47.64515523 e_last=-47.63686101 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=35 e_first=-47.63676302 e_last=-47.64336529 min_fmax_frame=34
RUN pd_re_arar/CF3 verdict=FAIL reason=route_exit_1 band_converged=True band_grad=3260 relax_grad=210 band_wall_s=252.152 route_exit=1 route_grad=4522 route_hess=53 route_wall_s=3463.696 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd,C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--C_sp2_cn3@Pd
BAND pd_re_arar/CF3 levels=1 peak_ill_defined=false guess_level=0 grad_total=3260 grad_per_level=3260 margins_kcal=36.6409 thresholds_kcal=0.5000
CHECKS pd_re_arar/CF3 2:direct:not_converged,guess:not_converged,scan:reaction_mismatch,3:not_converged  tier3_start=scan:39
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-59.26858658 e_last=-59.33643372 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=362 e_first=-59.06991332 e_last=-59.25855933 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=16 e_first=-59.26786806 e_last=-59.24847971 min_fmax_frame=0
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=4 e_first=-59.26797384 e_last=nan min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-59.26815266 e_last=-59.26804596 min_fmax_frame=0
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-59.25855933 e_last=-59.24020591 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-59.26815093 e_last=-59.26815093 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-59.26944077 e_last=-59.26944077 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-59.33625014 e_last=-59.33625014 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=10 e_first=-59.26973581 e_last=-59.26065757 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=51 e_first=-59.26058918 e_last=-59.26815093 min_fmax_frame=50
PANEL totals rxn=pd_re_arar wall_s=13253.131 grad_calls=34343 hess_calls=159 passed=0/5
CORE pd2_pph3x2_arar_re_v1 gap reason=v0.7.0 GFN2 run: route_exit_1
