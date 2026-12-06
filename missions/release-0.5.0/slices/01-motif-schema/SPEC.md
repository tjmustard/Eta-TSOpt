---
id: OPR.0.5.0.1
slice: 01-motif-schema
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Create src/eta_tsopt/library/schema.py with MotifEntry (TJ's schema, optional bounds), JSON-object provenance records (lit, mined, approved, synthetic), the motif key parser, a byte-deterministic MotifTable with shipped vs synthetic loads, and lookup over TJ's three fallback levels with ambiguity, theory and the approved flag, plus the no_network test fixture."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/__init__.py, src/eta_tsopt/library/schema.py, tests/unit/conftest.py, tests/unit/test_motif_schema.py, tests/unit/test_motif_lookup.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0036, ADR-0037, ADR-0039]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: the motif schema, provenance records, MotifTable and lookup

## Intent

Create `src/eta_tsopt/library/` with `schema.py`:
- `MotifEntry`, TJ's handoff §2.2, with optional bounds;
- the provenance records (`lit`, `mined`, `approved`, `synthetic`), each a JSON object string;
- the key grammar parser;
- `MotifTable` (deterministic load and dump, shipped vs synthetic loads);
- `lookup` with TJ's three fallback levels and the `approved` flag.

Also add the `no_network` test fixture.

## 1. The Confidence Mandate

**Score: 9/10.**
- **Pure data code.** No numerics beyond comparisons. Every rule is pinned in the mission's
  §5.1, §5.2, §5.4 and §5.7, and repeated below.
- **What holds it below 10.** Q4 is OPEN, and this slice is written on its Rec A:
  - **Q4-B** flips `require_approved`'s default to `True` here;
  - **Q4-C** removes the field.

  F4 is OPEN too. The bounds are `float | None` under every answer, so F4 does not touch this
  slice.

## Mini-requirements

1. **`src/eta_tsopt/library/__init__.py`.** It exports `MotifEntry`, `MotifTable`,
   `LookupResult`, `TABLE_SCHEMA`, `PROVENANCE_SCHEMES`, `LOOKUP_LEVELS`,
   `MIN_SHIPPED_MINED_SAMPLES`, `parse_key`, `ParsedKey` and `parse_provenance`. Later slices add
   their names.
2. **`MotifEntry`** (pydantic v2; `model_config = ConfigDict(extra="forbid", frozen=True)`).
   - **The fields:**
     - `motif_key: str`;
     - `primitive_kind: Literal["bond", "angle", "dihedral"]`;
     - `median_val: float`;
     - `iqr_val: float`;
     - `min_bound: float | None = None` and `max_bound: float | None = None`;
     - `empirical_k_eff: float | None = None`;
     - `hammond_slope: float = 0.0`;
     - `sample_count: int`;
     - `approved: bool = False`;
     - `provenance: list[str]`.
   - **The checks,** each raising pydantic `ValidationError`:
     - every float is finite;
     - `iqr_val ≥ 0`;
     - `sample_count ≥ 1`;
     - `provenance` is non-empty;
     - `min_bound ≤ median_val ≤ max_bound` for each bound that is set;
     - `parse_key(motif_key).kind == primitive_kind`;
     - every provenance string parses (item 4).
   - **Units** (docstring): Å for bonds; radians for angles and dihedrals; `hammond_slope` in Å/Eh
     or rad/Eh.
3. **The key grammar** (`parse_key(key) -> ParsedKey`, frozen; `ValueError` on any other form).
   - **The descriptor** regex: `^([A-Z][a-z]?)_(s|sd|none|term|sp|sp2|sp3)_cn(\d+)$`.
   - **Bond:** `"{A}--{action}:{ring}--{B}"`.
     - `action` is one of `forming`, `breaking` or `concerted`.
     - `ring` is one of `acyclic`, `ring3`, `ring4`, `ring5`, `ring6` or `ring7plus`.
     - A ≤ B as strings, else `ValueError` (not canonical).
   - **Angle:** three descriptors joined by `--`. **Dihedral:** four.
   - **`ParsedKey`:** `kind`, `descriptors` (tuple of (elem, hyb, cn)), `action` (bond, else
     `None`), `ring` (bond, else `None`).
   - **Two helpers:**
     - `ParsedKey.without_ring()`: a bond key with ring replaced by `*`, the level-2 form;
     - `ParsedKey.element_cn()`: descriptors reduced to `{elem}_cn{cn}`, keeping the action and
       dropping the ring. This is the level-3 form, for every kind.
4. **`parse_provenance(s: str) -> dict[str, object]`.** `json.loads`; it must be a JSON object
   with `scheme` in `PROVENANCE_SCHEMES = ("lit", "mined", "approved", "synthetic")`. Required
   fields per scheme (all strings unless stated):
   - **`lit`:** `doi` matching `^10\.\d{4,9}/\S+$`, `url` (`https://` prefix), `locator`,
     `read_from` (`table_text` or `figure_image`), `quote`, `unit` (`angstrom` or `degree`),
     `theory`, `licence`, `capture`, `sha256` (64 lowercase hex), `retrieved` (`YYYY-MM-DD`).
     `note` is optional.
   - **`mined`:** `dataset_doi`, `paper_doi`, `licence`, `sha256` (64 hex), `miner`, `command`
     (a list of str), `n` (int ≥ 1), `ts_kind`, `theory`, `bounds`, and `slope` (`theil_sen` or
     `insufficient`).
   - **`approved`:** `by` (exactly `"TJ"`), `commit` (40 lowercase hex), `row` (starts `qitem-`).
   - **`synthetic`:** `note`.
   - **Anything else** (a missing or unknown field, a wrong type) raises `ValueError` naming the
     field. Each docstring says a record is serialised with `json.dumps(record, sort_keys=True)`
     (F19).
5. **`MotifTable`** (immutable).
   - **Construction:** `MotifTable(entries, gaps=(), *, allow_synthetic=False)`.
   - **Reading and writing:** `MotifTable.load(path, *, allow_synthetic=False)` and
     `table.dump(path)`.
   - **Accessors:** `entries` (tuple sorted by key), `gaps` (tuple of `{"key", "kind", "reason"}`
     dicts sorted by `(key, reason)`), and `get(key)`.
   - **The file** is `{"schema": TABLE_SCHEMA, "entries": [...], "gaps": [...]}`.
     - `TABLE_SCHEMA = "eta_tsopt.motif_priors/1"`; a different schema raises `ValueError`.
     - `dump` writes `json.dumps(obj, sort_keys=True, indent=1) + "\n"`, with UTF-8 and LF line
       endings.
     - `load(dump(t))` equals `t`, and dump → load → dump is byte-identical.
   - **The shipped load** (`allow_synthetic=False`) raises `ValueError` on:
     - a duplicate key;
     - a `synthetic` record;
     - `approved=True` without an `approved` record;
     - a `mined` record with `n != sample_count`;
     - a `mined` entry with `sample_count < MIN_SHIPPED_MINED_SAMPLES = 10` (a stated rule, F12);
     - a `lit` entry whose `median_val` differs from `quote` by more than 1e-9 after unit
       conversion (`degree` → radians);
     - a `lit` entry with `sample_count != 1` or `iqr_val != 0.0`;
     - a `lit` entry with a bound that is not `None` (F4-A).
   - **The synthetic load** (`allow_synthetic=True`) accepts `synthetic` records and skips the
     shipping floor. Every other check applies. A miner's output is loaded this way, and only
     slice 05's shipped table uses the shipped load.
6. **`lookup(key, *, max_level=3, require_approved=False) -> LookupResult`** (a `MotifTable`
   method; `max_level` ∈ `LOOKUP_LEVELS = (1, 2, 3)`, else `ValueError`).
   - **Level 1:** the exact key.
   - **Level 2 (bonds only):** the entries whose `without_ring()` equals the query's.
   - **Level 3:** the entries whose `element_cn()` equals the query's, of the same kind.
   - **Each level:**
     - with `require_approved`, only `approved` entries count;
     - exactly one match is a hit;
     - more than one is `ambiguous`: record `(level, sorted candidate keys)`, take none, and go
       on to the next level;
     - none goes on to the next level.
   - **`LookupResult`** (frozen dataclass): `query_key`, `level` (int or `None`), `entry`
     (`MotifEntry | None`), `theory` (the first record's `theory`, else `None`), `approved`
     (bool), `ambiguous` (tuple).
   - **It never builds or averages a value.** A miss has `level=None` and `entry=None`.
7. **The `no_network` fixture** (`tests/unit/conftest.py`). It patches `socket.socket.connect` and
   `socket.create_connection` to raise `RuntimeError("network disabled in unit tests")`. It is
   **not** autouse. Every v0.5.0 test module sets `pytestmark = pytest.mark.usefixtures("no_network")`.
   The existing session hook stays unchanged.
8. **Tests** (`tests/unit/test_motif_schema.py`, `tests/unit/test_motif_lookup.py`; both use
   `no_network`):
   - **Round trip.** A `MotifEntry` round-trips through JSON; a table round-trips byte for byte;
     key order is sorted on dump however the entries were given.
   - **Parsers.** Each rejection in items 2–5 is tested. `parse_key` accepts the eight golden keys
     of the mission's §5.2, written out literally in the test:
     - `C_sp3_cn4--forming:acyclic--Cl_none_cn0`;
     - `C_sp3_cn4--breaking:acyclic--Cl_term_cn1`;
     - `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1`;
     - `C_sp2_cn3--forming:ring6--C_sp2_cn3`;
     - `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3`;
     - `Cl_term_cn1--forming:ring3--Pd_sd_cn2`;
     - `C_sp2_cn3--forming:ring3--Pd_sd_cn2`;
     - `C_sp2_cn3--breaking:ring3--Cl_term_cn1`.
     It rejects `Cl_term_cn1--breaking:acyclic--C_sp3_cn4` (not canonical).
   - **Lookup** (a synthetic table built in the test; **F3**):
     - with entry `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` only, the query
       `C_sp3_cn4--breaking:ring3--Cl_term_cn1` hits it at level 2, and is a miss at
       `max_level=1`;
     - two entries differing only in ring give `ambiguous` at level 2 (and at level 3), and a miss;
     - a forming query never hits a breaking entry at any level;
     - `require_approved=True` skips an unapproved entry;
     - `theory` is returned from a `lit` record;
     - **the level-3 pin:** for every bond query in a table, level 3 finds nothing that level 2
       missed, because hyb is a function of (element, cn). The test checks it over the eight
       golden keys.
   - **`no_network`:** a test using it gets `RuntimeError` from `socket.create_connection`.

## 3. Implementation Plan (Task List)

- [x] `library/__init__.py` and `schema.py`: the key parser, the provenance parser, `MotifEntry`,
  `MotifTable` and lookup.
- [x] Add the `no_network` fixture to `tests/unit/conftest.py`.
- [x] Write the two test modules.
- [x] Run the targeted tests, then the oracle once.

## 4. The Negative Space (Constraints)

- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis code,
    `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`.
  - **DO NOT** search `~` or `~/Documents` in any way that could reach them.
- **Values.**
  - **DO NOT** create `data/motif_priors.json` or any real prior value. That is slice 05's.
  - **DO NOT** let `lookup` interpolate, average or default a value.
- **Files.**
  - **DO NOT** edit `types.py`, `coords/`, `opt/`, `probe/`, `scan/`, `calculators/`,
    `pyproject.toml` or `tools/`.
  - **DO NOT** make `no_network` autouse.
- **Approval.** **DO NOT** set `approved=True` anywhere except inside a test-built synthetic table
  that also carries an `approved` record.

## Proof contract

- [ ] `tests/unit/test_motif_schema.py` and `tests/unit/test_motif_lookup.py` pass.
- [ ] The F3 level-2 test and the level-3 pin pass. Their test ids go in the qa proof.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`:
  - §2.2 Q4, F4; §2.3 F3, F9, F12, F15, F18, F19, Part B;
  - §5.1, §5.2, §5.4, §5.7 (the `lit` and `mined` fields).
- **Handoff.** `docs/handoff/v0.5.0.md` §2.2 (the schema), §3.2 (the fallback order).
- **Code.** `src/eta_tsopt/types.py` (the pydantic style), `tests/unit/conftest.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- None (the first slice).
