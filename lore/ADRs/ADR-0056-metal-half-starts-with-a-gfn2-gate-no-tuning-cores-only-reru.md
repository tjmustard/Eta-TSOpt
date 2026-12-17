**Context.** release-0.7.0 F4, F10, F11, F16. v0.6.0's Pd(PH3)2 + PhCl OA did not converge (Tier 1.5 seeded with the cited TS distances and its probe still failed; Tier 3 ran from separated fragments). The pre-complex + band-guess change is unproven; GFN2 cost is uncounted; Ni spin state is unchecked.

**Decision.**
- **A gate first.** Before any metal slice, one GFN2 host job runs the band guess and `route` on Pd(PH3)2 + PhCl with the run geometry. PASS iff route exits 0, converged, IRC-verified, `irc_reaction_match` true and one imaginary mode. FAIL: Pd OA ArCl stays a gap with its stop reason, the metal slices do not start, nothing is tuned, and the lead decides with TJ whether Ni proceeds.
- **No tuning.** No `--max-grad-calls`; the band uses `find_ts_b1`'s existing defaults; every constant is stated before the first run and never changed after a failure.
- **Cost and rerun scope.** The gate measures band and route cost and sizes the panels. The release reruns cores only (`check_cores rerun`); computed priors are re-derived from committed artifacts (`check_priors`), never rerun.
- **Spin.** Every run states charge and multiplicity in its template. Ni starts with a check (GFN2 mult 1 vs 3 single points on R, P and the first verified TS); a lower triplet anywhere makes Ni a gap (`spin_state`). The radical RE path is out of scope.

**Consequences.** Relates ADR-0049 and ADR-0026.
