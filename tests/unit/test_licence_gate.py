"""Tests for tools/licence_gate.py with synthetic *.dist-info folders.

from Eta-RxnCat tests/unit/tools/test_licence_gate.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: profiles base/dev, eta-tsopt config table, pathspec exemption cases
"""  # noqa: E501

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).parents[2]
GATE = REPO / "tools" / "licence_gate.py"
NVIDIA_RULE: dict[str, Any] = {
    "prefix": "nvidia-",
    "licences": ["LicenseRef-Proprietary", "LicenseRef-NVIDIA-Proprietary"],
    "profiles": ["dev"],
    "reason": "r",
    "decision": "d",
}


def toml_value(value: Any) -> str:
    """Render a str, list of str or flat table of str as TOML."""
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    raise TypeError(value)


def write_config(tmp_path: Path, exempt: list[dict[str, Any]], nvidia: bool = False) -> Path:
    """Write a config with the repo's allow-list and maps, ``exempt`` and an optional rule."""
    gate = repo_gate_table()
    lines = ["[tool.eta-tsopt.licence-gate]"]
    lines += [f"{k} = {toml_value(gate[k])}" for k in ("allowed", "allowed-exceptions")]
    for table in ("classifiers", "names", "labels"):
        lines.append(f"[tool.eta-tsopt.licence-gate.{table}]")
        lines += [f"{json.dumps(k)} = {json.dumps(v)}" for k, v in gate.get(table, {}).items()]
    if nvidia:
        lines.append("[tool.eta-tsopt.licence-gate.nvidia-rule]")
        lines += [f"{k} = {toml_value(v)}" for k, v in NVIDIA_RULE.items()]
    for entry in exempt:
        lines.append("[[tool.eta-tsopt.licence-gate.exempt]]")
        lines += [f"{k} = {toml_value(v)}" for k, v in entry.items()]
    path = tmp_path / "pyproject.toml"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def dist(
    site: Path,
    name: str,
    version: str = "1.0",
    expression: str | None = None,
    classifiers: tuple[str, ...] = (),
    license_field: str | None = None,
) -> None:
    """Create ``<site>/<name>-<version>.dist-info/METADATA`` with the given licence metadata."""
    folder = site / f"{name.replace('-', '_')}-{version}.dist-info"
    folder.mkdir(parents=True)
    lines = ["Metadata-Version: 2.4", f"Name: {name}", f"Version: {version}"]
    if expression is not None:
        lines.append(f"License-Expression: {expression}")
    lines += [f"Classifier: {c}" for c in classifiers]
    if license_field is not None:
        body = license_field.replace("\n", "\n        ")  # RFC 822 continuation lines
        lines.append(f"License: {body}")
    (folder / "METADATA").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gate(
    tmp_path: Path,
    profile: str = "base",
    exempt: list[dict[str, Any]] | None = None,
    nvidia: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run the gate over ``tmp_path / "site"`` with a test config."""
    config = write_config(tmp_path, exempt or [], nvidia)
    return subprocess.run(
        [
            sys.executable,
            "-I",
            str(GATE),
            "--profile",
            profile,
            "--path",
            str(tmp_path / "site"),
            "--config",
            str(config),
        ],
        capture_output=True,
        text=True,
    )


def fails(result: subprocess.CompletedProcess[str]) -> list[str]:
    """Return the FAIL lines of a gate run."""
    return [line for line in result.stdout.splitlines() if line.startswith("FAIL ")]


LGPL_FULL_TEXT = (
    "GNU LESSER GENERAL PUBLIC LICENSE\nVersion 2.1, February 1999\n\n"
    "BECAUSE THE LIBRARY IS LICENSED FREE OF CHARGE, THERE IS NO WARRANTY FOR THE LIBRARY,\n"
    "TO THE EXTENT PERMITTED BY APPLICABLE LAW. MIT BSD Apache ISC PSF"
)


@pytest.mark.parametrize(
    ("kwargs", "passes"),
    [
        ({"license_field": LGPL_FULL_TEXT}, False),
        ({"expression": "MPL-2.0 AND MIT"}, False),
        ({"expression": "MPL-2.0 AND (Apache-2.0 OR MIT)"}, False),
        ({"expression": "Apache-2.0 OR BSD-2-Clause"}, True),
        ({"expression": "BSD-2-Clause AND Apache-2.0 WITH LLVM-exception"}, True),
        ({"expression": "GPL-2.0 WITH LLVM-exception"}, False),
        ({"expression": "MIT AND (BSD-3-Clause"}, False),
        ({"classifiers": ("License :: OSI Approved :: MIT License",)}, True),
        (
            {"classifiers": ("License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)",)},
            False,
        ),
        ({"license_field": "UNKNOWN"}, False),
        ({"license_field": "MIT License\n\nCopyright (c) 2020 Someone"}, False),
        ({"expression": "BSL-1.0"}, True),
        ({"expression": "Apache-2.0 AND BSL-1.0 AND MIT"}, True),
        ({"expression": "LicenseRef-Unknown-1"}, False),
        ({"expression": "BSL-1.0 AND GPL-3.0-only"}, False),
        ({"expression": "MIT"}, True),
        ({"expression": "LGPL-3.0-only"}, False),
        ({"license_field": "Not GPL, see LICENSE"}, False),
        ({"expression": "MIT OR GPL-3.0-only"}, True),
        ({"expression": "MIT AND GPL-3.0-only"}, False),
        ({"expression": "Apache-2.0 WITH LLVM-exception"}, True),
    ],
    ids=[
        "full-text-lgpl-with-PERMITTED",
        "mpl-and-mit",
        "mpl-and-apache-or-mit",
        "apache-or-bsd2",
        "bsd2-and-apache-with-llvm",
        "gpl-with-llvm",
        "spdx-parse-error",
        "classifier-mit",
        "classifier-mpl",
        "field-unknown",
        "field-multiline-mit",
        "bsl-1.0",
        "apache-and-bsl-and-mit",
        "licenseref-unknown",
        "bsl-and-gpl3",
        "mit-expression",
        "lgpl-3.0-only",
        "field-gpl-substring",
        "mit-or-gpl3",
        "mit-and-gpl3",
        "apache-with-llvm",
    ],
)
def test_verdicts(tmp_path: Path, kwargs: dict[str, Any], passes: bool) -> None:
    """Each licence form gets the exact verdict: no substring or partial matching."""
    dist(tmp_path / "site", "pkg", **kwargs)
    result = gate(tmp_path)
    assert (result.returncode == 0) is passes, result.stdout
    assert (fails(result) == []) is passes
    if not passes:
        assert fails(result)[0].startswith("FAIL pkg:1.0 ")


def test_pinned_exemption_wrong_version(tmp_path: Path) -> None:
    """An exemption for pkg:1.0 does not cover pkg 1.1, and it is reported as stale."""
    dist(tmp_path / "site", "pkg", "1.1", license_field="UNKNOWN")
    exempt = [
        {
            "package": "pkg",
            "version": "1.0",
            "profiles": ["base"],
            "licence": "l",
            "pulled-in-by": "p",
            "reason": "r",
            "decision": "d",
        }
    ]
    result = gate(tmp_path, exempt=exempt)
    assert result.returncode == 1
    assert fails(result) == [
        "FAIL pkg:1.1 [license-field] UNKNOWN",
        "FAIL pkg:1.0 [stale exemption] not installed at this version or not failing (d)",
    ]


def test_exact_exemption_passes(tmp_path: Path) -> None:
    """An exemption pinned to the installed version covers the package."""
    dist(tmp_path / "site", "pkg", "1.1", license_field="UNKNOWN")
    exempt = [
        {
            "package": "pkg",
            "version": "1.1",
            "profiles": ["base"],
            "licence": "l",
            "pulled-in-by": "p",
            "reason": "r",
            "decision": "d",
        }
    ]
    result = gate(tmp_path, exempt=exempt)
    assert result.returncode == 0, result.stdout


def test_stale_exemption_for_absent_package(tmp_path: Path) -> None:
    """An exemption naming a package that is not installed fails as stale."""
    dist(tmp_path / "site", "ok", expression="MIT")
    exempt = [
        {
            "package": "gone",
            "version": "2.0",
            "profiles": ["base"],
            "licence": "l",
            "pulled-in-by": "p",
            "reason": "r",
            "decision": "d",
        }
    ]
    result = gate(tmp_path, exempt=exempt)
    assert result.returncode == 1 and fails(result)[0].startswith("FAIL gone:2.0 [stale exemption]")


def test_exemption_scoped_to_profile(tmp_path: Path) -> None:
    """An exemption listed for dev does not apply in base."""
    dist(tmp_path / "site", "pkg", license_field="UNKNOWN")
    exempt = [
        {
            "package": "pkg",
            "version": "1.0",
            "profiles": ["dev"],
            "licence": "l",
            "pulled-in-by": "p",
            "reason": "r",
            "decision": "d",
        }
    ]
    assert gate(tmp_path, "base", exempt).returncode == 1
    assert gate(tmp_path, "dev", exempt).returncode == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"classifiers": ("License :: Other/Proprietary License",)},
        {"license_field": "NVIDIA Proprietary Software"},
    ],
    ids=["classifier", "field"],
)
def test_nvidia_rule(tmp_path: Path, kwargs: dict[str, Any]) -> None:
    """A proprietary nvidia-* package passes in the rule's profile only, and only with a rule."""
    dist(tmp_path / "site", "nvidia-x-cu12", **kwargs)
    assert gate(tmp_path, "dev", nvidia=True).returncode == 0
    assert gate(tmp_path, "base", nvidia=True).returncode == 1
    assert gate(tmp_path, "dev").returncode == 1


def test_nvidia_rule_needs_proprietary_licence(tmp_path: Path) -> None:
    """The NVIDIA rule does not cover an nvidia-* package under some other failing licence."""
    dist(tmp_path / "site", "nvidia-x-cu12", expression="GPL-3.0-only")
    assert gate(tmp_path, "dev", nvidia=True).returncode == 1


def test_nvidia_rule_needs_prefix(tmp_path: Path) -> None:
    """A proprietary package without the nvidia- prefix is not covered."""
    dist(tmp_path / "site", "vendor-x", classifiers=("License :: Other/Proprietary License",))
    assert gate(tmp_path, "dev", nvidia=True).returncode == 1


def test_exact_names_case_insensitive(tmp_path: Path) -> None:
    """Known short names match exactly, ignoring case; near-misses fail."""
    dist(tmp_path / "site", "a", license_field="mit license")
    dist(tmp_path / "site", "b", license_field="MIT Licence (see file)")
    result = gate(tmp_path)
    assert fails(result) == ["FAIL b:1.0 [license-field] MIT Licence (see file)"]


BSD_CLASSIFIER = "License :: OSI Approved :: BSD License"
BSD_LABEL = "[BSD (variant not stated)]"


@pytest.mark.parametrize(
    ("kwargs", "source", "raw"),
    [
        ({"classifiers": (BSD_CLASSIFIER,)}, "classifier", "BSD License"),
        ({"license_field": "BSD"}, "license-field", "BSD"),
        ({"license_field": "BSD License"}, "license-field", "BSD License"),
    ],
    ids=["classifier", "name-bsd", "name-bsd-license"],
)
def test_bare_bsd_passes_with_the_label(
    tmp_path: Path, kwargs: dict[str, Any], source: str, raw: str
) -> None:
    """A licence that names no BSD variant passes, and its row says so."""
    dist(tmp_path / "site", "a", **kwargs)
    result = gate(tmp_path)
    assert result.returncode == 0, result.stdout
    row = f"{'a':28} {'1.0':22} {source:13} {f'{raw} {BSD_LABEL}':62} pass"
    assert row in result.stdout.splitlines(), result.stdout


@pytest.mark.parametrize(
    "kwargs",
    [
        {"expression": "BSD-3-Clause"},
        {"expression": "BSD-3-Clause", "classifiers": (BSD_CLASSIFIER,)},
        {"license_field": "BSD-3-Clause"},
        {"license_field": "3-Clause BSD License"},
    ],
    ids=["expression", "expression-over-classifier", "field-id", "named-variant"],
)
def test_a_named_bsd_variant_is_not_labelled(tmp_path: Path, kwargs: dict[str, Any]) -> None:
    """A licence that names its variant stays unlabelled."""
    dist(tmp_path / "site", "a", **kwargs)
    result = gate(tmp_path)
    assert result.returncode == 0, result.stdout
    assert "variant not stated" not in result.stdout


def test_the_repo_maps_bare_bsd_to_the_labelled_id() -> None:
    """The three bare forms resolve to the allowed LicenseRef id; the named variant does not."""
    table = repo_gate_table()
    bare = "LicenseRef-BSD-classifier"
    assert table["classifiers"]["BSD License"] == bare
    assert table["names"]["BSD"] == table["names"]["BSD License"] == bare
    assert table["names"]["3-Clause BSD License"] == "BSD-3-Clause"
    assert bare in table["allowed"]
    assert table["labels"] == {bare: "BSD (variant not stated)"}


def test_field_spdx_expression(tmp_path: Path) -> None:
    """A single-line SPDX expression in the License field is evaluated exactly."""
    dist(tmp_path / "site", "a", license_field="BSD-3-Clause OR MIT")
    dist(tmp_path / "site", "b", license_field="OLDAP-2.8")
    assert fails(gate(tmp_path)) == ["FAIL b:1.0 [license-field] OLDAP-2.8"]


def test_expression_takes_precedence(tmp_path: Path) -> None:
    """License-Expression decides even when an allowed classifier is also present."""
    dist(
        tmp_path / "site",
        "pkg",
        expression="MPL-2.0",
        classifiers=("License :: OSI Approved :: MIT License",),
    )
    assert gate(tmp_path).returncode == 1


def test_several_classifiers_are_alternatives(tmp_path: Path) -> None:
    """With several licence classifiers one allowed classifier is enough."""
    dist(
        tmp_path / "site",
        "pkg",
        classifiers=(
            "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)",
            "License :: OSI Approved :: MIT License",
        ),
    )
    assert gate(tmp_path).returncode == 0


def test_project_and_pip_are_skipped(tmp_path: Path) -> None:
    """The project itself and pip are not judged."""
    dist(tmp_path / "site", "eta-tsopt", "0.1.0", license_field="UNKNOWN")
    dist(tmp_path / "site", "pip", "25.0", license_field="UNKNOWN")
    result = gate(tmp_path)
    assert result.returncode == 0 and "0 packages, 0 failures" in result.stdout


def test_unnamed_distribution_fails(tmp_path: Path) -> None:
    """A dist-info without a Name fails with its path instead of being skipped."""
    folder = tmp_path / "site" / "mystery-1.0.dist-info"
    folder.mkdir(parents=True)
    (folder / "METADATA").write_text(
        "Metadata-Version: 2.4\nVersion: 1.0\nLicense-Expression: MIT\n", encoding="utf-8"
    )
    dist(tmp_path / "site", "fine", expression="MIT")
    result = gate(tmp_path)
    assert result.returncode == 1
    assert fails(result) == [f"FAIL unnamed distribution at {folder}"]


def test_duplicate_normalised_name_fails(tmp_path: Path) -> None:
    """Two dist-infos with one PEP 503 name fail as ambiguous and neither is judged."""
    dist(tmp_path / "site", "Foo_Bar", "1.0", expression="MIT")
    dist(tmp_path / "site", "foo.bar", "2.0", expression="MIT")
    dist(tmp_path / "site", "fine", expression="MIT")
    result = gate(tmp_path)
    assert result.returncode == 1
    assert fails(result) == ["FAIL ambiguous: foo-bar (1.0, 2.0)"]
    assert "1 packages, 1 failures" in result.stdout


def test_same_folder_on_path_twice_is_not_ambiguous(tmp_path: Path) -> None:
    """A site directory listed twice yields each dist-info once, so nothing is ambiguous."""
    dist(tmp_path / "site", "fine", expression="MIT")
    config = write_config(tmp_path, [])
    site = str(tmp_path / "site")
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(GATE),
            "--profile",
            "base",
            "--path",
            site,
            "--path",
            site,
            "--config",
            str(config),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
    assert "1 packages, 0 failures" in result.stdout


def test_usage_and_config_errors(tmp_path: Path) -> None:
    """An unknown profile or a config without the gate table exits 2."""
    bad = subprocess.run(
        [sys.executable, "-I", str(GATE), "--profile", "nope"], capture_output=True, text=True
    )
    assert bad.returncode == 2
    empty = tmp_path / "pyproject.toml"
    empty.write_text("[project]\nname = 'x'\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", str(GATE), "--profile", "base", "--config", str(empty)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2 and "licence-gate" in result.stderr


def repo_gate_table() -> dict[str, Any]:
    """Return the committed ``[tool.eta-tsopt.licence-gate]`` table."""
    data = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    table: dict[str, Any] = data["tool"]["eta-tsopt"]["licence-gate"]
    return table


def test_repo_config_has_exactly_one_exemption() -> None:
    """The only exemption is pathspec, pinned to its locked version, in dev only; no rule."""
    table = repo_gate_table()
    assert "nvidia-rule" not in table
    [entry] = table["exempt"]
    assert set(entry) == {
        "package",
        "version",
        "profiles",
        "licence",
        "pulled-in-by",
        "reason",
        "decision",
    }
    assert all(entry.values())
    assert (entry["package"], entry["profiles"]) == ("pathspec", ["dev"])
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    assert [p["version"] for p in lock["package"] if p["name"] == "pathspec"] == [entry["version"]]


def test_repo_exemption_covers_dev_and_not_base(tmp_path: Path) -> None:
    """With the repo's exemption, the locked MPL pathspec passes in dev and fails in base."""
    [entry] = repo_gate_table()["exempt"]
    mpl = "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)"
    dist(tmp_path / "site", "pathspec", entry["version"], classifiers=(mpl,))
    dev = gate(tmp_path, "dev", [entry])
    assert dev.returncode == 0, dev.stdout
    assert f"exempt ({entry['decision']})" in dev.stdout
    base = gate(tmp_path, "base", [entry])
    assert base.returncode == 1 and "exempt" not in base.stdout


def test_repo_exemption_goes_stale_without_pathspec(tmp_path: Path) -> None:
    """The repo's exemption fails as stale in a dev env without that pathspec version."""
    [entry] = repo_gate_table()["exempt"]
    dist(tmp_path / "site", "ok", expression="MIT")
    result = gate(tmp_path, "dev", [entry])
    assert result.returncode == 1
    assert fails(result)[0].startswith(f"FAIL pathspec:{entry['version']} [stale exemption]")


def test_profiles_are_base_and_dev() -> None:
    """The gate, imported by file path, knows exactly the two TS profiles."""
    spec = importlib.util.spec_from_file_location("licence_gate", GATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses looks the module up while it executes
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[spec.name]
    assert module.PROFILES == ("base", "dev")
    assert module.SKIPPED == {"eta-tsopt", "pip"}
    assert module.DEFAULT_CONFIG == REPO / "pyproject.toml"
