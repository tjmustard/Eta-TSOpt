"""Guards on TJ's sign-off tools (release-0.7.0 slice 04, F24a).

They detect a call, a CLI use or a hand-written record in tracked files; they cannot prevent one.
Only files that ``git ls-files`` names are read, and a tracked symlink is skipped.
"""

from __future__ import annotations

import ast
import re
import subprocess
from collections.abc import Iterator, Sequence
from pathlib import Path
from types import MappingProxyType
from typing import Final

import pytest
from v060_guards import guard_home  # noqa: F401

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

ROOT: Final = Path(__file__).resolve().parents[2]
SELF: Final = "tests/unit/test_approve_guards.py"
TOOLS: Final = "src/eta_tsopt/library/tools.py"
INIT: Final = "src/eta_tsopt/library/__init__.py"
CLI: Final = "src/eta_tsopt/cli.py"
TOOL_TESTS: Final = ("tests/unit/test_library_tools.py", "tests/unit/test_cli_library.py")

NAMES: Final = ("approve_motif", "approve_template")
COMMANDS: Final = ("approve-motif", "approve-template")
CHECKOUT_FUNCTIONS: Final = ("test_signoff_checkout_mode", "test_signoff_cli_checkout_mode")
RECORD_LITERAL: Final = re.compile(r"""["']scheme["']\s*:\s*["']approved["']""")
RECORD_LITERAL_EXEMPT: Final = (
    "src/eta_tsopt/library/schema.py",
    "src/eta_tsopt/library/cores.py",
    TOOLS,
    *TOOL_TESTS,
    SELF,
)
RECORD_LITERAL_PINS: Final = MappingProxyType(
    {
        "tests/unit/test_core_schema.py": 2,
        "tests/unit/test_motif_lookup.py": 1,
        "tests/unit/test_shipped_priors.py": 1,
    }
)


def _tracked() -> list[str]:
    found = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [name for name in found.stdout.split("\0") if name]


def _texts(root: Path, files: Sequence[str]) -> Iterator[tuple[str, str]]:
    """Yield each readable UTF-8 file's name and text."""
    for name in files:
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        try:
            yield name, path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue


def _name_offences(root: Path, files: Sequence[str]) -> list[str]:
    exempt = {TOOLS, INIT, CLI, *TOOL_TESTS, SELF}
    chosen = [f for f in files if f.endswith(".py") and f not in exempt]
    out = []
    for name, text in _texts(root, chosen):
        for node in ast.walk(ast.parse(text, filename=name)):
            if isinstance(node, ast.Name):
                found = node.id
            elif isinstance(node, ast.Attribute):
                found = node.attr
            elif isinstance(node, ast.alias):
                found = node.name.rsplit(".", 1)[-1]
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                found = node.value
            else:
                continue
            if found in NAMES:
                out.append(f"{name}:{node.lineno} {found}")
    return out


def _command_offences(root: Path, files: Sequence[str]) -> list[str]:
    exempt = {CLI, *TOOL_TESTS, SELF}
    chosen = [
        f
        for f in files
        if f not in exempt
        and not f.startswith(("docs/", "missions/", "spec/", "lore/"))
        and not f.endswith(".md")
    ]
    return [
        f"{name}:{number} {command}"
        for name, text in _texts(root, chosen)
        for number, line in enumerate(text.splitlines(), 1)
        for command in COMMANDS
        if command in line
    ]


def _record_offences(root: Path, files: Sequence[str]) -> list[str]:
    chosen = [f for f in files if f.endswith(".py") and f not in RECORD_LITERAL_EXEMPT]
    out = []
    for name, text in _texts(root, chosen):
        lines = [text.count("\n", 0, m.start()) + 1 for m in RECORD_LITERAL.finditer(text)]
        pinned = RECORD_LITERAL_PINS.get(name, 0)
        if len(lines) != pinned:
            where = ", ".join(map(str, lines))
            out.append(f"{name}: pinned {pinned}, found {len(lines)}, at lines [{where}]")
    return out


def _checkout_offences(root: Path, files: Sequence[str]) -> list[str]:
    out: list[str] = []

    def visit(name: str, node: ast.AST, allowed: bool) -> None:
        if isinstance(node, ast.FunctionDef):
            allowed = allowed or node.name in CHECKOUT_FUNCTIONS
        flag = (
            isinstance(node, ast.keyword)
            and node.arg == "in_checkout"
            and isinstance(node.value, ast.Constant)
            and node.value.value is True
        )
        option = (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and "--in-checkout" in node.value
        )
        if (flag or option) and not allowed:
            out.append(f"{name}:{getattr(node, 'lineno', 0)} checkout mode")
        for child in ast.iter_child_nodes(node):
            visit(name, child, allowed)

    for name, text in _texts(root, [f for f in files if f in TOOL_TESTS]):
        visit(name, ast.parse(text, filename=name), False)
    return out


def _plant(root: Path, name: str, text: str) -> list[str]:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return [name]


def test_guard_ast_all_tracked() -> None:
    """No tracked ``.py`` names a sign-off tool. Detection, not prevention."""
    files = _tracked()
    assert {TOOLS, INIT, CLI, *TOOL_TESTS} <= set(files)
    assert _name_offences(ROOT, files) == []


def test_guard_ast_self(tmp_path: Path) -> None:
    """A planted call, attribute, import or name string is reported with its file and line."""
    for index, text in enumerate(
        (
            "x = 1\napprove_motif(x)\n",
            "x = 1\ntools.approve_template(x)\n",
            "x = 1\nfrom a import approve_motif as ok\n",
            "x = 1\ngetattr(tools, 'approve_template')\n",
        )
    ):
        files = _plant(tmp_path, f"research/offender{index}.py", text)
        (found,) = _name_offences(tmp_path, files)
        assert found.startswith(f"research/offender{index}.py:2 ")


def test_guard_cli_strings() -> None:
    """No tracked file outside the docs trees names a sign-off subcommand.

    Detection, not prevention.
    """
    assert _command_offences(ROOT, _tracked()) == []


def test_guard_cli_strings_self(tmp_path: Path) -> None:
    """A planted shell call is reported with its file and line."""
    files = _plant(tmp_path, "tools/sign.sh", "#!/bin/sh\npython -m x library approve-motif\n")
    assert _command_offences(tmp_path, files) == ["tools/sign.sh:2 approve-motif"]


def test_guard_record_literals() -> None:
    """No tracked ``.py`` writes the record by hand, beyond the pinned fixtures.

    Detection, not prevention.
    """
    files = _tracked()
    assert set(RECORD_LITERAL_PINS) <= set(files)
    assert _record_offences(ROOT, files) == []


def test_guard_record_literals_self(tmp_path: Path) -> None:
    """A planted literal is reported; a pinned file passes only at its exact count."""
    line = 'r = {"scheme": "approved"}\n'
    pinned = "tests/unit/test_core_schema.py"
    files = _plant(tmp_path, pinned, line * 3)
    assert _record_offences(tmp_path, files) == [f"{pinned}: pinned 2, found 3, at lines [1, 2, 3]"]
    _plant(tmp_path, pinned, line * 2)
    assert _record_offences(tmp_path, files) == []
    _plant(tmp_path, pinned, line)
    assert _record_offences(tmp_path, files) == [f"{pinned}: pinned 2, found 1, at lines [1]"]
    files = _plant(tmp_path, "tools/forge.py", "x = 1\n" + line)
    assert _record_offences(tmp_path, files) == ["tools/forge.py: pinned 0, found 1, at lines [2]"]


def test_guard_checkout_flag() -> None:
    """The tool tests use the checkout mode only in their two checkout tests.

    Detection, not prevention.
    """
    files = _tracked()
    assert set(TOOL_TESTS) <= set(files)
    assert _checkout_offences(ROOT, files) == []


def test_guard_checkout_flag_self(tmp_path: Path) -> None:
    """The flag outside a checkout test is reported; inside one it is not."""
    text = (
        "def test_other():\n    f(in_checkout=True)\n    g(['--in-checkout'])\n"
        "def test_signoff_checkout_mode():\n    f(in_checkout=True)\n"
    )
    files = _plant(tmp_path, TOOL_TESTS[0], text)
    assert _checkout_offences(tmp_path, files) == [
        f"{TOOL_TESTS[0]}:2 checkout mode",
        f"{TOOL_TESTS[0]}:3 checkout mode",
    ]
