# PANEL pd_oa_ari: written by panel_report.py. grad_calls = relax_grad + band_grad + route_grad summed over the runs present (None adds 0); hess_calls = route_hess.
RUN pd_oa_ari/H verdict=PASS reason=ok band_converged=True band_grad=1552 relax_grad=126 band_wall_s=73.981 route_exit=0 route_grad=3425 route_hess=36 route_wall_s=1199.075 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_ari/H levels=2 peak_ill_defined=false guess_level=1 grad_total=1552 grad_per_level=1010,542 margins_kcal=0.0634,0.5861 thresholds_kcal=0.5000,0.0282
CHECKS pd_oa_ari/H guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-31.90543534 e_last=-31.92222770 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=112 e_first=-31.85688526 e_last=-31.89911847 min_fmax_frame=
TRAJ band/band/L1/band_final.xyz.gz frames=11 e_first=-31.90641948 e_last=-31.89921944 min_fmax_frame=
TRAJ band/band/L1/peak_per_iter.xyz.gz frames=60 e_first=-31.89588689 e_last=-31.89898658 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=15 e_first=-31.92261096 e_last=-31.90384899 min_fmax_frame=
TRAJ route/traj/2_direct.scan.relax.xyz.gz frames=500 e_first=-31.90281032 e_last=-31.90384899 min_fmax_frame=499
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-31.89898658 e_last=-31.23715795 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-31.90241799 e_last=-31.90241799 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-31.92250683 e_last=-31.92250683 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-31.90566272 e_last=-31.90566272 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-31.90584108 e_last=-31.90219797 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=3 e_first=-31.90213032 e_last=-31.90241799 min_fmax_frame=2
RUN pd_oa_ari/Me verdict=FAIL reason=route_exit_1 band_converged=True band_grad=1325 relax_grad=140 band_wall_s=86.795 route_exit=1 route_grad=4460 route_hess=38 route_wall_s=1565.3 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_ari/Me levels=1 peak_ill_defined=false guess_level=0 grad_total=1325 grad_per_level=1325 margins_kcal=1.1539 thresholds_kcal=0.5000
CHECKS pd_oa_ari/Me guess:not_converged,scan:not_distinct,3:not_converged  tier3_start=guess:0
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-35.07619572 e_last=-35.09300843 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=147 e_first=-35.02058340 e_last=-35.07007079 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=21 e_first=-35.09169261 e_last=-35.06821557 min_fmax_frame=
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-35.07007079 e_last=-35.07221469 min_fmax_frame=7
TRAJ route/traj/guess.prfo.xyz.gz frames=104 e_first=-35.07007079 e_last=-33.35046981 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-35.07333484 e_last=-35.07333484 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-35.09342883 e_last=-35.09342883 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-35.07334361 e_last=-35.07334361 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-35.07687465 e_last=-35.07332367 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=8 e_first=-35.07327324 e_last=-35.07333484 min_fmax_frame=7
RUN pd_oa_ari/OMe verdict=PASS reason=ok band_converged=True band_grad=1622 relax_grad=154 band_wall_s=106.981 route_exit=0 route_grad=2297 route_hess=36 route_wall_s=1072.516 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_ari/OMe levels=1 peak_ill_defined=false guess_level=0 grad_total=1622 grad_per_level=1622 margins_kcal=1.9366 thresholds_kcal=0.5000
CHECKS pd_oa_ari/OMe guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-39.13852059 e_last=-39.15486345 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=180 e_first=-39.08845782 e_last=-39.13381647 min_fmax_frame=
TRAJ route/traj/2_direct.relax.xyz.gz frames=500 e_first=-39.13659396 e_last=-39.15422848 min_fmax_frame=5
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-39.13381647 e_last=-39.03692819 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-39.13497280 e_last=-39.13497280 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-39.13858142 e_last=-39.13858142 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-39.15575741 e_last=-39.15575741 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-39.13893373 e_last=-39.13476618 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=5 e_first=-39.13470422 e_last=-39.13497280 min_fmax_frame=4
RUN pd_oa_ari/F verdict=FAIL reason=route_exit_1 band_converged=True band_grad=1739 relax_grad=129 band_wall_s=99.815 route_exit=1 route_grad=4757 route_hess=19 route_wall_s=1414.898 tiers=1.5,2:direct,guess,scan,3 run_diff=C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_ari/F levels=1 peak_ill_defined=false guess_level=0 grad_total=1739 grad_per_level=1739 margins_kcal=1.3917 thresholds_kcal=0.5000
CHECKS pd_oa_ari/F guess:mode_count,scan:not_distinct,3:not_converged  tier3_start=x0
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-36.13397594 e_last=-36.15152902 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=193 e_first=-36.07461337 e_last=-36.12730720 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=17 e_first=-36.15127263 e_last=-36.12526998 min_fmax_frame=
TRAJ route/traj/2_direct.scan.relax.xyz.gz frames=461 e_first=-36.12410632 e_last=-36.12526998 min_fmax_frame=324
TRAJ route/traj/3.lanczos.xyz.gz frames=201 e_first=-36.12730720 e_last=-36.12801722 min_fmax_frame=0
TRAJ route/traj/guess.check_ts.xyz.gz frames=1 e_first=-36.13190175 e_last=-36.13190175 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=50 e_first=-36.12730720 e_last=-36.13190175 min_fmax_frame=49
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-36.13058396 e_last=-36.13058396 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-36.15175547 e_last=-36.15175547 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-36.13059953 e_last=-36.13059953 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-36.13442184 e_last=-36.13061536 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=6 e_first=-36.13051005 e_last=-36.13058396 min_fmax_frame=5
RUN pd_oa_ari/CF3 verdict=PASS reason=ok band_converged=True band_grad=1145 relax_grad=148 band_wall_s=89.564 route_exit=0 route_grad=3120 route_hess=45 route_wall_s=1589.089 tiers=1.5,2:direct,guess,scan run_diff=C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd,C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd
BAND pd_oa_ari/CF3 levels=1 peak_ill_defined=false guess_level=0 grad_total=1145 grad_per_level=1145 margins_kcal=1.1829 thresholds_kcal=0.5000
CHECKS pd_oa_ari/CF3 guess:not_converged,scan:pass  tier3_start=none
TRAJ band/band/L0/band_final.xyz.gz frames=11 e_first=-47.75650353 e_last=-47.77417226 min_fmax_frame=
TRAJ band/band/L0/peak_per_iter.xyz.gz frames=127 e_first=-47.70223719 e_last=-47.75043106 min_fmax_frame=
TRAJ route/traj/2_direct.scan.points.xyz.gz frames=21 e_first=-47.77250479 e_last=-47.74780593 min_fmax_frame=
TRAJ route/traj/guess.prfo.xyz.gz frames=101 e_first=-47.75043106 e_last=-47.72921489 min_fmax_frame=0
TRAJ route/traj/scan.check_ts.xyz.gz frames=1 e_first=-47.75323327 e_last=-47.75323327 min_fmax_frame=
TRAJ route/traj/scan.irc_backward.xyz.gz frames=1 e_first=-47.77452742 e_last=-47.77452742 min_fmax_frame=
TRAJ route/traj/scan.irc_forward.xyz.gz frames=1 e_first=-47.75687292 e_last=-47.75687292 min_fmax_frame=
TRAJ route/traj/scan.points.xyz.gz frames=11 e_first=-47.75705644 e_last=-47.75328174 min_fmax_frame=
TRAJ route/traj/scan.prfo.xyz.gz frames=30 e_first=-47.75321046 e_last=-47.75323327 min_fmax_frame=29
PANEL totals rxn=pd_oa_ari wall_s=7298.014 grad_calls=26139 hess_calls=174 passed=3/5
KEY C_sp2_cn3--breaking:ring3--I_term_cn1@Pd n=3 median=2.466984 iqr=0.007626 theory=GFN2-xTB
KEY C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.011528 iqr=0.004815 theory=GFN2-xTB
KEY I_term_cn1--forming:ring3--Pd_sd_cn2@Pd n=3 median=2.640371 iqr=0.003232 theory=GFN2-xTB
CORE pd0_pph3x2_ari_oa_v1 atoms=8 imag_freq_cm1=-111.5463414322492 approved=False
