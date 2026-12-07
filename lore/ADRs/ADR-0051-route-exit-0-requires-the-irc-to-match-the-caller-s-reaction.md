**Context.** Replan R5 of mission release-0.6.0 (the lead's row qitem-20261207161916-441904cb5c4684af, on slice 04's audit, row qitem-20261207161849-09f25bc5). ADR-0045 records the F17 CLI rule "exit 0 when converged and (verified or `--no-irc`)". Under that rule, a converged, IRC-verified route whose IRC ends do not match the caller's R/P bond change (`irc_reaction_match` False) exits 0. ADR-0047, with ADR-0050's rule, says a successful route is converged, IRC-verified **and** matched to the caller's reaction. The exit code and the ADR disagreed.

**Decision.** This amends ADR-0045's CLI bullet (F17); the rest of ADR-0045 stands. `route` exits 0 when it is converged, (IRC-verified or `--no-irc`), and `irc_reaction_match` is not False. It exits 1 otherwise, and 2 on bad arguments.
- **`"unchecked"`** (no R+P given, or the IRC did not run or verify) keeps the earlier rule.
- **The ROUTE line** ends with ` match=True` or ` match=False` when the match was checked, and carries no `match=` field when it is `"unchecked"`. That keeps the audited slice 04 line format for every unchecked run.
- **Two further rules** for a broken invocation, both exit 2 before any calculator call: a missing xtb binary (`CalculatorUnavailableError` from the calculator's constructor), and `learned merge` on a missing CANDIDATES file.

**Reversible.** The exit rule is one clause, `and match is not False`, on one line of `cli.py`. If TJ prefers F17 as first written, deleting that clause restores it, and the `match=` field can stay. Either way eta's adapter reads `diagnostics.irc.irc_reaction_match` from the result, not the exit code alone.

**Source:** mission release-0.6.0 §2.3 F17, §2.4 R5, §5.9; slice 06 items 7–10.
