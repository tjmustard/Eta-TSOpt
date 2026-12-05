"""US-008: no module of eta_tsopt imports ase or uses fairchem's ase calculator."""

import ast
from pathlib import Path

import eta_tsopt

SOURCES = sorted(Path(eta_tsopt.__file__).parent.rglob("*.py"))


def _is_ase(name: object) -> bool:
    return isinstance(name, str) and (name == "ase" or name.startswith("ase."))


def ase_imports(source: str) -> list[int]:
    """Return the line numbers that import ase."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        names: list[object] = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [node.module]
        elif isinstance(node, ast.Call) and node.args:
            called = getattr(node.func, "attr", getattr(node.func, "id", None))
            if called == "import_module" and isinstance(node.args[0], ast.Constant):
                names = [node.args[0].value]
        if any(map(_is_ase, names)):
            lines.append(node.lineno)
    return lines


def test_the_scan_sees_the_sources():
    """The scan covers the calculators."""
    assert {"xtb_cli.py", "uma_runtime.py", "_fd.py"} <= {path.name for path in SOURCES}


def test_the_scan_detects_every_form():
    """Each forbidden form is caught, and look-alikes are not."""
    bad = (
        "import ase\n"
        "import ase.io\n"
        "from ase import Atoms\n"
        "from ase.units import Bohr\n"
        "importlib.import_module('ase.io')\n"
        "import_module('ase')\n"
    )
    assert ase_imports(bad) == [1, 2, 3, 4, 5, 6]
    assert ase_imports("import asent\nfrom .ase import x\nimport_module('asyncio')\n") == []


def test_no_ase_import():
    """No source file imports ase."""
    found = {str(p): ase_imports(p.read_text(encoding="utf-8")) for p in SOURCES}
    assert {path: lines for path, lines in found.items() if lines} == {}


def test_no_fairchem_ase_calculator():
    """No source file names fairchem's ase calculator."""
    assert [str(p) for p in SOURCES if "FAIRChemCalculator" in p.read_text("utf-8")] == []
