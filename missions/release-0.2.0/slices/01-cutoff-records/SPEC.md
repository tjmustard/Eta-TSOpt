---
id: OPR.0.2.0.1
slice: 01-cutoff-records
mission: release-0.2.0
status: active
stage: wip
verified: "2026-12-05 against scaffold (hyper_scope slice create)"
created: "2026-12-05"
intent: "Create the eta_tsopt.scan package with the mass-aware step cutoff, the frozen ScanRecord and ScanResult types, and a multi-frame XYZ trajectory writer and reader that round-trip every record exactly."
depends_on: []
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: scanner
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/__init__.py, src/eta_tsopt/scan/cutoff.py, src/eta_tsopt/scan/records.py, tests/unit/test_scan_cutoff.py, tests/unit/test_scan_records.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Step cutoff, scan records and the trajectory file

## Intent

Create the `eta_tsopt.scan` package with the mass-aware step cutoff (`compute_step_cutoff`, `mass_atoms`, `default_masses`), the frozen `ScanRecord` and `ScanResult` types, and a multi-frame XYZ trajectory writer and reader that round-trip every record exactly.

**Ledger node:** `scanner` (Module, parent `eta_tsopt`; depends on `minimizer`, `coordinates`, `calculators_core`, `core_contract`; files `src/eta_tsopt/scan/*`). This slice writes `src/eta_tsopt/scan/__init__.py`, `cutoff.py` and `records.py` and their tests. Nothing else in `src/` changes.

## 1. The Confidence Mandate

**Score: 10/10.** Every value is fixed here: the cutoff constants and worked numbers (mission §5.3), the record and result fields (mission §5.6) and the file format (red-team F14). Everything is plain arithmetic and text I/O with exact expected values. Questions to reach 10: none.

## Mini-requirements

1. US-001a (constants, in `eta_tsopt.scan.cutoff`): `CUTOFF_K_ANG_DA = 2.4` (Å·Da; = 0.10 Å × 24.000 Da, TJ Q1 "C–C=0.10", on the isotopic mass basis of the `masses` default, red-team F1); `CUTOFF_MIN_ANG = 0.008`; `CUTOFF_MAX_ANG = 0.12`; `CURVATURE_COEFF = 0.04`. Each is `typing.Final` with a one-line docstring naming its source.
2. US-001b `compute_step_cutoff(mass_sums: Sequence[float], k_eff: float | None = None) -> float`:
   - δ_mass = min over the sums of `CUTOFF_K_ANG_DA / m`;
   - δ_curv = `CURVATURE_COEFF / sqrt(abs(k_eff))` when `k_eff` is given and non-zero; `k_eff == 0.0` means no curvature term (red-team F17); `None` means no curvature term;
   - result = `min(max(min(δ_mass, δ_curv), CUTOFF_MIN_ANG), CUTOFF_MAX_ANG)`;
   - `ValueError` when `mass_sums` is empty, or any sum is non-finite or ≤ 0, or `k_eff` is non-finite.
   - The docstring says the unit is Å, or radians for an angle or dihedral under TJ's provisional rule (1 rad ≙ 1 Å, Q2), to be tuned in v0.9.x.
3. US-001c `mass_atoms(primitive: InternalPrimitive) -> tuple[int, int]`: `bond` (i, j) → (i, j); `angle` (i, j, k) → (i, k); `dihedral` (i, j, k, l) → (i, l); `linear_bend` → `ValueError`. The docstring flags it as the architect's provisional choice (TJ Q2: "an inverse of the weight of the two atoms"; the end atoms carry an angle's or dihedral's motion).
4. US-001d `default_masses(symbols: Sequence[str]) -> tuple[float, ...]`: RDKit `Chem.GetPeriodicTable().GetMostCommonIsotopeMass(symbol)` per symbol (the source `IRCVerifier` uses, ADR-0009). Also export `MASSES_SOURCE_RDKIT = "rdkit-most-common-isotope"` and `MASSES_SOURCE_ARGUMENT = "argument"`.
5. US-002 (types, in `eta_tsopt.scan.records`):
   - `SCAN_STOP_REASONS = ("converged", "no_barrier_found", "displacement_limit", "bystander_bond_cleaved", "relaxation_failed", "max_points", "calculator_error", "coordinate_error")`, `SCAN_PHASES = ("pre_relax", "valley_climb", "peak_bracket")`, `SCAN_OUTCOMES = ("start", "uphill", "downhill", "wall", "stopped")`.
   - `ScanRecord`, a frozen dataclass: `step_idx: int`, `displacement: float`, `step_size: float`, `energy_eh: float` (`nan` for a wall), `direction: int` (+1 or −1), `phase: str`, `active_values: tuple[float, ...]` (Å or rad), `outcome: str`, `relax_converged: bool`, `coords: NDArray[np.float64]` (shape (3N,), Å). `__post_init__` stores a read-only float64 copy of `coords` (`flags.writeable = False`) and raises `ValueError` for a `phase`, `outcome` or `direction` outside its set.
   - `ScanResult`, a frozen dataclass with the fields, in order: `converged: bool`, `stop_reason: str`, `best_coords` (read-only copy, (3N,)), `best_molecule: Molecule`, `best_energy_eh: float`, `best_displacement: float`, `best_index: int`, `bracket: tuple[float | None, float | None]`, `step_cutoff: float`, `final_step: float`, `direction: tuple[float, ...]`, `active_primitives: tuple[InternalPrimitive, ...]`, `q0_active_values: tuple[float, ...]`, `symbols: tuple[str, ...]`, `records: tuple[ScanRecord, ...]`, `n_grad_calls: int`, `n_hess_calls: int`, `wall_time_sec: float`, `diagnostics: dict[str, Any]`. `stop_reason` outside `SCAN_STOP_REASONS` raises `ValueError`.
   - `bracket_of(records: Sequence[ScanRecord], best_displacement: float) -> tuple[float | None, float | None]`: (the largest record displacement < `best_displacement`, the smallest > it), `None` on a side with none (red-team F2).
6. US-003 (the trajectory, F14):
   - `ScanResult.write_trajectory(path: str | os.PathLike[str]) -> None` writes one XYZ frame per record, in order, overwriting an existing file; an `OSError` propagates.
   - **Frame.** Line 1: the atom count. Line 2: space-separated `key=value`: first the run fields `scanner` (from `diagnostics.get("scanner", "")`), `direction`, `active`, `q0_active`, `step_cutoff`; then every `ScanRecord` field except `coords`, in field order. Then one line per atom: the symbol and the three coordinates, single-space separated.
   - **Values.** Floats as `repr(float(v))` (so `nan`, `inf` as Python prints them); tuples of floats as their `repr`s joined by `,` with no spaces (an empty tuple is the empty string); ints as `str`; bools `True`/`False`; `active` as `kind:i-j[-k[-l]]` per primitive joined by `;`.
   - `read_trajectory(path) -> tuple[dict[str, str], tuple[ScanRecord, ...]]` returns the run fields of the first frame (as strings) and the records rebuilt from every frame. Parsing uses `float()` and `int()`; it raises `ValueError` on a malformed frame.
7. US-003b: `eta_tsopt.scan.__init__` exports `CUTOFF_K_ANG_DA`, `compute_step_cutoff`, `mass_atoms`, `default_masses`, `ScanRecord`, `ScanResult`, `SCAN_STOP_REASONS`, `read_trajectory` (slices 02 and 04 add their names).

## 3. Implementation Plan (Task List)

- [ ] `scan/cutoff.py`: constants, `compute_step_cutoff`, `mass_atoms`, `default_masses`.
- [ ] `scan/records.py`: the three tuples, `ScanRecord`, `ScanResult`, `bracket_of`, the writer and `read_trajectory`.
- [ ] `scan/__init__.py`: the exports.
- [ ] The tests below; then the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** inspect, read, list, grep, copy or reference anything under `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **DO NOT** use the handoff's 0.08·√(6.0055/μ) formula or a harmonic mean of reduced masses (TJ Q1).
- **DO NOT** anchor k on 12.011 (red-team F1): k is exactly 2.4.
- **DO NOT** add a dependency (no ASE, no pandas); the I/O is standard library.
- **DO NOT** write the scanners or the state machine (slices 02, 04), or touch any module outside `src/eta_tsopt/scan/`.

## Proof contract

- [ ] `tests/unit/test_scan_cutoff.py`:
  - `compute_step_cutoff([24.0]) == pytest.approx(0.1, abs=1e-15)`; `([2.0]) == 0.12`; `([230.45]) == pytest.approx(2.4 / 230.45, rel=1e-15)` (0.0104145…); light/heavy ratio > 3 (11.52);
  - several sums → the smallest cutoff (`[24.0, 230.45]` → 2.4/230.45); a huge sum clips to 0.008;
  - `k_eff=100.0` with `[24.0]` → 0.004 → clipped 0.008; `k_eff=0.25` → 0.08; `k_eff=-0.25` → 0.08; `k_eff=0.0` → 0.1;
  - `ValueError` for `[]`, `[0.0]`, `[-1.0]`, `[nan]`, `[inf]`, `k_eff=nan`;
  - `mass_atoms` on bond (2, 5), angle (1, 0, 2), dihedral (0, 1, 2, 3) → (2, 5), (1, 2), (0, 3); `linear_bend` → `ValueError`;
  - `default_masses(["C", "H", "Pt"])` equals RDKit's most-common-isotope values, and C is 12.0 exactly, so `compute_step_cutoff([sum of two C])` is 0.1 within 1e-15.
- [ ] `tests/unit/test_scan_records.py`:
  - `ScanRecord.coords` and `ScanResult.best_coords` are read-only (assigning an element raises `ValueError`); bad `phase`, `outcome`, `direction`, `stop_reason` raise `ValueError`;
  - `bracket_of` on displacements (0.0, 0.2, 0.4, 0.3, 0.35) with best 0.3 → (0.2, 0.35); with best 0.4 → (0.35, None); with best 0.0 → (None, 0.2);
  - **round trip:** a hand-built `ScanResult` of 4 records on a 3-atom molecule (one with `energy_eh = nan`, outcome `wall`, `relax_converged=False`; one with three active values; displacements such as 0.1 + 0.2 that are not short decimals; one direction −1) written to `tmp_path` and read back: every record field equal (floats bit-exact by `==`, `nan` by `math.isnan`; coords by `np.array_equal`), and the run fields equal the written strings;
  - writing twice to the same path leaves only the second scan's frames;
  - writing into a missing directory raises `OSError`.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.2.0/SPEC.md`: §5.3 (the cutoff), §5.6 (contracts and the trajectory), §2.3 F1, F2, F14, F17.
- TJ's answers (relay row `qitem-20261205151733-fe48c1ae`): Q1 "k/(m1+m2), C–C=0.10 (Rec)", relay "cutoff = 2.4 Å·Da ÷ (m1 + m2), clipped to [0.008, 0.12] Å"; Q2 "Provisional rule"; Q5 "keep this scan trajectory for later review".
- Code: `src/eta_tsopt/opt/irc.py` (`_resolve_masses`, the RDKit mass source), `src/eta_tsopt/types.py` (`InternalPrimitive`, `Molecule`), `src/eta_tsopt/opt/minimize.py` (`MinimizeResult`, the read-only array pattern).

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- none
