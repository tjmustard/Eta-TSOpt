R1 replanned OPR.0.3.0.2 (slice 02-slip-guard). Commit ea9783e.

Planned: the rotamer-slip guard's fallback fires when the smallest singular value of the active atoms' centred coordinates at x0 is below 1e-6 Å (US-005 "Fallback" and mission §5.5). AC3 expects slip_alignment == "active_atoms" for a 3-atom active set.

Forced the replan: three centred points always lie in a plane, so the smallest singular value is 0 for any 3 atoms (AC3's start [1.732, 0.707, 0.0]). Read literally, every 3-atom active set fell back, and AC3 could not pass. The spec's own word "collinear" was the intent.

Changed: collinear now means rank <= 1. The fit set falls back to all atoms when the second-largest singular value is below 1e-6 Å, or when there are fewer than 3 active atoms. Planar, non-collinear active sets keep the active-atom Kabsch fit. One proof case was added (slice 02 mini-requirement 4d). No pin or tolerance changed; slice 01 was untouched.

Ruling: A, by the lead (row qitem-20261206015547-37e39e89), from the builder's question (row qitem-20261206015511-c3d944591f317325).
