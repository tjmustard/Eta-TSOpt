Replan R3 (replans OPR.0.1.0.5, commit fbc9ce8).

Planned: slice 05 shipped geodesic internals with two documented limits. Allene and 2-butyne were rank deficient. Two H2 at 6 Å and beyond were rank deficient.

What forced the replan: slice 05's audit found both limits. TJ decided "B: fix both now".

What changed: slice 08-geodesic-limits was added after 05 and before 06. It adds linear-chain dihedrals, out-of-plane dihedrals, a fragment-joining weight floor (JOIN_WEIGHT_FLOOR) and a rigid-mode-projected rank check. Slices 06 and 07 now depend on 08. Slice 05 is unchanged. ADR-0014 is PROPOSED.
