**Context.** TJ's go: every table value carries a citation that can be verified; an unverifiable value is a gap. The red team found the audit's check relied on trust (F5), figure values could not be text-matched, L2 could not be fetched, provenance strings were unescaped (F19), literature bounds were uncited (F4, TJ row) and L1 is CC BY-NC-ND (F7, TJ row).

**Decision (PROPOSED, resolve, release-0.5.0 §5.7).**
- Each provenance string is one JSON object. A `lit` record carries DOI, retrieval URL, locator, `read_from` (table_text or figure_image), the quote, unit, theory, licence, the capture file name and its sha256, and the retrieval date.
- Captures live outside the repo (`~/.hacf/ts-hacf/sources/v0.5.0/`). `tools/check_priors.py` re-hashes each capture, re-finds a table quote in its named row and column, prints CHECK-BY-EYE for figure values, and checks mined entries against the recorded miner output. It is a release-gate step.
- A value whose source cannot be fetched and read is a gap (L2 unless the build captures it). Nothing is typed from a draft or from memory.
- On Rec A of the open rows: literature bounds are None (F4); L1 ships with its licence recorded (F7).

**Consequences.** The citation bar is mechanical except for figure values, which the auditor views once and the page labels.
