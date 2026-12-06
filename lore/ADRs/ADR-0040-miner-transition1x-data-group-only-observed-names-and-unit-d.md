**Context.** The miner must be deterministic and store no geometry (AC1). Transition1x's train/val/test groups are symbolic links into `data` (red team F6), its child-group names and energy unit are not printed in the paper, a per-sample-value test was self-contradictory (F12), and h5py was outside the licence gate (F13). Q1 and Q3 are open on Rec A.

**Decision (PROPOSED, resolve, release-0.5.0 §5.6).**
- The HDF5 reader walks `data` only; no hash de-duplication. Child-group names and energy unit are required arguments, observed on the real file at the host step, never guessed; slopes are dropped if no source states the energy unit.
- Sorted iteration, floats rounded to 6 decimals, json sort_keys: byte-identical output.
- Output holds only the schema's scalars and provenance strings. A mined entry ships only with sample_count >= 10 (stated rule).
- Bounds = (min − IQR, max + IQR), labelled a rule. hammond_slope = Theil-Sen when n >= 30 and the ΔE P90−P10 spread >= 0.01 Eh, else 0.0 (Q3-A).
- h5py goes in the dev group (gated by the dev profile) and the `mining` extra, imported lazily.
- The 6.6 GB download is a host job below eta, after TJ's Q1-A, with the Figshare MD5 checked before the sha256 is recorded.

**Consequences.** Mined values are re-derivable from the recorded sha256 and command.
