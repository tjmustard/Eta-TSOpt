---
id: OPR.0.4.0.2
slice: 02-ac2-diels-alder
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Commit a seeded RDKit generator and its Diels-Alder fixture (nearest-H and C3-swapped maps) and prove AC2: linear interpolation overlaps below 1.2 A on the swapped map while every IDPP image stays above 1.2 A on both maps with bounded continuity (Q2-A)."
depends_on: [OPR.0.4.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: saddle_search
parent: eta_tsopt
hacf_touches: ["tests/data/diels_alder/**", tests/unit/test_ac2_idpp_diels_alder.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: AC2: the Diels-Alder fixture and the IDPP collision test

## Intent

Commit a reproducible RDKit generator, and the geometry it writes, for butadiene + ethylene →
cyclohexene in one atom order, under `tests/data/diels_alder/`. There are two product maps: nearest-H,
and the two hydrogens of C3 swapped. Then prove AC2 on that fixture:
- on the swapped map, linear Cartesian interpolation overlaps (< 1.2 Å non-bonded);
- `IDPPInterpolator` keeps every non-bonded distance > 1.2 Å on both maps;
- the path continuity is bounded.

**Ledger node:** `saddle_search` (the fixture is test data, unmapped). The design annex is
`missions/release-0.4.0/SPEC.md` §5.7 and §5.8. Everything needed is restated here.

**Open question (Q2, row `qitem-20261206193732-cc66615dd9ac518a`).** This slice is compiled on
Q2-A (the swapped-H map). If TJ answers B or C, only this slice replans.

## 1. The Confidence Mandate

**Score: 9/10.** The recipe below was prototyped (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p2_da_idpp.py`,
`EVIDENCE.md` P2), with RDKit 2026.09.3 and seed 20261206:

| Map | Linear min non-bonded | IDPP min | Continuity ratio |
|---|---|---|---|
| swapped C3 | 0.444 Å | 1.768 Å | 3.71 |
| nearest | 1.296 Å | 1.772 Å | 1.65 |

**What holds it below 10.**
- Q2 is OPEN (compiled on A).
- The conformer, and so the premise, depends on the seed: at other seeds the nearest-map linear
  minimum is 1.09 or 0.52 Å.

Questions to reach 10: Q2 (already on its row).

## Mini-requirements

1. **`tests/data/diels_alder/generate.py`** (committed; run as
   `uv run python tests/data/diels_alder/generate.py`; imports RDKit and NumPy only, plus
   `eta_tsopt.opt.neb_idpp.kabsch_align`). It writes `reactant.xyz`, `product_nearest.xyz`,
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
   3. **The product.** `AllChem.EmbedMolecule(p, randomSeed=20261206)`, MMFF94 unconstrained, then
      `kabsch_align` onto the reactant using the six carbons. Apply the rotation found on the
      carbons to all atoms; the script's own Kabsch on the carbon subset is fine.
   4. **The maps.**
      - **Nearest.** For each CH2 (C0, C3, C4, C5), keep or exchange its two H so that their summed
        distance to the reactant's two H is smallest.
      - **Swapped.** The nearest map with C3's two H exchanged.
   5. **Each XYZ** is standard: count line, comment line, then `symbol x y z` at 10 decimals. The
      comment is `rdkit=<rdkit.__version__> seed=20261206 map=<reactant|nearest|swapped>
      swapped_ch2=C3 generator=tests/data/diels_alder/generate.py`.
   6. **`bonds.json`:** `{"reactant": [[i, j], …], "product": [[i, j], …]}`, sorted pairs with i < j.
   7. **The report.** The script prints the linear and IDPP minima and the ratio for both maps (K = 9).
2. **The fixture is committed:** the three XYZ files and `bonds.json`. Tests read them; they never
   run the generator.
3. **The tests** (`tests/unit/test_ac2_idpp_diels_alder.py`):
   - **Reading.** A small local XYZ reader. "Non-bonded" = pairs in neither bond list.
     `linear_m = (1 − ξ_m) x_r + ξ_m kabsch_align(x_p, x_r)`, m = 1..9.
   - **`test_ac2_swapped_map_linear_overlaps_idpp_does_not`:**
     - min over interior linear images of the min non-bonded distance < 1.2;
     - `IDPPInterpolator().interpolate(x_r, x_p_swapped)` has every interior image's every
       non-bonded distance > 1.2;
     - `max_adjacent_rmsd_ratio ≤ 6.0`;
     - all images converged;
     - print `AC2 map=swapped linear_min=<a:.3f> idpp_min=<b:.3f> ratio=<c:.2f>`.
   - **`test_ac2_nearest_map_idpp_collision_free`:**
     - every IDPP interior image > 1.2;
     - the ratio ≤ 6.0;
     - print `AC2 map=nearest linear_min=… idpp_min=… ratio=…` (no linear assertion).
   - **`test_fixture_provenance`:**
     - each XYZ comment line has `seed=20261206` and `swapped_ch2=C3`, and its own `map=`;
     - the atom counts and symbol orders are equal (16 atoms);
     - `bonds.json`'s lists equal the bonds RDKit perceives from the SMILES above (graph only, no
       embedding), so the files and the graphs agree;
     - the C0–C5 and C3–C4 distances in `reactant.xyz` are 2.80 ± 0.01 Å.

## 3. Implementation Plan (Task List)

- [ ] Write `generate.py`, run it once, and commit its outputs.
- [ ] Record the printed figures in the slice progress, beside the expected values above.
- [ ] `tests/unit/test_ac2_idpp_diels_alder.py`: the three tests.
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to. **DO NOT**
  read Sella's or ASE's source.
- **The pins.**
  - **DO NOT** change the seed, the map, the 2.8 Å placement or the 1.2 Å threshold to make a test
    pass.
  - **Stop and report** (to the lead) if the re-measured swapped linear minimum is ≥ 1.2 Å, or any
    IDPP image is ≤ 1.2 Å. That is a Q2 matter for TJ.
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

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.2 Q2; §2.3 F5, F18, F20; §5.7, §5.8, §5.11,
  §5.12 P2; §8 AC2.
- **Handoff.** `docs/handoff/v0.4.0.md` §4 AC2.
- **Code.** `src/eta_tsopt/opt/neb_idpp.py` (slice 01).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p2_da_idpp.py` and `p2_da_idpp.out`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.4.0.1 (01-idpp)
