# Metal priors: computed GFN2 panel values and open-licence lit values, both shown, never averaged; computed seeds on a shared metal key (supersedes ADR-0058; amends ADR-0039, ADR-0043)

TJ, Q2 (row qitem-20261207225731-3a0a5ae6): "C: both": own IRC-verified GFN2 panel priors under a new `computed` scheme, re-derived from committed run files at release, plus open-licence SI values; labelled GFN2-xTB; every value `approved=false`; "Don't average them silently".

- **`computed` record:** theory `GFN2-xTB`, calculator, xtb and eta_tsopt versions, deriver, `charge`, `multiplicity`, n, stats/bounds rules, slope (`insufficient` below 30), and per observation the run dir, `ts.xyz` and `result.json` sha256, the 0-based atoms, the kind. `check_priors` re-reads each `ts.xyz` and re-derives median, IQR and bounds to 6 decimals.
- **Floors, one per scheme (F26c):** mined 10 (unchanged), computed `MIN_SHIPPED_COMPUTED_SAMPLES = 3` of a `PANEL_SIZE = 5` panel, lit 1 (a cited value). A computed key below its floor is a gap `below_floor`; one whose IQR is 0 at 6 decimals is a gap `degenerate_panel`.
- **Two values on one key:** `MotifTable` keeps one seeding entry per key. A second value goes into an optional `comparisons` section (same record rules, never seeded from, shown by `inspect` and `validate`, never counted). **On a metal-context key the `computed` entry seeds and a `lit` value moves to `comparisons`** (same theory as the run calculator and the held-outs, n ≥ floor); where no computed entry ships, the `lit` row stays the seeding entry. `merge_priors` refuses to produce one value from two sources.
- **File contract (F29):** schema tag stays `eta_tsopt.motif_priors/1`; `comparisons` is optional on load and emitted by `to_json` only when non-empty, so a table without it is byte-identical; round-trip and approve-keeps-comparisons tests.
- Batch 1's "no computed entry on a key holding a lit row" is withdrawn; a computed entry still never fills a gap and never lands on a mined key.

Source: release-0.7.0 replan R1, Q2-C, F9, F14, F15, F26, F28, F29.


**Supersede:** proposed to supersede the ADR named in the title. TJ applies the supersede edge when he approves this node; a seat cannot set it, so this node only relates to that ADR.
