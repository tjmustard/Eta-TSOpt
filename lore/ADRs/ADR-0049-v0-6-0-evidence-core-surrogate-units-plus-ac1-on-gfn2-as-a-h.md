**Context.** TJ's v0.6.0 F10 answer, verbatim: "A: hard gate (Rec)" (relay row qitem-20261207115504-398b8127).

**Decision: v0.6.0 evidence and the release gate.**
- **Unit ACs** run on a new analytic core surrogate (spectators on both fragments, an FD Hessian, a synthetic template cut from its saddle).
- **AC1 on GFN2 is a hard release gate,** as v0.3.0 (ADR-0026): the shipped DA core on isoprene + ethylene must give Tier 1, no escalation, converged, IRC-verified, reaction-matched, with a Kabsch core RMSD < 0.01 Å. A miss is reported to TJ with the gate norm and counts, and nothing is tuned.
- **The gate also runs:**
  - `check_cores check` (light) and `check_cores rerun` (host);
  - the v0.5.0 `check_priors`;
  - the licence gate, base and dev;
  - the whole-tree home-path scan.

**Source:** mission release-0.6.0 §5.8, §5.12.
