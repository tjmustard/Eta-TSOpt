**Decision (R15, release-0.7.0, PROPOSED by resolve).** A cited prior from a restricted source (NC, ND, SA or no stated licence) is replaced by a `computed_ts` value: one bond length measured on one GFN2-xTB transition state that TS found and verified itself.
- **Its shape:** `sample_count` 1, IQR 0, no bounds, counted at floor 1.
- **Its record:** run directory, input, TS and result sha256s, and the snapshot the run read.
- **Its check:** `check_priors` re-checks it.
- **Its steering:** the restricted numbers steer the run only as Tier 1.5 start constraints, read from the committed snapshot. The entry's `source` records flag them.
- **A failed redo** leaves a gap; the cited value never stays.

**Why:** TJ D3 "C: A + redo Kubelka" and the advisor's ruling that the PNAS value is treated the same way (row qitem-20261209164642-2cccc6d3).
- A single TS is n = 1. That is below slice 11's `computed` floor of 3, a panel rule (F14/F26), which stays untouched.
- A separate scheme lets the replacement count one for one, like the `lit` value it replaces.
- First uses: the two Kubelka SN2 C–Cl keys (one SN2 host job) and the DA C–C key (from TS's own v0.6.0 core run).
