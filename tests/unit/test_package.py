"""Packaging checks."""

import importlib.metadata
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

import eta_tsopt

ROOT = Path(__file__).resolve().parents[2]


def test_version_matches_metadata() -> None:
    """The module version equals the installed distribution version."""
    assert eta_tsopt.__version__ == "0.2.0" == importlib.metadata.version("eta-tsopt")


def test_wheel_ships_py_typed(tmp_path: Path) -> None:
    """The built wheel includes the typing marker."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not on PATH")
    subprocess.run(
        [uv, "build", "--wheel", "--out-dir", str(tmp_path)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        timeout=600,
    )
    (wheel,) = tmp_path.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert "eta_tsopt/py.typed" in archive.namelist()
