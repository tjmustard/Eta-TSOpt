**Context.** release-0.7.0 F6 (and TJ's Q4, open; Rec A). `overlay._inside_package` refuses any path inside the package, and under the editable install the checkout's shipped file is inside it, so TJ's "sign off on a checkout and commit" flow is refused; two audited tests assert every shipped entry has no sign-off; any code can write a valid sign-off record; `commit` is undefined; a hard link passes the path check.

**Decision.** The two sign-off tools take `(table_path, key, *, row, commit)` (Q4-A: no default reviewer; the schema's existing record with `"by": "TJ"`, `commit`, `row`):
- they refuse a path that is the same file (`os.path.samefile`, so hard links too) as an installed package data file, **unless** `in_checkout=True` (CLI `--in-checkout`) and the path is `<git toplevel>/src/eta_tsopt/library/data/<table>` of a git working tree;
- `commit` = the commit whose version of the entry TJ reviewed (40 hex); the release gate checks it is an ancestor of HEAD;
- the shipped-table tests change from "never signed off" to "signed off only with a valid record";
- who ran it cannot be proven by code. The release gate checks each record's `row` is a `tj-answer` relay row from `advisor-lead@kernel`; no seat runs it on a shipped table.

**Consequences.** Relates ADR-0037. A non-Rec Q4 answer replans only the sign-off slice.
