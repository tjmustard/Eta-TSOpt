"""The command line (OPR.0.6.0.4): ``route`` and ``learned``.

LEPS and the core surrogate only; every file lives under ``tmp_path``.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_overlay import candidate, candidates_file, load, snapshot
from test_router import irc_product
from v060_guards import guard_home  # noqa: F401

from eta_tsopt import cli
from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

H3 = (["H", "H", "H"], [-0.92, 0, 0, 0, 0, 0, 0.93, 0, 0])
ROUTE_LINE = (
    r"^ROUTE tier=3 converged=True irc=False grad=\d+ hess=\d+ "
    r"learned=(off|skipped:no_reactant_product)$"
)


def xyz(path: Path, symbols: Sequence[str], x: Any) -> str:
    """Write an XYZ file and return its name."""
    rows = np.asarray(x, dtype=float).reshape(-1, 3)
    lines = [str(len(symbols)), "test"]
    lines += [
        f"{s} {r[0]:.10f} {r[1]:.10f} {r[2]:.10f}" for s, r in zip(symbols, rows, strict=True)
    ]
    path.write_text("\n".join(lines) + "\n")
    return str(path)


def h3_args(tmp_path: Path, *extra: str) -> list[str]:
    """``route`` on LEPS H3 near its saddle."""
    guess = xyz(tmp_path / "h3.xyz", *H3)
    out = str(tmp_path / "o")
    return ["route", "--guess", guess, "--calc", "leps", "--charge", "0", "--mult", "2"] + [
        *extra,
        "--out",
        out,
    ]


def surrogate_args(tmp_path: Path, *extra: str) -> list[str]:
    """``route`` with reactant and product on the surrogate's six atoms."""
    guess = xyz(tmp_path / "g.xyz", surrogate.SYMBOLS, surrogate.saddle_start())
    reactant = xyz(tmp_path / "r.xyz", surrogate.SYMBOLS, surrogate.reactant())
    product = xyz(tmp_path / "p.xyz", surrogate.SYMBOLS, irc_product())
    return [
        "route",
        *("--guess", guess, "--reactant", reactant, "--product", product),
        *("--calc", "leps", "--charge", "0", "--mult", "1"),
        *("--irc-mode", "eigenvalues", "--no-cores", *extra),
        *("--out", str(tmp_path / "o")),
    ]


def spy_calls(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Record every LEPS evaluation."""
    calls: list[int] = []
    original = LEPSCalculator.evaluate

    def spy(self: LEPSCalculator, *args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(LEPSCalculator, "evaluate", spy)
    return calls


def surrogate_backend(monkeypatch: pytest.MonkeyPatch, theory: str = "LEPS") -> list[int]:
    """Put the slice 01 surrogate behind ``--calc leps``, without LEPS's atom count.

    Returns the record of its calls.
    """
    calls: list[int] = []

    class Spied(surrogate.CoreSurrogate):
        def evaluate(self, *args: Any, **kwargs: Any) -> Any:
            calls.append(1)
            return super().evaluate(*args, **kwargs)

    monkeypatch.setitem(cli.CALCULATORS, "leps", cli._Backend(Spied, theory))
    return calls


def test_route_leps_h3(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """(a): exit 0, a readable TS, a result that validates and the ``ROUTE`` line."""
    assert cli.main(h3_args(tmp_path, "--no-irc")) == 0
    (line,) = capsys.readouterr().out.splitlines()
    assert re.fullmatch(ROUTE_LINE, line), line
    out = tmp_path / "o"
    symbols, coordinates = cli._read_xyz(str(out / "ts.xyz"))
    assert symbols == H3[0] and len(coordinates) == 3
    comment = (out / "ts.xyz").read_text().splitlines()[1]
    assert re.fullmatch(r"tier=3 converged=True irc=False energy_ha=-\d+\.\d+", comment)
    document = json.loads((out / "result.json").read_text())
    if document["energy_ha"] is None:
        document["energy_ha"] = math.nan
    assert TSResult.model_validate(document).converged


def test_route_failure_exits_1(tmp_path: Path) -> None:
    """(b): a route out of budget exits 1."""
    args = h3_args(tmp_path, "--max-grad-calls", "1", "--active", "bond:0-1,bond:1-2", "--no-irc")
    # H2 with a distant H: the first stage fails, and the budget stops the next one.
    xyz(tmp_path / "h3.xyz", H3[0], [-0.742, 0, 0, 0, 0, 0, 3.0, 0, 0])
    assert cli.main(args) == 1
    assert (tmp_path / "o" / "result.json").is_file()


def test_nan_energy_is_null(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """(b): with every stage raising, the energy is NaN here and ``null`` in the file."""

    def broken(self: LEPSCalculator, *args: Any, **kwargs: Any) -> Any:
        raise CalculatorRunError("patched")

    monkeypatch.setattr(LEPSCalculator, "evaluate", broken)
    assert cli.main(h3_args(tmp_path)) == 1
    text = (tmp_path / "o" / "result.json").read_text()
    assert json.loads(text)["energy_ha"] is None and "NaN" not in text
    assert "energy_ha=nan" in (tmp_path / "o" / "ts.xyz").read_text()


@pytest.mark.parametrize(
    "case",
    [
        "unknown_flag",
        "no_charge",
        "missing_xyz",
        "bad_xyz",
        "short_xyz",
        "only_reactant",
        "only_product",
        "product_and_active",
        "elements",
        "atom_count",
        "leps_atoms",
        "active_syntax",
        "active_size",
        "active_empty",
        "active_range",
        "charge_mult",
        "budget_zero",
        "out_not_empty",
        "out_is_file",
        "out_no_parent",
    ],
)
def test_bad_arguments(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    case: str,
) -> None:
    """(c): exit 2, a message, no calculator call and no new ``--out``."""
    calls = spy_calls(monkeypatch)
    args = h3_args(tmp_path)
    guess = args[args.index("--guess") + 1]
    other = xyz(tmp_path / "other.xyz", ["H", "H", "He"], H3[1])
    four = xyz(tmp_path / "four.xyz", ["H"] * 4, [*H3[1], 2, 0, 0])
    out = tmp_path / "o"
    (tmp_path / "bad.xyz").write_text("3\nc\nH 0 0\nH 0 0 1\nH 0 0 2\n")
    (tmp_path / "short.xyz").write_text("3\nc\nH 0 0 0\n")

    def replace(flag: str, value: str) -> None:
        args[args.index(flag) + 1] = value

    if case == "unknown_flag":
        args += ["--theory", "x"]
    elif case == "no_charge":
        del args[args.index("--charge") : args.index("--charge") + 2]
    elif case == "missing_xyz":
        replace("--guess", str(tmp_path / "absent.xyz"))
    elif case in ("bad_xyz", "short_xyz"):
        replace("--guess", str(tmp_path / f"{case.split('_')[0]}.xyz"))
    elif case == "only_reactant":
        args += ["--reactant", guess]
    elif case == "only_product":
        args += ["--product", guess]
    elif case == "product_and_active":
        args += ["--reactant", guess, "--product", guess, "--active", "bond:0-1"]
    elif case == "elements":
        args += ["--reactant", other, "--product", guess]
    elif case == "atom_count":
        args += ["--reactant", guess, "--product", four]
    elif case == "leps_atoms":
        replace("--guess", four)
    elif case.startswith("active_"):
        value = {
            "syntax": "bond:0_1",
            "size": "angle:0-1",
            "empty": "bond:0-1,",
            "range": "bond:0-7",
        }
        args += ["--active", value[case.split("_")[1]]]
    elif case == "charge_mult":
        replace("--mult", "1")
    elif case == "budget_zero":
        args += ["--max-grad-calls", "0"]
    elif case == "out_not_empty":
        out.mkdir()
        (out / "keep").write_text("kept")
    elif case == "out_is_file":
        out.write_text("kept")
    elif case == "out_no_parent":
        out = tmp_path / "no" / "o"
        replace("--out", str(out))

    before = sorted(tmp_path.rglob("*"))
    assert cli.main(args) == 2
    captured = capsys.readouterr()
    assert captured.err and not captured.out and "Traceback" not in captured.err
    assert not calls
    assert sorted(tmp_path.rglob("*")) == before


def test_route_stages_into_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """(d): R and P on the surrogate stage into ``--out``."""
    surrogate_backend(monkeypatch)
    assert cli.main(surrogate_args(tmp_path)) == 0
    assert capsys.readouterr().out.rstrip().endswith("learned=staged:8 match=True")
    staged = load(tmp_path / "o" / "learned_candidates.json")["candidates"]
    assert len(staged) == 8 and staged[0]["provenance"]["theory"] == "LEPS"


def test_route_no_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """(d): ``--no-stage`` writes no candidates."""
    surrogate_backend(monkeypatch)
    assert cli.main(surrogate_args(tmp_path, "--no-stage")) == 0
    assert capsys.readouterr().out.rstrip().endswith("learned=off match=True")
    assert sorted(p.name for p in (tmp_path / "o").iterdir()) == ["result.json", "ts.xyz"]


def test_route_traj_writes_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--traj`` writes ``<out>/traj/``, names it in ``result.json``, and changes nothing else."""
    surrogate_backend(monkeypatch)
    assert cli.main(surrogate_args(tmp_path, "--no-stage", "--traj")) == 0
    line = capsys.readouterr().out.rstrip()
    out = tmp_path / "o"
    assert sorted(p.name for p in out.iterdir()) == ["result.json", "traj", "ts.xyz"]
    result = load(out / "result.json")
    traj = result["diagnostics"]["traj"]
    assert traj and all((out / "traj" / v["path"]).is_file() for v in traj.values())
    assert any(name.endswith(".prfo") for name in traj) and "2_direct.check_ts" in traj
    geometry = [c["geometry"] for c in result["diagnostics"]["checks"]]
    assert geometry and all(
        (out / "traj" / g["ts"]).is_file() for g in geometry if g["ts"] is not None
    )
    # The same route without the flag: the same line, and no ``traj`` anywhere.
    other = tmp_path / "plain"
    other.mkdir()
    surrogate_backend(monkeypatch)
    assert cli.main(surrogate_args(other, "--no-stage")) == 0
    assert capsys.readouterr().out.rstrip() == line
    assert "traj" not in load(other / "o" / "result.json")["diagnostics"]


def test_learned_review_and_merge(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """(e): review changes nothing; an unknown id refuses; ``all`` merges."""
    staging = candidates_file(tmp_path / "c.json", candidate("run:0:k"), candidate("run:1:k"))
    learned = tmp_path / "learned.json"
    before = snapshot(staging)
    assert cli.main(["learned", "review", str(staging)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines] == ["run:0:k", "run:1:k"]

    merge = ["learned", "merge", str(staging), "--into", str(learned), "--accept"]
    assert cli.main([*merge, "run:0:k,zz"]) == 1
    assert capsys.readouterr().out == "REFUSED zz unknown_id\n"
    assert snapshot(staging) == before and not learned.exists()

    assert cli.main([*merge, "all"]) == 0
    assert capsys.readouterr().out == "MERGED n=2 keys=1 remaining=0\n"
    assert cli.main(["learned", "review", str(staging), "--learned", str(learned)]) == 0


def test_learned_merge_skips_and_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """An unreadable table skips with 1; no ``--into`` and a package path are 2."""
    staging = candidates_file(tmp_path / "c.json", candidate())
    learned = tmp_path / "learned.json"
    learned.write_text("{not json")
    merge = ["learned", "merge", str(staging), "--accept", "all"]
    assert cli.main([*merge, "--into", str(learned)]) == 1
    assert capsys.readouterr().out == "SKIPPED unreadable\n"
    assert cli.main(merge) == 2
    inside = Path(cli.__file__).parent / "never.json"
    assert cli.main([*merge, "--into", str(inside)]) == 2
    assert "Traceback" not in capsys.readouterr().err
    assert not inside.exists()


def test_review_missing_learned(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """(g): one stderr line with the hint, no traceback; without ``--learned`` it passes."""
    staging = candidates_file(tmp_path / "c.json", candidate())
    missing = tmp_path / "absent.json"
    assert cli.main(["learned", "review", str(staging), "--learned", str(missing)]) == 2
    assert capsys.readouterr().err == (
        f"learned review: no such file: {missing} (omit --learned before the first merge)\n"
    )
    assert cli.main(["learned", "review", str(staging)]) == 0
    capsys.readouterr()
    assert cli.main(["learned", "review", str(missing)]) == 2
    assert capsys.readouterr().err == f"learned review: no such file: {missing}\n"


def test_path_theory_exits_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """(h): a path-bearing theory is refused before any call and ``--out`` is not made."""
    calls = surrogate_backend(monkeypatch, theory="/" + "home/someone/basis")
    assert cli.main(surrogate_args(tmp_path)) == 2
    assert not calls and not (tmp_path / "o").exists()


def test_module_help() -> None:
    """(f): ``python -m eta_tsopt route --help`` exits 0."""
    done = subprocess.run(
        [sys.executable, "-m", "eta_tsopt", "route", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0 and "--guess" in done.stdout


def test_route_only_stage_and_budget_pass_through(tmp_path: Path) -> None:
    """OPR.0.7.0.47: ``--only-stage`` and ``--max-grad-equiv`` reach the router."""
    assert cli.main(h3_args(tmp_path, "--only-stage", "3", "--max-grad-equiv", "5")) == 1
    document = json.loads((tmp_path / "o" / "result.json").read_text())
    assert document["diagnostics"]["stages"] == ["3"]
    assert document["diagnostics"]["budget_equiv"]["max_grad_equiv"] == 5
    assert document["diagnostics"]["budget_equiv"]["exhausted"] is True
    assert document["diagnostics"]["escalations"][0]["reason"] == "budget_exhausted"


def test_route_ineligible_only_stage_exits_1(tmp_path: Path) -> None:
    """A ``stage_not_eligible`` route does not succeed, so it exits 1."""
    assert cli.main(h3_args(tmp_path, "--only-stage", "2:projected")) == 1
    document = json.loads((tmp_path / "o" / "result.json").read_text())
    assert document["diagnostics"]["stages"] == []
    assert document["diagnostics"]["escalations"][0]["reason"] == "stage_not_eligible"
