---
id: OPR.0.5.0.5
slice: 05-shipped-priors
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (replan R4)"
created: "2026-12-06"
intent: "Make the miner robust for real Transition1x data (replan R3: per-reaction skips, a Z range check, a memory-bounded slope, circular dihedral statistics), ship motif_priors.json with literature entries L1-L5 read from captured sources and every uncited value as a gap, add the mechanical citation check tools/check_priors.py and the shipped-table tests, record the Transition1x licence evidence, and mine the pre-fetched Transition1x in host jobs and merge entries at or above the shipping floor."
depends_on: [OPR.0.5.0.1, OPR.0.5.0.2, OPR.0.5.0.3, OPR.0.5.0.4]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/library/data/**", src/eta_tsopt/library/miner.py, tests/unit/test_motif_miner_r3.py, tests/unit/test_motif_miner_r4.py, tools/check_priors.py, tests/unit/test_shipped_priors.py, research/transition1x-licence.md]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0039, ADR-0040, ADR-0042]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: miner robustness, the shipped cited prior table, the citation check, and the Transition1x mining run

## Intent

Four things, in this order:
- **The miner, made safe for real data** (replan R3, item 0). A bad reaction becomes a
  `SKIPPED` line instead of ending the run. Atomic numbers are range-checked. The slope fit uses
  bounded memory. Dihedral statistics stay correct across ±π.
- **Ship `src/eta_tsopt/library/data/motif_priors.json`:**
  - **literature entries** L1–L5, read from captured sources, each with a `lit` record that can
    be checked against its capture;
  - **every uncited value as a gap.**
- **The checks and the licence record:**
  - `tools/check_priors.py`, the release gate's mechanical citation check;
  - a structural test of the shipped table;
  - `research/transition1x-licence.md`.
- **The mined merge** (TJ's Q1-A). Verify the pre-fetched Transition1x file, mine it with the
  miner in host jobs, and merge the entries at or above the shipping floor.

## 1. The Confidence Mandate

**Score: 9/10.**

**What is known.**
- **TJ's answers are all in, and all are the Rec** (the table below). No TJ row is still open
  for this slice.
- **The captures.** Resolve read L1 (Table 1, XML), L3–L5 (Fig. 4, PNG) and, in R3, L2 (Table 1
  of the PNAS PDF that TJ supplied). Each capture has a sha256 in
  `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md`.
- **The Transition1x file is already on the host.** On TJ's word the advisor pre-fetched it, and
  its MD5 was checked.
- **The R3 rules were prototyped** (mission §2.4 R3, `proto/r3/`; all figures prototype).

**What holds it below 10.**
- **The file's own facts.** Replan R4 pinned them from the builder's layout listing and the
  captured README: the child groups are `reactant`, `transition_state` and `product`, the energy
  dataset is `wB97x_6-31G(d).energy`, and its unit is eV. The listing covers one reaction; any
  other reaction that differs becomes a `read:` skip, and item 7(e)'s 5 % stop rule bounds them.
- **Timing.** The host jobs queue behind higher-priority work.
- **The slope cap is a stated rule.** Above `MAX_SLOPE_SAMPLES`, the fitted slope is an estimate
  of the full Theil-Sen slope. In the prototype the full slope fell inside the capped fit's 95%
  CI in 12 of 12 cases.

**TJ's answers (recorded; this replaces the old "stop on a non-Rec" check).** All are verbatim,
relayed by `advisor-lead@kernel` on rows `qitem-20261206233340-15968910` (Q1–Q5) and
`qitem-20261206233520-acf38453` (F4, F7, the DA source).

| Q | TJ's answer | What it fixes here |
|---|---|---|
| Q1 | "A: ship, credited (Rec)" | Items 7–9: the mined merge ships, and Schreiner et al. are credited. |
| Q2 | "A: literature or mined (Rec)" | `lit` and `mined` records are both citations. |
| Q3 | "A: measure it (Rec)" | Mined slopes are Theil-Sen under the floors (and R3's cap). The page carries the advisor's caveat (item 9). |
| Q4 | "A: you approve, flag shown (Rec)" | Every shipped entry is `approved=False`. TJ approves later. |
| Q5 | "A: both (Rec)" | Slice 04's GFN2 test (Pd(PH₃)₂ + PhCl, 21 atoms) reads this table. |
| F4 | "A: optional, none (Rec)" | Literature bounds are `None`. Mined bounds carry `"rule:min-iqr,max+iqr"`. |
| F7 | "A: facts may ship (Rec)" | L1 ships. Each source's licence goes in provenance and on the page. No text, table or figure is copied. |

TJ also asked for two things. On the Transition1x download (advisor row
`qitem-20261206235159-fbfde469d88613f7`): "Can we download the transition1x now so when that
slice starts it isn't waiting on a download?" On the Diels-Alder source: "I'll drop the PDF".

## Mini-requirements

0. **Miner robustness (replan R3; the first commit of this slice).** Edit
   `src/eta_tsopt/library/miner.py` only. The new tests go in a new
   `tests/unit/test_motif_miner_r3.py`. Slice 03's `tests/unit/test_motif_miner.py` is **not**
   edited and must pass unchanged. Every rule below is a stated rule, like the floors, and it
   goes in the module docstring and in `mine`'s docstring.
   - **R3-C: a coordinate failure is a skip.**
     - **The rule.** In `_mine`, any `CoordinateError` (from `eta_tsopt.errors`) raised by
       `GeodesicInternals(...)`, `build(x_ts)` or `values(x_ts)` skips that triplet. So does a
       non-finite value from `values`.
     - **The reason** is `coordinates: <message>` (or `coordinates: non-finite value`).
     - **Scope.** It applies to both sources. The diff's existing `ValueError` skip keeps its
       reason text unchanged.
     - **`mine`'s docstring** stops listing `CoordinateError` under Raises.
   - **R3-R: a bad HDF5 reaction is a skip (CLI).**
     - **The signature.** `read_t1x_hdf5` gains a keyword `skips: list[tuple[str, str]] | None =
       None`.
     - **With `None`** it raises `ValueError` as audited.
     - **With a list**, a failing reaction appends `(<formula>/<reaction>, "read: <message>")`
       and is not yielded. The failures are:
       - a missing child group or dataset;
       - children that disagree on `atomic_numbers`;
       - an atomic number out of range (R3-Z);
       - `positions[0]` whose shape is not `(len(atomic_numbers), 3)`;
       - a non-finite position or energy.
     - **What still aborts the run.** These are file-level, not per-reaction faults, so the run
       stops on them:
       - an argument error;
       - a file that will not open;
       - no `data` group;
       - h5py missing;
       - any other exception from h5py (for example an `OSError` on a corrupt chunk). The input's
         sha256 was verified, so a read failure means a broken host, not one bad reaction.
     - **The XYZ reader stays strict**, as audited. Its input is the caller's own curated
       directory, where a malformed file is an argument error.
   - **R3-Z: atomic numbers are range-checked.** `_read_child` raises `ValueError("…: atomic
     number <z> out of range 1..<len(ELEMENT_SYMBOLS)>")` for z < 1 or z > len(ELEMENT_SYMBOLS),
     before it maps any symbol. Under R3-R that is a `read:` skip.
   - **R3-S: the slope fit uses bounded memory.**
     - **A new constant:** `MAX_SLOPE_SAMPLES: Final = 2000`, in `__all__`. It is a stated rule,
       not a cited value.
     - **The gate is unchanged:** n ≥ `MIN_SLOPE_SAMPLES`, every sample has an energy, and the
       P90 − P10 spread of ΔE over **all n** is at least `MIN_DE_SPREAD_EH`.
     - **When n ≤ `MAX_SLOPE_SAMPLES`**, the fit is `theilslopes(v, de).slope` exactly as audited.
     - **When n > `MAX_SLOPE_SAMPLES`**, the fit runs on the samples at positions `(i * n) //
       MAX_SLOPE_SAMPLES` for i = 0 … `MAX_SLOPE_SAMPLES` − 1, in the key's sample order (sorted
       triplet id, then the diff's primitive order). Integer arithmetic, no RNG, so it is
       byte-deterministic.
     - **What is unchanged.** The label stays `"theil_sen"`, and the record's `n` stays the full
       count. The median, IQR and bounds use all n.
     - **Prototype** (`proto/r3/r3_slope_cap.out`): scipy's `theilslopes` peaks at +126 MiB at
       n = 2000 and +504 MiB at 4000. Extrapolated, n = 1e5 needs about 300 GiB.
   - **R3-D: dihedral statistics in the largest-gap frame.** This applies to dihedral keys only.
     Bonds and angles are unchanged.
     1. **Sort** the wrapped samples, s₀ ≤ … ≤ sₙ₋₁. The gaps are s_{k+1} − s_k, and the wrap gap
        is s₀ + 2π − sₙ₋₁.
     2. **Pick the largest gap.** The wrap gap wins a tie. Otherwise the first in sorted order
        wins.
     3. **Cut the circle there.** Let `start` be the sample just after the chosen gap. Each
        sample u = v if v ≥ start, else v + 2π.
     4. **Compute the statistics on u**, with the audited calls: median, IQR (linear P75 − P25),
        min, max, and (under R3-S) the slope.
     5. **Return the median to range.** `median_val` = m_u if m_u ≤ π, else m_u − 2π. The same
        shift moves the bounds.
     6. **The bounds:** `min_bound` = max(min_u − IQR + shift, −π) and `max_bound` = min(max_u +
        IQR + shift, π). So a dihedral's bounds lie in **[−π, π]**, just as an angle's are clipped
        to [0, π].
     - **What follows.** When the wrap gap is the largest, the result equals the audited plain
       rule except for the clip. The schema's `min_bound ≤ median_val ≤ max_bound` still holds,
       and it still holds after rounding.
     - **The label stays `"rule:min-iqr,max+iqr"`**: it is the same rule, measured on the
       circle. The page states the frame and the clip.
   - **R3-E: an all-skipped run fails.** If at least one triplet was read and every one was
     skipped, the CLI writes no table, prints `error: every triplet was skipped; check the
     child-group names` to stderr, and returns 1. This catches wrong child names, which would
     otherwise produce an empty table.
   - **The CLI summary.**
     - **The `MINER` line** keeps its shape. `triplets=` counts every reaction read, including
       reader skips. `skipped=` counts reader, diff and coordinate skips together.
     - **Then** come `below_floor=<n>` and the `SKIPPED <id>: <reason>` lines, sorted by id.
   - **The tests** (`tests/unit/test_motif_miner_r3.py`, `no_network`, synthetic data only). They
     may call the private `_statistics` and `_mine`.
     - `test_r3_coordinate_error_is_skipped`: one good triplet and one whose TS has two
       coincident atoms. The good one is mined. The other is `SKIPPED <id>: coordinates: two
       atoms coincide`, and the CLI exits 0.
     - `test_r3_hdf5_reaction_failures_are_skipped`: a test-written HDF5 with one good reaction
       and four bad ones (children disagree on Z; a missing `energy`; Z = 0; a NaN energy). The
       CLI exits 0, prints `triplets=5 skipped=4` and four `read:` lines, and mines the good one.
       With `skips=None`, the reader still raises `ValueError` on the first bad reaction. Z = 0
       raises the out-of-range `ValueError`, never `Og`.
     - `test_r3_all_skipped_exits_1`: every triplet flat. The CLI returns 1, and `--out` is not
       written.
     - `test_r3_slope_cap`:
       - n = 1500: the slope equals the full `theilslopes`.
       - n = 6000: the slope equals `theilslopes` on the strided subset exactly. Two calls give
         identical floats.
       - `tracemalloc`'s peak during the n = 6000 call is under 400 MiB. The uncapped call
         would need about 1.1 GiB.
       - The gate is checked on all n: a set whose subset would pass but whose full spread fails
         gives 0.0 and `"insufficient"`.
     - `test_r3_dihedral_circular`:
       - **A straddling set** (200 samples about π, sd 0.1, seeded): |median| > 3.0, IQR < 0.5,
         and −π ≤ `min_bound` ≤ median ≤ `max_bound` ≤ π.
       - **A set near 0.4:** median, IQR and bounds equal the plain rule.
       - **A set near π that does not cross it:** `max_bound` is clipped to π.
       - **Permutation** of the samples changes nothing.
0a. **The energy dataset name (replan R4; a second commit, after item 0).** The real file names
   its energy dataset `wB97x_6-31G(d).energy`, so the audited `child["energy"]` would make every
   reaction a `read:` skip and the run exit 1 (R3-E). Edit `src/eta_tsopt/library/miner.py` only.
   The tests go in a new `tests/unit/test_motif_miner_r4.py`. Neither `test_motif_miner.py`
   (slice 03) nor `test_motif_miner_r3.py` (item 0) is edited; both must pass unchanged.
   - **R4-N, the rule.**
     - **The reader.** `read_t1x_hdf5` gains a keyword `energy_dataset: str = "energy"`.
       `_read_child` reads `child[energy_dataset][0]` in place of `child["energy"][0]`. A missing
       dataset is the existing R3-R `read:` skip, and its message names the dataset.
     - **The CLI.** The `hdf5` subcommand gains `--energy-dataset NAME`, default `energy`. It is
       passed to the reader as given. Help text: "the energy dataset in each child group
       (default: energy)".
     - **The default keeps slice 03's behaviour.** Slice 03's fixtures and AC1 pass no option, so
       they read `energy` as audited, and both `AC1 …` lines stay byte-identical.
     - **A bad name is an argument error.** An empty name, or one containing `/` (which h5py
       would read as a path), makes the reader raise `ValueError` before it opens the file. The
       CLI prints `error: --energy-dataset must be a non-empty name without '/'` to stderr,
       writes nothing and returns 2, as for `--min-samples`.
     - **The unit.** `energy_unit` is the unit of the named dataset.
     - **Provenance.** The mined record's `command` (argv) carries the option as passed. No
       schema change.
     - **R3-E's message** becomes `error: every triplet was skipped; check the child-group names
       and --energy-dataset`. It still contains the text `test_motif_miner_r3.py` asserts.
     - **Docstrings.** The module docstring, `read_t1x_hdf5`'s layout line and `_read_child`
       name the dataset as `<energy_dataset>`, default `energy`.
   - **What R4 does not change.**
     - **`positions` and `atomic_numbers`** carry those names in the real file, as in slice 03's
       fixtures, so they get no option. The real `positions` is `(1, n, 3)`, so `positions[0]` is
       `(n, 3)`, which R3-R already checks against `len(atomic_numbers)`.
     - **Not read:** each child's `hash` and `wB97x_6-31G(d).forces`, and the datasets that sit
       beside the three child groups at reaction level (`atomic_numbers`, `positions`,
       `wB97x_6-31G(d).energy`, `wB97x_6-31G(d).forces`). The reader indexes the three named
       child groups only, so they are ignored as audited.
   - **The tests** (`tests/unit/test_motif_miner_r4.py`, `no_network`, synthetic data only; they
     may import helpers from slice 03's and item 0's test modules).
     - `test_r4_real_layout`: a test-written HDF5 in the observed layout. Each reaction group holds
       the four reaction-level datasets and three child groups `reactant`, `transition_state` and
       `product`. Each child holds `atomic_numbers (m,)` int32, `hash ()` int64, `positions
       (1, m, 3)`, `wB97x_6-31G(d).energy (1,)` in eV and `wB97x_6-31G(d).forces (1, m, 3)`. Use
       at least two reactions.
       - With `energy_dataset="wB97x_6-31G(d).energy"`, the reader yields triplets equal (ids,
         symbols, positions, energies) to those it yields with the default from the same
         reactions written in slice 03's layout (`energy`).
       - The CLI with `--energy-dataset 'wB97x_6-31G(d).energy'` exits 0 with `skipped=0`.
     - `test_r4_default_name_on_real_layout`: the same file with no option. Every reaction is a
       `read:` skip naming `'energy'`, the CLI returns 1, `--out` is not written, and stderr holds
       R4's R3-E message.
     - `test_r4_bad_energy_dataset_name`: `""` and `"a/b"`. The reader raises `ValueError`. The
       CLI returns 2, prints the R4 error and does not write `--out`.
     - `test_r4_default_is_energy`: `inspect.signature(read_t1x_hdf5)` gives `energy_dataset` the
       default `"energy"`.
1. **Read the sources yourself** from `~/.hacf/ts-hacf/sources/v0.5.0/`. Never take a number
   from the mission, the draft or this file.
   - **Check** each capture's sha256 against `CAPTURE.md`.
   - **Read L1** from `kubelka2017_PMC5330660.xml`: Table 1 (table-wrap `tbl1`), the row whose
     first cell is `A–Cl (TS)`, the column headed `CH3Cl`. The footnote names the level of theory.
   - **View** `vermeeren2018_Fig4_HTML.png`: row `Pd(PH3)2`, column `C–Cl`. Read the three bond
     labels (C–Cl, Pd–Cl, Pd–C) and the caption's level from `vermeeren2018_PMC6048108.xml`.
   - **Read L2** from `black2012_pnas.pdf`, by eye (open it, or `pdftotext -layout` it to scratch
     outside the repo):
     - **The value:** Table 1, row R1 at T = 298 K, column "C─C distance at saddle point (Å)".
     - **The level:** the Methods sentence on the optimisation of the stationary points.
     - **The symmetry:** the sentence that R1–6's saddle points are symmetrical.
   - **Record** in progress what you read, each with its file and sha256.
2. **L2 is captured (replan R3).** TJ supplied the PDF, and resolve captured it on 2026-12-07
   (`CAPTURE.md`, "Captured later").
   - **No fetch.** The three web routes are gone.
   - **Where the PDF stays.** It lives only in `~/.hacf/ts-hacf/sources/v0.5.0/` and in TJ's
     `~/PROJECTS/eta-tsopt-refs/`, never in the repository.
   - **The fallback.** If its sha256 no longer matches `CAPTURE.md`, or the table does not print
     the value at the locator, L2 is a gap. The reason names the missing value: "Black et al.
     2012 Table 1 R1 C─C distance not readable from the capture".
3. **The literature entries** (F7-A, F4-A).
   - **The fields:** `sample_count` 1, `iqr_val` 0.0, `min_bound` and `max_bound` `None`,
     `hammond_slope` 0.0, `approved` false, `empirical_k_eff` `None`.
   - **The `lit` record:** slice 01's fields, `json.dumps(record, sort_keys=True)`, with
     `retrieved` the capture date from `CAPTURE.md`.
   - **The entries** (the values are the ones you read in item 1):
     - **L1:** two entries, `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` and
       `C_sp3_cn4--forming:acyclic--Cl_none_cn0`, both from Kubelka Table 1:
       - `read_from: table_text`, `licence: "CC-BY-NC-ND"`;
       - `locator: "Table 1, row A–Cl (TS), column CH3Cl"`;
       - `note: "symmetric TS: both C–Cl equal"`.
     - **L2:** `C_sp2_cn3--forming:ring6--C_sp2_cn3`, from Black et al. Table 1:
       - `doi: "10.1073/pnas.1209316109"`, `url: "https://doi.org/10.1073/pnas.1209316109"`;
       - `capture: "black2012_pnas.pdf"`, its sha256, `retrieved: "2026-12-07"`;
       - `read_from: table_text`;
       - `locator: "Table 1, row R1 (298 K), column C─C distance at saddle point (Å)"`;
       - `theory`: the level as the Methods state it;
       - `licence: "none stated (PNAS; one numeric fact, F7-A)"`;
       - `note: "symmetric TS: both forming C─C equal; butadiene + ethylene"`.

       The DA fixture (`tests/data/diels_alder/`, C₆H₁₀) is that reaction.
     - **L3:** `C_sp2_cn3--breaking:ring3--Cl_term_cn1`. **L4:**
       `Cl_term_cn1--forming:ring3--Pd_sd_cn2`. **L5:** `C_sp2_cn3--forming:ring3--Pd_sd_cn2`.
       All three come from Vermeeren Fig. 4:
       - `read_from: figure_image`, `licence: "CC-BY-4.0"`;
       - `locator: "Fig. 4, row Pd(PH3)2, column C–Cl, label <C–Cl|Pd–Cl|Pd–C>"`.
   - **The keys** are the golden keys, and `diff_reactant_product` must emit each on the slice 02
     fixtures. A test asserts it.
4. **The gaps.** In the table's `gaps`, each `{"key", "kind", "reason"}`:
   - the SN2 angle `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1`: "no cited angle; Kubelka prints none";
   - the DA dihedral `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3`: "no cited dihedral";
   - the Pd + CH₃Cl breaking key `C_sp3_cn4--breaking:ring3--Cl_term_cn1`: "no verified source";
   - L2 only under item 2's fallback.

   Each `reason` is written as a sentence a reader of the page understands.
   - **What a gap is (R4).** A gap is a key that ships **no** value. So the table's keys and the
     gap keys are always disjoint. An entry that loses on precedence is not a gap: its key still
     ships a value (item 7(f)).
   - **A mined entry may fill a gap (R4).** If the merge ships a mined entry whose key is one of
     the gaps above, that gap is removed (Q2-A: a `mined` record is a citation). With Transition1x
     (H, C, N and O only) this can happen only to the DA dihedral; the Cl and Pd keys cannot be
     mined.
5. **`tools/check_priors.py`** (stdlib only; `mypy --strict` clean, since `tools` is in mypy's
   files).
   - **The command:** `python -I tools/check_priors.py --table <json> --sources <dir> [--mined
     <dir>]`.
   - **It loads** the table with `MotifTable.load(..., allow_synthetic=False)`. Failure exits 1
     with the error.
   - **Per entry (replan R1):** the entry carries at least one `lit` or `mined` record, else
     `FAIL:uncited`. Since slice 02 the load already refuses such a table, and the tool exits 1
     on that. The tool also checks it per entry, so the gate does not rest on the load alone.
   - **Per entry, per record:**
     - **`lit`:** `<sources>/<capture>` exists and its sha256 equals the record's.
       - **`table_text` from an `.xml` capture:**
         - parse the XML with `xml.etree.ElementTree`;
         - find the `table-wrap` whose label matches the locator's "Table n";
         - flatten its rows to cell texts (tags stripped, whitespace collapsed);
         - find the row whose first cell equals the locator's row name, and the column whose
           header cell equals the locator's column name;
         - assert that the cell's text equals `quote`.
       - **`table_text` from any other capture (R3: L2's PDF)** and **`figure_image`:** print
         `CHECK-BY-EYE <capture> <locator> <quote>`; the check is `by-eye`. The tool is stdlib
         only and does not parse PDFs. The sha256 check still applies.
     - **`mined`:** `<mined>/motif_priors_t1x.json` exists, its sha256 equals the one recorded in
       `<mined>/RUN.md` (line `output_sha256: <hex>`), and the entry's numeric fields equal that
       file's entry for the key.
     - **`synthetic`** in a shipped table: FAIL.
     - **`approved`:** print `APPROVED key=<k> by=<by> commit=<commit>` and pass. The load already
       requires the record to sit on an `approved=True` entry. A seat never writes one.
   - **Output:**
     - **Per entry:** `PRIOR key=<k> scheme=<s> check=<pass|by-eye|FAIL:<why>>`.
     - **Then:** `PRIORS entries=<n> lit=<a> mined=<b> by_eye=<e> gaps=<g> failures=<f>`.
     - **The exit:** 0 iff failures = 0. Without `--mined` and with no mined entries it passes;
       with mined entries and no `--mined` it fails.
6. **`tests/unit/test_shipped_priors.py`** (`no_network`; it reads no `~/.hacf` path).
   - **`test_shipped_table_provenance`:**
     - the shipped file loads with the shipped load;
     - every entry has ≥ 1 `lit` or `mined` record, and none is `synthetic`;
     - every entry is `approved=False` at v0.5.0 (Q4-A: TJ approves later, in a commit he gives
       the word for, which updates this assertion);
     - every `lit` entry has `sample_count` 1 and bounds `None`;
     - every mined entry has `sample_count ≥ MIN_SHIPPED_MINED_SAMPLES`;
     - every mined dihedral's bounds lie in [−π, π] (R3-D);
     - every key passes `parse_key`;
     - the table and gap keys are disjoint (R4: this stays the rule; item 7(f) never writes a
       shadowed key to `gaps`);
     - each of item 4's angle, dihedral and Pd + CH₃Cl keys is either a gap or the key of a
       mined entry (R4: a mined entry may fill a gap);
     - dump → load → dump is byte-identical with the committed file.
   - **`test_shipped_keys_match_fixtures`:** each `lit` key is emitted by `diff_reactant_product`
     on its fixture: SN2 for L1, DA for L2 (unless item 2's fallback made it a gap), and Pd for
     L3–L5.
   - **`test_check_priors_tool`:** `check_priors.main([...])` is run on a `tmp_path` copy:
     - a synthetic capture XML containing a tiny Table 1 gives `pass`;
     - a changed quote gives `FAIL`;
     - a changed byte in the capture gives `FAIL` (sha);
     - a `figure_image` record gives `by-eye`;
     - **R3:** a `table_text` record whose capture is a non-XML file (a few bytes named `x.pdf`)
       gives `by-eye`, and a changed byte in it gives `FAIL` (sha);
     - a mined record without `--mined` gives `FAIL`;
     - **replan R1:**
       - a table holding an `approved`-only entry makes the tool exit 1;
       - its per-entry check, called directly on such an entry, returns `FAIL:uncited`.
7. **The Transition1x run (Q1-A, Q2-A; host jobs).** Every job is `python3
   /home/tjmustard/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job <name> -- …`.
   - **The paths** are outside the repo: data `~/.hacf/ts-hacf/data/transition1x/`, output
     `~/.hacf/ts-hacf/mined/v0.5.0/`.
   - **(a) Verify the pre-fetched file** in one host job, `ts-v050-t1x-verify`. The file is
     pre-fetched on TJ's word, which overrides "no download outside this slice's host job" for
     the download step only.
     - **Check:** the size is 6623929000, `md5sum` is `faab0413cf6b042b6d50e6272dea9a8c`, and
       `sha256sum` is `6a20f8a3f49c50d462270d10d4c44ca102e788072e2096a91d70b5a0f598b629`.
     - **Download only if the file is missing or a check fails:** `curl -L --fail -o
       Transition1x.h5.part https://ndownloader.figshare.com/files/36035789`, check the size and
       MD5, then rename. If it still fails, delete the file and stop.
     - **Write to `RUN.md`:**
       - `input_md5: <hex>` and `input_sha256: <hex>`;
       - `download: pre-fetched by advisor-lead@kernel, 12-06 23:51Z, MD5 verified`, or this
         job's own download line.
   - **(b) Read the layout** in one host job, `ts-v050-t1x-layout`. A short `uv run python` with
     h5py prints:
     - the top groups;
     - for the first formula and reaction under `data`: its members, the child groups' datasets
       and their shapes, and `attrs`.

     Copy the output to `RUN.md`. **Pin the three child names** from that listing.
     - **"Children" means child groups (R4; the lead's ruling).** The reaction group's members
       that are `h5py.Group`s are its children. Datasets beside them at reaction level do not
       count and are not read.
     - **Stop and report** if there are not exactly three child groups recognisable as reactant,
       transition state and product.
     - **Done (R4).** The job ran (exit 0) and its listing is in `RUN.md`. The reaction
       `C2H2N2O/rxn2091` has seven members: the datasets `atomic_numbers`, `positions`,
       `wB97x_6-31G(d).energy` and `wB97x_6-31G(d).forces`, and exactly three child groups.
       **Pinned:** `reactant`, `transition_state`, `product`. Each child holds `atomic_numbers
       (m,)`, `hash ()`, `positions (1, m, 3)`, `wB97x_6-31G(d).energy (1,)` and
       `wB97x_6-31G(d).forces (1, m, 3)`.
     - **No re-run (R4).** The old "first three energies" line printed nothing, because it looked
       for `energy`. It is dropped, not repaired: the unit comes from item 7(c) and never from
       magnitudes, so the energies decide nothing here.
   - **(c) The energy unit.**
     - **Look for a citable statement** of the unit: the paper (captured), the Figshare
       description (captured JSON), or the repository README (fetch it, capture it with sha256,
       and read it; never its code).
     - **If found,** pass `--energy-unit` and cite it in `RUN.md`.
     - **If not,** mine with a placeholder unit, but drop every slope to 0.0 with `slope:
       "insufficient"` and record "unit not stated by the source" in `RUN.md` and on the page.
       Never infer a unit from magnitudes, or from the dataset name's suffix.
     - **Found (R4): `--energy-unit eV`.**
       - **The source.** `t1x_loader_README.md` in the sources folder: the Transition1x
         repository's README, from
         `https://gitlab.com/api/v4/projects/matschreiner%2FTransition1x/repository/files/README.md/raw?ref=HEAD`,
         retrieved 2026-12-07, sha256
         `7a42aa9a7e6aefb1241d9f3525c79049eac57d35759264cdeee34b9a6ae857a4` (`CAPTURE.md`).
       - **The quote** (verbatim): "wB97x_6-31G(d).energy:             total energy of molecule in
         eV." It also states: "positions: list of x, y, z coordinates of all atoms in the
         molecule in Å."
       - **The link between README and file.** The README describes the per-molecule dictionary
         its loader returns. That dictionary's key `wB97x_6-31G(d).energy` is the same string as
         the HDF5 dataset the miner reads (item 7(b)), so the statement covers that dataset. This
         link is the citation. Do not read the loader code to strengthen it.
       - **Nothing else states it.** The paper, the Figshare JSON and every HDF5 `attrs` (root,
         reaction group, child groups, datasets; all `{}`) state no unit.
       - **The fallback.** If the README's sha256 no longer matches `CAPTURE.md`, the "If not"
         rule above applies.
   - **(d) The positions unit.** Accept Å only if the median reactant C–H distance (pairs bonded
     by the 1.30 rule) is within [1.0, 1.2]. Otherwise stop and report.
     - **Done (R4).** Host job `ts-v050-t1x-posunit` exit 0: 10073 reactions, 0 unreadable,
       64172 C–H pairs, median 1.0945 Å (min 1.0672, max 1.1178). Å is accepted, and the README
       states Å too.
   - **(e) Mine** in one host job, `ts-v050-t1x-mine`, with `--ram-mb 8192`, after items 0 and 0a
     are committed:
     ```sh
     python3 /home/tjmustard/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v050-t1x-mine --ram-mb 8192 -- uv run --frozen python -m eta_tsopt.library hdf5 ~/.hacf/ts-hacf/data/transition1x/Transition1x.h5 --reactant-group reactant --ts-group transition_state --product-group product --energy-dataset 'wB97x_6-31G(d).energy' --energy-unit eV --dataset-doi 10.6084/m9.figshare.19614657.v4 --paper-doi 10.1038/s41597-022-01870-w --licence MIT --theory "wB97x/6-31G(d)" --ts-kind ci_neb_image --min-samples 10 --out ~/.hacf/ts-hacf/mined/v0.5.0/motif_priors_t1x.json
     ```
     - **The quotes matter.** `(` and `)` are shell syntax, so the dataset name is single-quoted.
     - **The reservation (R4): 8192 MiB.** The CLI holds every triplet in memory (about 10⁴
       reactions of three small H/C/N/O geometries: tens of MiB) and the per-key samples. The
       largest single allocation is one capped `theilslopes` call, about 126 MiB at n = 2000
       (R3-S, `proto/r3/r3_slope_cap.out`); keys are fitted one at a time. 8192 MiB is a ceiling
       with a wide margin, not a measurement. If the job is killed for memory, stop and report;
       do not raise the reservation on your own.
     - **Record in `RUN.md`:**
       - the `MINER …` line, `below_floor=` and `output_sha256:`;
       - the `SKIPPED` lines, tallied by reason class (`read:`, `coordinates:`, diff), with the
         first three of each class quoted.
     - **Stop and report before (f)** if skipped > 5 % of `triplets=`, or if the run exits 1
       (R3-E).
   - **(f) Merge.**
     - Copy every entry with `sample_count ≥ 10` into the shipped table, unchanged.
     - **On a key that also has a literature entry:** the mined entry wins iff `sample_count ≥
       MIN_SLOPE_SAMPLES` (30), else the literature one does.
     - **The loser (R4).** It is dropped from the shipped table and is **not** written to `gaps`,
       because its key still ships a value and the table and gap keys stay disjoint (item 6).
       - `RUN.md` gets one line per loser, sorted by key: `SHADOWED key=<k> shipped=<lit|mined>
         dropped=<lit|mined> mined_n=<n>`, then `shadowed=<count>`. A dropped literature entry's
         line also names its capture and locator.
       - Progress lists the same lines for the verdict page (item 9).
     - **A mined entry on a gap key (R4).** It ships, and that gap is removed (item 4). `RUN.md`
       gets `FILLED key=<k> mined_n=<n>` per such key, then `filled=<count>`.
     - **Below-floor keys** are not listed one by one, in `gaps` or elsewhere. Record their count
       in `RUN.md`.
   - **The record.** `RUN.md` also records the host job names, exit codes, wall times and the
     queueing note.
8. **`research/transition1x-licence.md`** (F20) quotes:
   - the DataCite `rightsList`;
   - Figshare's empty `license`;
   - the paper's licence sentence;
   - the finding that the loader repository has no licence.

   Each comes with its URL, retrieval date and capture sha256 from `CAPTURE.md`. The file states
   that the loader code is not used or copied.
9. **The README and the page.** Add nothing to the README beyond what the release scribe owns.
   Record in progress the lines the verdict page must carry:
   - **Credit:** Schreiner et al. (Q1-A).
   - **Licences:** every source's licence, including L2's "none stated (PNAS)" under F7-A.
   - **The Q3 caveat, verbatim:** "the slope was measured on small H/C/N/O molecules and may not
     transfer to Pd or other metals."
   - **The R3 rules in a sentence each:**
     - slopes above 2000 samples are fitted on a stated, strided subsample;
     - dihedral statistics are taken on the circle (largest-gap frame), with bounds clipped to
       [−π, π];
     - skipped reactions are counted, with their reasons.
   - **R4:**
     - the energy unit, eV, with its source (the Transition1x README capture) and the note that
       the README describes the loader's dictionary key of the same name as the dataset;
     - each `SHADOWED` and `FILLED` line from item 7(f), or "none".

## 3. Implementation Plan (Task List)

- [x] Item 0: the R3 miner rules and `test_motif_miner_r3.py`. Run the oracle (slice 03's miner
  tests pass unedited) and commit.
- [x] Read and record the captured values (item 1), including L2 from the PDF (item 2).
- [x] Write `data/motif_priors.json` (literature entries and gaps).
- [x] Write `tools/check_priors.py`, `tests/unit/test_shipped_priors.py` and
  `research/transition1x-licence.md`.
- [x] Run the oracle, then `check_priors.py` on the literature table, then commit that state.
- [x] Item 0a (R4): `--energy-dataset` and `test_motif_miner_r4.py`. Run the oracle (slice 03's
  and item 0's miner tests pass unedited, AC1's two lines byte-identical) and commit.
- [x] Run host jobs (a)–(e) ((a), (b) and (d) are already done and recorded), merge (f), re-run
  the checks, and commit.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search
  `~` or `~/Documents` in any way that could reach them.
- **Values.**
  - **DO NOT** type a value from memory, the mission, the draft or this file. Every shipped number
    is read by you from a capture, or produced by the miner.
  - **DO NOT** ship L2 unless its capture's sha256 matches and you read the value yourself.
- **Captures and the loader.**
  - **DO NOT** commit, push or copy into the repository any capture (article XML, figure, PDF,
    HDF5). They stay in `~/.hacf/` (and TJ's `~/PROJECTS/eta-tsopt-refs/`).
  - **DO NOT** read or copy the Transition1x loader code.
- **Approval.** **DO NOT** set `approved=True` or write an `approved` record. That is TJ's.
- **Uncited numbers.** **DO NOT** ship literature bounds (F4-A) or any other uncited number.
- **The host jobs.**
  - **DO NOT** re-download Transition1x unless (a)'s check fails, and never into the repo.
  - **DO NOT** run the full mining pass, or anything that reads the whole 6.6 GB file, outside a
    host job.
  - **DO NOT** guess the child-group names or the energy unit.
- **Files.**
  - **DO NOT** edit `src/` outside `library/data/` and `library/miner.py`. The check tool goes
    in `tools/`.
  - **DO NOT** edit slice 03's `tests/unit/test_motif_miner.py`.
  - **DO NOT** change `library/schema.py`: R3 needs no schema change.

## Proof contract

- [ ] **Item 0.** `tests/unit/test_motif_miner_r3.py` passes, with its five `PASSED` lines, and
  `tests/unit/test_motif_miner.py` passes unedited.
- [ ] **Item 0a (R4).** `tests/unit/test_motif_miner_r4.py` passes, with its four `PASSED`
  lines. `test_motif_miner.py` and `test_motif_miner_r3.py` pass unedited, and AC1's two
  `AC1 …` lines are byte-identical to slice 03's.
- [ ] `data/motif_priors.json` is committed. `tests/unit/test_shipped_priors.py` passes, and its
  `test_shipped_table_provenance` `PASSED` line is the qa proof.
- [ ] `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json
  --sources ~/.hacf/ts-hacf/sources/v0.5.0 --mined ~/.hacf/ts-hacf/mined/v0.5.0` exits 0. Its
  `PRIORS …` line is in the proof, with each `CHECK-BY-EYE` line (L2 and L3–L5).
- [ ] **The audit** views `vermeeren2018_Fig4_HTML.png` and Table 1 of `black2012_pnas.pdf`, and
  records that the four by-eye values match.
- [ ] Progress records the values read in item 1, each with its sha256.
- [ ] `RUN.md` holds:
  - the MD5 and sha256, and the pre-fetch line;
  - the layout listing and the pinned names;
  - the energy-unit source (or "not stated");
  - the `MINER` summary, the skip tally and the output sha256;
  - the `SHADOWED` and `FILLED` lines with their counts (R4), and `below_floor=`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.2 (every row), §2.3 F1, F4, F5, F7, F12, F18, F20;
  - **§2.4 R3 and R4**;
  - §5.6 (the miner, its R3 rules, the Transition1x run);
  - §5.7 (records, captures, gaps, the tool, precedence);
  - §5.12 (gate step 1).
- **Prototypes.** `~/.hacf/ts-hacf/drafts/release-0.5.0/proto/r3/`: `r3_slope_cap`,
  `r3_circular` and `r3_failures`, each `.py` and `.out`. PROTOTYPE.
- **Sources.** `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md` and the files it lists.
- **TJ's go.** `~/.hacf/ts-hacf/inputs/v0.5.0/tj-go.md`.
- **Code.** Slices 01–03: `schema.py`, `matcher.py`, `miner.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.1, OPR.0.5.0.2, OPR.0.5.0.3, OPR.0.5.0.4: the schema and its shipped load, the golden keys on the fixtures, the miner CLI it amends (item 0), and the GFN2 test that reads the shipped table.
