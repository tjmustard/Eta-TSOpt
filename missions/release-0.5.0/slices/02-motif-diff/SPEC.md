---
id: OPR.0.5.0.2
slice: 02-motif-diff
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add matcher.py (the 1.30 covalent graph, diff_reactant_product with forming/breaking bonds and the coupled angles and dihedrals, canonical 1-shell motif keys) and seeded in-repo generators for the Cl- + CH3Cl and Pd(PH3)2 + PhCl R/P fixtures with margin tests, and prove AC2 with exact sets and literal golden keys on SN2, Diels-Alder and Pd."
depends_on: [OPR.0.5.0.1]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/__init__.py, src/eta_tsopt/library/matcher.py, src/eta_tsopt/library/schema.py, tests/unit/test_motif_schema_r1.py, "tests/data/sn2_cl_ch3cl/**", "tests/data/pd_phcl/**", tests/unit/test_motif_diff.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0034, ADR-0036, ADR-0041]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: graph diff, motif keys and the R/P fixtures (AC2)

## Intent

Add `src/eta_tsopt/library/matcher.py`:
- the 1.30 covalent graph;
- `diff_reactant_product`, with the forming and breaking bonds and the coupled angles and
  dihedrals;
- the canonical 1-shell motif keys.

Commit seeded in-repo generators for two R/P fixtures, Cl⁻ + CH₃Cl and Pd(PH₃)₂ + PhCl →
cis-Pd(PH₃)₂(Ph)Cl, with margin tests. Prove AC2, with exact sets and literal golden keys, on SN2,
Diels-Alder and Pd.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The recipe was run.** Resolve's prototype P1 ran exactly the recipe below
  (`~/.hacf/ts-hacf/drafts/release-0.5.0/proto/p1_fixtures_keys.py`, `.out`; RDKit 2026.09.3).
  It gave every set and key in item 6, with these margins:

  | Fixture | Bonded max | Non-bonded min |
  |---|---|---|
  | SN2 | 0.785 | 1.387 |
  | DA | 0.789 | 1.273 |
  | Pd | 0.782 | 1.132 |

- **Replan R2 (mission §2.4)** amends item 5's dihedral pick so that it does not depend on atom
  numbering. The goldens are unchanged: the DA candidates are exactly (1, 0, 5, 4) and
  (2, 3, 4, 5) (`proto/r2/r2_fixture.out`).
- **Replan R1 (mission §2.4)** adds two `schema.py` rules and their tests (item 9). They are
  prototyped against slice 01's tests (`proto/r1/r1_probe.out`).
- **What holds it below 10.** The Pd product's non-bonded margin of 1.132 is the thinnest. If the
  built generator lands below 1.10, stop and report: do not move atoms by hand.

## Mini-requirements

1. **Graphs.** `covalent_graph(symbols, x) -> frozenset[tuple[int, int]]`: (i, j) with i < j iff
   ‖x_i − x_j‖ ≤ `COVALENT_FACTOR` × (`COVALENT_RADII_ANG`[s_i] + `COVALENT_RADII_ANG`[s_j]). Both
   constants are imported from `eta_tsopt.coords.constants` (the existing rule, never re-typed).
2. **Descriptors and `hyb`.**
   - **The descriptor** is `"{elem}_{hyb}_cn{cn}"`, with cn the **reactant** neighbour count.
   - **`HYB_LABELS`** (a `Final` mapping) and `hyb_label(symbol, cn)`:
     - H → `s`;
     - transition metals (Z 21–30, 39–48, 57–80, 89–112, by `eta_tsopt.elements`) → `sd`;
     - otherwise by cn: 0 `none`, 1 `term`, 2 `sp`, 3 `sp2`, ≥ 4 `sp3`.
   - **The docstring says** it is a coordination proxy, not chemical hybridisation: water's O
     reads `sp`, and the label adds no information beyond element and cn.
3. **Ring tags.** The smallest cycle through bond (i, j) in the union R ∪ P graph is the BFS
   shortest path i → j that never uses the edge (i, j), plus one. It maps to `acyclic`, `ring3` …
   `ring6`, or `ring7plus` (size ≥ 7).
4. **Keys.**
   - **Bond:** `"{A}--{action}:{ring}--{B}"`, where {A, B} are the two descriptors sorted as
     strings.
   - **Angle (a, b, c):** `"{d_a}--{d_b}--{d_c}"`.
   - **Dihedral (a, b, c, d):** `"{d_a}--{d_b}--{d_c}--{d_d}"`.
   - **Canonical form,** for angles and dihedrals (replan R1): the orientation (forward or
     reversed) whose **tuple of descriptor strings** is smaller, compared with Python's tuple
     ordering of `str`. This is `schema.canonical_order` (item 9); the emitter calls it and
     never re-implements the comparison.
     - **String order on purpose.** It is the rule bond keys already use (A ≤ B as strings).
       Under it, `C_sp3_cn4` < `C_sp_cn2` and `Pd_sd_cn10` < `Pd_sd_cn9`. That is a canonical
       form, not a chemical order.
     - **Ties.** When the forward and reversed string tuples are equal, both give the same key.
       The smaller atom-index tuple then decides only the primitive's atom order.
     - The primitive's `atoms` are stored in the key's orientation.
   - **Every key** passes slice 01's `parse_key`.
5. **`diff_reactant_product(symbols, x_r, x_p) -> ReactionDiff`.**
   - **Validation.** `ValueError` if:
     - x_r or x_p is not finite;
     - the shapes differ;
     - the shapes are not (3N,) or (N, 3) with N = len(symbols);
     - an element is unknown;
     - no bond changes.
   - **`ReactionDiff`** (frozen dataclass):
     - `forming` and `breaking` (sorted tuples of (i, j), i < j);
     - `bonds` (forming first, then breaking, each sorted);
     - `angles` and `dihedrals`;
     - `reactant_bonds`, `product_bonds`;
     - `cn` (a tuple).
     - Each entry in `bonds`, `angles` and `dihedrals` is
       `ActivePrimitive(primitive: InternalPrimitive, key: str, action: str | None)`, with
       `weight=1.0`.
   - **`concerted`** is never emitted (mission F17; docstring).
   - **Coupled angles:** for each pair of active bonds sharing exactly one atom c, with outer atoms
     o1 and o2, the angle (o1, c, o2) in canonical form. It is skipped if (o1, o2) is bonded in
     R ∪ P (a closed triangle).
   - **Coupled dihedrals (replan R2):** for each forming bond (i, j) whose ring tag is
     `ring4`…`ring7plus`, with smallest-cycle size s, at most one dihedral (k, i, j, m):
     - **Candidates.** k is a P-neighbour of i other than j, and m a P-neighbour of j other than
       i, with k ≠ m. In the R ∪ P graph with atoms i and j removed, the shortest path from k to
       m has exactly s − 3 edges. That is, k, i, j and m lie on a smallest cycle through (i, j).
     - **The pick.** Of the candidates, the one whose canonical key is smallest (string order, as
       in item 4). Among candidates with that key, the smallest canonical atom tuple. The key is
       therefore independent of atom numbering; the atoms are too whenever the smallest key has
       one candidate, as on every fixture here.
     - **No candidate** (a smallest cycle that leaves i or j only through an R-only bond): no
       dihedral for that bond. This is not an error.
     - **Unchanged:** forming bonds that are `acyclic` or `ring3`, and all breaking bonds, couple
       no dihedral.
     - **Why.** The rule as compiled took the first sorted (k, m) whose (k, i) lay on some ring.
       It never constrained m, and it let k sit on a ring that does not contain (i, j). Both
       depend on numbering: the builder's DA permutation, and norbornene in `proto/r2`.
6. **Fixtures.** Committed generators run by hand (`uv run python tests/data/<dir>/generate.py`).
   Tests never run them. Each writes `reactant.xyz`, `product.xyz` and `meta.json` next to itself,
   deterministically.
   - **The format.** Standard XYZ: count line, comment line, then `symbol x y z` at 10 decimals.
     The comment is `rdkit=<version> seed=20261206 state=<reactant|product> charge=<q>
     multiplicity=1 generator=<path>`.
   - **`meta.json`:** `{"charge", "multiplicity", "atoms", "recipe"}`, where `recipe` is a short
     string naming the rule.
   - **`tests/data/sn2_cl_ch3cl/generate.py`** (charge −1; atoms C0, Cl1 leaving, H2–H4, Cl5
     nucleophile):
     - **CH₃Cl.** `Chem.AddHs(Chem.MolFromSmiles("CCl"))`, `AllChem.EmbedMolecule(m,
       randomSeed=20261206)`, then `AllChem.MMFFOptimizeMolecule(m)`.
     - **Orientation.** Translate C to the origin, then rotate so that C→Cl1 is along +z.
     - **R.** Those five atoms, plus Cl5 at (0, 0, −3.5) Å.
     - **P.** Apply σ = diag(1, 1, −1) to every R position, then exchange the positions of atoms
       1 and 5.
   - **`tests/data/pd_phcl/generate.py`** (charge 0; 21 atoms: Cl0, C1 ipso, C2–C6, H7–H11 in
     RDKit order of `Chem.AddHs(Chem.MolFromSmiles("Clc1ccccc1"))`, then Pd12, P13, H14–H16, P17,
     H18–H20):
     - **Fragments.** PhCl and PH₃ (`"P"` + Hs) by ETKDG seed 20261206, then MMFF.
     - **Bond lengths.** d(Pd–P) = r_Pd + r_P, d(Pd–C) = r_Pd + r_C, d(Pd–Cl) = r_Pd + r_Cl, from
       `COVALENT_RADII_ANG`. A stated rule, not a cited geometry.
     - **Placing a PH₃** at Pd along unit direction u: P = Pd + d(Pd–P)·u. Rotate the PH₃ so that
       the mean of its three P→H vectors points along +u (H away from Pd).
     - **R.**
       - PhCl with C1 at the origin and C1→Cl0 along +y.
       - Rotate it about y so that the ring's best-fit normal (the third right-singular vector
         of the centred ring carbons) is along ±z.
       - Pd at (0, 0, 4.0) Å, with P13 along +x and P17 along −x.
     - **P.**
       - Pd at the origin.
       - The PhCl ring rotated so that C1→C4 (ipso→para) is along +x, and its normal along ±y.
         The ring then lies in the xz plane.
       - Translated so that C1 is at (d(Pd–C), 0, 0).
       - Cl0 at (0, d(Pd–Cl), 0).
       - P13 along −x and P17 along −y.
   - **Diels-Alder** reuses `tests/data/diels_alder/reactant.xyz` and `product_nearest.xyz`
     (ADR-0034), unchanged.
7. **Tests** (`tests/unit/test_motif_diff.py`, `pytestmark = pytest.mark.usefixtures("no_network")`;
   a local XYZ reader).
   - **`test_ac2_diff_sn2`:**
     - forming == ((0, 5),), breaking == ((0, 1),);
     - angle atoms {(5, 0, 1)} up to reversal, no dihedrals;
     - the keys equal literally `C_sp3_cn4--forming:acyclic--Cl_none_cn0`,
       `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` and `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1`;
     - print `AC2 rxn=sn2 forming=<…> breaking=<…> angles=<…> dihedrals=<…>`.
   - **`test_ac2_diff_diels_alder`:**
     - forming == ((0, 5), (3, 4)), no breaking, no angles;
     - dihedrals {(1, 0, 5, 4), (2, 3, 4, 5)} up to reversal;
     - the bond keys are both `C_sp2_cn3--forming:ring6--C_sp2_cn3`, and the dihedral keys both
       `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3`;
     - print the AC2 line.
   - **`test_ac2_diff_pd_phcl`:**
     - forming == ((0, 12), (1, 12)), breaking == ((0, 1),), no angles, no dihedrals;
     - the keys equal literally `Cl_term_cn1--forming:ring3--Pd_sd_cn2`,
       `C_sp2_cn3--forming:ring3--Pd_sd_cn2` and `C_sp2_cn3--breaking:ring3--Cl_term_cn1`;
     - print the AC2 line.
   - **`test_fixture_margins`** (parametrised over the three fixtures). In R and in P, every pair
     bonded in that graph is ≤ 0.90 × its 1.30 threshold, and every other pair is ≥ 1.10 ×.
   - **`test_fixture_provenance`:** each generated XYZ's comment carries `seed=20261206`, its
     state, its charge and its generator path; `meta.json` matches; the atom counts are 6 and 21.
   - **`test_key_invariance`:**
     - a random atom permutation (seeded) of each fixture gives the same multiset of keys, and the
       mapped atom sets;
     - swapping the roles of the A/B descriptors gives the same bond key;
     - an angle and a dihedral given reversed give the same key and atoms.
   - **`test_dihedral_pick_is_numbering_independent`** (replan R2; graph only, no geometry). It
     calls the dihedral-pick helper directly on hand-built graphs:
     - **Norbornene,** from cyclopentadiene + ethylene, forming (1, 6) and (4, 7). The smallest
       cycle through (1, 6) is 5 and runs through the CH₂ bridge. The key is
       `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp3_cn4` under 50 seeded permutations.
     - **The DA graph,** whose key is the golden dihedral key under the same permutations.
     - **The helper** is private (`_pick_dihedral`). It takes the R ∪ P and P adjacency, the
       descriptors and (i, j), so it can be tested without geometry.
   - **`test_diff_rejects`:** a shape mismatch, a symbol-count mismatch, NaN, and an identical R/P
     each raise `ValueError`.
   - **`test_hyb_table`:** the table of item 2, including Pd → `sd`, Cl cn0 → `none`, H → `s`.
8. **Exports.** `diff_reactant_product`, `ReactionDiff`, `ActivePrimitive`, `covalent_graph`,
   `hyb_label`, `HYB_LABELS` and `canonical_order`, from `eta_tsopt.library`.
9. **Replan R1: two rules added to slice 01's `library/schema.py`.** Slice 01 is audited; these
   are its only allowed edits, made here. Nothing else in `schema.py` changes.
   - **(a) `canonical_order(tokens: Sequence[str]) -> tuple[str, ...]`.** It returns
     `min(t, t[::-1])` for `t = tuple(tokens)`. It is public and documented as the single
     definition of key orientation.
   - **(b) `parse_key`.** For an angle or dihedral key, it raises `ValueError` naming the kind
     and "not canonical (reversal)" when `tuple(key.split("--")) != canonical_order(...)`.
     - Bond keys are unchanged.
     - The docstring states the rule.
     - The loader and `MotifEntry`'s validator already call `parse_key`, so both inherit it.
   - **(c) The citation rule, TJ's "cited priors".** In `_check_entry_records`, every entry must
     carry at least one `lit` or `mined` record. In the synthetic load, a `synthetic` record
     also counts.
     - **Otherwise** it raises `ValueError` "`<key>`: needs a lit or mined record". This applies
       whatever the value of `approved`.
     - So an `approved`-only entry is refused in both loads.
     - The `MotifTable` docstring states the rule.
   - **The prototype** (`proto/r1/`, PROTOTYPE): patching (a)–(c) in at runtime,
     - slice 01's `test_motif_schema.py` and `test_motif_lookup.py` passed unchanged (108);
     - the auditor's reversed angle was refused;
     - an approved-only entry was refused under both loads and both `approved` values.
10. **Replan R1 tests,** in a new file `tests/unit/test_motif_schema_r1.py`. Slice 01's test
    files are not edited.
    - `test_parse_key_refuses_a_reversed_angle_and_dihedral`:
      - `Cl_term_cn1--C_sp3_cn4--Cl_none_cn0` is refused, and its reverse (the golden angle)
        accepted;
      - a non-palindromic dihedral is refused in one orientation and accepted in the other;
      - the golden DA dihedral is accepted.
    - `test_canonical_order_is_string_order`:
      - `canonical_order(("Pd_sd_cn9", "C_sp3_cn4", "Pd_sd_cn10"))` returns the reverse;
      - an `sp`/`sp3` pair is ordered as strings;
      - a palindrome returns itself.
    - `test_table_refuses_a_reversed_key_and_both_orientations`: a table holding the reversed
      angle fails to construct, so the two orientations can never load as two entries.
    - `test_approved_only_entry_is_refused`: an entry whose only record is `approved` is refused
      by the shipped and the synthetic load, with `approved` False and True.
    - `test_emitted_keys_are_canonical`: every angle and dihedral key `diff_reactant_product`
      emits on the three fixtures equals `"--".join(canonical_order(key.split("--")))`.

## 3. Implementation Plan (Task List)

- [x] Replan R1 first: `schema.py` edits (a)–(c) and `test_motif_schema_r1.py`; then run
  slice 01's two test files and the new one.
- [x] `matcher.py`: graph, descriptors, ring tag, keys (through `canonical_order`), coupled set,
  diff.
- [x] The two generators. Run each once, commit its outputs, and record the printed margins in
  progress.
- [x] Write `tests/unit/test_motif_diff.py`.
- [x] Run the targeted tests, then the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search
  `~` or `~/Documents` in any way that could reach them.
- **Geometry.**
  - **DO NOT** use any third-party or literature geometry. The Pd placements are the rule in
    item 6.
  - **DO NOT** hand-edit a coordinate.
- **The pins.**
  - **DO NOT** change a golden key, a fixture recipe, a margin (0.90 / 1.10) or the 3.5 Å / 4.0 Å
    placements to make a test pass.
  - **Stop and report** to the lead if a set or a key differs from item 7, or a margin fails.
- **Files.**
  - **DO NOT** edit `tests/data/diels_alder/`, `coords/`, `types.py` or any existing `src/`
    module except `library/__init__.py`, and `library/schema.py` for item 9's edits (a)–(c)
    only.
  - **DO NOT** edit slice 01's test files (`test_motif_schema.py`, `test_motif_lookup.py`,
    `conftest.py`). If one fails under item 9, stop and report.
  - **DO NOT** write to `tests/fixtures/`.
  - **DO NOT** let a test run RDKit or a generator.
- **The key format.** **DO NOT** emit `concerted`, and **DO NOT** add a charge field to keys.

## Proof contract

- [ ] The two generators and their outputs are committed. Re-running each reproduces the files
  byte for byte (`git diff --exit-code tests/data/sn2_cl_ch3cl tests/data/pd_phcl`).
- [ ] The three `test_ac2_*` tests pass. Their qa proof records the three `PASSED` lines and the
  three `AC2 …` lines.
- [ ] The margin, provenance, invariance, rejection and hyb tests pass.
- [ ] **Replan R1.** The five `test_motif_schema_r1.py` tests pass, and slice 01's
  `test_motif_schema.py` and `test_motif_lookup.py` pass unedited
  (`git diff --exit-code de00403 -- tests/unit/test_motif_schema.py tests/unit/test_motif_lookup.py`).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.3 F9, F10, F17, F21, Part B;
  - §5.2 (golden keys), §5.3 (fixtures, AC2 sets), §5.12 (the AC2 ids and line).
- **Handoff.** `docs/handoff/v0.5.0.md` §2.1, §3.1, §5 AC2.
- **Code.**
  - `src/eta_tsopt/coords/constants.py` (`COVALENT_FACTOR`, `COVALENT_RADII_ANG`);
  - `src/eta_tsopt/elements.py`;
  - `src/eta_tsopt/types.py` (`InternalPrimitive`);
  - `tests/data/diels_alder/` (the generator style, ADR-0034).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.5.0/proto/p1_fixtures_keys.py`, `.out` and
  `p1_keys.json`. It is a reference recipe, not code to copy.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.1 (01-motif-schema): `parse_key`, used to validate every emitted key. Replan R1
  adds `canonical_order` and two rules to its `schema.py` (item 9).
