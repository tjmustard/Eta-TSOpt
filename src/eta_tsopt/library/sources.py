"""The library source ledger, the per-item ``source`` records derived from it, and ``SOURCES.md``.

The ledger (``data/sources.json``) holds one row per source DOI: its citation, its licence and where
and when that licence was read, three restriction flags, TJ's per-dataset cap and how much TS took.
A ``source`` provenance record on a motif entry or a core template names the source the item came
from and copies the ledger's flags. ``derive_source_records`` builds those records and
``restricted`` is the one predicate every consumer (the commercial filter, ``validate`` and
``SOURCES.md``) calls.

Nothing here reads or prints a table value. The credits file says what was taken from each source
in fixed sentences filled with counts and keys only (mission release-0.7.0, section 5.21).
"""

from __future__ import annotations

import datetime
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from importlib import resources
from pathlib import Path
from typing import Any, Final, Literal, Self

from pydantic import BaseModel, ConfigDict, StrictBool, StrictInt, ValidationError, model_validator

from eta_tsopt.library.cores import CoreTable, CoreTemplate3D
from eta_tsopt.library.schema import MotifEntry, MotifTable
from eta_tsopt.library.snapshots import snapshot_file

SOURCES_SCHEMA: Final = "eta_tsopt.sources/1"
"""Schema tag of the source ledger file."""

COMMERCIAL_SAFE_LICENCES: Final = ("CC-BY-4.0", "CC0-1.0", "MIT")
"""Licences a commercial build may keep; the ``lit`` core whitelist, unchanged."""

_DOI_RE: Final = re.compile(r"^10\.\d{4,9}/\S+$")
_SHA256_RE: Final = re.compile(r"^[0-9a-f]{64}$")
_LICENCE_RE: Final = re.compile(
    r"^(LicenseRef-[A-Za-z0-9.-]+|none-stated|[A-Za-z0-9][A-Za-z0-9.+-]*)$"
)
_HOME_PARTS: Final = ("/home/", "/Users/", "/root/", "~/", "$HOME", "${HOME}")
_ROW_FIELDS: Final = (
    "doi",
    "paper_doi",
    "citation",
    "licence",
    "licence_read",
    "role",
    "nc",
    "nd",
    "sa",
    "cap",
    "taken",
    "total",
    "total_note",
)
_TRACK_ORDER: Final = ("A_direct", "A_stats", "B_facts")


# --------------------------------------------------------------------------- the ledger rows


def _no_home(text: str, what: str) -> None:
    if text.startswith(("/", "~")) or any(part in text for part in _HOME_PARTS):
        raise ValueError(f"{what} names a home or absolute path")


class LicenceRead(BaseModel):
    """Where, when and from which bytes a licence was read.

    Attributes:
        where: A capture file and its element, or a row; never a path under a home directory.
        date: ``YYYY-MM-DD``.
        capture_sha256: The sha256 of the bytes the licence was read from.
        row: The queue row that holds the capture or the decision (``qitem-...``).
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    where: str
    date: str
    capture_sha256: str
    row: str

    @model_validator(mode="after")
    def _check(self) -> Self:
        if not self.where.strip():
            raise ValueError("licence_read.where must not be empty")
        _no_home(self.where, "licence_read.where")
        try:
            datetime.date.fromisoformat(self.date)
        except ValueError as exc:
            raise ValueError("licence_read.date is not a real YYYY-MM-DD date") from exc
        if _SHA256_RE.match(self.capture_sha256) is None:
            raise ValueError("licence_read.capture_sha256 must be 64 lowercase hex characters")
        if not self.row.startswith("qitem-"):
            raise ValueError("licence_read.row must start with 'qitem-'")
        return self


class Cap(BaseModel):
    """TJ's per-dataset cap on what may be taken from an NC dataset (D4).

    Attributes:
        n: The most items that may be taken, ``>= 1``.
        row: The queue row that holds TJ's word (``qitem-...``).
        basis: What the number rests on.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    n: StrictInt
    row: str
    basis: str

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.n < 1:
            raise ValueError("cap.n must be an integer >= 1")
        if not self.row.startswith("qitem-"):
            raise ValueError("cap.row must start with 'qitem-'")
        if not self.basis.strip():
            raise ValueError("cap.basis must not be empty")
        return self


class SourceRow(BaseModel):
    """One source of the ledger.

    Attributes:
        doi: The DOI the records cite.
        paper_doi: The paper that describes a dataset, or ``None``.
        citation: Authors, title, venue and year as the capture prints them.
        licence: An SPDX id, a ``LicenseRef-`` id or ``none-stated``.
        licence_read: Where and when the licence was read.
        role: ``library`` (feeds shipped items) or ``heldout_local`` (evaluation only).
        nc: Non-commercial.
        nd: No derivatives.
        sa: Share-alike.
        cap: TJ's cap, or ``None``; ``cap_faults`` holds the rule for an NC row with ``taken > 0``.
        taken: How many items carry a ``source`` record with this DOI.
        total: How many items the source holds, or ``None``.
        total_note: Why ``total`` is ``None``; required then.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    doi: str
    paper_doi: str | None
    citation: str
    licence: str
    licence_read: LicenceRead
    role: Literal["library", "heldout_local"]
    nc: StrictBool
    nd: StrictBool
    sa: StrictBool
    cap: Cap | None
    taken: StrictInt
    total: StrictInt | None
    total_note: str | None

    @model_validator(mode="after")
    def _check(self) -> Self:
        if _DOI_RE.match(self.doi) is None:
            raise ValueError("doi is malformed")
        if self.paper_doi is not None and _DOI_RE.match(self.paper_doi) is None:
            raise ValueError("paper_doi is malformed")
        if not self.citation.strip():
            raise ValueError("citation must not be empty")
        if _LICENCE_RE.match(self.licence) is None:
            raise ValueError("licence must be an SPDX id, 'LicenseRef-<name>' or 'none-stated'")
        if self.taken < 0:
            raise ValueError("taken must be >= 0")
        if self.total is not None and self.total < 0:
            raise ValueError("total must be >= 0")
        if self.total is None and not (self.total_note or "").strip():
            raise ValueError("total_note is required when total is null")
        return self


def cap_faults(row: SourceRow) -> list[str]:
    """Return the cap-rule faults of a row (D4): an NC row that took items needs TJ's number.

    A row with ``nc`` true and ``taken > 0`` must have a ``cap`` whose ``row`` is a queue row and
    ``taken <= cap.n``. A row with ``nc`` false needs no cap.
    """
    if not (row.nc and row.taken > 0):
        return []
    if row.cap is None:
        return ["an nc row with taken > 0 needs a cap (TJ's number, D4)"]
    if row.taken > row.cap.n:
        return [f"taken {row.taken} exceeds cap.n {row.cap.n}"]
    return []


def restricted(row: SourceRow) -> tuple[str, ...]:
    """Return why a source is restricted for commercial use; empty when it is not.

    The reasons are ``nc``, ``nd``, ``sa`` and ``licence:<id>`` (a licence outside
    ``COMMERCIAL_SAFE_LICENCES``; ``none-stated`` is one). This is the one predicate: the filter,
    ``validate`` and ``SOURCES.md`` all call it.
    """
    reasons = [name for name in ("nc", "nd", "sa") if getattr(row, name)]
    if row.licence not in COMMERCIAL_SAFE_LICENCES:
        reasons.append(f"licence:{row.licence}")
    return tuple(reasons)


def check_row(raw: object) -> tuple[SourceRow | None, list[str]]:
    """Validate one raw ledger row.

    Returns:
        The row and no faults; ``None`` and one string per fault when the row is malformed; or
        the row and the faults of ``cap_faults`` when only the cap rule is broken.
    """
    if not isinstance(raw, dict):
        return None, ["the row is not an object"]
    faults = [f"unknown field {k!r}" for k in raw if k not in _ROW_FIELDS]
    faults += [f"missing field {k!r}" for k in _ROW_FIELDS if k not in raw]
    if faults:
        return None, faults
    try:
        row = SourceRow.model_validate(raw)
        return row, cap_faults(row)
    except ValidationError as exc:
        return None, [
            (f"{'.'.join(str(p) for p in e['loc'])}: " if e["loc"] else "") + e["msg"]
            for e in exc.errors()
        ]


# --------------------------------------------------------------------------- the ledger


def read_ledger_raw(path: str | Path | None) -> dict[str, Any]:
    """Read the ledger file as raw JSON and check its tag and shape.

    Args:
        path: A ledger file; ``None`` reads the shipped package file.

    Raises:
        OSError: If the file cannot be read.
        ValueError: If it is not JSON, not an object, has another schema tag, or ``sources`` is
            not a list.
    """
    if path is None:
        data = (resources.files("eta_tsopt.library") / "data" / "sources.json").read_bytes()
        name = "sources.json"
    else:
        data = Path(path).read_bytes()
        name = Path(path).name
    try:
        obj = json.loads(data.decode("utf-8"))
    except ValueError as exc:
        raise ValueError(f"{name}: not valid JSON: {exc}") from exc
    if not isinstance(obj, dict) or set(obj) != {"schema", "sources"}:
        raise ValueError(f"{name}: a ledger file needs exactly 'schema' and 'sources'")
    if obj["schema"] != SOURCES_SCHEMA:
        raise ValueError(f"{name}: schema {obj['schema']!r}; expected {SOURCES_SCHEMA!r}")
    if not isinstance(obj["sources"], list):
        raise ValueError(f"{name}: 'sources' is not a list")
    return obj


class Ledger:
    """An immutable, byte-deterministic ledger of sources, rows sorted by DOI.

    The file is ``{"schema": SOURCES_SCHEMA, "sources": [row, ...]}``.
    """

    __slots__ = ("_rows", "_by_doi")

    def __init__(self, rows: Iterable[SourceRow] = ()) -> None:
        """Freeze the rows.

        Raises:
            ValueError: On a duplicate DOI.
        """
        items = sorted(rows, key=lambda r: r.doi)
        by_doi: dict[str, SourceRow] = {}
        for row in items:
            if row.doi in by_doi:
                raise ValueError(f"duplicate source DOI {row.doi!r}")
            by_doi[row.doi] = row
        self._rows: tuple[SourceRow, ...] = tuple(items)
        self._by_doi = by_doi

    @property
    def rows(self) -> tuple[SourceRow, ...]:
        """The rows, sorted by DOI."""
        return self._rows

    def get(self, doi: str) -> SourceRow | None:
        """Return the row for a DOI, or ``None``."""
        return self._by_doi.get(doi)

    def __len__(self) -> int:
        """Return the number of rows."""
        return len(self._rows)

    def with_taken(self, counts: Mapping[str, int]) -> Ledger:
        """Return a ledger whose ``taken`` figures are ``counts`` (a missing DOI gets 0).

        Raises:
            ValueError: If a new figure breaks a row's cap rule.
        """
        rows = [row.model_copy(update={"taken": counts.get(row.doi, 0)}) for row in self._rows]
        problems = [f"{r.doi}: {f}" for r in rows for f in cap_faults(r)]
        if problems:
            raise ValueError("; ".join(problems))
        return Ledger(rows)

    def to_json(self) -> str:
        """Return the byte-deterministic file text: sorted keys, indent 1, trailing newline."""
        obj = {
            "schema": SOURCES_SCHEMA,
            "sources": [r.model_dump(mode="json") for r in self._rows],
        }
        return json.dumps(obj, sort_keys=True, indent=1) + "\n"

    def dump(self, path: str | Path) -> None:
        """Write the ledger as UTF-8 with LF line endings."""
        Path(path).write_bytes(self.to_json().encode("utf-8"))

    @classmethod
    def from_raw(cls, obj: Mapping[str, Any]) -> Self:
        """Build a ledger from a raw file object (see ``read_ledger_raw``).

        Raises:
            ValueError: On a malformed row or a duplicate DOI; the message names every fault.
        """
        rows: list[SourceRow] = []
        problems: list[str] = []
        for index, raw in enumerate(obj["sources"]):
            row, faults = check_row(raw)
            name = f"sources[{index}]"
            if isinstance(raw, dict) and isinstance(raw.get("doi"), str):
                name = raw["doi"]
            problems += [f"{name}: {f}" for f in faults]
            if row is not None:
                rows.append(row)
        if problems:
            raise ValueError("; ".join(problems))
        return cls(rows)

    @classmethod
    def load(cls, path: str | Path | None = None) -> Self:
        """Read a ledger file; ``None`` reads the shipped package file.

        Raises:
            OSError: If the file cannot be read.
            ValueError: On another tag, a malformed file or row, or a duplicate DOI.
        """
        return cls.from_raw(read_ledger_raw(path))


# --------------------------------------------------------------------------- derivation

Item = MotifEntry | CoreTemplate3D


def citing_pairs(records: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """Return the ``(doi, track)`` pairs the citing records of an item derive.

    A ``lit`` record gives its ``doi`` and ``A_direct``; a ``mined`` record its ``dataset_doi``
    and ``A_stats``. Other schemes (including ``source``) give nothing.
    """
    out: set[tuple[str, str]] = set()
    for rec in records:
        if rec["scheme"] == "lit" and isinstance(rec.get("doi"), str):
            out.add((rec["doi"], "A_direct"))
        elif rec["scheme"] == "mined":
            out.add((str(rec["dataset_doi"]), "A_stats"))
    return sorted(out)


def _citing_dois(entry: MotifEntry) -> set[str]:
    return {doi for doi, _ in citing_pairs(entry.records())}


def _steering(reactant: Path, product: Path, snapshot: Path) -> set[str]:
    """Return the DOIs behind the level-1 entries of a snapshot that a reaction would seed from."""
    from eta_tsopt.library.tools import inspect_reaction_priors  # tools imports this module

    report = inspect_reaction_priors(reactant, product, motif_path=snapshot, max_level=1)
    table = MotifTable.load(snapshot)
    found: set[str] = set()
    for row in report.priors:
        if row.seeding:
            entry = table.get(row.key)
            if entry is not None:
                found |= _citing_dois(entry)
    return found


def _snapshot_path(pinned: object) -> Path:
    """Return the local-only file of the snapshot ``pinned`` (``library.snapshots``)."""
    return snapshot_file(str(pinned))


def steering_dois(record: Mapping[str, Any], repo_root: str | Path) -> list[str]:
    """Return the DOIs that steered a ``computed`` core record's or a ``computed_ts`` record's run.

    They are the DOIs of the citing records of the entries ``inspect_reaction_priors`` reports
    with ``seeding`` true (level 1, the level Tier 1.5 seeds from) for the record's own reactant
    and product, read from the snapshot the record pins (``priors_sha256`` or ``snapshot``).

    Raises:
        OSError: If the snapshot or an input file cannot be read.
        ValueError: If a table or structure does not load.
    """
    root = Path(repo_root)
    inputs = record["inputs"]
    pinned = record["priors_sha256"] if record["scheme"] == "computed" else record["snapshot"]
    return sorted(
        _steering(
            root / inputs["reactant"]["path"],
            root / inputs["product"]["path"],
            _snapshot_path(pinned),
        )
    )


def _route_argument(command: Sequence[str], flag: str) -> str:
    if flag not in command or command.index(flag) + 1 >= len(command):
        raise ValueError(f"a run's route command has no {flag}")
    return command[command.index(flag) + 1]


def panel_steering_dois(record: Mapping[str, Any], repo_root: str | Path) -> list[str]:
    """Return the DOIs that steered any observation run of a motif ``computed`` record.

    For each observation the run's ``run.json`` names the reactant and product of its route
    command (``--reactant`` and ``--product``); the rule is ``steering_dois``'s, on the snapshot
    the record pins. The result is the union over the observations.

    Raises:
        OSError: If a ``run.json``, the snapshot or an input file cannot be read.
        ValueError: If a ``run.json`` has no route command or a table or structure does not load.
    """
    root = Path(repo_root)
    snapshot = _snapshot_path(record["snapshot"])
    found: set[str] = set()
    for obs in record["observations"]:
        run = json.loads((root / obs["run_dir"] / "run.json").read_text(encoding="utf-8"))
        command = run.get("route_command")
        if not isinstance(command, list):
            raise ValueError(f"{obs['run_dir']}/run.json has no route_command")
        found |= _steering(
            root / _route_argument(command, "--reactant"),
            root / _route_argument(command, "--product"),
            snapshot,
        )
    return sorted(found)


def derive_source_records(item: Item, ledger: Ledger, *, repo_root: str | Path) -> list[str]:
    """Return the ``source`` records of an item, one per ``(doi, track)``, as record strings.

    Args:
        item: A motif entry or a core template.
        ledger: The source ledger; the flags and the licence come from its rows.
        repo_root: The repository root, where a ``computed`` record's inputs sit; the snapshot
            is local-only.

    Returns:
        Record strings (``json.dumps(record, sort_keys=True)``) sorted by ``(source_doi,
        ingestion_track)``.

    Raises:
        ValueError: If a DOI has no ledger row (the message names it).
    """
    records = item.records()
    pairs = set(citing_pairs(records))
    for rec in records:
        if rec["scheme"] == "computed" and isinstance(item, CoreTemplate3D):
            pairs |= {(doi, "B_facts") for doi in steering_dois(rec, repo_root)}
        elif rec["scheme"] == "computed_ts":
            pairs |= {(doi, "B_facts") for doi in steering_dois(rec, repo_root)}
        elif rec["scheme"] == "computed":
            pairs |= {(doi, "B_facts") for doi in panel_steering_dois(rec, repo_root)}
    out: list[str] = []
    for doi, track in sorted(pairs):
        row = ledger.get(doi)
        if row is None:
            raise ValueError(f"no ledger row for source DOI {doi!r}")
        out.append(source_record(row, track))
    return out


def source_record(row: SourceRow, track: str) -> str:
    """Return one ``source`` record string for a ledger row and an ingestion track."""
    return json.dumps(
        {
            "scheme": "source",
            "source_doi": row.doi,
            "source_license": row.licence,
            "ingestion_track": track,
            "derived_from_nc": row.nc,
            "nd": row.nd,
            "sa": row.sa,
        },
        sort_keys=True,
    )


def item_id(item: Item) -> str:
    """Return the motif key or the template id."""
    return item.motif_key if isinstance(item, MotifEntry) else item.template_id


def source_counts(items: Iterable[Item]) -> dict[str, int]:
    """Return, per DOI, how many items carry a ``source`` record with it (an item counts once)."""
    counts: dict[str, int] = {}
    for item in items:
        dois = {str(r["source_doi"]) for r in item.records() if r["scheme"] == "source"}
        for doi in dois:
            counts[doi] = counts.get(doi, 0) + 1
    return counts


# --------------------------------------------------------------------------- SOURCES.md

_NO_STATS_SENTENCE: Final = (
    "{n} statistics (median, spread and bounds) computed by Eta-TSOpt's own miner over this "
    "dataset. No geometry from it is shipped."
)


def _plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def _keys(ids: Sequence[str]) -> str:
    return ", ".join(f"`{i}`" for i in ids)


def render_sources_md(ledger: Ledger, motifs: MotifTable, cores: CoreTable) -> str:
    """Return the text of ``SOURCES.md``, built from the ledger and the tables only.

    It prints counts and keys, never a table value, and never a home path.
    """
    used: dict[str, dict[str, list[str]]] = {}
    items: list[Item] = [*motifs.entries, *cores.templates]
    for item in items:
        for rec in item.records():
            if rec["scheme"] == "source":
                tracks = used.setdefault(str(rec["source_doi"]), {})
                ids = tracks.setdefault(str(rec["ingestion_track"]), [])
                ids.append(item_id(item))
    out = [
        "<!-- Generated by `python -m eta_tsopt library sources` from the library's source "
        "ledger and tables. Do not edit by hand: a test fails if this file differs from "
        "that output. -->",
        "# Data sources and credits",
        "",
        "Eta-TSOpt ships no third-party coordinates or structures.",
        "",
        "Listing a source gives credit; it does not mean its authors or publishers endorse "
        "Eta-TSOpt.",
        "",
        "Numbers from sources with restricted licences are not reproduced here.",
        "",
        "To remove everything derived from a restricted source, run "
        "`python -m eta_tsopt library validate --commercial`. Licensing notes, including the "
        "step before any commercial use: [docs/LICENSING.md](docs/LICENSING.md).",
        "",
    ]
    ordered = sorted(ledger.rows, key=lambda r: (r.role != "library", r.doi))
    for row in ordered:
        read = row.licence_read
        out += [
            f"## {row.doi}",
            "",
            f"- **Citation:** {row.citation}",
            f"- **DOI:** <https://doi.org/{row.doi}>"
            + (f"; paper <https://doi.org/{row.paper_doi}>" if row.paper_doi else ""),
            f"- **Licence:** {row.licence}. Read from {read.where} on {read.date} "
            f"(sha256 `{read.capture_sha256}`).",
            "",
            "**What Eta-TSOpt used**",
            "",
        ]
        tracks = used.get(row.doi, {})
        lines: list[str] = []
        if row.role == "heldout_local":
            lines.append(
                "Kept outside the repository and used only to evaluate Eta-TSOpt (a held-out "
                "reference); never shipped."
            )
        for track in _TRACK_ORDER:
            ids = sorted(tracks.get(track, []))
            n = len(ids)
            if not n:
                continue
            if track == "A_direct":
                lines.append(
                    f"{n} {_plural(n, 'value', 'values')} shipped as cited facts: single "
                    f"numbers read from the place in the paper named in each record "
                    f"(keys: {_keys(ids)})."
                )
            elif track == "A_stats":
                lines.append(_NO_STATS_SENTENCE.format(n=n))
            else:
                lines.append(
                    "Values Eta-TSOpt took from this source were used as start constraints "
                    "for its own GFN2-xTB runs; no structure was copied. What Eta-TSOpt ships "
                    f"from those runs is its own result (keys or templates: {_keys(ids)})."
                )
        if not lines:
            lines.append("Nothing from this source is shipped at present.")
        out += [f"- {line}" for line in lines]
        reasons = restricted(row)
        if reasons:
            out.append(
                f"- Restricted for commercial use ({', '.join(reasons)}): "
                "`python -m eta_tsopt library validate --commercial` removes everything "
                "derived from it."
            )
        out.append("")
    return "\n".join(out)


__all__ = [
    "COMMERCIAL_SAFE_LICENCES",
    "SOURCES_SCHEMA",
    "Cap",
    "Ledger",
    "LicenceRead",
    "SourceRow",
    "cap_faults",
    "check_row",
    "citing_pairs",
    "derive_source_records",
    "read_ledger_raw",
    "render_sources_md",
    "restricted",
    "source_counts",
    "source_record",
    "steering_dois",
]
