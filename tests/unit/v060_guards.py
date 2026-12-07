"""The v0.6.0 test guard: no test of this mission may touch the real home directory (F20)."""

from __future__ import annotations

import os
import pwd
from collections.abc import Iterator
from pathlib import Path

import pytest


def _state(path: Path) -> tuple[bool, float | None]:
    exists = path.exists()
    return exists, path.stat().st_mtime if exists else None


@pytest.fixture
def guard_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Point ``HOME`` at ``tmp_path/home`` and check the real ``~/.eta_tsopt`` is untouched."""
    watched = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".eta_tsopt"
    before = _state(watched)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    yield
    assert _state(watched) == before, "a test touched the real home's .eta_tsopt"
