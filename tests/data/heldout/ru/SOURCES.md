# Ru held-out transition states

`TS_trans.xyz` and `TS_cis.xyz` are byte copies of TJ's eta-rxncat repository at commit `a47e3fd`,
path `tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/`.

The six geometry files are local-only by TJ's decision of 2026-12-08, "A: hold TS, audit eta (Rec)"
(advisor row `qitem-20261208143028-6beb33c61aff053e`), and are never committed to a branch that is
pushed.

## Where the files are

Under the held-out root: the directory named by `ETA_TSOPT_HELDOUT_DIR` when that is set and
non-empty, else `~/.hacf/ts-hacf/heldout`. `research/cores/v0.7.0/tools/ru_heldout.py` reads them
and checks each sha256 against the table below.

## Source

- Martínez, J. P.; Trzaskowski, B. J. Phys. Chem. A 2022, 126, 720-732.
  DOI `10.1021/acs.jpca.1c09336`.
- Article: CC BY 4.0. The SI has no licence of its own.
- TJ's reading (row `qitem-20261207230515-d3794274`): commit for held-out use only, never shipped
  in a table or in `comparisons`.
- Level of theory: B3LYP-D3/LACVP**. SI pp. S17 (trans) and S21 (cis).
- Charge 0, multiplicity 1 (eta `case.yaml`).

## Files

| Path under the root | sha256 |
|---|---|
| `ru/TS_trans.xyz` | `f325eca08e8434d6805347dfeed09a6e879934513b953dc14d2863070f095469` |
| `ru/TS_cis.xyz` | `b4cea60998ba1b84615f33f4c2f7ca172cf3445ce6674c6b39fe5b1ac1dd4f54` |
| `ru/TS_trans/r_key.xyz` | `d45408a383f4cb04a3711fef373e33c563fadeb7f3f030e8003cd9ecccad443a` |
| `ru/TS_trans/p_key.xyz` | `860e21eb43c9f2014058b6e9c48d4152ff083efd6420eea93daa3042ee347f18` |
| `ru/TS_cis/r_key.xyz` | `6bc08391f93182b4af2e57c0be19eb623b19fb54002fa5a5c1c7b6aa71ac3f8f` |
| `ru/TS_cis/p_key.xyz` | `54677f1b26cd0e04e476e3a6bf88f9f7c63f38b83480dbcc0f218e81bcb920b0` |

## Forming bonds

Transcribed from eta `case.yaml` (`forming_bonds`, 0-based). `build_ru_heldout.py` reads these
lines and asserts them against the TS distances.

- `TS_trans` forming_bonds `[[1, 94]]`
- `TS_cis` forming_bonds `[[1, 95]]`

## Derived files

`ru/TS_trans/` and `ru/TS_cis/` under the root hold `r_key.xyz` and `p_key.xyz`, written by
`research/cores/v0.7.0/tools/build_ru_heldout.py`. Their lengths are construction lengths for the
bond graphs, not chemical values.

## Restore

The TSs are eta's bytes at `a47e3fd`:
`git -C <eta checkout> show a47e3fd:tests/e2e/data/cases/ru-metathesis-martinez2022/xyz/<case>.xyz`,
written to `<root>/ru/<case>.xyz` for `TS_trans` and `TS_cis`. The four derived files are
`build_ru_heldout.py`'s output from them. Each file must match its sha256.
