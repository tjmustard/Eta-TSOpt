"""The motif-prior schema: entries, provenance records, the key grammar, the table and lookup.

A motif prior is one primitive (a bond, an angle or a dihedral between described atoms) with the
value a transition state is expected to take there. This module holds the data contracts only. It
never builds, averages or defaults a value; every number in a table comes from a record that says
where it came from.

Units (ADR-0006): bonds are in Angstrom, angles and dihedrals in radians. ``hammond_slope`` is in
Angstrom per Eh for a bond and radians per Eh for an angle or a dihedral.

Provenance records are JSON object strings. A record is serialised with
``json.dumps(record, sort_keys=True)`` so equal records are equal strings.

The atom descriptor ``"{elem}_{hyb}_cn{cn}"`` carries ``cn``, the neighbour count in the reactant
graph, and ``hyb``, a label derived from (element, cn). The label is a coordination proxy, not
chemical hybridisation: water's O reads ``sp``.

A key of a reaction in which a transition metal touches an active bond carries a metal context,
``"<base>@<M>[+<M>...]"`` (see ``parse_key``). No lookup level drops it.
"""

import json
import math
import re
import statistics
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StrictBool, model_validator

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.types import PositiveInt

TABLE_SCHEMA: Final = "eta_tsopt.motif_priors/1"
"""Schema tag of a motif-prior table file."""

PROVENANCE_SCHEMES: Final = (
    "lit",
    "mined",
    "approved",
    "synthetic",
    "source",
    "computed_ts",
    "computed",
)
"""The provenance record schemes."""

INGESTION_TRACKS: Final = ("A_direct", "A_stats", "B_facts")
"""How a source reached the library: a cited value shipped as is (``A_direct``), statistics TS
mined (``A_stats``), or facts that steered TS's own run (``B_facts``)."""

LOOKUP_LEVELS: Final = (1, 2, 3)
"""The fallback levels: 1 exact key, 2 ring tag ignored (bonds), 3 element and cn."""

MIN_SHIPPED_MINED_SAMPLES: Final = 10
"""Fewest samples a mined entry may have in a shipped table; a stated rule, not a cited value."""

MIN_SHIPPED_COMPUTED_SAMPLES: Final = 3
"""Fewest observations a ``computed`` entry may have in a shipped table; a stated rule (F14)."""

TRANSITION_Z: Final = (
    frozenset(range(21, 31))
    | frozenset(range(39, 49))
    | frozenset(range(57, 81))
    | frozenset(range(89, 113))
)
"""Atomic numbers of the transition metals."""

_CONTEXT_RE: Final = re.compile(r"[A-Z][a-z]?(\+[A-Z][a-z]?)*")
_ACTIONS: Final = ("forming", "breaking", "concerted")
_RING_TAGS: Final = ("acyclic", "ring3", "ring4", "ring5", "ring6", "ring7plus")
_DESCRIPTOR_RE: Final = re.compile(r"^([A-Z][a-z]?)_(s|sd|none|term|sp|sp2|sp3)_cn(\d+)$")
_DOI_RE: Final = re.compile(r"^10\.\d{4,9}/\S+$")
_SHA256_RE: Final = re.compile(r"^[0-9a-f]{64}$")
_HOME_PARTS: Final = ("/home/", "/Users/", "/root/", "~/", "$HOME", "${HOME}")
_SHA1_RE: Final = re.compile(r"^[0-9a-f]{40}$")
_DATE_RE: Final = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_QUOTE_TOL: Final = 1e-9

Descriptor = tuple[str, str, int]
"""One atom descriptor as (element, hyb label, cn)."""


# --------------------------------------------------------------------------- keys


@dataclass(frozen=True)
class ParsedKey:
    """A parsed motif key.

    Attributes:
        kind: ``"bond"``, ``"angle"`` or ``"dihedral"``.
        descriptors: One (element, hyb, cn) tuple per atom, in key order.
        action: ``forming``, ``breaking`` or ``concerted`` for a bond, else ``None``.
        ring: The ring tag for a bond, else ``None``.
        context: The metal context after ``@`` (for example ``"Ir+Pt"``), else ``None``.
    """

    kind: Literal["bond", "angle", "dihedral"]
    descriptors: tuple[Descriptor, ...]
    action: str | None
    ring: str | None
    context: str | None = None

    def _suffix(self) -> str:
        return "" if self.context is None else f"@{self.context}"

    def _tokens(self) -> list[str]:
        return [f"{e}_{h}_cn{c}" for e, h, c in self.descriptors]

    def without_ring(self) -> str:
        """Return the level-2 form of a bond key: the ring tag replaced by ``*``.

        Raises:
            ValueError: If the key is not a bond key.
        """
        if self.kind != "bond":
            raise ValueError("without_ring applies to bond keys only")
        a, b = self._tokens()
        return f"{a}--{self.action}:*--{b}{self._suffix()}"

    def element_cn(self) -> str:
        """Return the level-3 form: descriptors reduced to ``{elem}_cn{cn}``.

        The action of a bond is kept and its ring tag dropped. Angles and dihedrals keep their
        descriptor order. A metal context is kept. Keys of different kinds never share a form.
        """
        reduced = [f"{e}_cn{c}" for e, _, c in self.descriptors]
        if self.kind == "bond":
            return f"{reduced[0]}--{self.action}--{reduced[1]}{self._suffix()}"
        return "--".join(reduced) + self._suffix()


def _parse_descriptor(token: str) -> Descriptor:
    m = _DESCRIPTOR_RE.match(token)
    if m is None:
        raise ValueError(f"invalid atom descriptor {token!r}")
    return (m.group(1), m.group(2), int(m.group(3)))


def canonical_order(tokens: Sequence[str]) -> tuple[str, ...]:
    """Return the canonical orientation of an angle or dihedral's descriptor tokens.

    This is the single definition of key orientation: of the forward and the reversed tuple of
    descriptor strings, the one that is smaller under Python's tuple ordering of ``str``. It is
    string order on purpose, the rule bond keys already use (``A <= B``); it is a canonical
    form, not a chemical order. A palindrome returns itself.

    Args:
        tokens: The descriptor strings in one orientation.

    Returns:
        ``min(t, t[::-1])`` for ``t = tuple(tokens)``.
    """
    forward = tuple(tokens)
    return min(forward, forward[::-1])


def _check_context(context: str, key: str) -> None:
    symbols = context.split("+")
    if (
        _CONTEXT_RE.fullmatch(context) is None
        or any(ATOMIC_NUMBERS.get(s) not in TRANSITION_Z for s in symbols)
        or symbols != sorted(set(symbols))
    ):
        raise ValueError(
            f"invalid metal context {context!r} in key {key!r} "
            "(sorted, unique transition-metal symbols joined by '+')"
        )


def parse_key(key: str) -> ParsedKey:
    r"""Parse and validate a motif key.

    The forms are ``"{A}--{action}:{ring}--{B}"`` (bond, with ``A <= B`` as strings),
    ``"{A}--{B}--{C}"`` (angle, vertex B) and ``"{A}--{B}--{C}--{D}"`` (dihedral). A descriptor
    matches ``^([A-Z][a-z]?)_(s|sd|none|term|sp|sp2|sp3)_cn(\d+)$``. An angle or dihedral key
    must be in the orientation ``canonical_order`` gives, so the two orientations of one motif
    can never both be keys; a bond key is unchanged.

    Any form may end in a metal context ``@<M>[+<M>...]``: transition-metal symbols, sorted and
    unique. The key is split at its last ``@`` first and the rest is parsed as above, so
    reversal never moves the context.

    Args:
        key: The motif key.

    Returns:
        The parsed key.

    Raises:
        ValueError: On any other form, a malformed metal context, a bond key whose descriptors
            are not in canonical order, or an angle or dihedral key that is not canonical
            (reversal).
    """
    base, at, tail = key.rpartition("@")
    context: str | None = None
    if at:
        _check_context(tail, key)
        context = tail
    else:
        base = key
    parts = base.split("--")
    if ":" in base:
        if len(parts) != 3:
            raise ValueError(f"invalid bond key {key!r}")
        action, sep, ring = parts[1].partition(":")
        if not sep or action not in _ACTIONS or ring not in _RING_TAGS:
            raise ValueError(f"invalid bond action or ring in key {key!r}")
        a, b = parts[0], parts[2]
        descriptors = (_parse_descriptor(a), _parse_descriptor(b))
        if a > b:
            raise ValueError(f"bond key {key!r} is not canonical (A <= B required)")
        return ParsedKey("bond", descriptors, action, ring, context)
    if len(parts) in (3, 4):
        kind: Literal["angle", "dihedral"] = "angle" if len(parts) == 3 else "dihedral"
        chain = tuple(_parse_descriptor(p) for p in parts)
        if tuple(parts) != canonical_order(parts):
            raise ValueError(f"{kind} key {key!r} is not canonical (reversal)")
        return ParsedKey(kind, chain, None, None, context)
    raise ValueError(f"invalid motif key {key!r}")


# --------------------------------------------------------------------------- provenance


def _need_str(rec: Mapping[str, Any], field: str) -> str:
    value = rec[field]
    if not isinstance(value, str):
        raise ValueError(f"provenance field {field!r} must be a string")
    return value


def _need_match(rec: Mapping[str, Any], field: str, pattern: re.Pattern[str]) -> None:
    if pattern.match(_need_str(rec, field)) is None:
        raise ValueError(f"provenance field {field!r} is malformed")


def _need_choice(rec: Mapping[str, Any], field: str, choices: Iterable[str]) -> None:
    if _need_str(rec, field) not in tuple(choices):
        raise ValueError(f"provenance field {field!r} must be one of {tuple(choices)}")


_REQUIRED: Final[dict[str, tuple[str, ...]]] = {
    "lit": (
        "doi",
        "url",
        "locator",
        "read_from",
        "quote",
        "unit",
        "theory",
        "licence",
        "capture",
        "sha256",
        "retrieved",
    ),
    "mined": (
        "dataset_doi",
        "paper_doi",
        "licence",
        "sha256",
        "miner",
        "command",
        "n",
        "ts_kind",
        "theory",
        "bounds",
        "slope",
    ),
    "approved": ("by", "commit", "row"),
    "synthetic": ("note",),
    "source": ("source_doi", "source_license", "ingestion_track", "derived_from_nc", "nd", "sa"),
    "computed_ts": (
        "theory",
        "calculator",
        "xtb_version",
        "eta_tsopt_version",
        "charge",
        "multiplicity",
        "run_dir",
        "command",
        "env",
        "inputs",
        "ts_sha256",
        "result_sha256",
        "snapshot",
        "atoms",
        "values",
        "rule",
    ),
    "computed": (
        "theory",
        "calculator",
        "xtb_version",
        "eta_tsopt_version",
        "deriver",
        "charge",
        "multiplicity",
        "n",
        "stats_rule",
        "bounds_rule",
        "slope",
        "snapshot",
        "observations",
    ),
}
_OPTIONAL: Final[dict[str, tuple[str, ...]]] = {"lit": ("note",)}


def check_source_fields(rec: Mapping[str, Any]) -> None:
    """Check the field rules of a ``source`` record (motif and core tables share them).

    Raises:
        ValueError: If ``source_doi`` is not a DOI, ``source_license`` is not a string,
            ``ingestion_track`` is not one of ``INGESTION_TRACKS``, or a flag is not a boolean.
    """
    _need_match(rec, "source_doi", _DOI_RE)
    _need_str(rec, "source_license")
    _need_choice(rec, "ingestion_track", INGESTION_TRACKS)
    for field in ("derived_from_nc", "nd", "sa"):
        if not isinstance(rec[field], bool):
            raise ValueError(f"provenance field {field!r} must be a boolean")


COMPUTED_TS_RULE: Final = "median of the key's bonds on one TS"
"""The ``rule`` of a ``computed_ts`` record: how ``median_val`` follows from ``values``."""

_COMPUTED_TS_INPUTS: Final = ("reactant", "product", "guess")
_VALUE_DECIMALS: Final = 6


def _repo_relative(path: str, what: str) -> None:
    """Raise ``ValueError`` unless ``path`` is a repository-relative path with no ``..``."""
    if (
        not path
        or path.startswith(("/", "~"))
        or any(part in path for part in _HOME_PARTS)
        or ".." in path.split("/")
    ):
        raise ValueError(f"provenance field {what!r} must be a repository-relative path")


def _check_computed_ts_fields(rec: Mapping[str, Any]) -> None:
    """Check the field rules of a ``computed_ts`` record; the entry rules sit elsewhere."""
    if rec["theory"] != "GFN2-xTB" or rec["calculator"] != "xtb":
        raise ValueError("provenance fields 'theory' and 'calculator' must be 'GFN2-xTB' and 'xtb'")
    for field in ("xtb_version", "eta_tsopt_version"):
        _need_str(rec, field)
    for field in ("charge", "multiplicity"):
        if not isinstance(rec[field], int) or isinstance(rec[field], bool):
            raise ValueError(f"provenance field {field!r} must be an integer")
    if rec["multiplicity"] < 1:
        raise ValueError("provenance field 'multiplicity' must be >= 1")
    _repo_relative(_need_str(rec, "run_dir"), "run_dir")
    command = rec["command"]
    if not isinstance(command, list) or not all(isinstance(c, str) for c in command):
        raise ValueError("provenance field 'command' must be a list of strings")
    env = rec["env"]
    if not isinstance(env, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in env.items()
    ):
        raise ValueError("provenance field 'env' must be an object of strings")
    if any(part in v for v in env.values() for part in _HOME_PARTS) or any(
        v.startswith("/") for v in env.values()
    ):
        raise ValueError("provenance field 'env' names a home or absolute path")
    inputs = rec["inputs"]
    if not isinstance(inputs, dict) or set(inputs) != set(_COMPUTED_TS_INPUTS):
        raise ValueError(f"provenance field 'inputs' must have exactly {_COMPUTED_TS_INPUTS}")
    for role, item in inputs.items():
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise ValueError(f"provenance field 'inputs.{role}' must be {{path, sha256}}")
        _repo_relative(_need_str(item, "path"), f"inputs.{role}.path")
        _need_match(item, "sha256", _SHA256_RE)
    for field in ("ts_sha256", "result_sha256", "snapshot"):
        _need_match(rec, field, _SHA256_RE)
    atoms, values = rec["atoms"], rec["values"]
    if (
        not isinstance(atoms, list)
        or not atoms
        or not all(
            isinstance(p, list)
            and len(p) == 2
            and all(isinstance(i, int) and not isinstance(i, bool) and i >= 0 for i in p)
            for p in atoms
        )
    ):
        raise ValueError("provenance field 'atoms' must be a list of 0-based [i, j] pairs")
    if (
        not isinstance(values, list)
        or len(values) != len(atoms)
        or not all(
            isinstance(v, float) and math.isfinite(v) and round(v, _VALUE_DECIMALS) == v
            for v in values
        )
    ):
        raise ValueError("provenance field 'values' must be one float at 6 decimals per atoms pair")
    if rec["rule"] != COMPUTED_TS_RULE:
        raise ValueError(f"provenance field 'rule' must be {COMPUTED_TS_RULE!r}")


COMPUTED_DERIVER: Final = "tools/derive_panel_priors.py"
"""The ``deriver`` of a ``computed`` record: the one tool that writes such a record."""

_OBSERVATION_ATOMS: Final = {"bond": 2, "angle": 3, "dihedral": 4}
_OBSERVATION_FIELDS: Final = frozenset({"run_dir", "ts_sha256", "result_sha256", "atoms", "kind"})


def _int_ge(value: object, low: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= low


def _check_computed_fields(rec: Mapping[str, Any]) -> None:
    """Check the field rules of a ``computed`` record; the entry rules sit elsewhere."""
    if rec["theory"] != "GFN2-xTB" or rec["calculator"] != "xtb":
        raise ValueError("provenance fields 'theory' and 'calculator' must be 'GFN2-xTB' and 'xtb'")
    for field in ("xtb_version", "eta_tsopt_version", "stats_rule", "bounds_rule"):
        _need_str(rec, field)
    if rec["deriver"] != COMPUTED_DERIVER:
        raise ValueError(f"provenance field 'deriver' must be {COMPUTED_DERIVER!r}")
    if not isinstance(rec["charge"], int) or isinstance(rec["charge"], bool):
        raise ValueError("provenance field 'charge' must be an integer")
    if not _int_ge(rec["multiplicity"], 1):
        raise ValueError("provenance field 'multiplicity' must be an integer >= 1")
    if not _int_ge(rec["n"], 1):
        raise ValueError("provenance field 'n' must be an integer >= 1")
    _need_choice(rec, "slope", ("theil_sen", "insufficient"))
    _need_match(rec, "snapshot", _SHA256_RE)
    observations = rec["observations"]
    if not isinstance(observations, list) or len(observations) != rec["n"]:
        raise ValueError("provenance field 'observations' must be a list of n observations")
    for index, obs in enumerate(observations):
        where = f"observations[{index}]"
        if not isinstance(obs, dict) or set(obs) != _OBSERVATION_FIELDS:
            raise ValueError(f"provenance field '{where}' must have exactly {_OBSERVATION_FIELDS}")
        _repo_relative(_need_str(obs, "run_dir"), f"{where}.run_dir")
        for field in ("ts_sha256", "result_sha256"):
            _need_match(obs, field, _SHA256_RE)
        _need_choice(obs, "kind", _OBSERVATION_ATOMS)
        atoms = obs["atoms"]
        if (
            not isinstance(atoms, list)
            or len(atoms) != _OBSERVATION_ATOMS[obs["kind"]]
            or not all(_int_ge(i, 0) for i in atoms)
        ):
            raise ValueError(f"provenance field '{where}.atoms' must be 0-based ints matching kind")


def parse_provenance(s: str) -> dict[str, object]:
    """Parse and validate one provenance record.

    A record is a JSON object with a ``scheme`` of ``lit``, ``mined``, ``approved``,
    ``synthetic``, ``source``, ``computed_ts`` or ``computed`` and the fields that scheme
    requires. A ``source`` record names the source an item came from; it is optional and never
    counts as a citation. A record is serialised with ``json.dumps(record, sort_keys=True)`` (F19).

    Args:
        s: The record as a JSON string.

    Returns:
        The record as a dict.

    Raises:
        ValueError: If the string is not a JSON object, the scheme is unknown, or a field is
            missing, unknown or of the wrong type. The message names the field.
    """
    try:
        rec = json.loads(s)
    except json.JSONDecodeError as exc:
        raise ValueError(f"provenance is not valid JSON: {exc}") from exc
    if not isinstance(rec, dict):
        raise ValueError("provenance must be a JSON object")
    scheme = rec.get("scheme")
    if scheme not in PROVENANCE_SCHEMES:
        raise ValueError(f"provenance field 'scheme' must be one of {PROVENANCE_SCHEMES}")
    required = _REQUIRED[scheme]
    allowed = {"scheme", *required, *_OPTIONAL.get(scheme, ())}
    for field in required:
        if field not in rec:
            raise ValueError(f"provenance field {field!r} is missing for scheme {scheme!r}")
    for field in rec:
        if field not in allowed:
            raise ValueError(f"provenance field {field!r} is unknown for scheme {scheme!r}")
    if scheme == "lit":
        _need_match(rec, "doi", _DOI_RE)
        if not _need_str(rec, "url").startswith("https://"):
            raise ValueError("provenance field 'url' must start with 'https://'")
        for field in ("locator", "quote", "theory", "licence", "capture"):
            _need_str(rec, field)
        _need_choice(rec, "read_from", ("table_text", "figure_image"))
        _need_choice(rec, "unit", ("angstrom", "degree"))
        _need_match(rec, "sha256", _SHA256_RE)
        _need_match(rec, "retrieved", _DATE_RE)
        try:
            date.fromisoformat(rec["retrieved"])
        except ValueError as exc:
            raise ValueError("provenance field 'retrieved' is not a real date") from exc
        if "note" in rec:
            _need_str(rec, "note")
    elif scheme == "mined":
        for field in (
            "dataset_doi",
            "paper_doi",
            "licence",
            "miner",
            "ts_kind",
            "theory",
            "bounds",
        ):
            _need_str(rec, field)
        _need_match(rec, "sha256", _SHA256_RE)
        _need_choice(rec, "slope", ("theil_sen", "insufficient"))
        command = rec["command"]
        if not isinstance(command, list) or not all(isinstance(c, str) for c in command):
            raise ValueError("provenance field 'command' must be a list of strings")
        n = rec["n"]
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise ValueError("provenance field 'n' must be an integer >= 1")
    elif scheme == "approved":
        if rec["by"] != "TJ":
            raise ValueError("provenance field 'by' must be exactly 'TJ'")
        _need_match(rec, "commit", _SHA1_RE)
        if not _need_str(rec, "row").startswith("qitem-"):
            raise ValueError("provenance field 'row' must start with 'qitem-'")
    elif scheme == "source":
        check_source_fields(rec)
    elif scheme == "computed_ts":
        _check_computed_ts_fields(rec)
    elif scheme == "computed":
        _check_computed_fields(rec)
    else:
        _need_str(rec, "note")
    return dict(rec)


# --------------------------------------------------------------------------- entries

_Finite = FiniteFloat


class MotifEntry(BaseModel):
    """One motif prior, TJ's schema (handoff section 2.2) with optional bounds.

    Units: Angstrom for a bond, radians for an angle or a dihedral; ``hammond_slope`` is in
    Angstrom per Eh or radians per Eh.

    Attributes:
        motif_key: The key (see ``parse_key``); its kind must equal ``primitive_kind``.
        primitive_kind: ``bond``, ``angle`` or ``dihedral``.
        median_val: The prior value.
        iqr_val: The spread, ``>= 0``.
        min_bound: Lower bound, or ``None``; ``<= median_val`` where set.
        max_bound: Upper bound, or ``None``; ``>= median_val`` where set.
        empirical_k_eff: A force-constant estimate, or ``None``.
        hammond_slope: The Hammond slope, ``0.0`` when unknown.
        sample_count: Number of observations behind the value, ``>= 1``.
        approved: True only with an ``approved`` provenance record (TJ's flag).
        provenance: Non-empty list of provenance records, each a JSON object string.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    motif_key: str
    primitive_kind: Literal["bond", "angle", "dihedral"]
    median_val: _Finite
    iqr_val: Annotated[_Finite, Field(ge=0)]
    min_bound: _Finite | None = None
    max_bound: _Finite | None = None
    empirical_k_eff: _Finite | None = None
    hammond_slope: _Finite = 0.0
    sample_count: PositiveInt
    approved: StrictBool = False
    provenance: list[str]

    @model_validator(mode="after")
    def _check_entry(self) -> Self:
        if not self.provenance:
            raise ValueError("provenance must not be empty")
        if self.min_bound is not None and self.min_bound > self.median_val:
            raise ValueError("min_bound must be <= median_val")
        if self.max_bound is not None and self.max_bound < self.median_val:
            raise ValueError("max_bound must be >= median_val")
        if parse_key(self.motif_key).kind != self.primitive_kind:
            raise ValueError("motif_key does not match primitive_kind")
        for record in self.provenance:
            parse_provenance(record)
        return self

    def records(self) -> list[dict[str, object]]:
        """Return the parsed provenance records, in order."""
        return [parse_provenance(r) for r in self.provenance]


# --------------------------------------------------------------------------- table


def _gap_dict(gap: Mapping[str, str]) -> dict[str, str]:
    if set(gap) != {"key", "kind", "reason"} or not all(isinstance(v, str) for v in gap.values()):
        raise ValueError("a gap must be {'key', 'kind', 'reason'}, all strings")
    return {"key": gap["key"], "kind": gap["kind"], "reason": gap["reason"]}


def _check_entry_records(entry: MotifEntry, *, allow_synthetic: bool) -> None:
    """Apply the table-level checks to one entry (see ``MotifTable``)."""
    records = entry.records()
    schemes = [r["scheme"] for r in records]
    key = entry.motif_key
    if "synthetic" in schemes and not allow_synthetic:
        raise ValueError(f"{key}: a synthetic record is not allowed in a shipped table")
    cited = (
        ("lit", "mined", "computed_ts", "computed", "synthetic")
        if allow_synthetic
        else ("lit", "mined", "computed_ts", "computed")
    )
    if not any(s in cited for s in schemes):
        raise ValueError(f"{key}: needs a lit or mined record, or a computed_ts or computed record")
    if entry.approved and "approved" not in schemes:
        raise ValueError(f"{key}: approved=True needs an 'approved' provenance record")
    for rec in records:
        if rec["scheme"] == "mined":
            if rec["n"] != entry.sample_count:
                raise ValueError(f"{key}: mined n={rec['n']} != sample_count={entry.sample_count}")
            if not allow_synthetic and entry.sample_count < MIN_SHIPPED_MINED_SAMPLES:
                raise ValueError(
                    f"{key}: mined sample_count {entry.sample_count} is below "
                    f"MIN_SHIPPED_MINED_SAMPLES={MIN_SHIPPED_MINED_SAMPLES}"
                )
        elif rec["scheme"] == "lit":
            try:
                quote = float(str(rec["quote"]))
            except ValueError as exc:
                raise ValueError(f"{key}: lit quote {rec['quote']!r} is not a number") from exc
            if rec["unit"] == "degree":
                quote = math.radians(quote)
            if not abs(entry.median_val - quote) <= _QUOTE_TOL:
                raise ValueError(f"{key}: median_val {entry.median_val} differs from the quote")
            if entry.sample_count != 1 or entry.iqr_val != 0.0:
                raise ValueError(f"{key}: a lit entry needs sample_count == 1 and iqr_val == 0.0")
            if entry.min_bound is not None or entry.max_bound is not None:
                raise ValueError(f"{key}: a lit entry must have no bounds")
        elif rec["scheme"] == "computed_ts":
            _check_computed_ts_entry(entry, rec)
        elif rec["scheme"] == "computed":
            _check_computed_entry(entry, rec, allow_synthetic=allow_synthetic)


def _check_computed_entry(
    entry: MotifEntry, rec: Mapping[str, Any], *, allow_synthetic: bool
) -> None:
    """Apply the entry rules of a ``computed`` record: n observations, shipped at n >= 3."""
    key = entry.motif_key
    if rec["n"] != entry.sample_count:
        raise ValueError(f"{key}: computed n={rec['n']} != sample_count={entry.sample_count}")
    if any(o["kind"] != entry.primitive_kind for o in rec["observations"]):
        raise ValueError(f"{key}: a computed observation is not a {entry.primitive_kind}")
    if not allow_synthetic and entry.sample_count < MIN_SHIPPED_COMPUTED_SAMPLES:
        raise ValueError(
            f"{key}: computed sample_count {entry.sample_count} is below "
            f"MIN_SHIPPED_COMPUTED_SAMPLES={MIN_SHIPPED_COMPUTED_SAMPLES}"
        )


def _check_computed_ts_entry(entry: MotifEntry, rec: Mapping[str, Any]) -> None:
    """Apply the entry rules of a ``computed_ts`` record: one TS, one median, no spread."""
    key = entry.motif_key
    if entry.primitive_kind != "bond":
        raise ValueError(f"{key}: a computed_ts entry must be a bond")
    if entry.sample_count != 1 or entry.iqr_val != 0.0:
        raise ValueError(f"{key}: a computed_ts entry needs sample_count == 1 and iqr_val == 0.0")
    if entry.min_bound is not None or entry.max_bound is not None:
        raise ValueError(f"{key}: a computed_ts entry must have no bounds")
    if entry.hammond_slope != 0.0 or entry.approved:
        raise ValueError(
            f"{key}: a computed_ts entry needs hammond_slope == 0.0 and approved False"
        )
    expected = round(statistics.median(rec["values"]), _VALUE_DECIMALS)
    if entry.median_val != expected:
        raise ValueError(f"{key}: median_val {entry.median_val} differs from the median {expected}")


@dataclass(frozen=True)
class LookupResult:
    """The outcome of ``MotifTable.lookup``; a miss has ``level=None`` and ``entry=None``.

    Attributes:
        query_key: The key asked for.
        level: The fallback level that hit (1, 2 or 3), or ``None``.
        entry: The entry found, or ``None``.
        theory: The ``theory`` of the entry's first provenance record, else ``None``.
        approved: The entry's ``approved`` flag; ``False`` on a miss.
        ambiguous: One ``(level, sorted candidate keys)`` per level that matched several entries.
    """

    query_key: str
    level: int | None
    entry: MotifEntry | None
    theory: str | None
    approved: bool
    ambiguous: tuple[tuple[int, tuple[str, ...]], ...]


class MotifTable:
    """An immutable, byte-deterministic table of motif priors.

    Construction validates every entry. A shipped table (``allow_synthetic=False``) raises
    ``ValueError`` on a duplicate key, a ``synthetic`` record, ``approved=True`` without an
    ``approved`` record, a ``mined`` record whose ``n`` differs from ``sample_count``, a ``mined``
    entry with fewer than ``MIN_SHIPPED_MINED_SAMPLES`` samples (a stated rule, not a cited
    value), an entry with no ``lit`` or ``mined`` record (TJ's cited priors: an ``approved``
    record alone never makes an entry; in the synthetic load a ``synthetic`` record also
    counts, whatever ``approved`` says), a ``lit`` entry whose ``median_val`` differs from its
    ``quote`` by more than 1e-9 after unit conversion (degrees to radians), a ``lit`` entry with
    ``sample_count != 1`` or
    ``iqr_val != 0.0``, and a ``lit`` entry with a bound. With ``allow_synthetic=True``
    ``synthetic`` records are accepted and the shipping floor is skipped; every other check holds.

    The file is ``{"schema": TABLE_SCHEMA, "entries": [...], "gaps": [...]}``, with an optional
    ``"comparisons": [...]`` (F29): second-source entries held beside the entry that seeds a key.
    A comparison passes the same entry and record checks, must share its key with an entry and
    never with a gap, is never read by ``lookup`` and is never counted.
    """

    __slots__ = ("_entries", "_gaps", "_parsed", "_by_key", "_comparisons")

    def __init__(
        self,
        entries: Iterable[MotifEntry],
        gaps: Iterable[Mapping[str, str]] = (),
        *,
        allow_synthetic: bool = False,
        comparisons: Iterable[MotifEntry] = (),
    ) -> None:
        """Validate and freeze the entries, gaps and comparisons.

        Args:
            entries: The entries, in any order; they are stored sorted by key.
            gaps: ``{"key", "kind", "reason"}`` records of values left out.
            allow_synthetic: Accept ``synthetic`` records and skip the shipping floor.
            comparisons: Second-source entries, each on a key an entry holds.

        Raises:
            ValueError: On any check listed in the class docstring.
        """
        items = list(entries)
        seen: set[str] = set()
        for entry in items:
            if entry.motif_key in seen:
                raise ValueError(f"duplicate motif key {entry.motif_key!r}")
            seen.add(entry.motif_key)
            _check_entry_records(entry, allow_synthetic=allow_synthetic)
        self._entries: tuple[MotifEntry, ...] = tuple(sorted(items, key=lambda e: e.motif_key))
        gap_list = [_gap_dict(g) for g in gaps]
        self._gaps: tuple[dict[str, str], ...] = tuple(
            sorted(gap_list, key=lambda g: (g["key"], g["reason"]))
        )
        self._parsed = {e.motif_key: parse_key(e.motif_key) for e in self._entries}
        self._by_key = {e.motif_key: e for e in self._entries}
        gap_keys = {g["key"] for g in self._gaps}
        compared = list(comparisons)
        for entry in compared:
            _check_entry_records(entry, allow_synthetic=allow_synthetic)
            if entry.motif_key not in self._by_key:
                raise ValueError(f"comparison {entry.motif_key!r} has no entry on its key")
            if entry.motif_key in gap_keys:
                raise ValueError(f"comparison {entry.motif_key!r} is on a gap key")
        self._comparisons: tuple[MotifEntry, ...] = tuple(
            sorted(compared, key=lambda e: (e.motif_key, e.provenance))
        )

    @property
    def entries(self) -> tuple[MotifEntry, ...]:
        """The entries, sorted by key."""
        return self._entries

    @property
    def gaps(self) -> tuple[dict[str, str], ...]:
        """The gaps, sorted by (key, reason)."""
        return tuple(dict(g) for g in self._gaps)

    @property
    def comparisons(self) -> tuple[MotifEntry, ...]:
        """The comparisons, sorted by (key, provenance); ``lookup`` never reads them."""
        return self._comparisons

    def get(self, key: str) -> MotifEntry | None:
        """Return the entry with exactly this key, or ``None``."""
        return self._by_key.get(key)

    def __len__(self) -> int:
        """Return the number of entries."""
        return len(self._entries)

    def __eq__(self, other: object) -> bool:
        """Tables are equal when their entries, gaps and comparisons are equal."""
        if not isinstance(other, MotifTable):
            return NotImplemented
        return (
            self._entries == other._entries
            and self._gaps == other._gaps
            and self._comparisons == other._comparisons
        )

    def __hash__(self) -> int:
        """Hash the entry keys and the gap count, consistent with equality."""
        return hash((tuple(e.motif_key for e in self._entries), len(self._gaps)))

    def to_json(self) -> str:
        """Return the byte-deterministic file text: sorted keys, indent 1, trailing newline.

        ``comparisons`` is written only when there are some, so a table without them is
        byte-identical to what it always was.
        """
        obj: dict[str, Any] = {
            "schema": TABLE_SCHEMA,
            "entries": [e.model_dump(mode="json") for e in self._entries],
            "gaps": [dict(g) for g in self._gaps],
        }
        if self._comparisons:
            obj["comparisons"] = [e.model_dump(mode="json") for e in self._comparisons]
        return json.dumps(obj, sort_keys=True, indent=1) + "\n"

    def dump(self, path: str | Path) -> None:
        """Write the table as UTF-8 with LF line endings; dump, load, dump is byte-identical."""
        Path(path).write_bytes(self.to_json().encode("utf-8"))

    @classmethod
    def load(cls, path: str | Path, *, allow_synthetic: bool = False) -> Self:
        """Read a table file.

        Args:
            path: The file written by ``dump``.
            allow_synthetic: Use the synthetic load (see the class docstring).

        Returns:
            The table.

        Raises:
            ValueError: On a different schema, a malformed file or any table check.
        """
        obj = json.loads(Path(path).read_bytes().decode("utf-8"))
        base = {"schema", "entries", "gaps"}
        if not isinstance(obj, dict) or set(obj) not in (base, base | {"comparisons"}):
            raise ValueError(
                "a motif table file needs 'schema', 'entries' and 'gaps', and may add 'comparisons'"
            )
        if obj["schema"] != TABLE_SCHEMA:
            raise ValueError(
                f"unsupported table schema {obj['schema']!r}; expected {TABLE_SCHEMA!r}"
            )
        if not isinstance(obj["entries"], list) or not isinstance(obj["gaps"], list):
            raise ValueError("'entries' and 'gaps' must be lists")
        if "comparisons" in obj and not isinstance(obj["comparisons"], list):
            raise ValueError("'comparisons' must be a list")
        return cls(
            [MotifEntry.model_validate(e) for e in obj["entries"]],
            obj["gaps"],
            allow_synthetic=allow_synthetic,
            comparisons=[MotifEntry.model_validate(e) for e in obj.get("comparisons", [])],
        )

    def lookup(
        self, key: str, *, max_level: int = 3, require_approved: bool = False
    ) -> LookupResult:
        """Find the entry for a key over TJ's three fallback levels.

        Level 1 is the exact key. Level 2 (bonds only) ignores the ring tag. Level 3 matches
        element and cn, keeping a bond's action, within the same kind. At each level only
        approved entries count when ``require_approved``; one match is a hit; several are
        ``ambiguous``, recorded with their sorted keys and skipped, and the search goes on. It
        never builds, averages or defaults a value.

        Args:
            key: The query key.
            max_level: The deepest level to try, one of ``LOOKUP_LEVELS``.
            require_approved: Count only entries with ``approved=True``.

        Returns:
            The result; a miss has ``level=None`` and ``entry=None``.

        Raises:
            ValueError: If ``max_level`` is not in ``LOOKUP_LEVELS`` or the key is malformed.
        """
        if max_level not in LOOKUP_LEVELS:
            raise ValueError(f"max_level must be one of {LOOKUP_LEVELS}")
        query = parse_key(key)
        pool = [e for e in self._entries if e.approved or not require_approved]
        ambiguous: list[tuple[int, tuple[str, ...]]] = []
        for level in LOOKUP_LEVELS:
            if level > max_level:
                break
            matches = self._match(level, key, query, pool)
            if len(matches) == 1:
                entry = matches[0]
                first = entry.records()[0]
                theory = first.get("theory")
                return LookupResult(
                    key,
                    level,
                    entry,
                    theory if isinstance(theory, str) else None,
                    entry.approved,
                    tuple(ambiguous),
                )
            if len(matches) > 1:
                ambiguous.append((level, tuple(sorted(e.motif_key for e in matches))))
        return LookupResult(key, None, None, None, False, tuple(ambiguous))

    def _match(
        self, level: int, key: str, query: ParsedKey, pool: Sequence[MotifEntry]
    ) -> list[MotifEntry]:
        if level == 1:
            return [e for e in pool if e.motif_key == key]
        if level == 2:
            if query.kind != "bond":
                return []
            target = query.without_ring()
            return [
                e
                for e in pool
                if self._parsed[e.motif_key].kind == "bond"
                and self._parsed[e.motif_key].without_ring() == target
            ]
        target = query.element_cn()
        return [e for e in pool if self._parsed[e.motif_key].element_cn() == target]
