"""Shared helper: the local-only priors snapshot, for the tests that need its bytes (slice 28).

The root is resolved once, at import: ``guard_home`` points ``HOME`` at a tmp dir inside every test,
so the default root (under ``Path.home()``) would be wrong there. A test that runs a tool on the
real bytes copies them to a tmp root and sets ``ETA_TSOPT_HELDOUT_DIR`` to it.
"""

from pathlib import Path

import pytest

from eta_tsopt.library.snapshots import local_root, snapshot_file, snapshot_status

S = "688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad"
"""The sha256 of the pre-v0.7.0 priors snapshot (a byte copy of the v0.6 shipped table)."""

SNAPSHOT_ROOT: Path = local_root()


def require_bytes(sha: str = S, root: Path | None = None) -> Path:
    """Return the snapshot file when its bytes match; fail on a mismatch, else skip."""
    base = SNAPSHOT_ROOT if root is None else root
    state = snapshot_status(sha, base)
    if state == "FAIL:sha256":
        pytest.fail(f"the priors snapshot's sha256 differs from its name {sha} under <root>/priors")
    if state != "ok":
        pytest.skip(
            f"priors snapshot {sha} absent under <root>/priors (local-only; see docs/LICENSING.md; "
            "set ETA_TSOPT_HELDOUT_DIR to the root that holds it)"
        )
    return snapshot_file(sha, base)
