# README and roadmap refresh for v0.1.0 (gap list)

Checked against CHANGELOG.md `## [0.1.0] - 2026-12-05`, README.md and docs/ROADMAP.md, at the
pre-commit working tree on branch feature/v0.1.0-foundation (HEAD 1897b09).

## CHANGELOG items not in the README

none

Every CHANGELOG `### Added` item has a Features bullet: molecular contract, calculator protocol
and Objective, Müller-Brown and LEPS, GFN2-xTB and UMA, coordinates (with linear chains, planar
centres and fragments), GeodesicMinimizer, GeodesicPRFOOptimizer, IRCVerifier, and the licence gate.

## Roadmap changes not in the README

none

The README Built list, the Planned list and the pitch bullet all carry v0.1.0 as the release
(`python3 .agents/scripts/hyper_readme.py check --release v0.1.0 --json` reports the same four lists).
docs/ROADMAP.md has the same Built and Planned change.

## Citations to check (doc seat judgment)

- `docs/handoff/v0.3.0.md:27`: the checker read `\text{eigvals}[0]` inside a `$...$` math span as a
  numbered reference `[0]`. It needed a `## ... References` section. Resolved by the lead's ruling:
  `\text{eigvals}[0]` became `\text{eigvals}\lbrack 0\rbrack`, which renders identically in LaTeX.
  Nothing else in the file changed. The README has no References section, and none was added.
  Re-check: `python3 .agents/scripts/hyper_readme.py check --release v0.1.0` exits 0.
- The README Credits section cites Eta-RxnCat commit `3b6d17b`. It is frozen text and was not
  checked against the source.
- `src/eta_tsopt/__init__.py:1` calls the package "a sister library of Eta-RxnCat". The frozen README
  wording is "part of the Eta family". This is a code docstring, not a doc, and it was not changed.
