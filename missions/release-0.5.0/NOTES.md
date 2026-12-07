---
mission: OPR.0.5.0
name: release-0.5.0
created: "2026-12-06"
---

# Notes - release-0.5.0

Context and observations that help the mission but do not change its `SPEC.md` contract or its
`PROGRESS.md` acceptance checklist belong here. `hyper_lore.py note --mission <dir>` appends them.

## Notes

- 2026-12-06 - mission scaffolded.
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.5.0.1) ensure-node skipped tests/unit/conftest.py (owned by core_contract), so the library node lists 4 files and the no_network fixture sits on core_contract; the spec leaves angle and dihedral canonical order unenforced in parse_key (only bonds check A <= B), since the tie-break needs atom indices a key does not carry. anchors: none
- 2026-12-06 [field-note] (agent:hyper-resolve, slice OPR.0.5.0.2) Replan R1: ADR-0036's 'descriptor tuple' is pinned as the tuple of descriptor strings (str order, schema.canonical_order), enforced in parse_key; ADR-0039's citation rule now requires a lit or mined record per entry (approved is never a citation). Mission §2.4 R1. anchors: ADR-0036, ADR-0039
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.5.0.2) Spec item 5 dihedral rule tests only the ring tag of (k, i), not (m, j): after a renumbering a hydrogen on j can sort first and be picked, so keys changed with atom order (found by test_key_invariance, DA). Built with (m, j) also required; goldens unchanged. Spec text should say so. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.5.0.3) scipy theilslopes builds all n(n-1)/2 pairwise slopes, so memory is O(n^2) per key: slice 05 on the real Transition1x (a key may hold 1e4-1e5 samples) can run out of memory; the spec rule is built as written, unchanged. anchors: none
- 2026-12-06 [field-note] (agent:hyper-execute, slice OPR.0.5.0.3) mine() skips only a ValueError from diff_reactant_product (spec item 3); a CoordinateError from GeodesicInternals.build at a transition-state geometry (coincident atoms, rank) is not a ValueError and aborts the whole run. The spec is silent; left as written, for resolve to rule on before slice 05 mines a real file. anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.5.0.4) seed_tier15 on the surrogate: DA seed 6.5 s, Pd 14 s (module 58.7 s under the host; 108 s unqueued on 11 threads). GFN2 AC3 ran on the test table (no shipped table before slice 05); A6b used a caller dE of 0.2 Eh on GFN2 (spec silent). anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.5.0.5) Transition1x real layout: energy dataset is wB97x_6-31G(d).energy (README says eV; attrs are all empty); the mine run read 10073 reactions with 1 coordinates skip (C5H6O2/rxn7369, rank deficient 33 vs 32), 267 mined keys at n>=10 and 297 below the floor; no mined key hit a literature or gap key (shadowed=0, filled=0), so the DA dihedral and the SN2 angle stay gaps. anchors: none
- 2026-12-07 [field-note] (agent:hyper-execute, slice OPR.0.5.0.5) Verdict-page lines (item 9): credit Schreiner et al. (Transition1x, DOI 10.1038/s41597-022-01870-w; dataset DOI 10.6084/m9.figshare.19614657.v4); licences: data MIT (DataCite), paper CC BY 4.0, Kubelka 2017 CC-BY-NC-ND (one numeric fact, F7-A), Vermeeren 2018 CC-BY-4.0, Black 2012 PNAS none stated (one numeric fact, F7-A), loader repo no licence (not used); Q3 caveat verbatim: the slope was measured on small H/C/N/O molecules and may not transfer to Pd or other metals.; R3: slopes above 2000 samples are fitted on a stated strided subsample; dihedral statistics are taken on the circle (largest-gap frame) with bounds clipped to [-pi, pi]; skipped reactions are counted with reasons (1 of 10073: coordinates rank deficient); R4: energy unit eV from the Transition1x repository README (captured, sha256 7a42aa9a...), which describes the loader dictionary key of the same name as the HDF5 dataset; SHADOWED: none; FILLED: none. anchors: none

## Errata (lead, mission close; the audited specs are left as written)

- **Slice 05's executed-progress detail is off by two captures.** It says "all 8 sha256 re-hashed", but CAPTURE.md lists 10: the two Transition1x loader captures (README, project API) were added after the halt. The auditor re-hashed all 10, and every hash matches.
- **A re-mine is byte-identical only at the same `--out` path.** Each mined record stores the miner's argv, which includes `--out`. The audit's re-mine to another path gave sha256 d9a0f840…; with the path normalised, the bytes equal `4a71e4de…73300` (slice 05's audit).
- **Slice 05's literature counts are records, not entries.** check_priors counts `lit=`/`mined=`/`by_eye=` as provenance records. At v0.5.0 every entry carries exactly one record, so the counts equal entries.
- **Slice 05's wall times for `ts-v050-t1x-layout` and `ts-v050-t1x-posunit` are labelled upper bounds,** queue included. The host keeps no per-job run time; the auditor accepted this.
- **Known gaps for later, not defects against the spec:**
  - The merge into the shipped table ran from an uncommitted scratch script. The audit verified the 267 mined entries are identical to the mine output, but a table refresh cannot yet be reproduced from the repo.
  - The DA dihedral key `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3` is not among the 267 mined keys. The 297 below-floor keys are not listed, so whether it fell below the floor is unknown. It ships as a gap.
  - GFN2 AC3 A6b used a fixed caller ΔE of 0.2 Eh, because the spec is silent (slice 04's audit). A GFN2 single-point ΔE check needs relaxed end points; it is a v0.6.0 question.
  - The slope prior was measured on small H/C/N/O molecules and may not transfer to Pd or other metals (TJ's Q3 caveat).
  - At slice 05's audit the code-graph index was `stale_index`; the blast radius came from the diff and file globs.

## Lore capture

- replans: 4
- replan commits: R1 fcca327 replans OPR.0.5.0.1 (slice 01 audit gaps: canonical key order and the citation rule, landed in slice 02); R2 bcdb4e9 replans OPR.0.5.0.2 (a numbering-independent dihedral pick; the builder's in-passing fix still failed on norbornene); R3 3575482 replans OPR.0.5.0.5 (miner robustness for real Transition1x data, R3-C/R/Z/S/D/E; the pre-fetched file and L2 from TJ's PDF); R4 f9996a3 replans OPR.0.5.0.5 (the real Transition1x layout: `--energy-dataset`, three child groups, energy unit eV cited to the README capture, precedence losers to RUN.md not gaps, `--ram-mb` 8192).
- stories: none
- stories accepted as pending, on TJ's word (v0.5.0 verdict Q2, "Next release (Rec)", advisor row qitem-20261207042727-7f01e72b): the mission-close lint's `stories 0 < replans 4` failure is accepted for v0.5.0, and the stories carry to v0.6.0's mission close.
- stories pending: four, one per replan (R1–R4), are drafted (`~/.hacf/ts-hacf/drafts/release-0.5.0/stories/`). The project's gate hook refuses the lore tool's `propose --type story` in bypassPermissions mode, and the operator declined to switch the scribe seat (row qitem-20261207040734-822f1addc6e9c78e). They are carried to the next release's mission close.
