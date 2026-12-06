**Decision.** The CI-NEB:
- **Images** are in Cartesian coordinates.
- **The tangent** is the improved tangent (Henkelman & Jónsson 2000), with the climbing-image force −g + 2(g·τ)τ (Henkelman, Uberuaga & Jónsson 2000).
- **The optimiser** is FIRE (Bitzek 2006), with a 0.1 Å per-atom step cap.
- **The climbing switch** fires when the per-image 2-norm of the perpendicular true force is below 0.15 eV/Å, as in the handoff. The climbing image is chosen once and kept.
- **The band stops** when the climbing image's largest force component is below 0.05 eV/Å.
- **Evaluation** follows the ADR-0024 pattern: a module-level task builds its own Objective in the worker and returns its count.
- **Executors** are serial, thread or process: one pool per optimize(), the spawn context, closed in `finally`.
- **The spring** k_spring = 0.1 Eh/Å² (Q4-A, OPEN with TJ) is a constructor argument.

**Why.**
- Per-slot objectives held in the parent undercount under process (red team F6).
- A pool per iteration would make the suite heavy (F8).
- The 2-norm is the handoff's wording (F15).

**Alternatives.** Max-component switch; a per-round pool; parent-side counting.

Source: mission release-0.4.0 §5.6; F6, F8, F15, F19.
