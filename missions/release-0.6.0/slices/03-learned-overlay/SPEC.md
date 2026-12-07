---
id: OPR.0.6.0.3
slice: 03-learned-overlay
mission: release-0.6.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Add library/overlay.py for TJ's Q3-D learned loop: the router stages IRC-verified, reaction-matched R+P statistics to a caller-named candidates file under a flock with atomic replace, review shows them, and merge_candidates moves accepted ones into learned_priors.json (all or none, approved entries untouched, k_eff null, no read path), wired into UniversalTSRouter and proven by AC3."
depends_on: [OPR.0.6.0.2]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: compiled
node_id: library
parent: eta_tsopt
hacf_touches: [src/eta_tsopt/library/overlay.py, src/eta_tsopt/library/__init__.py, src/eta_tsopt/router/universal.py, tests/unit/test_overlay.py]
hacf_oracle: [[uv, run, pytest, tests/unit, tests/integration/test_universal_router.py], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: The learned loop: stage, review, merge (TJ's Q3-D; AC3)

## Intent

Add `src/eta_tsopt/library/overlay.py`, the learned-priors loop TJ chose (Q3 option D, "saved to
a temporary file that gets approved by the user to be merged into the learned priors JSON"):
- the router stages IRC-verified, reaction-matched statistics from R+P runs into a candidates
  file, only when the caller names one;
- `review` shows the candidates;
- `merge_candidates` moves the accepted ones into `learned_priors.json`, recomputing median and
  IQR.

There is no read path, the router never writes the learned table, and a hand-approved entry is
never altered. Wire staging into `UniversalTSRouter` and prove AC3.

## 1. The Confidence Mandate

**Score: 9/10.**
- **TJ's Q3 answer is D** (answer row `qitem-20261207115502-9ea660d9`). The architect designed it in the revised draft §5.7. Resolve keeps that design except two points the code forces:
  - **No read path (F4).** `seed_tier15` takes only a `MotifTable`, whose entries need a `lit` or `mined` record (`schema.py`), and `schema.py` is audited and not edited.
  - **`k_eff` is `null` (F9).** `IRCReport` exposes no Hessian.
- **Everything here is stdlib plus numpy:** `fcntl`, `os.replace`, `json`, `uuid`.
- **What holds it below 10:** `fcntl.flock` semantics on network filesystems are a documented limit, not tested.

## Mini-requirements

1. **Constants:** `CANDIDATES_SCHEMA = "eta_tsopt.learned_candidates/1"`, `LEARNED_SCHEMA = "eta_tsopt.learned_priors/1"`, `OVERLAY_LOCK_TIMEOUT_S = 10.0`, `MAX_CANDIDATES = 10000` and `MAX_OBSERVATIONS_PER_KEY = 1000`. Each is commented as a stated rule.
2. **The locked atomic writer** (private helper, used for both files; F11):
   - **The lock:** `fcntl.flock(fd, LOCK_EX | LOCK_NB)` on the sidecar `<path>.lock`, retried every 0.05 s until `OVERLAY_LOCK_TIMEOUT_S`, then the outcome `locked`. If `fcntl` cannot be imported, the outcome is `lock_unavailable`.
   - **Under the lock:**
     - read the file (missing → an empty document of the right schema);
     - a file that is not valid JSON, not a JSON object, or carries a different or newer `schema` gives `unreadable`, and the file is left untouched;
     - delete every `.{name}.*.tmp` in the directory;
     - write the new document to `.{name}.<uuid4 hex>.tmp`, `flush` and `os.fsync` it, then `os.replace` it onto the path, and fsync the directory (an `OSError` there is ignored).
   - **Any other `OSError`** gives `io_error:<ClassName>`.
   - **The format:** `json.dumps(doc, sort_keys=True, indent=1, allow_nan=False) + "\n"`, floats rounded to 6 decimals.
3. **`stage_candidates(path, candidates) -> StageOutcome`**. Its `status` is bare: `staged:<n>`, or one of the item-2 outcomes (`locked`, `lock_unavailable`, `unreadable`, `io_error:<ClassName>`). The `skipped:` prefix is the router's (item 6), not this function's. It appends to `{"schema": CANDIDATES_SCHEMA, "candidates": [...]}`, keeping the newest `MAX_CANDIDATES`. It never raises.
4. **The candidate** (built by the router; item 6):

   ```json
   {"candidate_id": "<run_id>:<n>:<key>", "motif_key", "primitive_kind", "value",
    "k_eff": null, "imag_freq_cm1",
    "provenance": {"scheme": "learned", "tier", "calculator", "theory", "eta_tsopt",
                   "date", "run_id", "irc_verified": true, "irc_reaction_match": true}}
   ```

   - **`candidate_id` is unique** (replan R3, the lead's option A):
     - `n` is the primitive's 0-based index in `[*diff.bonds, *diff.angles, *diff.dihedrals]`;
     - `run_id` is the route's uuid4 hex;
     - two primitives of one reaction may share a motif key, and each is its own candidate and, once merged, its own observation, as the audited miner counts them (`miner.py:427-432`: a repeated key adds one sample per primitive);
     - motif keys hold no comma and no space, so the id is safe in `--accept ID,ID` and in a review line;
   - `value` is in Å or rad;
   - `calculator` is the type name of the caller's calculator;
   - `date` is the UTC ISO date;
   - no path, no coordinates.
5. **`review(candidates_path, learned_path=None) -> list[str]`.**
   - It returns one line per candidate: `<candidate_id> <motif_key> <value> <imag_freq_cm1|null> tier=<t> <calculator> <theory|null>`.
   - With `learned_path`, each line adds `median <before>-><after> iqr <before>-><after>`, as if that one candidate were merged.
   - It writes nothing, and raises `ValueError` on a missing or unreadable file.
6. **Router wiring** (`router/universal.py`, an addition to slice 02's code):
   - **The parameter:** `learned_staging_path: str | os.PathLike[str] | None = None`. A path that resolves inside `Path(eta_tsopt.__file__).parent`, or is an existing directory, is a `ValueError` at construction.
   - **After the cascade:**
     - with no path: `diagnostics["learned"] = "off"`, and **no file is created**;
     - else, if R+P were not given: `skipped:no_reactant_product`;
     - else, if no stage succeeded: `skipped:not_verified`;
     - else, if the match is not `True` (also when `irc=False`): `skipped:reaction_mismatch`;
     - else: compute the values with `GeodesicInternals(symbols, prims)`, `build(x_ts)`, then `values(x_ts)[:k]`, over every primitive of the slice 02 diff (`diff.bonds`, `diff.angles`, `diff.dihedrals`);
     - if that raises `CoordinateError`, or any value is non-finite: `skipped:coordinates`. **The whole run is skipped** and nothing is written, the same all-or-nothing rule as merge and as the miner's per-template skip (`miner.py:416-422`);
     - else: build one candidate per primitive (item 4; `motif_key` = `ActivePrimitive.key`, `primitive_kind` = the primitive's kind), call `stage_candidates`, and record `staged:<n>` on success, or `skipped:<status>` for any other outcome (for example `skipped:locked`, `skipped:io_error:OSError`).
   - **The `learned` values** are therefore `off`, `staged:<n>`, or `skipped:<reason>` with reason ∈ `no_reactant_product`, `not_verified`, `reaction_mismatch`, `coordinates`, `locked`, `lock_unavailable`, `unreadable`, `io_error:<ClassName>`.
   - **Staging never raises,** and any exception inside it is a bug.
   - **No `learned_priors_path` and no `use_learned` exist** (F4).
7. **`merge_candidates(candidates_path, into, accept) -> MergeOutcome`** (`accept`: a set of candidate ids, or the string `"all"`).
   - **Locks:** under the candidates file's lock, then `into`'s lock (that order, always).
   - **Refusals:** each accepted candidate is checked, and refused with a reason when:
     - `unknown_id`;
     - `bad_key`: `schema.parse_key` fails, or its kind is not `primitive_kind`;
     - `not_finite`;
     - `not_verified`: the provenance lacks `irc_verified: true` or `irc_reaction_match: true`;
     - `path`: any string in the candidate matches the R5-P rule (starts with `/`, `~` or a drive letter; contains `/home/`, `/Users/`, `/root/`, `~/` or `$HOME`);
     - `approved`: the `into` entry for its key has `approved: true` (F12).
   - **All or none.** Any refusal writes **nothing** and returns `status="refused"` with `refused=[(id, reason), ...]`.
   - **Otherwise** it appends each candidate as an observation `{"candidate_id", "value", "imag_freq_cm1", "provenance", "merged": <UTC ISO date>}` to its key's entry, creating `{"key", "kind", "approved": false, "sample_count", "median_val", "iqr_val", "empirical_k_eff": null, "observations": []}` if absent. It keeps the newest `MAX_OBSERVATIONS_PER_KEY`, and recomputes `sample_count`, `median_val` and `iqr_val` from all observations with `miner._statistics(kind, values, [None] * n)` (the first two returns). Entries are sorted by key. It writes `into`, then writes the candidates file without the merged ones.
   - **Idempotent across the two writes** (replan R3):
     - an accepted candidate whose `candidate_id` is already among its key's observations is not appended again; it counts in `already_merged` and is still removed from the candidates file;
     - if no accepted candidate is new, `into` is not rewritten (byte-identical);
     - so when the `into` write succeeds and the candidates write then fails, the outcome is `io_error:<ClassName>` with `into_written=True`, and a rerun merges nothing twice and only empties the candidates file;
     - a refusal still writes nothing, and a lock or IO outcome before the `into` write leaves both files untouched (`into_written=False`);
     - limit: an observation dropped by the `MAX_OBSERVATIONS_PER_KEY` cap is no longer recognised. That needs over 1000 observations on one key and a failed candidates write, and is stated, not handled.
   - **`into` is required.** A path inside the installed package is a `ValueError`. A missing `into` is created.
   - **The outcome:** `status` ∈ {`merged`, `refused`, or an item-2 outcome}, `n_merged` (new observations), `already_merged`, `keys`, `remaining`, `refused`, `into_written`.
8. **Exports** from `library/__init__.py`: `stage_candidates`, `review`, `merge_candidates`, `StageOutcome`, `MergeOutcome` and the schema constants. The router export is unchanged.
9. **Tests** (`tests/unit/test_overlay.py`; `pytestmark` with `no_network`, `guard_home`; `tmp_path` only):
   - **(a) `test_ac3_candidates_staged_after_verified_route`:** the slice 01/02 surrogate with R+P and `learned_staging_path=tmp_path/"c.json"` gives `learned == "staged:<k>"`, k equal to the number of diff primitives (8 for the surrogate, 5 distinct keys), each candidate as in item 4, the k `candidate_id`s distinct and of the form `<run_id>:<n>:<key>` with n = 0…k−1, and `k_eff is None`.
   - **(b) `test_ac3_merge_updates_learned_table`:** stage twice (two routes), merge `"all"` into `tmp_path/"learned.json"`. For each key with multiplicity m in the diff, the table has `sample_count == 2 × m`, with `median_val` and `iqr_val` equal to `numpy.median` and the linear-percentile IQR of all 2m values (to 1e-12 before rounding; the surrogate's diff has bonds and angles only), `approved` false, and the candidates file is empty. `review` before and after writes nothing (mtime and bytes unchanged).
   - **(c) `test_ac3_approved_entry_untouched`:** a learned file seeded by hand with one key `approved: true`. Merging a candidate on that key is refused (`approved`), and the file stays **byte-identical**. A merge of another key alone succeeds and leaves the approved entry byte-identical within the new file.
   - **(d) `test_ac3_shipped_tables_unchanged`:** the sha256 of the package's `motif_priors.json` and `conserved_cores.json` is identical before and after (a)–(c), and the router never opens `learned.json` (a spy on `open` and `Path.open` for that name).
   - It prints `AC3 staged=<n> merged=<m> keys=<k> approved_untouched=True shipped_unchanged=True router_wrote_learned=False`.
   - **(e) No file without a path:** a route with `learned_staging_path=None` creates no file (`tmp_path` and cwd listings unchanged), and `learned == "off"`.
   - **(f) Skips:** no product gives `skipped:no_reactant_product`; a reaction mismatch (slice 02's F5 surrogate) gives `skipped:reaction_mismatch`; an unconverged route gives `skipped:not_verified`. None of them creates a file.
   - **(g) F11:**
     - a lock held by another process (`multiprocessing`, holding `flock`) gives `locked` within the timeout, with the timeout patched to 0.2 s;
     - a corrupt file and a `schema: "eta_tsopt.learned_candidates/2"` file each give `unreadable`, untouched;
     - a stale `.c.json.x.tmp` is removed by the next write;
     - the cap keeps the newest entries (patched to 3);
     - `fcntl` patched away gives `lock_unavailable`.
   - **(h) Refusals:** each item-7 reason has one case, and none of them writes.
   - **(i) The guard:** no file of the loop holds a key named `positions`, `coordinates`, `coords`, `xyz` or `geometry`, a list of lists of numbers, or a home-path string (the home-path regex of mission §5.12).
   - **(j) F4:** seeding is identical with and without a staging path (the same `Tier15Seed.x` bytes), and `UniversalTSRouter` has no `use_learned` or `learned_priors_path` parameter (`inspect.signature`).
   - **(k) The package path** as staging or `into` raises `ValueError` before any call.
   - **(l) `skipped:coordinates`** (R3): with `GeodesicInternals.build` patched to raise `CoordinateError` at x_ts, and in a second case `values` patched to return one NaN, a verified, matched surrogate route records `learned == "skipped:coordinates"`, creates no file and does not raise.
   - **(m) Router statuses** (R3): a staging file locked by another process (as (g)) gives `learned == "skipped:locked"`; an unreadable staging file gives `skipped:unreadable`.
   - **(n) Idempotent merge** (R3): stage one route, then merge `"all"` with the atomic writer patched to raise `OSError` on its second write (the candidates file). The outcome is `io_error:OSError` with `into_written=True`, and the candidates file is unchanged. Rerun the merge unpatched: `merged`, `n_merged == 0`, `already_merged == k`, `into` byte-identical to after the first call, the candidates file empty, and every `sample_count` equal to the key's multiplicity.

## 3. Implementation Plan (Task List)

- [ ] Add the constants and the locked atomic writer (with its F11 tests).
- [ ] Add `stage_candidates` and the candidate builder.
- [ ] Add `review`.
- [ ] Add `merge_candidates` with its refusals and statistics.
- [ ] Wire `learned_staging_path` into `UniversalTSRouter` (construction check, post-cascade staging).
- [ ] Write the AC3 tests, the skips, F4, the guard, and the package-path checks; run the oracle.

## 4. The Negative Space (Constraints)

- **DO NOT** let the router write or read `learned_priors.json`, or add `use_learned` or `learned_priors_path` (F4).
- **DO NOT** write any package file, or set `approved` anywhere.
- **DO NOT** create a file when `learned_staging_path is None`, or default any path to `$HOME`.
- **DO NOT** stage without R+P and `irc_reaction_match is True`.
- **DO NOT** store coordinates, or an absolute or home path, in any file of the loop.
- **DO NOT** compute or invent a `k_eff` (F9).
- **DO NOT** edit `library/schema.py`, `matcher.py`, `seed.py`, `miner.py` or any other audited file. `miner._statistics` is called, not changed.
- **DO NOT** raise from `route()` because of staging.

## Proof contract

- [ ] `tests/unit/test_overlay.py::test_ac3_candidates_staged_after_verified_route`, `::test_ac3_merge_updates_learned_table`, `::test_ac3_approved_entry_untouched` and `::test_ac3_shipped_tables_unchanged` PASSED, with the `AC3` line, recorded as qa proof.
- [ ] The no-file, skip, F11, refusal, guard, F4 and package-path tests pass.
- [ ] Slice 02's tests still pass unchanged.
- [ ] The oracle exits 0: `uv run pytest tests/unit tests/integration/test_universal_router.py`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.

## Source material

- Mission `missions/release-0.6.0/SPEC.md`: §2.1 (Q3-D, verbatim), §5.7; findings F4, F5, F8, F9, F11, F12, F20.
- `docs/handoff/v0.6.0.md` §2.3, AC3.
- The architect's revised draft §5.7, the design source, archived at the flush. The mission §5.7 carries everything this slice needs.
- Code: `library/schema.py` (`parse_key`); `library/miner.py` (`_statistics`); `library/matcher.py` (`ActivePrimitive`, `ReactionDiff`); slice 02's `router/universal.py`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.6.0.2 (02-universal-router): `UniversalTSRouter`, its success and match rule, its diff, and the surrogate tests it builds on.
