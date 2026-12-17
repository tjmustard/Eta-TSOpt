"""The trajectory packer (release-0.7.0 slice 40, R32 C7): deterministic gzip, manifest, cap."""

import gzip
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

from eta_tsopt.traj import XYZTrajectoryRecorder, read_trajectory

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "research/cores/v0.7.0/tools/traj_pack.py"
SYMBOLS = ["H", "H", "H"]


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("traj_pack", TOOL)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(TOOL.read_text(), str(TOOL), "exec"), module.__dict__)
    return module


def _run(root: Path, frames: int = 5) -> Path:
    """A synthetic run: route and band streams, and the end points the packer leaves alone."""
    rng = np.random.default_rng(7)
    route = XYZTrajectoryRecorder(root / "route/traj", SYMBOLS)
    band = XYZTrajectoryRecorder(root / "band", SYMBOLS)
    for step in range(frames):
        route.frame("2_direct.prfo", rng.normal(size=(3, 3)), step=step, energy_eh=-0.5 * step)
        route.frame("scan.points", rng.normal(size=(3, 3)), step=step)
        band.frame("band/L0/band_final", rng.normal(size=(3, 3)), image=step, energy_eh=-1.0)
    band.frame("r.relax", rng.normal(size=(3, 3)), relax=0, step=1)
    for name in ("r_relaxed", "p_relaxed", "guess", "failing_image"):
        (root / "band" / f"{name}.xyz").write_text("1\nend\nH 0 0 0\n")
    (root / "route/result.json").write_text("{}\n")
    return root


def test_cap_constant() -> None:
    """The cap is the named constant, 4.0 MB."""
    assert _tool().TRAJ_RUN_CAP_MB == 4.0


def test_pack_is_deterministic(tmp_path: Path) -> None:
    """Two packs of one run give equal sha256s, an empty header name and a zero header time."""
    tool = _tool()
    a, b = _run(tmp_path / "a"), _run(tmp_path / "b")
    assert tool.main([str(a)]) == 0 and tool.main([str(b)]) == 0
    packed = sorted(p.relative_to(a).as_posix() for p in a.rglob("*.gz"))
    assert packed == [
        "band/band/L0/band_final.xyz.gz",
        "band/r.relax.xyz.gz",
        "route/traj/2_direct.prfo.xyz.gz",
        "route/traj/scan.points.xyz.gz",
    ]
    for name in packed:
        first, second = (a / name).read_bytes(), (b / name).read_bytes()
        assert hashlib.sha256(first).hexdigest() == hashlib.sha256(second).hexdigest()
        assert first[:2] == b"\x1f\x8b" and first[3] & 0x08 == 0  # no FNAME
        assert first[4:8] == b"\x00\x00\x00\x00"  # mtime 0
        print(f"PACK {name} sha256={hashlib.sha256(first).hexdigest()}")
    assert (a / "traj/MANIFEST.json").read_bytes() == (b / "traj/MANIFEST.json").read_bytes()
    # A run already packed packs again to the same bytes.
    before = {p: p.read_bytes() for p in a.rglob("*") if p.is_file()}
    assert tool.main([str(a)]) == 0
    assert {p: p.read_bytes() for p in a.rglob("*") if p.is_file()} == before


def test_pack_leaves_the_ends_and_removes_the_plain_files(tmp_path: Path) -> None:
    """The ends stay plain; every other trajectory is only its gzip; nothing else is touched."""
    run = _run(tmp_path / "run")
    assert _tool().main([str(run)]) == 0
    assert not list((run / "route/traj").glob("*.xyz"))
    left = sorted(p.name for p in (run / "band").rglob("*.xyz"))
    assert left == ["failing_image.xyz", "guess.xyz", "p_relaxed.xyz", "r_relaxed.xyz"]
    for name in ("r_relaxed", "p_relaxed", "guess", "failing_image"):
        assert (run / "band" / f"{name}.xyz").read_text() == "1\nend\nH 0 0 0\n"
    assert (run / "route/result.json").read_text() == "{}\n"
    plain = _run(tmp_path / "plain")
    frames = read_trajectory(plain / "band/band/L0/band_final.xyz")
    packed = read_trajectory(run / "band/band/L0/band_final.xyz.gz")
    assert [s for _, _, s in frames] == [s for _, _, s in packed]


def test_manifest_form(tmp_path: Path) -> None:
    """A sorted list of ``{path, frames, bytes, sha256}``, ``sort_keys``, ``indent=1``, newline."""
    run = _run(tmp_path / "run", frames=4)
    assert _tool().main([str(run)]) == 0
    text = (run / "traj/MANIFEST.json").read_text()
    manifest = json.loads(text)
    assert text == json.dumps(manifest, sort_keys=True, indent=1) + "\n"
    assert [m["path"] for m in manifest] == sorted(m["path"] for m in manifest)
    assert all(set(m) == {"path", "frames", "bytes", "sha256"} for m in manifest)
    by_path = {m["path"]: m for m in manifest}
    assert by_path["band/band/L0/band_final.xyz.gz"]["frames"] == 4
    assert by_path["band/r.relax.xyz.gz"]["frames"] == 1
    for entry in manifest:
        data = (run / entry["path"]).read_bytes()
        assert (entry["bytes"], entry["sha256"]) == (len(data), hashlib.sha256(data).hexdigest())
        assert not Path(entry["path"]).is_absolute() and str(tmp_path) not in text
    assert gzip.decompress((run / "route/traj/2_direct.prfo.xyz.gz").read_bytes()).startswith(
        b"3\n"
    )


def test_cap_stops_the_run_and_removes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A run over the cap exits 1 with ``TRAJ_CAP <run> <MB>`` and keeps every plain file."""
    tool = _tool()
    over, fine = _run(tmp_path / "over", frames=400), _run(tmp_path / "fine", frames=1)
    before = {p: p.read_bytes() for p in over.rglob("*") if p.is_file()}
    monkeypatch.setitem(tool.pack_run.__globals__, "TRAJ_RUN_CAP_MB", 0.005)
    assert tool.main([str(over)]) == 1
    line = capsys.readouterr().out.strip()
    assert line.startswith(f"TRAJ_CAP {over} ") and float(line.rsplit(" ", 1)[1]) > 0.005
    assert {p: p.read_bytes() for p in over.rglob("*") if p.is_file()} == before
    assert not (over / "traj").exists()
    # Another run on the same call is judged on its own.
    monkeypatch.setitem(tool.pack_run.__globals__, "TRAJ_RUN_CAP_MB", 0.005)
    assert tool.main([str(over), str(fine)]) == 1
    assert (fine / "traj/MANIFEST.json").is_file()
    assert (over / "route/traj/2_direct.prfo.xyz").is_file()
    shutil.rmtree(tmp_path / "over")
