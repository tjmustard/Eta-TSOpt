"""Library tools: validate the two tables, inspect one reaction's priors, and TJ's sign-off.

``validate_library`` reads the table files as raw JSON and checks every entry through the
validators of ``schema`` and ``cores``, collecting findings where the loaders would stop at the
first fault. ``inspect_reaction_priors`` shows what the tables hold for a reactant/product pair.
Neither calls a calculator or writes a file (mission release-0.7.0, sections 5.3 and 5.4).

``approve_motif`` and ``approve_template`` are TJ's own commands (section 5.7): they are the only
code here that writes, and no other code, test or script may call them. The guard tests detect a
caller; they do not prevent one.

Units: Angstrom, radians, Hartree (ADR-0006).
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from importlib import resources
from itertools import combinations
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Literal

from pydantic import ValidationError
from rdkit import Chem

import eta_tsopt
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library.cores import CORES_SCHEMA, CoreTable, CoreTemplate3D, parse_core_record
from eta_tsopt.library.matcher import _TRANSITION_Z, ActivePrimitive, diff_reactant_product
from eta_tsopt.library.miner import _read_xyz
from eta_tsopt.library.overlay import _Halt, _locked, _write
from eta_tsopt.library.projection import CORE_FIT_RMSD_MAX_ANG, CoreMatch, match_core
from eta_tsopt.library.schema import (
    LOOKUP_LEVELS,
    MIN_SHIPPED_MINED_SAMPLES,
    TABLE_SCHEMA,
    MotifEntry,
    MotifTable,
    parse_key,
    parse_provenance,
)
from eta_tsopt.library.sources import (
    Ledger,
    SourceRow,
    check_row,
    citing_pairs,
    read_ledger_raw,
    restricted,
    source_counts,
)
from eta_tsopt.types import Molecule

CORE_ATOM_MIN_SEP_ANG: Final = 0.5
"""A stated rule, not a cited value: detects duplicated or coincident atoms, not steric clashes
(F19); the same number as ``projection.CLASH_MIN_ANG``."""

HANDOFF_TARGETS: Final[Mapping[str, int]] = MappingProxyType(
    {"organic": 150, "organometallic": 40, "cores": 15, "families": 5}
)
"""The handoff's counts. ``validate_library`` reports against them and asserts none."""

SCHEME_FLOORS: Final[Mapping[str, int]] = MappingProxyType(
    {"mined": MIN_SHIPPED_MINED_SAMPLES, "computed": 3, "lit": 1, "computed_ts": 1}
)
"""A stated rule: the fewest samples an organometallic entry needs to count, by citing scheme."""

_ORGANIC_ELEMENTS: Final = frozenset({"C", "H", "N", "O"})
_ORGANIC_MIN_SAMPLES: Final = 10
_DIHEDRAL_CATEGORY: Final = "ring dihedral (size not in key)"

REVIEWERS: Final[Mapping[str, str]] = MappingProxyType({"tjmustard": "TJ"})
"""Who may sign off, and the name the record carries (TJ's Q4-B)."""

_ROW_RE: Final = re.compile(r"qitem-[0-9]{14}-[0-9a-f]{8,}")
_COMMIT_RE: Final = re.compile(r"[0-9a-f]{40}")
_DATA_DIR: Final = "src/eta_tsopt/library/data"
_PACKAGE_TABLES: Final = ("motif_priors.json", "conserved_cores.json")

# Fault kinds the model validators also raise on, so their ``schema`` report would be a repeat.
_MOTIF_MODEL_KINDS: Final = frozenset({"key", "kind_mismatch", "bounds", "provenance", "uncited"})
_CORE_MODEL_KINDS: Final = frozenset({"smarts", "provenance", "approved_without_record"})

TableName = Literal["motifs", "cores", "sources"]
PathArg = str | Path | None


# --------------------------------------------------------------------------- report


@dataclass(frozen=True)
class Finding:
    """One fault in a table.

    Attributes:
        table: ``motifs``, ``cores`` or ``sources`` (the ledger).
        item: The motif key or template id, the source DOI, or ``entries[i]`` / ``templates[i]``
            / ``gaps[i]`` / ``sources[i]`` when there is none.
        kind: One of ``not_object``, ``schema``, ``key``, ``kind_mismatch``, ``bounds``,
            ``provenance``, ``uncited``, ``approved_without_record``, ``record_without_approved``,
            ``smarts``, ``atom_overlap``, ``duplicate``, ``gap_collision``, ``ledger``,
            ``commercial``, ``comparison`` (a bad comparison, or one with no entry on its key) or
            ``degenerate`` (a ``computed`` entry whose IQR is 0).
        detail: What is wrong.
    """

    table: TableName
    item: str
    kind: str
    detail: str


@dataclass(frozen=True)
class LibraryReport:
    """The outcome of ``validate_library``.

    Attributes:
        findings: Every fault found, motifs first.
        counts: ``organic``, ``organometallic``, ``organometallic_bonds``, ``cores``,
            ``families``.
        categories: Organic bonds by element pair and action, organic angles and dihedrals.
        targets: ``HANDOFF_TARGETS``.
        targets_met: Whether each target's count reaches it.
        ok: No findings; the targets play no part.
    """

    findings: tuple[Finding, ...]
    counts: Mapping[str, int]
    categories: Mapping[str, int]
    targets: Mapping[str, int]
    targets_met: Mapping[str, bool]
    ok: bool

    def lines(self, *, categories: bool = False) -> list[str]:
        """Return the ``VALIDATE`` lines; ``categories`` adds one line per category."""
        out = [
            f"VALIDATE finding {f.table} {f.item} {f.kind} {' '.join(f.detail.split())}"
            for f in self.findings
        ]
        out.append("VALIDATE counts " + " ".join(f"{k}={v}" for k, v in self.counts.items()))
        out.append(
            "VALIDATE targets "
            + " ".join(f"{k}={'met' if v else 'unmet'}" for k, v in self.targets_met.items())
        )
        if categories:
            out.extend(
                f"VALIDATE category {k}={self.categories[k]}" for k in sorted(self.categories)
            )
        return out


# --------------------------------------------------------------------------- readers


def _read_table(path: PathArg, name: str, schema: str, rows_key: str) -> dict[str, Any]:
    """Read one table file as raw JSON and apply the raise list (F13).

    Raises:
        OSError: If the file cannot be read.
        ValueError: If it is not JSON, not an object, has another schema tag, or ``rows_key``,
            ``gaps`` or (motifs) a present ``comparisons`` is not a list.
    """
    if path is None:
        data = (resources.files("eta_tsopt.library") / "data" / name).read_bytes()
    else:
        data = Path(path).read_bytes()
        name = Path(path).name
    try:
        obj = json.loads(data.decode("utf-8"))
    except ValueError as exc:
        raise ValueError(f"{name}: not valid JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"{name}: the top level must be an object")
    if obj.get("schema") != schema:
        raise ValueError(f"{name}: schema {obj.get('schema')!r}; expected {schema!r}")
    for key in (rows_key, "gaps"):
        if not isinstance(obj.get(key), list):
            raise ValueError(f"{name}: {key!r} is missing or not a list")
    if schema == TABLE_SCHEMA and "comparisons" in obj and not isinstance(obj["comparisons"], list):
        raise ValueError(f"{name}: 'comparisons' is not a list")
    return obj


# --------------------------------------------------------------------------- checks


def _finite(value: object) -> bool:
    """Return whether ``value`` is a number a float can hold."""
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and abs(value) <= sys.float_info.max
    )


def _model_findings(
    exc: ValidationError, found: set[str], covered: frozenset[str]
) -> list[tuple[str, str]]:
    """Turn a ``ValidationError`` into findings, leaving out what a named check already reported.

    A field error is always reported. A model-level error is dropped when a check of ``covered``
    already named the item's fault.
    """
    out: list[tuple[str, str]] = []
    for error in exc.errors():
        where = ".".join(str(part) for part in error["loc"])
        message = error["msg"]
        if not where and "cannot be parsed by RDKit" in message:
            if "smarts" not in found:
                out.append(("smarts", message))
        elif where or not found & covered:
            out.append(("schema", f"{where}: {message}" if where else message))
    return out


def _approval(approved: object, schemes: Sequence[str], complete: bool) -> list[tuple[str, str]]:
    """Check the ``approved`` flag against the records; ``complete`` means every record parsed."""
    if approved is True and "approved" not in schemes and complete:
        return [("approved_without_record", "approved=True but no 'approved' record")]
    if approved is False and "approved" in schemes:
        return [("record_without_approved", "an 'approved' record but approved=False")]
    return []


def _schemes(records: object, parse: Any) -> tuple[list[str], list[tuple[str, str]]]:
    """Parse every record; return the schemes of the good ones and a finding per bad one."""
    schemes: list[str] = []
    faults: list[tuple[str, str]] = []
    if not isinstance(records, list):
        return schemes, faults
    for index, record in enumerate(records):
        if not isinstance(record, str):
            continue  # the model reports a record that is not a string
        try:
            schemes.append(str(parse(record)["scheme"]))
        except ValueError as exc:
            faults.append(("provenance", f"record {index}: {exc}"))
    return schemes, faults


def _check_motif(
    raw: Mapping[str, Any], *, allow_synthetic: bool
) -> tuple[MotifEntry | None, list[tuple[str, str]]]:
    faults: list[tuple[str, str]] = []
    key, kind = raw.get("motif_key"), raw.get("primitive_kind")
    if isinstance(key, str):
        try:
            parsed = parse_key(key)
        except ValueError as exc:
            faults.append(("key", str(exc)))
        else:
            if kind in ("bond", "angle", "dihedral") and parsed.kind != kind:
                faults.append(("kind_mismatch", f"a {parsed.kind} key on a {kind} entry"))
    low, mid, high = raw.get("min_bound"), raw.get("median_val"), raw.get("max_bound")
    if _finite(low) and _finite(mid) and _finite(high) and not low < mid < high:  # type: ignore[operator]
        faults.append(("bounds", f"need min < median < max, got {low}, {mid}, {high}"))
    records = raw.get("provenance")
    schemes, bad = _schemes(records, parse_provenance)
    faults.extend(bad)
    # A record that does not parse might have been the citation or the approval.
    complete = not bad
    cited = (
        {"lit", "mined", "computed_ts", "computed", "synthetic"}
        if allow_synthetic
        else {"lit", "mined", "computed_ts", "computed"}
    )
    if isinstance(records, list) and complete and not cited & set(schemes):
        faults.append(("uncited", f"no citing record among schemes {schemes}"))
    faults.extend(_approval(raw.get("approved", False), schemes, complete))
    try:
        entry = MotifEntry.model_validate(raw)
    except ValidationError as exc:
        found = {k for k, _ in faults}
        return None, faults + _model_findings(exc, found, _MOTIF_MODEL_KINDS)
    return entry, faults


def _overlaps(coords: object) -> list[tuple[str, str]]:
    if not isinstance(coords, list):
        return []
    rows = [
        (i, row)
        for i, row in enumerate(coords)
        if isinstance(row, list) and len(row) == 3 and all(_finite(v) for v in row)
    ]
    out: list[tuple[str, str]] = []
    for (i, a), (j, b) in combinations(rows, 2):
        distance = math.dist(a, b)
        if distance < CORE_ATOM_MIN_SEP_ANG:
            out.append(("atom_overlap", f"atoms {i} and {j} are {distance:.6f} Angstrom apart"))
    return out


def _check_core(raw: Mapping[str, Any]) -> tuple[CoreTemplate3D | None, list[tuple[str, str]]]:
    faults: list[tuple[str, str]] = []
    smarts = raw.get("core_smarts")
    if isinstance(smarts, str) and Chem.MolFromSmarts(smarts) is None:
        faults.append(("smarts", f"RDKit cannot parse {smarts!r}"))
    faults.extend(_overlaps(raw.get("core_coords")))
    schemes, bad = _schemes(raw.get("provenance"), parse_core_record)
    faults.extend(bad)
    faults.extend(_approval(raw.get("approved"), schemes, not bad))
    try:
        template = CoreTemplate3D.model_validate(raw)
    except ValidationError as exc:
        found = {k for k, _ in faults}
        return None, faults + _model_findings(exc, found, _CORE_MODEL_KINDS)
    return template, faults


def _check_rows(
    table: TableName,
    rows: Sequence[Any],
    gaps: Sequence[Any],
    *,
    rows_key: str,
    id_key: str,
    gap_key: str,
    allow_synthetic: bool = False,
) -> tuple[list[Any], list[Finding]]:
    """Check one table; return the first valid model per id and every finding."""
    findings: list[Finding] = []
    models: list[Any] = []
    seen: set[str] = set()
    for index, raw in enumerate(rows):
        item = f"{rows_key}[{index}]"
        if not isinstance(raw, dict):
            findings.append(Finding(table, item, "not_object", "the entry is not an object"))
            continue
        name = raw.get(id_key)
        repeated = False
        if isinstance(name, str):
            item = name
            repeated = name in seen
            seen.add(name)
            if repeated:
                findings.append(Finding(table, item, "duplicate", f"{id_key} appears again"))
        model: MotifEntry | CoreTemplate3D | None
        if table == "motifs":
            model, faults = _check_motif(raw, allow_synthetic=allow_synthetic)
        else:
            model, faults = _check_core(raw)
        findings.extend(Finding(table, item, kind, detail) for kind, detail in faults)
        if model is not None and not repeated:
            models.append(model)
    for gap in gaps:
        name = gap.get(gap_key) if isinstance(gap, dict) else None
        if isinstance(name, str) and name in seen:
            detail = "a gap names an entry that is in the table"
            findings.append(Finding(table, name, "gap_collision", detail))
    return models, findings


def _comparison_findings(
    raw: Mapping[str, Any], entries: Sequence[MotifEntry], *, allow_synthetic: bool
) -> tuple[list[MotifEntry], list[Finding]]:
    """Check the ``comparisons`` of a motif table: never counted, never a citation of a key.

    A bad comparison entry, a comparison whose key has no entry, and one on a gap key are each a
    ``comparison`` finding. A ``computed`` entry with an IQR of 0 is a ``degenerate`` finding
    (F14).
    """
    findings: list[Finding] = []
    for entry in entries:
        for rec in entry.records():
            if rec["scheme"] == "computed" and entry.iqr_val == 0.0:
                findings.append(
                    Finding("motifs", entry.motif_key, "degenerate", "a computed entry with IQR 0")
                )
    keys = {e.motif_key for e in entries}
    gap_keys = {g.get("key") for g in raw["gaps"] if isinstance(g, dict)}
    kept: list[MotifEntry] = []
    for index, row in enumerate(raw.get("comparisons", [])):
        item = f"comparisons[{index}]"
        if not isinstance(row, dict):
            findings.append(
                Finding("motifs", item, "comparison", "the comparison is not an object")
            )
            continue
        if isinstance(row.get("motif_key"), str):
            item = row["motif_key"]
        model, faults = _check_motif(row, allow_synthetic=allow_synthetic)
        findings.extend(Finding("motifs", item, "comparison", f"{k}: {d}") for k, d in faults)
        if model is None:
            continue
        kept.append(model)
        if model.motif_key not in keys:
            findings.append(Finding("motifs", item, "comparison", "no entry on this key"))
        if model.motif_key in gap_keys:
            findings.append(Finding("motifs", item, "comparison", "on a gap key"))
    return kept, findings


# --------------------------------------------------------------------------- counts


def _count_motifs(
    entries: Sequence[MotifEntry],
) -> tuple[dict[str, int], dict[str, int]]:
    """Count the entries by class (F26) and the organic ones by category (F17)."""
    counts = {"organic": 0, "organometallic": 0, "organometallic_bonds": 0}
    categories: Counter[str] = Counter()
    for entry in entries:
        parsed = parse_key(entry.motif_key)
        elements = [d[0] for d in parsed.descriptors]
        if getattr(parsed, "context", None) is None and set(elements) <= _ORGANIC_ELEMENTS:
            if entry.sample_count < _ORGANIC_MIN_SAMPLES:
                continue
            counts["organic"] += 1
            if parsed.kind == "bond":
                categories[f"bond {'-'.join(sorted(elements))} {parsed.action}"] += 1
            else:
                categories["angle" if parsed.kind == "angle" else _DIHEDRAL_CATEGORY] += 1
            continue
        scheme = next(
            (str(r["scheme"]) for r in entry.records() if r["scheme"] in SCHEME_FLOORS), ""
        )
        if scheme and entry.sample_count >= SCHEME_FLOORS[scheme]:
            counts["organometallic"] += 1
            counts["organometallic_bonds"] += parsed.kind == "bond"
    return counts, dict(categories)


def _count_cores(templates: Sequence[CoreTemplate3D]) -> dict[str, int]:
    """Count the templates holding a transition metal and their metal families."""
    cores = 0
    families: set[str] = set()
    for template in templates:
        metals = {s for s in template.core_symbols if ATOMIC_NUMBERS[s] in _TRANSITION_Z}
        if metals:
            cores += 1
            families |= {"Pt/Ir" if m in ("Pt", "Ir") else m for m in metals}
    return {"cores": cores, "families": len(families)}


_FLAG_FIELDS: Final = (("derived_from_nc", "nc"), ("nd", "nd"), ("sa", "sa"))


def _item_source_findings(
    table: TableName,
    name: str,
    item: MotifEntry | CoreTemplate3D,
    rows: Mapping[str, SourceRow],
    *,
    full: bool,
) -> list[Finding]:
    """Check one item's ``source`` records against what its citing records derive and the ledger.

    A ``B_facts`` record needs the repository to derive, so only its DOI and flags are checked
    here; ``tools/backfill_sources.py --check`` derives it.
    """
    records = item.records()
    source = [r for r in records if r["scheme"] == "source"]
    if not source and not full:
        return []
    out: list[Finding] = []
    expected = citing_pairs(records)
    direct = [(str(r["source_doi"]), str(r["ingestion_track"])) for r in source]
    direct = [p for p in direct if p[1] in ("A_direct", "A_stats")]
    if expected and not source:
        out.append(
            Finding(
                table,
                name,
                "provenance",
                f"cites {[d for d, _ in expected]} but has no source record",
            )
        )
    elif set(direct) != set(expected) or len(direct) != len(set(direct)):
        out.append(
            Finding(
                table,
                name,
                "provenance",
                f"source records {sorted(direct)} differ from what the citing records derive "
                f"{expected}",
            )
        )
    for rec in source:
        doi = str(rec["source_doi"])
        row = rows.get(doi)
        if row is None:
            out.append(Finding(table, name, "ledger", f"source DOI {doi} has no ledger row"))
            continue
        wrong = [f for f, attr in _FLAG_FIELDS if rec[f] != getattr(row, attr)]
        if rec["source_license"] != row.licence:
            wrong.append("source_license")
        if wrong:
            out.append(
                Finding(
                    table,
                    name,
                    "provenance",
                    f"source record for {doi} differs from the ledger: {wrong}",
                )
            )
    return out


def _ledger_findings(
    entries: Sequence[MotifEntry],
    templates: Sequence[CoreTemplate3D],
    raw: Mapping[str, Any],
    *,
    full: bool,
    check_taken: bool,
    comparisons: Sequence[MotifEntry] = (),
) -> list[Finding]:
    """Check the ledger rows and every item's ``source`` records against them."""
    out: list[Finding] = []
    rows: dict[str, SourceRow] = {}
    for index, raw_row in enumerate(raw["sources"]):
        row, faults = check_row(raw_row)
        name = f"sources[{index}]"
        if isinstance(raw_row, dict) and isinstance(raw_row.get("doi"), str):
            name = raw_row["doi"]
        out.extend(Finding("sources", name, "ledger", fault) for fault in faults)
        if row is None:
            continue
        if row.doi in rows:
            out.append(Finding("sources", row.doi, "ledger", "the DOI appears again"))
        else:
            rows[row.doi] = row
    for entry in [*entries, *comparisons]:
        out.extend(_item_source_findings("motifs", entry.motif_key, entry, rows, full=full))
    for template in templates:
        out.extend(_item_source_findings("cores", template.template_id, template, rows, full=full))
    if full and check_taken:
        counts = source_counts([*entries, *comparisons, *templates])
        for doi, row in rows.items():
            if counts.get(doi, 0) != row.taken:
                detail = f"taken={row.taken} but {counts.get(doi, 0)} items carry a source record"
                out.append(Finding("sources", doi, "ledger", detail))
    return out


def _has_source(items: Sequence[MotifEntry | CoreTemplate3D]) -> bool:
    return any(r["scheme"] == "source" for item in items for r in item.records())


def _validate_raw(
    motifs: Mapping[str, Any],
    cores: Mapping[str, Any],
    *,
    allow_synthetic: bool,
    sources_path: PathArg,
    full: bool,
    check_taken: bool = True,
) -> LibraryReport:
    entries, motif_findings = _check_rows(
        "motifs",
        motifs["entries"],
        motifs["gaps"],
        rows_key="entries",
        id_key="motif_key",
        gap_key="key",
        allow_synthetic=allow_synthetic,
    )
    templates, core_findings = _check_rows(
        "cores",
        cores["templates"],
        cores["gaps"],
        rows_key="templates",
        id_key="template_id",
        gap_key="template_id",
    )
    comparisons, comparison_findings = _comparison_findings(
        motifs, entries, allow_synthetic=allow_synthetic
    )
    motif_findings = [*motif_findings, *comparison_findings]
    ledger_findings: list[Finding] = []
    if full or sources_path is not None or _has_source([*entries, *comparisons, *templates]):
        raw = read_ledger_raw(sources_path)
        ledger_findings = _ledger_findings(
            entries, templates, raw, full=full, check_taken=check_taken, comparisons=comparisons
        )
    counts, categories = _count_motifs(entries)
    counts.update(_count_cores(templates))
    findings = (*motif_findings, *core_findings, *ledger_findings)
    return LibraryReport(
        findings=findings,
        counts=MappingProxyType(counts),
        categories=MappingProxyType(categories),
        targets=HANDOFF_TARGETS,
        targets_met=MappingProxyType({k: counts[k] >= v for k, v in HANDOFF_TARGETS.items()}),
        ok=not findings,
    )


def validate_library(
    motif_path: PathArg = None,
    cores_path: PathArg = None,
    *,
    allow_synthetic: bool = False,
    sources_path: PathArg = None,
) -> LibraryReport:
    """Check every entry of both tables and count them against the handoff's targets.

    The source ledger is checked too. The ledger checks (``provenance`` and ``ledger`` findings)
    run in full when both table paths are ``None`` (the shipped tables) or ``sources_path`` is
    given. Otherwise only an item that carries ``source`` records is checked, against the shipped
    ledger, so a synthetic table with none validates as it always did.

    Args:
        motif_path: A motif table file; ``None`` reads the shipped package file.
        cores_path: A core table file; ``None`` reads the shipped package file.
        allow_synthetic: Count a ``synthetic`` record as a motif's citation (tests only).
        sources_path: A ledger file; ``None`` reads the shipped package file.

    Returns:
        The report. Faults in entries are findings, never exceptions.

    Raises:
        OSError: If a file cannot be read.
        ValueError: If a file is not JSON, not an object, has another schema tag, lacks a list
            under ``entries``/``templates``/``sources`` or ``gaps``, or has a ``comparisons``
            that is not a list.
    """
    motifs = _read_table(motif_path, "motif_priors.json", TABLE_SCHEMA, "entries")
    cores = _read_table(cores_path, "conserved_cores.json", CORES_SCHEMA, "templates")
    full = (motif_path is None and cores_path is None) or sources_path is not None
    return _validate_raw(
        motifs, cores, allow_synthetic=allow_synthetic, sources_path=sources_path, full=full
    )


# --------------------------------------------------------------------------- commercial filter


@dataclass(frozen=True)
class Dropped:
    """One item the commercial filter removed.

    Attributes:
        table: ``motifs`` or ``cores``.
        item: The motif key or template id.
        doi: The restricted source DOI(s) behind it, comma-joined when there are several.
        reasons: Why they are restricted (``restricted``'s reasons; ``ledger:no-row`` when the
            DOI has no ledger row).
    """

    table: TableName
    item: str
    doi: str
    reasons: tuple[str, ...]


def _restricted_sources(
    item: MotifEntry | CoreTemplate3D, ledger: Ledger
) -> tuple[list[str], tuple[str, ...]]:
    """Return the restricted DOIs among an item's ``source`` records and their reasons."""
    dois: set[str] = set()
    reasons: set[str] = set()
    for rec in item.records():
        if rec["scheme"] != "source":
            continue
        doi = str(rec["source_doi"])
        row = ledger.get(doi)
        why = ("ledger:no-row",) if row is None else restricted(row)
        if why:
            dois.add(doi)
            reasons.update(why)
    rank = {"nc": 0, "nd": 1, "sa": 2}
    return sorted(dois), tuple(sorted(reasons, key=lambda r: (rank.get(r, 3), r)))


def drop_nc(
    motifs: MotifTable, cores: CoreTable, ledger: Ledger
) -> tuple[MotifTable, CoreTable, tuple[Dropped, ...]]:
    """Drop every item derived from a restricted source: the one commercial filter.

    An item is dropped when any of its ``source`` records names a restricted ledger row (NC, ND,
    SA, or a licence outside ``COMMERCIAL_SAFE_LICENCES``) or a DOI with no row. Gaps are kept.
    A comparison is an item too (``comparison:<key>`` in ``Dropped.item``): it goes when its own
    source is restricted, and when the entry on its key went, since a comparison needs one.
    It never passes a citing item by omission: an item with a ``lit`` or ``mined`` record and no
    ``source`` record is kept here and reported by ``commercial_findings``. An item whose records
    are only Eta-TSOpt's own computed kinds is no finding; ``tools/backfill_sources.py --check``
    proves that no source steered it.

    Args:
        motifs: The motif table.
        cores: The core table.
        ledger: The source ledger.

    Returns:
        The two filtered tables and one ``Dropped`` per removed item, motifs first.
    """
    dropped: list[Dropped] = []
    kept_entries: list[MotifEntry] = []
    for entry in motifs.entries:
        dois, reasons = _restricted_sources(entry, ledger)
        if dois:
            dropped.append(Dropped("motifs", entry.motif_key, ",".join(dois), reasons))
        else:
            kept_entries.append(entry)
    kept_keys = {e.motif_key for e in kept_entries}
    kept_comparisons: list[MotifEntry] = []
    for comparison in motifs.comparisons:
        dois, reasons = _restricted_sources(comparison, ledger)
        if dois:
            dropped.append(
                Dropped("motifs", f"comparison:{comparison.motif_key}", ",".join(dois), reasons)
            )
        elif comparison.motif_key not in kept_keys:
            dropped.append(
                Dropped("motifs", f"comparison:{comparison.motif_key}", "", ("no-entry",))
            )
        else:
            kept_comparisons.append(comparison)
    kept_templates: list[CoreTemplate3D] = []
    for template in cores.templates:
        dois, reasons = _restricted_sources(template, ledger)
        if dois:
            dropped.append(Dropped("cores", template.template_id, ",".join(dois), reasons))
        else:
            kept_templates.append(template)
    return (
        MotifTable(kept_entries, motifs.gaps, allow_synthetic=True, comparisons=kept_comparisons),
        CoreTable(kept_templates, cores.gaps, allow_synthetic=True),
        tuple(dropped),
    )


def commercial_findings(
    motifs: MotifTable, cores: CoreTable, ledger: Ledger
) -> tuple[Finding, ...]:
    """Return the ``commercial`` findings of (filtered) tables.

    One for an item with a ``lit`` or ``mined`` record and no ``source`` record, and one for a
    ``source`` record whose ledger row is restricted or missing. An item with only ``computed``
    or ``computed_ts`` records passes: ``tools/backfill_sources.py --check`` proves that no
    source steered it (TJ, "Option A").
    """
    out: list[Finding] = []
    pools: tuple[tuple[TableName, Sequence[MotifEntry | CoreTemplate3D]], ...] = (
        ("motifs", (*motifs.entries, *motifs.comparisons)),
        ("cores", cores.templates),
    )
    for table, items in pools:
        for item in items:
            name = item.motif_key if isinstance(item, MotifEntry) else item.template_id
            records = item.records()
            schemes = {r["scheme"] for r in records}
            if schemes & {"lit", "mined"} and "source" not in schemes:
                out.append(
                    Finding(table, name, "commercial", "cites a source but has no source record")
                )
            dois, _ = _restricted_sources(item, ledger)
            if dois:
                out.append(
                    Finding(table, name, "commercial", f"a restricted source remains: {dois}")
                )
    return tuple(out)


def commercial_report(
    motif_path: PathArg = None,
    cores_path: PathArg = None,
    sources_path: PathArg = None,
    *,
    categories: bool = False,
) -> tuple[list[str], bool]:
    """Run the commercial filter on the tables and validate what is left; write nothing.

    Args:
        motif_path: A motif table file; ``None`` reads the shipped package file.
        cores_path: A core table file; ``None`` reads the shipped package file.
        sources_path: A ledger file; ``None`` reads the shipped package file.
        categories: Add the ``VALIDATE category`` lines.

    Returns:
        The output lines (``COMMERCIAL drop`` per item, one ``COMMERCIAL dropped`` summary, then
        the ``VALIDATE`` lines of the filtered tables with the ``commercial`` findings) and
        whether there is no finding.

    Raises:
        OSError: If a file cannot be read.
        ValueError: If a table or the ledger does not load.
    """
    motifs = load_motifs(motif_path)
    cores = CoreTable.load_shipped() if cores_path is None else CoreTable.load(cores_path)
    ledger = Ledger.load(sources_path)
    kept_motifs, kept_cores, dropped = drop_nc(motifs, cores, ledger)
    lines = [f"COMMERCIAL drop {d.item} doi={d.doi} reasons={','.join(d.reasons)}" for d in dropped]
    n_comparisons = sum(d.item.startswith("comparison:") for d in dropped)
    n_entries = sum(d.table == "motifs" for d in dropped) - n_comparisons
    n_cores = len(dropped) - n_entries - n_comparisons
    extra_count = f" comparisons={n_comparisons}" if n_comparisons else ""
    lines.append(
        f"COMMERCIAL dropped entries={n_entries} cores={n_cores}{extra_count} "
        f"kept entries={len(kept_motifs)} cores={len(kept_cores.templates)}"
    )
    report = _validate_raw(
        json.loads(kept_motifs.to_json()),
        json.loads(kept_cores.to_json()),
        allow_synthetic=False,
        sources_path=sources_path,
        full=True,
        check_taken=False,
    )
    extra = commercial_findings(kept_motifs, kept_cores, ledger)
    report = replace(report, findings=(*report.findings, *extra), ok=report.ok and not extra)
    lines.extend(report.lines(categories=categories))
    return lines, report.ok


def load_motifs(motif_path: PathArg = None) -> MotifTable:
    """Load a motif table file; ``None`` reads the shipped package file.

    Raises:
        OSError: If the file cannot be read.
        ValueError: If the table does not load.
    """
    if motif_path is None:
        source = resources.files("eta_tsopt.library") / "data" / "motif_priors.json"
        with resources.as_file(source) as shipped:
            return MotifTable.load(shipped)
    return MotifTable.load(motif_path)


# --------------------------------------------------------------------------- inspect


def _fmt(value: float | int | str | None) -> str:
    if value is None:
        return "-"
    return f"{value:.6f}" if isinstance(value, float) else str(value)


@dataclass(frozen=True)
class PriorRow:
    """What the motif table holds for one primitive of the reaction; a miss is all ``None``.

    Attributes:
        kind: ``bond``, ``angle`` or ``dihedral``.
        atoms: 0-based atom indices in the key's orientation.
        key: The motif key looked up.
        level: The fallback level that hit, or ``None``.
        seeding: ``level == 1``, the level Tier 1.5 seeds from.
        median_val: Angstrom or radians.
        iqr_val: The spread.
        min_bound: Lower bound, or ``None``.
        max_bound: Upper bound, or ``None``.
        sample_count: Observations behind the value.
        slope: The Hammond slope, or ``"insufficient"`` when the citing record says so.
        shifted: The median shifted by ``slope * delta_e``, clipped to the bounds; the median
            when the slope is insufficient; ``None`` without a reaction energy.
        scheme: Scheme of the first citing record.
        theory: Theory of that record.
    """

    kind: str
    atoms: tuple[int, ...]
    key: str
    level: int | None
    seeding: bool
    median_val: float | None = None
    iqr_val: float | None = None
    min_bound: float | None = None
    max_bound: float | None = None
    sample_count: int | None = None
    slope: float | Literal["insufficient"] | None = None
    shifted: float | None = None
    scheme: str | None = None
    theory: str | None = None


@dataclass(frozen=True)
class CompareRow:
    """A comparison on a primitive's key: held beside the seeding value, never seeded (F29).

    Attributes:
        key: The motif key.
        median_val: The comparison's value.
        sample_count: Observations behind it.
        scheme: Scheme of its first citing record.
        theory: Theory of that record.
    """

    key: str
    median_val: float
    sample_count: int
    scheme: str
    theory: str


@dataclass(frozen=True)
class CoreRow:
    """One core template's fit to the reactant, with the router's eligibility rule.

    Attributes:
        template_id: The template.
        n_matches: Substructure matches found.
        fit_rmsd: RMSD of the picked match in Angstrom, ``None`` without a match.
        eligible: Whether Tier 1 could use the template.
        reason: ``None`` when eligible, else ``no_match``, ``truncated``, ``fit_rmsd`` or
            ``active_mismatch``.
    """

    template_id: str
    n_matches: int
    fit_rmsd: float | None
    eligible: bool
    reason: str | None


@dataclass(frozen=True)
class PriorReport:
    """The outcome of ``inspect_reaction_priors``.

    Attributes:
        priors: One row per primitive: bonds, angles, dihedrals, in diff order.
        cores: One row per template, in table order.
    """

    priors: tuple[PriorRow, ...]
    cores: tuple[CoreRow, ...]
    comparisons: tuple[CompareRow, ...] = ()

    def lines(self) -> list[str]:
        """Return the ``PRIOR``, ``COMPARE`` and ``CORE`` lines, floats with 6 decimals.

        A ``COMPARE`` line follows the ``PRIOR`` line of the primitive whose key it sits on.
        """
        out: list[str] = []
        for r in self.priors:
            out.append(
                f"PRIOR {r.kind} {'-'.join(map(str, r.atoms))} {r.key} "
                f"level={'miss' if r.level is None else r.level} seeding={r.seeding} "
                f"median={_fmt(r.median_val)} iqr={_fmt(r.iqr_val)} n={_fmt(r.sample_count)} "
                f"slope={_fmt(r.slope)} scheme={_fmt(r.scheme)} theory={_fmt(r.theory)}"
            )
            out.extend(
                f"COMPARE {c.key} scheme={c.scheme} theory={c.theory} "
                f"median={_fmt(c.median_val)} n={c.sample_count}"
                for c in self.comparisons
                if c.key == r.key
            )
        out.extend(
            f"CORE {c.template_id} n_matches={c.n_matches} fit_rmsd={_fmt(c.fit_rmsd)} "
            f"eligible={c.eligible} reason={_fmt(c.reason)}"
            for c in self.cores
        )
        return out


def _structure(source: Molecule | str | Path) -> tuple[tuple[str, ...], list[list[float]]]:
    if isinstance(source, Molecule):
        return tuple(source.symbols), source.coordinates
    symbols, positions, _ = _read_xyz(Path(source))
    return tuple(symbols), positions.tolist()


def _prior_row(
    item: ActivePrimitive, table: MotifTable, max_level: int, delta_e: float | None
) -> PriorRow:
    hit = table.lookup(item.key, max_level=max_level)
    kind, atoms = item.primitive.kind, tuple(item.primitive.atoms)
    entry = hit.entry
    if entry is None:
        return PriorRow(kind, atoms, item.key, None, False)
    citing = next((r for r in entry.records() if r["scheme"] in SCHEME_FLOORS), {})
    slope: float | Literal["insufficient"] = (
        "insufficient" if citing.get("slope") == "insufficient" else entry.hammond_slope
    )
    shifted = None
    if delta_e is not None:
        shifted = entry.median_val
        if slope != "insufficient":
            # seed.py's A6b: shift, then clip to the bounds that are set.
            shifted += slope * delta_e
            if entry.min_bound is not None:
                shifted = max(shifted, entry.min_bound)
            if entry.max_bound is not None:
                shifted = min(shifted, entry.max_bound)
    scheme, theory = citing.get("scheme"), citing.get("theory")
    return PriorRow(
        kind,
        atoms,
        item.key,
        hit.level,
        hit.level == 1,
        entry.median_val,
        entry.iqr_val,
        entry.min_bound,
        entry.max_bound,
        entry.sample_count,
        slope,
        shifted,
        None if scheme is None else str(scheme),
        None if theory is None else str(theory),
    )


def _first_citing(entry: MotifEntry) -> tuple[str, str]:
    """Return the scheme and theory of an entry's first citing record (``-`` if none)."""
    citing = next((r for r in entry.records() if r["scheme"] in SCHEME_FLOORS), {})
    return str(citing.get("scheme", "-")), str(citing.get("theory", "-"))


def _core_row(
    match: CoreMatch, template: CoreTemplate3D, required: set[tuple[int, ...]]
) -> CoreRow:
    """Apply the router's eligibility rule (``router.universal``) to one match."""
    reason = None
    if not match.matched:
        reason = "no_match"
    elif match.truncated:
        reason = "truncated"
    elif not match.fit_rmsd <= CORE_FIT_RMSD_MAX_ANG:
        reason = "fit_rmsd"
    elif required != {
        tuple(sorted(match.atom_map[a] for a in p.atoms)) for p in template.active_primitives
    }:
        reason = "active_mismatch"
    fit = match.fit_rmsd if math.isfinite(match.fit_rmsd) else None
    return CoreRow(template.template_id, match.n_matches, fit, reason is None, reason)


def inspect_reaction_priors(
    reactant: Molecule | str | Path,
    product: Molecule | str | Path,
    *,
    motif_path: PathArg = None,
    cores_path: PathArg = None,
    delta_e_rxn_eh: float | None = None,
    max_level: int = 1,
) -> PriorReport:
    """Look up what the tables hold for one reaction; no calculator, nothing written.

    Args:
        reactant: A ``Molecule`` or an XYZ file.
        product: The same atoms in the same order.
        motif_path: A motif table file; ``None`` reads the shipped package file.
        cores_path: A core table file; ``None`` reads the shipped package file.
        delta_e_rxn_eh: Reaction energy in Hartree, for the shifted values.
        max_level: Deepest lookup level; 1 is the level Tier 1.5 seeds from.

    Returns:
        The report.

    Raises:
        OSError: If a file cannot be read.
        ValueError: If ``max_level`` is not a lookup level, ``delta_e_rxn_eh`` is not finite,
            the two structures differ in their element sequence, no bond changes, or a table or
            XYZ file does not load.
    """
    if max_level not in LOOKUP_LEVELS:
        raise ValueError(f"max_level must be one of {LOOKUP_LEVELS}")
    if delta_e_rxn_eh is not None and not math.isfinite(delta_e_rxn_eh):
        raise ValueError(f"delta_e_rxn_eh must be finite, got {delta_e_rxn_eh}")
    symbols, x_r = _structure(reactant)
    other, x_p = _structure(product)
    if symbols != other:
        raise ValueError("reactant and product differ in atom count or element sequence")
    table = load_motifs(motif_path)
    core_table = CoreTable.load_shipped() if cores_path is None else CoreTable.load(cores_path)
    diff = diff_reactant_product(symbols, x_r, x_p)
    priors = tuple(
        _prior_row(item, table, max_level, delta_e_rxn_eh)
        for item in (*diff.bonds, *diff.angles, *diff.dihedrals)
    )
    required = {tuple(sorted(e)) for e in (*diff.forming, *diff.breaking)}
    cores = tuple(
        _core_row(match_core(symbols, x_r, t, required_bonds=required), t, required)
        for t in core_table.templates
    )
    compare = tuple(
        CompareRow(
            c.motif_key,
            c.median_val,
            c.sample_count,
            *_first_citing(c),
        )
        for c in table.comparisons
        if c.motif_key in {r.key for r in priors}
    )
    return PriorReport(priors, cores, compare)


def reaction_bond_atoms(
    reactant: Molecule | str | Path, product: Molecule | str | Path
) -> dict[str, tuple[tuple[int, int], ...]]:
    """Return, per bond key the reaction emits, the atom pairs that carry it, each sorted.

    The pairs are the changed bonds of ``diff_reactant_product`` (forming first, then breaking),
    sorted ascending. A key shared by two bonds (a symmetric reaction) lists both.

    Raises:
        OSError: If a file cannot be read.
        ValueError: If the structures differ in their element sequence or no bond changes.
    """
    symbols, x_r = _structure(reactant)
    other, x_p = _structure(product)
    if symbols != other:
        raise ValueError("reactant and product differ in atom count or element sequence")
    found: dict[str, list[tuple[int, int]]] = {}
    for item in diff_reactant_product(symbols, x_r, x_p).bonds:
        i, j = sorted(item.primitive.atoms)
        found.setdefault(item.key, []).append((i, j))
    return {key: tuple(sorted(pairs)) for key, pairs in found.items()}


def measure_bonds(
    xyz: str | Path, atoms: Sequence[Sequence[int]], *, decimals: int = 6
) -> list[float]:
    """Return the length in Angstrom of each ``[i, j]`` pair on an XYZ file, rounded.

    Raises:
        OSError: If the file cannot be read.
        ValueError: If the file does not load or an index is out of range.
    """
    symbols, positions, _ = _read_xyz(Path(xyz))
    coords = positions.tolist()
    out: list[float] = []
    for i, j in atoms:
        if not (0 <= i < len(symbols) and 0 <= j < len(symbols)):
            raise ValueError(f"atom pair [{i}, {j}] is outside the {len(symbols)} atoms")
        out.append(round(math.dist(coords[i], coords[j]), decimals))
    return out


# --------------------------------------------------------------------------- sign-off


@dataclass(frozen=True)
class SignOffOutcome:
    """What a sign-off did.

    Attributes:
        status: ``approved``; ``refused:<reason>`` with reason ``missing_key``,
            ``already_approved``, ``synthetic``, ``uncited``, ``bad_row``, ``bad_commit`` or
            ``bad_reviewer``; or ``locked`` / ``lock_unavailable`` when the lock was not had.
            Only ``approved`` writes the table.
        key: The motif key or template id asked for.
    """

    status: str
    key: str


def _check_table_path(table_path: Path, *, in_checkout: bool) -> None:
    """Refuse the installed package's tables, by file identity, unless in a checkout (F24c).

    Raises:
        OSError: If there is no such file, or git cannot be run.
        ValueError: If the path is a package table and the checkout mode does not cover it.
    """
    if not table_path.is_file():
        raise FileNotFoundError(f"no such file: {table_path}")
    data = Path(eta_tsopt.__file__).parent / "library" / "data"
    for name in _PACKAGE_TABLES:
        package = data / name
        if not (package.exists() and os.path.samefile(table_path, package)):
            continue
        if in_checkout:
            found = subprocess.run(
                ["git", "-C", str(table_path.parent), "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                check=False,
            )
            top = Path(found.stdout.rstrip("\n"))
            if found.returncode == 0 and table_path.resolve() == top / _DATA_DIR / name:
                return
        raise ValueError(
            f"package table: {table_path} is the installed {name}; only the checkout mode, "
            f"on <git toplevel>/{_DATA_DIR}/{name}, may write it"
        )


def _argument_refusal(reviewer: str, row: str, commit: str) -> str | None:
    if reviewer not in REVIEWERS:
        return "bad_reviewer"
    if _ROW_RE.fullmatch(row) is None:
        return "bad_row"
    if _COMMIT_RE.fullmatch(commit) is None:
        return "bad_commit"
    return None


def _entry_refusal(approved: bool, schemes: set[str], citing: set[str]) -> str | None:
    # ``uncited`` comes before ``already_approved``: a record alone, unflagged, cites nothing.
    if "synthetic" in schemes:
        return "synthetic"
    if not schemes & citing:
        return "uncited"
    if approved or "approved" in schemes:
        return "already_approved"
    return None


def _record(reviewer: str, row: str, commit: str) -> str:
    record = {"scheme": "approved", "by": REVIEWERS[reviewer], "commit": commit, "row": row}
    return json.dumps(record, sort_keys=True)


def approve_motif(
    table_path: str | Path,
    motif_key: str,
    *,
    reviewer: str = "tjmustard",
    row: str,
    commit: str,
    in_checkout: bool = False,
) -> SignOffOutcome:
    """Sign off one motif prior. TJ's command; nothing else calls it.

    Args:
        table_path: A motif table file.
        motif_key: The entry to approve.
        reviewer: A key of ``REVIEWERS``.
        row: The queue row that holds TJ's word.
        commit: The 40-hex HEAD the approval is made on top of.
        in_checkout: Allow the package table of a git checkout.

    Returns:
        The outcome; a refusal writes nothing.

    Raises:
        OSError: If a file cannot be read or written.
        ValueError: On a package table, or a table that does not load.
    """
    path = Path(table_path)
    _check_table_path(path, in_checkout=in_checkout)
    reason = _argument_refusal(reviewer, row, commit)
    if reason is not None:
        return SignOffOutcome(f"refused:{reason}", motif_key)
    target = path.resolve()  # replacing a symlink would leave the table itself unchanged
    try:
        with _locked(target):
            # The raw entry first: the loader raises on an uncited one instead of refusing it.
            rows = _read_table(target, target.name, TABLE_SCHEMA, "entries")["entries"]
            raw = next(
                (r for r in rows if isinstance(r, dict) and r.get("motif_key") == motif_key),
                None,
            )
            if raw is None:
                return SignOffOutcome("refused:missing_key", motif_key)
            entry = MotifEntry.model_validate(raw)
            reason = _entry_refusal(
                entry.approved,
                {str(r["scheme"]) for r in entry.records()},
                {"lit", "mined", "computed", "computed_ts"},
            )
            if reason is not None:
                return SignOffOutcome(f"refused:{reason}", motif_key)
            table = MotifTable.load(target, allow_synthetic=True)
            signed = MotifEntry.model_validate(
                {
                    **entry.model_dump(),
                    "approved": True,
                    "provenance": [*entry.provenance, _record(reviewer, row, commit)],
                }
            )
            entries = [signed if e.motif_key == motif_key else e for e in table.entries]
            rebuilt = MotifTable(
                entries, table.gaps, allow_synthetic=True, comparisons=table.comparisons
            )
            _write(target, rebuilt.to_json())
    except _Halt as halt:
        return SignOffOutcome(halt.status, motif_key)
    return SignOffOutcome("approved", motif_key)


def approve_template(
    table_path: str | Path,
    template_id: str,
    *,
    reviewer: str = "tjmustard",
    row: str,
    commit: str,
    in_checkout: bool = False,
) -> SignOffOutcome:
    """Sign off one core template. TJ's command; nothing else calls it.

    The arguments, outcome and errors are those of the motif sign-off, on a core table.
    """
    path = Path(table_path)
    _check_table_path(path, in_checkout=in_checkout)
    reason = _argument_refusal(reviewer, row, commit)
    if reason is not None:
        return SignOffOutcome(f"refused:{reason}", template_id)
    target = path.resolve()
    try:
        with _locked(target):
            rows = _read_table(target, target.name, CORES_SCHEMA, "templates")["templates"]
            raw = next(
                (r for r in rows if isinstance(r, dict) and r.get("template_id") == template_id),
                None,
            )
            if raw is None:
                return SignOffOutcome("refused:missing_key", template_id)
            template = CoreTemplate3D.model_validate(raw)
            reason = _entry_refusal(
                template.approved,
                {str(r["scheme"]) for r in template.records()},
                {"computed", "lit"},
            )
            if reason is not None:
                return SignOffOutcome(f"refused:{reason}", template_id)
            table = CoreTable.load(target, allow_synthetic=True)
            signed = CoreTemplate3D.model_validate(
                {
                    **template.model_dump(),
                    "approved": True,
                    "provenance": [*template.provenance, _record(reviewer, row, commit)],
                }
            )
            templates = [signed if t.template_id == template_id else t for t in table.templates]
            _write(target, CoreTable(templates, table.gaps, allow_synthetic=True).to_json())
    except _Halt as halt:
        return SignOffOutcome(halt.status, template_id)
    return SignOffOutcome("approved", template_id)


def approved_lines(motif_path: PathArg = None, cores_path: PathArg = None) -> list[str]:
    """Return one ``APPROVED`` line per entry flagged ``approved``, sorted, or ``APPROVED none``.

    A flagged entry with no readable ``approved`` record shows ``row=- commit=-``.

    Raises:
        OSError: If a file cannot be read.
        ValueError: On the raise list of ``validate_library``.
    """
    tables = (
        ("motif", motif_path, "motif_priors.json", TABLE_SCHEMA, "entries", "motif_key"),
        ("core", cores_path, "conserved_cores.json", CORES_SCHEMA, "templates", "template_id"),
    )
    out: list[str] = []
    for label, path, name, schema, rows_key, id_key in tables:
        for index, raw in enumerate(_read_table(path, name, schema, rows_key)[rows_key]):
            if not isinstance(raw, dict) or raw.get("approved") is not True:
                continue
            record: Mapping[str, Any] = {}
            records = raw.get("provenance")
            for text in records if isinstance(records, list) else []:
                try:
                    parsed = json.loads(text)
                except (TypeError, ValueError):
                    continue
                if isinstance(parsed, dict) and parsed.get("scheme") == "approved":
                    record = parsed
            out.append(
                f"APPROVED {label} {raw.get(id_key, f'{rows_key}[{index}]')} "
                f"row={record.get('row', '-')} commit={record.get('commit', '-')}"
            )
    return sorted(out) or ["APPROVED none"]


__all__ = [
    "CORE_ATOM_MIN_SEP_ANG",
    "HANDOFF_TARGETS",
    "REVIEWERS",
    "SCHEME_FLOORS",
    "CoreRow",
    "Dropped",
    "Finding",
    "LibraryReport",
    "PriorReport",
    "PriorRow",
    "SignOffOutcome",
    "approve_motif",
    "approve_template",
    "approved_lines",
    "commercial_findings",
    "commercial_report",
    "drop_nc",
    "inspect_reaction_priors",
    "load_motifs",
    "measure_bonds",
    "reaction_bond_atoms",
    "validate_library",
]
