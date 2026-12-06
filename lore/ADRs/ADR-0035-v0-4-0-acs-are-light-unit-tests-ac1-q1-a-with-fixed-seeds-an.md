**Decision.** Every v0.4.0 acceptance criterion is a light unit test in `tests/unit`, on analytic surfaces or committed geometry, with no host job and no acceptance marker.

**AC1 (Q1-A, OPEN with TJ).** 20 starts per Müller-Brown saddle in the 0.4 disk, seed 20261206. It asserts:
- zero Hessian calls;
- no convergence away from a tabulated saddle;
- ≥ 30/40 reach a saddle;
- both saddles reached.

A 200-per-saddle calibration (seed 1) asserts ≥ 75 %. The seeds are fixed in the spec. A measured miss goes back to TJ, never to a seed change.

**The release gate** is mission §5.11, verbatim:
- pytest tests/unit, mypy, ruff and ruff format;
- the licence gate on the base and dev profiles;
- the five AC test ids PASSED, with their evidence lines and the exit codes quoted on the 12-12 page.

**Why.**
- The ACs are analytic, so nothing needs the host.
- F11: the threshold was calibrated on B0 itself. Prototype: 90.75 % of 400 starts, and 35/40 on the pinned sample.

**Alternatives.** An acceptance marker and a host-gated run (needless here); asserting the own-saddle rate (fails for any method).

Source: mission release-0.4.0 §5.8, §5.11, §8; F11.
