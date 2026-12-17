**Decision (R15, release-0.7.0, PROPOSED by resolve).** Library provenance is a `source` provenance record on every motif entry, comparison and core that cites a source or whose run a source steered. It carries TJ's fields (`source_doi`, `source_license`, `ingestion_track`, `derived_from_nc`) plus `nd` and `sa`. It is generated from one committed ledger (`library/data/sources.json`) and checked against it. The table tags stay `/1`, and the record is optional at load.

**Restricted** means `nc`, `nd`, `sa`, or a licence outside `CC-BY-4.0`, `CC0-1.0` and `MIT`, so `none-stated` counts as restricted. One predicate serves the `drop_nc` filter (`library validate --commercial`), `validate` and the generated `SOURCES.md`. An item is dropped if any of its sources is restricted, including a source that only steered its run.

**Why:** TJ's NC rule item 3 (advisor row qitem-20261208173949-0a19e30490785109) and D2/D4/D5/D7 (qitem-20261209164642-2cccc6d3).
- A licence is a fact about the source, so it is stored once, and the records cannot drift from it.
- An optional record keeps every snapshot and old table loading unchanged (the F29 precedent).
- The audited check tools ignore a scheme they do not know.

**Rejected:**
- a `/2` schema bump with fields inlined on every record, which would mean a tag change, rewriting snapshot loading, and 267 mined rows with duplicated licence facts;
- derived-only flags with nothing stored, which falls short of TJ's "on every library entry".
