**Decision.** AC1 (Cl⁻ + CH₃Cl on GFN2-xTB, TJ Q2 B) is `tests/acceptance/test_ac1_sn2_xtb.py::test_ac1_sn2_gfn2`, under the registered marker `acceptance_xtb`, outside `tests/unit`.
- With `ETA_TSOPT_REQUIRE_XTB=1`, a missing xtb fails the test; without it, the test skips.
- The release gate is one host-queue command (`hacf-host.py job run --job ts-v030-ac1-gfn2 … env ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=<shared 6.8.0 binary> uv run --frozen pytest -m acceptance_xtb …`), quoted verbatim in mission §5.10.
- A pass is the PASSED line, `1 passed` with no `skipped`, the `AC1 xtb=…` evidence line, and `exit: 0`.
- The slice-04 auditor records it as qa proof, and the lead runs it again before the release verdict.

**Why.** Red-team F1: nothing set the variable or ran the test, so a skip would have passed release unnoticed. TJ chose GFN2 for AC1 against the recommendation. The light unit suite stays xtb-free, so there is no conflict to flag back.

**Alternatives.** Put LEPS in AC1 (TJ declined); run AC1 in every slice oracle (heavy, and needs the host queue).

Source: mission release-0.3.0 §5.10, §2.3 F1, US-011.
