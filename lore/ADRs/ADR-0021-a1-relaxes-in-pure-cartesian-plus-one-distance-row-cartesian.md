**Decision.** A1 (`CartesianSingleCoordScanner`) relaxes on `CartesianDistanceCoordinates`: the 3N Cartesians plus the one scanned bond distance as primitive 0 (B = [∇r; I], unit weights, the distance's curvature term in `hessian_to_internal`, `step_cartesian` = x + dq[1:], `enforce` moving the two atoms symmetrically along the bond). `GeodesicMinimizer` runs on it unchanged; no `GeodesicInternals` is built anywhere in A1. AC1 is A2-only; A1 runs AC2 and AC3. Both scanners take `bystander_exempt` so a benchmark can name a reaction's second bond.

**Why.** TJ Q7: "Pure Cartesian (Rec)". Red-team F13 checked the algebra against the minimiser, and the prototype relaxed a C–C–H spectator to 1.0900 ± 2e-4 Å with it. F10: A1 takes one bond, AC1 needs two, and the concerted bond would otherwise trip the bystander guard.

**Alternatives.** A Z-matrix coordinate system (handoff wording, superseded by Q7); a minimiser change (a replan).

Source: mission release-0.2.0 §5.2, §2.3 F10, F13.
