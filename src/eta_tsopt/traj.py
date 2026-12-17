"""A passive trajectory recorder: protocol, multi-frame XYZ writer and public reader (R32).

The opt, probe, scan and band classes take a ``TrajectoryRecorder`` on their constructors, off by
default. A frame is written only from values the class already computed in that step: a recorder
never evaluates a calculator and never changes control flow, so a search returns the same result
with it on or off.

``XYZTrajectoryRecorder`` writes one multi-frame XYZ file per stream, ``<root>/<stream>.xyz``. A
frame's comment line is ``key=value`` pairs in the order given: a float is its ``repr``, ``None`` is
``null``, a string carries no whitespace. Units are in the key names (``_eh``, ``_ang``).

``n_neg`` is the optimizer's own count of negative curvatures, and the two optimizers do not count
the same thing. P-RFO counts the negative eigenvalues of its current Hessian in the non-redundant
internal basis. The Lanczos search has no Hessian: it counts 0, 1 or 2 (or more) from its two lowest
Ritz values, ``lambda_min`` and ``lambda_2``. Compare neither with a frequency count.
"""

import gzip
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import numpy as np
from numpy.typing import ArrayLike, NDArray

Scalar = float | int | str | bool | None
"""What a frame's comment line can hold."""


@runtime_checkable
class TrajectoryRecorder(Protocol):
    """Receives the frames of a run; never evaluates anything."""

    def frame(self, stream: str, x: ArrayLike, **scalars: Scalar) -> None:
        """Append one frame to ``stream``: geometry ``x`` (Angstrom) and its scalars."""

    def path(self, stream: str) -> Path | None:
        """Return the file ``stream`` writes to, or ``None`` when this recorder writes no files."""


def gradient_norms(gradient: ArrayLike) -> tuple[float, float]:
    """Return the Cartesian gradient's 2-norm and its largest absolute component, Eh/Angstrom."""
    g = np.asarray(gradient, dtype=np.float64)
    return float(np.linalg.norm(g)), float(np.abs(g).max()) if g.size else 0.0


def _format(value: Scalar) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        if not value or any(c.isspace() for c in value):
            raise ValueError(f"a string scalar is non-empty and has no whitespace: {value!r}")
        return value
    return repr(float(value))


def _parse(text: str) -> Any:
    if text == "null":
        return None
    if text in ("True", "False"):
        return text == "True"
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


class XYZTrajectoryRecorder:
    """Writes one multi-frame XYZ file per stream under ``root``, frame by frame."""

    def __init__(self, root: Path, symbols: Sequence[str]) -> None:
        """Set where the streams go.

        Args:
            root: Directory of the streams; made on the first frame. A stream name may hold ``/``.
            symbols: Element symbols, one per atom; every frame has this many rows.
        """
        self.root = Path(root)
        self._symbols = tuple(symbols)
        self._known: set[str] = set()
        self._last: dict[tuple[str, str], Any] = {}

    def _file(self, stream: str) -> Path:
        return self.root / f"{stream}.xyz"

    def frame(self, stream: str, x: ArrayLike, **scalars: Scalar) -> None:
        """Append one frame to ``stream``.

        Raises:
            ValueError: If ``x`` is not ``len(symbols)`` rows of three, or a string scalar has
                whitespace.
        """
        rows = np.asarray(x, dtype=np.float64).reshape(-1, 3)
        if rows.shape[0] != len(self._symbols):
            raise ValueError(f"{rows.shape[0]} atoms in a frame of {len(self._symbols)}")
        comment = " ".join(f"{key}={_format(value)}" for key, value in scalars.items())
        lines = [str(len(self._symbols)), comment]
        lines += [
            f"{symbol} {repr(float(a))} {repr(float(b))} {repr(float(c))}"
            for symbol, (a, b, c) in zip(self._symbols, rows, strict=True)
        ]
        target = self._file(stream)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write("".join(f"{line}\n" for line in lines))
        self._known.add(stream)
        for key, value in scalars.items():
            self._last[stream, key] = value

    def path(self, stream: str) -> Path | None:
        """Return the file of ``stream`` for a writer of its own, with its directory made."""
        self._known.add(stream)
        target = self._file(stream)
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def last_value(self, stream: str, key: str) -> Any:
        """Return ``key`` of the latest frame of ``stream`` that has it, else ``None``."""
        return self._last.get((stream, key))

    def streams(self) -> dict[str, int]:
        """Return ``{stream: frames}`` for every stream that has a file, from the file."""
        counts: dict[str, int] = {}
        for stream in sorted(self._known):
            file = self._file(stream)
            if file.is_file():
                counts[stream] = _count_frames(file.read_text(encoding="utf-8").splitlines())
        return counts

    def manifest(self) -> dict[str, dict[str, Any]]:
        """Return ``{stream: {"path": <relative to root>, "frames": n}}``."""
        return {
            stream: {"path": self._file(stream).relative_to(self.root).as_posix(), "frames": n}
            for stream, n in self.streams().items()
        }


class FrameBuffer:
    """Keeps frames in memory, to carry them out of a task (picklable) and write them later."""

    def __init__(self) -> None:
        """Start empty."""
        self.frames: list[tuple[str, NDArray[np.float64], dict[str, Any]]] = []

    def frame(self, stream: str, x: ArrayLike, **scalars: Scalar) -> None:
        """Keep the frame."""
        self.frames.append((stream, np.array(x, dtype=np.float64), dict(scalars)))

    def path(self, stream: str) -> Path | None:
        """A buffer writes no file."""
        return None


class ScopedRecorder:
    """A view of a recorder that puts ``prefix`` and ``sep`` before every stream name."""

    def __init__(self, recorder: TrajectoryRecorder, prefix: str, sep: str = ".") -> None:
        """Wrap ``recorder``; a stream ``s`` becomes ``<prefix><sep>s``."""
        self._recorder = recorder
        self._prefix = prefix
        self._sep = sep

    def _name(self, stream: str) -> str:
        return f"{self._prefix}{self._sep}{stream}"

    def frame(self, stream: str, x: ArrayLike, **scalars: Scalar) -> None:
        """Forward the frame to the stream under the prefix."""
        self._recorder.frame(self._name(stream), x, **scalars)

    def path(self, stream: str) -> Path | None:
        """Forward the path of the stream under the prefix."""
        return self._recorder.path(self._name(stream))

    def last_value(self, stream: str, key: str) -> Any:
        """Forward ``last_value`` (``None`` when the recorder keeps none)."""
        inner = getattr(self._recorder, "last_value", None)
        return None if inner is None else inner(self._name(stream), key)


def scoped(
    recorder: TrajectoryRecorder | None, prefix: str, sep: str = "."
) -> TrajectoryRecorder | None:
    """Return ``recorder`` seen under ``prefix``; ``None`` stays ``None``."""
    return None if recorder is None else ScopedRecorder(recorder, prefix, sep)


def next_index(recorder: TrajectoryRecorder, stream: str, key: str) -> int:
    """Return the number the next sequence in ``stream`` takes: ``key`` of the last frame plus 1."""
    last_value = getattr(recorder, "last_value", None)
    previous = None if last_value is None else last_value(stream, key)
    return 0 if not isinstance(previous, int) else previous + 1


def _count_frames(lines: Sequence[str]) -> int:
    frames = at = 0
    while at < len(lines):
        at += int(lines[at]) + 2
        frames += 1
    return frames


def read_trajectory(
    path: str | Path,
) -> list[tuple[list[str], NDArray[np.float64], dict[str, Any]]]:
    """Read every frame of a stream this module writes, plain or ``.xyz.gz``.

    Args:
        path: The file.

    Returns:
        One ``(symbols, coordinates of shape (N, 3), scalars)`` per frame. A scalar reads back as
        ``None``, ``bool``, ``int``, ``float`` or ``str``, in the order written. A scan stream
        (ADR-0020) reads as well: its comment line is ``key=value`` pairs too.

    Raises:
        ValueError: If a frame is truncated or malformed.
        OSError: If the file cannot be read.
    """
    target = Path(path)
    if target.suffix == ".gz":
        with gzip.open(target, "rt", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    else:
        lines = target.read_text(encoding="utf-8").splitlines()
    frames: list[tuple[list[str], NDArray[np.float64], dict[str, Any]]] = []
    at = 0
    while at < len(lines):
        count = int(lines[at])
        end = at + 2 + count
        if count < 1 or end > len(lines):
            raise ValueError(f"truncated or empty frame at line {at + 1}")
        scalars: dict[str, Any] = {}
        for item in lines[at + 1].split():
            key, separator, value = item.partition("=")
            if not separator:
                raise ValueError(f"malformed comment item {item!r} at line {at + 2}")
            scalars[key] = _parse(value)
        rows = [line.split() for line in lines[at + 2 : end]]
        symbols = [row[0] for row in rows]
        coordinates = np.array([[float(v) for v in row[1:4]] for row in rows], dtype=np.float64)
        if coordinates.shape != (count, 3):
            raise ValueError(f"malformed frame at line {at + 1}")
        frames.append((symbols, coordinates, scalars))
        at = end
    return frames
