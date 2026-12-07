---
id: OPR.0.6.0
mission: release-0.6.0
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope mission create)"
created: "2026-12-07"
intent: "Add Tier 1 conserved-core 3D template projection (CoreTemplate3D, project_conserved_core with a frozen-core spectator relaxation and the active-gradient gate), the confidence-gated UniversalTSRouter (A5: Tier 1, 1.5, 2, 3 with recorded escalations) returning an eta-compatible TSResult, a post-IRC learned-priors loop that stages verified statistics to a candidates file a person approves before merging (TJ's option D), and a minimal CLI, where every shipped core geometry is a cited or recorded-measurement value."
depends_on: []
hacf_schema: 1
hacf_type: SuperPRD
hacf_status: compiled
node_id: null
lore_refs: [ADR-0001, ADR-0005, ADR-0008, ADR-0009, ADR-0013, ADR-0014, ADR-0022, ADR-0026, ADR-0027, ADR-0033, ADR-0037, ADR-0038, ADR-0039, ADR-0040, ADR-0042, ADR-0043, ADR-0044, ADR-0045, ADR-0046, ADR-0047, ADR-0048, ADR-0049, ADR-0050, ADR-0051, ADR-0052]
hacf_source: {draft: spec/active/Draft_PRD.md}
---

# SuperPRD: TS v0.6.0, Conserved-Core 3D Template Projection & Initial Universal Router

## Intent

Add Tier 1 and the front door:
- `CoreTemplate3D` and a cited `conserved_cores.json`;
- `project_conserved_core` (per-fragment fit, anchor-carry snap, frozen-core spectator relaxation, the active-gradient gate);
- `UniversalTSRouter` (A5: Tier 1, 1.5, 2, 3), with a stated Tier 1 eligibility rule, an IRC check against the caller's reaction, and recorded escalations, returning an eta-compatible `TSResult`;
- the learned-priors loop TJ chose (Q3-D): the router stages verified statistics to a candidates file, and a person reviews them and merges them into `learned_priors.json`;
- `python -m eta_tsopt route` and `python -m eta_tsopt learned review|merge`.

Every shipped core is a recorded, re-runnable GFN2-xTB measurement, checked mechanically at release.

> **How to read this mission.**
> - **Author.** Written by `spec-resolve@ts-hacf` (stage row `qitem-20261207114930-255b7601`,
>   model `claude-opus-5-5`) from the architect's draft and the red team's 20 findings (F1–F20).
> - **§5 is the design annex.** Every slice is compiled from it. A builder who finds a slice
>   silent on a point reads §5.
> - **Findings.** Each one's decision is in §2.3, keyed `F1`–`F20`.
> - **TJ's questions.** All four are **answered** (§2.1): Q1 A, Q2 A and F10 A (the Recs), and
>   Q3 **D** (not the Rec: stage, then a person merges). No question is open for v0.6.0.
> - **Prototypes.** They are throwaway, in `$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/`
>   (`EVIDENCE.md`). Every figure in them is a **prototype** figure.
> - **The release gate.** It is in §5.12, verbatim. The lead runs it at release.

## 1. Introduction & Goals

**Problem.** TS has every search method its roadmap names up to v0.5.0, but no front door. A
caller (eta-rxncat, or a person at a shell) must know which of five entry points fits what they
hold. v0.6.0 adds:
- the one entry point that decides from the inputs, runs the richest tier they allow, and falls
  back down the cascade without raising;
- the richest tier itself: when a reaction's active core has a known 3D TS geometry, put that core
  onto the substrate, relax the rest around it, and go straight to P-RFO.

**Sources.** `docs/handoff/v0.6.0.md` ("the handoff", TJ's milestone spec), and the code at `1ce1bfd`.

**TJ's go, verbatim** (advisor row `qitem-20261207113231-f72ddba5af7a8a75`, copy at
`$HOME/.hacf/ts-hacf/inputs/v0.6.0/tj-go.md`):

> "Do: start v0.6.0 for TS and don't stop and wait for an ok from me to stars the next versions.
> Just keep going. Stop only for questions and other major approvals"

**Carried from v0.5.0** (TJ, "Go, cited priors (Rec)", row `qitem-20261206215355-17415bc5b3c3f3f5`):
every shipped chemical value carries a verifiable citation or a recorded, reproducible measurement.
Nothing comes from memory or model recall. A value that cannot be verified stays out and is shown
as a gap.

**Goals.**
1. `library/cores.py` and `library/data/conserved_cores.json`: `CoreTemplate3D`, its provenance
   records, and a byte-deterministic `CoreTable` with shipped and synthetic loads (§5.3).
2. `library/projection.py`: `project_conserved_core` and the Tier 1 gate (§5.4, §5.5).
3. `router/universal.py`: `UniversalTSRouter` A5 (§5.6).
4. `library/overlay.py`: the learned loop of TJ's Q3-D. It stages candidates, and offers review
   and a person's merge (§5.7). The router never writes `learned_priors.json` and never reads it.
5. `cli.py`, `__main__.py`: `route`, `learned review`, `learned merge` (§5.9).
6. The shipped cores, each a recorded GFN2-xTB measurement with committed artifacts,
   `tools/check_cores.py`, and the GFN2 AC1 hard gate (§5.3, §5.11, §5.12).

**Audience.** eta-rxncat, which imports TS and will call the router; TJ, through the CLI and the
v0.9.x benchmarks, which compare these tiers.

**The parent and the substrate (Part B §1).** A shipped core is cut from the TS of its **parent**
system, which TS itself finds: Diels–Alder butadiene + ethylene, and Pd(PH₃)₂ + PhCl. AC1 on GFN2
runs the shipped DA core on a **different, substituted** substrate: isoprene + ethylene, with a
methyl spectator. "Goal 6 met" means at least the DA core ships and AC1 passes on it (F10-A). If
every core is a gap, AC1 on GFN2 has no core, the gate fails and the release stops (§5.12).

## 2. Confidence Mandate

**Score: 9/10.**

**What was measured** (prototypes, §5.13):
- **The SMARTS match (F14).** `~`-only SMARTS on the connectivity-only reactant graph finds the
  intended atom map on both fixtures: DA in 4 of 4 matches, Pd in 4 of 4 (P1).
- **The snap (F2).** On the DA reactant, the per-fragment fit plus the translation anchor-carry of
  §5.4 kept every spectator bond (0 lost, 0 new). `GeodesicInternals` built with all 15 core pairs
  frozen (minimum singular value 0.176). The draft's whole-target snap tore C3–H11 (P1).
- **The Pd snap.** It was tried with a stand-in core (the R/P midpoint, not a TS). It collided
  ("two atoms coincide"), and a local-rotation carry did no better (P2). The stand-in is not a TS,
  so this measures nothing about the real core. It is why §5.4 has a clash stop that escalates,
  and why slice 05 reports the Pd core's fit and projection on its own reactant.
- **The minimiser with a redundant frozen set (R1).** The red team checked it in the code as
  sound (`frozen_projector`'s SVD null space, `enforce`'s pseudo-inverse); P1's build agrees.

**What holds it below 10.**
- The Tier 1 gate quantity (F7, §5.5) and the 0.5 Å fit ceiling (F1) are stated rules. They are
  measured on the surrogate in slices 01 and 02 and on the shipped cores in slice 05, never tuned.
- The real Pd core's behaviour on its reactant is unmeasured until slice 05.

**Questions needed to reach 10:** none for TJ. Every high finding is mechanical (§2.3). An
`update-for-tj` row (id in the handoff to the lead) tells TJ the readings resolve took: F4 (no
read path), F5 (the reaction match), F7 (the gate quantity), F9 (`k_eff` null) and F6 (the
committed artifacts). What is left is measurement, in slices 01, 02 and 05.

### 2.1 The person's decisions (binding for this mission; quoted)

| # | Decision (verbatim) | Row | Compiled here as |
|---|---|---|---|
| Go | "Do: start v0.6.0 for TS and don't stop and wait for an ok from me to stars the next versions. Just keep going. Stop only for questions and other major approvals" | advisor `qitem-20261207113231-f72ddba5af7a8a75` | This mission. |
| Q1 | **"A: own calc + open SI (Rec)"** | answer `qitem-20261207115458-c6b1035d` (question `qitem-20261207113939-cefa121103fd77cb`) | A shipped core is a `computed` record (our own GFN2 TS, IRC-verified) or a `lit` open-licence SI geometry, captured and hashed (§5.3). TJ was told it overturns ADR-0040 and amends ADR-0039, so two amending ADRs are proposed (§5.14 T4a, T4b) for his approval on a page before the release. |
| Q2 | **"A: two small cores (Rec)"** | answer `qitem-20261207115500-34e29b7f` (question `qitem-20261207113939-d6c5f0cdf30d4587`) | `diels_alder_c6_4plus2_v1` and `pd0_pph3x2_arcl_oa_v1` (§5.3). Rh [5+2] and Pd-biarylphosphine are v0.7.0 gaps. A core that fails IRC verification ships as a gap. |
| Q3 | **"D: saved to a temporary file that gets approved by the user to be emerged into the learned prayers JSON"** (dictated; the advisor reads "merged" and "priors") | answer `qitem-20261207115502-9ea660d9` (question `qitem-20261207113939-79c7d20fbdf0b43b`) | **Not the Rec.** The router stages candidates, and a person reviews them and merges them (§5.7). Staging is off by default in the Python API; the CLI stages into the `--out` directory it was given. There is no default path in `$HOME`. The architect's revised draft §5.7 (handback `qitem-20261207115702-6a27a10e`) is the source, as ruled in §2.3 (F4, F8, F9). |
| F10 | **"A: hard gate (Rec)"** | advisor relay `qitem-20261207115504-398b8127` (lead's row `qitem-20261207115532-cd20d589`) | v0.6.0 does not release until AC1 passes on GFN2-xTB: Tier 1, no escalation, converged, IRC-verified (as v0.3.0, ADR-0026). 0.08 is not tuned. A miss goes to `advisor-lead@kernel` with the gate norm and the counts, and the gate is never quietly downgraded (§5.8, §5.12). |

The standing rules also bind:
- the clean room;
- science questions go to TJ;
- every page figure is labelled **prototype** or **audited**;
- heavy jobs go through the host queue;
- push only on TJ's word.

### 2.2 TJ's open questions

None. All four are answered (§2.1), and the lead relayed them on rows
`qitem-20261207115532-cd20d589` (F10) and `qitem-20261207115718-410fe502` (Q1–Q3).

**Build order** still follows the lead's ruling:
- slices 01–04 are the mechanism (schema, projection on the surrogate, router, error handling,
  learned loop, CLI);
- slice 05 holds every shipped value and the GFN2 hard gate.

If a later decision reopened Q1 or Q2, only slice 05 would replan. A change to the learned loop
would replan slices 03 and 04.

### 2.3 Red-team findings: decision per finding

All 20 are decided. 18 are **resolved**, F10 is **resolved by TJ**, and F16 is **resolved as a
statement** (no TS code). None is accepted as a standing risk. Part B points are folded in where
they raised one (marked "Part B").

| F | Sev | Decision | Where |
|---|---|---|---|
| F1 | high | **Resolved (mechanical).** <br>• **Eligibility.** Tier 1 runs only for a template whose best match has `fit_rmsd ≤ CORE_FIT_RMSD_MAX_ANG = 0.5` (a stated rule), whose match list was not truncated, and whose active bonds (in target indices) **equal** the caller's reaction bonds: the R/P diff's forming ∪ breaking when R+P are given, or the caller's bond `active_primitives` when those are given. With `molecule` only, the fit rule alone applies. <br>• **Order between templates:** by `(fit_rmsd, template_id)`. Only the first eligible one runs, and the rest are recorded. <br>• **After a Tier 1 failure** the caller's own tiers still run. Tier 1.5 runs whenever R+P were given, and Tier 2-direct runs unless Tier 2 already ran from the projection (§5.6). <br>• **Tier 3 starts from the caller's `molecule`**, never from a projected geometry (the handoff's "single guess → Lanczos"). <br>• **The match a template is judged on (R7, ADR-0052):** with a required bond set, the lowest-fit match **among those whose actives equal it**, ties to the smallest `atom_map`; if none does, the lowest-fit match overall (`active_mismatch`). The projection uses the same rule, so it projects the chosen map. <br>• **Tests:** a template whose actives differ from the R/P diff is skipped (`active_mismatch`), and Tier 1.5 runs. | §5.6, slices 02, 03, 05 (R7) |
| F2 | high | **Resolved (mechanical; the handoff's steps are unchanged, and only how spectators follow the snap is defined).** <br>• Each connected fragment of the matched graph that holds matched atoms is first moved rigidly by the proper-rotation Kabsch fit of its matched atoms. A fragment with fewer than 3 matched atoms, or with collinear ones (second singular value ≤ 1e-3 Å), is translated by the centroid difference. <br>• Then the matched atoms are set to `core_coords`, and every other atom is translated with its **anchor**, the graph-nearest matched atom (BFS over the target graph from the matched atoms in ascending index; the first to reach an atom owns it). Every bond inside a spectator subtree, and each subtree's bond to its anchor, keeps its exact length. <br>• A non-bonded pair closer than `CLASH_MIN_ANG = 0.5` after the snap, or a `CoordinateError` at the build, stops with `coordinate_error`, and the router escalates. <br>• **Tests:** a surrogate with a spectator on each fragment, and the DA fixture snapped onto a synthetic core, keep every spectator bond. P1 measured this and the draft's tear. | §5.4, slice 01 |
| F3 | high | **Resolved (mechanical).** <br>• **Before any calculator call, `route()` validates:** shapes and finiteness; reactant and product both given or both omitted; `product` and `active_primitives` not both given; active indices in range with no duplicates; an active angle at `molecule` inside the prober's window; the R/P diff computed (a `ValueError` there is bad input, raised before any call); the kwargs bans (`initial_mode`, `coords`; `executor` other than `"serial"`); `tier1_gate > 0`; a known `irc_mode`; and a `max_grad_calls` ≥ 1 or `None`. <br>• **After the first calculator call**, a `TSOptError` or `ValueError` raised inside a stage is caught, recorded as `exception:<Class>: <message>`, and the cascade escalates. Any other exception type is a bug and propagates. <br>• **Tests:** a prober patched to raise `ValueError` after Tier 1 has spent calls; `run()` patched to raise `CoordinateError` (L2); a 4-atom input on the 3-atom LEPS surface (the first call raises `ValueError`, and every stage escalates to a `converged=False` result). | §5.6, §5.10, slice 02 |
| F4 | high | **Resolved: no read path in v0.6.0; the loop stages and merges only.** <br>• **Why it is mechanical:** handoff §2.3 asks only to "Update the corresponding `MotifEntry` in a … overlay table". TJ's Q3-D adds a staging file and a person's merge. Neither says the learned table is read back into seeding. <br>• The revised draft's "Use" (`use_learned`, `learned_priors_path` read by the router, `MIN_LEARNED_SAMPLES`) would need a `learned` scheme in the audited `schema.py`, which §6 forbids, because `seed_tier15` takes only a `MotifTable` whose entries need `lit` or `mined`. The alternative is a mislabelled record, which the cited-values rule forbids. <br>• So the router has **no** `use_learned` and **no** read of `learned_priors.json`. A test asserts that seeding is identical with and without a staging path, and that the router opens no learned file for reading. <br>• TJ is told on the update row. Reading learned entries back is a later version's scope. | §5.7, slice 03 |
| F5 | high | **Resolved (mechanical).** <br>• **Success** = the stage's search converged **and**, with `irc=True`, `IRCReport.irc_verified` **and**, when R+P were given, `irc_reaction_match` is `True`. <br>• **The match rule** (stated; amended by replan R2): over the diff's forming set F and breaking set B (never both empty), using `covalent_graph` of `IRCReport.forward.x` and `backward.x`, with the ends either way round: <br>  – one end is the **P-end**: every bond of F is present and no bond of B is present; <br>  – the other is the **R-end**: every bond of B is present and no bond of F is present; <br>  – the bonds outside F ∪ B are the same set at both ends. <br>  An empty F or B needs no special case. The third rule compares the IRC ends with each other, not with the caller's R, so a pre-complex is ignored but a larger exchange is not. A partial-F end (a stepwise intermediate) is a mismatch. <br>• Without R+P it is `None`, and the diagnostics say `unchecked`. <br>• **Candidates are staged only on `True`.** A mismatch escalates with `irc_reaction_mismatch`. <br>• **Tests:** a surrogate whose saddle is not the caller's reaction (R/P swapped to a different bond set) verifies by IRC and still escalates; and the R2 cases of slice 02 item 13(g1)–(g4). | §5.6, §5.7, slices 02, 03 |
| F6 | high | **Resolved (mechanical).** <br>• **The artifacts are committed** under `research/cores/v0.6.0/<template_id>/`: `ts.xyz`, `result.json` and `template.json` (the non-numeric template fields). They are our own MIT output, a few kB each, and they are not in the wheel: `research/` is outside `src/`. So the check runs on any clone and in CI, with no `$HOME` dependency. <br>• **The record** (§5.3) holds: the command, with repo-relative paths; `env`; the versions; the sha256 of every input, of `ts.xyz`, of `result.json` and of the shipped `motif_priors.json`; `atom_map`; `frame`; and the IRC verdict, match, `n_imaginary` and frequency. <br>• **The gate re-checks** the verdict from `result.json`, not from the record (`check_cores check`). <br>• **"Reproducible" is tested:** `check_cores rerun`, a GFN2 host job in the release gate, re-runs each recorded command and requires a verified, reaction-matched TS whose mapped core is within `CORE_RERUN_TOL_ANG = 0.01` Å (Kabsch) of `core_coords`, on the same priors sha. <br>• **This departs from the draft's ADR-A text** ("the TS file is kept outside the repo"). Committing our own artifacts is what makes the gate checkable anywhere; the proposed ADR-A says so, and TJ approves or rejects it. <br>• **Lore:** ADR-A (amends ADR-0039) and ADR-B (amends ADR-0040), as TJ's Q1 answer requires (§5.14 T4a, T4b). The existing nodes are not edited. | §5.3, §5.12, slice 05 |
| F7 | high | **Resolved (mechanical; the handoff's constant is unchanged).** <br>• **The quantity:** `gate_norm = ‖λ_A‖₂`, where λ is the minimum-norm least-squares solution of `B_Fᵀ λ = g_x` over the **whole frozen set** F, at the relaxed geometry. `B_F` is rows 0..k−1 of the minimiser's `GeodesicInternals.b_matrix(x)`. λ_A is λ on the template's active rows. At a constrained minimum, λ is the generalized force the environment puts on each frozen primitive. Fitting over F, not A alone, stops strain on non-active pairs from leaking into λ_A, and minimum-norm makes λ unique. <br>• **Bond-only actives in v0.6.0:** `CoreTable` refuses a template whose actives include an angle or dihedral, so the norm is in Eh/Å. <br>• The value is measured on the surrogate (slice 01) and on GFN2 (slice 05), and reported, not tuned. The Cartesian core-gradient norm is also reported, as a diagnostic. | §5.5, slices 01, 05 |
| F8 | medium | **Resolved:** candidates are staged **only from R+P runs**, with keys and primitives from `diff_reactant_product` (bonds, coupled angles, dihedrals). `matcher.py` is not edited. A run without a product records `learned: skipped:no_reactant_product`. | §5.7, slice 03 |
| F9 | medium | **Resolved: `k_eff` is `null` in v0.6.0** (candidates and `empirical_k_eff`). The revised draft's "`|λ_min|` from the Hessian the IRC check already computed" is not available: `IRCReport` carries no Hessian, `eigenvalues` is `None` in `"frequencies"` mode, and `opt/` is not edited. A new Hessian would cost 6N xtb gradients per run, and the handoff's "curvature along the imaginary mode" has no agreed unit here. So each candidate stores the measured `imag_freq_cm1` (from `IRCReport`; `null` in eigenvalues mode), and no k_eff is invented. Defining it is TJ's science for a later version, and TJ is told on the update row. | §5.7, slice 03 |
| F10 | medium | **Resolved by TJ: "A: hard gate (Rec)"** (relay `qitem-20261207115504-398b8127`). | §2.1, §5.8, §5.12, slice 05 |
| F11 | medium | **Resolved** (one writer helper for both files, the candidates file and `learned_priors.json`). <br>• **The lock:** `fcntl.flock(LOCK_EX \| LOCK_NB)` on the sidecar `<path>.lock`, retried every 0.05 s up to `OVERLAY_LOCK_TIMEOUT_S = 10.0`, then `locked`. Without `fcntl` it is `lock_unavailable`. The kernel releases the lock on process death, so it never goes stale. On NFS it is a documented limit. <br>• **Under the lock:** read, update and write. A corrupt, foreign-schema or newer-schema file gives `unreadable` and is never overwritten. <br>• **The write:** stale `.{name}.*.tmp` files are removed (writers create them only under the lock). The new file goes to `.{name}.<uuid>.tmp`, is flushed and fsynced, then `os.replace`d; the directory fsync is best effort. <br>• **Growth:** at most `MAX_OBSERVATIONS_PER_KEY = 1000` merged observations per key (oldest dropped) and `MAX_CANDIDATES = 10000` staged (oldest dropped). <br>• **Errors:** an `OSError` gives `io_error:<Class>`. **The router never raises from staging** (a `skipped:<reason>`). `learned merge` exits 1 on these. | §5.7, slice 03 |
| F12 | medium | **Resolved.** Each `learned_priors.json` entry carries `approved: false`, which no code sets to `true`. A merge onto a key whose entry has `approved: true` (possible only by hand) refuses that candidate with `approved` and leaves the entry byte-identical. Merging is the person's acceptance of an observation, not the motif table's `approved` flag, which stays TJ's (ADR-0037). AC3's test seeds such an entry. | §5.7, slice 03 |
| F13 | medium | **Resolved.** `core_rmsd` is **Kabsch-aligned** (`opt.irc.kabsch_rmsd` over the mapped atoms vs `core_coords`). AC1 also asserts that the relaxation converged, and records `core_rmsd_after_prfo`. | §5.4, §5.8, slices 01, 05 |
| F14 | medium | **Resolved.** <br>• **Which graph:** a template's SMARTS is written against its parent's **reactant** covalent graph (the 1.30 rule). The router matches `reactant` when given, else `molecule`. A TS-like `molecule` may not match, and then Tier 1 is skipped (`no_template_match`). <br>• **How many matches:** `maxMatches = CORE_MAX_MATCHES = 10000`. A list that reaches it sets `match_truncated`, and Tier 1 is skipped. <br>• **Test:** slice 05 tests that each shipped core matches its own reactant fixture with the intended atom map. | §5.3, §5.4, slices 01, 05 |
| F15 | medium | **Resolved.** <br>• `max_grad_calls: int \| None = None`. The budget is checked between stages: once the counted calls reach it, no later stage starts, and the escalation records `budget`. Default `None` (unbounded) is stated. <br>• The IRC runs per stage, because success needs it (F5). <br>• **Counts** come from a counting proxy around the caller's calculator. The prober therefore runs serially, and a non-serial `executor` is refused up front. Per-stage counts are proxy deltas, so the totals are exact by construction. | §5.6, slice 02 |
| F16 | medium | **Resolved as a statement; no TS code.** Through eta's sketched `find_saddle(state, engine, *, options: Mapping[str, ScalarValue])`, only Tier 1 (a match on `state`) and Tier 3 are reachable, because scalar options cannot carry `reactant`, `product` or `active_primitives`. Mapping `TSResult` to eta's `TSValidation` (`n_imaginary`, `imaginary_frequency_cm1`, NaN energy) is eta's adapter, in eta's release. The router's docstring says this. | §5.6, §7 R7, slice 02 |
| F17 | low | **Resolved.** <br>• **`route` exit codes:** 0 when converged, (IRC-verified or `--no-irc`) and `irc_reaction_match` is not False (R5, ADR-0051); 1 otherwise; 2 on bad arguments, including a missing xtb binary (R5). <br>• **JSON:** `allow_nan=False`, with NaN/inf written as `null`, numpy values as plain types, and `sort_keys=True, indent=1`. <br>• **`--out`** must not exist or must be empty, else exit 2. <br>• **Inputs:** guess, R and P must share the same element sequence, else exit 2. `--calc leps` takes 3 atoms only, else exit 2. A `--stage-to` path or a `learned merge --into` path inside the installed package exits 2. <br>• **`learned` exit codes:** 0, 1 (a refused candidate, or a lock or IO skip), 2 (including `merge` on a missing CANDIDATES file, R5). | §5.9, slice 04 |
| F18 | low | **Resolved.** `cores.py` has its own record parser. The `lit` core record has its own fields (§5.3), not ADR-0039's `read_from`/`unit`/`quote`. No `lit` core ships (TJ's Q2-A). | §5.3, slice 01 |
| F19 | low | **Resolved.** A new test surface, `tests/unit/core_surrogate.py`, is a deliverable of slice 01. It is an analytic energy and gradient with a central finite-difference Hessian of the analytic gradient (step 1e-4 Å), it has a first-order saddle whose IRC verifies in `"eigenvalues"` mode, and it carries a synthetic template cut from that saddle (§5.8). | §5.8, slice 01 |
| F20 | low | **Resolved.** <br>• **`guard_home`** (new `tests/unit/v060_guards.py`): it points `HOME` at `tmp_path/home` and asserts that the real home's `.eta_tsopt` is unchanged (existence and mtime, read via `pwd`). Every v0.6.0 test module uses it with `no_network`. <br>• **The host-queue rule** moves from §6 to the process rules. <br>• **The missing constraints** are added to §6: <br>  – no file when `learned_staging_path is None`; <br>  – the router never writes or reads `learned_priors.json`; <br>  – inputs are never modified; <br>  – a Tier 1 failure never discards caller inputs; <br>  – nothing is staged without `irc_reaction_match`. | §6, slices 01–04 |

**Part B points, also decided:**
- **The gate's gradient call.** `GeodesicMinimizer` does not return the gradient vector, so the gate spends one gradient call at the relaxed geometry. The call is counted.
- **Templates and the frozen list.** Active bonds are core pairs, so they are already in the frozen pair list, and the gate indexes the template's actives by their pair rows.
- **L1's test** comes in through `active_primitives` (Tier 2 → Tier 3). A `molecule`-only H₃ goes straight to Tier 3.
- **A Tier 2 product guess.** Tier 2-direct after an R+P seed stop uses the diff's bonds, with `product_active_values` measured on P.
- **A staging path or a merge target inside the package** is refused up front.
- **The temp-file naming and cleanup** follow F11.

### 2.4 Replans

- **R1 (2026-12-07, lead's row qitem-20261207124800-e3947f72, after the slice 01 audit, row qitem-20261207124732-89f4739b).** It adds slice **06-core-record-hardening** (OPR.0.6.0.6), ordered after 04 and before 05; slice 05 now depends on it. It closes:
  - **dev 5:** the `computed` parser refuses a local, home or `..` path in `inputs[*].path` and `env`, and an `inputs` not shaped as in §5.3; `${HOME}` joins the home parts;
  - **dev 4:** `relax_converged` is true when the gate's coordinate build fails after a converged relaxation;
  - **the nit:** the `template_id` regex is applied with `fullmatch`.

  **Why audited slice 01 code is edited:** the parser is the one choke point for every load (`CoreTable.load`, `load_shipped`, `check_cores`), so a check only in `check_cores` would let `CoreTable.load` accept the path. These are the only audited edits in the mission, in their own slice. Slices 02–04 are unchanged.
- **Seed deviations (R1):** slice 05's `depends_on` gains OPR.0.6.0.6, and its item 2(b) home-path check names the parser rules and the widened text scan. Slice 01 is not changed.
- **R2 (2026-12-07, lead's row qitem-20261207132240-004510a6fd283885, after slice 02 was built at 2f69ab9 and before its audit).** The builder found, by reading the code, two defects in the F5 match rule:
  - an empty F could never match, because "not all of F" is false for an empty set;
  - bonds outside F ∪ B were ignored, so a larger exchange (AC+BD against F={AC}, B={AB,CD}) matched.

  **The amended rule** (F5 row, slice 02 item 6): the R-end has none of F, and the bonds outside F ∪ B are equal end to end. This is mechanical: it is what "the IRC verifies the caller's reaction" means, and the pre-complex intent is kept. **Prototype**: `$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/p3_match_rule.out`. **Changed:** slice 02 items 6 and 13 only. Slices 03–06 state no rule and are unchanged.
- **Seed deviations (R2):** slice 02 item 6 (the rule) and item 13 (tests (g1)–(g4) added; (g) kept). Its built code at 2f69ab9 is amended by the builder, and the audit judges it against this text.
- **R3 (2026-12-07, lead's row qitem-20261207134857-9b728134dc76d6f6, after the slice 03 builder
  halted before any code, row qitem-20261207134840-83c825ff).** The lead's rulings, all mechanical:
  - `candidate_id` was not unique, because two primitives can share a motif key (the surrogate
    has 8 primitives and 5 keys). It is now `<run_id>:<n>:<key>`, one observation per primitive,
    as the miner counts, and test 9(b) expects `2 × multiplicity` samples;
  - the router records `skipped:<status>` over `stage_candidates`' bare status;
  - a value that cannot be computed skips the whole run as `skipped:coordinates`;
  - merge stores `candidate_id` in each observation and skips one already merged, so it is
    idempotent across its two writes; §5.9's "nothing written" is corrected.

  **Changed:** slice 03 (items 3, 4, 6, 7, tests 9(a), 9(b), and (l)–(n) added) and this
  mission (§5.7, §5.9). Slice 04's text already prints `SKIPPED <status>` and splits ids on
  commas, which motif keys never contain, so it is unchanged, as are slices 01, 02, 05 and 06.
- **R4 (2026-12-07, lead's row qitem-20261207145523-01643f43d4336bb0, on the slice 03 audit,
  row qitem-20261207145457-12acf4ce).** The lead's rulings, all mechanical:
  - **the `theory` path gap** (audit point 8; a caller's path-bearing `theory` was staged
    verbatim): option A, a `ValueError` at construction when staging is on, plus
    `stage_candidates` refusing any path-bearing candidate as `refused_path`;
  - **the status-order errata** for slice 03 item 6 (§5.7);
  - **duplicate keys in a learned file** are `unreadable`, so an approved entry is never
    dropped (F12);
  - **CLI notes:** the first review omits `--learned`, no traceback, and the `.lock` sidecar
    is documented.

  **Placement:** slice 04, whose `hacf_touches` gains `router/universal.py`,
  `library/overlay.py` and `tests/unit/test_learned_paths.py`, with each audited edit limited to
  the named check. Slices 01–03 are audited and their requirements are not reopened. Slices 05
  and 06 are unchanged.
- **R5 (2026-12-07, lead's row qitem-20261207161916-441904cb5c4684af, on the slice 04 audit,
  row qitem-20261207161849-09f25bc5).** The lead's rulings:
  - **`learned merge` on a missing CANDIDATES file** exits 2 with one stderr line, writing
    nothing (mechanical);
  - **`--calc xtb` with no binary** exits 2 with one stderr line and no `--out` (mechanical);
  - **a False `irc_reaction_match`** makes `route` exit 1, and the ROUTE line gains `match=`.
    F17 and ADR-0047 conflicted; this resolves toward the ADR as a spec fix, not new science
    (ADR-0051 proposed). **Reversible:** the release page tells TJ that reverting is deleting one
    clause, and that eta's adapter reads `irc_reaction_match` either way.

  **The ROUTE line:** slice 04's audited test (a) `fullmatch`es an unchecked run's line against
  a regex that ends at `learned=…$`, so `match=` is appended only when the match was checked.
  The lead's "in all cases" would need that audited test edited.

  **Placement:** slice 06 (items 7–10, `cli.py` and a new `tests/unit/test_cli_exits.py`), the
  next unbuilt slice and the one before slice 05, whose host runs read the exit code. Slices
  01–04 are audited and not reopened; slice 05 is unchanged (it already makes a run with a
  False match, or an exit-1 route, a gap).

  **FYIs for the release page (no spec change):**
  - an `OSError` writing `ts.xyz` or `result.json` (disk full, permissions) prints a traceback
    and exits 1, after the search;
  - a `ValueError` raised mid-search, after calculator calls, also exits 2, which is broader
    than "before any calculator call";
  - extended XYZ (more than 4 fields a row, or more than one frame) is refused with exit 2.
- **R6 (2026-12-07, lead's row qitem-20261207163259-c4f2141d81d446b2, after the slice 06 builder
  halted, row qitem-20261207163238-5776da2a).** Two audited tests conflicted with R1 and R5. The
  lead's ruling, option A: the rules stand, and exactly three named lines of audited tests change:
  - **`test_core_schema.py:33`**, the valid `COMPUTED` fixture's `"inputs": {}`, gains the three
    roles with repo-relative paths and a 64-hex sha (R1 item 1 refuses an empty `inputs`). No
    shipped or packaged record is affected: `conserved_cores.json` holds no templates, and no
    other file in the repo carries a `computed` record;
  - **`test_cli.py:240,251`**, test (d)'s `endswith("learned=staged:8")` and
    `endswith("learned=off")`, gain ` match=True` (R5's field, on a matched R+P run). Printing
    `match=` only on False was rejected: True and unchecked would look the same.

  **Changed:** slice 06 (items 6, 9 and 10, the task list, the Negative Space, the proof
  contract, and `hacf_touches`). A grep of every test for ROUTE-line expectations and
  computed-record fixtures found no other conflict.
- **R7 (2026-12-07, lead's row qitem-20261207193854-34ddb27250045109, after the slice 05 builder
  halted).** The lead's rulings:
  - **Tier 1 picks a match by the active rule, then by fit** (option A). Per-fragment fitting
    makes a twin that reverses only the diene fit exactly as well as the intended map. On DA's
    own parent both fit at 0.067768 Å and the twin won (`active_mismatch`); on isoprene the right
    map won by about 1e-6 Å, so AC1 passed on noise. This is a defect: F1 always meant the
    actives to equal the diff. The fix adds no constant and tunes nothing (ADR-0052 proposed).
    The rule applies to both F1 sources (the R/P diff, or the caller's bond actives); with
    `molecule` only, nothing changes;
  - **`test_core_schema.py::test_shipped_table_has_gaps_only`** is rewritten to describe the
    shipped table item 5 defines, data-driven;
  - **the builder's in-passing decisions** are written into slice 05 items 1, 2, 5 and 7:
    - the product is **1-methylcyclohexene** (a name slip; the structure was already fixed);
    - MMFF's inter-fragment terms are kept;
    - `template.json` is written after the run;
    - the `check` order, and a `lit` capture is any file with the sha;
    - `xtb_version` comes from `xtb --version`, with an extra `xtb_version_source` key, which
      slice 06's parser accepts;
    - `build_table.py` is committed;
    - `prfo_grad` is read through a wrapper in the test.

  **Allowed audited edits:** `library/projection.py` (item 10), `router/universal.py` (item 11) and
  one function of `tests/unit/test_core_schema.py` (item 13). A grep of every test found no
  other audited line that breaks: the default argument keeps every existing `match_core` and
  projection call, and a template that was eligible is chosen identically. Gate steps 3 and 4
  are re-run after the change.
- **R8 (2026-12-07, lead's row qitem-20261207205650-a49bd9c2b43042c3, resumed on row
  qitem-20261207210136-1c9497ff, after the release bump to 0.6.0 at `623f1e6`).** The bump
  breaks the audited v0.5.0 test `tests/unit/test_shipped_priors_r5.py:62`, which asserts every
  mined record's `miner` equals `f"eta_tsopt {__version__}"` (host run `ts-v060-bump-unit`:
  1 failed, 1275 passed). TJ's v0.5.0 decision is that a mined record carries the version that
  mined it, and the shipped table was mined at 0.5.0. The lead's ruling, mechanical:
  - the test pins the mining release as one module-level constant, `MINED_BY = "eta_tsopt
    0.5.0"`; the `__version__` import goes and the line 48 docstring follows;
  - **no re-mine:** it would change the priors sha that `check_cores rerun` requires
    (`priors_sha256`) and cascade into the Diels-Alder core;
  - `tools/merge_priors.py:109` keeps requiring the current version, because it checks a fresh
    mine.

  **Placement:** a new slice **07-release-version-pin** (OPR.0.6.0.7, after 05), since slices
  01–06 are audited. A grep of `tests/` and `tools/` for `__version__`, `eta_tsopt_version` and
  `"miner"` found no other line that pins shipped data to the current version.

  **`mission.yaml`:** R1 listed slice 06 (order 45) after slice 05 (order 50), which
  `hyper_scope.py` refuses (`lifecycle_order_invalid`). The two entries are swapped, orders
  unchanged, by TJ's word (advisor row qitem-20261207210125-2ccaee7a, option A).
- **Seed deviations (R8):** none. Slice 07 is new; no other slice changes.
- **Seed deviations (R7):** slice 05's intent, `hacf_touches`, `lore_refs`, items 1, 2, 5, 6(b),
  7, 8 and 10–13, the task list, the Negative Space, the proof contract and the source material;
  this mission's F1 row, §5.4 step 2 and §5.6 eligibility.
- **Seed deviations (R6):** slice 06's items 6, 9 and 10, the task list, the Negative Space, the
  proof contract and `hacf_touches`.
- **Seed deviations (R5):** slice 06's intent, `depends_on`, `hacf_touches`, `lore_refs`,
  items 7–10, task list, Negative Space, proof contract and Dependencies; this mission's F17
  row and §5.9.
- **Seed deviations (R4):** slice 04 items 5, 7–10, its Negative Space, proof contract and
  `hacf_touches`.
- **Seed deviations (R3):** slice 03 items 3, 4, 6, 7 and 9. No ADR: ADR-0048's loop stands,
  and these are its mechanics.

## 3. Scope

### 3.1 In scope
1. **`src/eta_tsopt/library/`:** `cores.py`, `projection.py`, `overlay.py` (staging, review, merge), `data/conserved_cores.json`, and the export lines in `library/__init__.py`.
2. **`src/eta_tsopt/router/`** (`__init__.py`, `universal.py`), **`src/eta_tsopt/cli.py`** and **`src/eta_tsopt/__main__.py`**.
3. **`tools/check_cores.py`** (`derive`, `check`, `rerun`).
4. **`research/cores/v0.6.0/<template_id>/`:** the committed artifacts of each shipped core.
5. **Fixtures:** `tests/data/isoprene_ethylene/` (generator plus R/P), made in-repo with RDKit like ADR-0034.
6. **Tests:** unit tests per module; `tests/integration/test_universal_router.py` (the handoff's file, light); `tests/acceptance/test_ac1_core_xtb.py` (GFN2).
7. **Host jobs:** computing the two cores (slice 05); and, at release, the AC1 GFN2 job and the `check_cores rerun` job.

### 3.2 Out of scope
- **No edit to audited code:** `types.py`, `errors.py`, `coords/`, `opt/`, `probe/`, `scan/`, `calculators/`, `library/schema.py`, `matcher.py`, `seed.py`, `miner.py`, `tools/licence_gate.py`, `tools/check_priors.py`, `tests/unit/conftest.py`. The router contains L2 and the other errors (F3), so **no slice changes audited code**.
- **Reading `learned_priors.json` into seeding** (F4), and a `k_eff` value (F9).
- **The handoff's two large example cores** (TJ's Q2-A): gaps, to v0.7.0.
- **B1 in the cascade.** A5 has none, and `find_ts_b1` stays callable.
- **A6b by default.** It runs only with a caller-supplied `delta_e_rxn_eh` (L4).
- **A console-script entry point**, parallel routing, a job queue or a server.
- **Tuning** any v0.1.0–v0.5.0 default, the 0.08 gate, or the new stated rules.
- **eta adapter code**, and writing to eta-rxncat.
- **A roadmap change.** One release holds (§3.3).

### 3.3 One release
One release, five slices. The red team judged one release sound given F4 (write-only) and F8 (R+P
only), and both are adopted. So no split goes to TJ.

## 4. User Stories (Atomic)

| ID | User Story | Acceptance Criteria | Priority | Slice |
|---|---|---|---|---|
| US-001 | Core schema | A `CoreTemplate3D` JSON round-trips exactly. A shipped load rejects, each with `ValueError`: no `computed`/`lit` record (`uncited`); a `synthetic` record; a non-`~` bond; non-contiguous map numbers; symbols that differ from the SMARTS atoms; a non-finite coordinate; a non-bond active; `approved=True` without an `approved` record; a duplicate id. | must | 01 |
| US-002 | Projection (AC1 unit) | On the surrogate, a substituted substrate with a spectator **on each fragment** projects: `stop_reason == "projected"`, relaxation converged, Kabsch `core_rmsd < 0.01` Å, every spectator bond kept. Then Tier 1's P-RFO converges with no escalation. | must | 01, 02 |
| US-003 | Gate escalation (AC2) | A hindered surrogate gives a measured `gate_norm > 0.08`. The router escalates to Tier 2 from the projected geometry, and returns a converged, IRC-verified, reaction-matched TS. `diagnostics["escalations"][0]` names `tier1_gate` with the norm. | must | 02 |
| US-004 | Input shapes | Template-matching input → Tier 1. R+P → Tier 1.5. `active_primitives` → Tier 2. `molecule` only → Tier 3. One test each. | must | 02 |
| US-005 | Never raises after a call | Each tier's failure, a `ValueError` or `CoordinateError` mid-cascade, and an IRC reaction mismatch all escalate and are recorded. Bad input raises before any call. | must | 02 |
| US-006 | Learned loop (AC3) | A verified, reaction-matched R+P route with a staging path stages one candidate per diff key: scalars and provenance only, no coordinates, no home path. `merge` of the accepted ids adds them to `learned_priors.json` and recomputes median and IQR; `review` writes nothing. An `approved: true` entry stays byte-identical. Shipped tables are unchanged. With no staging path, no file is created. | must | 03 |
| US-007 | CLI | `python -m eta_tsopt route` writes `ts.xyz`, a valid `result.json` and (unless `--no-stage`) `learned_candidates.json` in `--out`, prints the `ROUTE` line, and exits 0/1/2. `learned review` and `learned merge` work as §5.7. | must | 04 |
| US-008 | Shipped cores | Every shipped core passes `check_cores check`, and the release passes `check_cores rerun`. An uncited core cannot load. The rest are gaps. | must | 05 |
| US-009 | AC1 on GFN2 (hard gate) | The shipped DA core on isoprene + ethylene: Tier 1, no escalation, converged, IRC-verified, reaction-matched, `core_rmsd < 0.01` Å before P-RFO. | must | 05 |

## 5. Technical Specifications

### 5.0 Blast radius (measured at `1ce1bfd`)
- `python3 .agents/scripts/hyper_ledger.py show`: 11 nodes, 0 removed (delta mode).
- `impact --nodes library` gives `["library"]`.
- `impact --files src/eta_tsopt/cli.py,src/eta_tsopt/__main__.py,src/eta_tsopt/router/universal.py` gives
  `unmapped`. So resolve created the **`router`** node: `ensure-node --id router --dimension
  Module --parent eta_tsopt --depends-on library,probe,saddle_search,scanner,minimizer,coordinates,calculators_core,core_contract
  --files 'src/eta_tsopt/router/*,src/eta_tsopt/cli.py,src/eta_tsopt/__main__.py,tests/unit/test_router*.py,tests/unit/test_cli.py,tests/integration/test_universal_router.py'`.
  It is dirty until the audit's reconcile. CLI and router are one node: the CLI is a thin front
  door over the router.
- **What changes.** New code and tests only. `library` gains files (`library/data/**` is already
  its glob). No existing module's contract changes. The version bump in `pyproject.toml`
  (`core_contract`, all 10 nodes) is the lead's, at release.

### 5.1 Units, constants, conventions
- Å and Eh throughout; gradients Eh/Å; frequencies cm⁻¹; masses Da (RDKit's most common isotope,
  as `IRCVerifier`). Coordinates `(3N,)` or `(N, 3)`; inputs are never modified.
- **Failure is a result** (ADR-0008). An exception means bad input, raised before any calculator call (F3).
- **The new stated rules** (constants, each in the module that owns it, none a cited value):

| Constant | Value | Module | Why |
|---|---|---|---|
| `TIER1_GATE_EH_PER_ANG` | 0.08 | `projection.py` | the handoff's number |
| `CORE_FIT_RMSD_MAX_ANG` | 0.5 | `projection.py` | F1 eligibility ceiling |
| `CORE_MAX_MATCHES` | 10000 | `projection.py` | F14 |
| `CLASH_MIN_ANG` | 0.5 | `projection.py` | F2 |
| `IMAG_FREQ_TOL` | 0.25 | `cores.py` | the expected range is measured × (1 ± tol), reported, never gated |
| `CORE_COORD_TOL_ANG` | 1e-6 | `tools/check_cores.py` | re-derivation |
| `CORE_RERUN_TOL_ANG` | 0.01 | `tools/check_cores.py` | F6 re-run |
| `OVERLAY_LOCK_TIMEOUT_S` | 10.0 | `overlay.py` | F11 |
| `MAX_OBSERVATIONS_PER_KEY` | 1000 | `overlay.py` | F11 |
| `MAX_CANDIDATES` | 10000 | `overlay.py` | F11 |

### 5.2 Test surfaces and guards
- **`tests/unit/v060_guards.py`** (slice 01): the `guard_home` fixture (F20). `tests/unit/conftest.py` belongs to `core_contract` and is **not** edited, so each v0.6.0 module imports the fixture and uses `pytestmark = pytest.mark.usefixtures("no_network", "guard_home")`.
- **`tests/unit/core_surrogate.py`** (slice 01; F19, §5.8).

### 5.3 `CoreTemplate3D`, its records and `conserved_cores.json` (TJ's Q1-A, Q2-A)

**The model** (frozen pydantic, `extra="forbid"`; the handoff's field names):
- `template_id`: `^[a-z0-9_]+_v[0-9]+$`.
- `reaction_class: str` (non-empty).
- `core_smarts`: parsed by RDKit. Every atom carries a map number, `1..n` contiguous and unique; **every bond is `~`**; components separated by `.` are allowed (two-fragment reactants).
- `core_symbols`: one per map number, in map order, equal to the SMARTS atoms' elements (each SMARTS atom must name exactly one element, `[#6:1]` or `[Pd:1]`).
- `core_coords`: n rows of 3 finite floats, Å, in the **centroid frame** (the mapped TS atoms minus their centroid; no rotation).
- `active_primitives`: `InternalPrimitive`s on **core indices** (map − 1), **bonds only** (F7), at least one, no duplicate pair.
- `expected_imag_freq_range: tuple[float, float] | None`: `None`, or `lo < hi < 0`.
- `approved: bool`: `True` only with an `approved` record (TJ's flag; no code sets it).
- `provenance: list[str]`: each string one JSON object (`json.dumps(sort_keys=True)`), as in v0.5.0.

**The records** (`cores.py`'s own parser, F18). The schemes are:
- `computed` (TJ's Q1-A). Required keys:
  - `scheme`, `template_id`;
  - `command`: argv list, repo-relative paths only (R5-P);
  - `env`: `{"OMP_NUM_THREADS": "1"}`;
  - `calculator`: `"xtb"`, `method`: `"GFN2-xTB"`, `xtb_version`, `eta_tsopt_version`;
  - `inputs`: `{role: {"path", "sha256"}}` for the guess, reactant and product: exactly those three roles, exactly those two keys, a repo-relative path with no `..`, and a 64-character lowercase hex sha (replan R1);
  - `priors_sha256`: of `src/eta_tsopt/library/data/motif_priors.json` at the run;
  - `artifact_dir`: `research/cores/v0.6.0/<template_id>`;
  - `ts_sha256`, `result_sha256`;
  - `atom_map`: TS atom index per core index;
  - `frame`: `"centroid"`;
  - `tier_used`, `irc_verified`, `irc_reaction_match`, `n_imaginary`, `imag_freq_cm1`;
  - `charge`, `multiplicity`, `date` (UTC ISO date).
- `lit`: `url`, `locator`, `licence` (one of `CC-BY-4.0`, `CC0-1.0`, `MIT`), `artifact_sha256`, `atom_map`, `frame`. The capture lives outside the repo. None ships.
- `synthetic`: test-only. Refused by the shipped load.
- `approved`: TJ's only.

Unknown schemes or missing keys are refused.

**`CoreTable`:**
- `schema: "eta_tsopt.conserved_cores/1"`, `templates` (sorted by id) and `gaps: [{template_id, reason}]`.
- `load(path, *, allow_synthetic=False)` and `load_shipped()` (the package file via `importlib.resources`).
- `dump(path)` is byte-deterministic: `json.dumps(sort_keys=True, indent=1)`, floats rounded to 6 decimals, newline-terminated.
- The shipped load refuses an uncited template (no `computed` or `lit`), a `synthetic` record, and a gap id equal to a template id.

**The shipped set** (TJ's Q2-A):
- `diels_alder_c6_4plus2_v1`:
  - SMARTS `[#6:1]~[#6:2]~[#6:3]~[#6:4].[#6:5]~[#6:6]`;
  - actives `bond (0,5)`, `bond (3,4)`;
  - parent `tests/data/diels_alder/reactant.xyz` + `product_nearest.xyz`, atom map `[0,1,2,3,4,5]`.
- `pd0_pph3x2_arcl_oa_v1`:
  - SMARTS `[Pd:1](~[P:2])~[P:3].[Cl:5]~[#6:4](~[#6:6])~[#6:7]`;
  - actives `bond (0,3)` Pd–C, `bond (0,4)` Pd–Cl, `bond (3,4)` C–Cl;
  - parent `tests/data/pd_phcl/reactant.xyz` + `product.xyz`, atom map `[12,13,17,1,0,2,6]`.

Both maps are P1's intended matches. A core whose run does not verify, does not match its
reaction, or fails `check_cores` ships as a gap, never a value.

**The run** (slice 05; a host job; from the repo root; relative paths):
`env OMP_NUM_THREADS=1 python -m eta_tsopt route --guess <R> --reactant <R> --product <P> --calc xtb --charge 0 --mult 1 --no-cores --no-stage --out research/cores/v0.6.0/<template_id>`.
`--no-cores` keeps the router from projecting a core onto its own parent. The record is written
by `check_cores derive` from `template.json` and the run directory; nothing is typed by hand.

### 5.4 `project_conserved_core` (F2, F13, F14)

```python
def project_conserved_core(objective: Objective, x: ArrayLike, template: CoreTemplate3D, *,
                           fmax: float = FMAX_PHYSICAL, max_steps: int = 200,
                           tier1_gate: float = TIER1_GATE_EH_PER_ANG) -> CoreProjection
def match_core(symbols: Sequence[str], x: ArrayLike, template: CoreTemplate3D) -> CoreMatch
```

1. **Match** (`match_core`, no calculator call). An RDKit `RWMol` gets one atom per symbol (`SetNoImplicit(True)`) and one `UNSPECIFIED` bond per edge of `matcher.covalent_graph(symbols, x)`, then `UpdatePropertyCache(strict=False)`. Then `GetSubstructMatches(patt, uniquify=False, useChirality=False, maxMatches=CORE_MAX_MATCHES)`. Each match is put in map order. No match gives `no_match`; reaching the cap sets `truncated=True`.
2. **Fit per fragment** (F2). For each match, the fragments are the connected components of the same graph that hold matched atoms. Each fragment moves rigidly by the proper-rotation Kabsch fit of its matched atoms onto their `core_coords` rows (det +1, `opt.neb_idpp.kabsch_align`'s convention). With fewer than 3 matched atoms, or a second singular value of their centred coordinates ≤ 1e-3 Å, the fragment is translated by the centroid difference. `fit_rmsd` is the RMSD over all matched atoms after the fits. The pick is the lowest `fit_rmsd`; ties go to the lexicographically smallest map-ordered atom tuple. With `required_bonds` (R7, ADR-0052), the pick is made among the matches whose mapped actives equal that set, falling back to all matches if none does. `CoreMatch` holds `n_matches`, `truncated`, `atom_map`, `fit_rmsd` and the fitted geometry.
3. **Snap.** The matched atoms are set to `core_coords`. Every other atom is translated by its anchor's displacement. The anchor is found by a BFS over the graph seeded with the matched atoms in ascending index; an atom unreachable from any matched atom keeps its fitted position. A non-bonded pair under `CLASH_MIN_ANG` gives `coordinate_error`.
4. **Relax.** `frozen` = every intra-core pair as a `bond` primitive (weight 1.0, pairs in ascending core-index order, mapped to target indices). Then `GeodesicInternals(symbols, active_primitives=frozen)` and `GeodesicMinimizer(coords, fmax=fmax, max_steps=max_steps, frozen_primitive_indices=range(len(frozen)))` on `objective`. A `CoordinateError` gives `coordinate_error`, and a non-converged relaxation gives `relax_failed`.
5. **Gate** (§5.5), with one gradient call.

`CoreProjection` (frozen dataclass, arrays read-only):
- `matched`;
- `stop_reason` ∈ {`projected`, `no_match`, `coordinate_error`, `relax_failed`};
- `x`; `atom_map`; `n_matches`; `truncated`;
- `fit_rmsd`; `core_rmsd` (Kabsch, F13); `relax_converged`;
- `active` (template actives in target indices);
- `gate_norm`, `gate_passed`, `core_cart_grad_norm`;
- `n_grad_calls`, `n_hess_calls`, `diagnostics`.

It never raises on chemistry. It raises `ValueError` only on bad arguments (shapes, `tier1_gate ≤ 0`).

### 5.5 The Tier 1 gate (F7)
At the relaxed x: `g_x = objective.at(x).gradient_eh_per_ang` (one gradient call), and
`B_F = coords.b_matrix(x)[:k]` for the minimiser's coordinate system rebuilt at x
(`coords.build(x)`). λ = `scipy.linalg.lstsq(B_F.T, g_x)[0]` is the minimum-norm solution.
`gate_norm = ‖λ[rows of the active pairs]‖₂`, in Eh/Å. `gate_passed = gate_norm < tier1_gate`.
`core_cart_grad_norm` is the 2-norm of `g_x` on the core atoms, a diagnostic only.

### 5.6 `UniversalTSRouter` (A5; F1, F3, F5, F15, F16)

```python
class UniversalTSRouter:
    def __init__(self, *, cores: CoreTable | None = None, priors: MotifTable | None = None,
                 learned_staging_path: str | os.PathLike[str] | None = None,  # Q3-D: None = off
                 theory: str | None = None,
                 tier1_gate: float = TIER1_GATE_EH_PER_ANG,
                 irc: bool = True, irc_mode: str = "frequencies",
                 max_grad_calls: int | None = None,
                 prober_kwargs: Mapping[str, Any] | None = None,
                 prfo_kwargs: Mapping[str, Any] | None = None,
                 lanczos_kwargs: Mapping[str, Any] | None = None) -> None
    def route(self, molecule: Molecule, calculator: Any, *,
              reactant: ArrayLike | None = None, product: ArrayLike | None = None,
              active_primitives: Sequence[InternalPrimitive] | None = None,
              delta_e_rxn_eh: float | None = None) -> TSResult
```

- `cores=None` means `CoreTable.load_shipped()`, and `CoreTable.empty()` disables Tier 1.
- `priors=None` means the shipped `MotifTable`.
- `learned_staging_path` and `theory` are slice 03's. There is no `use_learned` and no `learned_priors_path` (F4).

**Stages**, in this order; each runs at most once, and a stage whose inputs are missing is skipped:

| Stage | Runs when | What | Success → | Failure → |
|---|---|---|---|---|
| `1` | an eligible template (F1) | `project_conserved_core` on `reactant` (else `molecule`). Gate pass → `GeodesicPRFOOptimizer(GeodesicInternals(symbols, active))` from `projection.x`. | return | next stage. If the projection reached `projected`, that is `2:projected`. |
| `2:projected` | stage 1 projected but did not succeed | `Subspace2NProber(mode="relaxed", **prober_kwargs).run(objective, projection.x, projection.active, product_active_values=<on P if given>)` | return | next |
| `1.5` | R+P given | `seed_tier15(objective, R, P, priors, hammond_shift=delta_e_rxn_eh is not None, delta_e_rxn_eh=...)`. If `seeded` and `ready_for_probe`: `run(objective, seed.x, seed.active, product_active_values=<seed.active on P>)`. | return | next |
| `2:direct` | `2:projected` did not run, and either `active_primitives` were given, or R+P were given and stage 1.5 stopped before its probe | `run(objective, molecule x, actives)`. The actives are the caller's, or the diff's bonds with `product_active_values` on P. | return | next |
| `3` | always, unless the budget stopped the cascade | `GeodesicLanczosRFO(GeodesicInternals(symbols), **lanczos_kwargs).optimize(objective, molecule x)` | return | return as failed |

- **Success** (F5): the stage's `TSResult` converged; and with `irc=True`, `IRCVerifier(minimizer_factory=lambda: GeodesicMinimizer(GeodesicInternals(symbols), fmax=FMAX_PHYSICAL), mode=irc_mode).verify(objective, ts.x)` gives `irc_verified`; and with R+P, `irc_reaction_match is True`. A prober outcome without a `ts`, or a non-converged `ts`, fails with `probe:<outcome>` or `not_converged`.
- **Escalation records:** `{"from": stage, "to": next stage or None, "reason": one of tier1_gate | not_converged | irc_not_verified | irc_reaction_mismatch | probe:<outcome> | projection:<stop> | seed:<stop> | exception:<Class>: <msg> | budget, "detail": {...}}`. For `tier1_gate`, `detail` holds `gate_norm` and `tier1_gate`.
- **Eligibility** (F1, F14): all templates are matched against the matched geometry (`match_core`, no calls). Each template's match is taken with the F1 required set as `required_bonds` (R7), and `_tier1` projects with the same set. Candidates are sorted by `(fit_rmsd, template_id)`. The first passes if: not truncated; `fit_rmsd ≤ CORE_FIT_RMSD_MAX_ANG`; and its active pairs in target indices equal, as a set of sorted pairs, the diff's forming ∪ breaking (R+P) or the caller's bond actives (`active_primitives`). `diagnostics["tier1"]` records each candidate's `(template_id, n_matches, fit_rmsd, eligible, reason)`, with reasons `no_match`, `truncated`, `fit_rmsd`, `active_mismatch`. Only the first eligible candidate runs.
- **Counting** (F15): the router wraps `calculator` in a proxy that counts `evaluate` calls: `hessian=True` is a Hessian call, else a gradient call. All objectives are built on the proxy. Per-stage counts are proxy deltas (IRC included), and the result's `n_grad_calls`/`n_hess_calls` are the proxy totals.
- **Budget:** before each stage, if `max_grad_calls` is set and the proxy's gradient count ≥ it, the cascade stops with `budget`.
- **Result:**
  - The `TSResult` is the succeeding stage's, else the last stage's that returned one, else (every stage raised) `molecule` with `converged=False` and `energy_ha=NaN`.
  - `tier_used` ∈ {`"1"`, `"1.5"`, `"2"`, `"3"`}, with both `2:*` stages giving `"2"`.
  - `method_used` ∈ {`core_projection_prfo`, `tier15_subspace_2n`, `subspace_2n`, `lanczos_rfo`}.
  - `irc_verified` comes from the check, and `imaginary_freq_cm1` from the IRC report when it ran, else the inner result's.
  - `wall_time_sec` is the router's.
  - `diagnostics` holds: `stages` (in order); `escalations`; `per_stage` (`{stage: {n_grad_calls, n_hess_calls}}`); `tier1`; `projection` (`template_id`, `fit_rmsd`, `core_rmsd`, `relax_converged`, `gate_norm`, `core_cart_grad_norm`, `core_rmsd_after_prfo`) when stage 1 ran; `seed` (stop, keys) when 1.5 ran; `probe` (outcome) when a `2` ran; `irc` (verdict, `n_below_cutoff`, `imaginary_freq_cm1`, `irc_reaction_match` ∈ {true, false, "unchecked"}); `learned` (`off` until slice 03; then `off`, `staged:<n>` or `skipped:<reason>`); `energy_finite`; `budget`.
  - Every value is JSON-plain.
- **Inputs untouched:** `molecule` and every array are left unchanged (a test compares before and after).
- **Docstring (F16):** through eta's sketched scalar `options` mapping, only Tier 1 and Tier 3 are reachable; the field mapping is eta's adapter.

### 5.7 The learned loop: stage, review, merge (TJ's Q3-D; F4, F8, F9, F11, F12)
TJ: "D: saved to a temporary file that gets approved by the user to be emerged into the learned
prayers JSON" (answer `qitem-20261207115502-9ea660d9`). This is the architect's revised §5.7, minus
the read path (F4) and with `k_eff` null (F9).

**Staging (the router).**
- **On** only when `learned_staging_path` is set (Python API, default `None`: nothing is written
  and `learned` is `off`). The CLI stages into `DIR/learned_candidates.json` inside its `--out`
  (§5.9). No code path has a default location in `$HOME`.
- **When:** R+P were given (F8), and the returned stage succeeded with `irc_reaction_match is True`
  (F5). Otherwise `learned` is `skipped:<reason>`, with reasons `no_reactant_product`,
  `not_verified`, `reaction_mismatch`, `coordinates`, `locked`, `lock_unavailable`, `unreadable`
  or `io_error:<Class>`; the router adds the `skipped:` prefix to `stage_candidates`' bare
  status. On success it is `staged:<n>`. A `CoordinateError` or non-finite value at x_ts skips
  the whole run (`skipped:coordinates`, nothing written; replan R3).
- **Errata (R4, binding reading of slice 03 item 6):** an IRC reaction mismatch
  (`irc_reaction_mismatch`) gives `skipped:reaction_mismatch`; any other failure of the returned
  stage gives `skipped:not_verified`. Either way nothing is staged unless the match is `True`.
- **No path in the loop (R4, slice 04 items 7–8):** with staging on, a `theory` that is a path
  (R5-P) is a `ValueError` at construction; `stage_candidates` refuses any path-bearing candidate
  as `refused_path` (`skipped:refused_path`); a learned file with a duplicate `key` is
  `unreadable`. The `.lock` sidecar beside each locked file is left on disk by design.
- **What:** one candidate per primitive of `diff_reactant_product(symbols, R, P)` (bonds, angles,
  dihedrals):
  - `candidate_id` (`<run_id>:<n>:<key>`, n = the primitive's index in the diff, so two
    primitives sharing a key stay distinct; replan R3), `motif_key`, `primitive_kind`;
  - `value`: its value at the TS, `GeodesicInternals(symbols, prims).values(x_ts)[:k]`, Å or rad;
  - `k_eff: null` (F9) and `imag_freq_cm1`;
  - `provenance`: `{"scheme": "learned", "tier", "calculator": type name, "theory",
    "eta_tsopt": __version__, "date", "run_id": uuid4 hex, "irc_verified": true,
    "irc_reaction_match": true}`.
  - No path, no coordinates.
- **File** `eta_tsopt.learned_candidates/1`: `{"schema", "candidates": [...]}` in append order,
  written through the F11 helper (lock, atomic replace, cap `MAX_CANDIDATES`).

**Review and merge (a person's commands; Python `review`, `merge_candidates`).**
- **`review(candidates_path, learned_path=None) -> list[str]`** gives one line per candidate,
  `id key value imag_freq tier calculator theory`. With `learned_path`, it adds the entry's
  median and IQR before and after. It writes nothing.
- **`merge_candidates(candidates_path, into, accept) -> MergeOutcome`** (`accept` is a set of ids
  or `"all"`):
  - **Refusals:** a candidate whose key does not `parse_key` or whose kind does not match it; a
    non-finite value; a record without `irc_verified: true` and `irc_reaction_match: true`; a path
    in any string (R5-P); an unknown id; a key whose learned entry has `approved: true` (F12). A
    refusal of any accepted candidate writes **nothing** (all or none) and names each refused id
    with its reason.
  - **Otherwise,** under both files' locks (candidates first, then `into`), it appends the
    accepted candidates as observations (each keeps its `candidate_id` and gains `merged: <date>`),
    removes them from the candidates file, and writes both atomically, `into` first.
  - **Idempotent** (replan R3): a candidate whose id is already among its key's observations is
    not appended again, so a rerun after a failed candidates write counts nothing twice.
  - **`into` is required.** A missing file is created, and a path inside the installed package
    is a `ValueError`.
- **`learned_priors.json`** (`eta_tsopt.learned_priors/1`):
  ```json
  {"schema": "eta_tsopt.learned_priors/1",
   "entries": [{"key", "kind", "approved": false, "sample_count", "median_val", "iqr_val",
                "empirical_k_eff": null, "observations": [...]}]}
  ```
  - Entries are sorted by key, and observations kept in merge order (cap
    `MAX_OBSERVATIONS_PER_KEY`).
  - Values are rounded to 6 decimals and dumped with `sort_keys=True, indent=1`.
  - `median_val` and `iqr_val` are recomputed from every observation with
    `miner._statistics(kind, values, [None]*n)` (its median and IQR; dihedrals in the
    largest-gap frame).
- **A guard test** fails if any file of the loop holds a key named `positions`, `coordinates`,
  `coords`, `xyz` or `geometry`, a list of coordinate rows, or a string matching the home-path
  regex.
- **Never:** the router never writes or reads `learned_priors.json`. No code writes a package
  file or sets `approved`. No seat runs `merge` on TJ's behalf.
- **A staging path inside the installed package** (`Path(eta_tsopt.__file__).parent`) is a
  `ValueError` at construction.
- **AC3, "writes verified geometric statistics to the overlay table without mutating
  human-approved entries improperly."** Read, after Q3-D, as follows:
  - verified statistics reach `learned_priors.json` only through the person's merge;
  - the router writes only the candidates file;
  - the shipped tables' bytes never change;
  - an `approved: true` entry is never altered.
  - **Tested on `tmp_path`.**

### 5.8 Evidence: surrogate units plus the GFN2 hard gate
- **`core_surrogate.py`** (slice 01; F19):
  - **The core:** a symmetric 4-atom "exchange" core (A–B + C–D → A–C + B–D style) built from Morse pair terms plus a coupling term with an analytic gradient, giving one first-order saddle on the core alone.
  - **The spectators:** atoms on **each** core fragment, held by harmonic bonds to their anchor, with a pairwise repulsion `A·exp(−r/ρ)` between spectators and core atoms of the other fragment. The repulsion is what the hindered variant raises.
  - **The Hessian:** central differences of the analytic gradient.
  - **What the builder fixes and records:** the saddle (found once by P-RFO at `fmax=1e-6`, then written into the test as the synthetic template's `core_coords`, with a `synthetic` record); `IRCVerifier(mode="eigenvalues")` verifying it; and the R/P minima that its IRC reaches, as the reaction's R and P.
  - Surface parameters are test constants, not chemistry.
- **AC1 unit** (slices 01, 02): the decorated surrogate (spectators on both fragments, R in the reactant basin) projects with Kabsch `core_rmsd < 0.01`, a converged relaxation and every spectator bond kept. The router then returns `tier_used == "1"`, no escalation, converged, IRC-verified, reaction-matched.
- **AC2 unit** (slice 02): the hindered variant asserts the measured `gate_norm > 0.08` as a precondition, then that the router escalates `tier1_gate` → `2:projected` and returns a verified, matched TS with `tier_used == "2"`.
- **AC3 unit** (slice 03), on `tmp_path`: stage after a verified route, then merge, review, the approved entry, and the shipped bytes.
- **AC1 on GFN2** (slice 05; **hard gate**, F10-A):
  - **The test** is `tests/acceptance/test_ac1_core_xtb.py::test_ac1_core_gfn2`, marker `acceptance_xtb`, with `ETA_TSOPT_REQUIRE_XTB=1`: the shipped table; isoprene + ethylene, R and P from `tests/data/isoprene_ethylene/`; `UniversalTSRouter().route(R molecule, XTBCliCalculator(), reactant=R, product=P)`.
  - **It asserts:**
    - `tier_used == "1"`;
    - `diagnostics["escalations"] == []`;
    - converged, `irc_verified`, and `irc_reaction_match is True`;
    - the projection's `relax_converged` and `core_rmsd < 0.01`.
  - **It prints** `AC1gfn2 template=<id> fit_rmsd=<f> core_rmsd=<c> relax=<b> gate_norm=<g> prfo_grad=<n> core_rmsd_after_prfo=<r> irc=<b> match=<b> grad=<n> hess=<n> xtb=<version>`.
  - **A miss is not tuned.** The lead reports it to `advisor-lead@kernel` with that line, and the release waits (TJ's answer).
- **Observed, not asserted:**
  - `test_shipped_cores_match_own_reactant` prints `CORE <id> n_matches=<m> fit_rmsd=<f> eligible=<b> reason=<r>` per shipped core (no calculator).
  - The AC1 line's `gate_norm` is AC2's GFN2 observation.

### 5.9 The CLI (F17; Q3-D)
`python -m eta_tsopt route --guess G.xyz [--reactant R.xyz --product P.xyz] [--active SPEC ...] --calc {xtb,leps} --charge Q --mult M [--irc-mode {frequencies,eigenvalues}] [--no-irc] [--no-cores] [--no-stage] [--max-grad-calls N] --out DIR`
- **Arguments:**
  - `--active` takes `bond:0-1`, `angle:0-1-2` or `dihedral:0-1-2-3`, comma-separated, and may repeat.
  - `xtb` is `XTBCliCalculator()`, with `theory="GFN2-xTB"`; `leps` is `LEPSCalculator()`, 3 atoms only.
  - `--no-cores` runs with `CoreTable.empty()`.
- **Staging:** on by default, into `DIR/learned_candidates.json` (TJ's Q3-D as the draft designs
  it); `--no-stage` turns it off. The CLI writes nothing outside `DIR`.
- **Output:**
  - `DIR/ts.xyz`, with the comment line `tier=<t> converged=<b> irc=<b> energy_ha=<e|nan>`;
  - `DIR/result.json`, `TSResult.model_dump(mode="python")` through a plain-type converter (NaN/inf → `null`), `json.dumps(sort_keys=True, indent=1, allow_nan=False)`;
  - one stdout line, `ROUTE tier=<t> converged=<b> irc=<b> grad=<n> hess=<n> learned=<off|staged:n|skipped:reason>[ match=<True|False>]`.
    The `match=` field (R5) is present when `irc_reaction_match` was checked, and absent when it is `"unchecked"`.
- **Exit codes:** 0, 1 and 2 as F17. Argument and file errors go to stderr with exit 2, before any calculator call.
  - **R5:** a converged, verified route whose `irc_reaction_match` is False exits 1 (ADR-0051; reverting
    it is one clause on one line). A missing xtb binary (`CalculatorUnavailableError` from the
    calculator's constructor) is one stderr line and exit 2, with no `--out`.
- **`python -m eta_tsopt learned review CANDIDATES [--learned LEARNED.json]`** prints the review lines. It writes nothing; exit 0, or 2 on a missing or unreadable file, with one
  stderr line and no traceback. The first review, before any merge, omits `--learned` (R4).
- **`python -m eta_tsopt learned merge CANDIDATES --into LEARNED.json --accept ID[,ID...]|all`**:
  - prints `MERGED n=<a> keys=<k> remaining=<r>`, or `REFUSED <id> <reason>` lines;
  - a CANDIDATES path that is not an existing file is one stderr line and exit 2, with nothing
    written and no `.lock` (R5), as `review` does;
  - exits 0 on a merge, 1 on a refusal (nothing written) or a lock or IO outcome (`SKIPPED
    <status>`; `into` may already be written if only the candidates write failed, and a rerun
    is safe because merge is idempotent; replan R3), 2 on bad arguments.
- **Wiring:** `main(argv) -> int` in `cli.py`; `__main__.py` dispatches `route` and `learned`.
  The CLI never runs a GFN2 job itself; the host-queue rule is the rig's (F20).

### 5.10 Known limits (settled)
| # | Limit | Settled |
|---|---|---|
| L1 | P-RFO weak from far collinear starts (ADR-0033) | Contained. The integration test routes collinear H₃ on LEPS with `active_primitives` (Tier 2 → Tier 3) to a converged Tier 3 result. P-RFO is not edited. |
| L2 | `CoordinateError` uncaught in `Subspace2NProber.run()` | Contained (F3): caught as `TSOptError`, recorded, escalated. Patched-`run()` test. The prober is not edited. |
| L3 | A non-converged B1 can carry NaN energy | Not reachable (A5 has no B1). The router's NaN case is the every-stage-raised result, flagged `energy_finite: false`; the CLI writes `null`. |
| L4 | GFN2 single-point ΔE needs relaxed end points | Avoided: A6a by default. A6b only with the caller's ΔE. |
| L5, L6 | v0.5.0 `--mined` semantics; home-path scan | Closed by slice 06's audit rulings. The whole-tree scan is in §5.12. |

### 5.11 What each AC proves
- **AC1 unit:** the mechanics: per-fragment fit, anchor carry, frozen relax, gate pass, direct P-RFO. **AC1 GFN2** proves them on chemistry, on the shipped DA core and a substituted substrate (hard gate).
- **AC2:** the gate trips by construction (asserted norm) and the cascade continues to a verified TS. On GFN2 the norm is observed.
- **AC3:** the write path, its guards and its no-touch rules. It proves no learned value.

### 5.12 The release gate, verbatim
**Run by:**
- each slice's builder and auditor, for their slice's tests;
- slice 05's builder and auditor, once each, for steps 3 and 4;
- **the lead at release**, from the project root at the release commit, before the release-verdict page.

**1. The light gate:**
```sh
cd $HOME/PROJECTS/eta-tsopt
LOG="$HOME/.hacf/ts-hacf/release/v0.6.0/gate-$(date -u +%Y%m%dT%H%M%SZ).log"; mkdir -p "$(dirname "$LOG")"
{ uv run --frozen pytest tests/unit tests/integration/test_universal_router.py -v -rA -p no:cacheprovider; echo "pytest exit: $?"; uv run --frozen mypy; echo "mypy exit: $?"; uv run --frozen ruff check .; echo "ruff exit: $?"; uv run --frozen ruff format --check .; echo "format exit: $?"; uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources "$HOME/.hacf/ts-hacf/sources/v0.5.0" --mined "$HOME/.hacf/ts-hacf/mined/v0.5.0"; echo "priors exit: $?"; uv run --frozen python -I tools/check_cores.py check --table src/eta_tsopt/library/data/conserved_cores.json; echo "cores exit: $?"; git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- .; echo "homescan exit: $?"; } > "$LOG" 2>&1
grep -E "::test_ac[123]_|::test_route_tier|::test_shipped_cores_|^AC[123] |^CORE|^PRIOR|passed|failed|skipped|exit:" "$LOG"
```
**2. The licence gate,** as at v0.5.0 (no new dependency):
```sh
B="$(mktemp -d)"; UV_PROJECT_ENVIRONMENT="$B/basevenv" uv sync --frozen --offline --no-dev && "$B/basevenv/bin/python" -I tools/licence_gate.py --profile base; echo "licence base exit: $?"
.venv/bin/python -I tools/licence_gate.py --profile dev; echo "licence dev exit: $?"
```
**3. AC1 on GFN2 (TJ's F10: hard gate), a host job:**
```sh
LOG3="$HOME/.hacf/ts-hacf/release/v0.6.0/ac1-gfn2-$(date -u +%Y%m%dT%H%M%SZ).log"
python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v060-ac1-gfn2 --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_REQUIRE_XTB=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen pytest -m acceptance_xtb tests/acceptance/test_ac1_core_xtb.py -v -rA -p no:cacheprovider > "$LOG3" 2>&1; echo "exit: $?" | tee -a "$LOG3"
grep -E "test_ac1_core_gfn2|^AC1gfn2 |passed|skipped|failed|exit:" "$LOG3"
```
**4. The cores re-run (F6), a host job:**
```sh
LOG4="$HOME/.hacf/ts-hacf/release/v0.6.0/cores-rerun-$(date -u +%Y%m%dT%H%M%SZ).log"; R4="$(mktemp -d)"
python3 $HOME/.openrig/specs/ts-hacf/bin/hacf-host.py job run --job ts-v060-cores-rerun --ram-mb 2048 --wait-s 21600 -- env OMP_NUM_THREADS=1 ETA_TSOPT_XTB=$HOME/.local/share/eta-rxncat/xtb/6.8.0/stage/bin/xtb uv run --frozen python -I tools/check_cores.py rerun --table src/eta_tsopt/library/data/conserved_cores.json --work "$R4" > "$LOG4" 2>&1; echo "exit: $?" | tee -a "$LOG4"
grep -E "^RERUN|^CORES|exit:" "$LOG4"
```

**The AC evidence: these test ids, each `PASSED`:**
- **AC1:**
  - `tests/unit/test_core_projection.py::test_ac1_projection_surrogate`;
  - `tests/unit/test_core_projection.py::test_ac1_two_fragment_spectators_kept`;
  - `tests/unit/test_router.py::test_ac1_router_tier1_direct_prfo`;
  - `tests/acceptance/test_ac1_core_xtb.py::test_ac1_core_gfn2`.
- **AC2:**
  - `tests/unit/test_router.py::test_ac2_gate_escalates_to_tier2`;
  - `tests/integration/test_universal_router.py::test_ac2_hindered_escalates`.
- **AC3:**
  - `tests/unit/test_overlay.py::test_ac3_candidates_staged_after_verified_route`;
  - `tests/unit/test_overlay.py::test_ac3_merge_updates_learned_table`;
  - `tests/unit/test_overlay.py::test_ac3_approved_entry_untouched`;
  - `tests/unit/test_overlay.py::test_ac3_shipped_tables_unchanged`.
- **Input shapes:** `tests/integration/test_universal_router.py::` `test_route_tier1_template`, `test_route_tier15_reactant_product`, `test_route_tier2_active_primitives`, `test_route_tier3_guess_only`.
- **The shipped cores:**
  - `tests/unit/test_shipped_cores.py::test_shipped_cores_table`;
  - `tests/unit/test_shipped_cores.py::test_shipped_cores_match_own_reactant`.

**The evidence lines, printed and shown by `-rA`:**
- `AC1 surrogate core_rmsd=<c> relax=True spectator_bonds_kept=True gate_norm=<g> tier=1 escalations=0`;
- `AC2 surrogate gate_norm=<g> escalated=tier1_gate->2:projected tier=2 irc=True match=True`;
- `AC3 staged=<n> merged=<m> keys=<k> approved_untouched=True shipped_unchanged=True router_wrote_learned=False`;
- `AC1gfn2 …` (step 3);
- `CORE <id> n_matches=… fit_rmsd=… eligible=…` (unit) and `CORE <id> ok` (check);
- `CORES entries=<n> computed=<c> lit=<l> gaps=<g> failures=0`;
- `RERUN <id> priors=same verified=True match=True core_rmsd=<r> ok`;
- `PRIORS … failures=0` (unchanged from v0.5.0).

**A pass needs all of these:**
- the 18 ids above `PASSED`;
- `failed` absent from every pytest summary, and no `skipped` in step 3's;
- exits `pytest 0`, `mypy 0`, `ruff 0`, `format 0`, `priors 0`, `cores 0`, `licence base 0`, `licence dev 0`, step 3 `exit: 0` and step 4 `exit: 0`;
- `homescan exit: 1` with **no** matching line before it (git grep exits 1 when nothing matches);
- `CORES … computed=<c>` with c ≥ 1, the DA core among them (Goal 6, F10-A).

**Not a pass:**
- any listed id `SKIPPED`, `FAILED` or missing;
- a `FAIL` on any `CORE`, `RERUN` or `PRIOR` line;
- a homescan match;
- `exit: 75` (the host was busy): wait, then re-run.

A failed step 3 is reported to `advisor-lead@kernel` with the `AC1gfn2` line and the log path. The release waits (TJ, F10-A), and nothing is tuned.

**Where it is recorded:**
- The lead quotes the `PASSED` lines, the `AC…`, `CORE…`, `RERUN…` and exit lines, and the four log paths, in the run record and on the review page. Those figures are labelled **audited**, and `EVIDENCE.md`'s **prototype**.
- Slices record their lines as qa proof (`hyper_spec.py proof --artifact-type qa --verdict PASS --money-evidence "<PASSED line>; <evidence line>"`).
- The page lists, per shipped core, its fit RMSD on its own reactant, its gate norm (where measured) and its IRC verdict, and lists every gap.

### 5.13 Prototype evidence (throwaway, not shipped)
`$HOME/.hacf/ts-hacf/drafts/release-0.6.0/proto/EVIDENCE.md`. Every figure is a **prototype** figure.
- **P1, match and snap** (`p1_snap.py`, `.out`), with stand-in cores (R/P midpoints, not TSs):
  - **DA:** 4 matches, the intended map present; fragment fits 0.081 / 0.153 Å; spectator bonds 0 lost, 0 new; build OK with 15 frozen pairs, min singular value 0.176. The draft's whole snap lost C3–H11.
  - **Pd:** 4 matches, the intended map present; fragment fits 0.37 / 1.54 Å (the stand-in's PhCl part is distorted); the build failed with "two atoms coincide".
- **P2, local-rotation carry** (`p2_local_carry.py`, `.out`): no better on DA with a product-geometry stand-in (min distance 0.55 Å), and it broke on the Pd midpoint. It is not adopted; the translation carry plus the clash stop is.

### 5.14 Trade-off log
| R | Trade-off | Chosen | Lore |
|---|---|---|---|
| T1 | Router cascade and eligibility | Stage table, the F1 eligibility rule, Tier 3 from the caller's geometry, F3 containment, counting proxy, budget, CLI conventions | **ADR-0045** (F1, F3, F15, F16, F17; L1–L4) |
| T2 | Projection | Reactant-graph `~` SMARTS, per-fragment Kabsch, translation anchor-carry, clash stop, all-pairs frozen relax, Kabsch core RMSD, the min-norm λ gate over the full frozen set, bond-only actives | **ADR-0046** (F2, F7, F13, F14) |
| T3 | What "success" means | Converged ∧ IRC-verified ∧ R/P reaction match (stated end-state rule) | **ADR-0047** (F5) |
| T4a | Core provenance (TJ's Q1-A) | **ADR-A, amends ADR-0039:** a shipped value carries a `lit`, `mined` or `computed` record. `computed` is our own IRC-verified TS, with committed artifacts, a gate re-check and a re-run tolerance (F6). An open-SI geometry is `lit`. The motif table's rule is unchanged | **ADR-0043**, relates to ADR-0039 (F6, F18, Q1) |
| T4b | Shipped geometry (TJ's Q1-A) | **ADR-B, amends ADR-0040:** core templates ship geometry; mined data and the learned loop still do not | **ADR-0044**, relates to ADR-0040 (Q1, Q2) |
| T5 | Learned loop (TJ's Q3-D) | Stage, then the person reviews and merges; API off by default, CLI into `--out`; no read path; R+P-verified only; flock + atomic replace; capped; `approved` untouched; `k_eff` null | **ADR-0048** (F4, F8, F9, F11, F12, Q3) |
| T6 | Evidence and the release gate | Surrogate units; AC1 GFN2 hard gate (TJ F10-A); `check_cores` check and re-run; home scan | **ADR-0049** (F10, F6) |
| R1 | Close slice 01 audit dev 5 and dev 4 (replan) | A new slice 06, before 05, edits the audited `cores.py` parser (the one choke point every load goes through) and one branch of `projection.py`; slices 02–04 are unchanged | None: no new rule; it enforces §5.3 and §6 as written |
| R2 | Fix the F5 match rule (replan of slice 02) | The R-end holds none of F; the bonds outside F ∪ B are equal between the two IRC ends (not against the caller's R, so a pre-complex still matches); a partial-F end is a mismatch | **ADR-0050**, relates to ADR-0047 (it replaces ADR-0047's rule paragraph) |
| R3 | Slice 03 mechanics (replan) | Unique `<run_id>:<n>:<key>` ids, one observation per primitive; `skipped:<status>`; `skipped:coordinates` skips the whole run; merge idempotent on `candidate_id` | None: ADR-0048 stands |
| R4 | Slice 03 audit gaps (replan, landed in slice 04) | `theory` path refused at construction (A) plus `refused_path` in `stage_candidates`; duplicate learned keys `unreadable`; status-order errata; CLI review without traceback; `.lock` documented | None: enforces §6 and F12 as written |
| R5 | Slice 04 audit silences (replan, landed in slice 06) | `route` exits 1 on a False reaction match, with `match=` on the ROUTE line when checked; a missing xtb binary and `merge` on a missing CANDIDATES file exit 2 | **ADR-0051**, amends ADR-0045's F17 bullet, relates to ADR-0047 and ADR-0050 |
| R6 | Slice 06 vs two audited tests (replan) | The rules stand; three named audited-test lines change: the `COMPUTED` fixture's `inputs` in `test_core_schema.py`, and ` match=True` in `test_cli.py` test (d) | None: R1 and R5 as written |
| R7 | Slice 05 halt (replan) | Tier 1 picks each match by the active rule first, then by fit (twin ties no longer decided by float noise); the shipped-table test rewritten; builder decisions written into slice 05 | **ADR-0052**, amends ADR-0045's F1 bullet, relates to ADR-0046 |
| R8 | The 0.6.0 bump vs the audited v0.5.0 hygiene test (replan) | A new slice 07 pins the shipped table's mined records to the release that mined it (`MINED_BY = "eta_tsopt 0.5.0"`), not the current `__version__`; no re-mine, no data or code change | None: TJ's v0.5.0 mining-version rule as written |

All seven are PROPOSED by resolve (source: this mission). ADR-0043 and ADR-0044 are the two amending ADRs TJ's Q1 answer requires (the draft's ADR-A and ADR-B). They go to TJ for approval on a page before the release (the lead builds it). ADR-0039 and ADR-0040 are not edited: the new nodes relate to them and say what they amend.

### 5.15 Execution order (the slices)
1. **01-core-projection** (OPR.0.6.0.1). `cores.py`, `projection.py`, the surrogate, the guards, and AC1 unit (projection).
2. **02-universal-router** (OPR.0.6.0.2, after 01). The `router` node: `UniversalTSRouter`, the cascade, error containment, the reaction match, counting and budget, AC1 router, AC2, the input-shape and limit tests.
3. **03-learned-overlay** (OPR.0.6.0.3, after 02). `overlay.py` (stage, review, merge) and the staging wiring in `route()`, AC3. TJ's Q3-D.
4. **04-cli** (OPR.0.6.0.4, after 03). `cli.py`, `__main__.py`: `route` (staging into `--out` by default) and `learned review|merge`.
5. **06-core-record-hardening** (OPR.0.6.0.6, after 01; ordered after 04, replan R1). Refuses local paths and malformed `inputs`/`env` in `computed` records, `fullmatch` on the template id, a truthful `relax_converged` (slice 01 audit dev 5, dev 4).
6. **05-shipped-cores** (OPR.0.6.0.5, after 04 and 06). The isoprene fixture, `tools/check_cores.py`, the GFN2 core runs, `conserved_cores.json`, the shipped-core tests, AC1 on GFN2 (hard gate). TJ's Q1-A, Q2-A, F10-A.
7. **07-release-version-pin** (OPR.0.6.0.7, after 05; replan R8). `test_shipped_priors_r5.py` pins the mined records to `MINED_BY = "eta_tsopt 0.5.0"` instead of the current `__version__`, so the 0.6.0 bump passes the light gate.

`library/__init__.py` exports grow in slices 01, 03 and 05, in order.

## 6. Negative Constraints
- **Clean room.**
  - **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis code, `nPersistentOTS.py` or anything in the legacy Eta scripts folder under `~/Documents/GitHub`.
  - **DO NOT** list or search `~` or `~/Documents` in any way that could reach it, or ask a seat or tool to.
  - **DO NOT** read Sella's, ASE's or the Transition1x loader's source.
- **Values.**
  - **DO NOT** ship a core geometry, frequency range or any chemical value without a `computed` (or `lit`) record that `check_cores` re-checks. An unverifiable one is a gap.
  - **DO NOT** type a core coordinate by hand; `check_cores derive` writes them.
  - **DO NOT** set `approved=True`, or alter an approved entry.
- **Files.**
  - **DO NOT** write `motif_priors.json`, `conserved_cores.json` or any package file at run time or in a test.
  - **DO NOT** write outside `tmp_path` in a test, or touch the real home (`guard_home`).
- **The learned loop.**
  - **DO NOT** store coordinates, or an absolute or home path (R5-P), in a candidate, a learned entry, a provenance record or any committed file.
  - **DO NOT** let the router write or read `learned_priors.json` (F4).
  - **DO NOT** stage without `irc_reaction_match is True`.
  - **DO NOT** create any file when `learned_staging_path is None`.
  - **DO NOT** run `learned merge` from a seat on TJ's behalf.
- **The router.**
  - **DO NOT** raise from `route()` on a chemistry failure.
  - **DO NOT** raise anything but bad-input errors, and those before the first calculator call.
  - **DO NOT** modify the caller's `Molecule` or arrays.
  - **DO NOT** discard the caller's inputs after a Tier 1 failure (F1).
- **Existing modules.** **DO NOT** edit the audited files listed in §3.2.
- **AC pins.** **DO NOT** tune 0.08, the §5.1 stated rules, `FMAX_*`, trust radii or any earlier default to make an AC pass. A measured miss goes to the lead.
- **Dependencies.** **DO NOT** add one (RDKit, numpy, scipy, pydantic are present; `fcntl` is stdlib).
- **Eta.** Eta is read-only.
- **Process rule (not product).** GFN2 jobs run through the host queue (`hacf-host.py`).

## 7. Risks & Mitigation
- **R1, the Pd snap or relaxation fails on the real core** (P1, P2), or its fit exceeds 0.5 Å on its own reactant.
  - **Mitigation:** the clash stop escalates, the Pd core's figures are reported (§5.8), and it ships only if its own run verifies. AC1 rests on DA.
- **R2, a connectivity-only match hits a wrong substrate.**
  - **Mitigation:** the F1 eligibility rule and the F5 reaction match. With `molecule` only, the fit ceiling alone guards, and the result's `irc_reaction_match` says `unchecked`.
- **R3, GFN2 AC1 does not converge directly** (hard gate).
  - **Mitigation:** none inside the release. It is reported to TJ with the gate norm and counts; nothing is tuned.
- **R4, the 0.08 gate on the min-norm λ is mis-scaled** (F7).
  - **Mitigation:** both norms are measured and reported, and a re-definition is TJ's call for a later version.
- **R5, learned statistics mix calculators.**
  - **Mitigation:** every observation records `calculator` and `theory`, and the person sees them at `review` before merging. Nothing reads the learned table in v0.6.0 (F4), and per-theory keys can wait.
- **R6, cost** (three IRCs on 21 atoms).
  - **Mitigation:** per-stage counts, and `max_grad_calls`.
- **R7, eta's adapter shape** (F16): stated, not mitigated in TS.
- **R8, a re-run drifts beyond 0.01 Å** across machines.
  - **Mitigation:** `OMP_NUM_THREADS=1` and a recorded xtb version. A drift fails step 4 and goes to TJ; the tolerance is not tuned.

## 8. Success Metrics
1. **AC1:** on the surrogate (unit, two fragments, spectators kept) and on GFN2 with the shipped DA core (hard gate).
2. **AC2:** a measured gate trip escalates to a verified, matched Tier 2 TS.
3. **AC3:** a verified R+P route stages candidates, and a person's merge writes them to `learned_priors.json`; an approved entry and the shipped tables are untouched; the router never writes the learned table; no staging path, no file.
4. Each input shape routes to its documented tier. Each escalation path (gate, P-RFO, IRC, reaction mismatch, `ValueError`, `CoordinateError`, budget) is exercised.
5. `check_cores check` and `rerun` pass, with every shipped core `computed` and the rest gaps.
6. The release gate (§5.12) passes at the release commit.

## Slices

<!-- BEGIN HACF GENERATED: slices -->
| id | slice | intent |
|---|---|---|
| OPR.0.6.0.1 | slices/01-core-projection | Add library/cores.py (CoreTemplate3D with computed/lit/synthetic/approved records, byte-deterministic CoreTable with shipped and synthetic loads) and library/projection.py (match_core on the reactant connectivity graph, per-fragment Kabsch fit, anchor-carry snap with a clash stop, all-core-pairs frozen relaxation, the min-norm lambda Tier 1 gate), with the core surrogate and guard_home, proving AC1 projection on the surrogate with spectators on both fragments. |
| OPR.0.6.0.2 | slices/02-universal-router | Add router/universal.py with UniversalTSRouter A5: up-front input validation, Tier 1 eligibility, the stage cascade 1, 2:projected, 1.5, 2:direct, 3 (Tier 3 from the caller geometry), containment of TSOptError and ValueError after the first call, success as converged plus IRC-verified plus R/P reaction match, exact counts via a counting proxy, an optional gradient budget and an eta-compatible TSResult, proven by AC1-router, AC2, the four input shapes and the known-limit tests. |
| OPR.0.6.0.3 | slices/03-learned-overlay | Add library/overlay.py for TJ's Q3-D learned loop: the router stages IRC-verified, reaction-matched R+P statistics to a caller-named candidates file under a flock with atomic replace, review shows them, and merge_candidates moves accepted ones into learned_priors.json (all or none, approved entries untouched, k_eff null, no read path), wired into UniversalTSRouter and proven by AC3. |
| OPR.0.6.0.4 | slices/04-cli | Add cli.py and __main__.py: python -m eta_tsopt route over XYZ files (xtb or leps, staging into the fresh --out directory by default, strict JSON, exit 0/1/2 with every bad argument refused before any calculator call) and learned review/merge for the person approval step. |
| OPR.0.6.0.5 | slices/05-shipped-cores | Ship the Diels-Alder and Pd(PH3)2/PhCl cores as computed records from GFN2 host runs of the router with committed artifacts, add tools/check_cores.py (derive, check, rerun) and the isoprene+ethylene fixture, and prove AC1 on GFN2 as the hard release gate. |
| OPR.0.6.0.6 | slices/06-core-record-hardening | Replan R1 of slice 01's audit: refuse a local, home or parent-relative path and a malformed shape in a computed record's inputs and env, fullmatch the template id, and report relax_converged truthfully when the gate's coordinate build fails after a converged relaxation, each proven by a new unit test; and (replan R5, slice 04's audit) three CLI exit rules: learned merge on a missing CANDIDATES file exits 2, a missing xtb binary exits 2, and route exits 1 on a False reaction match with match= on the ROUTE line. |
| OPR.0.6.0.7 | slices/07-release-version-pin | Replan R8: the 0.6.0 release bump breaks the audited v0.5.0 hygiene test, so test_shipped_priors_r5.py line 62 asserts each mined record's miner against one stated constant, the release that mined the shipped table (eta_tsopt 0.5.0), instead of the current __version__, with no code, data or other test changed. |
<!-- END HACF GENERATED: slices -->

## Status

- compiled
