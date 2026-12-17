**Context.** release-0.7.0 F7, F12, F13, F17, F18, F19: the contract of `library/tools.py` and its CLI.

**Decision.**
- `validate_library` raises only for: an unreadable file, invalid JSON, a foreign schema tag, a wrong top-level shape (not an object; `entries`/`templates` or `gaps` missing or not a list). Everything else is a finding, pydantic `ValidationError` caught explicitly. It reports counts against the handoff's targets and asserts none of them.
- `inspect_reaction_priors(max_level=1)` defaults to the router's seeding level; each row prints `level` and `seeding=<bool>` (level 1); AC2 counts level-1 hits only. Slopes print `insufficient`, not 0.0.
- `CORE_ATOM_MIN_SEP_ANG = 0.5` detects duplicated atoms, not steric clashes.
- CLI exits: 0 ok, 1 a finding or a content refusal, 2 bad arguments including a package path.
- v0.7.0 does not meet the handoff's metal counts or AC2 for Rh, Pt/Ir, Ru (Q1-B Rec); the counts are reported as measured. Dihedral keys carry no ring tag; every shipped dihedral is across a ring-closing forming bond by construction.

**Consequences.** New; relates ADR-0037.
