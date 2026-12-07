---
id: OPR.0.5.0.6
slice: 06-provenance-hygiene
mission: release-0.5.0
status: active
stage: wip
verified: "2026-12-07 against scaffold (hyper_scope slice create)"
created: "2026-12-07"
intent: "Make the shipped mined records clean before the v0.5.0 push: a committed, tested merge tool (tools/merge_priors.py) that applies slice 05's 7(f) rule and refuses local paths and a stale miner version, a stop on the Transition1x data-licence finding until TJ answers, a faithful 0.5.0 re-mine run from a stated root with relative paths, the refreshed shipped table, a guard test, the licence addendum, TJ's Credits line, and a whole-tree home-path scan."
depends_on: [OPR.0.5.0.5]
hacf_schema: 1
hacf_type: MiniPRD
hacf_status: executed
node_id: library
parent: eta_tsopt
hacf_touches: ["src/eta_tsopt/library/data/**", tools/merge_priors.py, tests/unit/test_merge_priors.py, tests/unit/test_shipped_priors_r5.py, research/transition1x-licence.md, README.md]
hacf_oracle: [[uv, run, pytest, tests/unit], [uv, run, ruff, check, .], [uv, run, ruff, format, "--check", .], [uv, run, mypy]]
lore_refs: []
hacf_legacy_source: null
hacf_legacy_order: null
---

# MiniPRD: provenance hygiene for the shipped mined records: relative paths, a 0.5.0 re-mine, a committed merge tool, a guard test, the data-licence finding and the Credits line

## Intent

TJ's v0.5.0 verdict (advisor row `qitem-20261207042727-7f01e72b`, relayed on the lead's row
`qitem-20261207042900-b34b0175`) holds the push until the shipped mined records are clean. Six
things, in this order:
- **A committed merge tool**, `tools/merge_priors.py`, that applies slice 05's item 7(f) rule
  (replan R4) and refuses a dirty mined record, so a table refresh can be reproduced from the repo.
- **A stop on the data licence** before any mining (TJ's Q3): the finding is below.
- **A faithful 0.5.0 re-mine** of Transition1x, run from a stated root with relative paths.
- **The refreshed shipped table**, written by the tool, and a **guard test** that no shipped record
  holds a local path and every mined record names the package version.
- **The licence addendum** in `research/transition1x-licence.md`.
- **TJ's Credits line** in the README.

**What is wrong at `8f8a0bb`.** Each of the 267 mined records in
`src/eta_tsopt/library/data/motif_priors.json` stores:
- `"miner": "eta_tsopt 0.4.0"`: it was mined before the bump to 0.5.0 (`e5b27da`);
- a `command` holding two absolute home paths, the input, the data file under the user's home `.hacf/ts-hacf/data/transition1x/`, and
  `--out`, the mine output under `.hacf/ts-hacf/mined/v0.5.0/`, each as an absolute path.

The six literature records hold capture **file names** only (`capture`), plus DOIs and URLs. Resolve
checked them: no `lit` record holds a local path.

## 1. The Confidence Mandate

**Score: 9/10.**

**What is known.**
- **The miner needs no change.** `main` records `["python", "-m", "eta_tsopt.library.miner",
  *argv]`, the arguments as given (`miner.py`, `main`). So relative arguments give a relative
  record. Slice 03's audited `test_ac1_miner_xyz_triplets_deterministic` asserts exactly that
  (`record["command"] == ["python", "-m", "eta_tsopt.library.miner", *argv]`). Rewriting paths in
  the miner would fail that pinned release-gate test, so the rule is met by how the miner is
  called, and enforced by the merge tool and the guard test.
- **The re-mine is deterministic.** Same code, same input (sha256 `6a20f8a3…`), sorted reads,
  rounded floats. Only the two provenance strings `command` and `miner` can differ from slice 05's
  output, and item 5 checks exactly that.
- **The licence evidence is re-captured** (item 2), with sha256 and date.

**What holds it below 10.**
- **The licence finding is single-source** (item 2). Mining waits for TJ's answer.
- **Timing.** The re-mine is a host job and queues behind higher-priority work (slice 05's took
  ≤ 15 min of run time).

## Mini-requirements

1. **The stored-command rule (R5-P).**
   - **The rule.** A shipped provenance record holds no absolute path and no home path. A string in a
     record is **local** if any of these hold:
     - it starts with `/`, `~` or a Windows drive (`^[A-Za-z]:[\\/]`);
     - it contains `/home/`, `/Users/`, `/root/`, `~/` or `$HOME`.

     For a `command` element of the form `--opt=value`, the value after the first `=` is checked
     too. URLs (`https://…`) and DOIs (`10.xxxx/…`) are not local under this rule.
   - **How the miner is called.** Every path argument is **relative to the run root**
     `$HOME/.hacf/ts-hacf`: the input is `data/transition1x/Transition1x.h5` and `--out` is
     `mined/v0.5.0/motif_priors_t1x.json`. The run root is stated in `RUN.md`'s first lines. The input
     is also identified by its content sha256, which the record already stores.
   - **So the record stays useful.** A reader sees the file name, its place under the stated root,
     and every option as passed.
   - **The miner is not edited.** `main` keeps recording the argv as given. AC1's two `AC1 …` lines
     and slice 03's assertion on `command` are unchanged. The `MINER … sha256=` line prints the
     **input** sha256, which does not move (`6a20f8a3…`).
   - **What moves.** The mine output's `output_sha256` (slice 05: `4a71e4de…73300`) and the shipped
     table's bytes. Both are re-pinned in `RUN.md` (item 5) and in the page lines (item 9).
   - **One errata note closes.** Mission NOTES: "A re-mine is byte-identical only at the same
     `--out` path". With relative paths from the stated root, any re-mine from that root reproduces
     the bytes.
2. **The data licence (TJ's Q3): the finding, and a stop before mining.**
   - **The captures** (resolve, 2026-12-07T04:30Z, `curl -A eta-tsopt-resolve/0.5`; in
     `~/.hacf/ts-hacf/sources/v0.5.0/`, recorded in `CAPTURE.md` under "Captured for replan R5"):

     | File | Retrieval URL | sha256 | What it says |
     |---|---|---|---|
     | `datacite_t1x_v4_r5.json` | https://api.datacite.org/dois/10.6084/m9.figshare.19614657.v4 | `b6c6cd790133a0e2e028a3a48a96a5a49de89b3b6c738e36fb3b7cc06c81c313` | `rightsList`: `{"rights": "MIT License", "rightsIdentifier": "mit", "rightsIdentifierScheme": "SPDX", "rightsUri": "https://opensource.org/licenses/MIT"}`. Byte-identical to slice 05's `datacite_t1x_v4.json`. `relatedIdentifiers`: `IsIdenticalTo 10.6084/m9.figshare.19614657`. |
     | `datacite_t1x_unversioned_r5.json` | https://api.datacite.org/dois/10.6084/m9.figshare.19614657 | `8b39bbe45b548176913f85e99f71b17baabd9518cfc76602fca5516c10ca5147` | The same `rightsList`: MIT, SPDX `mit`. |
     | `figshare_t1x_v4_r5.json` | https://api.figshare.com/v2/articles/19614657/versions/4 | `dcae04f0505c7a4440ea6725c1fa36cad844248fdc9558d9a75397491587250d` | `"license": {"value": null, "name": null, "url": null}`. Byte-identical to slice 05's `figshare_t1x_v4.json`. The description names no licence. |
     | `figshare_t1x_unversioned_r5.json` | https://api.figshare.com/v2/articles/19614657 | `2878b4e7569c443a740254d2f9c707fc60fc04ac98221537cb5c2dba8a3a1836` | `license` null; it resolves to version 4 (`doi` `10.6084/m9.figshare.19614657.v4`). |
     | (not kept) | https://figshare.com/articles/dataset/Transition1x/19614657 | — | **Not retrievable:** HTTP 202 with an empty body (a bot challenge). No licence could be read from the page. |
     | `t1x_loader_tree_r5.json` | https://gitlab.com/api/v4/projects/matschreiner%2FTransition1x/repository/tree?ref=HEAD&per_page=100 | `ce233a71541415bad375967445462ddc438e23b7c10fdf974286371a02d0ede5` | The repository root's **file names** only: `data/`, `example/`, `scripts/`, `transition1x/`, `.gitignore`, `README.md`, `download_t1x.py`, `setup.py`. **There is no LICENSE file.** No file content was fetched. |

     Already captured by slice 05 and unchanged: the paper (CC BY 4.0 for the article; its Data and
     Code Availability statements name no data licence), the README capture (no licence text), and
     the GitLab project record (`license` null).
   - **The finding, verbatim:** "**MIT, single-source, uncontradicted.** The only licence statement
     for the Transition1x data is DataCite's `rightsList` (MIT, SPDX `mit`), on both the version-4
     DOI and the unversioned DOI. No source names any other licence. Figshare's own `license` field
     is empty on both API records, the Figshare article page could not be fetched, the paper names
     no data licence, and the loader repository has no LICENSE file. So MIT is stated at the DOI
     registry, and nothing corroborates or contradicts it."
   - **Under the lead's rule this is not a confirmed open licence,** so **the builder stops before
     mining (item 4)** until TJ's answer is recorded in this slice's progress. The lead routes the
     question. Items 1, 3 and 8's addendum do not wait.
   - **What `--licence` becomes, per TJ's answer:**
     - **A, DataCite's MIT is the licence of record:** `--licence MIT`, unchanged.
     - **B, ship, with the evidence in the field:** `--licence "MIT (DataCite rightsList; Figshare licence field empty)"`.
       The schema takes any non-empty string.
     - **C, not treated as open:** no re-mine. The mined entries leave the shipped table, and
       slice 05's Q1-B path applies. That is a new replan, through the lead.
   - **The page carries the finding verbatim**, and Credits names no licence (TJ's Q3).
3. **`tools/merge_priors.py`, the merge as a committed tool (R5-M).** It is stdlib plus
   `eta_tsopt`, `mypy --strict` clean (`tools` is in mypy's files), and ruff clean.
   - **The command:** `python -I tools/merge_priors.py --table <shipped json> --mined <mined json>
     --out <json>`. It exits 0 on success, 1 on a refused input (writing nothing), and 2 on an
     argument error.
   - **The inputs.**
     - `--table` is loaded with `MotifTable.load(..., allow_synthetic=False)`.
       - **The base** is its entries that carry no `mined` record (the literature entries), plus its
         `gaps`.
       - Its entries that carry a `mined` record are **replaced** and counted as `replaced=`.
     - `--mined` is loaded the same way (the miner's output, `--min-samples 10`).
   - **The refusals** (exit 1, nothing written), checked over every `mined` record of `--mined`:
     - a local string under R5-P, printed `REFUSED key=<k> local=<the string>`;
     - `miner` other than `f"eta_tsopt {eta_tsopt.__version__}"` (R5-V), printed
       `REFUSED key=<k> miner=<value>`.
   - **The rule** is slice 05's item 7(f) as replan R4 wrote it, unchanged:
     - a mined entry with `sample_count < MIN_SHIPPED_MINED_SAMPLES` (10) is not copied, and is
       counted in `below_floor=`;
     - every other mined entry is copied unchanged;
     - **on a key that has a literature entry,** the mined entry wins iff `sample_count ≥
       MIN_SLOPE_SAMPLES` (30), else the literature entry does. The loser is dropped, never written
       to `gaps`. Print one line per loser, sorted by key: `SHADOWED key=<k> shipped=<lit|mined>
       dropped=<lit|mined> mined_n=<n>`. A dropped literature entry's line also names its
       `capture` and `locator`;
     - **on a gap key,** the mined entry ships and the gap is removed: `FILLED key=<k>
       mined_n=<n>`;
     - import both thresholds from the library; never re-type them.
   - **The output.** It is written with `MotifTable.dump`, then re-loaded with the shipped load. A
     failed re-load exits 1 and removes `--out`. The summary is `MERGE lit=<a> mined=<b>
     replaced=<r> gaps=<g> shadowed=<s> filled=<f> below_floor=<n>`.
   - **The stated limit (in the module docstring).** The tool rebuilds from the shipped table, so a
     literature entry shadowed earlier, or a gap filled earlier, is not in its input. At v0.5.0 both
     counts are 0 (`RUN.md`: `shadowed=0`, `filled=0`), so the refresh is exact.
   - **Its tests** (`tests/unit/test_merge_priors.py`, `no_network`, `tmp_path` only, built from
     hand-written records with scheme `mined`, never `synthetic`):
     - `test_merge_rule_7f`:
       - a literature key with a mined n = 12 ships the literature entry, with
         `SHADOWED … shipped=lit dropped=mined mined_n=12`;
       - with a mined n = 30 it ships the mined entry, with `shipped=mined dropped=lit`;
       - a gap key with a mined entry ships it, removes the gap, and prints `FILLED`;
       - a mined n = 9 is counted in `below_floor=1` and not copied;
       - an old mined entry in `--table` is replaced, `replaced=1`;
       - the table and gap keys of the output are disjoint.
     - `test_merge_is_idempotent`: merging the same mine into the tool's own output gives
       byte-identical bytes, and the output passes the shipped load.
     - `test_merge_refuses_local_paths`: each of a `command` element `/abs/t1x.h5`, `~/t1x.h5`,
       `--out=` followed by a home path, and `C:\\data\\x.h5` exits 1 with a `REFUSED … local=` line, and
       `--out` is not written. A record with `data/t1x.h5`, `https://doi.org/…` and a DOI passes.
     - `test_merge_refuses_stale_miner`: `"miner": "eta_tsopt 0.4.0"` exits 1 with
       `REFUSED … miner=eta_tsopt 0.4.0`.
4. **The re-mine (R5-R; a host job, only after item 2's answer is recorded).**
   - **The before-state.** Move slice 05's run out of the way, unchanged: `RUN.md` and
     `motif_priors_t1x.json` from `~/.hacf/ts-hacf/mined/v0.5.0/` into
     `~/.hacf/ts-hacf/mined/v0.5.0/r4-superseded/`. Check the moved JSON's sha256 is still
     `4a71e4de7211fc2bb475dfb5a6462bfaaf5a255343bd0c43218f8e8aaef73300`. Leave `audit/` where it is.
   - **Why move them.** `check_priors` reads the **first** `output_sha256:` line of `RUN.md`, so the
     live `RUN.md` must hold one line, the new run's.
   - **The job** (with item 2's `--licence`; A shown), run from the project root:
     ```sh
     python3 "$HOME/.openrig/specs/ts-hacf/bin/hacf-host.py" job run --job ts-v050-t1x-remine --ram-mb 8192 -- bash -c 'cd "$HOME/.hacf/ts-hacf" && exec uv run --project "$HOME/PROJECTS/eta-tsopt" --frozen python -m eta_tsopt.library hdf5 data/transition1x/Transition1x.h5 --reactant-group reactant --ts-group transition_state --product-group product --energy-dataset "wB97x_6-31G(d).energy" --energy-unit eV --dataset-doi 10.6084/m9.figshare.19614657.v4 --paper-doi 10.1038/s41597-022-01870-w --licence MIT --theory "wB97x/6-31G(d)" --ts-kind ci_neb_image --min-samples 10 --out mined/v0.5.0/motif_priors_t1x.json'
     ```
     - **The quotes matter.** The outer `bash -c` string is single-quoted, so the dataset name and
       the theory are double-quoted inside it.
     - **The code is the commit holding item 3,** whose `eta_tsopt.__version__` is `0.5.0`. The
       miner is not edited.
   - **The expected record.** Every mined record's `command` is exactly `["python", "-m",
     "eta_tsopt.library.miner", "hdf5", "data/transition1x/Transition1x.h5", …, "--out",
     "mined/v0.5.0/motif_priors_t1x.json"]`, with the options in the order above. Every `miner` is
     `"eta_tsopt 0.5.0"`.
   - **Stop and report** if the job does not exit 0, or if its `MINER` line differs from slice 05's
     anywhere but the job itself (it must read `triplets=10073 skipped=1 keys=267
     sha256=6a20f8a3f49c50d462270d10d4c44ca102e788072e2096a91d70b5a0f598b629`, then
     `below_floor=297`).
5. **Faithfulness and the run record.**
   - **The check.** Load the new and the superseded mine outputs. In each mined record, set
     `command` and `miner` to a fixed placeholder, then compare the two tables. They must be
     **equal**: the same keys and every number and string identical. Any other difference is a
     stop: report it and do not merge.
   - **The new `RUN.md`** in `~/.hacf/ts-hacf/mined/v0.5.0/` holds:
     - its first lines: `run_root: $HOME/.hacf/ts-hacf` and `supersedes: r4-superseded/RUN.md
       (output_sha256 4a71e4de…73300, miner eta_tsopt 0.4.0, absolute paths)`;
     - the job name, exit code, wall time and queueing note;
     - the `MINER …` line and `below_floor=`;
     - exactly one `output_sha256: <hex>` line, the new file's;
     - the faithfulness result: `FAITHFUL equal_after_normalising=command,miner keys=267`;
     - the licence answer and the `--licence` passed;
     - item 6's `MERGE`, `SHADOWED` and `FILLED` lines, or "none".
6. **The refreshed shipped table.**
   - **Run the tool** from the project root:
     ```sh
     uv run --frozen python -I tools/merge_priors.py --table src/eta_tsopt/library/data/motif_priors.json --mined "$HOME/.hacf/ts-hacf/mined/v0.5.0/motif_priors_t1x.json" --out src/eta_tsopt/library/data/motif_priors.json
     ```
   - **Expected:** `MERGE lit=6 mined=267 replaced=267 gaps=3 shadowed=0 filled=0 below_floor=0`.
     A different count is a stop.
   - **Re-run it** on its own output: the bytes must not change.
   - **Run `check_priors`** with `--mined ~/.hacf/ts-hacf/mined/v0.5.0`. It must exit 0, with
     `PRIORS entries=273 … failures=0`.
   - **Scan the shipped surface:** `git grep -nE '/home/|/Users/|~/' -- src tests tools README.md CHANGELOG.md`
     prints nothing. Record the command and its empty output in progress.
   - **Scan the whole tracked tree (TJ's addendum, row `qitem-20261207043320-98c8946e`):** the
     v0.5.0 push must hold no absolute home path anywhere. Run, at this slice's last commit:
     ```sh
     git grep -nIE '/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+' HEAD -- . ; echo "home-path scan exit: $?"
     ```
     - **What passes:** no line printed, and `home-path scan exit: 1` (git grep's "no match").
     - **Before the lead's redaction commit it will not pass.** Earlier missions' specs and proofs,
       `lore/`, `.agents/` and other files still hold such paths. **Do not edit them:** the lead
       makes one marked redaction commit at the end. Record the hit list in progress, as file
       names with counts (`git grep -cIE … HEAD -- .`), for the lead.
     - **This slice's own files must not appear** in that list: no file in `hacf_touches` and no
       line this slice adds holds an absolute home path. Use `$HOME` in a runnable command and
       `~` in prose.
     - **The pre-push check** is the same command, re-run by the lead after the redaction commit,
       at the commit to be pushed. It must pass there.
7. **The guard test (R5-G),** in a new `tests/unit/test_shipped_priors_r5.py` (`no_network`; it
   reads no `~/.hacf` path). Slice 05's `test_shipped_priors.py` is **not** edited and must pass
   unchanged.
   - **`test_shipped_table_hygiene`:**
     - every string in every provenance record of the shipped table is not local under R5-P,
       including each `command` element and the value of an `--opt=value` element;
     - the shipped file's text contains none of `/home/`, `/Users/`, `/root/` and `~/`;
     - every `mined` record's `miner` equals `f"eta_tsopt {eta_tsopt.__version__}"`;
     - at least one `mined` record exists, so the check is not vacuous.
   - **`test_hygiene_rule_rejects_local_strings`:** the test's own R5-P predicate flags
     `/abs/x`, `~/x`, `--out=` followed by a home path, `C:\\x`, and a relative string that contains
     the `/home/` segment, and passes `data/t1x.h5`,
     `mined/v0.5.0/motif_priors_t1x.json`, `https://doi.org/10.1038/x` and
     `10.6084/m9.figshare.19614657.v4`.
   - **Home paths in test inputs are built at runtime** from parts, for example
     `"/" + "home" + "/u/x.json"`, in both new test files. No test file holds a literal absolute
     home path, so the whole-tree scan (item 6) never matches a test.
   - **Write the predicate in the test itself.** Do not import it from `tools/merge_priors.py`: the
     guard checks the tool, it does not share its code.
   - **The name is deliberate.** The release gate's grep (`::test_shipped_table_`) already prints
     it.
8. **`research/transition1x-licence.md`: an addendum, "5. Re-checked for v0.5.0's push (replan
   R5, 2026-12-07)".** Append it; do not edit sections 1–4. It holds:
   - item 2's table (file, URL, sha256 and what it says), and the page that could not be fetched;
   - item 2's finding, verbatim;
   - TJ's answer, verbatim, and the `--licence` passed. Before the answer, write "TJ's answer:
     pending (asked on the lead's R5 handback)", and replace that line when it arrives;
   - a sentence that the GitLab capture was the root file listing only, and no file content was
     fetched.
9. **The README Credits line and the page lines.**
   - **Credits.** Add one bullet under `## Credits`, after the Eta-RxnCat bullet, with TJ's words
     verbatim and no licence named:
     > - **Transition1x.** The v0.5.0 priors are mined from Schreiner et al.'s Transition1x
     >   dataset (DOI 10.1038/s41597-022-01870-w).

     TJ's text begins "Transition1x: the v0.5.0 priors…". The bullet keeps his words and uses the
     README's bold-name bullet form. Change nothing else in the README.
   - **Record in progress the lines the verdict page must carry:**
     - the new `output_sha256` (the mine output) and the new shipped table's sha256;
     - the record rule: "Mined records store the miner's command with paths relative to the run
       root `$HOME/.hacf/ts-hacf`, and no absolute or home path; the input is also identified by
       its sha256";
     - the miner version, `eta_tsopt 0.5.0`, and the faithfulness line from item 5;
     - item 2's licence finding verbatim, and TJ's answer;
     - the guard test's `PASSED` line, and the merge tool's `MERGE` line.

## 3. Implementation Plan (Task List)

- [x] Item 3: `tools/merge_priors.py` and `tests/unit/test_merge_priors.py`. Item 8's addendum,
  with "TJ's answer: pending". Run the oracle and commit.
- [x] **Stop** until TJ's licence answer (item 2) is in this slice's progress, quoted with its
  row. On C, stop and hand back to the lead.
- [x] Item 4: move the before-state, run `ts-v050-t1x-remine`, and check its `MINER` line.
- [x] Item 5: the faithfulness check and the new `RUN.md`.
- [x] Items 6, 7 and 9: the merge, `test_shipped_priors_r5.py`, the Credits bullet, the addendum's
  answer line, and the page lines. Run the oracle, `check_priors` and the shipped-surface scan, and
  commit.

## 4. The Negative Space (Constraints)

- **Clean room.** **DO NOT** inspect, read, list, grep, copy or reference nMAP code, TJ's thesis
  code, `nPersistentOTS.py`, or anything under `~/Documents/GitHub/Eta_Scripts/`, or search `~` or
  `~/Documents` in any way that could reach them.
- **The loader.** **DO NOT** fetch, read or copy any file of the Transition1x repository but the
  captured README and the captured listings.
- **No rewrite.** **DO NOT** edit `command` or `miner` in a stored record, in the mine output or
  in the shipped table. A record's provenance comes only from a run that happened (the lead's
  ruling: re-mine).
- **Do not mine** before TJ's licence answer is recorded. Never mine outside a host job.
- **Files.**
  - **DO NOT** edit `src/eta_tsopt/library/miner.py`, `schema.py`, or any `src/` file outside
    `library/data/`.
  - **DO NOT** edit `tools/check_priors.py` or `tools/licence_gate.py`.
  - **DO NOT** edit any slice 01–05 test file: `test_motif_*.py` and `test_shipped_priors.py`.
  - **DO NOT** edit slices 01–05's specs, or sections 1–4 of `research/transition1x-licence.md`.
  - **DO NOT** change the README beyond the one Credits bullet.
- **Captures.** **DO NOT** commit or copy into the repository any capture, the HDF5 file or the
  mine output. **DO NOT** delete the superseded run: move it.
- **Approval.** **DO NOT** set `approved=True` or write an `approved` record.
- **Never push.** The push is the lead's, on TJ's word.

## Proof contract

- [ ] `tests/unit/test_merge_priors.py` passes, with its four `PASSED` lines.
- [ ] `tests/unit/test_shipped_priors_r5.py::test_shipped_table_hygiene` and
  `::test_hygiene_rule_rejects_local_strings` pass. `test_shipped_table_hygiene`'s `PASSED` line
  is the qa proof.
- [ ] Every earlier test file passes unedited, and AC1's two `AC1 …` lines are byte-identical to
  slice 05's.
- [ ] TJ's licence answer is quoted in progress, with its row, and the `--licence` passed matches
  item 2's mapping.
- [ ] `RUN.md` holds item 5's lines: the run root, the supersedes line, one `output_sha256:`, the
  `MINER` line equal to slice 05's, `FAITHFUL …`, and the `MERGE` line.
- [ ] The merge tool printed `MERGE lit=6 mined=267 replaced=267 gaps=3 shadowed=0 filled=0
  below_floor=0`, and a second run left the bytes unchanged.
- [ ] `uv run --frozen python -I tools/check_priors.py --table src/eta_tsopt/library/data/motif_priors.json --sources ~/.hacf/ts-hacf/sources/v0.5.0 --mined ~/.hacf/ts-hacf/mined/v0.5.0`
  exits 0, with `failures=0`.
- [ ] The shipped-surface scan (item 6) printed nothing, and the whole-tree scan's hit list is in
  progress with none of this slice's files in it.
- [ ] The oracle exits 0: `uv run pytest tests/unit`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.

## Source material

- **Mission.** `missions/release-0.5.0/SPEC.md`: §2.4 **R5** and R4; §5.6 (R5); §5.7 (the merge
  tool, precedence); §5.12 (the release gate, ten ids).
- **Slice 05** (audited; context only): items 7(e), 7(f) and 9.
- **Code.** `src/eta_tsopt/library/miner.py` (`main`, how `command` is recorded), `schema.py`
  (`MotifTable`, the mined record's fields, `MIN_SHIPPED_MINED_SAMPLES`), `tools/check_priors.py`
  (how it reads `RUN.md`), `tests/unit/test_motif_miner.py` (AC1's assertion on `command`).
- **Run record.** `~/.hacf/ts-hacf/mined/v0.5.0/RUN.md` (slice 05's run).
- **Captures.** `~/.hacf/ts-hacf/sources/v0.5.0/CAPTURE.md`, "Captured for replan R5".
- **TJ's words.** Advisor row `qitem-20261207042727-7f01e72b`, as quoted on the lead's row
  `qitem-20261207042900-b34b0175`.

## Intent visual

N/A (non-visual slice).

## Status

- compiled

## Dependencies

- OPR.0.5.0.5: the shipped table, the mine output and `RUN.md` this slice replaces, and the 7(f) rule the tool commits.
