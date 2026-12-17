"""Pack a run's trajectories: deterministic gzip, a ``MANIFEST.json`` and a size cap (R32, C7).

``traj_pack.py <run_dir>...`` compresses every ``*.xyz`` under ``<run_dir>/route/traj/`` and
``<run_dir>/band/`` except the run's ends (``r_relaxed``, ``p_relaxed``, ``guess``,
``failing_image``), removes the plain file, and writes ``<run_dir>/traj/MANIFEST.json``: a list of
``{path, frames, bytes, sha256}`` of the ``.gz`` files, sorted by path, paths relative to the run.

The gzip is deterministic: no source name and no time in the header (``filename=""``, ``mtime=0``;
Python otherwise writes the source name), level 9. Packing twice gives identical bytes, and a run
that is already packed gives the same manifest again.

The cap: a run whose packed total is over ``TRAJ_RUN_CAP_MB`` (megabytes of 10^6 bytes) exits 1
with ``TRAJ_CAP <run> <MB>``, and nothing for that run is written or removed. The panel's estimate
is about 0.4 MB per run; 4 MB leaves room for the prober's tasks, the band levels and the check
frames and still bounds a 26-run panel near 100 MB.
"""

import argparse
import gzip
import hashlib
import io
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

TRAJ_RUN_CAP_MB: Final = 4.0
"""Largest packed total of one run, megabytes (10^6 bytes)."""

ENDS: Final = ("r_relaxed", "p_relaxed", "guess", "failing_image")
"""Stems of the run's end points: not trajectories, never packed."""

SOURCES: Final = ("route/traj", "band")


def gzip_bytes(data: bytes) -> bytes:
    """Return ``data`` gzipped with no name and no time in the header."""
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mtime=0, mode="wb", compresslevel=9, fileobj=buffer) as handle:
        handle.write(data)
    return buffer.getvalue()


def count_frames(text: str) -> int:
    """Return the number of XYZ frames in ``text``."""
    lines = text.splitlines()
    frames = at = 0
    while at < len(lines):
        at += int(lines[at]) + 2
        frames += 1
    return frames


def _members(run: Path) -> tuple[list[Path], list[Path]]:
    """Return the plain trajectories to pack and the ``.gz`` already packed, sorted."""
    plain: list[Path] = []
    packed: list[Path] = []
    for source in SOURCES:
        root = run / source
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.name.endswith(".xyz") and path.name[:-4] not in ENDS:
                plain.append(path)
            elif path.name.endswith(".xyz.gz"):
                packed.append(path)
    return plain, packed


def pack_run(run: Path) -> tuple[bool, float]:
    """Pack one run; return ``(done, packed_megabytes)``. Over the cap, nothing is written."""
    plain, packed = _members(run)
    entries: dict[str, dict[str, Any]] = {}
    new: dict[Path, bytes] = {}
    for path in plain:
        text = path.read_text(encoding="utf-8")
        data = gzip_bytes(text.encode("utf-8"))
        new[path] = data
        entries[path.with_name(path.name + ".gz").relative_to(run).as_posix()] = {
            "frames": count_frames(text),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    for path in packed:
        data = path.read_bytes()
        entries[path.relative_to(run).as_posix()] = {
            "frames": count_frames(gzip.decompress(data).decode("utf-8")),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    total = sum(entry["bytes"] for entry in entries.values()) / 1e6
    if total > TRAJ_RUN_CAP_MB:
        return False, total
    for path, data in new.items():
        path.with_name(path.name + ".gz").write_bytes(data)
        path.unlink()
    manifest = [{"path": name, **entries[name]} for name in sorted(entries)]
    target = run / "traj" / "MANIFEST.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return True, total


def main(argv: Sequence[str] | None = None) -> int:
    """Pack each run directory; return 1 if any run is over the cap."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("run_dir", type=Path, nargs="+")
    args = parser.parse_args(argv)
    status = 0
    for run in args.run_dir:
        done, total = pack_run(run)
        if not done:
            print(f"TRAJ_CAP {run} {total:.3f}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
