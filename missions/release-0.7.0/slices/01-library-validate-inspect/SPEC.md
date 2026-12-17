---
id: OPR.0.7.0.1
slice: 01-library-validate-inspect
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add library/tools.py with validate_library (every entry of both tables checked through the existing validators, findings collected not raised, counts by the one-per-key class rules reported against the handoff targets without asserting them) and inspect_reaction_priors (diff primitives looked up at the seeding level by default, each row labelled with level and seeding eligibility, matching cores with fit and eligibility, no calculator, no write), proven by test_library_tools.py."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/tools.py, src/eta_tsopt/library/__init__.py, tests/unit/test_library_tools.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: [ADR-0059, ADR-0060, ADR-0037, ADR-0052]
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Library tools: validate_library and inspect_reaction_priors

## Intent

Add `src/eta_tsopt/library/tools.py` with `validate_library` (every entry of both shipped tables checked through the existing validators, findings collected rather than raised, counts by the one-per-key class rules of item 8 reported against the handoff's targets without asserting them; AC1 asserts them in slice 17) and `inspect_reaction_priors` (the R/P diff's primitives looked up at the router's seeding level by default, each row labelled with its level and seeding eligibility, matching cores with their fit and eligibility, no calculator call, no file written), exported from `library/__init__.py` and proven by `tests/unit/test_library_tools.py`.

Mission `release-0.7.0` §5.3, §5.4; findings F7, F13, F15, F17, F19, F26 (mission §2.3). No shipped data, no audited file changes.

**Replan R1 (2026-12-07):** item 2 adds the `comparisons` shape to the raise list (F13, F29); item 8 states the F26 count rules (classify by context, one per key, a floor per scheme, `comparisons` and gaps never counted); the shipped-table test pins counts by class and producing version, never exact totals that later panels change (resolve's hold finding). `comparisons` rows and the `computed` scheme are validated by slice 11, not here.

## 1. The Confidence Mandate

**Score: 9/10.**
- Every check reuses an existing validator, read at `5c833e9`: `MotifEntry`, `parse_key`, `parse_provenance` (`library/schema.py`), `CoreTemplate3D`, `parse_core_record` (`library/cores.py`), `MotifTable.lookup` (never invents a value; a miss has `level=None`), `match_core` (`library/projection.py`), `diff_reactant_product` (`library/matcher.py`).
- The raise list and finding kinds are closed (below), so nothing is left to judgement.
- Below 10: the exact place where each existing loader stops at the first fault must be read by the builder; the per-entry parse replicates the table-level checks of `MotifTable.__init__` / `CoreTable` (duplicates, gap collisions) rather than calling the loaders.

## Mini-requirements

1. **`validate_library(motif_path=None, cores_path=None) -> LibraryReport`.** `None` means the shipped package file, read through `importlib.resources`; nothing is ever written.
2. **The raise list (F13), and nothing else raises:** an unreadable file (`FileNotFoundError`/`OSError` propagate); `ValueError` for: not valid JSON; a `schema` tag other than `eta_tsopt.motif_priors/1` or `eta_tsopt.conserved_cores/1`; a top level that is not an object; `entries` (motifs) or `templates` (cores), or `gaps`, missing or not a list; a `comparisons` key present (motifs) whose value is not a list. An absent `comparisons` is normal (every table today). This slice does not validate the rows inside `comparisons`; slice 11 does.
3. **Findings.** `Finding(table: "motifs"|"cores", item: str, kind: str, detail: str)`, frozen. `kind` is one of exactly: `not_object`, `schema`, `key`, `kind_mismatch`, `bounds`, `provenance`, `uncited`, `approved_without_record`, `record_without_approved`, `smarts`, `atom_overlap`, `duplicate`, `gap_collision`. A pydantic `ValidationError` is caught by name and becomes `schema`.
4. **Per `MotifEntry`:** `MotifEntry.model_validate` (`schema`); `parse_key` (`key`); the key's kind equals `primitive_kind` (`kind_mismatch`); where both bounds are set, strict `min_bound < median_val < max_bound` (`bounds`; else the row is `bounds=n/a`, not a finding); every provenance string parses (`provenance`); at least one citing record, today `lit` or `mined` (`uncited`; `synthetic` is not citing in a validate of the shipped files, and `allow_synthetic=True` is a keyword for tests); `approved=True` needs an `approved` record and an `approved` record needs `approved=True`.
5. **Per `CoreTemplate3D`:** `CoreTemplate3D.model_validate` (`schema`; it already compiles the SMARTS: an RDKit failure reported there is `smarts` when the message names the SMARTS); `Chem.MolFromSmarts(core_smarts) is not None` checked directly too (`smarts`); no two `core_coords` rows closer than `CORE_ATOM_MIN_SEP_ANG = 0.5` Å (`atom_overlap`, detail names the two indices and the distance); approval as item 4.
6. **Table level:** a repeated motif key or template id (`duplicate`); a gap key equal to an entry key, or a gap template id equal to a template id (`gap_collision`).
7. **`CORE_ATOM_MIN_SEP_ANG: Final = 0.5`** with the docstring "a stated rule, not a cited value: detects duplicated or coincident atoms, not steric clashes (F19); the same number as `projection.CLASH_MIN_ANG`".
8. **Counts (F26)**, by `parse_key` descriptors (never string splitting, so `Cl` is not `C`), **one per entry key** (rows of `comparisons` and gaps never count):
   - `organic` = entries with no key context (`getattr(parsed, "context", None) is None`, so this slice needs no change when slice 07 adds `ParsedKey.context`) whose every descriptor element is in {C, H, N, O} and `sample_count >= 10`;
   - `organometallic` = entries with a key context **or** any descriptor element outside {C, H, N, O}, and `sample_count >= SCHEME_FLOORS[<scheme of the first citing record>]`, with `SCHEME_FLOORS: Final = {"mined": 10, "computed": 3, "lit": 1}` (a stated rule: the mined floor `MIN_SHIPPED_MINED_SAMPLES`, the computed floor of mission §5.1, one cited value; `"computed"` is unused until slice 11);
   - `organometallic_bonds` = the `organometallic` entries whose kind is `bond` (reported beside, F26);
   - `cores` = templates whose `core_symbols` hold a transition metal (`matcher._TRANSITION_Z` via `ATOMIC_NUMBERS`); `families` = the number of distinct families among them, a template's family being its transition metal (`Pt` and `Ir` both map to `Pt/Ir`). An organic template (the DA core) counts in neither.
9. **`HANDOFF_TARGETS`** = `{"organic": 150, "organometallic": 40, "cores": 15, "families": 5}`; `targets_met` compares counts `>=` targets. Reported only; `ok` does not depend on it.
10. **Categories (F17):** organic bond rows counted by sorted element pair and action, plus organic angle and dihedral counts; dihedral rows are labelled `ring dihedral (size not in key)`.
11. **`LibraryReport`** (frozen dataclass): `findings: tuple[Finding, ...]`, `counts: Mapping[str, int]`, `categories: Mapping[str, int]`, `targets: Mapping[str, int]`, `targets_met: Mapping[str, bool]`, `ok: bool` (no findings), `lines(*, categories: bool = False) -> list[str]`: one `VALIDATE finding <table> <item> <kind> <detail>` per finding (detail on one line), then `VALIDATE counts organic=<n> organometallic=<m> organometallic_bonds=<b> cores=<c> families=<f>`, `VALIDATE targets organic=<met|unmet> organometallic=… cores=… families=…`, and with `categories=True` one `VALIDATE category <name>=<n>` per category, sorted.
12. **`inspect_reaction_priors(reactant, product, *, motif_path=None, cores_path=None, delta_e_rxn_eh=None, max_level=1) -> PriorReport`.** `reactant`/`product` are `Molecule`s or XYZ paths; a different element sequence or atom count is `ValueError`; `max_level` not in `LOOKUP_LEVELS` is `ValueError`. Default `max_level=1` matches `seed_tier15`'s `max_fallback_level=1` (F7).
13. **Per primitive** of `diff_reactant_product` (bonds, angles, dihedrals, diff order): `PriorRow(kind, atoms, key, level: int | None, seeding: bool (level == 1), median_val, iqr_val, min_bound, max_bound, sample_count, slope: float | Literal["insufficient"], shifted: float | None, scheme: str | None, theory: str | None)`. `slope` is `"insufficient"` when the entry's citing record states it (a `mined` record's slope rule, or a `computed` one's `slope` once slice 07 adds it), never `0.0` (F15). `shifted` = `median + slope · ΔE` clipped to the bounds when `delta_e_rxn_eh` is given and the slope is numeric (seed.py's A6b), the median when the slope is insufficient, `None` without ΔE. `scheme` and `theory` come from the first citing record. A miss has `level=None` and every value `None`.
14. **Cores:** for each shipped template (or `cores_path`'s), `match_core(symbols, R, template, required_bonds=<diff forming ∪ breaking>)` (ADR-0052), giving `CoreRow(template_id, n_matches, fit_rmsd, eligible, reason)` with the router's rule: `no_match`, `truncated`, `fit_rmsd` (`> CORE_FIT_RMSD_MAX_ANG`), `active_mismatch`, or eligible.
15. **No calculator call, no file write.** A test wraps `open` / `Path.write_text` / `Path.write_bytes` and fails on any write, and passes no calculator anywhere.
16. **`PriorReport.lines()`:** `PRIOR <kind> <i-j[-k[-l]]> <key> level=<n|miss> seeding=<True|False> median=<v|-> iqr=<v|-> n=<n|-> slope=<v|insufficient|-> scheme=<s|-> theory=<t|->` and `CORE <id> n_matches=<m> fit_rmsd=<f> eligible=<b> reason=<r>`; floats with 6 decimals.
17. **Exports:** `validate_library`, `inspect_reaction_priors`, `LibraryReport`, `PriorReport`, `Finding`, `HANDOFF_TARGETS`, `SCHEME_FLOORS`, `CORE_ATOM_MIN_SEP_ANG` added to `library/__init__.py`'s `__all__`.

## 3. Implementation Plan (Task List)

- [x] Read `schema.py` (`MotifEntry`, `parse_key`, `parse_provenance`, `MotifTable.__init__`/`load`/`lookup`), `cores.py` (`CoreTemplate3D`, `parse_core_record`, `CoreTable.load`), `projection.match_core`, `matcher.diff_reactant_product`, `router/universal.py`'s eligibility rule.
- [x] Write `tools.py`: constants, `Finding`, `LibraryReport`, the raw-JSON readers with the raise list, per-entry checks, table checks, counts, categories.
- [x] Write `inspect_reaction_priors`, `PriorRow`, `CoreRow`, `PriorReport`.
- [x] Export from `library/__init__.py`.
- [x] Write `tests/unit/test_library_tools.py` (below), with `no_network` and `guard_home`.
- [x] Run the targeted tests, then the slice's oracle once.

## 4. The Negative Space (Constraints)

- **DO NOT** write any file, in code or test, outside `tmp_path`; **DO NOT** write a package file.
- **DO NOT** call a calculator from `inspect_reaction_priors`.
- **DO NOT** raise from `validate_library` for anything outside the raise list.
- **DO NOT** edit `schema.py`, `cores.py`, `matcher.py`, `projection.py`, `seed.py` or any other existing module except `library/__init__.py`'s exports.
- **DO NOT** assert the handoff's targets anywhere in this slice.
- **DO NOT** print a slope of `0.0` for an `insufficient` slope.
- **DO NOT** read code you did not write without checking its licence first (TS rule 9); clean-room paths are never read.

## Proof contract

- [ ] `tests/unit/test_library_tools.py::test_validate_shipped_clean` PASSED: the shipped tables give `ok` and zero findings, and the counts equal figures the test derives **independently from the shipped files by class and producing version**, never hard-coded totals (later slices add rows): `organic` == the number of entries whose `mined` record's `miner` is `MINED_BY = "eta_tsopt 0.5.0"` (the v0.5.0 mine, all CHNO, n >= 10); `organometallic` == the number of entries whose `parse_key` elements include one outside {C,H,N,O} or whose key has a context, at or above their scheme floor; `cores` and `families` == the counts of templates with a transition metal and their distinct families. It also asserts, as of this slice's start, `organic >= 150` is reported `met` (267 measured at `5c833e9`), and prints the `VALIDATE` lines.
- [ ] `::test_validate_count_rules` PASSED (F26): on a synthetic table, a `lit` Pd key at n = 1 counts as organometallic; a CHNO mined key at n = 9 counts in neither; a gap on a metal key and a `comparisons` row (present as an empty list and as a one-row list that is not validated here) add nothing. (The context case, a CHNO key with `@Pd`, is slice 07's test, once `parse_key` accepts a context.)
- [ ] `::test_validate_finding_kinds` PASSED: one synthetic table per finding kind of item 3 (13 kinds), each giving exactly that kind on the intended item, with no raise.
- [ ] `::test_validate_raises_list` PASSED: each item-2 case (including `comparisons` not a list) raises its stated type; a non-object entry, a duplicate key and a bad provenance do not raise.
- [ ] `::test_inspect_levels_and_misses` PASSED: on `tests/data/diels_alder` R/P, the C–C forming bonds hit at level 1 with `seeding=True`; a synthetic table holding only a level-2 form gives `level=miss` at the default and `level=2 seeding=False` at `max_level=2`; a key with no entry is `miss` with every value `None`; the DA core row is printed.
- [ ] `::test_inspect_slope_insufficient` PASSED: a synthetic mined entry whose slope rule is insufficient prints `slope=insufficient`, and its `shifted` equals its median when ΔE is given.
- [ ] `::test_inspect_writes_nothing` PASSED (item 15).
- [ ] The slice oracle exits 0: `uv run pytest tests/unit tests/integration`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.
- [ ] `git diff --name-only <start>..HEAD` lists only `src/eta_tsopt/library/tools.py`, `src/eta_tsopt/library/__init__.py`, `tests/unit/test_library_tools.py` and this slice's own spec and proof files.

## Source material

- Mission `missions/release-0.7.0/SPEC.md` §2.3 (F7, F13, F15, F17, F19), §5.1, §5.3, §5.4.
- `src/eta_tsopt/library/schema.py`, `cores.py`, `matcher.py`, `projection.py`, `seed.py` (A6b), `router/universal.py` (eligibility).
- `tests/unit/v060_guards.py` (`guard_home`), the `no_network` fixture used by v0.6.0 tests.
- Lore: ADR-0059 (this contract), ADR-0060 (the count rules), ADR-0037, ADR-0052.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- None. It builds on audited v0.5.0/v0.6.0 code (`schema.py`, `cores.py`, `matcher.py`, `projection.py`) without editing it.
