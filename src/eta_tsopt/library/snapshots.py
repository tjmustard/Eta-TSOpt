"""The one reader of the local-only priors snapshot (release-0.7.0 slice 28).

The pre-v0.7.0 priors snapshot is not in the repository. It sits at ``<root>/priors/<sha256>.json``,
where ``<root>`` is ``ETA_TSOPT_HELDOUT_DIR`` when set and non-empty, else
``~/.hacf/ts-hacf/heldout`` (the same root as the Ru held-out files). It is checked by sha256: the
file name is the digest of its bytes, and a file is read only when they match.

Records keep the **logical name** ``research/priors/snapshots/<sha256>.json``. It is a name, not a
location: no record, shipped table or audited run file holds the real path.

Absence is the caller's to judge. Unit tests that need the bytes skip when the file is absent; the
release tools fail. A mismatch is never a skip. See ``docs/LICENSING.md``.
"""

import hashlib
import os
from pathlib import Path
from typing import Final

ENV: Final = "ETA_TSOPT_HELDOUT_DIR"
LOGICAL_DIR: Final = "research/priors/snapshots"
_DOC: Final = "docs/LICENSING.md"


class SnapshotAbsent(FileNotFoundError):
    """The priors snapshot is not under the local-only root."""


class SnapshotMismatch(ValueError):
    """The priors snapshot's sha256 differs from its name."""


def local_root() -> Path:
    """Return the local-only root, read from the environment at call time."""
    value = os.environ.get(ENV)
    if value:
        return Path(value).expanduser()
    return Path.home() / ".hacf" / "ts-hacf" / "heldout"


def logical_name(sha: str) -> str:
    """Return the name every record keeps for the snapshot ``sha``."""
    return f"{LOGICAL_DIR}/{sha}.json"


def snapshot_file(sha: str, root: Path | None = None) -> Path:
    """Return ``<root>/priors/<sha>.json``, whether or not the file exists."""
    base = local_root() if root is None else root
    return base / "priors" / f"{sha}.json"


def snapshot_status(sha: str, root: Path | None = None) -> str:
    """Return ``ok``, ``ABSENT`` or ``FAIL:sha256`` for the snapshot ``sha``."""
    file = snapshot_file(sha, root)
    if not file.is_file():
        return "ABSENT"
    if hashlib.sha256(file.read_bytes()).hexdigest() != sha:
        return "FAIL:sha256"
    return "ok"


def require_snapshot(sha: str, root: Path | None = None) -> Path:
    """Return the snapshot file when its bytes match ``sha``.

    Raises:
        SnapshotAbsent: If there is no file.
        SnapshotMismatch: If the sha256 of the bytes differs from ``sha``.
    """
    state = snapshot_status(sha, root)
    where = f"<root>/priors/{sha}.json"
    if state == "ABSENT":
        raise SnapshotAbsent(f"{where}: ABSENT under the local-only root (see {_DOC})")
    if state != "ok":
        raise SnapshotMismatch(f"{where}: sha256 differs from its name (see {_DOC})")
    return snapshot_file(sha, root)
