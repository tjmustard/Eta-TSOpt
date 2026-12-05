# eta contract fixture provenance

These files pin `eta_tsopt.types.Molecule` to Eta-RxnCat's `MolecularState`.

- eta path: `src/eta_rxncat/core/models.py`
- eta sha: `3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6`

The JSON files are written by hand from that source. Eta is never imported or run.

## MolecularState fields (in eta's order)

1. `symbols`
2. `coordinates`
3. `charge`
4. `spin_multiplicity`
5. `active_atom_indices`
6. `metadata`

## Refresh procedure

1. Re-read the model at the new sha:
   `git -C ~/PROJECTS/eta-rxncat show <sha>:src/eta_rxncat/core/models.py`
2. Hand-edit `molecular_state_valid.json`, `molecular_state_invalid.json` and the field list above.
3. Bump the sha above.
