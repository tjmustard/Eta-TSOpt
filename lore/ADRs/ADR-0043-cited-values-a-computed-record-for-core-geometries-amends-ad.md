**Context.** TJ's v0.6.0 Q1 answer, verbatim: "A: own calc + open SI (Rec)" (answer row qitem-20261207115458-c6b1035d). Before choosing, he was told that A adds a record type to ADR-0039. The cited-values rule (v0.5.0 go) allows "a recorded, reproducible measurement".

**Decision (amends ADR-0039; ADR-0039's node is not edited).** A shipped chemical value carries a `lit`, `mined` or `computed` record. For `conserved_cores.json` the schemes are:

- **`computed`.** A TS this package found with its own router on GFN2-xTB, IRC-verified, and matched to the parent reaction (the IRC ends' covalent graphs show the R/P bond change).
  - **The record holds:**
    - the exact command (repo-relative paths), `env`, the calculator, the method, the xtb and eta_tsopt versions;
    - the sha256 of each input, of `ts.xyz`, of `result.json` and of the shipped `motif_priors.json`;
    - `atom_map` and `frame: centroid`;
    - the verdicts, `n_imaginary`, the imaginary frequency, charge, multiplicity and date.
  - **The artifacts are committed** under `research/cores/<version>/<template_id>/`. They are our own MIT output, a few kB each, outside `src/` and not in the wheel.
  - **This departs from the draft's "TS file kept outside the repo":** committed artifacts make the check run on any clone.
  - **`tools/check_cores.py check`** re-derives `core_coords` (1e-6 Å) and re-reads the verdicts from the artifact, not from the record.
  - **`check_cores.py rerun`**, a host job in the release gate, re-runs the command and requires a verified, matched TS within 0.01 Å (Kabsch) on the same priors sha. That is what "reproducible" means mechanically.
- **`lit`.** A published SI geometry under an open licence (CC-BY-4.0, CC0-1.0, MIT), with url, locator, the sha256 of a captured artifact kept outside the repo, `atom_map` and `frame`. It is parsed by `cores.py`'s own parser, not ADR-0039's `read_from`/`unit`/`quote` fields.

Anything uncheckable is a gap. The motif table's rule (`lit` or `mined`) is unchanged. User-local `learned` records are never shipped and are not citations.

**Source:** mission release-0.6.0 §5.3, F6, F18.
