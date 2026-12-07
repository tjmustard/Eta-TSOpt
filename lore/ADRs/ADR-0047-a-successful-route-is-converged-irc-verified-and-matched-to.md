**Decision: what a successful route means.** A stage succeeds when its search converged **and** `IRCVerifier` verified it **and**, when R+P were given, the IRC ends match the caller's reaction. Without R+P the match is reported as `unchecked`.

**The match rule** (stated): over the diff's forming set F and breaking set B, using the covalent graphs of the two IRC ends, the ends may be either way round:
- one end has all of F present and none of B present (the P-end);
- the other has all of B present and not all of F present (the R-end).

Spectator bonding, such as pre-complexes, is ignored.

A wrong-template, rotamer or neighbouring saddle therefore escalates (`irc_reaction_mismatch`) instead of counting as success, and nothing is staged for the learned loop without the match.

**Source:** mission release-0.6.0 §5.6; F5.
