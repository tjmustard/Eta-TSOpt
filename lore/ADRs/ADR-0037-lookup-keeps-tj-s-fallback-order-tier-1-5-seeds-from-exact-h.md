**Context.** TJ's fallback order (handoff §3.2) is exact -> ignore ring_tag -> element + coordination. With the cited table, level 2 gives a Pd + CH3Cl insertion the identity-SN2 C–Cl value (red team F3). Q4 (who flips `approved`) is open on Rec A.

**Decision (PROPOSED, resolve, release-0.5.0 §5.4, §5.5).**
- `MotifTable.lookup` implements TJ's three levels unchanged and reports the level. Level 3 keeps `action` and both cn; under the cn-derived hyb (ADR on keys) it never finds what level 2 missed, which a test pins.
- A level matching more than one entry is `ambiguous`: it records the candidates, picks none, and moves on.
- `seed_tier15` seeds from exact hits only by default (`max_fallback_level=1`); a caller opts in to levels 2 and 3, and each primitive's level is in the result.
- `approved` (Q4-A): every shipped entry is False; True needs an `approved` provenance record naming TJ, a commit and a row; no seat sets it; `require_approved=True` restricts lookup.

**Consequences.** TJ's order stays intact; the default seed never crosses a mechanism silently. Q4-B flips the defaults; Q4-C drops the field.
