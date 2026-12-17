---
id: OPR.0.7.0.40
slice: 40-r32-trajectories
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Add a passive trajectory recorder (eta_tsopt.traj: protocol, XYZ writer, public reader) taken on the constructors of P-RFO, Lanczos, the minimiser, the prober, the scanners, the CI-NEB and the router, off by default, writing per-step P-RFO and Lanczos frames, each failed relaxation's path (TJ's C9), the check geometries, the scan points and the band's final images and per-iteration peak, behind route --traj and always in band_guess.py, with a deterministic gzip packer, MANIFEST.json and per-run size cap (TJ's C7) and TRAJ lines and RUN.md in panel_report.py, proven by recorder-on/off parity on counts and results."
depends_on: [OPR.0.7.0.39]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/traj.py, src/eta_tsopt/opt/prfo.py, src/eta_tsopt/opt/lanczos.py, src/eta_tsopt/opt/minimize.py, src/eta_tsopt/opt/neb_idpp.py, src/eta_tsopt/probe/subspace_2n.py, src/eta_tsopt/scan/bisection.py, src/eta_tsopt/router/universal.py, src/eta_tsopt/cli.py, research/cores/v0.7.0/tools/band_guess.py, research/cores/v0.7.0/tools/traj_pack.py, research/cores/v0.7.0/tools/panel_report.py, tests/unit/test_traj.py, tests/unit/test_traj_pack.py, tests/unit/test_band_guess.py, tests/unit/test_cli.py, tests/unit/test_v070_runs.py, tests/unit/test_measure.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Every path saved and shown, by a passive recorder (TJ #4; W04)

## Intent

TJ, decision 4: every path saved and shown, and "the per-run reports must show real paths". Today `result.json` keeps per-step P-RFO scalars only, with no geometry, energy or gradient norm per step. There is no Lanczos path, no scan points (the route writes no `ScanResult.write_trajectory`, ADR-0020), and no band history (`band.json` keeps the final image energies).

This slice adds a trajectory recorder that the opt, scan, probe and band classes take **on their constructors**, off by default. It writes multi-frame XYZ streams, and a report line per stream. TJ's settled answers apply:
- **C9 (TQ5 A):** a `<stage>.relax.xyz` stream holds the path of each **failed** relaxation. The panel's main failure is a relaxation that runs out of steps (R31), and without this stream 20 of 25 `2:direct` runs would show no path.
- **C7 (Q7 A):** the panel re-run's frames are committed gzip-compressed, deterministically, with a `traj/MANIFEST.json` and a per-run size cap. This slice writes the packer; slice 46 runs it, and slice 47 keeps the preview's frames local-only.

The recorder is passive (R32 F4, F11): it never evaluates the calculator, and a search returns the same result with it on or off. eta's `find_saddle` contract counts one evaluation per step and refuses a mismatch (eta `optimize/ts_base.py:85-89`, read-only).

Mission §2.4 R32 (C7, C9, F11, F13) and R33; the draft §5.3, read through R32.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The per-step scalars already exist.** P-RFO and Lanczos compute energy, gradient and their eigen-quantities every step (`opt/prfo.py:128-290`, `opt/lanczos.py:342-547`). The scanner already has an ADR-0020 trajectory writer behind `scan(…, trajectory_path=)` (`scan/bisection.py:204-208`, `scan/records.py:146`). The recorder only copies values the step already holds.
- **The constructor seam is the established one:** `initial_mode` is a constructor keyword of `GeodesicPRFOOptimizer`, and `optimize(objective, x0)` stays literally unchanged (R32 F11).
- **The CLI's output listing is pinned** (`tests/unit/test_cli.py:252`: `["result.json", "ts.xyz"]`), so recording is an opt-in flag, not a default.
- **Below 10:** the threading reaches six classes and two tools. Each frame's key set is fixed here; the exact call sites are the builder's.

## Mini-requirements

1. **`src/eta_tsopt/traj.py` (new, public):**
   - **`TrajectoryRecorder`,** a `Protocol` with:
     - `frame(stream: str, x: ArrayLike, **scalars) -> None`, where a scalar is a float, int, str, bool or `None`;
     - `path(stream: str) -> Path | None`, the file a stream writes to, or `None` when the recorder writes no files.
   - **`XYZTrajectoryRecorder(root: Path, symbols: Sequence[str])`.** One multi-frame XYZ file per stream, `<root>/<stream>.xyz`, appended frame by frame.
     - Each comment line is `key=value` pairs in the order given. Floats are `repr`; `None` is `null`; strings carry no spaces.
     - `streams()` returns `{stream: frames}`.
   - **`read_trajectory(path) -> list[tuple[list[str], NDArray, dict[str, Any]]]`** reads every stream this slice writes, plain or `.xyz.gz`. The ADR-0020 scan reader stays as it is.

2. **The frames** (units in the key names, R32 F11):

   | stream | written by | frames | keys |
   |---|---|---|---|
   | `<stage>.prfo` | `GeodesicPRFOOptimizer` (`1.5` and `2:direct` through the prober; `guess`; `scan`) | every accepted and rejected step | `step energy_eh gnorm_eh_per_ang fmax_eh_per_ang followed_eig n_neg accepted trust_ang` |
   | `3.lanczos` | `GeodesicLanczosRFO` | every macro-step | `step energy_eh gnorm_eh_per_ang fmax_eh_per_ang lambda_min lambda_2 n_neg accepted` |
   | `<stage>.relax` | `GeodesicMinimizer`, **failed relaxations only** (C9) | each step of a relaxation that ends not converged; none for one that converges | `relax step energy_eh gnorm_eh_per_ang fmax_eh_per_ang stop_reason` (`relax` numbers the relaxation in its stream; `stop_reason` only on its last frame) |
   | `scan.points` | the scanner's ADR-0020 writer, at the recorder's `path("scan.points")` | every scan point | ADR-0020's |
   | `<stage>.check_ts`, `<stage>.irc_forward`, `<stage>.irc_backward` | the router, from the check's report | the checked geometry and each roll-down end that ran | `energy_eh stop_reason` |
   | `band/L0/band_final`, `band/L0/peak_per_iter` | `ClimbingImageNEB` and `band_guess.py` | all K+2 final images; the highest interior image at each iteration | `image energy_eh climbing`; `iter image energy_eh climbing fperp_max_eh_per_ang` |
   | `band/r.relax`, `band/p.relax` | `band_guess.py`, failed end-point relaxations only (C9) | as `<stage>.relax` | as `<stage>.relax` |

   - `gnorm` is the Cartesian gradient's 2-norm and `fmax` its largest absolute component, in Eh/Å.
   - `n_neg` is the optimizer's own count: on its current Hessian for P-RFO, and from `lambda_min` and `lambda_2` (0, 1 or ≥ 2) for Lanczos. The two are not the same quantity, and the module docstring says so.
   - Band levels are `L0` only here; slice 43 adds `L1`, `L2`.
   - The IRC roll-downs use the route's minimizer factory, so a roll-down that fails also lands in `<stage>.relax`.

3. **Passive by construction** (F4, F11). Each class takes `recorder: TrajectoryRecorder | None = None` on its **constructor**, plus a `stream` name where it writes one:
   - `GeodesicPRFOOptimizer`, `GeodesicLanczosRFO`, `GeodesicMinimizer`, `Subspace2NProber`, `BracketedBisectionScanner` (and the A1 scanner, which shares `_Setup`), `ClimbingImageNEB`, `UniversalTSRouter`.
   - A frame is written only from values the class already computed in that step. A recorder never calls `objective` or a calculator, and never changes control flow.
   - The prober and the scanner pass their recorder to the P-RFO and minimizers they build. The router passes it, with the stage's stream names, to everything it builds.
   - With `recorder=None`, nothing is kept, and there is no `"traj"` key and no `geometry` key.
   - `optimize(objective, x0)`, `minimize(objective, x0)`, `scan(…)`, `probe(…)` and `route(…)` keep their signatures.
   - **The frozen tools' signature check (mission R38).** Six of these classes are targets of the frozen `measure.py`'s SETTINGS, so `test_measure.py::test_settings_cover_signatures` fails on the new keyword (resolve's scratch clone: `'recorder'` extra on `GeodesicPRFOOptimizer`). In `test_measure.py`, slice 39's `_ADDED_AFTER` table gains `"recorder": None` under `GeodesicPRFOOptimizer`, `GeodesicLanczosRFO`, `GeodesicMinimizer`, `Subspace2NProber`, `BracketedBisectionScanner` and `ClimbingImageNEB`. No other line of the file changes, and `measure.py` and its records are not edited.

4. **The router and the CLI.**
   - `diagnostics["traj"] = {stream: {"path": <relative to the recorder's root>, "frames": n}}`, only when recording.
   - Slice 39's check record gains `geometry: {"ts", "forward", "backward"}`, the relative paths, only when recording.
   - `python -m eta_tsopt route` gains **`--traj`** (store-true, default off), which builds an `XYZTrajectoryRecorder` at `--out/traj/`. Without the flag, `--out` holds exactly what it holds today.

5. **`band_guess.py`:** always records into its `--out`. Its streams are `band/L0/band_final.xyz`, `band/L0/peak_per_iter.xyz` and `r.relax.xyz`/`p.relax.xyz` for a failed end-point relax, and `band.json` gains `traj` (the same `{stream: {path, frames}}`). Every other key and the exit codes are unchanged.

6. **C7, the packer: `research/cores/v0.7.0/tools/traj_pack.py` (new).** `traj_pack.py <run_dir>…` packs each run's trajectories:
   - It compresses every `*.xyz` under `<run_dir>/route/traj/` and `<run_dir>/band/` except the ends (`r_relaxed`, `p_relaxed`, `guess`, `failing_image`), then removes the plain file. The gzip is deterministic: `gzip.GzipFile(filename="", mtime=0, mode="wb", compresslevel=9, fileobj=…)`, because Python otherwise writes the source name (F13).
   - It writes `<run_dir>/traj/MANIFEST.json`: a list of `{path, frames, bytes, sha256}` of the `.gz` files, sorted by path, with `sort_keys=True, indent=1`, ending in `\n`.
   - **The cap:** a run whose packed total exceeds `TRAJ_RUN_CAP_MB = 4.0` (a named constant) makes the tool exit 1, with `TRAJ_CAP <run> <MB>`, and nothing is removed for that run. **Why 4:** the draft's estimate is ~0.4 MB gz per run. The red team adds the prober tasks, band levels and check frames (×~3). 4 MB leaves headroom and still bounds a 26-run panel at ~100 MB in the worst case.
   - Packing twice gives identical bytes.

7. **The reports: `research/cores/v0.7.0/tools/panel_report.py`** (restored by slice 38).
   - **`TRAJ` lines:** for each run, one line per stream in its `MANIFEST.json`: `TRAJ <relpath> frames=<n> e_first=<Eh> e_last=<Eh> min_fmax_frame=<i>`. `min_fmax_frame` is empty for streams with no `fmax`.
   - **`RUN.md`:** a per-run file, written next to `verdict.json`, with one energy-versus-step table per stream, read from the files.
   - Both are deterministic, contain no home path, and are covered by the existing regeneration test's form.

8. **Tests:**
   - **`tests/unit/test_traj.py` (new):**
     - **Parity:** on the router tests' surrogate, a full route with an `XYZTrajectoryRecorder` and one without give equal `n_grad_calls`, `n_hess_calls`, `converged`, `energy_ha`, `ts_molecule` coordinates and `diagnostics` once `traj` and the check records' `geometry` are removed. The same holds for each optimizer alone.
     - **Passive:** a counting calculator sees the same calls with and without the recorder.
     - **Keys:** each stream's frames carry exactly item 2's keys.
     - **C9:** a relaxation capped at 3 steps that fails writes 3 frames, and one that converges writes none.
     - **Round trip:** `read_trajectory` gives back the written frames, plain and gzip.
   - **`tests/unit/test_traj_pack.py` (new):** a deterministic gzip (packing twice gives equal bytes, and the header's mtime and name are zero), the manifest's form, and the cap's exit 1 on a synthetic oversized run.
   - **`tests/unit/test_band_guess.py`:** the band streams on its existing LEPS/surrogate path.
   - **`tests/unit/test_cli.py`:** `route --traj` writes `traj/`, and the existing listing test passes unedited.
   - **`tests/unit/test_v070_runs.py`:** `TRAJ` lines and `RUN.md` on a synthetic run.

## 3. Implementation Plan (Task List)

- [x] `traj.py` and its tests (round trip, keys).
- [x] Thread the recorder: P-RFO, Lanczos, minimiser (failed-only), then prober, scanner, NEB, router; the parity test after each.
- [x] CLI `--traj`; `band_guess.py` streams.
- [x] `traj_pack.py`, the `panel_report.py` lines and their tests.
- [x] Commit by explicit path. `band_guess.py` is in `R32_EDITABLE`, so the commit subject ends `(OPR.0.7.0.40)` and the oracle runs after the commit (slice 38 item 4).

## 4. The Negative Space (Constraints)

- **DO NOT** let a recorder evaluate the calculator, or let any result depend on whether a recorder is attached (F4, F11).
- **DO NOT** change any `optimize`/`minimize`/`scan`/`probe`/`route` signature, `TSResult` or `Molecule`. The recorder goes on constructors only.
- **DO NOT** make recording the CLI's default, or change `--out`'s contents without `--traj`.
- **DO NOT** record converged relaxations' paths (C9 is failed ones only).
- **DO NOT** commit a trajectory here: no panel runs in this slice. Slice 46 packs and commits.
- **DO NOT** write an absolute or home path into a frame, a manifest or a report.
- **DO NOT** stage another seat's file.

## Proof contract

- [x] `tests/unit/test_traj.py` and `tests/unit/test_traj_pack.py`: every test in item 8 PASSED, with the parity and passive tests quoted by id.
- [x] `tests/unit/test_cli.py::…listing…` (the `:252` test) PASSED, unedited.
- [x] Two packs of one synthetic run give equal sha256s, quoted.
- [x] `git diff <Start> -- src/` adds only constructor keywords, frame calls, `traj.py`, the router's `traj` and `geometry` keys, and the CLI flag, as a short reviewed list in PROOF.md.
- [x] `tests/unit/test_measure.py::test_settings_cover_signatures` PASSED, and `git diff <Start> -- tests/unit/test_measure.py` changes only `_ADDED_AFTER` (R38).
- [x] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (C7, C9, F4, F11, F13), R33; ADR-0020 (the scan trajectory).
- `spec/active/Draft_PRD.md` §5.3 and `spec/active/RedTeam_Report.md` §5.3 (F9, F11, F13), as R32 rules them.
- eta `src/eta_rxncat/optimize/ts_base.py:85-89` (the step contract; read-only, `git show`).
- `src/eta_tsopt/opt/{prfo,lanczos,minimize,irc,neb_idpp}.py`, `probe/subspace_2n.py`, `scan/{bisection,records}.py`, `router/universal.py`, `cli.py`; `research/cores/v0.7.0/tools/band_guess.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 1)
- replanned R38 (2026-12-14): item 3 extends slice 39's `_ADDED_AFTER` with `recorder`; touches gain `tests/unit/test_measure.py`

## Dependencies

- OPR.0.7.0.39 (39-r32-check-records): the check record this slice adds `geometry` to.
