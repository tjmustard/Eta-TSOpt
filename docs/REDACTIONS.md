# Path redactions

On TJ's word for the v0.5.0 push ("C: everything", 2026-12-07), every absolute home path in the
tracked tree was replaced with a visible marker. The only change in each file listed is that
substitution: `$HOME` in runnable commands (mission and slice SPECs), `<HOME>` in proof
transcripts, which otherwise stay exactly as printed. Git history was not rewritten, so earlier
commits still hold the original text.

| File | Replaced with | Occurrences |
|---|---|---|
| `missions/release-0.1.0/slices/02-licence-gate/proof/01-guard.md` | `<HOME>` | 2 |
| `missions/release-0.1.0/slices/04-external-calculators/proof/01-guard.md` | `<HOME>` | 3 |
| `missions/release-0.3.0/SPEC.md` | `$HOME` | 3 |
| `missions/release-0.3.0/slices/04-ac1-gfn2/SPEC.md` | `$HOME` | 3 |
| `missions/release-0.3.0/slices/04-ac1-gfn2/proof/04-qa.md` | `<HOME>` | 2 |
| `missions/release-0.4.0/SPEC.md` | `$HOME` | 1 |
| `missions/release-0.5.0/SPEC.md` | `$HOME` | 3 |
| `missions/release-0.5.0/slices/05-shipped-priors/SPEC.md` | `$HOME` | 2 |
