"""CLI exit rules (OPR.0.6.0.6, items 7-10, replan R5). LEPS and monkeypatches only."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from test_cli import h3_args
from test_overlay import snapshot
from v060_guards import guard_home  # noqa: F401

from eta_tsopt import cli
from eta_tsopt.errors import CalculatorUnavailableError
from eta_tsopt.router.universal import UniversalTSRouter
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")


@pytest.mark.parametrize("kind", ["missing", "directory"])
def test_merge_needs_a_candidates_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str
) -> None:
    """(d): exit 2, one line, and nothing is written."""
    candidates = tmp_path / "c.json"
    if kind == "directory":
        candidates.mkdir()
    before = sorted(tmp_path.rglob("*"))
    args = ["learned", "merge", str(candidates), "--into", str(tmp_path / "learned.json")]
    assert cli.main([*args, "--accept", "all"]) == 2
    captured = capsys.readouterr()
    assert captured.err == f"learned merge: no such file: {candidates}\n"
    assert not captured.out
    assert sorted(tmp_path.rglob("*")) == before


def test_missing_xtb_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """(e): a factory without its binary is a bad invocation."""

    def factory() -> Any:
        raise CalculatorUnavailableError("xtb not found: provision it")

    monkeypatch.setitem(cli.CALCULATORS, "xtb", cli._Backend(factory, "GFN2-xTB"))
    args = h3_args(tmp_path)
    args[args.index("--calc") + 1] = "xtb"
    before = snapshot(Path(args[args.index("--guess") + 1]))
    assert cli.main(args) == 2
    captured = capsys.readouterr()
    assert captured.err == "route: xtb not found: provision it\n"
    assert not captured.out
    assert not (tmp_path / "o").exists()
    assert snapshot(Path(args[args.index("--guess") + 1])) == before


@pytest.mark.parametrize(
    ("match", "code", "suffix"),
    [(False, 1, " match=False"), (True, 0, " match=True"), ("unchecked", 0, "")],
)
def test_reaction_match_sets_exit_and_line(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    match: bool | str,
    code: int,
    suffix: str,
) -> None:
    """(f): only a ``False`` match fails the route; ``unchecked`` adds no field."""
    results: list[TSResult] = []
    original = UniversalTSRouter.route

    def record_route(self: UniversalTSRouter, *args: Any, **kwargs: Any) -> TSResult:
        results.append(original(self, *args, **kwargs))
        return results[-1]

    monkeypatch.setattr(UniversalTSRouter, "route", record_route)
    cli.main(h3_args(tmp_path))
    capsys.readouterr()
    real = results[0]
    irc = {**real.diagnostics["irc"], "irc_reaction_match": match}
    patched = real.model_copy(
        update={
            "converged": True,
            "irc_verified": True,
            "diagnostics": {**real.diagnostics, "irc": irc},
        }
    )
    monkeypatch.setattr(UniversalTSRouter, "route", lambda self, *a, **k: patched)

    second = tmp_path / "second"
    second.mkdir()
    assert cli.main(h3_args(second)) == code
    (line,) = capsys.readouterr().out.splitlines()
    pattern = r"ROUTE tier=\d converged=True irc=True grad=\d+ hess=\d+ learned=\S+" + suffix
    assert re.fullmatch(pattern, line), line
