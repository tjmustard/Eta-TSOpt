"""The second Phase G's placed fixtures (release-0.7.0 slice 33, item 1). No calculator."""

import json
import shutil
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import diff_reactant_product

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "research/cores/v0.7.0"
METAL = REPO / "tests/data/metal"
# rxn -> (charge, multiplicity, metal, the slice 29 / 30 relax directory).
PLACED = {
    "pt_oa_arh": (0, 1, "Pt", ROOT / "measure-r19/pt-arh/relax"),
    "ru_ins_ch3": (1, 1, "Ru", ROOT / "measure-r21/ru-ch3/relax"),
}
FILES = ("fixture.json", "p_key.xyz", "p_run.xyz", "r_key.xyz", "r_run.xyz")


def _tool(name: str) -> ModuleType:
    path = ROOT / "tools" / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def _fixture(rxn: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((METAL / rxn / "H/fixture.json").read_text())
    return document


def _xyz(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def test_placement_regenerates(tmp_path: Path) -> None:
    """The tool, run into ``tmp_path``, gives the committed fixtures byte for byte."""
    assert _tool("place_gate_fixtures").main(["--out", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(PLACED)
    for rxn in PLACED:
        placed = tmp_path / rxn / "H"
        assert sorted(p.name for p in placed.iterdir()) == list(FILES)
        for name in FILES:
            assert (placed / name).read_bytes() == (METAL / rxn / "H" / name).read_bytes()


def test_placed_state() -> None:
    """Charge and multiplicity are Pt 0/1 and Ru 1/1, and ``rxn`` names the directory."""
    for rxn, (charge, multiplicity, _, _) in PLACED.items():
        fixture = _fixture(rxn)
        assert (fixture["rxn"], fixture["sub"]) == (rxn, "H")
        assert (fixture["charge"], fixture["multiplicity"]) == (charge, multiplicity)
        assert fixture["multiplicity_reason"]


def test_expected_diff_from_relaxed() -> None:
    """``diff_reactant_product`` on the slice 29 / 30 relaxed ends is each declared diff."""
    for rxn, (_, _, metal, relax) in PLACED.items():
        symbols, r = _xyz(relax / "r_relaxed.xyz")
        symbols_p, p = _xyz(relax / "p_relaxed.xyz")
        assert symbols == symbols_p
        diff = diff_reactant_product(symbols, r.ravel(), p.ravel())
        found: dict[str, list[list[int]]] = {"forming": [], "breaking": []}
        for bond in diff.bonds:
            found[bond.action].append(sorted(bond.primitive.atoms))
            assert bond.key.endswith(f"@{metal}")
        assert {k: sorted(v) for k, v in found.items()} == _fixture(rxn)["expected_run_diff"]


def test_placement_refuses_mismatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """One changed byte in a measure fixture: exit 1, nothing written."""
    tool = _tool("place_gate_fixtures")
    reference = tmp_path / "reference"
    for _, _, measure, _, _ in tool.ITEMS.values():
        shutil.copytree(REPO / measure, reference / measure)
    target = reference / tool.ITEMS["ru_ins_ch3"][2] / "p_run.xyz"
    data = bytearray(target.read_bytes())
    data[-2] = ord("0") if data[-2] != ord("0") else ord("1")
    target.write_bytes(bytes(data))
    monkeypatch.setattr(tool, "REFERENCE_ROOT", reference)
    out = tmp_path / "out"
    assert tool.main(["--out", str(out)]) == 1
    assert not out.exists()
