# HELDOUT_DIAG (OPR.0.7.0.49, R43)

The rule, the declared graph facts and the candidates are in `ACCEPTANCE-DECLARED.md`, committed before the job.

Slice 46's FAIL record (band.json): failure `relax_graph_changed`, relax_graph_changed r={"broken": [], "broken_names": [], "formed": [[2, 11]], "formed_names": ["N-Pd"]} p=None, relax_converged {'p': True, 'r': True}, relax_grad_calls {'p': 97, 'r': 89}.

DIAG control theta=+0 start_PdN=2.584 conv=yes grads=89 relaxed_PdN=2.377 relaxed_PdC1=2.217 relaxed_PdCl=2.545 guard=formed=N-Pd;broken=none
DIAG t15 theta=-15 start_PdN=2.780 conv=yes grads=91 relaxed_PdN=2.368 relaxed_PdC1=2.216 relaxed_PdCl=2.560 guard=formed=N-Pd;broken=none
DIAG t25 theta=-25 start_PdN=2.897 conv=yes grads=86 relaxed_PdN=2.376 relaxed_PdC1=2.207 relaxed_PdCl=2.558 guard=formed=N-Pd;broken=none
DROP t35 theta=-35 start_PdN=3.001 reason=scoped_graph_differs

Control: grads 89 (declared 89), max abs diff to the reference 0.0 A (declared <= 1e-6).

VERDICT REAL MINIMUM adopted=none

Job `ts-v070-slice49-diag`: wall 91.4 s, 3 relaxes, gradient calls 266, stopped=None.
Job script sha256 at the run `4c1e415a2bdf6d0009d6409561f98bee9b938d07660caa27c794a7a8ff56358e`.
