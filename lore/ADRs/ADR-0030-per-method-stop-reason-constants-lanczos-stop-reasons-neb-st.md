**Decision.** Stop-reason vocabularies become per-method exported constants, which extends ADR-0008's TSResult set explicitly:
- **`LANCZOS_STOP_REASONS`** = (converged, not_a_saddle, higher_order_saddle, index_lost, max_steps, min_trust_radius, calculator_error, coordinate_error);
- **`NEB_STOP_REASONS`** = (converged, max_iter, calculator_error), carried in `diagnostics["neb"]`;
- **B1's TSResult** stays inside ADR-0008's set plus the P-RFO's;
- **`minimize.STOP_REASONS`** is unchanged.

Every result is tested against its constant. Precedent: `PROBE_STOP_REASONS`. Approval of this extension is TJ's.

**Why.** ADR-0008 fixed one TSResult set before B0 existed. Silently returning new values would contradict it (red team F7).

**Alternatives.**
- Map B0's verdicts onto ADR-0008's five values: this loses not_a_saddle and higher_order_saddle.
- Add them to `minimize.STOP_REASONS`.

Source: mission release-0.4.0 §5.4, §5.6, §5.10; F7. Relates to ADR-0008.
