**Context.** TJ's v0.6.0 Q3 answer, verbatim: "D: saved to a temporary file that gets approved by the user to be emerged into the learned prayers JSON" (row qitem-20261207115502-9ea660d9; dictated, so "merged" and "priors").

**Decision: the learned loop is stage, then a person's review and merge.**
- **Staging is off by default in the Python API** (`learned_staging_path=None` writes nothing). The CLI stages into `<--out>/learned_candidates.json` by default (`--no-stage` turns it off). There is no default path in `$HOME`.
- **What is staged:** only from R+P runs that succeeded with the reaction match. The keys come from `diff_reactant_product`.
- **`learned merge --into PATH --accept ids|all`** is all-or-none, with refusals (`bad_key`, `not_finite`, `not_verified`, `path`, `approved`, `unknown_id`). It recomputes median and IQR with the miner's statistics.
- **There is no read path in v0.6.0.** Feeding learned entries into seeding would need a `learned` scheme in the audited `schema.py`. The handoff asks only for the update.
- **`k_eff` is null:** the IRC exposes no Hessian. The imaginary frequency is stored instead.
- **Persistence:** `fcntl.flock` sidecar lock (10 s), atomic temp + fsync + `os.replace`, corrupt or foreign files never overwritten, caps of 10000 candidates and 1000 observations per key.
- **`approved`** in the learned file is never set by code, and an approved entry is never altered.

**Source:** mission release-0.6.0 §5.7; F4, F8, F9, F11, F12.
