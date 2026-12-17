# R44: a different N donor for `pd_re_arn`, a proposal (paper only, not compiled)

**What this is for.** TJ chose "D: Different N donor" for slice 44's blocked item 3 (advisor row
`qitem-20261214154803-055e03b0`). This file gives him the candidates and the acceptance check,
declared before any run. **Nothing is compiled or run until he picks.**

- **Asked by:** orch-lead, row `qitem-20261214154832-ccdee496` (`HACF-Replan-Of: OPR.0.7.0.44`).
- **Written by** spec-resolve, 2026-12-14, at HEAD `c0a127b`. No calculator was run; the only check
  is the no-calculator build in §2.

## 0. Why NH₂ fails

`ARN_FIX.md` (`3801700`): for all three declared placements, GFN2 closed N–P (2.14–2.22 Å) at the
reactant end in 3–4 of 5 substituents. Every product end passed. Tilting the amido away from the cis
P did not help: with the run start N–P 3.36–3.70 Å, the relax still went to 2.14 Å.

**The chemistry.** After it binds Pd, the amido N of `Pd–NH₂` still has a **free, localised lone
pair**, and nothing about it is hindered. The cis PH₃ P is 3 Å away, and GFN2 lets that lone pair
reach it, giving a Pd–N–P three-membered ring. The placement only changes where the relax starts.
The basin stays the same. A donor that holds the fixture needs no free localised N lone pair once
it is bound to Pd, or one that is clearly weakened.

## 1. Candidates (in run order)

| # | Donor (X in cis-Pd(Ar)(X)(PH₃)₂) | Product | Why it should resist N–P closure | `build_pd_re` call |
|---|---|---|---|---|
| 1 | **pyrrol-1-yl** (C₄H₄N⁻) | N-aryl-pyrrole | N's second electron pair is part of the aromatic sextet. Bound to Pd, N has **no free lone pair**, so an N–P bond would break the aromaticity. | `build_pd_re("c2cccn2", 5, 4, sub)` |
| 2 | **acetamidate** (NHC(O)CH₃⁻) | acetanilide | The remaining N lone pair is delocalised into C=O (amide resonance), so it is a much weaker nucleophile than NH₂⁻. | `build_pd_re("CC(=O)N", 4, 3, sub)` |

**Ruled out:**
- **NMe₂.** It is hindered, but its lone pair is free and more basic than NH₂'s. It has the same
  failure basin, so I would expect the same result.
- **NPh₂ and carbazol-9-yl.** These are the classic delocalised amides, but the generator's
  placement clashes with them. Built with no calculator (§2), the key diff gains extra Pd–H, Pd–C
  or P–H keys: NPh₂ on all 5 substituents, carbazolyl on H and Me. Using them would need a
  geometry change, not just a donor change.

**Is the choice obvious?** Chemically, **candidate 1 is the clear first choice**. I have not
compiled it, for two reasons that are TJ's to decide:
1. **The modelled reaction changes.** The fixture now models primary-amine Buchwald–Hartwig C–N
   reductive elimination (ArNH₂). Pyrrolyl makes it N-heteroaryl C–N reductive elimination.
   Acetamidate makes it amidation. The panel ships a core and priors for this type (slice 46).
2. **The shipped name changes.** The template id `pd2_pph3x2_arnh2_re_v1` and its model string
   (`make_core_template.py` `TYPES`; mission §5.10, the `pd_re_arn` row) would become, for
   example, `pd2_pph3x2_arpyrrolyl_re_v1` and "cis-Pd(Ar)(pyrrolyl)(PH₃)₂ → Ar-pyrrole +
   Pd(PH₃)₂". The reaction id `pd_re_arn` and its fixture paths stay the same.

**Questions for TJ:**
- **(a)** Run pyrrolyl, then acetamidate if pyrrolyl fails, and adopt the first that passes (Rec).
- **(b)** Pyrrolyl only.
- **(c)** Acetamidate only, to stay closer to an "amide" donor.
- **(d)** Something else.

## 2. What was checked with no calculator

A scratch build calls the generator's own `build_pd_re` with each donor and the 5 substituents, then
runs `diff_reactant_product`. Nothing was written to the repo.

| Donor | Atoms (H…CF₃) | Key/run diff = today's 3-key golden | N–P in `r_run` |
|---|---|---|---|
| NH₂ (today) | 23–27 | yes ×5 | 3.00 Å |
| pyrrolyl | 29–33 | **yes ×5** | 3.00 Å |
| acetamidate | 28–32 | **yes ×5** | 3.00 Å |
| NMe₂ | 29–33 | yes ×5 | 3.00 Å |
| NPh₂ | 43–47 | no ×5 (extra Pd–H/Pd–C/P–H keys) | 3.00 Å |
| carbazolyl | 41–45 | no on H, Me | 3.00 Å |

Both candidates keep `KEY_GOLDEN["pd_re_arn"]` (`…forming:ring3--N_sp2_cn3@Pd`, two Pd bonds
breaking), `RUN_GOLDEN = KEY_GOLDEN`, and `test_gate_run_diffs_golden`'s `["CN"]`. The tests'
goldens would not change. The placement (X on +y, P on −x and −y) does not change either.

## 3. The acceptance check (declared before any run)

**Pass, per candidate:** all 10 ends (5 substituents × `r_run`, `p_run`) satisfy all three of these:
1. **The relax converges.** Use `band_guess.py`'s relax at its settings at the run's HEAD
   (`GeodesicMinimizer`, `FMAX_PHYSICAL`, the minimiser's own step cap). An end that stops at the
   cap is a **fail**, even if its guard line says `ok`. `ARN_FIX.md` had two such ends.
2. **The C8 guard** (`relax_graph_guard`, audited at `19a9978`) returns `ok`, with no graph change.
   This covers N–P, and for acetamidate also O–P, since neither atom is the metal.
3. **Acetamidate only:** no Pd–O bond in `covalent_graph` at either relaxed end. A κ²-N,O slide is
   outside C8, but it would change which reactant the fixture is.

**The run.** There is one GFN2 host job, `ts-v070-slice44-donor`: `hacf-host.py job run`,
`OMP_NUM_THREADS=1`, `TMPDIR=/var/tmp/ts-hacf`, the same form as `ts-v070-slice44-arn`.
- **Order:** the candidates run in the order TJ picks. The first that passes is adopted, and the
  rest are not run.
- **Budget:** 20 relaxes at most. The NH₂ job ran 30 smaller relaxes in 1232 s. **The wall cap is
  2400 s.** Reaching it is a stop, not a retry.
- **Before the job:** the declaration, meaning the recompiled slice with these criteria, is
  committed first.

**Then:**
- **If a candidate passes:** regenerate the 5 fixtures in place with
  `make_metal_fixtures.py --rxn pd_re_arn --sub H Me OMe F CF3`, with no hand edits. Write
  `arn-fix/<donor>/` and the donor's table in `ARN_FIX.md`, in the same form as today plus the
  convergence column. The item 5 byte-identity diff must exit 0, and `test_metal_fixtures.py` must
  pass.
- **If no candidate passes:** stop for TJ. Nothing is tuned, no candidate is retried, no relax
  setting is changed, and nothing of the fixture is committed. Only the record of the job is
  committed.

## 4. What compiling looks like once TJ picks

I would recompile slice 44 in place (replan), not as a new slice. Items 1–2 (the guard) are built
and audited PASS at `19a9978`, and they stay closed. Only items 3–4 are rewritten:
- `build_pd_re`'s `pd_re_arn` entry, with the donor;
- `make_core_template.py` `TYPES` and the mission §5.10 row, with the new template id and model;
- the §3 check above.

The `hacf_touches` gain `make_core_template.py`. Slice 46 keeps `depends_on: OPR.0.7.0.44`
unchanged, and it waits on 44 closing.

## 5. Licence and provenance

Both fixtures are our own generated structures: RDKit embeds a SMILES that we wrote, and our
`make_metal_fixtures.py` places it. No literature geometry, data or code is used, so the licence
rule has nothing to check. The chemical reasons in §0–§1 are general chemistry, not taken from a
source.
