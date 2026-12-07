"""The learned loop: stage, review, merge (mission release-0.6.0, section 5.7; TJ's Q3-D).

The router stages candidates into a file the caller names, ``review`` shows them, and a person's
``merge_candidates`` moves the accepted ones into ``learned_priors.json``. Nothing reads the
learned table back into seeding, no code sets ``approved``, and an ``approved: true`` entry is never
changed.

Both files are written under an ``fcntl.flock`` on a ``<path>.lock`` sidecar, through a temporary
file and ``os.replace``. ``flock`` on a network filesystem is a known limit.
The empty ``<path>.lock`` stays on disk by design, also after a skip such as ``locked``: the next
call reuses it, and removing a lock file that another process may hold would race.

Values are in Angstrom or radians.
"""

from __future__ import annotations

import json
import math
import os
import re
import time
import uuid
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import eta_tsopt
from eta_tsopt.library.miner import _statistics
from eta_tsopt.library.schema import parse_key

try:
    import fcntl
except ImportError:  # pragma: no cover - not a POSIX system
    fcntl = None  # type: ignore[assignment]

# Stated rules, not measured values.
CANDIDATES_SCHEMA: Final = "eta_tsopt.learned_candidates/1"  # rule: the staging file's format
LEARNED_SCHEMA: Final = "eta_tsopt.learned_priors/1"  # rule: the learned table's format
OVERLAY_LOCK_TIMEOUT_S: float = 10.0  # rule: how long a writer waits for a lock
MAX_CANDIDATES: int = 10000  # rule: staged candidates kept, the oldest dropped
MAX_OBSERVATIONS_PER_KEY: int = 1000  # rule: merged observations kept per key, the oldest dropped

_LOCK_RETRY_S: Final = 0.05
_FLOAT_DECIMALS: Final = 6
_PATH_START: Final = re.compile(r"^(/|~|[A-Za-z]:)")
_PATH_PARTS: Final = ("/home/", "/Users/", "/root/", "~/", "$HOME")

Document = dict[str, Any]
PathLike = str | os.PathLike[str]


@dataclass(frozen=True)
class StageOutcome:
    """What ``stage_candidates`` did.

    Attributes:
        status: ``staged:<n>``, ``refused_path``, ``locked``, ``lock_unavailable``,
            ``unreadable`` or ``io_error:<ClassName>``.
    """

    status: str


@dataclass(frozen=True)
class MergeOutcome:
    """What ``merge_candidates`` did.

    Attributes:
        status: ``merged``, ``refused``, ``locked``, ``lock_unavailable``, ``unreadable`` or
            ``io_error:<ClassName>``.
        n_merged: New observations written into the learned table.
        already_merged: Accepted candidates that the table already held.
        keys: The motif keys that gained observations, sorted.
        remaining: Candidates left in the candidates file.
        refused: ``(candidate_id, reason)`` pairs.
        into_written: Whether the learned table was rewritten.
    """

    status: str
    n_merged: int = 0
    already_merged: int = 0
    keys: tuple[str, ...] = ()
    remaining: int = 0
    refused: tuple[tuple[str, str], ...] = ()
    into_written: bool = False


class _Halt(Exception):
    """A lock or read outcome that ends a write."""

    def __init__(self, status: str) -> None:
        super().__init__(status)
        self.status = status


def _inside_package(path: PathLike) -> bool:
    """Whether ``path`` resolves inside the installed ``eta_tsopt`` package."""
    package = Path(eta_tsopt.__file__).parent.resolve()
    return Path(path).resolve().is_relative_to(package)


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    """Hold the exclusive lock of ``path``'s sidecar."""
    if fcntl is None:
        raise _Halt("lock_unavailable")
    fd = os.open(f"{path}.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + OVERLAY_LOCK_TIMEOUT_S
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise _Halt("locked") from None
                time.sleep(_LOCK_RETRY_S)
        yield
    finally:
        os.close(fd)  # closing releases the lock


def _read(path: Path, schema: str, name: str) -> Document:
    """Return the document at ``path``, an empty one if it is missing.

    ``name`` is the schema's list of objects. A file of any other shape is ``unreadable``.
    """
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {"schema": schema, name: []}
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        raise _Halt("unreadable") from None
    if not isinstance(doc, dict) or doc.get("schema") != schema:
        raise _Halt("unreadable")
    items = doc.get(name)
    ident = "candidate_id" if name == "candidates" else "key"
    if not isinstance(items, list) or not all(
        isinstance(item, dict) and isinstance(item.get(ident), str) for item in items
    ):
        raise _Halt("unreadable")
    # A merge goes by key, so a second entry of a key would be silently dropped.
    if name == "entries" and len({item["key"] for item in items}) != len(items):
        raise _Halt("unreadable")
    return doc


def _rounded(value: Any) -> Any:
    """Round every float to 6 decimals, leaving an ``approved: true`` entry as it was."""
    if isinstance(value, float):
        return round(value, _FLOAT_DECIMALS)
    if isinstance(value, dict):
        if value.get("approved") is True:
            return value
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_rounded(v) for v in value]
    return value


def _dumps(doc: Document) -> str:
    """Serialise a document; a non-finite number or a non-JSON value is ``unreadable``."""
    try:
        return json.dumps(_rounded(doc), sort_keys=True, indent=1, allow_nan=False) + "\n"
    except (TypeError, ValueError):
        raise _Halt("unreadable") from None


def _write(path: Path, text: str) -> None:
    """Replace ``path`` atomically with ``text``. Call only under the lock of ``path``."""
    prefix = f".{path.name}."
    for stale in path.parent.iterdir():
        if stale.name.startswith(prefix) and stale.name.endswith(".tmp"):
            stale.unlink(missing_ok=True)
    temporary = path.parent / f"{prefix}{uuid.uuid4().hex}.tmp"
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)
    try:
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except OSError:
        pass


def stage_candidates(path: PathLike, candidates: Sequence[Mapping[str, Any]]) -> StageOutcome:
    """Append candidates to the staging file, keeping the newest ``MAX_CANDIDATES``.

    Never raises.
    """
    if _has_path([dict(c) for c in candidates]):
        return StageOutcome("refused_path")
    target = Path(path)
    try:
        with _locked(target):
            doc = _read(target, CANDIDATES_SCHEMA, "candidates")
            doc["candidates"] = [*doc["candidates"], *(dict(c) for c in candidates)][
                -MAX_CANDIDATES:
            ]
            _write(target, _dumps(doc))
    except _Halt as halt:
        return StageOutcome(halt.status)
    except OSError as exc:
        return StageOutcome(f"io_error:{type(exc).__name__}")
    return StageOutcome(f"staged:{len(candidates)}")


def _number(value: Any) -> bool:
    """Whether ``value`` is a finite number."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _has_path(value: Any) -> bool:
    """Whether any string in ``value`` is an absolute or home path (R5-P)."""
    if isinstance(value, str):
        return bool(_PATH_START.match(value)) or any(part in value for part in _PATH_PARTS)
    if isinstance(value, dict):
        return any(_has_path(v) for v in (*value.keys(), *value.values()))
    if isinstance(value, list):
        return any(_has_path(v) for v in value)
    return False


def _fault(candidate: Document) -> str | None:
    """Return why a candidate cannot be merged into any table, or ``None``."""
    key = candidate.get("motif_key")
    try:
        if not isinstance(key, str) or parse_key(key).kind != candidate.get("primitive_kind"):
            return "bad_key"
    except ValueError:
        return "bad_key"
    imag = candidate.get("imag_freq_cm1")
    if not _number(candidate.get("value")) or not (imag is None or _number(imag)):
        return "not_finite"
    provenance = candidate.get("provenance")
    if not isinstance(provenance, dict) or not (
        provenance.get("irc_verified") is True and provenance.get("irc_reaction_match") is True
    ):
        return "not_verified"
    if _has_path(candidate):
        return "path"
    return None


def _observations(entry: Document) -> list[Document]:
    """Return an entry's observations; a malformed list is ``unreadable``."""
    observations = entry.get("observations")
    if not isinstance(observations, list) or not all(
        isinstance(o, dict) and _number(o.get("value")) for o in observations
    ):
        raise _Halt("unreadable")
    return observations


def _entry_with(key: str, entry: Document | None, new: Sequence[Document]) -> Document:
    """Return ``key``'s entry with ``new`` observations appended and its statistics recomputed."""
    kind = parse_key(key).kind
    if entry is None:
        entry = {"key": key, "kind": kind, "approved": False, "empirical_k_eff": None}
        old: list[Document] = []
    else:
        old = _observations(entry)
    observations = [*old, *new][-MAX_OBSERVATIONS_PER_KEY:]
    values = [float(o["value"]) for o in observations]
    median, iqr = _statistics(kind, values, [None] * len(values))[:2]
    return {
        **entry,
        "sample_count": len(values),
        "median_val": median,
        "iqr_val": iqr,
        "observations": observations,
    }


def _observation(candidate: Document) -> Document:
    return {
        "candidate_id": candidate["candidate_id"],
        "value": candidate["value"],
        "imag_freq_cm1": candidate.get("imag_freq_cm1"),
        "provenance": candidate["provenance"],
        "merged": _today(),
    }


def merge_candidates(
    candidates_path: PathLike, into: PathLike, accept: set[str] | str
) -> MergeOutcome:
    """Move accepted candidates into the learned table: a person's command.

    Any refused candidate refuses the whole merge and nothing is written. A candidate that its
    key already holds is not counted again, so a rerun after a failed candidates write is safe.

    Args:
        candidates_path: The staging file.
        into: The learned table; created if missing.
        accept: Candidate ids, or ``"all"``.

    Returns:
        The outcome.

    Raises:
        ValueError: If ``into`` is inside the installed package, or ``accept`` is another string.
    """
    if _inside_package(into):
        raise ValueError("into must not be inside the installed eta_tsopt package")
    if isinstance(accept, str) and accept != "all":
        raise ValueError(f"accept must be a set of candidate ids or 'all', got {accept!r}")
    source, target = Path(candidates_path), Path(into)
    n_merged = already = remaining = 0
    keys: tuple[str, ...] = ()
    written = False
    try:
        with _locked(source):
            staged = _read(source, CANDIDATES_SCHEMA, "candidates")
            candidates: list[Document] = staged["candidates"]
            remaining = len(candidates)
            with _locked(target):
                learned = _read(target, LEARNED_SCHEMA, "entries")
                entries = {e["key"]: e for e in learned["entries"]}
                ids = {c["candidate_id"] for c in candidates}
                wanted = ids if isinstance(accept, str) else set(accept)
                accepted = [c for c in candidates if c["candidate_id"] in wanted]

                refused = [(i, "unknown_id") for i in sorted(wanted - ids)]
                for candidate in accepted:
                    reason = _fault(candidate)
                    if reason is None:
                        entry = entries.get(candidate["motif_key"])
                        if entry is not None and entry.get("approved") is True:
                            reason = "approved"
                    if reason is not None:
                        refused.append((candidate["candidate_id"], reason))
                if refused:
                    return MergeOutcome("refused", remaining=remaining, refused=tuple(refused))

                new: dict[str, list[Document]] = {}
                held: dict[str, set[Any]] = {}
                for candidate in accepted:
                    key = candidate["motif_key"]
                    if key not in held:
                        old = _observations(entries[key]) if key in entries else []
                        held[key] = {o.get("candidate_id") for o in old}
                    if candidate["candidate_id"] in held[key]:
                        already += 1
                        continue
                    held[key].add(candidate["candidate_id"])
                    new.setdefault(key, []).append(_observation(candidate))
                for key, observations in new.items():
                    entries[key] = _entry_with(key, entries.get(key), observations)

                left = [c for c in candidates if c["candidate_id"] not in wanted]
                # Serialise both documents before either write.
                learned["entries"] = [entries[k] for k in sorted(entries)]
                learned_text = _dumps(learned) if new else None
                staged_text = _dumps({**staged, "candidates": left}) if accepted else None
                if learned_text is not None:
                    _write(target, learned_text)
                    written = True
                    n_merged = sum(len(o) for o in new.values())
                    keys = tuple(sorted(new))
                if staged_text is not None:
                    _write(source, staged_text)
                    remaining = len(left)
    except _Halt as halt:
        status = halt.status
    except OSError as exc:
        status = f"io_error:{type(exc).__name__}"
    else:
        status = "merged"
    return MergeOutcome(
        status,
        n_merged=n_merged,
        already_merged=already,
        keys=keys,
        remaining=remaining,
        into_written=written,
    )


def _load(path: PathLike, schema: str, name: str) -> Document:
    """Read an existing file for ``review``, without a lock (writes are atomic)."""
    target = Path(path)
    if not target.is_file():
        raise ValueError(f"no such file: {target}")
    try:
        return _read(target, schema, name)
    except (_Halt, OSError) as exc:
        raise ValueError(f"unreadable: {target}") from exc


def review(candidates_path: PathLike, learned_path: PathLike | None = None) -> list[str]:
    """Return one line per staged candidate; write nothing.

    A line is ``<candidate_id> <motif_key> <value> <imag_freq_cm1|null> tier=<t> <calculator>
    <theory|null>``. With ``learned_path`` it adds ``median <before>-><after> iqr
    <before>-><after>``, as if that one candidate were merged. Where a merge would change nothing
    (an ``approved`` entry, or an id the entry already holds), after equals before.

    Raises:
        ValueError: If a file is missing or unreadable, or a candidate cannot be shown.
    """
    candidates = _load(candidates_path, CANDIDATES_SCHEMA, "candidates")["candidates"]
    entries: dict[str, Document] | None = None
    if learned_path is not None:
        learned = _load(learned_path, LEARNED_SCHEMA, "entries")
        entries = {e["key"]: e for e in learned["entries"]}

    def shown(value: Any) -> str:
        return "null" if value is None else str(value)

    lines = []
    for c in candidates:
        provenance = c.get("provenance")
        if not isinstance(provenance, dict):
            raise ValueError(f"unreadable candidate {c['candidate_id']}")
        line = (
            f"{c['candidate_id']} {shown(c.get('motif_key'))} {shown(c.get('value'))} "
            f"{shown(c.get('imag_freq_cm1'))} tier={shown(provenance.get('tier'))} "
            f"{shown(provenance.get('calculator'))} {shown(provenance.get('theory'))}"
        )
        if entries is not None:
            fault = _fault(c)
            if fault in ("bad_key", "not_finite"):
                raise ValueError(f"candidate {c['candidate_id']}: {fault}")
            key = c["motif_key"]
            entry = entries.get(key)
            before = (None, None)
            if entry is not None:
                before = (entry.get("median_val"), entry.get("iqr_val"))
            after = before
            try:
                unchanged = entry is not None and (
                    entry.get("approved") is True
                    or c["candidate_id"] in [o.get("candidate_id") for o in _observations(entry)]
                )
                if not unchanged:
                    merged = _rounded(_entry_with(key, entry, [{"value": c["value"]}]))
                    after = (merged["median_val"], merged["iqr_val"])
            except _Halt as halt:
                raise ValueError(f"unreadable: {learned_path}") from halt
            line += (
                f" median {shown(before[0])}->{shown(after[0])}"
                f" iqr {shown(before[1])}->{shown(after[1])}"
            )
        lines.append(line)
    return lines
