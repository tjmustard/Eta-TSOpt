**Decision.** The scan keeps every point as a frozen `ScanRecord` (step index, displacement, step, energy, direction, phase, active values, outcome, relaxation flag, geometry) and writes them, only when the caller gives a path, as a multi-frame XYZ: one frame per record, the comment line carrying run fields (scanner, direction, active primitives, q0's active values, cutoff) and every record field as `key=value` with `repr()` floats, so the public `read_trajectory` reproduces each record exactly. An existing file is overwritten; an I/O failure inside `scan()` is reported in diagnostics, not raised.

**Why.** TJ Q5: "I preferred also keep this scan trajectory for later review", and his description's history table. Red-team F14 (serialisation, I/O failure, missing run context).

**Alternatives.** A separate JSON/CSV table beside the XYZ (a second format to keep in step).

Source: mission release-0.2.0 §5.6, §2.3 F14.
