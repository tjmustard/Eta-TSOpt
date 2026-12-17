"""The relax-graph guard of band_guess (release-0.7.0 slice 44, C8). No calculator."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.types import EvalResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

TOOLS = Path(__file__).resolve().parents[2] / "research/cores/v0.7.0/tools"


def _tool(name: str) -> ModuleType:
    path = TOOLS / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _geom(*xs: float) -> np.ndarray:
    return np.array([[x, 0.0, 0.0] for x in xs])


def test_formed_n_p_is_caught() -> None:
    """A formed N-P bond is reported with its names; equal graphs give None."""
    tool = _tool("band_guess")
    found = tool.relax_graph_guard(["N", "P"], _geom(0.0, 3.0), _geom(0.0, 2.1))
    assert found == {
        "formed": [[0, 1]],
        "broken": [],
        "formed_names": ["N-P"],
        "broken_names": [],
    }
    assert tool.relax_graph_guard(["N", "P"], _geom(0.0, 2.1), _geom(0.0, 2.1)) is None


def test_broken_c_n_is_caught() -> None:
    """A broken C-N bond is reported."""
    tool = _tool("band_guess")
    found = tool.relax_graph_guard(["C", "N"], _geom(0.0, 1.4), _geom(0.0, 2.8))
    assert found is not None
    assert found["broken"] == [[0, 1]] and found["broken_names"] == ["C-N"]
    assert found["formed"] == []


def test_metal_carbon_ignored_and_metal_halide_caught() -> None:
    """A Pd-C slide is ignored; a Pd-Cl break is caught (C8 scope)."""
    tool = _tool("band_guess")
    # A Pd-C eta1 -> eta2 slide: Pd-C(1) stays, Pd-C(2) appears. Ignored.
    slide_before = np.array([[0.0, 0, 0], [2.0, 0, 0], [-5.0, 0, 0]])
    slide_after = np.array([[0.0, 0, 0], [2.0, 0, 0], [-2.2, 0, 0]])
    assert tool.relax_graph_guard(["Pd", "C", "C"], slide_before, slide_after) is None
    # A Pd-C break is ignored too.
    assert tool.relax_graph_guard(["Pd", "C"], _geom(0.0, 2.0), _geom(0.0, 3.5)) is None
    # A Pd-Cl break is caught.
    found = tool.relax_graph_guard(["Pd", "Cl"], _geom(0.0, 2.3), _geom(0.0, 3.6))
    assert found is not None and found["broken_names"] == ["Cl-Pd"]


class _Closer:
    """A minimiser stand-in whose result moves atom 1 of the reactant close to atom 0."""

    def __init__(self, *_: Any, **__: Any) -> None:
        pass

    def minimize(self, objective: Any, x0: Any) -> Any:
        x = np.array(x0, dtype=float).reshape(-1, 3)
        x[1, 0] = 2.1  # N-P closes
        return type(
            "R",
            (),
            {
                "x": x.ravel(),
                "converged": True,
                "n_grad_calls": 1,
                "diagnostics": {"stop_reason": "converged"},
            },
        )()


class _Boom:
    def evaluate(self, *_: Any, **__: Any) -> EvalResult:
        raise AssertionError("the band must not run")


def test_run_band_stops_before_the_band(tmp_path: Path) -> None:
    """A relax that closes N-P stops run_band: exit 1, no guess, no band call."""
    tool = _tool("band_guess")
    r, p = tmp_path / "r.xyz", tmp_path / "p.xyz"
    for path, x in ((r, 3.0), (p, 3.0)):
        path.write_text(f"2\n\nN 0 0 0\nP {x} 0 0\n")
    tool.GeodesicMinimizer = _Closer
    assert tool.run_band(r, p, _Boom(), 0, 1, tmp_path / "out") == 1
    band = json.loads((tmp_path / "out/band.json").read_text())
    assert band["failure"] == "relax_graph_changed"
    assert band["relax_graph_changed"]["r"]["formed_names"] == ["N-P"]
    assert band["relax_graph_changed"]["p"]["formed_names"] == ["N-P"]
    assert band["run_diff"] is None and band["n_grad_calls"] == 0
    assert not (tmp_path / "out/guess.xyz").exists()
