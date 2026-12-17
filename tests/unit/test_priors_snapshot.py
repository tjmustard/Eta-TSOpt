"""The committed priors snapshots, ``route --priors`` and ``check_cores`` (OPR.0.7.0.6)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from snapshot_local import require_bytes
from v060_guards import guard_home  # noqa: F401

from eta_tsopt import cli
from eta_tsopt.library.schema import MotifTable
from eta_tsopt.library.snapshots import ENV, snapshot_file

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src" / "eta_tsopt" / "library" / "data"
DA_ID = "diels_alder_c6_4plus2_v1"
DA_RUN = Path("research/cores/v0.6.0") / DA_ID
FIRST = "688ac00e5762971873dd6f560ea0828aaaef0a15a3aecb0eb78b7eea8d4fa2ad"
SNAPSHOT = Path("research/priors/snapshots") / f"{FIRST}.json"
"""The logical name a record keeps; the bytes sit in a local-only root (``snapshot_file``)."""


def _snapshot_file() -> Path:
    """Return where the tool under test reads the snapshot (the tmp root of ``repo``)."""
    return snapshot_file(FIRST)


def _load_tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_cores", ROOT / "tools" / "check_cores.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_cores = _load_tool()


def _da_record() -> dict[str, Any]:
    table = json.loads((DATA / "conserved_cores.json").read_text())
    (template,) = [t for t in table["templates"] if t["template_id"] == DA_ID]
    (record,) = [
        r for r in (json.loads(p) for p in template["provenance"]) if r["scheme"] == "computed"
    ]
    return record


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Copy what the DA record names into ``tmp_path``, put the real snapshot in a tmp root.

    The tmp root is ``ETA_TSOPT_HELDOUT_DIR`` and the working directory is ``tmp_path``. Skips
    when the snapshot is absent from the local-only root.
    """
    real = require_bytes(FIRST)
    for name in (DA_RUN, Path("tests/data/diels_alder")):
        shutil.copytree(ROOT / name, tmp_path / name)
    root = tmp_path / "heldout"
    (root / "priors").mkdir(parents=True)
    shutil.copyfile(real, snapshot_file(FIRST, root))
    monkeypatch.setenv(ENV, str(root))
    # Only the DA template: the Pd templates name run directories this copy does not hold.
    shipped = json.loads((DATA / "conserved_cores.json").read_text(encoding="utf-8"))
    shipped["templates"] = [t for t in shipped["templates"] if t["template_id"] == DA_ID]
    (tmp_path / "table.json").write_text(json.dumps(shipped, indent=2) + "\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], dict[str, str]]]:
    """Replace ``subprocess.run`` with a recorder, so nothing is run."""
    seen: list[tuple[list[str], dict[str, str]]] = []

    def _run(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        seen.append((command, kwargs["env"]))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(check_cores.subprocess, "run", _run)
    return seen


def _main(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str]:
    code = check_cores.main(list(argv))
    return code, capsys.readouterr().out


def _check(capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    return _main(capsys, "check", "--table", "table.json")


def _rerun(capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    return _main(capsys, "rerun", "--table", "table.json", "--work", "work")


SHIPPED = (DATA / "motif_priors.json").relative_to(ROOT).as_posix()


def _write_command(extra: list[str]) -> list[str]:
    """Give the DA record of ``table.json`` the priors items ``extra``; return its command."""
    table = json.loads(Path("table.json").read_text())
    record = _da_record()
    record["command"][4:4] = extra
    table["templates"][0]["provenance"] = [json.dumps(record, sort_keys=True)]
    Path("table.json").write_text(json.dumps(table))
    return record["command"]


def _copy_shipped() -> None:
    """Put the shipped table at its repository path under the working directory."""
    Path(SHIPPED).parent.mkdir(parents=True)
    shutil.copyfile(DATA / "motif_priors.json", SHIPPED)


def _expected(command: list[str], work: Path) -> list[str]:
    """The recorded command with this interpreter and the work directory for ``--out``."""
    expected = [sys.executable, *command[1:]]
    expected[expected.index("--out") + 1] = str(work.resolve() / DA_ID)
    return expected


def test_snapshot_first_is_da_table() -> None:
    """The local-only snapshot hashes to its name, which the DA record names."""
    assert hashlib.sha256(require_bytes(FIRST).read_bytes()).hexdigest() == SNAPSHOT.stem
    assert _da_record()["priors_sha256"] == SNAPSHOT.stem


def test_snapshot_missing_fails(
    repo: Path, calls: list[Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """Without the snapshot ``check`` and ``rerun`` fail, and nothing runs."""
    _snapshot_file().unlink()
    code, out = _check(capsys)
    assert code == 1 and f"CORE {DA_ID} FAIL:no_snapshot" in out
    code, out = _rerun(capsys)
    assert code == 1 and f"RERUN {DA_ID} priors=missing" in out and "FAIL:no_snapshot" in out
    assert calls == [] and not (repo / "work" / DA_ID).exists()


def test_snapshot_sha_mismatch_fails(
    repo: Path, calls: list[Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """A snapshot with changed bytes fails in both, and nothing runs."""
    _snapshot_file().write_bytes(_snapshot_file().read_bytes() + b"\n")
    code, out = _check(capsys)
    assert code == 1 and f"CORE {DA_ID} FAIL:snapshot_sha" in out
    code, out = _rerun(capsys)
    assert code == 1 and f"RERUN {DA_ID} priors=mismatch" in out and "FAIL:snapshot_sha" in out
    assert calls == [] and not (repo / "work" / DA_ID).exists()


def test_rerun_inserts_priors(
    repo: Path, calls: list[Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """``--priors <snapshot>`` goes before ``--out``, once."""
    command = _da_record()["command"]
    assert "--priors" not in command
    _, out = _rerun(capsys)
    assert f"RERUN {DA_ID} priors=same" in out
    inserted = _expected(command, repo / "work")
    at = inserted.index("--out")
    inserted[at:at] = ["--priors", str(_snapshot_file())]
    assert calls[-1][0] == inserted

    _write_command(["--priors", SNAPSHOT.as_posix()])
    _rerun(capsys)
    assert calls[-1][0] == inserted


@pytest.mark.parametrize(
    "extra",
    [
        ["--priors", SHIPPED],
        [f"--priors={SHIPPED}"],
        ["--pri", SHIPPED],
        [f"--pri={SHIPPED}"],
        ["--priors", SHIPPED, f"--priors={SHIPPED}"],
    ],
)
def test_rerun_replaces_other_priors(
    repo: Path, extra: list[str], calls: list[Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """A path the record names is never read: only the snapshot is passed."""
    _write_command(extra)
    _, out = _rerun(capsys)
    assert f"RERUN {DA_ID} priors=same" in out
    expected = _expected(_da_record()["command"], repo / "work")
    at = expected.index("--out")
    expected[at:at] = ["--priors", str(_snapshot_file())]
    assert calls[-1][0] == expected


@pytest.mark.parametrize(
    ("extra", "reason"),
    [
        (["--priors", SHIPPED], "priors_path"),
        ([f"--priors={SHIPPED}"], "priors_path"),
        (["--pri", SHIPPED], "priors_path"),
        (["--pri", SNAPSHOT.as_posix()], "priors_path"),
        (["--priors", f"./{SNAPSHOT.as_posix()}"], "priors_path"),
        (["--priors", SNAPSHOT.as_posix(), "--priors", SHIPPED], "priors_path"),
        (["--priors"], "priors_path"),  # final, with no value
        (["--priors", "absent.json"], "no_snapshot"),
        (["--priors", SNAPSHOT.as_posix()], None),
        ([f"--priors={SNAPSHOT.as_posix()}"], None),
        ([], "priors_path"),
        (["--priors", f"research/priors/snapshots/{'0' * 64}.json"], "no_snapshot"),
    ],
)
def test_derive_priors_path(
    repo: Path,
    extra: list[str],
    reason: str | None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """``derive`` takes no priors path other than the run's own snapshot."""
    monkeypatch.setattr(check_cores, "_xtb_version", lambda: "0.0.0")
    _copy_shipped()
    spec = json.loads((DA_RUN / "template.json").read_text())
    at = len(spec["command"]) if extra == ["--priors"] else 4
    spec["command"][at:at] = extra
    Path("template.json").write_text(json.dumps(spec))
    # The shipped table's snapshot exists, so no case is refused only for lacking it.
    _write_current_snapshot()
    code, out = _main(capsys, "derive", "--template", "template.json", "--run", str(DA_RUN))
    if reason is None:
        assert code == 0, out
        assert json.loads(json.loads(out)["provenance"][0])["priors_sha256"] == FIRST
    else:
        assert code == 1 and out.strip() == f"DERIVE {DA_ID} FAIL:{reason}"


def _write_current_snapshot() -> tuple[str, Path]:
    """Snapshot the shipped table as it is now in the temp repo; return its sha and path."""
    sha = check_cores._priors_sha256()
    path = snapshot_file(sha)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((DATA / "motif_priors.json").read_bytes())
    return sha, path


def test_derive_refuses_token_free(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A token-free command derives nothing, even with the shipped table's snapshot."""
    monkeypatch.setattr(check_cores, "_xtb_version", lambda: "0.0.0")
    _write_current_snapshot()
    template = str(DA_RUN / "template.json")
    code, out = _main(capsys, "derive", "--template", template, "--run", str(DA_RUN))
    assert code == 1 and out.strip() == f"DERIVE {DA_ID} FAIL:priors_path"

    spec = json.loads(Path(template).read_text())
    spec["command"][4:4] = ["--priors", SNAPSHOT.as_posix()]
    Path("template.json").write_text(json.dumps(spec))
    code, out = _main(capsys, "derive", "--template", "template.json", "--run", str(DA_RUN))
    assert code == 0, out
    assert json.loads(json.loads(out)["provenance"][0])["priors_sha256"] == FIRST


@pytest.mark.parametrize(
    ("extra", "line"),
    [
        (["--priors", SHIPPED], "FAIL:priors_path"),
        ([f"--priors={SHIPPED}"], "FAIL:priors_path"),
        (["--pri", SHIPPED], "FAIL:priors_path"),
        (["--pri", SNAPSHOT.as_posix()], "FAIL:priors_path"),
        (["--priors", SNAPSHOT.as_posix()], "ok"),
        ([], "ok"),
        ([f"--priors=./{SNAPSHOT.as_posix()}"], "FAIL:priors_path"),
        (["--priors", f"./{SNAPSHOT.as_posix()}"], "FAIL:priors_path"),
        (["--priors={abs}"], "FAIL:priors_path"),
        (["--priors", "{abs}"], "FAIL:home_path"),
    ],
)
def test_check_priors_path(
    repo: Path, extra: list[str], line: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """``check`` fails a record whose command names another priors path."""
    _write_command([item.replace("{abs}", str(repo / SNAPSHOT)) for item in extra])
    code, out = _check(capsys)
    assert f"CORE {DA_ID} {line}" in out
    assert code == (0 if line == "ok" else 1)


def test_rerun_env_keeps_xtb(
    repo: Path,
    calls: list[Any],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The caller's xtb setting survives; the record's env goes on top."""
    monkeypatch.setenv("ETA_TSOPT_XTB", "callers-xtb")
    monkeypatch.setenv("OMP_NUM_THREADS", "8")
    _rerun(capsys)
    ((command, env),) = calls
    assert env["ETA_TSOPT_XTB"] == "callers-xtb"
    assert env["OMP_NUM_THREADS"] == "1"
    expected = _expected(_da_record()["command"], repo / "work")
    at = expected.index("--out")
    expected[at:at] = ["--priors", str(_snapshot_file())]
    assert command == expected


def test_shipped_table_write_does_not_stale(
    repo: Path,
    calls: list[Any],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A changed shipped table changes nothing for a record that has its snapshot."""
    changed = repo / "package" / "data" / "motif_priors.json"
    changed.parent.mkdir(parents=True)
    changed.write_bytes((DATA / "motif_priors.json").read_bytes() + b"\n")
    monkeypatch.setattr(check_cores.resources, "files", lambda _: repo / "package")
    assert check_cores._priors_sha256() != FIRST
    code, out = _check(capsys)
    assert code == 0 and f"CORE {DA_ID} ok" in out
    _, out = _rerun(capsys)
    assert f"RERUN {DA_ID} priors=same" in out and len(calls) == 1


def _with_out(command: list[str], items: list[str], appended: list[str]) -> list[str]:
    """Return the command with ``--out <dir>`` replaced by ``items``, then ``appended``."""
    at = command.index("--out")
    return [*command[:at], *items, *command[at + 2 :], *appended]


def _write_out(items: list[str], appended: list[str]) -> None:
    """Edit the out tokens of the DA record of ``table.json``."""
    table = json.loads(Path("table.json").read_text())
    record = _da_record()
    record["command"] = _with_out(record["command"], items, appended)
    table["templates"][0]["provenance"] = [json.dumps(record, sort_keys=True)]
    Path("table.json").write_text(json.dumps(table))


D = DA_RUN.as_posix()
OWN = ["--out", D]


@pytest.mark.parametrize(
    ("items", "appended", "passes"),
    [
        (["--ou", D], [], False),
        (["--o", D], [], False),
        (["--out", f"./{D}"], [], False),
        (["--out", "elsewhere"], [], False),
        (OWN, ["--ou", "elsewhere"], False),
        (OWN, ["--out=elsewhere"], False),
        ([], [], False),
        ([f"--out={D}"], [], True),
    ],
)
def test_derive_out_path(
    repo: Path,
    items: list[str],
    appended: list[str],
    passes: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """``derive`` takes only a command whose out tokens all name the run directory."""
    monkeypatch.setattr(check_cores, "_xtb_version", lambda: "0.0.0")
    spec = json.loads((DA_RUN / "template.json").read_text())
    spec["command"][4:4] = ["--priors", SNAPSHOT.as_posix()]
    spec["command"] = _with_out(spec["command"], items, appended)
    Path("template.json").write_text(json.dumps(spec))
    code, out = _main(capsys, "derive", "--template", "template.json", "--run", D)
    if passes:
        assert code == 0, out
    else:
        assert code == 1 and out.strip() == f"DERIVE {DA_ID} FAIL:out_path"


@pytest.mark.parametrize(
    ("items", "appended", "line"),
    [
        (OWN, ["--ou", "elsewhere"], "FAIL:out_path"),
        (OWN, ["--o", "elsewhere"], "FAIL:out_path"),
        (OWN, ["--out=elsewhere"], "FAIL:out_path"),
        (["--out", "elsewhere"], [], "FAIL:out_path"),
        ([], [], "FAIL:out_path"),
        (OWN, [], "ok"),
        ([f"--out={D}"], [], "ok"),
    ],
)
def test_check_out_path(
    repo: Path,
    items: list[str],
    appended: list[str],
    line: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """``check`` fails a record with an out token that names another directory."""
    _write_out(items, appended)
    code, out = _check(capsys)
    assert f"CORE {DA_ID} {line}" in out
    assert code == (0 if line == "ok" else 1)


@pytest.mark.parametrize(
    ("items", "appended"),
    [
        (OWN, ["--ou", "elsewhere"]),
        (OWN, ["--o", "elsewhere"]),
        (OWN, ["--out=elsewhere"]),
        ([f"--out={D}"], []),
    ],
)
def test_rerun_out_tokens(
    repo: Path,
    items: list[str],
    appended: list[str],
    calls: list[Any],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A rerun passes one ``--out``, the work directory, whatever the record names."""
    _write_out(items, appended)
    _, out = _rerun(capsys)
    assert f"RERUN {DA_ID} priors=same" in out
    expected = _expected(_da_record()["command"], repo / "work")
    at = expected.index("--out")
    expected[at:at] = ["--priors", str(_snapshot_file())]
    ((command, _),) = calls
    assert command == expected
    assert [item for item in command if item.startswith("--o")] == ["--out"]
    assert command[command.index("--out") + 1] == str(repo.resolve() / "work" / DA_ID)
    assert not any("elsewhere" in item for item in command)


@pytest.mark.parametrize("appended", [[], ["--out"]])
def test_rerun_out_command(
    repo: Path, appended: list[str], calls: list[Any], capsys: pytest.CaptureFixture[str]
) -> None:
    """With no out token that has a value, nothing runs."""
    _write_out([], appended)
    code, out = _rerun(capsys)
    assert code == 1 and f"RERUN {DA_ID} " in out and "FAIL:command" in out
    assert calls == []


class _Router:
    """Record the ``priors`` argument, then stop the search."""

    seen: list[MotifTable | None] = []

    def __init__(self, **kwargs: Any) -> None:
        self.seen.append(kwargs["priors"])

    def route(self, *args: Any, **kwargs: Any) -> None:
        raise ValueError("stop here")


def test_route_priors_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--priors`` reaches the router; a bad file exits 2 with one line."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "UniversalTSRouter", _Router)
    monkeypatch.setattr(_Router, "seen", [])
    Path("guess.xyz").write_text("3\nh3\nH 0 0 0\nH 0.9 0 0\nH 1.8 0 0\n")
    argv = ["route", "--guess", "guess.xyz", "--calc", "leps", "--charge", "0", "--mult", "2"]
    argv += ["--out", "out"]
    shutil.copyfile(require_bytes(FIRST), "table.json")

    assert cli.main([*argv, "--priors", "table.json"]) == 2  # the fake router stops it
    assert cli.main(argv) == 2
    assert _Router.seen == [MotifTable.load("table.json"), None]
    capsys.readouterr()

    Path("broken.json").write_text("{")
    Path("invalid.json").write_text(
        '{"schema": "eta_tsopt.motif_priors/1", "entries": [{}], "gaps": []}'
    )
    for bad in ("absent.json", "broken.json", "invalid.json"):
        assert cli.main([*argv, "--priors", bad]) == 2
        (line,) = capsys.readouterr().err.splitlines()
        assert line.startswith(f"route: cannot read priors table {bad}: ")
    assert len(_Router.seen) == 2 and not Path("out").exists()
