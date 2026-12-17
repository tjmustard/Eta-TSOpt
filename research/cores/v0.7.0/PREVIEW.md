# PREVIEW v0.7.0: each method alone on the Pd panel (method_preview.py --report).
BUDGET max_grad_equiv=8000 (search only; a Hessian counts 6N; the success check is outside it, costed in check_geq)
CAP prober max_relax_steps=500
CAP P-RFO max_steps=100
CAP P-RFO max_hessian_refreshes (guess, scan)=33
CAP Lanczos max_steps=200
CAP scanner max_points=60
CAP scanner max_total_disp=0.85
Job 1 (`ts-v070-preview-2direct`) ran `2:direct` alone; job 2 (`ts-v070-preview-rest`) ran `guess`, `scan`, `3 (from x0)` and `1.5` together, as four processes at once. Wall times are not comparable across those two jobs, and within job 2 only between runs of the same method; gradients and Hessians are the primary cost.
passed=k/n counts the cases that ran; a case with no band is n/a on its PRUN line.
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
PRUN 1.5 pd_oa_arcl/H verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.508
PRUN 1.5 pd_oa_arcl/Me verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.502
PRUN 1.5 pd_oa_arcl/OMe verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.501
PRUN 1.5 pd_oa_arcl/F verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.505
PRUN 1.5 pd_oa_arcl/CF3 verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.504
PRUN 1.5 pd_oa_arbr/H verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.52
PRUN 1.5 pd_oa_arbr/Me verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.5
PRUN 1.5 pd_oa_arbr/OMe verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.503
PRUN 1.5 pd_oa_arbr/F verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.497
PRUN 1.5 pd_oa_arbr/CF3 verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.502
PRUN 1.5 pd_oa_ari/H verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.505
PRUN 1.5 pd_oa_ari/Me verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.515
PRUN 1.5 pd_oa_ari/OMe verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.526
PRUN 1.5 pd_oa_ari/F verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.517
PRUN 1.5 pd_oa_ari/CF3 verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.511
PRUN 1.5 pd_re_arar/H verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.51
PRUN 1.5 pd_re_arar/Me verdict=n/a test_failed=None limit=n/a geq=None check_geq=None wall_s=None
PRUN 1.5 pd_re_arar/OMe verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.509
PRUN 1.5 pd_re_arar/F verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.512
PRUN 1.5 pd_re_arar/CF3 verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.514
PRUN 1.5 pd_re_arn/H verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.512
PRUN 1.5 pd_re_arn/Me verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.513
PRUN 1.5 pd_re_arn/OMe verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.513
PRUN 1.5 pd_re_arn/F verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.513
PRUN 1.5 pd_re_arn/CF3 verdict=FAIL test_failed=None limit=seed:no_prior geq=0 check_geq=0 wall_s=0.512
PRUN 2:direct pd_oa_arcl/H verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=1649 check_geq=0 wall_s=323.237
PRUN 2:direct pd_oa_arcl/Me verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1157 check_geq=0 wall_s=412.263
PRUN 2:direct pd_oa_arcl/OMe verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1277 check_geq=0 wall_s=471.573
PRUN 2:direct pd_oa_arcl/F verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=2511 check_geq=0 wall_s=676.867
PRUN 2:direct pd_oa_arcl/CF3 verdict=FAIL test_failed=None limit=probe:probe_not_converged geq=4464 check_geq=0 wall_s=1550.278
PRUN 2:direct pd_oa_arbr/H verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1364 check_geq=0 wall_s=373.718
PRUN 2:direct pd_oa_arbr/Me verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1378 check_geq=0 wall_s=475.122
PRUN 2:direct pd_oa_arbr/OMe verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1924 check_geq=0 wall_s=750.74
PRUN 2:direct pd_oa_arbr/F verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=2235 check_geq=0 wall_s=695.621
PRUN 2:direct pd_oa_arbr/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=2464 check_geq=0 wall_s=724.514
PRUN 2:direct pd_oa_ari/H verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=2183 check_geq=0 wall_s=732.039
PRUN 2:direct pd_oa_ari/Me verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1746 check_geq=0 wall_s=659.201
PRUN 2:direct pd_oa_ari/OMe verdict=FAIL test_failed=None limit=probe:probe_not_converged geq=1082 check_geq=0 wall_s=396.563
PRUN 2:direct pd_oa_ari/F verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=2326 check_geq=0 wall_s=777.684
PRUN 2:direct pd_oa_ari/CF3 verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=1729 check_geq=0 wall_s=607.201
PRUN 2:direct pd_re_arar/H verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=1986 check_geq=0 wall_s=747.617
PRUN 2:direct pd_re_arar/Me verdict=n/a test_failed=None limit=n/a geq=None check_geq=None wall_s=None
PRUN 2:direct pd_re_arar/OMe verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=2806 check_geq=0 wall_s=2146.643
PRUN 2:direct pd_re_arar/F verdict=FAIL test_failed=reaction_mismatch limit=converged geq=1910 check_geq=329 wall_s=917.511
PRUN 2:direct pd_re_arar/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=2731 check_geq=0 wall_s=1448.96
PRUN 2:direct pd_re_arn/H verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=2179 check_geq=0 wall_s=825.318
PRUN 2:direct pd_re_arn/Me verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=2189 check_geq=0 wall_s=962.862
PRUN 2:direct pd_re_arn/OMe verdict=PASS test_failed=None limit=converged geq=1497 check_geq=388 wall_s=861.416
PRUN 2:direct pd_re_arn/F verdict=PASS test_failed=None limit=converged geq=1738 check_geq=334 wall_s=664.973
PRUN 2:direct pd_re_arn/CF3 verdict=FAIL test_failed=None limit=probe:scan_not_converged geq=2124 check_geq=0 wall_s=1395.898
PRUN guess pd_oa_arcl/H verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=4258 check_geq=0 wall_s=146.197
PRUN guess pd_oa_arcl/Me verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=4930 check_geq=0 wall_s=149.495
PRUN guess pd_oa_arcl/OMe verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=5200 check_geq=0 wall_s=187.092
PRUN guess pd_oa_arcl/F verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=4357 check_geq=0 wall_s=142.237
PRUN guess pd_oa_arcl/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=4987 check_geq=0 wall_s=179.934
PRUN guess pd_oa_arbr/H verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=4258 check_geq=0 wall_s=141.22
PRUN guess pd_oa_arbr/Me verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=4996 check_geq=0 wall_s=174.47
PRUN guess pd_oa_arbr/OMe verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=5181 check_geq=0 wall_s=174.012
PRUN guess pd_oa_arbr/F verdict=FAIL test_failed=reaction_mismatch limit=converged geq=2313 check_geq=273 wall_s=126.379
PRUN guess pd_oa_arbr/CF3 verdict=PASS test_failed=None limit=converged geq=4828 check_geq=302 wall_s=242.816
PRUN guess pd_oa_ari/H verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=4384 check_geq=0 wall_s=145.417
PRUN guess pd_oa_ari/Me verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=4996 check_geq=0 wall_s=283.375
PRUN guess pd_oa_ari/OMe verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=5200 check_geq=0 wall_s=193.114
PRUN guess pd_oa_ari/F verdict=FAIL test_failed=mode_count limit=converged geq=1936 check_geq=126 wall_s=66.205
PRUN guess pd_oa_ari/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=4990 check_geq=0 wall_s=182.864
PRUN guess pd_re_arar/H verdict=FAIL test_failed=reaction_mismatch limit=converged geq=1511 check_geq=327 wall_s=162.409
PRUN guess pd_re_arar/Me verdict=n/a test_failed=None limit=n/a geq=None check_geq=None wall_s=None
PRUN guess pd_re_arar/OMe verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=7221 check_geq=0 wall_s=312.377
PRUN guess pd_re_arar/F verdict=FAIL test_failed=reaction_mismatch limit=converged geq=1508 check_geq=329 wall_s=157.953
PRUN guess pd_re_arar/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=7036 check_geq=0 wall_s=324.277
PRUN guess pd_re_arn/H verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=6016 check_geq=0 wall_s=233.464
PRUN guess pd_re_arn/Me verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=6618 check_geq=0 wall_s=272.046
PRUN guess pd_re_arn/OMe verdict=PASS test_failed=None limit=converged geq=2416 check_geq=375 wall_s=235.298
PRUN guess pd_re_arn/F verdict=PASS test_failed=None limit=converged geq=1592 check_geq=318 wall_s=147.279
PRUN guess pd_re_arn/CF3 verdict=FAIL test_failed=not_converged limit=prfo:max_steps geq=6628 check_geq=0 wall_s=287.435
PRUN scan pd_oa_arcl/H verdict=PASS test_failed=None limit=converged geq=3424 check_geq=262 wall_s=496.671
PRUN scan pd_oa_arcl/Me verdict=FAIL test_failed=not_converged limit=prfo:max_hessian_refreshes geq=6239 check_geq=0 wall_s=701.526
PRUN scan pd_oa_arcl/OMe verdict=FAIL test_failed=reaction_mismatch limit=converged geq=2733 check_geq=279 wall_s=700.526
PRUN scan pd_oa_arcl/F verdict=PASS test_failed=None limit=converged geq=3345 check_geq=274 wall_s=526.503
PRUN scan pd_oa_arcl/CF3 verdict=PASS test_failed=None limit=converged geq=3572 check_geq=310 wall_s=690.693
PRUN scan pd_oa_arbr/H verdict=PASS test_failed=None limit=converged geq=1708 check_geq=275 wall_s=553.603
PRUN scan pd_oa_arbr/Me verdict=PASS test_failed=None limit=converged geq=2135 check_geq=309 wall_s=654.439
PRUN scan pd_oa_arbr/OMe verdict=PASS test_failed=None limit=converged geq=1641 check_geq=353 wall_s=678.67
PRUN scan pd_oa_arbr/F verdict=PASS test_failed=None limit=converged geq=1390 check_geq=279 wall_s=463.586
PRUN scan pd_oa_arbr/CF3 verdict=PASS test_failed=None limit=converged geq=4561 check_geq=334 wall_s=802.247
PRUN scan pd_oa_ari/H verdict=PASS test_failed=None limit=converged geq=1095 check_geq=299 wall_s=422.663
PRUN scan pd_oa_ari/Me verdict=FAIL test_failed=not_distinct limit=converged geq=1471 check_geq=264 wall_s=561.846
PRUN scan pd_oa_ari/OMe verdict=PASS test_failed=None limit=converged geq=1100 check_geq=315 wall_s=485.772
PRUN scan pd_oa_ari/F verdict=FAIL test_failed=not_distinct limit=converged geq=1340 check_geq=232 wall_s=415.087
PRUN scan pd_oa_ari/CF3 verdict=PASS test_failed=None limit=converged geq=2552 check_geq=329 wall_s=631.901
PRUN scan pd_re_arar/H verdict=FAIL test_failed=not_distinct limit=converged geq=3640 check_geq=307 wall_s=984.837
PRUN scan pd_re_arar/Me verdict=n/a test_failed=None limit=n/a geq=None check_geq=None wall_s=None
PRUN scan pd_re_arar/OMe verdict=FAIL test_failed=not_distinct limit=converged geq=5492 check_geq=384 wall_s=1504.32
PRUN scan pd_re_arar/F verdict=FAIL test_failed=reaction_mismatch limit=converged geq=3578 check_geq=333 wall_s=968.808
PRUN scan pd_re_arar/CF3 verdict=FAIL test_failed=reaction_mismatch limit=converged geq=4510 check_geq=384 wall_s=1436.585
PRUN scan pd_re_arn/H verdict=PASS test_failed=None limit=converged geq=3734 check_geq=330 wall_s=1030.814
PRUN scan pd_re_arn/Me verdict=FAIL test_failed=reaction_mismatch limit=converged geq=4043 check_geq=367 wall_s=1727.014
PRUN scan pd_re_arn/OMe verdict=PASS test_failed=None limit=converged geq=7063 check_geq=406 wall_s=1499.084
PRUN scan pd_re_arn/F verdict=FAIL test_failed=None limit=scan:relaxation_failed/min_trust_radius geq=1363 check_geq=0 wall_s=777.262
PRUN scan pd_re_arn/CF3 verdict=PASS test_failed=None limit=converged geq=3753 check_geq=362 wall_s=1337.251
PRUN 3 (from x0) pd_oa_arcl/H verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=2061 check_geq=0 wall_s=178.21
PRUN 3 (from x0) pd_oa_arcl/Me verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1965 check_geq=0 wall_s=202.538
PRUN 3 (from x0) pd_oa_arcl/OMe verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=2155 check_geq=0 wall_s=219.784
PRUN 3 (from x0) pd_oa_arcl/F verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1587 check_geq=0 wall_s=157.461
PRUN 3 (from x0) pd_oa_arcl/CF3 verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=2107 check_geq=0 wall_s=214.667
PRUN 3 (from x0) pd_oa_arbr/H verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1037 check_geq=0 wall_s=133.799
PRUN 3 (from x0) pd_oa_arbr/Me verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1791 check_geq=0 wall_s=194.255
PRUN 3 (from x0) pd_oa_arbr/OMe verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1071 check_geq=0 wall_s=171.168
PRUN 3 (from x0) pd_oa_arbr/F verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1083 check_geq=0 wall_s=153.597
PRUN 3 (from x0) pd_oa_arbr/CF3 verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1397 check_geq=0 wall_s=184.496
PRUN 3 (from x0) pd_oa_ari/H verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=893 check_geq=0 wall_s=128.871
PRUN 3 (from x0) pd_oa_ari/Me verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1455 check_geq=0 wall_s=184.088
PRUN 3 (from x0) pd_oa_ari/OMe verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1357 check_geq=0 wall_s=189.369
PRUN 3 (from x0) pd_oa_ari/F verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1191 check_geq=0 wall_s=139.909
PRUN 3 (from x0) pd_oa_ari/CF3 verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1363 check_geq=0 wall_s=181.858
PRUN 3 (from x0) pd_re_arar/H verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=759 check_geq=0 wall_s=260.766
PRUN 3 (from x0) pd_re_arar/Me verdict=n/a test_failed=None limit=n/a geq=None check_geq=None wall_s=None
PRUN 3 (from x0) pd_re_arar/OMe verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=2255 check_geq=0 wall_s=463.679
PRUN 3 (from x0) pd_re_arar/F verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=751 check_geq=0 wall_s=254.723
PRUN 3 (from x0) pd_re_arar/CF3 verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1217 check_geq=0 wall_s=331.699
PRUN 3 (from x0) pd_re_arn/H verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1393 check_geq=0 wall_s=314.929
PRUN 3 (from x0) pd_re_arn/Me verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=847 check_geq=0 wall_s=276.549
PRUN 3 (from x0) pd_re_arn/OMe verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=737 check_geq=0 wall_s=279.817
PRUN 3 (from x0) pd_re_arn/F verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=803 check_geq=0 wall_s=230.777
PRUN 3 (from x0) pd_re_arn/CF3 verdict=FAIL test_failed=not_converged limit=lanczos:max_steps geq=1691 check_geq=0 wall_s=331.211

| method | pd_oa_arcl | pd_oa_arbr | pd_oa_ari | pd_re_arar | pd_re_arn |
|---|---|---|---|---|---|
| 1.5 | n/a (no prior) | n/a (no prior) | n/a (no prior) | n/a (no prior) | n/a (no prior) |
| 2:direct | 0/5 | 0/5 | 0/5 | 0/4 | 2/5 |
| guess | 0/5 | 1/5 | 0/5 | 0/4 | 2/5 |
| scan | 3/5 | 5/5 | 3/5 | 0/4 | 3/5 |
| 3 (from x0) | 0/5 | 0/5 | 0/5 | 0/4 | 0/5 |
