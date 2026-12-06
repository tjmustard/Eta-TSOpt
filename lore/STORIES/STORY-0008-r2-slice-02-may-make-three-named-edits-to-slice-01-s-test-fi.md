R2 replanned OPR.0.3.0.2 (slice 02-slip-guard). Commit b607532.

Planned: the slice 02 proof contract said slice 01's tests/unit/test_subspace_2n.py "still passes unchanged".

Forced the replan: under the guard as specified, two of slice 01's tests fail. test_record_rebuilds_the_hessian_and_is_read_only asserts pre-guard placeholders (spectator_rmsd (None, None), slip_alignment "not_applicable"), which US-005 and mini-requirement 4b contradict on relaxed LEPS. test_without_pre_relax passes an unrelaxed x0; + and - agree, but both sit 0.645 Å from x0, so the x0 trigger stops it with rotamer_slip_unresolved. Halving delta cannot fix this.

Changed: slice 02 may make exactly three named edits to that test file: the two placeholder asserts, and test_without_pre_relax passing slip_rmsd=np.inf. The file joins slice 02's touches. With pre_relax=False the caller must pass a relaxed x0, or the guard stops the probe. The guard itself was kept. Option B (the x0 trigger fires only after the probe's own pre-relax) was rejected, because it weakens F7a for callers who pass their own relaxed x0.

Ruling: A, by the lead (row qitem-20261206021226-19fee5f1), from the builder's question (row qitem-20261206021151-adbfe7fed21387bb).
