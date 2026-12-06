---
id: OPR.0.5.0.5
slice: 05-shipped-priors
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Ship motif_priors.json with literature entries read from captured sources (L1, L3-L5, L2 only if captured) and every uncited value as a gap, add the mechanical citation check tools/check_priors.py and the shipped-table tests, record the Transition1x licence evidence, and on TJ's Q1-A mine Transition1x in host jobs below eta and merge entries at or above the shipping floor."
depends_on: [OPR.0.5.0.1, OPR.0.5.0.2, OPR.0.5.0.3, OPR.0.5.0.4]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/library/data/**", tools/check_priors.py, tests/unit/test_shipped_priors.py, research/transition1x-licence.md]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0039, ADR-0040, ADR-0042]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: the shipped cited prior table, the citation check, and the Transition1x mining run

## Intent

Ship `src/eta_tsopt/library/data/motif_priors.json`:
- **Literature entries** read from captured sources (L1, L3–L5, and L2 only if this build captures
  it), each with a `lit` record that is checkable from the capture.
- **Every uncited value is a gap.**
- **The checks:** `tools/check_priors.py`, the mechanical citation check of the release gate, and a
  structural shipped-table test.
- **The licence record:** `research/transition1x-licence.md`.
- **The mined merge,** on TJ's Q1-A: download Transition1x in a host job below eta, mine it with
  slice 03's CLI, and merge the entries at or above the shipping floor.

## 1. The Confidence Mandate

**Score: 9/10.** It is scored on the Recs. This is the only slice that depends on TJ's open rows. Each
non-recommended answer changes this slice only:
- **Q1-B or Q1-C:** drop items 6–7 (no download, no mined merge).
- **Q2-B:** drop items 6–7. **Q2-C:** no `lit` entries, and L1 and L3–L5 become gaps.
- **F4-B:** literature bounds are median ± 0.2 (Å or rad), labelled `"bounds": "rule:±0.2"` in
  the `lit` record. **F4-C:** no bounds on any entry.
- **F7-B:** L1 becomes a gap.
- **Q3-B or Q3-C:** the mined slopes follow the replanned slice 03.

**What is known.** Resolve re-read L1 (Table 1 XML) and L3–L5 (Fig. 4 PNG) from captures with
sha256 (`~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md`). L2 could not be fetched.

**What holds it below 10.**
- The open rows above.
- The Transition1x child-group names and energy unit are unknown until the file is read
  (items 6–7 have stop rules).
- **Timing.** The host job waits on Q1 and runs below eta.

**Before you build:** check the answers. Read each of the seven rows in mission §2.2 (`rig queue
show <id>`). If any is answered with a non-Rec letter, stop and hand the row back to the lead for
a replan. Do not build the Rec over an answered non-Rec.

## Mini-requirements

1. **Read the sources yourself** from `~/.hacf/ts-hacf/sources/v0.5.0/`. Never take a number from
   the mission, the draft or this file.
   - **Check** each capture's sha256 against `CAPTURE.md`.
   - **Read L1** from `kubelka2017_PMC5330660.xml`: Table 1 (table-wrap `tbl1`), the row whose
     first cell is `A–Cl (TS)`, the column headed `CH3Cl`. The footnote names the level of theory.
   - **View** `vermeeren2018_Fig4_HTML.png`: row `Pd(PH3)2`, column `C–Cl`. Read the three bond
     labels (C–Cl, Pd–Cl, Pd–C) and the caption's level from `vermeeren2018_PMC6048108.xml`.
   - **Record** in progress what you read, each with its file and sha256.
2. **L2, captured or a gap.**
   - **The routes.** Try each once, with `curl -sS -A "eta-tsopt-build/0.5"`:
     - (a) `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3420159/fullTextXML`;
     - (b) `https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?verb=GetRecord&identifier=oai:pubmedcentral.nih.gov:3420159&metadataPrefix=pmc`;
     - (c) `https://www.pnas.org/doi/pdf/10.1073/pnas.1209316109`.
   - **If one returns Table 1:**
     - save it to the sources folder, and append its URL, sha256 and what you read to
       `CAPTURE.md`;
     - read the value of R1 at 298 K, "C─C distance at saddle point (Å)", yourself;
     - enter L2 as key `C_sp2_cn3--forming:ring6--C_sp2_cn3`, with `read_from: table_text` (or
       `figure_image` if it is a figure).
   - **If none does:** add a gap `{"key": "C_sp2_cn3--forming:ring6--C_sp2_cn3", "kind": "bond",
     "reason": "source not retrievable (Black et al. 2012, DOI 10.1073/pnas.1209316109)"}`.
   - **Record** each route's HTTP status in progress.
3. **The literature entries, on the Recs** (F7-A, F4-A).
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
     - **L3:** `C_sp2_cn3--breaking:ring3--Cl_term_cn1`. **L4:**
       `Cl_term_cn1--forming:ring3--Pd_sd_cn2`. **L5:** `C_sp2_cn3--forming:ring3--Pd_sd_cn2`.
       All three from Vermeeren Fig. 4:
       - `read_from: figure_image`, `licence: "CC-BY-4.0"`;
       - `locator: "Fig. 4, row Pd(PH3)2, column C–Cl, label <C–Cl|Pd–Cl|Pd–C>"`.
   - **The keys** are the golden keys, and `diff_reactant_product` must emit each on the slice 02
     fixtures. A test asserts it.
4. **The gaps.** In the table's `gaps`, each `{"key", "kind", "reason"}`:
   - the SN2 angle `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1`: "no cited angle; Kubelka prints none";
   - the DA dihedral `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3`: "no cited dihedral";
   - the Pd + CH₃Cl breaking key `C_sp3_cn4--breaking:ring3--Cl_term_cn1`: "no verified source";
   - L2, unless captured;
   - every mined key below the floor (item 7).

   Each `reason` is written as a sentence a reader of the page understands.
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
       - For `table_text`: parse the XML with `xml.etree.ElementTree`, find the `table-wrap`
         whose label matches the locator's "Table n", flatten its rows to cell texts (tags
         stripped, whitespace collapsed), find the row whose first cell equals the locator's row
         name and the column whose header cell equals the locator's column name, and assert that
         the cell's text equals `quote`.
       - For `figure_image`: print `CHECK-BY-EYE <capture> <locator> <quote>`; the check is
         `by-eye`.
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
     - every key passes `parse_key`;
     - the table and gap keys are disjoint;
     - the gaps include the angle, dihedral and Pd + CH₃Cl keys of item 4;
     - dump → load → dump is byte-identical with the committed file.
   - **`test_shipped_keys_match_fixtures`:** each `lit` key is emitted by `diff_reactant_product`
     on its fixture (SN2 for L1, DA for L2 if present, Pd for L3–L5).
   - **`test_check_priors_tool`:** `check_priors.main([...])` is run on a `tmp_path` copy:
     - a synthetic capture XML containing a tiny Table 1 gives `pass`;
     - a changed quote gives `FAIL`;
     - a changed byte in the capture gives `FAIL` (sha);
     - a `figure_image` record gives `by-eye`;
     - a mined record without `--mined` gives `FAIL`;
     - **replan R1:**
       - a table holding an `approved`-only entry makes the tool exit 1;
       - its per-entry check, called directly on such an entry, returns `FAIL:uncited`.
7. **The Transition1x run (Q1-A, Q2-A; host job below eta).** Start only after TJ's Q1 answer is A
   (§1, "Before you build"). Otherwise leave items 6–7 out, say so in progress, and the mined count is 0.
   - **The paths** are outside the repo: data `~/.hacf/ts-hacf/data/transition1x/`, output
     `~/.hacf/ts-hacf/mined/v0.5.0/`.
   - **(a) Download.** One host job, `ts-v050-t1x-download`:
     - `curl -L --fail -o Transition1x.h5 https://ndownloader.figshare.com/files/36035789`;
     - check the size is 6623929000 and `md5sum` is `faab0413cf6b042b6d50e6272dea9a8c`; if not,
       delete the file and stop;
     - then `sha256sum`, written to `RUN.md` as `input_sha256: <hex>`.
   - **(b) Read the layout.** One host job, `ts-v050-t1x-layout`, with a short `uv run python`
     using h5py. It prints the top groups, then for the first formula and reaction under `data`:
     the child-group names, the datasets and their shapes, `attrs`, and the first three energies
     of each child. Copy the output to `RUN.md`.
     - **Pin the three child names** from that listing.
     - **Stop and report** if there are not exactly three children recognisable as reactant,
       transition state and product.
   - **(c) The energy unit.**
     - **Look for a citable statement** of the unit: the paper (captured), the Figshare
       description (captured JSON), or the repository README (fetch it, capture it with sha256,
       and read it; never its code).
     - **If found,** pass `--energy-unit` and cite it in `RUN.md`.
     - **If not,** mine with a placeholder unit, but drop every slope to 0.0 with `slope:
       "insufficient"` and record "unit not stated by the source" in `RUN.md` and on the page.
       Never infer a unit from magnitudes.
   - **(d) The positions unit.** Accept Å only if the median reactant C–H distance (pairs bonded
     by the 1.30 rule) is within [1.0, 1.2]. Otherwise stop and report.
   - **(e) Mine.** One host job, `ts-v050-t1x-mine`:
     ```sh
     python -m eta_tsopt.library.miner hdf5 <file> --reactant-group <r> --ts-group <ts> --product-group <p> --energy-unit <u> --dataset-doi 10.6084/m9.figshare.19614657.v4 --paper-doi 10.1038/s41597-022-01870-w --licence MIT --theory "wB97x/6-31G(d)" --ts-kind ci_neb_image --min-samples 10 --out ~/.hacf/ts-hacf/mined/v0.5.0/motif_priors_t1x.json
     ```
     Record its `MINER …` summary and `output_sha256:` in `RUN.md`.
   - **(f) Merge.**
     - Copy every entry with `sample_count ≥ 10` into the shipped table, unchanged.
     - **On a key that also has a literature entry:** the mined entry wins iff `sample_count ≥
       MIN_SLOPE_SAMPLES` (30), else the literature one does. The loser goes in `gaps` with
       reason `shadowed by <scheme>`.
     - **Below-floor keys** are not listed one by one. Record their count in `RUN.md`.
   - **The record.** `RUN.md` also records the host job names, exit codes, wall times and the
     eta-priority note.
8. **`research/transition1x-licence.md`** (F20) quotes:
   - the DataCite `rightsList`;
   - Figshare's empty `license`;
   - the paper's licence sentence;
   - the finding that the loader repository has no licence.

   Each with its URL, retrieval date and capture sha256 from `CAPTURE.md`. It states that the
   loader code is not used or copied.
9. **The README and the NOTICE.** Add nothing beyond what the release scribe owns. The page
   credits Schreiner et al. (Q1-A) and lists every source's licence.

## 3. Implementation Plan (Task List)

- [ ] Check TJ's seven rows (§1, "Before you build"). Stop on any non-Rec answer.
- [ ] Read and record the captured values (item 1). Try L2's routes (item 2).
- [ ] Write `data/motif_priors.json` (literature entries and gaps).
- [ ] Write `tools/check_priors.py`, `tests/unit/test_shipped_priors.py` and
  `research/transition1x-licence.md`.
- [ ] Run the oracle, then `check_priors.py` on the literature table, then commit that state.
- [ ] On Q1-A: run host jobs (a)–(e), merge (f), re-run the checks, and commit.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search
  `~` or `~/Documents` in any way that could reach them.
- **Values.**
  - **DO NOT** type a value from memory, the mission, the draft or this file. Every shipped number
    is read by you from a capture, or produced by the miner.
  - **DO NOT** ship L2 unless you captured and read it.
- **Captures and the loader.**
  - **DO NOT** commit any capture (article XML, figure, PDF, HDF5). They stay in `~/.hacf/`.
  - **DO NOT** read or copy the Transition1x loader code.
- **Approval.** **DO NOT** set `approved=True` or write an `approved` record. That is TJ's.
- **Uncited numbers.** **DO NOT** ship literature bounds (F4-A) or any other uncited number.
- **The host jobs.**
  - **DO NOT** download Transition1x before TJ's Q1 is answered A, outside a host job, or into
    the repo.
  - **DO NOT** run the full mining pass outside a host job.
  - **DO NOT** guess the child-group names or the energy unit.
- **Files.** **DO NOT** edit `src/` outside `library/data/`. The check tool goes in `tools/`.

## Proof contract

- [ ] `data/motif_priors.json` is committed. `tests/unit/test_shipped_priors.py` passes, and its
  `test_shipped_table_provenance` `PASSED` line is the qa proof.
- [ ] `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json
  --sources ~/.hacf/ts-hacf/sources/v0.5.0 [--mined ~/.hacf/ts-hacf/mined/v0.5.0]` exits 0. Its
  `PRIORS …` line is in the proof, with each `CHECK-BY-EYE` line.
- [ ] **The audit** views `vermeeren2018_Fig4_HTML.png` and records that the three values match.
- [ ] Progress records L2's route outcomes, and the values read in item 1 with their sha256.
- [ ] **On Q1-A:** `RUN.md` holds the MD5 and sha256, the layout listing, the pinned names, the
  energy-unit source (or "not stated"), the `MINER` summary and the output sha256.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.2 (every row); §2.3 F1, F4, F5, F7, F12, F18, F20;
  - §5.6 (the Transition1x run), §5.7 (records, captures, gaps, the tool, precedence), §5.12
    (gate step 1).
- **Sources.** `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md` and the files it lists.
- **TJ's go.** `~/.hacf/ts-hacf/inputs/v0.5.0/tj-go.md`.
- **Code.** Slices 01–03: `schema.py`, `matcher.py`, `miner.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.1, OPR.0.5.0.2, OPR.0.5.0.3, OPR.0.5.0.4: the schema and its shipped load, the golden keys on the fixtures, the miner CLI, and the GFN2 test that reads the shipped table.
