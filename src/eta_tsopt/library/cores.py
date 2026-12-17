"""Conserved-core 3D templates: the template schema, its provenance records and the table.

A core template is the 3D geometry a reacting core takes at its transition state, with the
``~``-only SMARTS that finds the core in a reactant. This module holds the data contracts only. It
never builds or defaults a coordinate; every shipped template carries a record that says where its
geometry came from (mission release-0.6.0, section 5.3).

Units: Angstrom, in the centroid frame (the mapped atoms minus their centroid, not rotated).
Frequencies are in cm^-1.

Provenance records are JSON object strings, serialised with ``json.dumps(record, sort_keys=True)``.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterable, Mapping
from importlib import resources
from pathlib import Path
from typing import Any, Final, Self

from pydantic import BaseModel, ConfigDict, StrictBool, model_validator
from rdkit import Chem

from eta_tsopt.library.schema import check_source_fields
from eta_tsopt.types import InternalPrimitive

IMAG_FREQ_TOL: Final = 0.25
"""A stated rule, not a cited value: the expected range is the measured one times (1 +/- this)."""

CORES_SCHEMA: Final = "eta_tsopt.conserved_cores/1"
"""A stated rule, not a cited value: the schema tag of a core table file."""

CORE_RECORD_SCHEMES: Final = ("computed", "lit", "synthetic", "approved", "source")
"""The core provenance record schemes."""

_TEMPLATE_ID_RE: Final = re.compile(r"^[a-z0-9_]+_v[0-9]+$")
_DRIVE_RE: Final = re.compile(r"^[A-Za-z]:")
_HOME_PARTS: Final = ("/home/", "/Users/", "/root/", "~/", "$HOME", "${HOME}")
_LIT_LICENCES: Final = ("CC-BY-4.0", "CC0-1.0", "MIT")
_FLOAT_DECIMALS: Final = 6

_REQUIRED: Final[dict[str, tuple[str, ...]]] = {
    "computed": (
        "template_id",
        "command",
        "env",
        "calculator",
        "method",
        "xtb_version",
        "eta_tsopt_version",
        "inputs",
        "priors_sha256",
        "artifact_dir",
        "ts_sha256",
        "result_sha256",
        "atom_map",
        "frame",
        "tier_used",
        "irc_verified",
        "irc_reaction_match",
        "n_imaginary",
        "imag_freq_cm1",
        "charge",
        "multiplicity",
        "date",
    ),
    "lit": ("url", "locator", "licence", "artifact_sha256", "atom_map", "frame"),
    "synthetic": ("note",),
    "approved": ("by", "commit", "row"),
    "source": ("source_doi", "source_license", "ingestion_track", "derived_from_nc", "nd", "sa"),
}
_SHA1_RE: Final = re.compile(r"^[0-9a-f]{40}$")
_SHA256_RE: Final = re.compile(r"[0-9a-f]{64}")
_INPUT_ROLES: Final = ("guess", "reactant", "product")


def _is_local_path(value: str) -> bool:
    """Return whether ``value`` is absolute or a home path (R5-P)."""
    return (
        value.startswith(("/", "~"))
        or _DRIVE_RE.match(value) is not None
        or any(part in value for part in _HOME_PARTS)
    )


def _check_computed_inputs(inputs: Any) -> None:
    """Check ``inputs``: the three roles, each a repo-relative ``path`` and its ``sha256``."""
    if not isinstance(inputs, dict) or set(inputs) != set(_INPUT_ROLES):
        raise ValueError(f"computed record: 'inputs' must be an object with keys {_INPUT_ROLES}")
    for role in _INPUT_ROLES:
        entry, name = inputs[role], f"computed record: inputs[{role!r}]"
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            raise ValueError(f"{name} must be an object with exactly 'path' and 'sha256'")
        path, digest = entry["path"], entry["sha256"]
        if not isinstance(path, str) or not path:
            raise ValueError(f"{name}.path must be a non-empty string")
        if _is_local_path(path):
            raise ValueError(f"{name}.path is absolute or a home path")
        if ".." in re.split(r"[/\\]", path):
            raise ValueError(f"{name}.path has a '..' segment")
        if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
            raise ValueError(f"{name}.sha256 must be 64 lowercase hex characters")


def _check_computed_env(env: Any) -> None:
    """Check ``env``: strings to strings, no value a local path."""
    if not isinstance(env, dict) or not all(isinstance(v, str) for v in env.values()):
        raise ValueError("computed record: 'env' must be an object of strings")
    for key, value in env.items():
        if _is_local_path(value):
            raise ValueError(f"computed record: env[{key!r}] is absolute or a home path")


def parse_core_record(s: str) -> dict[str, Any]:
    """Parse and validate one core provenance record.

    Args:
        s: The record as a JSON object string.

    Returns:
        The record as a dict.

    Raises:
        ValueError: If the string is not a JSON object, the scheme is unknown, a required key is
            missing, a ``synthetic`` note or an ``approved`` field is malformed (the v0.5.0
            rules), a ``computed`` command or artifact directory is absolute or a home path, a
            ``computed`` verdict is not ``true``, a ``computed`` frame is not ``"centroid"``, or a
            ``lit`` licence is not an accepted one. Also if a ``computed`` ``inputs`` is not an
            object with exactly the keys ``guess``, ``reactant`` and ``product``, each an object
            with exactly ``path`` and ``sha256``; a ``path`` is empty, absolute, a home path or has
            a ``..`` segment; a ``sha256`` is not 64 lowercase hex characters; or ``env`` is not
            an object of strings or has a value that is absolute or a home path.
    """
    try:
        record = json.loads(s)
    except json.JSONDecodeError as exc:
        raise ValueError(f"core record is not valid JSON: {exc}") from exc
    if not isinstance(record, dict):
        raise ValueError("core record must be a JSON object")
    scheme = record.get("scheme")
    if scheme not in CORE_RECORD_SCHEMES:
        raise ValueError(f"unknown core record scheme {scheme!r}")
    missing = [key for key in _REQUIRED[scheme] if key not in record]
    if missing:
        raise ValueError(f"{scheme} record is missing keys: {missing}")
    if scheme == "computed":
        command = record["command"]
        if not isinstance(command, list) or not all(isinstance(c, str) for c in command):
            raise ValueError("computed record: 'command' must be a list of strings")
        directory = record["artifact_dir"]
        if not isinstance(directory, str):
            raise ValueError("computed record: 'artifact_dir' must be a string")
        for element in (*command, directory):
            if _is_local_path(element):
                raise ValueError(f"computed record: absolute or home path {element!r}")
        if record["frame"] != "centroid":
            raise ValueError("computed record: 'frame' must be 'centroid'")
        for key in ("irc_verified", "irc_reaction_match"):
            if record[key] is not True:
                raise ValueError(f"computed record: {key!r} must be true")
        _check_computed_inputs(record["inputs"])
        _check_computed_env(record["env"])
    elif scheme == "lit":
        if record["licence"] not in _LIT_LICENCES:
            raise ValueError(f"lit record: 'licence' must be one of {_LIT_LICENCES}")
    elif scheme == "synthetic":
        if not isinstance(record["note"], str):
            raise ValueError("synthetic record: 'note' must be a string")
    elif scheme == "source":
        unknown = sorted(set(record) - {"scheme", *_REQUIRED["source"]})
        if unknown:
            raise ValueError(f"source record has unknown keys: {unknown}")
        check_source_fields(record)
    else:
        if record["by"] != "TJ":
            raise ValueError("approved record: 'by' must be exactly 'TJ'")
        commit, row = record["commit"], record["row"]
        if not isinstance(commit, str) or _SHA1_RE.match(commit) is None:
            raise ValueError("approved record: 'commit' must be 40 hex characters")
        if not isinstance(row, str) or not row.startswith("qitem-"):
            raise ValueError("approved record: 'row' must start with 'qitem-'")
    return record


def _smarts_symbols(core_smarts: str) -> list[str]:
    """Check the SMARTS rules and return the element of each atom in map order."""
    pattern = Chem.MolFromSmarts(core_smarts) if core_smarts else None
    if pattern is None:
        raise ValueError(f"core_smarts cannot be parsed by RDKit: {core_smarts!r}")
    if any(bond.GetSmarts() != "~" for bond in pattern.GetBonds()):  # type: ignore[call-arg]
        raise ValueError("every core_smarts bond must be '~'")
    atoms = list(pattern.GetAtoms())
    numbers = [atom.GetAtomMapNum() for atom in atoms]
    if sorted(numbers) != list(range(1, len(atoms) + 1)):
        raise ValueError(
            f"every core_smarts atom needs a map number, exactly 1..{len(atoms)}; got {numbers}"
        )
    if any(atom.GetAtomicNum() < 1 for atom in atoms):
        raise ValueError("every core_smarts atom must name exactly one element")
    ordered = sorted(atoms, key=lambda atom: atom.GetAtomMapNum())
    table = Chem.GetPeriodicTable()
    return [str(table.GetElementSymbol(atom.GetAtomicNum())) for atom in ordered]


class CoreTemplate3D(BaseModel):
    """One conserved-core TS template (handoff section 2.1).

    Attributes:
        template_id: ``^[a-z0-9_]+_v[0-9]+$``.
        reaction_class: Non-empty name of the reaction class.
        core_smarts: Mapped SMARTS, every bond ``~``, one element per atom.
        core_symbols: The elements in map order.
        core_coords: ``n x 3`` coordinates in Angstrom, centroid frame.
        active_primitives: The reacting bonds, on core indices (map number minus 1).
        expected_imag_freq_range: ``None``, or ``(lo, hi)`` with ``lo < hi < 0`` in cm^-1.
        approved: True only with an ``approved`` record (TJ's flag).
        provenance: Core records, each a JSON object string (``parse_core_record``).
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    template_id: str
    reaction_class: str
    core_smarts: str
    core_symbols: list[str]
    core_coords: list[list[float]]
    active_primitives: list[InternalPrimitive]
    expected_imag_freq_range: tuple[float, float] | None
    approved: StrictBool
    provenance: list[str]

    @model_validator(mode="after")
    def _check_template(self) -> Self:
        if _TEMPLATE_ID_RE.fullmatch(self.template_id) is None:
            raise ValueError(f"template_id must match {_TEMPLATE_ID_RE.pattern}")
        if not self.reaction_class:
            raise ValueError("reaction_class must not be empty")
        symbols = _smarts_symbols(self.core_smarts)
        if self.core_symbols != symbols:
            raise ValueError(f"core_symbols must be the SMARTS elements in map order: {symbols}")
        n = len(symbols)
        if len(self.core_coords) != n or any(
            len(row) != 3 or not all(math.isfinite(v) for v in row) for row in self.core_coords
        ):
            raise ValueError(f"core_coords must be {n} x 3 finite values")
        self._check_actives(n)
        freq = self.expected_imag_freq_range
        if freq is not None and not freq[0] < freq[1] < 0:
            raise ValueError("expected_imag_freq_range must be None or lo < hi < 0")
        records = self.records()
        if self.approved and not any(r["scheme"] == "approved" for r in records):
            raise ValueError("approved=True needs an 'approved' record")
        for record in records:
            if "atom_map" in _REQUIRED[record["scheme"]]:
                atom_map = record["atom_map"]
                if not isinstance(atom_map, list) or len(atom_map) != n:
                    raise ValueError(f"record atom_map must have length {n}")
        return self

    def _check_actives(self, n: int) -> None:
        if not self.active_primitives:
            raise ValueError("active_primitives must not be empty")
        pairs: set[frozenset[int]] = set()
        for primitive in self.active_primitives:
            if primitive.kind != "bond":
                raise ValueError("every active primitive must be a bond")
            if any(not 0 <= i < n for i in primitive.atoms):
                raise ValueError(f"active atom index outside 0..{n - 1}: {primitive.atoms}")
            pair = frozenset(primitive.atoms)
            if pair in pairs:
                raise ValueError(f"duplicate active pair {primitive.atoms}")
            pairs.add(pair)

    def records(self) -> list[dict[str, Any]]:
        """Return the parsed provenance records, in order."""
        return [parse_core_record(record) for record in self.provenance]


def _rounded(value: Any) -> Any:
    """Round every float of a JSON-plain structure; strings are left alone."""
    if isinstance(value, float):
        return round(value, _FLOAT_DECIMALS)
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    return value


def _gap_dict(gap: Mapping[str, str]) -> dict[str, str]:
    if set(gap) != {"template_id", "reason"} or not all(isinstance(v, str) for v in gap.values()):
        raise ValueError("a gap must be {'template_id', 'reason'}, both strings")
    return {"template_id": gap["template_id"], "reason": gap["reason"]}


class CoreTable:
    """An immutable, byte-deterministic table of core templates and the gaps left out.

    A shipped table (``allow_synthetic=False``) raises ``ValueError`` on a duplicate id, a gap id
    equal to a template id, a ``synthetic`` record, or a template with no ``computed`` or ``lit``
    record (``uncited``). The synthetic load also accepts ``synthetic`` as the citation.

    The file is ``{"schema": CORES_SCHEMA, "templates": [...], "gaps": [...]}``.
    """

    __slots__ = ("_templates", "_gaps")

    def __init__(
        self,
        templates: Iterable[CoreTemplate3D] = (),
        gaps: Iterable[Mapping[str, str]] = (),
        *,
        allow_synthetic: bool = False,
    ) -> None:
        """Validate and freeze the templates and gaps.

        Args:
            templates: The templates, in any order; they are stored sorted by id.
            gaps: ``{"template_id", "reason"}`` records of cores left out.
            allow_synthetic: Use the synthetic load (see the class docstring).

        Raises:
            ValueError: On any check listed in the class docstring.
        """
        items = list(templates)
        seen: set[str] = set()
        cited = {"computed", "lit", "synthetic"} if allow_synthetic else {"computed", "lit"}
        for template in items:
            name = template.template_id
            if name in seen:
                raise ValueError(f"duplicate template id {name!r}")
            seen.add(name)
            schemes = {r["scheme"] for r in template.records()}
            if "synthetic" in schemes and not allow_synthetic:
                raise ValueError(f"{name}: a synthetic record is not allowed in a shipped table")
            if not schemes & cited:
                raise ValueError(f"{name}: uncited (needs a computed or lit record)")
        gap_list = [_gap_dict(g) for g in gaps]
        clash = sorted(seen & {g["template_id"] for g in gap_list})
        if clash:
            raise ValueError(f"gap id equal to a template id: {clash}")
        self._templates = tuple(sorted(items, key=lambda t: t.template_id))
        self._gaps = tuple(sorted(gap_list, key=lambda g: (g["template_id"], g["reason"])))

    @property
    def schema(self) -> str:
        """The schema tag."""
        return CORES_SCHEMA

    @property
    def templates(self) -> tuple[CoreTemplate3D, ...]:
        """The templates, sorted by id."""
        return self._templates

    @property
    def gaps(self) -> list[dict[str, str]]:
        """The gaps, sorted by (template_id, reason); a copy."""
        return [dict(g) for g in self._gaps]

    def to_json(self) -> str:
        """Return the byte-deterministic file text."""
        obj = {
            "schema": CORES_SCHEMA,
            "templates": [t.model_dump(mode="json") for t in self._templates],
            "gaps": self.gaps,
        }
        return json.dumps(_rounded(obj), sort_keys=True, indent=1) + "\n"

    def dump(self, path: str | Path) -> None:
        """Write the table as UTF-8 with LF line endings."""
        Path(path).write_bytes(self.to_json().encode("utf-8"))

    @classmethod
    def _parse(cls, text: str, *, allow_synthetic: bool) -> Self:
        obj = json.loads(text)
        if not isinstance(obj, dict) or set(obj) != {"schema", "templates", "gaps"}:
            raise ValueError("a core table file needs exactly 'schema', 'templates' and 'gaps'")
        if obj["schema"] != CORES_SCHEMA:
            raise ValueError(f"unsupported table schema {obj['schema']!r}")
        if not isinstance(obj["templates"], list) or not isinstance(obj["gaps"], list):
            raise ValueError("'templates' and 'gaps' must be lists")
        return cls(
            [CoreTemplate3D.model_validate(t) for t in obj["templates"]],
            obj["gaps"],
            allow_synthetic=allow_synthetic,
        )

    @classmethod
    def load(cls, path: str | Path, *, allow_synthetic: bool = False) -> Self:
        """Read a table file.

        Raises:
            ValueError: On another schema, a malformed file or any table check.
        """
        return cls._parse(Path(path).read_bytes().decode("utf-8"), allow_synthetic=allow_synthetic)

    @classmethod
    def load_shipped(cls) -> Self:
        """Read the package file ``library/data/conserved_cores.json`` with the shipped checks."""
        source = resources.files("eta_tsopt.library") / "data" / "conserved_cores.json"
        return cls._parse(source.read_text(encoding="utf-8"), allow_synthetic=False)

    @classmethod
    def empty(cls) -> Self:
        """Return a table with no templates and no gaps."""
        return cls()
