---
id: OPR.0.5.0.3
slice: 03-motif-miner
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add miner.py and its CLI: deterministic MotifEntry statistics (median, IQR, rule bounds, Theil-Sen slope under stated floors) with mined provenance from XYZ triplets and from a Transition1x-layout HDF5 read from the data group only, statistics and provenance only, plus h5py in the dev group and the mining extra, proven by AC1."
depends_on: [OPR.0.5.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/__init__.py, src/eta_tsopt/library/miner.py, src/eta_tsopt/library/__main__.py, pyproject.toml, uv.lock, tests/unit/test_motif_miner.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0002, ADR-0012, ADR-0040]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: the deterministic motif miner (AC1)

## Intent

Add `src/eta_tsopt/library/miner.py` and its CLI. They mine `MotifEntry` statistics from:
- a directory of R/TS/P XYZ triplets;
- a Transition1x-layout HDF5, reading the `data` group only.

The output is byte-deterministic and holds statistics and provenance only. Also add h5py to the
`dev` group and the `mining` extra.

## 1. The Confidence Mandate

**Score: 9/10.**
- **What is known.**
  - The layout is from the Transition1x paper's Data Records and Fig. 2, captured in
    `~/.hacf/ts-hacf/sources/v0.5.0/` (`CAPTURE.md`).
  - Its child-group names and energy unit are **not** printed there, so they are required
    arguments here, not defaults. Slice 05 observes them on the real file.
  - Determinism needs nothing but sorted iteration and rounding.
- **What holds it below 10.**
  - **Q3 is OPEN** (the slope rule, on its Rec A):
    - Q3-B changes the slope rule in this slice;
    - Q3-C removes the slope fit.
  - h5py must be resolvable for `uv lock`. A build-time download of a BSD-3 wheel is expected.

## Mini-requirements

1. **h5py (F13).**
   - **`pyproject.toml`:**
     - add `[project.optional-dependencies] mining = ["h5py>=3.10"]`;
     - add `"h5py>=3.10"` to `[dependency-groups] dev`;
     - then `uv lock`.
   - **The licence gate.** `tools/licence_gate.py --profile dev` must pass with h5py in it.
     h5py's PyPI `license_expression` is `BSD-3-Clause`. Run the gate and record the h5py line.
   - **`miner.py` imports h5py lazily,** inside the HDF5 reader. A missing h5py raises
     `ImportError("the HDF5 reader needs h5py: pip install 'eta-tsopt[mining]'")`. Nothing else
     in `eta_tsopt` imports h5py.
2. **Triplet sources.**
   - **`read_xyz_triplets(directory) -> list[Triplet]`.** Files `<id>_R.xyz`, `<id>_TS.xyz` and
     `<id>_P.xyz`, with the ids taken from `sorted()` names.
     - **`ValueError`** on an id missing one of the three, or on symbols that differ across them.
     - **Energy.** An optional comment token `energy_eh=<float>`, present on all three or none,
       gives E_R, E_TS and E_P in Eh.
   - **`read_t1x_hdf5(path, *, reactant, transition_state, product, energy_unit) -> Iterator[Triplet]`.**
     - The three child-group names and `energy_unit` (`"eV"` or `"Eh"`) are **required, with no
       defaults**.
     - It walks only `f["data"]`, never `train`, `val` or `test`. It goes formula then reaction,
       each in `sorted()` order.
     - **Per reaction:** symbols from `atomic_numbers` via `eta_tsopt.elements`;
       `positions[0]` in Å and `energy[0]` from each child; eV is converted with `HARTREE_EV`.
     - **The docstring** says the paper's `hash` dataset is not used, and why: a product reused as
       another reaction's reactant is a different reaction (F6).
   - **`Triplet`** (frozen): `id`, `symbols`, `x_r`, `x_ts`, `x_p`, and `e_r`, `e_ts`, `e_p`
     (each a float or `None`).
3. **Mining: `mine(triplets, *, source_meta) -> MotifTable`.**
   - **Per triplet:**
     - `diff_reactant_product(symbols, x_r, x_p)` (slice 02). A `ValueError` adds the triplet to
       a `skipped` list (id and reason), which is returned in the run summary, not in the table.
     - Read each active primitive's value at TS: `GeodesicInternals(symbols,
       [p.primitive for p in actives]).values(x_ts)[:k]`, after `build(x_ts)`. Dihedrals are
       wrapped to (−π, π].
     - ΔE = E_P − E_R if both are present.
   - **Per key,** over all its samples, with the triplets in sorted order and each key's samples in
     triplet order:
     - `median_val`: `np.median`;
     - `iqr_val`: `np.percentile(v, 75, method="linear") − np.percentile(v, 25, method="linear")`;
     - `sample_count = n`;
     - `min_bound = min(v) − iqr` and `max_bound = max(v) + iqr`, clipped to [0, π] for angles.
       This is the stated rule `"rule:min-iqr,max+iqr"` (F4).
     - `hammond_slope` (Q3-A): `scipy.stats.theilslopes(v, de).slope` iff n ≥
       `MIN_SLOPE_SAMPLES = 30` and every sample has a ΔE and `np.percentile(de, 90) −
       np.percentile(de, 10) ≥ MIN_DE_SPREAD_EH = 0.01`. Otherwise 0.0, recorded as
       `slope: "insufficient"`.
     - `approved=False`, `empirical_k_eff=None`.
     - `provenance`: one `mined` record (slice 01's fields) from `source_meta`: `dataset_doi`,
       `paper_doi`, `licence`, `sha256`, `command`, `ts_kind` and `theory`, plus `miner =
       f"eta_tsopt {eta_tsopt.__version__}"`, `n`, `bounds` and `slope`.
   - **Every float** is rounded with `round(x, FLOAT_DECIMALS)`, `FLOAT_DECIMALS = 6`.
   - **No sets** are iterated into output.
   - **The result** is always built with `allow_synthetic=True` and `gaps=()`. A miner output is
     not the shipped table; slice 05 applies the shipped load to what it ships.
4. **The CLI** (`python -m eta_tsopt.library.miner`, `argparse`):
   - **Subcommands:** `xyz <dir>` and `hdf5 <file> --reactant-group <name> --ts-group <name>
     --product-group <name> --energy-unit {eV,Eh}`.
   - **Common flags:** `--out <json>` (required), `--dataset-doi`, `--paper-doi`, `--licence`,
     `--theory`, `--ts-kind` (each required; `synthetic` is allowed), and `--min-samples N`
     (default 1; slice 05 passes 10).
   - **`sha256`.** For `hdf5`, of the file, streamed in 1 MiB blocks. For `xyz`, of the
     concatenated bytes of the sorted triplet files.
   - **`command`** is `["python", "-m", "eta_tsopt.library.miner", *sys.argv[1:]]`.
   - **Output.**
     - It writes the table with `MotifTable.dump`.
     - It prints one summary line, `MINER source=<xyz|hdf5> triplets=<n> skipped=<s> keys=<k>
       sha256=<…>`, plus each skip reason.
     - It exits 0, or 2 on argument errors.
   - **The floor.** Entries with `n < --min-samples` are left out and listed in the summary as
     `below_floor=<count>`.
5. **Tests** (`tests/unit/test_motif_miner.py`, `pytestmark = pytest.mark.usefixtures("no_network")`;
   everything under `tmp_path`).
   - **The synthetic triplets.** Built in the test from the committed SN2 fixture
     (`tests/data/sn2_cl_ch3cl/`): TS images are made by placing the reacting Cl atoms
     symmetrically at seeded distances. Use ≥ 3 ids, with energies on some.
   - **`test_ac1_miner_xyz_triplets_deterministic`:**
     - write ≥ 3 triplets, run the CLI twice (in-process via its `main(argv)`), and the two
       output files are byte-identical;
     - the keys equal the SN2 golden bond keys (plus the angle key);
     - median and IQR equal hand-computed `np.percentile` values;
     - **geometry-free (F12):** every entry's fields are exactly the schema's, with only scalars
       or `None` except `provenance`, a list of str. No key anywhere in the JSON (recursively) is
       one of `positions`, `coordinates`, `coords`, `xyz` or `geometry`, and no list value holds a
       number;
     - print `AC1 source=xyz triplets=<n> keys=<k> identical=True geometry_free=True`.
   - **`test_ac1_miner_t1x_layout_hdf5_data_only`:**
     - write an HDF5 with h5py: `data/<formula>/<rxn_k>/{reactant,ts,product}/` holding
       `positions (1,m,3)`, `energy (1,)` and `atomic_numbers (m,)` for ≥ 3 reactions, under two
       formulas;
     - `train`, `val` and `test` hold `h5py.SoftLink`s to some of those reaction groups, so each
       reaction appears in `data` and one split;
     - run twice: byte-identical; `sample_count` per key equals the count over `data` only; the
       reaction count is printed;
     - the child names are passed explicitly. They are test names, not claims about Transition1x;
     - energies are in eV and converted;
     - print `AC1 source=hdf5 reactions=<r> counted=<r> split_links=3 identical=True geometry_free=True`.
   - **`test_slope_rule`:**
     - 30 synthetic samples with an exact linear relation give the fitted slope to 1e-6;
     - 29 samples, or a ΔE spread < 0.01 Eh, give 0.0 and `slope == "insufficient"`.
   - **`test_bounds_rule`:** the bounds equal min − IQR and max + IQR; angles are clipped.
   - **`test_skips`:** a triplet with no bond change is skipped with its reason and does not
     abort.
   - **`test_h5py_missing`:** with `sys.modules["h5py"] = None` (monkeypatched), the HDF5 reader
     raises the `ImportError` above.
6. **Exports.** `mine`, `read_xyz_triplets`, `read_t1x_hdf5`, `Triplet`, `MIN_SLOPE_SAMPLES`,
   `MIN_DE_SPREAD_EH` and `FLOAT_DECIMALS`.

## 3. Implementation Plan (Task List)

- [x] `pyproject.toml` (the extra and the dev group), `uv lock`, the dev licence gate.
- [x] `miner.py`: readers, `mine`, the CLI.
- [x] Write `tests/unit/test_motif_miner.py`.
- [x] Run the targeted tests, then the oracle, then `tools/licence_gate.py --profile dev`.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search
  `~` or `~/Documents` in any way that could reach them.
- **Transition1x.**
  - **DO NOT** read, copy or vendor the Transition1x loader code (gitlab, unlicensed).
  - **DO NOT** download Transition1x, or touch the network. That is slice 05's host job.
  - **DO NOT** give the child-group names or `energy_unit` a default.
  - **DO NOT** read `train`, `val` or `test`.
- **Output.** **DO NOT** write a coordinate, a per-sample value or a list of numbers to the
  output (F12).
- **Files.**
  - **DO NOT** edit `tools/licence_gate.py`, `coords/`, `opt/`, `probe/` or `types.py`.
  - **DO NOT** import h5py at module import time.
  - **DO NOT** write outside `tmp_path` in tests.
- **Dependencies.** **DO NOT** add any dependency other than h5py.

## Proof contract

- [ ] The two `test_ac1_*` tests pass. Their qa proof records the two `PASSED` lines and the two
  `AC1 …` lines.
- [ ] The slope, bounds, skip and h5py-missing tests pass.
- [ ] `.venv/bin/python -I tools/licence_gate.py --profile dev` exits 0, with h5py listed as
  BSD-3-Clause (or a mapped BSD id).
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.2 Q1, Q3; §2.3 F4, F6, F12, F13, F15;
  - §5.6 (the miner), §5.12 (the AC1 ids and lines).
- **Handoff.** `docs/handoff/v0.5.0.md` §1, §4, §5 AC1.
- **Sources.** `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md`, which holds the Transition1x layout
  as captured.
- **Code.** Slice 01 (`schema.py`), slice 02 (`matcher.py`), `src/eta_tsopt/coords/geodesic.py`,
  `src/eta_tsopt/units.py`, `src/eta_tsopt/elements.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.2 (02-motif-diff): `diff_reactant_product` and the keys; the SN2 fixture for the synthetic triplets.
- OPR.0.5.0.1 (through 02): `MotifEntry`, `MotifTable`, the `mined` record.
