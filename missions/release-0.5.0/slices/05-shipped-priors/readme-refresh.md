# README refresh, v0.5.0 (gap list)

Written by desk-scribe for the release refresh. Not evidence under `proof/`.

`python3 .agents/scripts/hyper_readme.py check --release v0.5.0`: exit 0, "pass: the README, the roadmap file and CHANGELOG.md agree on 5 released version(s)".

## CHANGELOG items not in the README

- The R3 miner robustness rules: skipped reactions are counted with a reason, slopes above 2000 samples are fitted on a stated strided subsample, and dihedral statistics are taken on the circle. The README names the skip count only in passing.
- The literature sourcing caveat: three literature values are read off a figure (Vermeeren 2018, Fig. 4) and one from a PDF table (Black 2012).
- The v0.9.4 benchmark as the test of the table. The README's Planned list carries it.

## Roadmap changes not in the README

- none. The v0.5.0 line moved from Planned to Built in both `README.md` and `docs/ROADMAP.md`; the README's Built list and the roadmap file's Built list now match.

## Citations to check (doc seat judgment)

- **Credits is frozen, so this is for TJ.** The shipped priors are mined from Transition1x (Schreiner et al., DOI 10.1038/s41597-022-01870-w; data MIT). The README cites no DOI, so no References heading is needed. Proposed Credits line, not added: `- **Transition1x.** The v0.5.0 priors are mined from Schreiner et al.'s Transition1x dataset (DOI 10.1038/s41597-022-01870-w; data MIT).`
- **Licence to check (TJ's call).** One numeric fact is taken from Kubelka 2017, which is CC BY-NC-ND, and one from Black 2012, which states no licence (NOTES.md, field note F7-A). Neither is cited in the README or the CHANGELOG.
