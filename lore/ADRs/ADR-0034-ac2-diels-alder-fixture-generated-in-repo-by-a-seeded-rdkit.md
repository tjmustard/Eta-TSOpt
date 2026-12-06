**Decision.** The AC2 Diels-Alder geometry is TS's own MIT data, generated in-repo by the committed `tests/data/diels_alder/generate.py` with RDKit (BSD, a base dependency), seed 20261206:
- **The reactant:** MMFF, s-cis, with the ethylene placed over the diene termini at 2.8 Å.
- **The product:** MMFF, aligned on the carbons.
- **The maps:** nearest-H, and C3's two H swapped (Q2-A, OPEN with TJ).
- **Provenance:** each XYZ comment records the RDKit version, the seed and the map; `bonds.json` holds both graphs.
- **Tests read the files.** No QM.

**Why.**
- Linear overlap depends on the H map and on the conformer. At seed 20261206 the nearest-map linear minimum is 1.296 Å; at other seeds it is 1.09 and 0.52 Å.
- Pinning the seed makes the fixture reproducible (F18).

**Alternatives.**
- A hand-built geometry, or an external dataset (licence and provenance).
- The nearest map only (Q2-B), or a harder perturbation (Q2-C).

Source: mission release-0.4.0 §5.7; F18, F20.
