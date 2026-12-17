# PROOF - OPR.0.7.0.20 The Ru held-out TSs become local-only (never in a pushed commit)

> A slice is not done until this file maps every `## Proof contract` item of its SPEC.md to
> evidence under `proof/`. Add each C1 artifact with `hyper_spec.py proof`, which writes the
> artifact's header and lists it under "Artifacts"; never place evidence by hand.

## What this proves

Builder's record at commit `7548be6` (start `aedd630`).

**Item 6, the move.** `sha256sum` under the held-out root, each equal to SPEC section 1 (`status()` also `ok` for all six):

```
f325eca08e8434d6805347dfeed09a6e879934513b953dc14d2863070f095469  ru/TS_trans.xyz
b4cea60998ba1b84615f33f4c2f7ca172cf3445ce6674c6b39fe5b1ac1dd4f54  ru/TS_cis.xyz
d45408a383f4cb04a3711fef373e33c563fadeb7f3f030e8003cd9ecccad443a  ru/TS_trans/r_key.xyz
860e21eb43c9f2014058b6e9c48d4152ff083efd6420eea93daa3042ee347f18  ru/TS_trans/p_key.xyz
6bc08391f93182b4af2e57c0be19eb623b19fb54002fa5a5c1c7b6aa71ac3f8f  ru/TS_cis/r_key.xyz
54677f1b26cd0e04e476e3a6bf88f9f7c63f38b83480dbcc0f218e81bcb920b0  ru/TS_cis/p_key.xyz
```

Then: `git rm -- tests/data/heldout/ru/TS_trans.xyz tests/data/heldout/ru/TS_cis.xyz tests/data/heldout/ru/TS_trans/r_key.xyz tests/data/heldout/ru/TS_trans/p_key.xyz tests/data/heldout/ru/TS_cis/r_key.xyz tests/data/heldout/ru/TS_cis/p_key.xyz`.
`build_ru_heldout.py --out <tmp>` exit 0; `cmp` against the four local derived files exit 0, four times.

**Other items.**
- `git ls-files -- tests/data/heldout/ru`: only `SOURCES.md`. `git show --stat HEAD`: six deletions, no added `.xyz`.
- Files present, `test_heldout.py` + `test_band_guess.py`: 40 passed, 0 skipped; `check_heldout.py` six `ok`, exit 0.
- Empty root: 34 passed, 6 skipped (the named Ru tests, reason cites `SOURCES.md`); `check_heldout.py` two `FAIL:absent`, exit 1.
- Home-path scan on HEAD: no output, exit 1. Negative-space `git diff --exit-code aedd630`: exit 0.
- Oracle: host job `ts-v070-s20-oracle` 1553 passed, 2 skipped, exit 0; `ruff check`, `ruff format --check`, `mypy` clean.

## Artifacts

- proof/20-qa.md - qa PASS: Ru held-out local-only: six sha256 ok, absent skips in tests and FAILs check_heldout (exit 1), mismatch always FAILs, no .xyz tracked; oracle 1553 passed

## Residue / caveats

The files remain in this branch's history (from `174f48c`), so both push-guard commands fail on HEAD, as mission section 5.16 step 7 expects. The push method is TJ's decision. No third-party code was read.
