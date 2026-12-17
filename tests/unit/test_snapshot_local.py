"""The local-only priors snapshot: one root, one resolver, skip or FAIL when absent (slice 28)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path
from types import ModuleType

import pytest
from snapshot_local import S, require_bytes
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import snapshots
from eta_tsopt.library.snapshots import (
    ENV,
    SnapshotAbsent,
    SnapshotMismatch,
    local_root,
    logical_name,
    require_snapshot,
    snapshot_file,
    snapshot_status,
)

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "src/eta_tsopt/library/data"
RU_TOOLS = REPO / "research/cores/v0.7.0/tools"
DA_ID = "diels_alder_c6_4plus2_v1"


def _load(name: str, path: Path) -> ModuleType:
    """Load a module by path without writing bytecode."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def test_root_rule(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The env var, else ``~/.hacf/ts-hacf/heldout``; the same rule as the Ru held-out."""
    heldout = _load("ru_heldout", RU_TOOLS / "ru_heldout.py")
    monkeypatch.setenv(ENV, str(tmp_path))
    assert local_root() == tmp_path == heldout.heldout_root()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for unset in ("", None):
        if unset is None:
            monkeypatch.delenv(ENV)
        else:
            monkeypatch.setenv(ENV, unset)
        expected = Path.home() / ".hacf/ts-hacf/heldout"
        assert local_root() == expected == heldout.heldout_root()
        assert expected.is_relative_to(tmp_path / "home")


def test_status_and_require(tmp_path: Path) -> None:
    """Absent, mismatched and matching bytes each give their own status and outcome."""
    sha = hashlib.sha256(b"x").hexdigest()
    assert snapshot_status(sha, tmp_path) == "ABSENT"
    with pytest.raises(SnapshotAbsent) as absent:
        require_snapshot(sha, tmp_path)
    file = snapshot_file(sha, tmp_path)
    assert file == tmp_path / "priors" / f"{sha}.json"
    file.parent.mkdir(parents=True)
    file.write_bytes(b"other")
    assert snapshot_status(sha, tmp_path) == "FAIL:sha256"
    with pytest.raises(SnapshotMismatch) as mismatch:
        require_snapshot(sha, tmp_path)
    file.write_bytes(b"x")
    assert snapshot_status(sha, tmp_path) == "ok"
    assert require_snapshot(sha, tmp_path) == file
    for error in (absent.value, mismatch.value):
        assert "<root>/priors/" in str(error) and "docs/LICENSING.md" in str(error)
        assert str(tmp_path) not in str(error) and "/home/" not in str(error)
    assert issubclass(SnapshotAbsent, FileNotFoundError)
    assert issubclass(SnapshotMismatch, ValueError)


def test_logical_name() -> None:
    """Every record keeps the name; no run file or shipped table changes."""
    name = f"research/priors/snapshots/{S}.json"
    assert logical_name(S) == name
    assert snapshots.LOGICAL_DIR == "research/priors/snapshots"
    runs = sorted((REPO / "research/cores/v0.7.0").glob("*/H/run.json"))
    assert len(runs) == 5
    for run in runs:
        assert json.loads(run.read_text(encoding="utf-8"))["snapshot"] == name
    table = json.loads((DATA / "conserved_cores.json").read_text(encoding="utf-8"))
    (template,) = [t for t in table["templates"] if t["template_id"] == DA_ID]
    (record,) = [r for r in map(json.loads, template["provenance"]) if r["scheme"] == "computed"]
    assert record["priors_sha256"] == S


def test_snapshot_not_tracked() -> None:
    """The file is not in the repository and its folder is ignored."""
    tracked = subprocess.run(
        ["git", "ls-files", "research/priors/snapshots"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert tracked == ""
    lines = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "/research/priors/snapshots/" in lines


def test_skip_vs_fail(tmp_path: Path) -> None:
    """Absent skips with the LICENSING reason; a mismatch fails, never skips."""
    with pytest.raises(pytest.skip.Exception) as skipped:
        require_bytes(S, tmp_path)
    assert "docs/LICENSING.md" in str(skipped.value) and "ETA_TSOPT_HELDOUT_DIR" in str(
        skipped.value
    )
    file = snapshot_file(S, tmp_path)
    file.parent.mkdir(parents=True)
    file.write_bytes(b"other bytes")
    with pytest.raises(pytest.fail.Exception):
        require_bytes(S, tmp_path)


def test_tools_fail_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """With the root empty, the release tools FAIL: absence is never ok."""
    monkeypatch.setenv(ENV, str(tmp_path))
    monkeypatch.chdir(REPO)
    cores = _load("check_cores", REPO / "tools/check_cores.py")
    code = cores.main(["check", "--table", str(DATA / "conserved_cores.json")])
    out = capsys.readouterr().out
    assert code == 1 and f"CORE {DA_ID} FAIL:no_snapshot" in out

    priors = _load("check_priors", REPO / "tools/check_priors.py")
    empty = tmp_path / "empty"
    empty.mkdir()
    code = priors.main(
        [
            "--table",
            str(DATA / "motif_priors.json"),
            "--sources",
            str(empty),
            "--mined",
            str(empty),
        ]
    )
    lines = capsys.readouterr().out.splitlines()
    assert code != 0
    assert any("computed_ts" in line and line.endswith("check=FAIL:no_snapshot") for line in lines)
