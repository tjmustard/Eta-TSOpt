---
id: OPR.0.4.0.5
slice: 05-ac1-mb
mission: release-0.4.0
status: active
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope slice create)"
created: "2026-12-06"
intent: "Add AC1 (TJ: Q1-A): B0 from 20 seeded random starts (radius 0.4, unitless) per Muller-Brown saddle with zero Hessian calls, no convergence away from a saddle, at least 30 of 40 reaching a saddle and both reached, plus a 200-per-saddle calibration test."
depends_on: [OPR.0.4.0.4]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: saddle_search
parent: eta_tsopt
hacf_touches: [tests/unit/test_ac1_lanczos_mb.py]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: AC1: B0 on Müller-Brown from random starts, with a calibration

## Intent

Add AC1 as a light unit test. B0 (`GeodesicLanczosRFO`) runs from 20 seeded random starts in the
disk of radius 0.4 around each Müller-Brown saddle. Müller-Brown is unitless, so the radius is 0.4,
not 0.4 Å. It must:
- make zero Hessian calls;
- never report convergence away from a tabulated saddle;
- reach a saddle in at least 30 of 40 runs, reaching both saddles.

A 200-per-saddle calibration test makes the rate durable. This is the reading TJ was offered as
Q1-A.

**Ledger node:** `saddle_search` (tests only). The design annex is
`missions/release-0.4.0/SPEC.md` §5.8 and §8 AC1. Everything needed is restated here.

**TJ's decision (Q1).** Row `qitem-20261206193730-db451963f2980667`, relayed by
`qitem-20261206202521-1c55cc39`, 12-06 ~19:40Z, verbatim: **"A: ≥75% any saddle (Rec)"**. This
matches the compile.
- **The advisor's note (in the question TJ saw):** Müller-Brown is unitless, so write the radius as
  0.4, not 0.4 Å. Replan R2 applies that wording here and in the mission. Nothing else changes.
- **A measured rate below his threshold** goes back to him (F11), never to a seed change.

## 1. The Confidence Mandate

**Score: 9/10.** The B0 prototype ran this exact protocol (`~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p4_ac1_sample.py`,
`p3_b0.py`; `EVIDENCE.md` P3, P4):

| Run | Reached a saddle | Converged elsewhere | Both saddles | Hessian calls |
|---|---|---|---|---|
| seed 20261206 sample | 35/40 | 0 | yes | 0 |
| calibration (rng 1, 200 per saddle) | saddle 1: 165/200, saddle 2: 198/200 (90.75 %) | 0 | — | 0 |

The prototype ran the 400 calibration runs in 2 s.

**What holds it below 10.**
- The shipped B0 is slice 04's, not the prototype.

Questions to reach 10: none open.

## Mini-requirements

1. **The common set-up** (`tests/unit/test_ac1_lanczos_mb.py`). For each run:
   - **The objective.** `Objective(MullerBrownCalculator(), muller_brown_state(x, y, 0.0))`, with
     the calculator wrapped so that `hessian=True` raises `RuntimeError`.
   - **The search.** `GeodesicLanczosRFO(CartesianCoordinates(1, project_rigid=False),
     fmax=FMAX_SURFACE)` (other arguments default; `seed=0`).
   - **"At a saddle"** means the result's (x, y) is within 1e-3 of an entry of `MB_SADDLES`.
2. **The starts.** One `np.random.default_rng(<seed>)`. For saddle index s in (0, 1), in that
   order, draw n starts, each as r = 0.4·√(rng.random()) then θ = 2π·rng.random(), giving
   (sx + r cos θ, sy + r sin θ).
3. **`test_ac1_b0_muller_brown_random_starts`** (seed 20261206, n = 20 per saddle, 40 runs).
   - **Assert:**
     - every run has `n_hess_calls == 0` and `stop_reason in LANCZOS_STOP_REASONS`;
     - every `converged=True` run is at a saddle;
     - the number of runs converged at a saddle is ≥ 30;
     - both saddles are among them.
   - **Print** `AC1 to_saddle=<k>/40 own=<j>/40 elsewhere=0 hess=0 both=True` (own = converged at
     the saddle it started near). The own count is printed, not asserted.
4. **`test_ac1_calibration_200_per_saddle`** (seed 1, n = 200 per saddle).
   - **Assert:**
     - every run has 0 Hessian calls;
     - 0 runs converged away from a saddle;
     - (runs at a saddle)/400 ≥ 0.75.
   - **Print** `AC1cal saddle1=<a>/200 saddle2=<b>/200 rate=<r:.4f>`, where a and b count runs that
     started near that saddle and converged at any saddle.
5. **Time.** Both tests together must take < 10 s on this host (prototype ≈ 2.5 s). Report the
   measured time.

## 3. Implementation Plan (Task List)

- [ ] `tests/unit/test_ac1_lanczos_mb.py`: the helper (set-up, starts, classification) and the two
  tests.
- [ ] Run them, and record the two printed lines and the time in the slice progress.
- [ ] Run the oracle.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference anything under
  `~/Documents/GitHub/Eta_Scripts/`, nMAP or TJ's thesis code, or ask any seat or tool to.
- **The pins.**
  - **DO NOT** change the seeds (20261206, 1), the counts (20, 200), the radius 0.4 (unitless), the 1e-3 saddle
    tolerance, the 30/40 or the 0.75 threshold.
  - **DO NOT** assert the own-saddle rate.
  - **A measured miss is not tuned away.** If a threshold fails with slice 04's B0, stop and report
    to the lead with the printed lines. **DO NOT** tune B0 here, and **DO NOT** edit
    `src/eta_tsopt/opt/lanczos.py` in this slice.
- **Files.** **DO NOT** edit any file but the new test file.

## Proof contract

- [ ] Both AC1 tests pass. The qa proof records the two `PASSED` lines and the `AC1 …` and
  `AC1cal …` lines.
- [ ] All other unit tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.4.0/SPEC.md` §2.2 Q1; §2.3 F3, F11; §5.8, §5.11, §5.12 P3–P4;
  §8 AC1.
- **Handoff.** `docs/handoff/v0.4.0.md` §4 AC1.
- **Code.**
  - `src/eta_tsopt/opt/lanczos.py` (slice 04);
  - `src/eta_tsopt/calculators/analytical.py` (`MB_SADDLES`, `muller_brown_state`);
  - `tests/unit/test_ac3_muller_brown.py` (the v0.1.0 pattern).
- **Prototype.** `~/.hacf/ts-hacf/drafts/release-0.4.0/proto/p4_ac1_sample.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled (wording replan R2)

## Dependencies

- OPR.0.4.0.4 (04-b0-lanczos)
