---
id: OPR.0.4.0.2
slice: 02-ac2-diels-alder
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Commit a seeded RDKit generator and its Diels-Alder fixture (nearest-H map, and the swapped map with all four CH2 pairs reversed) and prove AC2 (TJ: Q2-A): linear interpolation overlaps below 1.2 A on the swapped map while every IDPP image stays above 1.2 A on both maps; collision-free only, with a ratio regression guard (replan R1)."
depends_on: [OPR.0.4.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: saddle_search
parent: eta_tsopt
hacf_touches: ["tests/data/diels_alder/**", tests/unit/test_ac2_idpp_diels_alder.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0031, ADR-0034]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: AC2: the Diels-Alder fixture and the IDPP collision test (replan R1)

## Intent

Commit a reproducible RDKit generator, and the geometry it writes, for butadiene + ethylene →
cyclohexene in one atom order, under `tests/data/diels_alder/`. There are two product maps:
- **nearest-H:** each CH2's two H take the order closest to the reactant's;
- **swapped:** the nearest map with the two H of **every** CH2 (C0, C3, C4, C5) exchanged.

Then prove AC2 on that fixture:
- on the swapped map, linear Cartesian interpolation overlaps (< 1.2 Å non-bonded);
- `IDPPInterpolator` keeps every non-bonded distance > 1.2 Å on both maps.

The continuity ratio is guarded against regression, not claimed smooth.

**Ledger node:** `saddle_search` (the fixture is test data, unmapped). The design annex is
`missions/release-0.4.0/SPEC.md` §5.7 and §5.8. Everything needed is restated here.

**TJ's decision (Q2).** Row `qitem-20261206193732-cc66615dd9ac518a`, relayed by advisor row
`qitem-20261206202523-a8e14e45`, 12-06 ~19:40Z, verbatim: "A: swapped-H case (Rec)".
- **The advisor's caveat, which TJ saw** (a requirement here): "AC2 proves no collision only, not
  that the inverted-CH2 path is chemically sensible. Say so in the test docstring; do not claim
  more."
- **The fixture follows his question's own words.** The question said "the CH2 hydrogens mapped the
  other way round". R1 makes that every CH2, not C3 alone, because C3 alone does not overlap (see
  below).
- **The correction is on its way to him:** update row `qitem-20261206202845-49170f33a3a65a57`.

**Replan R1** (mission §2.4). The first compile's figures came from a prototype whose Kabsch applied
the inverse rotation (V D Uᵀ for row vectors). It interpolated towards a wrongly rotated product. Every
figure below is re-measured with the audited `kabsch_align` (slice 01, `6d0a76e`).

## 1. The Confidence Mandate

**Score: 9/10.** Measured with the builder's draft generator recipe, the same as below apart from the
swapped map (proto `p2r_sweep.py`, `p2r_reversed_sweep.out`, `EVIDENCE.md` P2r; RDKit 2026.09.3):

| Map | Linear min | IDPP min | Ratio | Seeds 1–30 + 20261206 (31 runs) |
|---|---|---|---|---|
| swapped (all four CH2) | **0.441 Å** (C5's H14–H15, image 5) | 1.722 Å | 8.56 | linear 0.437–0.543, IDPP ≥ 1.722, ratio 8.55–9.53, 31/31 converged |
| nearest | 1.151 Å (C3's H10–H11, image 5) | 1.768 Å | 7.40 | linear 1.141–1.165, IDPP ≥ 1.768, ratio 7.35–7.46, 31/31 converged |

**What the numbers mean.**
- **The overlap is two geminal H passing through each other.** Linear interpolation drags a CH2's
  two H through each other.
- **IDPP clears it with a jump.** The independent-image minimiser (the method slice 01 built) clears
  it by flipping an H between two neighbouring images. On the nearest map, the gaps are about 0.09 Å
  RMSD except one of 0.92 Å, where H11 moves 2.87 Å. That is what a ratio of 7–9 is.
- **What AC2 claims.** No collision, and nothing more.

**Not hunted.**
- The geometry is effectively seed-independent: 31 seeds give the figures above. The seed stays
  pinned for byte reproducibility only.
- The single-CH2 swaps are not used. Their overlap flips between two outcomes with the seed (for
  example, swapping C3: 1.446 Å at 20261206 but 0.505 Å at seed 7). Reversing all four does not
  flip.

**What holds it below 10.** The ratio bound is a regression guard on a path that is known to be
discontinuous. Whether IDPP should become the paper's band is a question raised to the lead (mission
§2.4 R1). It is not this slice's.

## Mini-requirements

1. **`tests/data/diels_alder/generate.py`** (committed; run as
   `uv run python tests/data/diels_alder/generate.py`; imports RDKit and NumPy only, plus
   `eta_tsopt.opt.neb_idpp`). It writes `reactant.xyz`, `product_nearest.xyz`,
   `product_swapped.xyz` and `bonds.json` next to itself, deterministically.
   1. **The molecules.** `r = Chem.AddHs(Chem.MolFromSmiles("C=CC=C.C=C"))` and
      `p = Chem.AddHs(Chem.MolFromSmiles("C1C=CCCC1"))`.
      - **Assert:** equal symbol lists, and the same parent carbon for every H index.
      - **The heavy atoms:** diene C0=C1–C2=C3, ethylene C4=C5. The new bonds are C0–C5 and C3–C4.
   2. **The reactant.**
      - **Embed.** `AllChem.EmbedMolecule(r, randomSeed=20261206)`.
      - **First MMFF.** MMFF94 (`MMFFGetMoleculeForceField`) with
        `MMFFAddTorsionConstraint(0, 1, 2, 3, False, 0, 0, 1e4)`, and distance constraints
        C0–C4 = 8.0 and C3–C5 = 8.0 Å (`MMFFAddDistanceConstraint(…, False, v, v, 1e4)`),
        `Minimize(maxIts=10000)`.
      - **Place the ethylene** (C4, C5 and their four H) as a rigid body:
        - **The diene frame:** x̂ = unit(C0 − C3), n̂ = unit((C1 − C0) × (C2 − C0)), ŷ = n̂ × x̂.
        - **The ethylene frame:** x̂′ = unit(C5 − C4), n̂′ = unit(x̂′ × (H_first − C4)), ŷ′ = n̂′ × x̂′,
          where H_first is the first H bonded to C4.
        - **The map.** Map the ethylene frame onto the diene frame, centred at the C0..C3
          centroid + h·n̂, with h = √(2.8² − (d₀₃/2 − d₄₅/2)²).
      - **Second MMFF.** C0–C5 = 2.8 and C3–C4 = 2.8 Å and the torsion held at 0°.
   3. **The product.** `AllChem.EmbedMolecule(p, randomSeed=20261206)`, then MMFF94 unconstrained.
      Superpose it on the reactant with the **proper row-vector Kabsch fit on the six carbons**:
      - H = (P_c − p̄)ᵀ(Q_c − q̄), with SVD H = U S Vᵀ;
      - make U's last column carry sign(det(U Vᵀ));
      - x ← (x − p̄)(U Vᵀ) + q̄ for all atoms.

      This is the same convention as `kabsch_align`. **Do not use V Uᵀ:** that is the inverse
      rotation, and it was R1's defect.
   4. **The maps.**
      - **Nearest.** For each CH2 (C0, C3, C4, C5), keep or exchange its two H so that their summed
        distance to the reactant's two H is smallest.
      - **Swapped.** The nearest map with the two H of **each** of C0, C3, C4 and C5 exchanged.
   5. **Each XYZ** is standard: count line, comment line, then `symbol x y z` at 10 decimals. The
      comment is `rdkit=<rdkit.__version__> seed=20261206 map=<reactant|nearest|swapped>
      swapped_ch2=C0,C3,C4,C5 generator=tests/data/diels_alder/generate.py`.
   6. **`bonds.json`:** `{"reactant": [[i, j], …], "product": [[i, j], …]}`, sorted pairs with i < j.
   7. **The report.** For both maps (K = 9), the script prints the linear minimum and the IDPP
      minimum, each with its pair and image, plus the ratio.
2. **The fixture is committed:** the three XYZ files and `bonds.json`. Tests read them; they never
   run the generator.
3. **The tests** (`tests/unit/test_ac2_idpp_diels_alder.py`).
   - **The module docstring** states the advisor's caveat in substance. AC2 proves the IDPP images
     are collision-free (non-bonded > 1.2 Å), and nothing more. In particular, it does not prove
     that the swapped (inverted-CH2) path is chemically sensible, nor that the path is smooth: the
     independent-image path flips an H between two neighbouring images. Each AC test's docstring
     says the same in one line.
   - **Reading.** A small local XYZ reader. "Non-bonded" = pairs in neither bond list.
     `linear_m = (1 − ξ_m) x_r + ξ_m kabsch_align(x_p, x_r)`, m = 1..9.
   - **`test_ac2_swapped_map_linear_overlaps_idpp_does_not`:**
     - min over interior linear images of the min non-bonded distance < 1.2;
     - `IDPPInterpolator().interpolate(x_r, x_p_swapped)` has every interior image's every
       non-bonded distance > 1.2;
     - all images converged;
     - `max_adjacent_rmsd_ratio ≤ 10.5` (the guard, below);
     - print `AC2 map=swapped linear_min=<a:.3f> idpp_min=<b:.3f> ratio=<c:.2f>`.
   - **`test_ac2_nearest_map_idpp_collision_free`:**
     - every IDPP interior image > 1.2;
     - all converged;
     - the ratio ≤ 8.5;
     - print `AC2 map=nearest linear_min=… idpp_min=… ratio=…`. There is no linear assertion,
       although it measures 1.151 Å: that margin is 0.05 Å, too thin to pin.
   - **The ratio guards.** Each is 1.1 × the 31-seed maximum of its map, rounded up to 0.5:
     - swapped: 1.1 × 9.53 → 10.5;
     - nearest: 1.1 × 7.46 → 8.5.

     They catch a regression in `IDPPInterpolator`. They make no smoothness claim; the docstring
     says so.
   - **`test_fixture_provenance`:**
     - each XYZ comment line has `seed=20261206` and `swapped_ch2=C0,C3,C4,C5`, and its own `map=`;
     - the atom counts and symbol orders are equal (16 atoms);
     - `bonds.json`'s lists equal the bonds RDKit perceives from the SMILES above (graph only, no
       embedding);
     - the C0–C5 and C3–C4 distances in `reactant.xyz` are 2.80 ± 0.01 Å.

## 3. Implementation Plan (Task List)

- [x] Bring the draft `generate.py` to this recipe: the swapped map over all four CH2, the comment
  line, and the report with pairs. Run it once, and commit its outputs.
- [x] Record the printed figures in the slice progress, beside the expected values above.
- [x] `tests/unit/test_ac2_idpp_diels_alder.py`: the docstrings and the three tests.
- [x] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to. **DO NOT**
  read Sella's or ASE's source.
- **The pins.**
  - **DO NOT** change the seed, the maps, the 2.8 Å placement, the 1.2 Å threshold or the ratio
    guards to make a test pass.
  - **Stop and report** (to the lead) if any of these holds:
    - the re-measured swapped linear minimum is ≥ 1.2 Å;
    - any IDPP image is ≤ 1.2 Å;
    - a ratio exceeds its guard;
    - the figures differ from the table above by more than 0.01 Å or 0.05 in the ratio.
- **No overclaim.** **DO NOT** claim in code, docstrings or proof that AC2 shows the path is smooth
  or chemically sensible.
- **Files and dependencies.**
  - **DO NOT** write to `tests/fixtures/`.
  - **DO NOT** run RDKit in the AC tests except the graph-only bond check.
  - **DO NOT** add a dependency.
  - **DO NOT** edit `src/`. This slice adds only `tests/data/diels_alder/*` and the test file.

## Proof contract

- [ ] `generate.py` and its four output files are committed, and the outputs match the committed
  files byte for byte when the script is re-run (the builder checks with `git diff --exit-code`).
- [ ] `tests/unit/test_ac2_idpp_diels_alder.py` passes. Its qa proof records the two `PASSED` AC
  lines and the two `AC2 …` lines.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md`:
  - §2.2 Q2; §2.3 F5, F18, F20; §2.4 R1;
  - §5.7, §5.8, §5.11, §5.12 P2r;
  - §8 AC2.
- **Handoff.** `docs/handoff/v0.4.0.md` §4 AC2.
- **Code.** `src/eta_tsopt/opt/neb_idpp.py` (slice 01: `kabsch_align`, `IDPPInterpolator`).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p2r_sweep.py`, `p2r_reversed_sweep.out`
  and `p2r_diagnose.out`. The original `p2_da_idpp.py` is kept only as the record of the defect.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (replan R1)

## Dependencies

- OPR.0.4.0.1 (01-idpp)
