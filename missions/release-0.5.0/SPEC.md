---
id: OPR.0.5.0
mission: release-0.5.0
stage: wip
verified: "2026-12-06 against scaffold (hyper_scope mission create)"
created: "2026-12-06"
intent: "Add the motif-indexed TS prior engine (src/eta_tsopt/library/): canonical 1-shell motif keys, a MotifEntry table in which every shipped value carries a verifiable citation, a deterministic miner over Transition1x-format and XYZ-triplet data, a reactant/product graph diff, and Tier 1.5 seeding (A6a unshifted, A6b Hammond-shifted) that hands a collision-free constrained seed to Subspace2NProber."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: [ADR-0002, ADR-0005, ADR-0006, ADR-0008, ADR-0012, ADR-0013, ADR-0022, ADR-0030, ADR-0031, ADR-0034, ADR-0036, ADR-0037, ADR-0038, ADR-0039, ADR-0040, ADR-0041, ADR-0042]
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.5.0, Motif-Indexed TS Prior Table & Tier 1.5 Seeding

## Intent

Add the motif-indexed TS prior engine, `src/eta_tsopt/library/`. It has five parts:
- canonical 1-shell motif keys;
- a `MotifEntry` table in which every shipped value carries a checkable citation (TJ's go);
- a deterministic miner over XYZ triplets and Transition1x-layout HDF5;
- a reactant/product graph diff;
- Tier 1.5 seeding: A6a unshifted, A6b Hammond-shifted. It hands a collision-free constrained seed to `Subspace2NProber`.

> **How to read this mission.**
> - **Author.** Written by `spec-resolve@ts-hacf` (stage row `qitem-20261206221153-ab4a879c`,
>   model `claude-opus-5-5`) from the architect's draft and the red team's 21 findings.
> - **§5 is the design annex.** Every slice is compiled from it. A builder who finds a slice
>   silent on a point reads §5.
> - **Findings.** Each one's decision is in §2.3, keyed `F1`–`F21`.
> - **TJ's questions.** Q1–Q5, F4 and F7 are all OPEN. The mission is compiled on each
>   recommendation. §2.2 names the slices that each non-recommended answer would replan. Only
>   slice 05 depends on the shipped values (Q1, Q2, F4, F7).
> - **Sources and prototypes.** The literature and dataset records resolve captured are in
>   `~/.hacf/ts-hacf/sources/v0.5.0/` (`CAPTURE.md`). The throwaway prototypes are in
>   `~/.hacf/ts-hacf/drafts/release-0.5.0/proto/` (`EVIDENCE.md`). Every figure in them is a
>   **prototype** figure.
> - **The release gate.** It is in §5.12, verbatim. The lead runs it at release.

## 1. Introduction & Goals

**Problem.** Some reactions have known reactant and product connectivity but no 3D template.
Tier 2 (the v0.3.0 probe) needs active coordinates and a start near the saddle. The v0.4.0 blind
baselines need nothing, but use none of the chemistry that is known.

**Solution** (`docs/handoff/v0.5.0.md`, "the handoff"):
1. Read the bond changes off the R/P graphs.
2. Look up where those bonds sit at a TS in a table indexed by local chemistry, never by bare
   element pair.
3. Build a 3D seed with the reacting bonds held at those values.
4. Hand the seed to `Subspace2NProber`.

**TJ's go, verbatim** (advisor row `qitem-20261206215355-17415bc5b3c3f3f5`,
`~/.hacf/ts-hacf/inputs/v0.5.0/tj-go.md`):

> "Go, cited priors (Rec)"

The go row adds:
- every table value carries a literature citation, "never from memory or model recall";
- "A value with no citation you can verify stays out of the table and goes on the page as a gap";
- the verdict page and the push are on his word.

**Audience.**
- Eta-RxnCat, which imports TS.
- The v0.6.0 router, which will choose Tier 1.5. v0.5.0 wires no router.

**What v0.5.0 does on its own three reactions** (F1, decided in §2.3). With the shipped table
built on the recommendations:
- **Cl⁻ + CH₃Cl** is seeded from L1, if F7-A;
- **Pd(PH₃)₂ + PhCl** is seeded from L3–L5;
- **Diels-Alder** is seeded from L2. TJ supplied the PDF, and resolve captured it in replan R3
  (§5.7). Before R3 it was a gap.

The page reports this count from the shipped table, not from the test table.

## 2. Confidence Mandate

**Score: 9/10.**

**What was measured** (prototypes, §5.13):
- **The fixtures.** The SN2 and Pd recipes give exactly the forming and breaking sets of §5.3,
  with every pair clear of its 1.30 threshold by the stated margin (P1). The committed
  Diels-Alder pair passes the same margins.
- **The keys.** The golden key strings in §5.2 are the prototype's output on those fixtures (P1).
- **The seed.**
  - **Surrogate.** On all three reactions it enforces the active bonds to ≤ 8e-9 and relaxes.
    It is collision-free: non-bonded ≥ 1.81 Å, bonded ≥ 0.927 of the covalent sum.
    `Subspace2NProber.probe` accepts it (P2).
  - **F2.** Keeping a 178° Cl–C–Cl angle reproduces the prober's `ValueError` (P2).
  - **The cost.** It is set by the coordinate code that v0.5.0 does not touch (P3).
- **The sources.** L1 and L3–L5 were re-read from captured copies, with sha256 (§5.7). L2 was
  captured from TJ's PDF and read in replan R3.

**What holds it below 10.**
- TJ's seven rows (Q1–Q5, F4 and F7) were compiled on their recommendations. All are now
  answered A, the Rec (relays `qitem-20261206233340-15968910` and
  `qitem-20261206233520-acf38453`; recorded in slice 05 by replan R3), so no replan follows from
  them.
- The Transition1x child-group names and its energy unit are not printed in the paper's text or
  Fig. 2 (§5.6). Slice 05 reads them from the file at its first host step, under a stop rule.
- The prototypes are not the shipped code.

**Questions needed to reach 10:** TJ's seven open rows, already asked. No new question is needed
for TJ: F1, F2 and F3 are mechanical (§2.3), and `update-for-tj` row
`qitem-20261206224337-428ee286637a2be1` tells him, along with L2's unretrievable source.

### 2.1 The person's decisions (binding for this mission; quoted)

| # | Decision (verbatim) | Row | Compiled here as |
|---|---|---|---|
| Go | **"Go, cited priors (Rec)"** (12-06 ~22:00Z) | advisor `qitem-20261206215355-17415bc5b3c3f3f5` | This mission. Scope is the handoff. Every shipped value is cited and checkable (§5.7), and the rest are gaps. |

The standing rules in that row also bind:
- the clean room;
- science questions go to TJ and are not delegated;
- README changes beyond the status and Built lines go on a page first;
- every page figure is labelled **prototype** or **audited**;
- host jobs run below eta.

### 2.2 TJ's open questions (compiled on the recommendation; none blocks this row)

Each row is relayed by `advisor-lead@kernel`. "Replans" names the only slices a non-recommended
answer reopens; the other slices stand under every answer.

| Q | Decision | Row | Compiled as | A non-Rec answer replans |
|---|---|---|---|---|
| Q1 | Ship stats mined from Transition1x | `qitem-20261206215900-4a42bd5ad1c3b05a` | **A (Rec):** mined entries ship, with attribution, through slice 05's host job. | **B:** slice 05 only. Its host job and mined merge are dropped; the miner still ships (slice 03 unchanged). **C:** the same, and slice 03 is unchanged too (it is tested on synthetic data only either way). **Slice 05's download step waits for TJ's answer** (§5.6). |
| Q2 | What counts as a citation | `qitem-20261206215901-e6b44cd627ced2f3` | **A (Rec):** `lit` or `mined` provenance records (§5.7). | **B:** slice 05 only (no mined merge). **C:** slice 05 only (no `lit` entries; L1 and L3–L5 become gaps). The schema accepts both schemes under every answer. |
| Q3 | Source of `hammond_slope` | `qitem-20261206215903-2bfc7d63836b631a` | **A (Rec):** Theil-Sen slope mined when n ≥ 30 and the ΔE spread is wide enough, else 0.0 (§5.6). | **B:** slices 03 (the slope rule) and 05. **C:** slice 04 (A6b and its AC3 half removed) and 03 (no slope fit). |
| Q4 | Who flips `approved`; lookup strictness | `qitem-20261206215904-d99bc8d25527aeab` | **A (Rec):** only TJ approves, lookup uses every entry and reports the flag, `require_approved=True` is available (§5.4). | **B:** slice 01 (the default becomes `require_approved=True`) and 04 (the default of `seed_tier15`). **C:** slices 01 (drop the field) and 05. |
| Q5 | Which surface proves AC3 (corrected to Pd(PH₃)₂ + PhCl, update row `qitem-20261206221122-6175aa6d39670c83`) | `qitem-20261206215906-d97ec8dd60364ee1` | **A (Rec):** surrogate unit tests + a GFN2 `acceptance_xtb` host run at release. | **B or C:** slice 04 only (drop the GFN2 test, or move AC3 to it). |
| F4 | Uncited literature bounds | `qitem-20261206221052-2da07e667c5b181a` | **A (Rec):** `min_bound`/`max_bound` are `None` on literature entries (§5.1). | **B or C:** slice 05 only. The schema's bounds are `float | None` under every answer, so slice 01 stands. |
| F7 | L1's CC BY-NC-ND source | `qitem-20261206221054-0faab750a1df1de1` | **A (Rec):** L1 ships, its licence in provenance and on the page. | **B:** slice 05 only (L1 becomes a gap, and SN2 has no shipped prior). **C:** as A, plus a page note. |

**Build order follows the questions.** Slices 01–04 are the unblocked work: the schema, the key,
the matcher, the graph diff, the miner on synthetic triplets and the seed. Slice 05, which holds
every shipped value, is last.

### 2.3 Red-team findings: decision per finding

All 21 are decided: 18 are **resolved**, 2 are **out of scope** (F9's charge part, and F17), and
F4 and F7 are **resolved on TJ's recommendation, pending his answer**. None is accepted as a
standing risk. Part B (the per-section analysis) is folded in where it raised a point (marked
"Part B").

| F | Sev | Decision | Where |
|---|---|---|---|
| F1 | high | **Resolved (mechanical).** <br>• **Bonds are required, angles and dihedrals optional.** Tier 1.5 needs a prior for every forming and breaking **bond** (at an allowed level, F3). Without one it returns `no_prior`, naming the missing keys. <br>• A coupled angle or dihedral is enforced only when it has a prior and passes F2. Otherwise it stays free, and the result lists it in `unseeded` (no prior) or `excluded` (F2), with its key. <br>• **Why this is not TJ's:** the handoff (§3) says what to hold at q_target and is silent on a missing prior. The draft's "any miss → `no_prior`" was the architect's [architect] rule. Seeding the cited bonds and leaving uncited angles free invents no value. TJ is told on the update row. <br>• **The GFN2 gate** runs on the **shipped** table. A reaction it cannot seed is printed `table=shipped no_prior keys=[…]` and then run on the test table, so GFN2 still checks the mechanics. <br>• **§8 counts** how many of the three AC reactions the shipped table seeds. | §5.5, §5.12, §8, slices 04, 05 |
| F2 | high | **Resolved (mechanical; no change to the audited prober).** <br>• An angle is dropped from the active set before `enforce` unless its target t satisfies `DELTA_ANGULAR_RAD < t ≤ radians(LINEAR_ANGLE_DEG) − DELTA_ANGULAR_RAD`. Those are the prober's own constants, so its ± displacement stays inside (0°, 175°]. A dropped angle goes in `excluded` with reason `near_linear`. <br>• `Tier15Seed.ready_for_probe` re-checks the prober's angle preconditions at `seed.x`. <br>• **Tests.** The SN2 seed with a synthetic 178° angle prior excludes the angle, and `probe` returns without `ValueError`. The prototype kept that angle and reproduced the `ValueError` (P2). <br>• `probe/` is not edited. | §5.5, slice 04 |
| F3 | high | **Resolved (mechanical hardening; TJ's fallback order unchanged).** <br>• `MotifTable.lookup` implements TJ's three levels exactly and reports the level used. <br>• `seed_tier15(..., max_fallback_level=1)` seeds **only from exact hits by default**. A caller opts in to levels 2 and 3. Each primitive's level is in the result. <br>• **Why:** with the shipped table, every level-2 hit crosses a mechanism (Pd + CH₃Cl → L1's SN2 value, red team F3). <br>• **Test:** the query key `C_sp3_cn4--breaking:ring3--Cl_term_cn1` hits L1's key at level 2 in `lookup`, and is a `no_prior` miss in the seed at the default. <br>• The order itself (exact → no ring_tag → element + cn) is not changed. | §5.4, §5.5, slices 01, 04 |
| F4 | high | **Resolved on TJ's Rec, A; OPEN** (row `qitem-20261206221052-2da07e667c5b181a`). <br>• `min_bound` and `max_bound` are `float | None` in the schema (slice 01), so every answer fits. <br>• Literature entries ship `None`, and A6b's clip skips a `None` side. <br>• Mined bounds are the rule in §5.6, labelled `"bounds": "rule:min-iqr,max+iqr"` in provenance. <br>• **B or C** replan slice 05 only. | §5.1, §5.6, §5.7, slice 05 |
| F5 | high | **Resolved.** <br>• **Each `lit` record carries** the retrieval URL, the locator, `read_from` (`table_text` or `figure_image`), the quote, and the sha256 of the artifact read. The artifact is captured outside the repo, in `~/.hacf/ts-hacf/sources/v0.5.0/`. <br>• **Re-read by resolve with captures:** L1 (Table 1, XML) and L3–L5 (Fig. 4 PNG, read by eye: **figure** values, said so in the record). <br>• **L2 could not be fetched** by the red team or by resolve (§5.7). It ships only if slice 05's builder captures and reads it by one of the listed routes. Otherwise it is a gap. Nothing is typed from the draft. <br>• **The check is mechanical:** `tools/check_priors.py` (§5.7) re-hashes each captured artifact. It re-finds a table quote in the captured XML's named row and column, and lists the figure values for the person to view. <br>• **A source the audit cannot fetch** is checked from the capture (sha256 plus the quote). A missing or mismatched capture fails the gate. | §5.7, §5.12, slice 05 |
| F6 | high | **Resolved.** <br>• The HDF5 reader walks the top group `data` only, and never `train`, `val` or `test`. <br>• Each reaction group under `data/<formula>/` is counted once. <br>• There is no hash de-duplication: a product that is another reaction's reactant belongs to two different reactions. The paper's `hash` dataset is not used, and the docstring says so. <br>• **AC1's HDF5** is written by the test with `train`/`val`/`test` as `h5py.SoftLink`s into `data`. The test asserts that `sample_count` equals the data-only count. | §5.6, slice 03 |
| F7 | high | **Resolved on TJ's Rec, A; OPEN** (row `qitem-20261206221054-0faab750a1df1de1`). <br>• L1 ships. Its `lit` record carries `licence: "CC-BY-NC-ND-4.0"`, and the page lists every source's licence. <br>• **B** replans slice 05 only: L1 becomes a gap. | §5.7, slice 05 |
| F8 | medium | **Resolved.** <br>• **The signature** is in §5.5. <br>• **The coarse relaxation.** The seed relaxes on the **caller's** objective to a coarse `fmax=FMAX_PHYSICAL`, with the active primitives frozen. This clears collisions, so the collision check runs on the caller's surface. <br>• **The fine relaxation.** The prober's default `pre_relax=True` then tightens to `FMAX_PROBE`. That is a continuation, not a repeat. The docstring says to keep `pre_relax=True` unless the caller passed `fmax=FMAX_PROBE`. <br>• The surrogate and GFN2 checks are stated separately (§5.11). | §5.5, slice 04 |
| F9 | medium | **Resolved, except charge.** <br>• **The full hyb table and the canonical rules** are pinned in §5.2. Because `hyb` is a function of (element, cn), the key carries no information beyond element and cn. The labels only make it readable, and the rule says so. <br>• **Golden literal key strings** are asserted for all three fixtures (§5.2), so a key bug fails the test. <br>• **The charge part is out of scope.** Per-atom charge cannot be read from geometry, and TJ's key format has no charge field. Cl⁻ cn0 and a Cl radical cn0 share a key, and §7 R3 says so. | §5.2, slices 01, 02 |
| F10 | medium | **Resolved.** <br>• **The states.** Both Pd and SN2 use separated reactants. The recipes (§5.3) use RDKit ETKDG seed 20261206 + MMFF for the organic fragments, Pyykkö covalent-radius sums for the Pd bonds, and a placement rule. No third-party geometry is used. <br>• **The margin test:** every pair is ≤ 0.90 × its 1.30 threshold if bonded, and ≥ 1.10 × if not, in R and in P. The prototype gives 0.782–0.789 and 1.132–1.387. | §5.3, slice 02 |
| F11 | medium | **Resolved by the lead** (update row `qitem-20261206221122-6175aa6d39670c83`): Q5 now names Pd(PH₃)₂ + PhCl (21 atoms). The PhCl choice is listed for TJ's page. | §2.2 |
| F12 | medium | **Resolved.** <br>• **The test, reworded:** the JSON's entries hold only the schema's scalar fields and `provenance` strings. No field is a list of numbers, and no key is named `positions`, `coordinates`, `coords`, `xyz` or `geometry`. <br>• **A shipping floor:** a mined entry ships only with `sample_count ≥ MIN_SHIPPED_MINED_SAMPLES = 10`, a stated rule. Smaller ones go on the page as gaps. | §5.6, slices 03, 05 |
| F13 | medium | **Resolved.** h5py goes in the `dev` group (so the dev profile gates it) **and** in the optional extra `mining`. The dev environment is a superset of base + `mining`. `tools/licence_gate.py` is unchanged. | §5.6, slice 03 |
| F14 | medium | **Resolved.** <br>• AC3's A6b test asserts that at least one primitive has a target different from A6a by ≥ 1e-3 Å. It also asserts at least one where the clip binds. The test table carries non-zero slopes and a binding bound for that. <br>• `Tier15Seed` records `delta_e_rxn_eh` and `delta_e_source` (`caller` or `single_point`). <br>• A non-finite ΔE stops with `invalid_delta_e` (Part B). | §5.5, slice 04 |
| F15 | low | **Resolved.** <br>• **Determinism.** HDF5 names are iterated `sorted`, the XYZ directory listing is sorted, keys are sorted, floats are rounded to 6 decimals and dumped with `json.dumps(sort_keys=True, indent=1)`, and nothing iterates a set. <br>• **The download** checks Figshare's MD5 `faab0413cf6b042b6d50e6272dea9a8c` before recording the sha256, and keeps the file outside the repo. <br>• **No network** is enforced by a `no_network` fixture that patches `socket.socket.connect`. Every v0.5.0 test module uses it. | §5.6, slices 01–05 |
| F16 | low | **Resolved.** A bonded floor (pairs bonded in R or P): ≥ `BONDED_FLOOR_RATIO = 0.6` × the covalent-radius sum, a stated rule. The prototype minimum is 0.927. | §5.5, slice 04 |
| F17 | low | **Out of scope.** The handoff does not define `concerted`. v0.5.0 accepts it in the key grammar and emits it for no bond. Defining it is TJ's science for a later version, and it is on the page as a known limit. | §5.2, §7 R4 |
| F18 | low | **Resolved.** `LookupResult` carries the entry's `theory` (from its provenance), and the page lists the level of theory per key. | §5.4, slices 01, 05 |
| F19 | low | **Resolved.** Each provenance string is one JSON object (`json.dumps(…, sort_keys=True)`), so `;` and `=` need no escaping. `provenance: list[str]` stays as TJ's schema has it. | §5.7, slice 01 |
| F20 | low | **Resolved.** The DataCite, Figshare and paper records were re-captured with sha256 (§5.7). Slice 05 copies the record excerpts into `research/transition1x-licence.md`. | §5.7, slice 05 |
| F21 | low | **Resolved.** v0.5.0 uses `tests/data/diels_alder/reactant.xyz` + `product_nearest.xyz`, and cites ADR-0034. | §5.3, §5.10 |

**Part B points, also decided:**
- **Lookup levels.** Level 3 keeps `action` and both cn. A level that matches more than one
  entry is `ambiguous` and picks none (§5.4).
- **The `approved` flag** has a mechanical check: an entry with `approved=True` needs an
  `approved` provenance record (§5.4).
- **The seed diagnostics** carry `IDPPPath.converged` and `perturbed_images`.
- **AC2 also asserts** the coupled angle and dihedral set.
- **The SN2 charge** of −1 is set in the GFN2 template.

### 2.4 Replans

| R | Slices changed | Trigger | Change | Evidence | Trailer |
|---|---|---|---|---|---|
| R5 | **New slice 06-provenance-hygiene (OPR.0.5.0.6).** Slice 05 (audited, b3c87b2) and slices 01–04 are unchanged; none of their specs or test files is edited. Annex §5.6, §5.7, §5.12 and §5.15 gain R5 bullets. | TJ's v0.5.0 verdict (advisor row `qitem-20261207042727-7f01e72b`: Q1 "Fix paths first, then push (Rec)", Q3 "Credit, no licence claim (Rec)") and his addendum (row `qitem-20261207043320-98c8946e`: the whole push free of absolute home paths), on the lead's row `qitem-20261207042900-b34b0175`. Each of the 267 shipped mined records stores `"miner": "eta_tsopt 0.4.0"` (mined before the bump, e5b27da) and a `command` with two absolute home paths (the input and `--out`). The six `lit` records hold file names, DOIs and URLs only (resolve checked). Slice 05's merge ran from an uncommitted script (audit deviation 5; NOTES errata). | **The rules:** <br>• **R5-P, the record rule.** No shipped provenance string is absolute or a home path (starts with `/`, `~` or a drive letter; or contains `/home/`, `/Users/`, `/root/`, `~/` or `$HOME`; an `--opt=value` element's value too). The miner is **not** edited: it records argv as given, and slice 03's audited AC1 asserts exactly that. The rule is met by calling the miner from the run root `$HOME/.hacf/ts-hacf` with relative paths, and enforced by the tool and the guard test. AC1's two lines and the `MINER … sha256=` input hash do not move; the mine's `output_sha256` (was `4a71e4de…73300`) and the shipped table's bytes do, re-pinned in `RUN.md` and on the page. <br>• **R5-V and the re-mine.** Every mined record's `miner` equals `eta_tsopt <__version__>`. Faithful means a run that happened: a re-mine with the 0.5.0 code, never an in-place rewrite. A check proves the new output equals the old except `command` and `miner`. <br>• **R5-M, `tools/merge_priors.py`:** 7(f) as R4 wrote it, committed and tested; it refuses R5-P and R5-V failures. <br>• **R5-G, the guard test** `tests/unit/test_shipped_priors_r5.py::test_shipped_table_hygiene`. <br>• **The data licence (TJ's Q3).** Finding: "MIT, single-source, uncontradicted" (DataCite on both DOIs; Figshare's field empty on both; the article page not retrievable; no LICENSE in the loader repository). Not a confirmed open licence under the lead's rule, so the builder stops before mining until TJ answers; `--licence` per answer is in slice 06 item 2. <br>• **Credits:** TJ's line, verbatim, no licence named. <br>• **The home-path scan** covers the whole tracked tree; the lead redacts older files in one marked commit and re-runs it before the push. | Captures in `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md`, "Captured for replan R5" (sha256 each). `miner.py` `main` (argv recorded as given); `tests/unit/test_motif_miner.py` AC1 (`record["command"] == [..., *argv]`); `tools/check_priors.py` (first `output_sha256:` line of `RUN.md`); `RUN.md` (`shadowed=0`, `filled=0`). | `HACF-Replan-Of: OPR.0.5.0.5` |
| R4 | 05-shipped-priors (OPR.0.5.0.5): new item 0a; items 4, 6, 7(b)–(f) and 9; the task list and proof contract; `hacf_touches` adds `tests/unit/test_motif_miner_r4.py`. Annex §5.6 and §5.7 only where they govern slice 05. Slices 01–04 are audited and unchanged; item 0 (b96d638) and the literature state (50fdcd4) stand. | The builder's halt (`qitem-20261207020742-e2755cce`) and follow-up (`qitem-20261207024630-6942d90a`), on the lead's row `qitem-20261207024658-6b9f96d8`. Host job `ts-v050-t1x-layout` (exit 0, in `RUN.md`): a reaction group holds four datasets (`atomic_numbers`, `positions`, `wB97x_6-31G(d).energy`, `wB97x_6-31G(d).forces`) beside three child groups `reactant`, `transition_state`, `product`, and each child's energy dataset is `wB97x_6-31G(d).energy`. The miner reads `child["energy"]`, so every reaction would be a `read:` skip and R3-E would exit 1. Item 7(f) put a precedence loser's key in `gaps`, which `test_shipped_table_provenance`'s disjointness check refuses. | **The rules**, all mechanical: <br>• **R4-N:** `read_t1x_hdf5(..., energy_dataset="energy")` and `--energy-dataset`, default `energy`, so slice 03's fixtures and AC1 are byte-identical. An empty name or one with `/` is an argument error (exit 2). R3-E's message also names `--energy-dataset`. `positions` and `atomic_numbers` keep fixed names: the file uses them, and R3-R already checks `positions[0]`'s shape. Tests in a new `test_motif_miner_r4.py`. <br>• **7(b):** children are child **groups**; reaction-level datasets do not count. Pinned `reactant`, `transition_state`, `product`. The empty "first three energies" line is dropped, not re-run. <br>• **7(c):** `--energy-unit eV`, cited to `t1x_loader_README.md` (sha256 `7a42aa9a…`, 2026-12-07): "wB97x_6-31G(d).energy: total energy of molecule in eV." The README describes the loader's dictionary key, whose name equals the HDF5 dataset's; that shared name is the link. The paper, Figshare JSON and file `attrs` state nothing. <br>• **7(e):** the full command with the pinned names, `--ram-mb 8192` (a ceiling: one capped `theilslopes` is about 126 MiB; the triplets are tens of MiB). <br>• **7(f) vs disjoint keys:** a gap is a key that ships no value, so the keys stay disjoint. The precedence loser is dropped and recorded as a `SHADOWED` line in `RUN.md` and on the page, never in `gaps`. A shipped mined entry on a gap key removes the gap (`FILLED`), and item 6 accepts an item-4 key as a gap or a mined key. Below-floor keys are counted only. <br>**Unchanged:** R3's rules, every TJ answer, the precedence thresholds, the schema, and `check_priors`. | `RUN.md` (`~/.hacf/ts-hacf/mined/v0.5.0/`): the layout listing, `ts-v050-t1x-posunit` (median C–H 1.0945 Å). `CAPTURE.md`: `t1x_loader_README.md` row; its sha256 re-checked by resolve. `tests/unit/test_shipped_priors.py` line 93 (the disjointness assert). `miner.py` `_read_child` at b96d638. | `HACF-Replan-Of: OPR.0.5.0.5` |
| R3 | 05-shipped-priors (OPR.0.5.0.5): new item 0; items 1–7 and 9; `hacf_touches` adds `library/miner.py` and `tests/unit/test_motif_miner_r3.py`. 03-motif-miner (OPR.0.5.0.3, audited at 4ec066d) is **not** re-opened, and its SPEC and test file are not edited. Slices 01, 02 and 04 are unchanged. | Slice 03's handback (`qitem-20261206235455-ccf905e9`, "Spec gaps I did not decide") and audit (`qitem-20261207001249-784d3241`, ruling 7 and "spec gaps: confirmed"), on the lead's row `qitem-20261207001340-6ad69b08`. As audited, the miner: aborts the run on a `CoordinateError`; aborts on a bad HDF5 reaction; maps Z = 0 to `Og`; uses O(n²) memory in `theilslopes`; takes a plain median and IQR of dihedrals straddling ±π, with bounds that can leave (−π, π]. Two facts also arrived after 05 was compiled: TJ had Transition1x pre-fetched (advisor `qitem-20261206235159-fbfde469d88613f7`), and he supplied the L2 PDF (advisor `qitem-20261206233846-aeb7dc4f8ab71977`). | **The rules** (§5.6 "R3", slice 05 item 0), all mechanical: <br>• **R3-C:** a `CoordinateError` (or a non-finite value) at the TS skips the triplet as `coordinates: <msg>`. <br>• **R3-R:** with `skips=[…]`, a bad HDF5 reaction becomes `read: <msg>` (a missing child or dataset, a Z mismatch, Z out of range, a bad shape, a non-finite number). File-level faults still abort, and the XYZ reader stays strict (the caller's curated input). <br>• **R3-Z:** Z is checked against 1..118. <br>• **R3-S:** `MAX_SLOPE_SAMPLES = 2000`. Above it, Theil-Sen runs on the strided subsample `(i·n)//2000`; the gate and the median, IQR and bounds use all n. <br>• **R3-D:** dihedrals are summarised in the largest-gap frame, the median is returned to (−π, π], and the bounds are clipped to [−π, π], as angles are to [0, π]. <br>• **R3-E:** an all-skipped run exits 1. <br>**TJ's values are kept.** The slope is still Theil-Sen (Q3-A), measured within memory. The bounds are still min − IQR, max + IQR (F4-A) on the circle, so the labels `"theil_sen"` and `"rule:min-iqr,max+iqr"` stand. **No schema change.** <br>**Slice 05 also:** <br>• verifies the pre-fetched file in place of downloading it; <br>• records TJ's seven Rec answers in place of the stop check; <br>• fills L2 (Black et al. 2012, Table 1, R1 at 298 K, "C─C distance at saddle point (Å)", 2.27, B3LYP/6-31G(d)) from the captured PDF, as `table_text` checked by eye (the tool does not parse PDFs); <br>• adds the Q3 caveat to the page; <br>• calls `python -m eta_tsopt.library`. | `proto/r3/r3_slope_cap.py`, `.out`: peak +126 MiB at n = 2000 and +504 MiB at 4000, against about 300 GiB extrapolated to 1e5. The full slope falls inside the capped fit's 95 % CI in 12 of 12 cases, and the capped slope inside the full fit's in 8 of 12, with the largest difference 0.07 Å/Eh. Below the cap the result is identical. `r3_circular.py`, `.out`: a set about π with sd 0.1 gives a plain median of 3.006, an IQR of 6.16 and bounds ±9.30, against circular 3.129, 0.114 and (2.776, π). A set that does not straddle gives exactly the plain values, and the rule is permutation-invariant and rotation-equivariant. `r3_failures.py`, `.out`: on the audited code, a coincident-atom TS aborts the run, and Z = 0 maps to `Og`. PROTOTYPE. L2: `CAPTURE.md` "Captured later", sha256 `82af4413…`. | `HACF-Replan-Of: OPR.0.5.0.5` |
| R2 | 02-motif-diff (OPR.0.5.0.2), item 5 and item 7. Built at 9a57708, not yet audited. | The builder's deviation 1 (`qitem-20261206231920-00d59bb7`), on the lead's row `qitem-20261206231939-0b0cff36`. Item 5 took the first sorted (k, m) whose (k, i) lay on some ring, so m was the lowest-index neighbour of j. `test_key_invariance` failed on a DA permutation, where an H on j sorted first. The builder added "(m, j) on some ring". | **The rule** (§5.2, slice 02 item 5). The candidates are the (k, m) of P-neighbours, k ≠ m, that lie on a smallest cycle through (i, j): the shortest k–m path in R ∪ P minus {i, j} has s − 3 edges. The pick is the smallest canonical key, then the smallest canonical atom tuple. No candidate means no dihedral. <br>**The builder's rule is not enough.** "(k, i) and (m, j) each on some ring" still lets either atom sit on a ring that does not contain (i, j), and still takes the first by index. In norbornene (cyclopentadiene + ethylene) it gives two different keys under permutation, depending on whether the bridge CH₂ or the sp² carbon sorts first. R2 gives one. So `matcher.py` at 9a57708 does **not** meet R2. That is a finding for slice 02's audit: the builder amends the pick and adds item 7's new test. <br>**Unchanged:** the goldens and atom sets on all three fixtures (DA candidates are exactly (1, 0, 5, 4) and (2, 3, 4, 5)), and slices 01, 03, 04 and 05. <br>**Test added:** `test_dihedral_pick_is_numbering_independent` (graph only). | `proto/r2/r2_dihedral_pick.py`, `.out` (norbornene: builder 2 keys, R2 1 key, over 200 permutations); `r2_fixture.py`, `.out` (the committed fixtures). PROTOTYPE. | `HACF-Replan-Of: OPR.0.5.0.2` |
| R1 | 02-motif-diff (OPR.0.5.0.2); 05-shipped-priors (OPR.0.5.0.5). 01-motif-schema (OPR.0.5.0.1, audited) is not re-opened. | Slice 01's audit (`qitem-20261206230418-2ed9839b`, PASS at de00403) found two spec gaps; the lead's row is `qitem-20261206230441-cc6d5f87`. **(1)** Reversal-canonical angle and dihedral keys (§5.2, ADR-0036) were never carried into `parse_key`: a reversed key parsed, missed at every lookup level, and both orientations loaded as two entries. **(2)** A shipped table accepted an entry whose only record was `approved`, under either `approved` value. TJ's go ("Go, cited priors (Rec)") forbids an uncited value. | **Gap 1, the comparison pinned.** Orientation is the smaller **tuple of descriptor strings** (Python `str` order), the rule bond keys already use. So `C_sp3_cn4` < `C_sp_cn2` and `Pd_sd_cn10` < `Pd_sd_cn9`: a canonical form, not a chemical order. When the forward and reversed tuples are equal, both give the same key, and the atom-index tie decides only the primitive's atom order. One function, `schema.canonical_order`, is used by `parse_key` and by slice 02's emitter. <br>**Gap 2.** Every entry needs a `lit` or `mined` record (`synthetic` also counts in the synthetic load), whatever `approved` is. `check_priors` checks the same per entry (`FAIL:uncited`). <br>**Where.** Both code changes are in slice 02 (item 9): exactly three edits to `library/schema.py`, namely (a) `canonical_order`, (b) the reversal check in `parse_key`, (c) the citation check in `_check_entry_records`, each with its docstring. Tests go in a new `tests/unit/test_motif_schema_r1.py` (item 10). Slice 01's test files are **not** edited and must pass unchanged. Slice 05 adds the tool check and two test cases. <br>**Annex:** §5.2, §5.7, §5.15. No pin, value, citation or golden key changes; the golden angle and dihedral keys are already canonical. Slices 03 and 04 are unchanged. | `proto/r1/r1_patch.py`, `r1_probe.py`, `r1_probe.out` (PROTOTYPE): with the rules patched in, slice 01's two test files pass (108), the auditor's reversed angle is refused, and an approved-only entry is refused under both loads and both `approved` values. | `HACF-Replan-Of: OPR.0.5.0.1` |

## 3. Scope

### 3.1 In scope
1. **`src/eta_tsopt/library/`:**
   - `__init__.py`;
   - `schema.py`: `MotifEntry`, the provenance records, `MotifTable`, `LookupResult`;
   - `matcher.py`: graphs, `diff_reactant_product`, keys;
   - `miner.py`: the miner and its CLI;
   - `seed.py`: `seed_tier15`, `Tier15Seed`;
   - `data/motif_priors.json`, the shipped table with its gap list.
2. **`tools/check_priors.py`**, the mechanical citation check, and
   `research/transition1x-licence.md` (F20).
3. **h5py** in `dev` and the `mining` extra (F13), and the `uv.lock` update.
4. **Fixtures**, under `tests/data/`:
   - generated in the repo: `tests/data/sn2_cl_ch3cl/` and `tests/data/pd_phcl/`;
   - the test-only `tests/data/motif_priors_test.json`, labelled synthetic;
   - the Diels-Alder pair is reused (F21).
5. **Tests:** AC1–AC3 as unit tests, and the AC3 GFN2 acceptance test under `tests/acceptance/`.
6. **Host jobs:**
   - the Transition1x download and mining run (slice 05, Q1-A);
   - the GFN2 gate at release.
7. **At release (the scribe):** the README status and Built lines, the CHANGELOG and the roadmap.

### 3.2 Out of scope
- **No changes to** `GeodesicMinimizer`, `GeodesicInternals`, `IDPPInterpolator`,
  `Subspace2NProber`, `tools/licence_gate.py`, or anything in `coords/`, `opt/`, `probe/`, `scan/`
  or `calculators/`. The v0.3.0 probe guard is **not** changed (F2).
- **Not built:**
  - **`empirical_k_eff`:** stays `None`. Transition1x has no Hessians, and no cited source is in
    hand.
  - **`concerted`:** never emitted (F17).
  - **Per-atom charge** in keys (F9).
  - **Bond orders and aromaticity.**
- **Not done:**
  - **The router:** v0.6.0's.
  - **P-RFO from the seed.**
- **Not used:**
  - **Datasets** other than Transition1x (RGD1 and the rest are v0.7.0's).
  - **The Transition1x loader code:** unlicensed, never copied.
- **Not shipped:**
  - any value from memory, model recall or a secondary summary;
  - any raw third-party geometry, in the repo, the wheel or the JSON.

## 4. User Stories (Atomic)

| ID | User Story | Acceptance Criteria | Priority | Slice |
|---|---|---|---|---|
| US-001 | Schema | **`MotifEntry` JSON round-trips exactly.** <br>• A shipped load (`allow_synthetic=False`) rejects these, each with `ValueError`: <br>  – an entry with no provenance; <br>  – an unparseable or unknown record; <br>  – a `synthetic` record; <br>  – `approved=True` without an `approved` record; <br>  – a duplicate key. | must | 01 |
| US-002 | Keys | One canonical key per active primitive. It is identical under atom renumbering and under A/B swap. Golden strings are asserted on all three fixtures (§5.2). | must | 01, 02 |
| US-003 | Diff (AC2) | `diff_reactant_product` returns the exact forming, breaking, angle and dihedral sets of §5.3 on SN2, Diels-Alder and Pd. Different symbols or atom counts raise `ValueError`. | must | 02 |
| US-004 | Lookup | Exact → no ring_tag → element + cn, with the level reported, `ambiguous` handled, and `theory` and `approved` returned. It never invents a value. | must | 01 |
| US-005 | Miner (AC1) | Two runs give byte-identical JSON; statistics and provenance only; HDF5 reads `data/` only (F6). | must | 03 |
| US-006 | Seed A6a/A6b (AC3) | `seed_tier15` returns a collision-free seed whose active primitives sit at q_target. It is ready for the prober: an angle is excluded under F2, and the prober is called without `ValueError`. | must | 04 |
| US-007 | Gaps | A missing bond prior gives `no_prior` with the keys. The shipped table lists every gap. | must | 04, 05 |
| US-008 | Cited table | Every shipped entry passes `tools/check_priors.py` against its captured source. No entry is uncited. | must | 05 |

## 5. Technical Specifications

### 5.0 Blast radius (measured at `ec87982`)
- **Ledger.** `python3 .agents/scripts/hyper_ledger.py impact --nodes library` gives
  `["library"]`. The node was created by resolve with `ensure-node --id library --dimension Module
  --parent eta_tsopt --depends-on core_contract,coordinates,minimizer,saddle_search,probe`. It is
  dirty until the audit's reconcile.
- **With the files.** `impact --files pyproject.toml,src/eta_tsopt/library/__init__.py,uv.lock`
  gives all 10 nodes plus `library`. `pyproject.toml` maps to `core_contract`, the root. Only the
  dependency lists change there.
- **What changes.** New code and new tests only, plus `pyproject.toml` (the extra and the dev
  group) and `uv.lock`. No existing contract changes.

### 5.1 Units, constants, schema
- **Units (ADR-0006).** Bonds are in Å, angles and dihedrals in radians, energies in Eh.
  `hammond_slope` is in Å/Eh (bond) or rad/Eh (angle, dihedral).
- **`MotifEntry`** (`schema.py`, pydantic, `extra="forbid"`, frozen) is TJ's handoff §2.2. Its
  fields:
  - `motif_key: str`;
  - `primitive_kind: Literal["bond", "angle", "dihedral"]`;
  - `median_val: float`;
  - `iqr_val: float` (≥ 0);
  - `min_bound: float | None = None` and `max_bound: float | None = None` (F4: optional);
  - `empirical_k_eff: float | None = None`;
  - `hammond_slope: float = 0.0`;
  - `sample_count: int` (≥ 1);
  - `approved: bool = False`;
  - `provenance: list[str]` (non-empty).
- **Field checks.**
  - All floats are finite.
  - `min_bound ≤ median_val ≤ max_bound` where set.
  - `primitive_kind` matches the key's grammar (§5.2).
- **Constants** (`Final`, module level):
  - **`schema.py`:** `TABLE_SCHEMA = "eta_tsopt.motif_priors/1"`, `PROVENANCE_SCHEMES = ("lit", "mined", "approved", "synthetic")`, `LOOKUP_LEVELS = (1, 2, 3)`.
  - **`matcher.py`:** `HYB_LABELS`, the table of §5.2.
  - **`miner.py`:** `MIN_SLOPE_SAMPLES = 30`, `MIN_DE_SPREAD_EH = 0.01` (P90 − P10 of ΔE), `FLOAT_DECIMALS = 6`.
  - **`seed.py`:** `MIN_NONBONDED_ANG = 1.2`, `BONDED_FLOOR_RATIO = 0.6`, `ACTIVE_TOL = 1e-6`, `TIER15_STOP_REASONS` (§5.5).
  - **The shipping floor:** `MIN_SHIPPED_MINED_SAMPLES = 10` (in `schema.py`, enforced by the shipped load for `mined` entries).
- **Stated rules, not cited numbers.** `MIN_SLOPE_SAMPLES`, `MIN_DE_SPREAD_EH`, `MIN_SHIPPED_MINED_SAMPLES`, `MIN_NONBONDED_ANG`, `BONDED_FLOOR_RATIO` and the bounds rule. Each docstring says "a stated rule, not a cited value".

### 5.2 Motif keys (ADR-0036; F9, F17)
- **The atom descriptor** is `"{elem}_{hyb}_cn{cn}"`:
  - `cn` is the neighbour count in the **reactant** graph (the handoff);
  - `hyb` is a **label derived from (element, cn)**, a coordination proxy. It is not chemical
    hybridisation and carries no information that element and cn do not.
- **The `hyb` table:**
  - H → `s`.
  - Transition metals (Z 21–30, 39–48, 57–80, 89–112) → `sd`.
  - Every other element by cn: 0 → `none`, 1 → `term`, 2 → `sp`, 3 → `sp2`, ≥ 4 → `sp3`.
  - The docstring says the labels are a proxy: water's O reads `sp`.
- **Bond key.** `"{A}--{action}:{ring_tag}--{B}"`, with A ≤ B as strings. `action` is
  `forming` (in P only) or `breaking` (in R only). `concerted` is accepted by the grammar and
  never emitted (F17).
- **`ring_tag`.** The size of the smallest cycle containing the bond in the union R ∪ P graph: the
  BFS shortest path from i to j that avoids the edge (i, j), plus one. It maps to `acyclic`,
  `ring3` … `ring6` or `ring7plus`.
- **Angle key.** `"{A}--{B}--{C}"`, with vertex B. The canonical form is the one of (A, B, C) and
  (C, B, A) whose **tuple of descriptor strings** is smaller in Python `str` order (replan R1).
  Only reversal is allowed (Part B).
  - **Ties.** When the two tuples are equal, so are the keys, and the atom-index tuple then
    decides only the primitive's atom order.
  - **One function.** `schema.canonical_order(tokens)` is the single definition. `parse_key`
    refuses a non-canonical angle or dihedral key, so the loader does too, and slice 02's emitter
    calls the same function.
  - **The order is string order,** as for bonds: `sp` < `sp2` < `sp3` holds, but `C_sp3_cn4` <
    `C_sp_cn2`, and `cn10` sorts before `cn9`. That is a canonical form, not a chemical order.
- **Dihedral key.** `"{A}--{B}--{C}--{D}"`, reversal only, the same rule.
- **Telling kinds apart.** A bond key contains `:`, an angle key has 3 descriptors and a dihedral
  key 4. `schema.py` parses and validates all three.
- **The coupled set** (US-003; Part B):
  - **Angles:** for every pair of active bonds that share exactly one atom c, with outer atoms o1
    and o2, the angle (o1, c, o2). Skipped when o1–o2 is bonded in R ∪ P: a closed triangle is
    fixed by its bonds.
  - **Dihedrals (replan R2):** for each **forming** bond (i, j) whose ring_tag is
    `ring4`…`ring7plus` (smallest cycle s), at most one dihedral (k, i, j, m).
    - **Candidates:** k a P-neighbour of i (≠ j) and m a P-neighbour of j (≠ i), k ≠ m, whose
      shortest path in R ∪ P minus {i, j} has s − 3 edges. That is, they lie on a smallest cycle
      through (i, j).
    - **The pick:** the smallest canonical key, then the smallest canonical atom tuple.
    - **No candidate:** no dihedral.
    - **Why:** the key never depends on atom numbering.
- **Golden keys** (prototype P1, on the §5.3 fixtures):

  | Fixture | Primitive | Key |
  |---|---|---|
  | SN2 | bond (0, 5) forming | `C_sp3_cn4--forming:acyclic--Cl_none_cn0` |
  | SN2 | bond (0, 1) breaking | `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` |
  | SN2 | angle (5, 0, 1) | `Cl_none_cn0--C_sp3_cn4--Cl_term_cn1` |
  | DA | bonds (0, 5), (3, 4) forming | `C_sp2_cn3--forming:ring6--C_sp2_cn3` |
  | DA | dihedrals (1, 0, 5, 4), (2, 3, 4, 5) | `C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3` |
  | Pd | bond (0, 12) forming | `Cl_term_cn1--forming:ring3--Pd_sd_cn2` |
  | Pd | bond (1, 12) forming | `C_sp2_cn3--forming:ring3--Pd_sd_cn2` |
  | Pd | bond (0, 1) breaking | `C_sp2_cn3--breaking:ring3--Cl_term_cn1` |

  The Pd case has no coupled angle (every pair closes the Pd–C–Cl triangle) and no dihedral
  (ring3).

### 5.3 Graphs, `diff_reactant_product` and the fixtures (ADR-0041; F10, F21)
- **Graphs.** Edge (i, j) iff r_ij ≤ `COVALENT_FACTOR` × (r_i + r_j), from `coords.constants` (the
  existing rule).
- **`diff_reactant_product(symbols, x_r, x_p) -> ReactionDiff`** (frozen dataclass):
  - `forming` and `breaking` (sorted tuples of (i, j), i < j);
  - `bonds`, `angles` and `dihedrals` (tuples of `ActivePrimitive(primitive: InternalPrimitive,
    key: str, action: str | None)`);
  - `reactant_bonds`, `product_bonds` and `cn`.
  - **Raises** `ValueError` on unequal shapes, a symbol count that differs from the atom count,
    non-finite coordinates, or no bond change.
- **The SN2 fixture** (`tests/data/sn2_cl_ch3cl/generate.py`). Separated reactants, charge −1,
  singlet; 6 atoms: C0, Cl1 (leaving), H2–H4, Cl5 (nucleophile).
  - **CH₃Cl.** `Chem.AddHs(Chem.MolFromSmiles("CCl"))`, ETKDG `randomSeed=20261206`, then
    `MMFFOptimizeMolecule`. C at the origin, C→Cl1 along +z.
  - **The nucleophile.** Cl5 at (0, 0, −3.5) Å, a placement rule.
  - **P.** P = σ(R) with σ = diag(1, 1, −1), then the positions of atoms 1 and 5 exchanged (the
    Walden-inverted mirror).
- **The Pd fixture** (`tests/data/pd_phcl/generate.py`). Separated Pd(PH₃)₂ + PhCl → cis-Pd(PH₃)₂(Ph)Cl,
  charge 0, singlet; 21 atoms: Cl0, C1 (ipso), C2–C6, H7–H11 (RDKit order of `Clc1ccccc1` + H),
  Pd12, P13, H14–H16, P17, H18–H20.
  - **The fragments.** PhCl and PH₃ by ETKDG seed 20261206 + MMFF.
  - **The bond lengths.** Pd–P, Pd–C and Pd–Cl are the Pyykkö covalent-radius sums from
    `COVALENT_RADII_ANG`: 2.31, 1.95 and 2.19 Å. A stated rule, not a cited geometry.
  - **R.** C1 at the origin, C1→Cl0 along +y, the ring in the xy plane. Pd at (0, 0, 4.0) Å.
    Linear P–Pd–P along x, each PH₃ with its H umbrella pointing away from Pd.
  - **P.** Square planar at Pd = origin: C1 on +x at 1.95, Cl0 on +y at 2.19, P13 on −x and P17
    on −y. The phenyl ring (RDKit's, with Cl removed) lies in the xz plane, ipso→para along +x.
- **Diels-Alder.** `tests/data/diels_alder/reactant.xyz` + `product_nearest.xyz` (ADR-0034, F21),
  unchanged.
- **Margins (F10).** In both R and P, every pair is ≤ 0.90 × its threshold (bonded) or ≥ 1.10 ×
  (non-bonded). Prototype P1: SN2 0.785 / 1.387, DA 0.789 / 1.273, Pd 0.782 / 1.132.
- **AC2's exact sets.**
  - **SN2:** forming {(0, 5)}, breaking {(0, 1)}, angles {(5, 0, 1)}, no dihedrals.
  - **DA:** forming {(0, 5), (3, 4)}, no breaking, no angles, dihedrals {(1, 0, 5, 4), (2, 3, 4, 5)}.
  - **Pd:** forming {(0, 12), (1, 12)}, breaking {(0, 1)}, no angles, no dihedrals.
  - Atom tuples are compared up to the canonical reversal of §5.2.

### 5.4 `MotifTable` and lookup (ADR-0037; F3, F18, Q4)
- **`MotifTable`.** `load(path, *, allow_synthetic=False)` and `dump(path)`. The dump is
  byte-deterministic: `{"schema": TABLE_SCHEMA, "entries": [...sorted by motif_key], "gaps":
  [{"key", "kind", "reason"}...sorted]}`, `json.dumps(sort_keys=True, indent=1)` plus a trailing
  newline.
- **`lookup(key, *, max_level=3, require_approved=False) -> LookupResult`.**
  - **Level 1:** the exact key.
  - **Level 2:** a bond key with `ring_tag` ignored, so every entry equal except the ring tag.
  - **Level 3:** element + cn, keeping `action`. Both descriptors are reduced to `{elem}_cn{cn}`.
  - **Under v0.5.0's hyb rule, level 3 finds nothing level 2 misses.** `hyb` is a function of
    (element, cn). A test pins this. Level 3 is kept as TJ's order for a future hyb source.
  - **Angles and dihedrals** use level 1, and level 3 (descriptors reduced).
  - **Ambiguity.** A level matching more than one entry is `ambiguous`. It records the candidate
    keys, picks none, and lookup moves to the next level.
  - **`LookupResult`** (frozen): `query_key`, `level` (1, 2, 3 or None), `entry` (or None),
    `theory` (from provenance, or None), `approved`, `ambiguous` (a tuple of
    `(level, candidate keys)`).
- **`approved` (Q4-A).**
  - Every shipped entry is `approved=False`.
  - `approved=True` loads only with a provenance record `{"scheme": "approved", "by": "TJ",
    "commit": "<40-hex sha>", "row": "<qitem id>"}`.
  - No seat sets it (§6).
  - `require_approved=True` skips unapproved entries.

### 5.5 `seed_tier15` (ADR-0038; F1, F2, F3, F8, F14, F16; Q3, Q5)
```python
def seed_tier15(
    objective: Objective, x_r: ArrayLike, x_p: ArrayLike, table: MotifTable, *,
    hammond_shift: bool = False, delta_e_rxn_eh: float | None = None,
    max_fallback_level: int = 1, require_approved: bool = False,
    fmax: float = FMAX_PHYSICAL, max_steps: int = 200,
    idpp: IDPPInterpolator | None = None,
) -> Tier15Seed
```
1. **The diff.** `diff_reactant_product(objective.template.symbols, x_r, x_p)`.
2. **Lookup.** Look up every bond, angle and dihedral at `max_level=max_fallback_level`.
   - Any **bond** miss gives `stop_reason="no_prior"`, `converged=False`, with
     `missing_keys`. Nothing is evaluated.
   - A missed angle or dihedral goes in `unseeded`.
3. **ΔE (A6b only).**
   - `delta_e_rxn_eh` if given (`delta_e_source="caller"`);
   - else E(x_p) − E(x_r) from two `objective.at` single points (`"single_point"`).
   - Non-finite gives `invalid_delta_e`.
4. **Targets.**
   - A6a: `median_val`.
   - A6b: `median_val + hammond_slope · ΔE`, clipped to each bound that is not `None`.
     `clipped` records which.
5. **F2.** Drop each angle whose target is outside `(DELTA_ANGULAR_RAD,
   radians(LINEAR_ANGLE_DEG) − DELTA_ANGULAR_RAD]` into `excluded` (`near_linear`). Both constants
   are imported from `probe.subspace_2n` and `coords.constants`.
6. **The midpoint.** x_mid = `(idpp or IDPPInterpolator(n_images=1)).interpolate(x_r, x_p).path[1]`.
   Its `converged` and `perturbed_images` go in diagnostics.
7. **Enforce.** `coords = GeodesicInternals(symbols, active)`, with the bonds first, then the
   seeded angles, then the seeded dihedrals; `coords.build(x_mid)`; `x_t = coords.enforce(x_mid,
   range(k), q_target)`. A `CoordinateError` gives `enforce_failed`.
8. **Relax.** `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_steps,
   frozen_primitive_indices=range(k)).minimize(objective, x_t)`.
   - Not converged gives `relax_not_converged`, and x is kept.
   - A `CalculatorError` gives `calculator_error`; a `CoordinateError` gives `coordinate_error`.
9. **Checks at the result.**
   - `|q_active − q_target| ≤ ACTIVE_TOL`, else `active_drift`.
   - Every pair bonded in neither R nor P ≥ `MIN_NONBONDED_ANG`, and every pair bonded in R or
     P ≥ `BONDED_FLOOR_RATIO` × its covalent sum. Else `collision`.
   - `ready_for_probe` (F2) is computed.
10. **`stop_reason`** is `seeded` when all pass.

**`TIER15_STOP_REASONS`** = (`seeded`, `no_prior`, `invalid_delta_e`, `enforce_failed`,
`relax_not_converged`, `active_drift`, `collision`, `calculator_error`, `coordinate_error`). The
function never raises for these (ADR-0008). It raises `ValueError` only on bad arguments: shapes,
`max_fallback_level` ∉ {1, 2, 3}, or a non-positive `fmax`.

**`Tier15Seed`** (frozen dataclass):
- `converged`, `stop_reason`, `mode` (`"A6a"` or `"A6b"`);
- `x` (read-only), `active` (tuple of `InternalPrimitive`), `keys`, `q_target`, `levels`,
  `theories`, `approved`, `clipped`;
- `unseeded`, `excluded`, `missing_keys`;
- `delta_e_rxn_eh`, `delta_e_source`;
- `ready_for_probe`;
- `diagnostics`: `idpp_converged`, `perturbed_images`, `enforce_max_dev`, `active_max_dev`,
  `nonbonded_min`, `bonded_ratio_min`, `relax_converged`, `relax_n_grad_calls`, `n_grad_calls`.

**The prober handoff.** The caller runs `Subspace2NProber().probe(objective, seed.x,
seed.active)`. The default `pre_relax=True` tightens the coarse seed relaxation (F8).

### 5.6 The miner and Transition1x (ADR-0040; F6, F12, F13, F15, F20; Q1, Q3)
- **Inputs.**
  - **(a) XYZ triplets.** A directory of `<id>_R.xyz`, `<id>_TS.xyz` and `<id>_P.xyz`, read in
    sorted order. An optional comment-line token `energy_eh=<float>` on all three gives ΔE.
  - **(b) Transition1x-layout HDF5.** `h5py`. It reads `data/<formula>/<rxn>/{<r>,<ts>,<p>}/`
    `positions[0]`, `atomic_numbers` and `<energy_dataset>[0]`.
    - **Replan R4:** `<energy_dataset>` is the `energy_dataset` keyword and the CLI's
      `--energy-dataset`, default `energy` (slice 03's layout, so AC1 is unchanged). Transition1x
      names it `wB97x_6-31G(d).energy`. An empty name or one containing `/` is an argument error.
    - The three child-group names and `energy_unit` (`"eV"` or `"Eh"`) are **required arguments
      with no default**. The paper does not print them in its text or Fig. 2 (the capture).
    - Only `data` is walked (F6).
- **Per triplet.**
  - Diff R/P with `diff_reactant_product` and key every active primitive.
  - Read each value at TS through `GeodesicInternals(symbols, actives).values(x_ts)[:k]`. Dihedrals
    are wrapped to (−π, π].
  - ΔE = E_P − E_R in Eh. A triplet whose diff raises is counted in `skipped` with its reason.
- **Per key.**
  - median and IQR: `numpy.percentile(..., method="linear")`, P75 − P25;
  - `sample_count`;
  - bounds = (min − IQR, max + IQR), clipped to [0, π] for angles;
  - slope = `scipy.stats.theilslopes(values, de).slope` iff n ≥ `MIN_SLOPE_SAMPLES` and
    P90(ΔE) − P10(ΔE) ≥ `MIN_DE_SPREAD_EH`, else 0.0;
  - `approved=False`, `empirical_k_eff=None`.
- **Provenance per mined entry.** One JSON record:
  - the fields: `scheme: "mined"`, `dataset_doi`, `paper_doi`, `licence`, `sha256` (of the input
    file, or of the sorted concatenated triplet files), `miner: "eta_tsopt <__version__>"`,
    `command` (argv), `n`, `ts_kind`, `bounds: "rule:min-iqr,max+iqr"` and `slope`
    (`"theil_sen"` or `"insufficient"`);
  - the dataset fields come from CLI flags, and synthetic runs pass `synthetic`;
  - `theory`, also a CLI flag: `"wB97x/6-31G(d)"` for Transition1x, as the paper states.
- **Output.**
  - A `MotifTable` dump with `gaps: []`. Its floats are rounded to `FLOAT_DECIMALS`, so it is
    byte-deterministic.
  - No coordinate, list of numbers or per-sample value is written (F12).
  - CLI: `python -m eta_tsopt.library.miner {xyz,hdf5} <path> --out <json> [flags]`.
- **h5py (F13).** `h5py>=3.10` goes in the `dev` group and in
  `[project.optional-dependencies] mining`. `miner.py` imports it lazily inside the HDF5 reader,
  and a missing h5py gives a clear `ImportError` that names the extra. The base wheel does not
  need it.
- **The Transition1x run (slice 05; Q1-A; host job below eta).**
  - **The file.**
    - URL: `https://ndownloader.figshare.com/files/36035789`.
    - 6,623,929,000 bytes; Figshare `computed_md5` `faab0413cf6b042b6d50e6272dea9a8c`.
    - It is kept at `~/.hacf/ts-hacf/data/transition1x/Transition1x.h5`, outside the repo.
    - The MD5 is checked, and then the sha256 is recorded.
  - **The licence** (§5.7 captures). The data is MIT (DataCite, SPDX `mit`). The paper is CC BY
    4.0. The loader code is unlicensed and is not used or copied.
  - **The first host step** prints the names of one reaction group's children and the first
    energies. The builder pins the child names from that listing.
    - **Replan R4.** "Children" are child groups; datasets beside them at reaction level do not
      count. Pinned from the listing: `reactant`, `transition_state`, `product`. The energies
      line is dropped (the unit never comes from magnitudes).
    - **The unit, found (R4):** eV, from the Transition1x README capture
      (`t1x_loader_README.md`, sha256 `7a42aa9a…`): "wB97x_6-31G(d).energy: total energy of
      molecule in eV." The README describes the loader's dictionary key of the same name as the
      HDF5 dataset; that shared name is the link. The positions check gave a C–H median of
      1.0945 Å.
    - **The energy unit** is established from a citable statement (paper, dataset record or
      repository README, captured with sha256).
    - **No citable statement:** slopes are not fitted (`slope: "insufficient"`, ΔE unused), and
      the page says so.
    - **Positions** are taken as Å only if the reactant C–H median is in [1.0, 1.2]. Otherwise
      the builder stops and reports.
  - **Wait for Q1.** The download starts only after TJ answers Q1 with A. On B or C slice 05 drops
    this step (§2.2).
  - **Replan R3: pre-fetched.** Q1 is answered A. On TJ's word ("Can we download the
    transition1x now so when that slice starts it isn't waiting on a download?") the advisor
    pre-fetched the file to the path above (12-06 23:51Z, MD5 verified, sha256
    `6a20f8a3f49c50d462270d10d4c44ca102e788072e2096a91d70b5a0f598b629`).
    - This overrides "download only in slice 05's host job" for the download step only.
    - Slice 05's first host job re-verifies the size, MD5 and sha256, and downloads only if the
      file is missing or a check fails.
    - Mining still runs as slice 05's host job.
- **R3, the miner on real data** (slice 05 item 0; slice 03 is audited and is not re-opened).
  These rules govern the run on Transition1x:
  - **R3-C, coordinates.** A `CoordinateError` from `GeodesicInternals(...)`, `build` or `values`
    at the TS, or a non-finite value, skips the triplet as `coordinates: <msg>`.
  - **R3-R, the reader.** With `skips=[…]` (the CLI), a reaction with a missing child or
    dataset, disagreeing `atomic_numbers`, Z out of range, a mis-shaped `positions[0]` or a
    non-finite number is skipped as `read: <msg>`.
    - These still abort the run: an argument error, a file that will not open, no `data` group,
      h5py missing, and any other h5py exception (the file's sha256 was verified).
    - The XYZ reader stays strict.
  - **R3-Z, atomic numbers.** Z must lie in 1..`len(ELEMENT_SYMBOLS)`.
  - **R3-S, the slope.** `MAX_SLOPE_SAMPLES = 2000`, a stated rule.
    - The slope gate (n, energies, ΔE spread) uses all n.
    - Above the cap, `theilslopes` runs on the samples at `(i·n)//2000`, i < 2000, in sample
      order: deterministic, with no RNG.
    - The label stays `"theil_sen"`, and `n` stays the full count.
  - **R3-D, dihedrals.** The statistics are taken in the largest-gap frame:
    - cut the circle at the largest gap between sorted samples (the wrap gap wins a tie);
    - unwrap onto [start, start + 2π), and take the median, IQR, min, max and slope there;
    - return the median to (−π, π] by subtracting 2π if it is above π, and apply the same shift
      to the bounds;
    - clip the bounds to [−π, π].

    The label stays `"rule:min-iqr,max+iqr"`. When the wrap gap is the largest, the result is
    the plain rule, clipped.
  - **R3-E, all skipped.** A run that read triplets and skipped all of them exits 1 and writes
    nothing.
  - **The summary.** `triplets=` counts every reaction read, and `skipped=` counts all classes.
    The `SKIPPED` lines are sorted by id.
- **R5, the shipped records** (slice 06; the miner is not edited).
  - **R5-P.** The miner is run from the run root `$HOME/.hacf/ts-hacf` with relative paths
    (`data/transition1x/Transition1x.h5`, `--out mined/v0.5.0/motif_priors_t1x.json`), so the
    recorded argv holds no absolute or home path. The root is stated in `RUN.md`.
  - **R5-V.** The shipped records come from a re-mine with the 0.5.0 code; `miner` is
    `eta_tsopt 0.5.0`. Stored provenance is never rewritten.
  - **The licence.** `--licence` follows TJ's answer to the R5 finding (slice 06 item 2).

### 5.7 Cited priors and the citation check (ADR-0039; F4, F5, F7, F19, F20; Q2)
- **A `lit` record.** A JSON object with these fields:
  - `scheme: "lit"`, `doi`, `url` (retrieval URL), `locator` (e.g. `"Table 1, row A–Cl (TS), column CH3Cl"`);
  - `read_from`: `table_text` or `figure_image`;
  - `quote` (the number as printed), `unit` (`"angstrom"` or `"degree"`), `theory`, `licence` (SPDX or as printed);
  - `capture` (file name under the sources folder), `sha256` (of that file), `retrieved` (date);
  - optional `note`.
- **The shipped load checks:**
  - **at least one `lit` or `mined` record per entry, whatever `approved` is** (replan R1; in the
    synthetic load a `synthetic` record also counts). An `approved` record is never a citation;
  - the scheme and fields;
  - a well-formed DOI and sha256;
  - `median_val == quote` after unit conversion (tolerance 1e-9);
  - `sample_count == 1` and `iqr_val == 0.0` for a single-value literature entry;
  - bounds `None` (F4-A).
- **The captures** (`~/.hacf/ts-hacf/sources/v0.5.0/`, `CAPTURE.md`; resolve, 2026-12-06):

  | File | Source | sha256 |
  |---|---|---|
  | `kubelka2017_PMC5330660.xml` | Europe PMC `fullTextXML` of PMC5330660, DOI 10.1021/acs.jpca.6b12240, licence CC-BY-NC-ND | `42fc1215a22adf29d58c7d7ffb13aee9a8b519f91193db27543b70a1ad4aa3ad` |
  | `vermeeren2018_PMC6048108.xml` | Europe PMC `fullTextXML` of PMC6048108, DOI 10.1038/s41598-018-28998-3, licence CC BY 4.0 | `76ed8663df39879c67186a55517ed67b3b592e839881d3b29bfa4a42e366651f` |
  | `vermeeren2018_Fig4_HTML.png` | Springer Nature media Fig. 4 (1650×1216) | `6e9db04662696c15b5ea47065b7e664388e99c03d59ac3c6ea8ac5ba8af050c2` |
  | `schreiner2022_PMC9789978.xml` | Transition1x paper, CC BY 4.0 | `61e47f77f8ab0dc27d5653ababc1e3a17f00b0cbb66af42db006f0434fd63b51` |
  | `schreiner2022_Fig2_HTML.png` | its Fig. 2 (the HDF5 layout; no child names) | `e436bf1e3510f76594680887345313381396fb8b236c52949ba9ea6db1422060` |
  | `datacite_t1x_v4.json` | DataCite, `rightsList` MIT (SPDX `mit`) | `b6c6cd790133a0e2e028a3a48a96a5a49de89b3b6c738e36fb3b7cc06c81c313` |
  | `figshare_t1x_v4.json` | Figshare API v4: `license` empty; the file's size and MD5 | `dcae04f0505c7a4440ea6725c1fa36cad844248fdc9558d9a75397491587250d` |
  | `black2012_pnas.pdf` (R3) | TJ's PDF of Black et al., PNAS 2012, DOI 10.1073/pnas.1209316109; no licence printed | `82af44138d9f34724d4488c8e820f792b3b665373b79e5a1ebe9204e8c63a09e` |

- **The seed entries, on the Recs.** Re-read by resolve from the captures, not from the draft:
  - **L1:** two entries, `C_sp3_cn4--breaking:acyclic--Cl_term_cn1` and
    `C_sp3_cn4--forming:acyclic--Cl_none_cn0`, both 2.351 Å. Kubelka Table 1 "A–Cl (TS)",
    column CH3Cl, ZORA-OLYP/TZ2P, `read_from: table_text`. The note: "symmetric TS: both C–Cl
    equal".
  - **L3:** `C_sp2_cn3--breaking:ring3--Cl_term_cn1` 2.09 Å.
  - **L4:** `Cl_term_cn1--forming:ring3--Pd_sd_cn2` 2.52 Å.
  - **L5:** `C_sp2_cn3--forming:ring3--Pd_sd_cn2` 2.20 Å.
  - L3–L5 are from Vermeeren Fig. 4, row Pd(PH₃)₂, column C–Cl, ZORA-BLYP/TZ2P,
    `read_from: figure_image`.
- **L2 (Black et al., PNAS 2012): captured in replan R3.**
  - **The capture.** TJ supplied the PDF (advisor row `qitem-20261206233846-aeb7dc4f8ab71977`).
    Resolve copied it to the sources folder as `black2012_pnas.pdf` (sha256
    `82af44138d9f34724d4488c8e820f792b3b665373b79e5a1ebe9204e8c63a09e`, `CAPTURE.md` "Captured
    later").
  - **What resolve read** in Table 1, row R1 (butadiene + ethylene) at 298 K, column "C─C
    distance at saddle point (Å)": **2.27**.
    - The level is from Methods: B3LYP/6-31G(d).
    - The saddle points of R1–6 are symmetrical, so both forming bonds are 2.27.
    - The PDF prints no licence. One numeric fact ships under F7-A.
  - **The entry.** `C_sp2_cn3--forming:ring6--C_sp2_cn3`, `read_from: table_text`.
    `check_priors` re-hashes the PDF and prints it as `CHECK-BY-EYE` (it parses XML tables only).
    The builder reads the value again.
  - **The PDF never enters the repository.** The bullets below are the pre-R3 record.
- **Pre-R3: L2 was a gap unless captured.**
  - **Routes tried:**
    - Europe PMC `fullTextXML` (HTTP 500);
    - PMC OAI `pmc` (unsupported for this article);
    - `pmc_fm` (front matter only, no table).
  - **The red team** also failed at PMC, pnas.org and Europe PMC.
  - **Slice 05's builder tries** each once: those three, plus the pnas.org PDF.
  - **If one yields Table 1:** the builder captures it (sha256), reads the value itself, and enters
    L2 as `C_sp2_cn3--forming:ring6--C_sp2_cn3`.
  - **If none does:** L2 goes in `gaps` with reason `source not retrievable`. The draft's 2.27 is
    never typed.
- **Gaps** (in the JSON and on the page):
  - the SN2 angle;
  - the DA ring dihedrals and the asynchronous or substituted variants;
  - Pd + CH₃Cl;
  - Kuechler & York 2014;
  - L2 unless captured.
  - **Replan R4.** A gap is a key that ships no value, so the table and gap keys are disjoint.
    Mined keys below the floor are counted in `RUN.md`, not listed. A shipped mined entry on a gap
    key removes that gap.
- **`tools/check_priors.py --table <json> --sources <dir> [--mined <dir>]`** (exit 0 = pass). For
  each entry:
  - **every entry:** its provenance parses, none is `synthetic`, and it has at least one `lit` or
    `mined` record (else `FAIL:uncited`; replan R1);
  - **`lit`:** the capture exists and its sha256 matches. For `table_text`, the tool finds the
    quote in the captured XML: it locates the table by its label and the row and column named in
    the locator, after stripping tags. For `figure_image`, and for `table_text` from a non-XML
    capture (R3: L2's PDF), it prints `CHECK-BY-EYE <capture> <locator> <quote>`.
  - **`mined`:** the miner record `motif_priors_t1x.json` in `--mined` exists, its sha256 matches
    `RUN.md`, and the entry's numbers equal the record's for that key.
  - **Output:** one line per entry, `PRIOR key=<k> scheme=<s> check=<pass|by-eye|FAIL:<why>>`, and
    a summary `PRIORS entries=<n> lit=<a> mined=<b> by_eye=<e> gaps=<g> failures=<f>`.
- **F20.** `research/transition1x-licence.md` quotes the DataCite `rightsList`, the empty Figshare
  licence field, the paper's licence sentence and the loader repository's "no licence" finding,
  each with its URL, date and sha256.
- **Precedence when a mined and a literature entry share a key:**
  - the mined entry ships when `sample_count ≥ MIN_SLOPE_SAMPLES`, else the literature one;
  - the other is dropped (replan R4: not written to `gaps`, since its key still ships a value).
    It is recorded in `RUN.md` as a `SHADOWED` line and listed on the page;
  - this is a stated rule.
- **R5-M, `tools/merge_priors.py`** (slice 06). The merge above is a committed, tested tool: the
  base is the shipped table's literature entries and gaps, its mined entries are replaced, and it
  prints `SHADOWED`, `FILLED` and `MERGE …` lines. It refuses a mined record that breaks R5-P or
  R5-V. The shipped table is the tool's output.

### 5.8 The test-only table and the surrogate
- **`tests/data/motif_priors_test.json`.** Every record is `{"scheme": "synthetic", "note": "test
  only, never shipped"}`, loaded with `allow_synthetic=True`. It holds:
  - the 8 golden keys at the prototype targets: 2.35 Å for SN2, 2.27 Å for DA, and 2.52, 2.20 and
    2.09 Å for Pd;
  - non-zero `hammond_slope` on both SN2 bonds (0.5 Å/Eh) and on DA's key (0.4 Å/Eh);
  - a `max_bound` of 2.40 on SN2's breaking bond, which binds under A6b at ΔE = +0.2 Eh
    (2.45 → 2.40);
  - an SN2 angle entry at 178° (F2);
  - one DA dihedral entry, at 0.0 rad.
  - These numbers are test inputs, not priors.
- **`tests/unit/tier15_surrogate.py`** (not a test module): `IDPPSurrogateCalculator(x_r, x_p)`,
  satisfying `CalculatorProtocol`. Its energy is the IDPP objective S(x) at ξ = 0.5 of the R and P
  distances (the R end of `kabsch_align(x_p, x_r)`), in "Eh" with Å. It gives forces, and raises
  `CalculatorError` on `hessian=True`. A second class, `RaisingCalculator`, raises
  `CalculatorError` on every call.

### 5.9 Executors and time
- **Budget.** The v0.5.0 tests add ≤ 120 s to `uv run pytest tests/unit` on this host, and each
  slice reports its own time.
- **Prototype times at `FMAX_PHYSICAL`** (P3): SN2 0.1 s, DA 6 s, Pd 25 s per seed. The cost is
  in `hessian_to_internal` and `b_matrix`, which v0.5.0 does not touch.
- **Probe readiness on DA and Pd** uses `RaisingCalculator`. The prober checks its angle
  preconditions before its first evaluation (`subspace_2n.py:566` before `:570`), so it returns
  `calculator_error` instead of raising. The SN2 seed is probed for real on the surrogate (0.3 s).

### 5.10 Lore touched (all PROPOSED, working assumptions; none binding)
- **Followed:**
  - ADR-0002: copyleft-free; h5py is BSD-3-Clause.
  - ADR-0005: the active primitives are added explicitly.
  - ADR-0006: units.
  - ADR-0008: stop reasons, not raises.
  - ADR-0012: the licence gate; the dev profile covers h5py.
  - ADR-0013: the frozen projection.
  - ADR-0022: the relaxed probe is the consumer.
  - ADR-0031: the per-image IDPP for the ξ = 0.5 image.
  - ADR-0034: the DA fixture.
- **Extended:** ADR-0008 by `TIER15_STOP_REASONS`, an exported per-method vocabulary as ADR-0030
  did. No contradiction.
- **New, PROPOSED by this mission:** ADR-0036..0042 (§5.14).

### 5.11 What each AC proves
- **AC1** proves determinism, statistics-only output and data-only reading (F6), on synthetic
  triplets and a test-written Transition1x-layout HDF5. It proves no mined value.
- **AC2** proves the exact sets and golden keys on in-repo fixtures.
- **AC3 (surrogate)** proves the mechanics: targets met, collision floors, F2 exclusion, A6b
  shift and clip, and prober acceptance. The surrogate is built to avoid collisions, so the
  collision claim on chemistry rests on **AC3 GFN2**. That runs on the **shipped** table where
  it seeds (F1), else the test table, and the line says which.

### 5.12 The release gate, verbatim
**Run by:**
- each slice's builder and auditor, for their slice's tests;
- slice 04's builder and auditor, once each, for the GFN2 job;
- **the lead at release**, from the project root at the release commit, before the release-verdict
  page.

**1. The light gate:**
```sh
cd /home/tjmustard/PROJECTS/eta-tsopt
LOG="$HOME/.hacf/ts-hacf/release/v0.5.0/gate-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
{ uv run --frozen pytest tests/unit -v -rA -p no:cacheprovider; echo "pytest exit: $?"; uv run --frozen mypy; echo "mypy exit: $?"; uv run --frozen ruff check .; echo "ruff exit: $?"; uv run --frozen ruff format --check .; echo "format exit: $?"; uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources "$HOME/.hacf/ts-hacf/sources/v0.5.0" --mined "$HOME/.hacf/ts-hacf/mined/v0.5.0"; echo "priors exit: $?"; } > "$LOG" 2>&1
grep -E "::test_ac[123]_|::test_shipped_table_|^AC[123] |^PRIOR|passed|failed|skipped|exit:" "$LOG"
```
**2. The licence gate,** as at v0.4.0 (dev now includes h5py):
```sh
B="$(mktemp -d)"; UV_PROJECT_ENVIRONMENT="$B/basevenv" uv sync --frozen --offline --no-dev && "$B/basevenv/bin/python" -I tools/licence_gate.py --profile base; echo "licence base exit: $?"
.venv/bin/python -I tools/licence_gate.py --profile dev; echo "licence dev exit: $?"
```
**3. AC3 on GFN2 (Q5-A), a host job below eta:**
```sh
LOG3="$HOME/.hacf/ts-hacf/release/v0.5.0/ac3-gfn2-$(date -u +%Y%m%dT%H%M%SZ).log"
python3 /home/tjmustard/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v050-ac3-gfn2 --ram-mb 2048 --wait-s 21600 -- env ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=/home/tjmustard/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen pytest -m acceptance_xtb tests/acceptance/test_ac3_tier15_xtb.py -v -rA -p no:cacheprovider > "$LOG3" 2>&1; echo "exit: $?" | tee -a "$LOG3"
grep -E "test_ac3_tier15_gfn2|^AC3gfn2 |passed|skipped|failed|exit:" "$LOG3"
```

**The AC evidence: these test ids, each `PASSED`:**
- **AC1:**
  - `tests/unit/test_motif_miner.py::test_ac1_miner_xyz_triplets_deterministic`;
  - `tests/unit/test_motif_miner.py::test_ac1_miner_t1x_layout_hdf5_data_only`.
- **AC2:**
  - `tests/unit/test_motif_diff.py::test_ac2_diff_sn2`;
  - `tests/unit/test_motif_diff.py::test_ac2_diff_diels_alder`;
  - `tests/unit/test_motif_diff.py::test_ac2_diff_pd_phcl`.
- **AC3:**
  - `tests/unit/test_tier15_seed.py::test_ac3_a6a_seeds_surrogate`;
  - `tests/unit/test_tier15_seed.py::test_ac3_a6b_seeds_surrogate`;
  - `tests/acceptance/test_ac3_tier15_xtb.py::test_ac3_tier15_gfn2`.
- **The shipped table:**
  - `tests/unit/test_shipped_priors.py::test_shipped_table_provenance`;
  - `tests/unit/test_shipped_priors_r5.py::test_shipped_table_hygiene` (replan R5). The grep above
    already prints it (`::test_shipped_table_`).

**The evidence lines, printed and shown by `-rA`:**
- `AC1 source=xyz triplets=<n> keys=<k> identical=True geometry_free=True`;
- `AC1 source=hdf5 reactions=<r> counted=<r> split_links=3 identical=True geometry_free=True`;
- `AC2 rxn=<sn2|diels_alder|pd_phcl> forming=<…> breaking=<…> angles=<…> dihedrals=<…>`, three
  lines;
- `AC3 rxn=<r> mode=<A6a|A6b> stop=seeded active_dev=<d> nonbonded_min=<a> bonded_ratio_min=<b> excluded=<…> probe=<ok|calculator_error>`, six lines;
- `AC3 a6b_shift_max=<s> clipped=<key>`;
- `AC3gfn2 rxn=<r> table=<shipped|test> mode=<m> stop=seeded active_dev=<d> nonbonded_min=<a> bonded_ratio_min=<b> xtb=<version>`, six lines;
- the summary lines, and `PRIORS entries=<n> lit=<a> mined=<b> by_eye=<e> gaps=<g> failures=0`.

**A pass needs all of these:**
- the ten ids `PASSED` (nine before replan R5);
- `failed` absent from both pytest summaries;
- no `skipped` in the GFN2 summary;
- exits: `pytest 0`, `mypy 0`, `ruff 0`, `format 0`, `priors 0`, `licence base 0`, `licence dev 0`, and GFN2 `exit: 0`.

**Not a pass:**
- any AC id `SKIPPED`, `FAILED` or missing;
- a `FAIL:` on any `PRIOR` line;
- `exit: 75`: the host was busy. Wait and re-run.

**The `CHECK-BY-EYE` lines** (L2 and L3–L5) are not failures. The auditor of slice 05 views the
captured PNG and L2's PDF table once each and records them. The page labels L3–L5 "read off a
figure" and L2 "read from a PDF table".

**Where it is recorded:**
- The lead quotes the ten `PASSED` lines, the `AC…` and `PRIORS` lines, the exit lines and both
  log paths in the run record and on the review page. The figures are labelled audited, and
  EVIDENCE.md's prototype.
- Slices 02, 03, 04 and 05 record their lines as qa proof (`hyper_spec.py proof --artifact-type
  qa --verdict PASS --money-evidence "<the PASSED line>; <the evidence line>"`).
- The page also reports how many of the three AC reactions the shipped table seeds (F1).

### 5.13 Prototype evidence (throwaway, not shipped)
`~/.hacf/ts-hacf/drafts/release-0.5.0/proto/EVIDENCE.md` has the scripts and their outputs. All
figures are **prototype**.
- **P1, fixtures and keys** (`p1_fixtures_keys.py`, `.out`, `p1_keys.json`). The §5.3 recipes give
  the §5.3 sets and the §5.2 golden keys. Margins: SN2 0.785 / 1.387, DA 0.786–0.789 /
  1.273–1.282, Pd 0.782 / 1.132–1.193.
- **P2, the seed on the surrogate** (`p2_seed_surrogate.py`, `.out`), at `fmax = FMAX_PROBE`:
  - **Enforce and the floors.** The active deviation is ≤ 7.9e-9. Non-bonded ≥ 1.814 Å; bonded ≥
    0.927 × the covalent sum.
  - **The probe.** It ran (`pre_relax=False`) and converged on all three.
  - **A6b on SN2.** The shift and the clip to 2.30 gave a seed too.
  - **F2.** Keeping the 178° angle gave `ValueError: angle (5, 0, 1) is above 175.0 degrees`.
- **P4, the DA dihedrals** (`p4_da_dihedral.py`, `.out`). At the IDPP midpoint they are 56.7° and
  36.1°. Seeding both bonds at 2.27 and both dihedrals at 0.0 on the surrogate converged at
  `FMAX_PHYSICAL` in 39 gradients (12.6 s), with deviation 5e-15 and non-bonded ≥ 1.794 Å.
- **P3, cost** (`p3_seed_cost.py`, `.out`). At `FMAX_PHYSICAL`: DA 5.9 s (16 gradients), Pd 24.5 s
  (22 gradients). A profile puts 62 % in `hessian_to_internal`.

### 5.14 Trade-off log
| R | Trade-off | Chosen | Lore |
|---|---|---|---|
| T1 | Key grammar | cn-derived hyb labels; A ≤ B; reversal-only angles and dihedrals; the coupled-set rule; no charge; `concerted` reserved | ADR-0036 (F9, F17) |
| T2 | Fallback vs mechanism crossing | TJ's order in `lookup`, unchanged. The seed defaults to exact only; `ambiguous` picks none; level 3 keeps `action` | ADR-0037 (F3, F18, Q4) |
| T3 | Tier 1.5 contract | bonds required, angles and dihedrals optional; near-linear exclusion; coarse relax on the caller's surface, the prober refines; stated floors; never raises | ADR-0038 (F1, F2, F8, F14, F16) |
| T4 | What a citation is, mechanically | JSON records; captured artifact plus sha256; table quotes re-found, figure values by eye; L2 a gap unless captured; literature bounds `None` | ADR-0039 (F4, F5, F7, F19, Q2) |
| T5 | Miner | `data/` only, no hash de-dup; sorted and rounded; stated floors; Theil-Sen slope rule; names and unit observed at the host step | ADR-0040 (F6, F12, F13, F15, Q1, Q3) |
| T6 | Fixtures | RDKit organics plus Pyykkö-sum Pd placement, separated reactants, margin test | ADR-0041 (F10, F21) |
| T7 | Evidence and the release gate | surrogate AC3 plus GFN2 on the shipped table; the citation tool in the gate | ADR-0042 (F1, Q5) |

### 5.15 Execution order (the slices)
1. **01-motif-schema** (OPR.0.5.0.1). `schema.py`: `MotifEntry`, provenance, `MotifTable`,
   lookup, the `no_network` fixture. **Q4** (default only).
2. **02-motif-diff** (OPR.0.5.0.2, after 01). `matcher.py`, the SN2 and Pd generators and
   fixtures, AC2 with the golden keys. **Replan R1 first:** `canonical_order` and the two
   `schema.py` rules.
3. **03-motif-miner** (OPR.0.5.0.3, after 02). `miner.py`, h5py, AC1. **Q3** (the slope rule).
4. **04-tier15-seed** (OPR.0.5.0.4, after 02). `seed.py`, the surrogate, the test table, AC3 on
   the surrogate and the GFN2 acceptance test. **Q3-C, Q4-B, Q5.**
5. **05-shipped-priors** (OPR.0.5.0.5, after 01, 02, 03 and 04). **Replan R3 first:** the miner
   rules (item 0). **Replan R4:** item 0a, `--energy-dataset`, before mining. Then `data/motif_priors.json` (L1–L5, gaps), `tools/check_priors.py`, the
   shipped-table test, `research/transition1x-licence.md`, then the Transition1x host jobs on the
   pre-fetched file and the mined merge. **Q1, Q2, F4, F7** and Q3, all answered A.
6. **06-provenance-hygiene** (OPR.0.5.0.6, after 05; replan R5). `tools/merge_priors.py` and its
   tests; a stop on TJ's data-licence answer; the 0.5.0 re-mine from the run root; the refreshed
   table, the guard test, the licence addendum, the Credits line and the whole-tree home-path
   scan.

`library/__init__.py` exports grow slice by slice (01, 02, 03, 04). Slices 03 and 04 both edit it
and `pyproject.toml` is 03's alone, so they run in order: 03, then 04.

## 6. Negative Constraints
- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis code,
    `nPersistentOTS.py` or anything under `~/Documents/GitHub/Eta_Scripts/`.
  - **DO NOT** list or search `~` or `~/Documents` in any way that could reach them.
  - **DO NOT** ask a seat or tool to do any of these.
- **Citations.**
  - **DO NOT** write a value or a citation from memory, model recall, the draft or this mission's
    prose. Every shipped number is read from a captured source at the build, and the check tool
    re-derives it.
  - **DO NOT** ship an entry without provenance, a `synthetic` record, or an uncited numeric
    field. Literature bounds are `None` (F4-A).
- **The `approved` flag.** **DO NOT** set `approved=True` on any shipped entry. That is TJ's alone
  (Q4).
- **Geometry and licences.**
  - **DO NOT** put a raw third-party geometry in the repo, the wheel or the JSON.
  - **DO NOT** copy the Transition1x loader code.
  - **DO NOT** store a captured article or figure in the repo (licences). Captures live in
    `~/.hacf/ts-hacf/sources/`.
- **The miner.** **DO NOT** let it read a split group (`train`, `val` or `test`). **DO NOT** guess
  the Transition1x child-group names or its energy unit.
- **Network.**
  - **DO NOT** use the network in unit tests; the `no_network` fixture enforces it.
  - **DO NOT** download Transition1x outside slice 05's host job, or before TJ answers Q1.
- **Existing modules.**
  - **DO NOT** edit `coords/`, `opt/`, `probe/`, `scan/`, `calculators/`, `types.py` or
    `tools/licence_gate.py`.
  - **DO NOT** change v0.3.0's probe guard.
- **The prober.** **DO NOT** hand it an active angle outside the F2 window.
- **Tests and data.**
  - **DO NOT** write to `tests/fixtures/`.
  - **DO NOT** let a test run RDKit to build geometry. The generators are committed and run by
    hand.
  - **DO NOT** write outside `tmp_path`.
- **AC pins.** **DO NOT** change an AC threshold, seed or golden key to make a test pass. A
  measured miss goes to the lead, and through the lead to TJ.
- **Eta.** Eta is read-only.

## 7. Risks & Mitigation
- **R1, the shipped table is inert on some AC reactions** (F1). Since R3, DA is seeded from L2's
  captured PDF (bonds only; its dihedral is a gap). On F7-B, SN2 would have no prior.
  - **Mitigation:** the GFN2 gate falls back to the test table and says so, the page counts the
    shipped seeds, and every gap is listed.
- **R2, figure-read values** (L3–L5), and L2's PDF table (R3), cannot be checked by text match.
  - **Mitigation:** the captured PNG with its sha256, a `CHECK-BY-EYE` line, a recorded view by
    the auditor, and the page label.
- **R3, the key ignores charge and bond order** (F9): Cl⁻ cn0 and a Cl radical collide. `hyb` adds
  nothing beyond cn.
  - **Status:** a known limit of the handoff's 1-shell key. The exact-only seed default (F3) keeps
    a mismatch from seeding silently.
- **R4, `concerted` is never emitted** (F17). A known limit, on the page.
- **R5, mixed levels of theory** (F18). Each result and the page carry `theory`.
- **R6, Transition1x "TS" images are CI-NEB climbing images,** not verified saddles. The paper's
  CI-NEB threshold is 0.05 eV/Å.
  - **Mitigation:** `ts_kind: "ci_neb_image"` in every mined record, and on the page.
- **R7, the host job** (6.6 GB plus a full pass) contends with eta.
  - **Mitigation:** below eta, run once, and only after Q1-A. MD5, then sha256. The file stays
    outside the repo.
- **R8, the seed's cost on large systems** comes from the existing coordinate code (P3). It is out
  of scope, and a note goes to the lead for v0.6.0's router budgets.
- **R9, A6b on literature entries equals A6a** (slope 0.0). It is reported as `clipped=()` with
  `hammond_slope=0`, and AC3 proves the shift on the test table only (F14).

## 8. Success Metrics
1. **AC1** (US-005). Two miner runs are byte-identical, on XYZ triplets and on a test-written
   Transition1x-layout HDF5 with split soft links. Each reaction is counted once, and nothing but
   statistics and provenance is output.
2. **AC2** (US-003). The exact sets and golden keys of §5.2 and §5.3, on SN2, Diels-Alder and
   Pd(PH₃)₂ + PhCl.
3. **AC3** (US-006).
   - **On the surrogate,** for all three reactions in A6a and in A6b:
     - `stop_reason == "seeded"`;
     - active deviation ≤ 1e-6;
     - non-bonded ≥ 1.2 Å and bonded ≥ 0.6 × the covalent sum;
     - `ready_for_probe`, and the prober returns without `ValueError`.
   - **A6b** shifts at least one target by ≥ 1e-3 Å and clips at least one.
   - **F2:** the 178° angle is excluded.
   - **On GFN2,** the same floors for all three, in both modes, at release.
4. **The cited table.** `check_priors.py` exits 0, every gap is listed, and the page counts the
   AC reactions the shipped table seeds.
5. **The release gate** (§5.12) passes at the release commit.

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.5.0.1 | slices/01-motif-schema | Create src/eta_tsopt/library/schema.py with MotifEntry (TJ's schema, optional bounds), JSON-object provenance records (lit, mined, approved, synthetic), the motif key parser, a byte-deterministic MotifTable with shipped vs synthetic loads, and lookup over TJ's three fallback levels with ambiguity, theory and the approved flag, plus the no_network test fixture. |
| OPR.0.5.0.2 | slices/02-motif-diff | Add matcher.py (the 1.30 covalent graph, diff_reactant_product with forming/breaking bonds and the coupled angles and dihedrals, canonical 1-shell motif keys) and seeded in-repo generators for the Cl- + CH3Cl and Pd(PH3)2 + PhCl R/P fixtures with margin tests, and prove AC2 with exact sets and literal golden keys on SN2, Diels-Alder and Pd. |
| OPR.0.5.0.3 | slices/03-motif-miner | Add miner.py and its CLI: deterministic MotifEntry statistics (median, IQR, rule bounds, Theil-Sen slope under stated floors) with mined provenance from XYZ triplets and from a Transition1x-layout HDF5 read from the data group only, statistics and provenance only, plus h5py in the dev group and the mining extra, proven by AC1. |
| OPR.0.5.0.4 | slices/04-tier15-seed | Add seed.py with seed_tier15 and Tier15Seed: bonds required and angles/dihedrals optional from exact-level priors by default, A6a or clipped A6b targets, near-linear angles excluded for the prober, enforce on the IDPP midpoint, a coarse frozen relaxation on the caller's objective, collision floors and never-raise stop reasons, proven by AC3 on an IDPP surrogate with a synthetic test table and by a GFN2 acceptance_xtb test. |
| OPR.0.5.0.5 | slices/05-shipped-priors | Make the miner robust for real Transition1x data (replan R3: per-reaction skips, a Z range check, a memory-bounded slope, circular dihedral statistics), ship motif_priors.json with literature entries L1-L5 read from captured sources and every uncited value as a gap, add the mechanical citation check tools/check_priors.py and the shipped-table tests, record the Transition1x licence evidence, and mine the pre-fetched Transition1x in host jobs and merge entries at or above the shipping floor. |
| OPR.0.5.0.6 | slices/06-provenance-hygiene | Make the shipped mined records clean before the v0.5.0 push: a committed, tested merge tool (tools/merge_priors.py) that applies slice 05's 7(f) rule and refuses local paths and a stale miner version, a stop on the Transition1x data-licence finding until TJ answers, a faithful 0.5.0 re-mine run from a stated root with relative paths, the refreshed shipped table, a guard test, the licence addendum, TJ's Credits line, and a whole-tree home-path scan. |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
