# Core reruns read a committed priors snapshot named by sha (supersedes ADR-0053)

**Context.** v0.7.0 writes `motif_priors.json` many times (metal-context re-key, computed panel priors, `comparisons`, and later TJ's approvals). ADR-0043/0049 pinned a computed core's rerun to the whole-table sha, so any write staled every core. Batch 1's ADR-0053 pinned a footprint of the keys the route reads; the red team (pass 2, §0, F31) showed it is taken at derive time on the table as it then is, and that under TJ's Q2-C (lit + computed on one key) and his stall rule (hard counts, no tuning) any later entry on a read key forces a new GFN2 run.

**Decision.** Every table a GFN2 run reads is committed byte for byte as `research/priors/snapshots/<sha256>.json` (outside the wheel). `route` gains `--priors PATH`. A computed core record's `priors_sha256` names its snapshot. `check_cores`:
- `check` fails a computed record whose snapshot is missing (`FAIL:no_snapshot`) or whose bytes do not hash to the record's sha (`FAIL:snapshot_sha`);
- `rerun` runs the record's command with `--priors <snapshot>` (inserted when the recorded command has none, as the DA record's v0.6.0 command), after the same two checks; `priors=same` now means the snapshot's bytes equal the recorded sha.
- The first snapshot is today's table (sha `688ac00e…a2ad`, the DA record's). Every v0.7.0 metal run (gate, panels, held-outs) reads that pre-v0.7.0 snapshot, so no run reads priors derived from itself.

**Meaning (stated).** A rerun proves the record is reproducible on the table its run read. It does not show that the current shipped table re-finds the core; that matches ADR-0043's "same priors sha".

**Why.** It holds under every answer TJ gave: approvals, `lit`/`computed`/`comparisons` rows and re-keys never stale a core, and a core never needs a new GFN2 run because the table changed. Source: mission release-0.7.0 replan R1, F1/F31; red team pass 2 §0.


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
