"""The two core-tool fixes of release-0.7.0 slice 49 (R43). No GFN2, no network."""

import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest
from v060_guards import guard_home  # noqa: F401

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
# Built from parts: the release homescan (section 5.16) greps the source for a home path.
_HOME_U = b"/" + b"home/u/"


def _tool(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


check_cores = _tool(REPO / "tools" / "check_cores.py", "check_cores")
make_core_template = _tool(
    REPO / "research/cores/v0.7.0/tools/make_core_template.py", "make_core_template"
)


@pytest.fixture
def cores_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point check_cores at an empty temporary research/cores."""
    root = tmp_path / "cores"
    root.mkdir()
    monkeypatch.setattr(check_cores, "CORES_DIR", root)
    return root


def _dirty(root: Path, tmp_path: Path) -> list[str]:
    table = tmp_path / "table.json"
    table.write_text(json.dumps({"templates": []}), encoding="utf-8")
    return [Path(p).relative_to(root).as_posix() for p in check_cores._home_paths(table)]


def _clean_text_with_tilde_slash_bytes() -> bytes:
    """Return gzip bytes whose text is hex digits but whose compressed stream holds ``~/``."""
    for seed in range(4000):
        text = "".join(hashlib.sha256(f"{seed}-{k}".encode()).hexdigest() for k in range(40))
        data = gzip.compress(text.encode(), mtime=0)
        if b"~/" in data:
            return data
    raise AssertionError("no seed in range gives the bytes")  # pragma: no cover


def test_gz_with_home_text_is_flagged(cores_dir: Path, tmp_path: Path) -> None:
    """A .gz whose decompressed text holds /home/ is flagged."""
    (cores_dir / "a.xyz.gz").write_bytes(
        gzip.compress(b"1\nx " + _HOME_U + b"run\nH 0 0 0\n", mtime=0)
    )
    assert _dirty(cores_dir, tmp_path) == ["a.xyz.gz"]


def test_gz_with_tilde_slash_bytes_only_is_not_flagged(cores_dir: Path, tmp_path: Path) -> None:
    """A .gz with ~/ only in its compressed bytes is not flagged."""
    data = _clean_text_with_tilde_slash_bytes()
    assert b"~/" in data
    (cores_dir / "b.xyz.gz").write_bytes(data)
    assert check_cores._has_home_part(data.decode("utf-8", errors="replace"))  # the old reading
    assert _dirty(cores_dir, tmp_path) == []


def test_undecompressable_gz_is_flagged(cores_dir: Path, tmp_path: Path) -> None:
    """A .gz that does not decompress is reported, never skipped."""
    (cores_dir / "c.xyz.gz").write_bytes(b"this is not gzip")
    (cores_dir / "d.xyz.gz").write_bytes(gzip.compress(b"abc" * 100, mtime=0)[:-12])
    assert _dirty(cores_dir, tmp_path) == ["c.xyz.gz", "d.xyz.gz"]


def test_pycache_is_skipped_and_the_same_file_elsewhere_is_not(
    cores_dir: Path, tmp_path: Path
) -> None:
    """__pycache__ is skipped; the same file elsewhere is flagged."""
    (cores_dir / "tools" / "__pycache__").mkdir(parents=True)
    (cores_dir / "tools" / "__pycache__" / "m.pyc").write_bytes(b"\x00" + _HOME_U + b"x\x00")
    assert _dirty(cores_dir, tmp_path) == []
    (cores_dir / "tools" / "m.pyc").write_bytes(b"\x00" + _HOME_U + b"x\x00")
    assert _dirty(cores_dir, tmp_path) == ["tools/m.pyc"]


def _cycle(orders: list[list[int]], fits: list[float]):  # type: ignore[no-untyped-def]
    """Return a stub matcher that walks ``orders`` in a loop, reporting ``fits``."""

    def step(order):  # type: ignore[no-untyped-def]
        i = orders.index(list(order))
        return True, list(orders[(i + 1) % len(orders)]), fits[i]

    return step


def test_settle_fixed_point_returns_as_before() -> None:
    """A fixed point (or no match) returns as before."""

    def step(order):  # type: ignore[no-untyped-def]
        return True, list(order), 0.5

    assert make_core_template.settle([2, 0, 1], step) == [2, 0, 1]
    assert make_core_template.settle([2, 0, 1], lambda o: (False, [], float("nan"))) == [2, 0, 1]


def test_settle_two_cycle_with_equal_fits_returns_the_smaller_order() -> None:
    """An equal-fit 2-cycle returns the smaller order, from either start."""
    a, b = [0, 1, 16, 21, 25, 2, 6, 15, 12], [0, 1, 16, 21, 25, 2, 6, 12, 15]
    fits = [0.8148396991499929, 0.814839699149993]
    for start in (a, b):
        assert make_core_template.settle(start, _cycle([a, b], fits)) == b


def test_settle_cycle_not_through_the_start_uses_the_cycle_only() -> None:
    """The cycle is the orders from the repeated visit on, not the start."""
    a, b, c = [0, 1, 2], [0, 2, 1], [0, 3, 1]
    seq = {tuple(a): b, tuple(b): c, tuple(c): b}

    def step(order):  # type: ignore[no-untyped-def]
        return True, list(seq[tuple(order)]), 0.25

    assert make_core_template.settle(a, step) == min(b, c)


def test_settle_two_cycle_with_unequal_fits_raises() -> None:
    """A 2-cycle whose fits differ by 1e-6 is still an error."""
    a, b = [0, 1, 2], [0, 2, 1]
    with pytest.raises(ValueError, match="no fixed-point atom order"):
        make_core_template.settle(a, _cycle([a, b], [0.8, 0.8 + 1e-6]))


def test_settle_without_a_cycle_or_fixed_point_raises() -> None:
    """No fixed point and no cycle within REFINE_MAX is an error."""

    def step(order):  # type: ignore[no-untyped-def]
        return True, [*order[:-1], order[-1] + 1], 0.1

    with pytest.raises(ValueError, match="no fixed-point atom order"):
        make_core_template.settle([0, 1, 2], step)


def test_tie_constant_and_cap() -> None:
    """The tie tolerance is 1e-9 and the step cap is still 8."""
    assert make_core_template.TIE_RMSD_ANG == 1e-9
    assert make_core_template.REFINE_MAX == 8
