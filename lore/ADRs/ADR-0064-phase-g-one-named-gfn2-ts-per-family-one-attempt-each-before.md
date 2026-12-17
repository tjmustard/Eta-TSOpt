# Phase G: one named GFN2 TS per family, one attempt each, before any panel; a failure is TJ's stall question (supersedes ADR-0056)

TJ, Q1 (row qitem-20261207225731-3a0a5ae6): "A: all 5, hard counts", kept after the correction; "prove GFN2 converges one metal TS per family before you build the full panels"; a shortfall is never lowered, relabelled or dropped: it stops and goes to TJ.

- **Five reactions, named before the run:** Pd `pd_oa_arcl`, Ni `ni_oa_arcl`, Pt/Ir `pt_oa_sih`, Rh `rh_52_re`, Ru `ru_22_form`, each the substituent-H member, charge 0, multiplicity 1, with its stated model. Each is also its family's AC2 held-out type, so the gate proves the type AC2 tests.
- **PASS iff** route exit 0, `converged`, `irc_verified`, `irc_reaction_match` true, `n_below_cutoff == 1`, and the relaxed run diff carries the metal token. **Ni** also needs GFN2 singlet below triplet at its relaxed R, relaxed P and TS (single points only; no triplet route).
- **One attempt each:** no retry, no second type for a failed family (no type shopping), no changed setting, no gradient cap. All five run, so TJ sees all five verdicts.
- **Any FAIL stops the release** before any panel: the lead sends TJ the five `GATE` lines with the options. Slices before the gate stay committed. A passing gate run is reused as its panel's H member.
- **Stall checkpoints after the gate:** after each family panel (the remaining-ceiling rule of the mission) and at the release ACs.
- Cores-only release rerun, the snapshot (ADR for F1), and no tuning are kept.

Source: release-0.7.0 replan R1, F4, F16, F22, F23.


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
