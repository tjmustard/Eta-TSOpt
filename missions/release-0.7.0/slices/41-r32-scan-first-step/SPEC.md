---
id: OPR.0.7.0.41
slice: 41-r32-scan-first-step
mission: release-0.7.0
status: done
stage: wip
verified: "2026-12-14 against scaffold (hyper_scope slice create)"
created: "2026-12-14"
intent: "Make the scanners' default first step min(max(0.1, 2 x step_cutoff), K_INIT / m_w) for bond-only directions, with m_w the direction-weighted pair mass on ADR-0017's basis and K_INIT = 5.8 A Da (TJ's C1: Q1 A, TQ1 A), so Br and I start smaller than Cl and every lighter pair keeps today's step, recording m_w and K_INIT in the scan and route records, with ADR-W05's text frozen in this spec for resolve to file."
depends_on: [OPR.0.7.0.38]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: audited
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/scan/cutoff.py, src/eta_tsopt/scan/bisection.py, src/eta_tsopt/router/universal.py, tests/unit/test_scan_initial_step.py, tests/unit/test_router_wiring.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: Heavier elements start the scan with a smaller step (TJ #5; W05), with ADR-W05 frozen

## Intent

TJ, decision 5, verbatim: "Initial step sizes need to be inversely proportional to mass of elements involved in the steps. Heavier elements (I and Br) need to start with smaller step sizes than lighter elements (Cl and F)."

Today the scanner's default first step is `max(0.1, 2 × step_cutoff)` (`scan/bisection.py:274-275`). With ADR-0017's `k = 2.4 Å·Da`, `2 × cutoff` is at most 0.10 Å for every Pd pair, so **all 23 first-panel scans started at exactly 0.1 Å** (`initial_step_resolved: 0.1`), whatever the halide.

TJ's rule, as settled (C1: Q1 A and TQ1 A, R33):
- `s0 = min(today's default, K_INIT / m_w)`;
- `m_w = Σ_i u_i² (m_a + m_b)_i` over the active bonds, with `K_INIT = 5.8 Å·Da`;
- for bond-only directions.

Every pair lighter than the Pd–Cl anchor keeps today's step, and Br and I start smaller.

Mission §2.4 R32 (C1, F3, F15, F12) and R33; ADR-0017; the draft §5.4, read through R32.

## 1. The Confidence Mandate

**Score: 9/10.**
- **The seam exists.** `_Setup._setup` already has the unit direction (`unit`, `bisection.py:231-237`), the masses (`:249-256`) and the pair sums (`sums`, `:272`). The rule is three lines there, and both scanners share it.
- **The floor is proved** (the draft §5.4): the cutoff is at most `2.4 / m_max`, `m_w ≤ m_max` because `Σ u_i² = 1`, so `K_INIT / m_w ≥ 5.8 / m_max > 2.4 / m_max`. Today's default also exceeds the cutoff. So `s0 > cutoff` holds, except where the 0.008 Å clip binds (`m_w` above ~725 Da, no real pair). The default path keeps a `ValueError` guard for that case.
- **The pinned default-step tests keep their values** under the `min`: `test_default_initial_step` (`test_bisection_scanner.py:240`; 0.2 and 0.24 are lighter than the anchor) and `test_scan_acceptance.py:202` (a `>=`). The red team named both (F3). They are expected to pass unedited.
- **Measured by resolve on the fixtures** (2-bond run diffs of `r_run`/`p_run`, H and F): Cl 0.078, Br 0.057, I 0.045, Ar–Ar 0.056 and Ar–N 0.056 Å. The draft's 0.10 Å anchor is the first panel's relaxed-end diffs (3 bonds, `m_w` 57–59), which is what the route sees in a run. Both keep Cl > Br > I.
- **Below 10:** `test_router_wiring.py:175` asserts `initial_step_resolved >= 0.1` on its surrogate. If the surrogate's masses are heavier than the anchor, that line changes by design, and it is re-expressed to the rule's value.

## Mini-requirements

1. **`src/eta_tsopt/scan/cutoff.py`:**
   - `K_INIT_ANG_DA: Final = 5.8`, documented as "first scan step constant, Å·Da: C–Cl OA keeps 0.10 Å (TJ Q1 A, TQ1 A; ADR-W05)".
   - `initial_step_mass(mass_sums, unit) -> float | None` returns `m_w = Σ u_i² · mass_sums[i]`. It is `None` when `mass_sums` and `unit` differ in length or the norm is zero. The caller decides which coordinates count.

2. **`src/eta_tsopt/scan/bisection.py`, the default path only** (`self._initial_step is None`):
   - `today = max(_DEFAULT_INITIAL_STEP, 2 × step_cutoff)`, as now.
   - **If every active primitive is a bond:** `m_w` from item 1 over `sums` and `unit`; `s0 = min(today, K_INIT_ANG_DA / m_w)`.
   - **Otherwise** (any angle or dihedral): `s0 = today` and `m_w = None`. **Why:** `K_INIT / m_w` would mix Å and rad, and the rule is validated for bonds only (R32 F3).
   - **Guard:** if `s0 <= step_cutoff` (or is equal within rounding, as the explicit path tests), raise the same `ValueError` the explicit path raises.
   - **An explicit `initial_step` still wins,** with today's check unchanged.
   - Both scanners (A1 and A2) take this through the shared `_setup`.

3. **Recorded.** The scan diagnostics gain `"m_w_da"` (or `null`) and `"k_init_ang_da"`, which is 5.8 when the rule applied and else `null`. `"initial_step"` stays the resolved step. The router's scan record `settings` gains the same two keys beside `initial_step_resolved`. `SCAN_FIELDS` (the record's top level) is unchanged.

4. **ADR-W05, frozen here** (R32 F12: frozen before the re-run). Its text is the block below, verbatim. It amends the draft by C1 (the `min`, bond-only) and F15 (the unmeasured "product-like C–X distances" clause is dropped). **Filing is deferred by R34:** `hyper_lore.py propose` would now take id ADR-0071, the id of the desk-scribe's untracked ADR-0071 file, and would regenerate `lore/MAP.md` over that seat's uncommitted line. Resolve files it, with this text, once ADR-0071 is in the lore graph, and before slice 46 runs. The builder does not file lore.

   > **Scan initial step scales inversely with the mass of the elements in the step.** TJ, verbatim (2026-12-14, decision 5): "Initial step sizes need to be inversely proportional to mass of elements involved in the steps. Heavier elements (I and Br) need to start with smaller step sizes than lighter elements (Cl and F)." Rule: with no caller `initial_step` and a direction over bonds only, `s0 = min(max(0.1, 2 × step_cutoff), K_INIT / m_w)`, with `m_w = Σ u_i² (m_a + m_b)_i` over the active bonds on ADR-0017's isotopic mass basis and `K_INIT = 5.8 Å·Da` (TJ: Q1 "A: yes (Rec)", TQ1 "A: smaller of the two (Rec)"). On the first v0.7.0 Pd panel's relaxed run diffs this gives C–Cl OA 0.10 Å, C–Br 0.061 Å and C–I 0.043 Å; every pair lighter than the Pd–Cl anchor keeps today's step. A direction with an angle or dihedral keeps today's default. Amends ADR-0017's default initial step; ADR-0017's cutoff is unchanged. Why: every v0.7.0 Pd scan started at the 0.1 Å floor whatever the halide (all 23 records, `initial_step_resolved: 0.1`). K_INIT is anchored, not fitted to outcomes: the C–Cl OA keeps the 0.10 Å where its verified runs started. It was chosen on this panel, so the panel re-run is in-sample for it; the Pd held-out is reported on its own line as the out-of-sample evidence.

   Anchors: `scanner` (`src/eta_tsopt/scan/cutoff.py`, `src/eta_tsopt/scan/bisection.py`), relating to ADR-0017.

5. **Tests, a new file `tests/unit/test_scan_initial_step.py`:**
   - **Cl > Br > I:** on the committed `tests/data/metal/pd_oa_arcl/H`, and the restored `pd_oa_arbr/H` and `pd_oa_ari/H` `r_run`/`p_run` fixtures, with the actives and unit direction the router computes (`_reaction`, from the run diff), the resolved `s0` is ordered Cl > Br > I, and each equals `min(today, 5.8 / m_w)` computed in the test. No anchor value is asserted on these files: their run diffs have 2 bonds, not the 3 of the first panel's relaxed ends, and resolve measured Cl 0.078, Br 0.057 and I 0.045 Å on them (R34).
   - **The light pairs are unchanged:** single-bond C–C, C–H, O–H and H–H directions give today's values (0.20, 0.24, 0.24, 0.24). These are the red team's F3 table under the `min`.
   - **Bond-only:** a direction with an angle gives today's default, with `m_w_da` `null`.
   - **The explicit step wins,** unchanged; the guard raises on a synthetic `m_w` large enough to cross the clip.
   - **The record:** `m_w_da` and `k_init_ang_da` are in the scan diagnostics and the router's settings.
   - `test_bisection_scanner.py::test_default_initial_step` and `test_scan_acceptance.py` pass unedited.

## 3. Implementation Plan (Task List)

- [x] Write item 5's tests; see the ordering test fail at Start (all three at 0.1).
- [x] Items 1–3; run the scanner, router and new tests.
- [x] If `test_router_wiring.py:175` fails, re-express it to the rule's value (computed in the test, not typed) and name it in PROOF.md.
- [x] Commit by explicit path, then run the oracle (host job).

## 4. The Negative Space (Constraints)

- **DO NOT** raise any default step: the `min` is the rule (TQ1 A).
- **DO NOT** change ADR-0017's cutoff, `CUTOFF_K_ANG_DA`, the clip or an explicit step's check.
- **DO NOT** apply the rule to a direction with an angle or dihedral.
- **DO NOT** tune `K_INIT` (5.8 is TJ's), and **DO NOT** file lore (R34: resolve files ADR-W05).
- **DO NOT** run a scan on GFN2 or any panel run.
- **DO NOT** edit a frozen tool under `research/cores/v0.7.0/tools/` or a committed record to follow the rule (R39). The frozen `measure.py` passes `initial_step=None`, so its item 2 and `measure_2r.py` take the rule. Resolve's simulation found that their surrogate runs keep 0.2 Å (C–C, m_w 24 Da, lighter than the anchor), and the frozen-tool tests pass unedited. Their settings records are unchanged (`initial_step: None`, `default`). Their four committed GFN2 scans record `initial_step_resolved: 0.1`; a re-run would start at 0.083 (ni_oa_arcl), 0.070 (pd_oa_arcl), 0.069 (rh_52_re) and 0.094 Å (measure-2r pd_oa_arcl). They stay records of the library they ran on, and none is re-run in v0.7.0.
- **DO NOT** stage another seat's file.

## Proof contract

- [x] `tests/unit/test_scan_initial_step.py`: every test PASSED. PROOF.md quotes the three panel values and the ordering test FAILED at Start.
- [x] `git diff --exit-code <Start> -- tests/unit/test_bisection_scanner.py tests/unit/test_scan_acceptance.py` exits 0, and both PASSED.
- [x] Any re-expressed test (only `test_router_wiring.py:175` is foreseen) is named with its old and new assertion.
- [x] `git diff --exit-code <Start> -- research/cores/v0.7.0/` exits 0 (R39: no frozen tool or record changes).
- [x] The oracle exits 0 on the committed tree.

## Source material

- Mission §2.4 R32 (C1, F3, F12, F15), R33 (TJ's labels); ADR-0017.
- `spec/active/Draft_PRD.md` §5.4 and Q1; `spec/active/RedTeam_Report.md` §5.4 (F3, F15) and TQ1.
- `src/eta_tsopt/scan/cutoff.py`, `src/eta_tsopt/scan/bisection.py` (`_Setup.__init__`, `_setup`), `src/eta_tsopt/router/universal.py` (`_scan`, `_reaction`).

## Intent visual

N/A (non-visual slice).

## Status

- compiled (R32 batch 1); replanned R39 (the frozen tools: negative space, proof contract)

## Dependencies

- OPR.0.7.0.38 (38-r32-panel-tooling): the `pd_oa_arbr` and `pd_oa_ari` fixtures the ordering test reads; R32's build order.
