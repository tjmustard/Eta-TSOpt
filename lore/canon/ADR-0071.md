**Context.** TJ's intent for how the TS methods are benchmarked and ordered (advisor row qitem-20261214022545-898035422b1ae9a2, 12-14). TJ, verbatim: "My understanding of the versions plan was each version would implement one method, then test each against each other to determine which is best for each chemistry/reaction type. Or what order the approaches should run in. Balancing the cheapest and likely least likely to find the TS and the more expensive but more likely to find the TS. The order could change due to chemistry/reaction. Likely the mapped TS will be best and fastest, but if the TS isn't known then the others would try." Asked whether to send it to TS as an intent record: "Yes send it."

The advisor's findings that motivate it (12-14, from the v2 Pd export and the router source): the Pd panel ran the fallback cascade, not a head-to-head, so it cannot rank methods; 2:direct failed with relaxation_failed in 26/26 runs in the v0.6.0 standard router; most Br/I scans also failed with relaxation_failed, probably from the frozen-primitive constrained relaxation used by the prober (relaxed mode) and the A2 scanner.

**Decision (PROPOSED, orch-lead handoff qitem-20261214022619-5a6f02e5).**
- **One method per version, each benchmarked alone.** Same start, same budget, same success test.
- **guess and scan count as methods** (added in v0.7.0 by OPR.0.7.0.23, c1c3891). Both are named in v0.9.6 (Expanded Library Impact), each run alone. TJ, 12-14 ~02:35Z: "Fold into v0.9.6 (Rec)". No new v0.9.x versions are added, and the numbering is unchanged.
- **The mapped TS (Tier 1 template) runs first when a template exists.**
- **The router's stage order becomes per reaction class**, chosen by measured success rate against cost (gradients, Hessians and wall time). The cheap, less likely methods run before the expensive, more likely ones. This uses the v0.9.8 decision-boundary result.
- **v1.0.0 ships that adaptive order.** The order is hard-coded today; the roadmap now says the router will use the v0.9.8 result.

**Why:** TJ, verbatim above (12-14 ~02:40Z). The benchmark has to rank methods head-to-head per chemistry before any router order can be justified by measurement.

**Consequences.** v0.9.6 names guess and scan runs; v1.0.0 carries the adaptive router order (docs/ROADMAP.md). No code changes follow from this record. The v0.7.0 corrections (relaxation_failed, the two irc_not_verified near-misses, re_arar, re_arn) are not in scope here and come as TJ's separate decisions.
