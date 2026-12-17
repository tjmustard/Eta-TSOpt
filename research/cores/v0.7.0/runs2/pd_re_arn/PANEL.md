# PANEL pd_re_arn: written by panel_report.py. grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess.
RUN pd_re_arn/H verdict=PASS reason=ok band_converged=True band_grad=2605 relax_grad=193 band_wall_s=165.717 route_exit=0 route_grad=3385 route_hess=51 route_wall_s=2086.296 tiers=1.5,2:direct,guess,scan run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd,N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--N_sp2_cn3@Pd
BAND pd_re_arn/H levels=2 peak_ill_defined=false guess_level=1 grad_total=2605 grad_per_level=2144,461 margins_kcal=-0.2809,0.0551 thresholds_kcal=0.5000,0.0201
CHECKS pd_re_arn/H 2:direct:not_converged,guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-41.55953321 e_last=-41.62021423 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=238 e_first=-41.37508739 e_last=-41.55998088 min_fmax_frame=
TRAJ band/band/L1/band_final.xyz.gz frames=11 e_first=-41.55953321 e_last=-41.56359639 min_fmax_frame=
TRAJ band/band/L1/peak_per_iter.xyz.gz frames=51 e_first=-41.55471492 e_last=-41.55923723 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=13 e_first=-41.56461422 e_last=-41.55201983 min_fmax_frame=0
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=5 e_first=-41.56546417 e_last=nan min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-41.55923723 e_last=-41.55923795 min_fmax_frame=10
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-41.55575997 e_last=-41.55575997 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-41.56576529 e_last=-41.56576529 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-41.62320926 e_last=-41.62320926 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-41.56533774 e_last=-41.54033288 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=42 e_first=-41.53944219 e_last=-41.55575997 min_fmax_frame=41
RUN pd_re_arn/Me verdict=FAIL reason=route_exit_1 band_converged=True band_grad=2576 relax_grad=320 band_wall_s=286.807 route_exit=1 route_grad=4474 route_hess=49 route_wall_s=3124.274 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd,N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--N_sp2_cn3@Pd
BAND pd_re_arn/Me levels=1 peak_ill_defined=false guess_level=0 grad_total=2576 grad_per_level=2576 margins_kcal=18.1024 thresholds_kcal=0.5000
CHECKS pd_re_arn/Me 2:direct:not_converged,guess:not_converged,scan:reaction_mismatch,3:not_converged  tier3_start=scan:31
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-44.73602473 e_last=-44.79457585 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=286 e_first=-44.49547641 e_last=-44.69704551 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=15 e_first=-44.71305809 e_last=-44.72292929 min_fmax_frame=14
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-44.72607089 e_last=-44.72571939 min_fmax_frame=0
TRAJ route/traj/guess.prfo.xyz.gz frames=115 e_first=-44.69704551 e_last=-44.72611510 min_fmax_frame=51
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-44.72608651 e_last=-44.72608651 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-44.73622143 e_last=-44.73622143 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-44.79435823 e_last=-44.79435823 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=13 e_first=-44.73671183 e_last=-44.71584623 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=36 e_first=-44.71054126 e_last=-44.72608651 min_fmax_frame=35
RUN pd_re_arn/OMe verdict=PASS reason=ok band_converged=True band_grad=3341 relax_grad=323 band_wall_s=303.803 route_exit=0 route_grad=1291 route_hess=3 route_wall_s=842.902 tiers=1.5,2:direct run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd,N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--N_sp2_cn3@Pd
BAND pd_re_arn/OMe levels=1 peak_ill_defined=false guess_level=0 grad_total=3341 grad_per_level=3341 margins_kcal=6.7721 thresholds_kcal=0.5000
CHECKS pd_re_arn/OMe 2:direct:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-48.79740363 e_last=-48.85684370 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=371 e_first=-48.65391563 e_last=-48.78159131 min_fmax_frame=
TRAJ route/traj/2_direct.check_ts.xyz.gz frames=1 e_first=-48.78748339 e_last=-48.78748339 min_fmax_frame=
TRAJ route/traj/2_direct.irc_backward.xyz.gz frames=1 e_first=-48.79792499 e_last=-48.79792499 min_fmax_frame=
TRAJ route/traj/2_direct.irc_forward.xyz.gz frames=1 e_first=-48.85685106 e_last=-48.85685106 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=7 e_first=-48.78267267 e_last=-48.78748339 min_fmax_frame=6
RUN pd_re_arn/F verdict=PASS reason=ok band_converged=True band_grad=2198 relax_grad=285 band_wall_s=213.789 route_exit=0 route_grad=1202 route_hess=5 route_wall_s=657.719 tiers=1.5,2:direct run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd,N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--N_sp2_cn3@Pd
BAND pd_re_arn/F levels=1 peak_ill_defined=false guess_level=0 grad_total=2198 grad_per_level=2198 margins_kcal=7.5304 thresholds_kcal=0.5000
CHECKS pd_re_arn/F 2:direct:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-45.78929715 e_last=-45.85267249 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=244 e_first=-45.75136375 e_last=-45.78048708 min_fmax_frame=
TRAJ route/traj/2_direct.check_ts.xyz.gz frames=1 e_first=-45.78553440 e_last=-45.78553440 min_fmax_frame=
TRAJ route/traj/2_direct.irc_backward.xyz.gz frames=1 e_first=-45.79598167 e_last=-45.79598167 min_fmax_frame=
TRAJ route/traj/2_direct.irc_forward.xyz.gz frames=1 e_first=-45.85228171 e_last=-45.85228171 min_fmax_frame=
TRAJ route/traj/2_direct.prfo.xyz.gz frames=15 e_first=-45.77489856 e_last=-45.78553440 min_fmax_frame=14
RUN pd_re_arn/CF3 verdict=PASS reason=ok band_converged=True band_grad=1874 relax_grad=305 band_wall_s=269.483 route_exit=0 route_grad=4035 route_hess=46 route_wall_s=3205.615 tiers=1.5,2:direct,guess,scan run_diff=C_sp2_cn3--forming:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd,N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd,C_sp2_cn3--Pd_sd_cn4--N_sp2_cn3@Pd
BAND pd_re_arn/CF3 levels=1 peak_ill_defined=false guess_level=0 grad_total=1874 grad_per_level=1874 margins_kcal=3.6827 thresholds_kcal=0.5000
CHECKS pd_re_arn/CF3 guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-57.41943369 e_last=-57.47618449 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=208 e_first=-57.26048977 e_last=-57.40958441 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=6 e_first=-57.41969677 e_last=-57.41458606 min_fmax_frame=
TRAJ route/traj/2_direct.scan.relax.xyz.gz frames=500 e_first=-57.41063586 e_last=-57.41458606 min_fmax_frame=180
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-57.40958441 e_last=-57.35431654 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-57.41036107 e_last=-57.41036107 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-57.41946116 e_last=-57.41946116 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-57.47628893 e_last=-57.47628893 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=12 e_first=-57.42001353 e_last=-57.39471823 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=36 e_first=-57.39448017 e_last=-57.41036107 min_fmax_frame=35
PANEL totals rxn=pd_re_arn wall_s=11156.405 grad_calls=28407 hess_calls=154 passed=4/5
KEY C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd n=4 median=2.027067 iqr=0.006584 theory=GFN2-xTB
KEY C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd n=4 median=1.998421 iqr=0.005426 theory=GFN2-xTB
KEY N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd n=4 median=1.992604 iqr=0.00456 theory=GFN2-xTB
CORE pd2_pph3x2_arpyrrolyl_re_v1 atoms=9 imag_freq_cm1=-244.519361163274 approved=False
