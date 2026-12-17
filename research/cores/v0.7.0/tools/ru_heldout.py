"""The one reader of the local-only Ru held-out files (release-0.7.0 slice 20).

The six Ru geometry files are not in the repository. They sit under ``<root>/ru/``, where ``<root>``
is ``ETA_TSOPT_HELDOUT_DIR`` when set and non-empty, else ``.hacf/ts-hacf/heldout`` under the home
directory. ``tests/data/heldout/ru/SOURCES.md`` records each file's relative path and sha256; a file
is read only when its bytes match. Load this module by file path, without writing bytecode.
"""

import hashlib
import os
import re
from pathlib import Path
from typing import Final

ENV: Final = "ETA_TSOPT_HELDOUT_DIR"
REPO: Final = Path(__file__).resolve().parents[4]
SOURCES: Final = REPO / "tests/data/heldout/ru/SOURCES.md"
PATHS: Final = tuple(
    f"ru/{case}{part}.xyz" for case in ("TS_trans", "TS_cis") for part in ("", "/r_key", "/p_key")
)


class RuHeldoutAbsent(FileNotFoundError):
    """A Ru held-out file is not under the held-out root."""


class RuHeldoutMismatch(ValueError):
    """A Ru held-out file's sha256 differs from ``SOURCES.md``."""


def heldout_root() -> Path:
    """Return the local held-out root, read from the environment at call time."""
    value = os.environ.get(ENV)
    if value:
        return Path(value).expanduser()
    return Path.home() / ".hacf" / "ts-hacf" / "heldout"


def expected() -> dict[str, str]:
    """Return ``{relative path: sha256}`` from the Files table of ``SOURCES.md``.

    Raises:
        ValueError: If the table does not hold exactly the six paths.
    """
    section = SOURCES.read_text().partition("\n## Files\n")[2].partition("\n## ")[0]
    rows = re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|$", section, flags=re.MULTILINE)
    if sorted(rel for rel, _ in rows) != sorted(PATHS):
        raise ValueError("SOURCES.md: the Files table does not hold exactly the six Ru paths")
    return dict(rows)


def status(root: Path | None = None) -> dict[str, str]:
    """Return ``ok``, ``ABSENT`` or ``FAIL:sha256`` for each relative path under ``root``."""
    base = heldout_root() if root is None else root
    result = {}
    for rel, digest in expected().items():
        file = base / rel
        if not file.is_file():
            result[rel] = "ABSENT"
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            result[rel] = "FAIL:sha256"
        else:
            result[rel] = "ok"
    return result


def path(rel: str, root: Path | None = None) -> Path:
    """Return the path of ``rel`` under ``root``, only when its bytes match.

    Raises:
        RuHeldoutAbsent: If there is no file.
        RuHeldoutMismatch: If the sha256 differs.
    """
    base = heldout_root() if root is None else root
    state = status(base)[rel]
    record = "tests/data/heldout/ru/SOURCES.md"
    if state == "ABSENT":
        raise RuHeldoutAbsent(f"{rel}: ABSENT under the held-out root (see {record})")
    if state != "ok":
        raise RuHeldoutMismatch(f"{rel}: sha256 differs from {record}")
    return base / rel
