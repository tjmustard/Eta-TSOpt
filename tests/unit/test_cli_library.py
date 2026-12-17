"""Proof tests for the ``library`` CLI group (release-0.7.0 slice 02)."""

from __future__ import annotations

import json
import subprocess
from importlib import resources
from pathlib import Path

import pytest
from v060_guards import guard_home  # noqa: F401

import eta_tsopt
from eta_tsopt import cli

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

DA = Path(__file__).resolve().parents[1] / "data" / "diels_alder"
R, P = DA / "reactant.xyz", DA / "product_nearest.xyz"
INSPECT = ["library", "inspect", "--reactant", str(R), "--product", str(P)]


def _error_line(capsys: pytest.CaptureFixture[str], action: str) -> str:
    captured = capsys.readouterr()
    assert not captured.out
    assert "Traceback" not in captured.err
    assert captured.err.startswith(f"library {action}: ")
    assert captured.err.endswith("\n")
    assert captured.err.count("\n") == 1
    return captured.err


def _bad_motifs(tmp_path: Path) -> Path:
    """The shipped table with its first entry repeated."""
    source = resources.files("eta_tsopt.library") / "data" / "motif_priors.json"
    table = json.loads(source.read_text(encoding="utf-8"))
    table["entries"].append(table["entries"][0])
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(table), encoding="utf-8")
    return path


def test_library_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """0 on success, 1 on a finding, 2 with one stderr line on a bad argument or file."""
    assert cli.main(["library", "validate"]) == 0
    assert "VALIDATE counts organic=267" in capsys.readouterr().out
    assert cli.main(["library", "validate", "--categories"]) == 0
    assert "VALIDATE category " in capsys.readouterr().out

    assert cli.main(["library", "validate", "--motifs", str(_bad_motifs(tmp_path))]) == 1
    assert "VALIDATE finding motifs " in capsys.readouterr().out

    not_json = tmp_path / "not.json"
    not_json.write_text("{", encoding="utf-8")
    for path in (tmp_path / "missing.json", not_json):
        assert cli.main(["library", "validate", "--motifs", str(path)]) == 2
        _error_line(capsys, "validate")

    assert cli.main(INSPECT) == 0
    assert "PRIOR bond " in capsys.readouterr().out

    short = tmp_path / "short.xyz"
    short.write_text("1\n\nH 0.0 0.0 0.0\n", encoding="utf-8")
    missing = str(tmp_path / "missing.xyz")
    for extra in (
        ["--product", str(short)],
        ["--product", missing],
        ["--product", str(not_json)],
        ["--motifs", missing],
        ["--cores", str(not_json)],
        ["--motifs", str(_bad_motifs(tmp_path))],
        ["--delta-e-eh", "nan"],
        ["--delta-e-eh=-inf"],
    ):
        assert cli.main([*INSPECT, *extra]) == 2, extra
        _error_line(capsys, "inspect")


def test_library_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Neither action constructs a calculator or writes into the working directory."""

    def no_calculator() -> None:
        raise AssertionError("a calculator was constructed")

    for name in cli.CALCULATORS:
        monkeypatch.setitem(cli.CALCULATORS, name, cli._Backend(no_calculator, name))
    monkeypatch.setattr(cli, "LEPSCalculator", no_calculator)
    monkeypatch.setattr(cli, "XTBCliCalculator", no_calculator)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["library", "validate", "--categories"]) == 0
    assert cli.main([*INSPECT, "--delta-e-eh", "-0.05", "--max-level", "3"]) == 0
    assert not list(tmp_path.iterdir())
    capsys.readouterr()


def test_library_help(capsys: pytest.CaptureFixture[str]) -> None:
    """``--help`` lists the group, its two actions and the validate note."""
    assert cli.main(["--help"]) == 0
    assert "library" in capsys.readouterr().out
    assert cli.main(["library", "--help"]) == 0
    out = capsys.readouterr().out
    assert "validate" in out
    assert "inspect" in out
    assert cli.main(["library", "validate", "--help"]) == 0
    text = " ".join(capsys.readouterr().out.split())
    assert "validate reports the listed kinds; the loaders are the authority" in text


# --------------------------------------------------------------------------- sign-off
# Every call below writes at most a tmp_path copy.

ROW, SHA = "qitem-20261208000000-0123abcd", "1" * 40
SIGNED = ["--row", ROW, "--commit", SHA]


def _copy(directory: Path, name: str) -> tuple[Path, str]:
    """A copy of a shipped table and the id of its first row."""
    data = (resources.files("eta_tsopt.library") / "data" / name).read_bytes()
    path = directory / name
    path.write_bytes(data)
    document = json.loads(data)
    if "entries" in document:
        return path, document["entries"][0]["motif_key"]
    return path, document["templates"][0]["template_id"]


@pytest.mark.parametrize(
    ("command", "name", "kind"),
    [
        ("approve-motif", "motif_priors.json", "motif"),
        ("approve-template", "conserved_cores.json", "core"),
    ],
)
def test_signoff_cli_exits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str, name: str, kind: str
) -> None:
    """0 with the APPROVED line; 1 on a content refusal; 2 on a package path or a missing file."""
    table, key = _copy(tmp_path, name)
    run = ["library", command, str(table), key, *SIGNED]
    assert cli.main([*run, "--reviewer", "someone"]) == 1
    assert capsys.readouterr().out == "REFUSED bad_reviewer\n"
    assert cli.main(run) == 0
    assert capsys.readouterr().out == f"APPROVED {kind} {key} by=TJ row={ROW} commit={SHA}\n"
    assert cli.main(run) == 1
    assert capsys.readouterr().out == "REFUSED already_approved\n"

    # A bad row: were the path rule broken, this still could not write the real file.
    link = tmp_path / "link.json"
    link.symlink_to(Path(eta_tsopt.__file__).parent / "library" / "data" / name)
    unwritable = ["--row", "unwritable", "--commit", SHA]
    assert cli.main(["library", command, str(link), key, *unwritable]) == 2
    assert "package table" in _error_line(capsys, command)
    assert cli.main(["library", command, str(tmp_path / "missing.json"), key, *SIGNED]) == 2
    _error_line(capsys, command)
    assert cli.main(["library", command, str(table), key, "--row", ROW]) == 2
    assert "Traceback" not in capsys.readouterr().err


def test_signoff_cli_checkout_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--in-checkout`` is what lets a git checkout's package table be signed."""
    data = tmp_path / "src" / "eta_tsopt" / "library" / "data"
    data.mkdir(parents=True)
    table, key = _copy(data, "motif_priors.json")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    monkeypatch.setattr(eta_tsopt, "__file__", str(tmp_path / "src" / "eta_tsopt" / "__init__.py"))
    run = ["library", "approve-motif", str(table), key, *SIGNED]
    assert cli.main(run) == 2
    assert "package table" in _error_line(capsys, "approve-motif")
    assert cli.main([*run, "--in-checkout"]) == 0
    assert capsys.readouterr().out.startswith(f"APPROVED motif {key} by=TJ ")


def test_validate_list_approved(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """``APPROVED none`` on the shipped tables; one line once a copy is signed."""
    assert cli.main(["library", "validate", "--list-approved"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[-1] == "APPROVED none"
    assert out.count("APPROVED") == 1

    table, key = _copy(tmp_path, "motif_priors.json")
    assert cli.main(["library", "approve-motif", str(table), key, *SIGNED]) == 0
    capsys.readouterr()
    assert cli.main(["library", "validate", "--motifs", str(table), "--list-approved"]) == 0
    lines = [x for x in capsys.readouterr().out.splitlines() if x.startswith("APPROVED")]
    assert lines == [f"APPROVED motif {key} row={ROW} commit={SHA}"]
