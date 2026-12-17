# Sign-off tools under TJ's Q4-B: default reviewer "tjmustard" mapped to "by": "TJ", with every guard kept (supersedes ADR-0057; amends ADR-0037)

TJ, Q4 (row qitem-20261207225731-3a0a5ae6): "B: default 'tjmustard'"; the hard rule holds (no seat, test or script may call approve; approval stays TJ's alone); "Keep the guard tests that check no code path or test calls it"; record `row` and `commit`.

- `approve_motif(table, key, *, reviewer="tjmustard", row, commit, in_checkout=False)` and `approve_template(...)`: `reviewer="tjmustard"` writes the schema's existing record `{"scheme":"approved","by":"TJ","commit","row"}`; any other reviewer is refused (`bad_reviewer`). `row` and `commit` have no default. `commit` is the HEAD the approval is made on top of.
- **Path refusal kept (F24c):** a path that is `samefile` with the installed package's table is refused unless `in_checkout` names `<git toplevel>/src/eta_tsopt/library/data/<file>`.
- **Audited tests kept (F24d):** `test_shipped_priors.py:81-82` and `test_shipped_cores.py:83` ("no shipped entry is approved") are **not edited** in v0.7.0. TJ's Q2: every value stays `approved=false`. TJ's own approval commit changes them.
- **Guards (detection, not prevention; stated):** an AST scan of every tracked `.py` (not only `src/`, `tools/`, `tests/`) for any reference to the two names outside their definition, export, the CLI handler and the tools' own `tmp_path` tests; a text scan of tracked files for the CLI strings `approve-motif`/`approve-template` and for an `approved` record literal outside the schema modules; at release, every `APPROVED` line must be a done `advisor-lead@kernel` relay tagged `tj-answer` whose text names the key or template id, and `commit` an ancestor of HEAD.
- The tools' own unit tests call them on `tmp_path` copies only; that is the one exemption, as the draft and the red team read TJ's words.

Source: release-0.7.0 replan R1, F6, F24.


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
