"""The learned loop (OPR.0.6.0.3, TJ's Q3-D): stage, review, merge; AC3.

Every surface and template here is synthetic. AC3 proves the write path, its guards and its
no-touch rules; it proves no learned value. Every file of the loop lives under ``tmp_path``.
"""

from __future__ import annotations

import builtins
import contextlib
import fcntl
import hashlib
import inspect
import io
import json
import multiprocessing
import os
import re
from collections import Counter as Multiplicity
from collections.abc import Iterator, Sequence
from importlib import resources
from pathlib import Path
from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_core_projection import bonds
from test_router import (
    compact_product,
    irc_product,
    no_priors,
    route_surrogate,
    surrogate_cores,
    surrogate_priors,
)
from v060_guards import guard_home  # noqa: F401

import eta_tsopt
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.errors import CoordinateError
from eta_tsopt.library import (
    CANDIDATES_SCHEMA,
    LEARNED_SCHEMA,
    CoreTable,
    diff_reactant_product,
    merge_candidates,
    overlay,
    review,
    stage_candidates,
)
from eta_tsopt.router import UniversalTSRouter, universal
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

HOME_PATH = re.compile(r"/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+")


def primitive_keys() -> list[str]:
    """The motif keys of the surrogate reaction, one per primitive."""
    diff = diff_reactant_product(surrogate.SYMBOLS, surrogate.reactant(), irc_product())
    return [p.key for p in (*diff.bonds, *diff.angles, *diff.dihedrals)]


def staged_route(path: Path | None, **kwargs: Any) -> TSResult:
    """The AC1 route (Tier 1, verified and matched) with staging into ``path``."""
    router = UniversalTSRouter(
        cores=surrogate_cores(),
        irc_mode="eigenvalues",
        learned_staging_path=path,
        **kwargs,
    )
    return route_surrogate(router, reactant=surrogate.reactant(), product=irc_product())


@pytest.fixture(scope="module")
def staged_bytes(tmp_path_factory: pytest.TempPathFactory) -> bytes:
    """The staging file of one real route."""
    path = tmp_path_factory.mktemp("staged") / "c.json"
    assert staged_route(path).diagnostics["learned"] == "staged:8"
    return path.read_bytes()


def load(path: Path) -> dict[str, Any]:
    """Read a JSON document."""
    document: dict[str, Any] = json.loads(path.read_text())
    return document


def dump(path: Path, document: Any) -> None:
    """Write a JSON document in the loop's own format."""
    path.write_text(json.dumps(document, sort_keys=True, indent=1) + "\n")


def candidate(ident: str = "run:0:k", value: float = 1.5, **changes: Any) -> dict[str, Any]:
    """A hand-made candidate on a bond key."""
    return {
        "candidate_id": ident,
        "motif_key": "C_sp_cn2--forming:ring4--C_sp_cn2",
        "primitive_kind": "bond",
        "value": value,
        "k_eff": None,
        "imag_freq_cm1": None,
        "provenance": {"irc_verified": True, "irc_reaction_match": True},
        **changes,
    }


def candidates_file(path: Path, *candidates: dict[str, Any]) -> Path:
    """Write a staging file."""
    dump(path, {"schema": CANDIDATES_SCHEMA, "candidates": list(candidates)})
    return path


def snapshot(path: Path) -> tuple[bytes, int]:
    """The bytes and the modification time."""
    return path.read_bytes(), path.stat().st_mtime_ns


def data_files(directory: Path) -> list[str]:
    """The files below ``directory`` that are not lock sidecars."""
    return sorted(
        str(p.relative_to(directory))
        for p in directory.rglob("*")
        if p.is_file() and p.suffix != ".lock"
    )


# --------------------------------------------------------------------------- AC3


def test_ac3_candidates_staged_after_verified_route(tmp_path: Path) -> None:
    """One candidate per primitive, with a unique id and no ``k_eff``."""
    path = tmp_path / "c.json"
    result = staged_route(path, theory="synthetic")
    keys = primitive_keys()
    assert (len(keys), len(set(keys))) == (8, 5)
    assert result.diagnostics["learned"] == f"staged:{len(keys)}"
    document = load(path)
    assert document["schema"] == CANDIDATES_SCHEMA
    staged = document["candidates"]
    run_id = staged[0]["provenance"]["run_id"]
    assert re.fullmatch(r"[0-9a-f]{32}", run_id)
    assert [c["candidate_id"] for c in staged] == [f"{run_id}:{n}:{k}" for n, k in enumerate(keys)]
    diff = diff_reactant_product(surrogate.SYMBOLS, surrogate.reactant(), irc_product())
    primitives = [p.primitive for p in (*diff.bonds, *diff.angles, *diff.dihedrals)]
    x_ts = result.ts_molecule.coords_array().reshape(-1)
    coords = GeodesicInternals(surrogate.SYMBOLS, primitives)
    coords.build(x_ts)
    values = coords.values(x_ts)[: len(primitives)]
    for entry, key, primitive, value in zip(staged, keys, primitives, values, strict=True):
        assert set(entry) == set(candidate())
        assert (entry["motif_key"], entry["primitive_kind"]) == (key, primitive.kind)
        assert entry["value"] == round(float(value), 6)
        assert entry["k_eff"] is None and entry["imag_freq_cm1"] is None
        provenance = entry["provenance"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", provenance.pop("date"))
        assert provenance == {
            "scheme": "learned",
            "tier": "1",
            "calculator": "CoreSurrogate",
            "theory": "synthetic",
            "eta_tsopt": eta_tsopt.__version__,
            "run_id": run_id,
            "irc_verified": True,
            "irc_reaction_match": True,
        }


def test_ac3_merge_updates_learned_table(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two routes give ``2 x multiplicity`` samples per key; ``review`` writes nothing."""
    staging, learned = tmp_path / "c.json", tmp_path / "learned.json"
    staged_route(staging)
    staged_route(staging)
    staged = load(staging)["candidates"]
    before = snapshot(staging)
    assert len(review(staging)) == 16
    assert snapshot(staging) == before

    documents: list[dict[str, Any]] = []
    original = overlay._dumps

    def spy(document: dict[str, Any]) -> str:
        documents.append(document)
        return original(document)

    monkeypatch.setattr(overlay, "_dumps", spy)
    outcome = merge_candidates(staging, learned, "all")
    multiplicity = Multiplicity(primitive_keys())
    assert (outcome.status, outcome.n_merged, outcome.already_merged) == ("merged", 16, 0)
    assert outcome.keys == tuple(sorted(multiplicity)) and outcome.remaining == 0
    assert outcome.into_written and outcome.refused == ()
    assert load(staging)["candidates"] == []

    (unrounded,) = [d for d in documents if d["schema"] == LEARNED_SCHEMA]
    entries = load(learned)["entries"]
    assert [e["key"] for e in entries] == sorted(multiplicity)
    for entry, raw in zip(entries, unrounded["entries"], strict=True):
        values = [c["value"] for c in staged if c["motif_key"] == entry["key"]]
        assert entry["sample_count"] == 2 * multiplicity[entry["key"]] == len(values)
        median = float(np.median(values))
        q1, q3 = np.percentile(values, [25, 75], method="linear")
        assert raw["median_val"] == pytest.approx(median, abs=1e-12)
        assert raw["iqr_val"] == pytest.approx(float(q3 - q1), abs=1e-12)
        assert entry["median_val"] == round(raw["median_val"], 6)
        assert entry["iqr_val"] == round(raw["iqr_val"], 6)
        assert entry["approved"] is False and entry["empirical_k_eff"] is None
        assert all(o["candidate_id"] and o["merged"] for o in entry["observations"])

    candidates_file(staging, candidate())
    files = snapshot(staging), snapshot(learned)
    (line,) = review(staging, learned)
    entry = next(e for e in entries if e["key"] == candidate()["motif_key"])
    assert line.startswith(f"run:0:k {entry['key']} 1.5 null tier=null null null median ")
    assert f" median {entry['median_val']}->" in line and f" iqr {entry['iqr_val']}->" in line
    assert (snapshot(staging), snapshot(learned)) == files


def seeded_approved(learned: Path, key: str) -> str:
    """Write a hand-approved entry and return its serialised text."""
    entry = {"key": key, "kind": "bond", "approved": True, "median_val": 1.23456789}
    dump(learned, {"schema": LEARNED_SCHEMA, "entries": [entry]})
    return learned.read_text().split("[\n", 1)[1].rsplit("\n ]", 1)[0]


def test_ac3_approved_entry_untouched(tmp_path: Path) -> None:
    """A merge on an approved key is refused; a merge elsewhere leaves the entry's bytes."""
    approved = candidate("run:0:a")
    other = candidate(
        "run:1:b",
        motif_key="C_term_cn1--forming:ring4--C_term_cn1",
    )
    staging = candidates_file(tmp_path / "c.json", approved, other)
    learned = tmp_path / "learned.json"
    block = seeded_approved(learned, approved["motif_key"])
    files = snapshot(staging), snapshot(learned)
    outcome = merge_candidates(staging, learned, "all")
    assert outcome.status == "refused" and outcome.refused == (("run:0:a", "approved"),)
    assert (snapshot(staging), snapshot(learned)) == files
    (line, _) = review(staging, learned)
    assert line.endswith("median 1.23456789->1.23456789 iqr null->null")

    assert merge_candidates(staging, learned, {"run:1:b"}).status == "merged"
    assert block in learned.read_text()
    assert [c["candidate_id"] for c in load(staging)["candidates"]] == ["run:0:a"]


def shipped_hashes() -> list[str]:
    """The sha256 of the two shipped tables."""
    data = resources.files("eta_tsopt.library") / "data"
    return [
        hashlib.sha256((data / name).read_bytes()).hexdigest()
        for name in ("motif_priors.json", "conserved_cores.json")
    ]


def test_ac3_shipped_tables_unchanged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The whole loop leaves the shipped bytes; the router never opens the learned table."""
    staging, learned = tmp_path / "c.json", tmp_path / "learned.json"
    shipped = shipped_hashes()
    key = primitive_keys()[0]
    block = seeded_approved(learned, key)
    opened: list[str] = []

    def spying(original: Any) -> Any:
        def spy(file: Any, *args: Any, **kwargs: Any) -> Any:
            opened.append(str(file))
            return original(file, *args, **kwargs)

        return spy

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "open", spying(builtins.open))
        patch.setattr(io, "open", spying(io.open))
        patch.setattr(os, "open", spying(os.open))
        patch.setattr(Path, "open", spying(Path.open))
        result = staged_route(staging)
    assert any("c.json" in name for name in opened)
    assert not any("learned.json" in name for name in opened)

    staged = load(staging)["candidates"]
    free = {c["candidate_id"] for c in staged if c["motif_key"] != key}
    assert merge_candidates(staging, learned, "all").status == "refused"
    outcome = merge_candidates(staging, learned, free)
    assert outcome.status == "merged" and outcome.n_merged == len(free)
    assert block in learned.read_text()
    assert shipped_hashes() == shipped
    print(
        f"AC3 staged={result.diagnostics['learned'].split(':')[1]} merged={outcome.n_merged} "
        f"keys={len(outcome.keys)} approved_untouched=True shipped_unchanged=True "
        "router_wrote_learned=False"
    )


# --------------------------------------------------------------------------- off and skips


def test_no_file_without_a_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No staging path: nothing is created and ``learned`` is ``off``."""
    monkeypatch.chdir(tmp_path)
    before = sorted(tmp_path.rglob("*"))
    result = staged_route(None)
    assert result.diagnostics["learned"] == "off"
    assert sorted(tmp_path.rglob("*")) == before


def test_skips_create_no_file(tmp_path: Path) -> None:
    """No product, a mismatch, an unconverged route and ``irc=False`` stage nothing."""
    path = tmp_path / "c.json"
    router = UniversalTSRouter(cores=surrogate_cores(), irc=False, learned_staging_path=path)
    no_product = route_surrogate(router, active_primitives=bonds(*surrogate.SIDES))
    assert no_product.diagnostics["learned"] == "skipped:no_reactant_product"

    other = surrogate.reactant().reshape(-1, 3)[[0, 3, 2, 1, 4, 5]]
    router = UniversalTSRouter(
        cores=CoreTable.empty(),
        priors=no_priors(),
        irc_mode="eigenvalues",
        learned_staging_path=path,
    )
    mismatch = route_surrogate(
        router, start=surrogate.saddle_start(), reactant=surrogate.reactant(), product=other
    )
    assert mismatch.diagnostics["irc"]["irc_reaction_match"] is False
    assert mismatch.diagnostics["learned"] == "skipped:reaction_mismatch"

    router = UniversalTSRouter(cores=surrogate_cores(), max_grad_calls=1, learned_staging_path=path)
    unconverged = route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=compact_product()
    )
    assert not unconverged.converged
    assert unconverged.diagnostics["learned"] == "skipped:not_verified"

    router = UniversalTSRouter(cores=surrogate_cores(), irc=False, learned_staging_path=path)
    no_irc = route_surrogate(router, reactant=surrogate.reactant(), product=irc_product())
    assert no_irc.converged and no_irc.diagnostics["learned"] == "skipped:reaction_mismatch"
    assert not path.exists()


@pytest.mark.parametrize("fault", ["raise", "nan"])
def test_skipped_coordinates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    """A value that cannot be computed at x_ts skips the whole run."""
    original = UniversalTSRouter._learn

    def build(self: GeodesicInternals, x: Any) -> None:
        raise CoordinateError("patched")

    def values(self: GeodesicInternals, x: Any) -> Any:
        out = np.ones(8)
        out[3] = np.nan
        return out

    def learn(self: UniversalTSRouter, *args: Any) -> str:
        # Patched only for staging, so the search itself runs unpatched.
        with monkeypatch.context() as patch:
            if fault == "raise":
                patch.setattr(GeodesicInternals, "build", build)
            else:
                patch.setattr(GeodesicInternals, "build", lambda self, x: None)
                patch.setattr(GeodesicInternals, "values", values)
            return original(self, *args)

    monkeypatch.setattr(UniversalTSRouter, "_learn", learn)
    path = tmp_path / "c.json"
    result = staged_route(path)
    assert result.converged and result.diagnostics["irc"]["irc_reaction_match"] is True
    assert result.diagnostics["learned"] == "skipped:coordinates"
    assert not path.exists()


# --------------------------------------------------------------------------- F11: the writer


def _hold(lock: str, held: Any, release: Any) -> None:
    fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    held.set()
    release.wait(60)
    os.close(fd)


@contextlib.contextmanager
def locked_elsewhere(path: Path) -> Iterator[None]:
    """Hold ``path``'s lock in another process."""
    context = multiprocessing.get_context("fork")
    held, release = context.Event(), context.Event()
    process = context.Process(target=_hold, args=(f"{path}.lock", held, release))
    process.start()
    try:
        assert held.wait(30)
        yield
    finally:
        release.set()
        process.join(30)


def test_f11_held_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A lock held elsewhere gives ``locked``, for both locks of a merge."""
    monkeypatch.setattr(overlay, "OVERLAY_LOCK_TIMEOUT_S", 0.2)
    staging = candidates_file(tmp_path / "c.json", candidate())
    learned = tmp_path / "learned.json"
    before = snapshot(staging)
    with locked_elsewhere(staging):
        assert stage_candidates(staging, [candidate()]).status == "locked"
        assert merge_candidates(staging, learned, "all").status == "locked"
    with locked_elsewhere(learned):
        outcome = merge_candidates(staging, learned, "all")
        assert (outcome.status, outcome.into_written, outcome.remaining) == ("locked", False, 1)
    assert snapshot(staging) == before and not learned.exists()


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        "[]",
        '{"schema": "eta_tsopt.learned_candidates/2", "candidates": []}',
        '{"schema": "eta_tsopt.learned_candidates/1", "candidates": 3}',
    ],
)
def test_f11_unreadable_is_untouched(tmp_path: Path, content: str) -> None:
    """A corrupt, foreign or newer file is never overwritten."""
    path = tmp_path / "c.json"
    path.write_text(content)
    before = snapshot(path)
    assert stage_candidates(path, [candidate()]).status == "unreadable"
    assert merge_candidates(path, tmp_path / "learned.json", "all").status == "unreadable"
    with pytest.raises(ValueError):
        review(path)
    assert snapshot(path) == before


def test_f11_stale_tmp_cap_and_io_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A stale temporary goes; the newest candidates stay; an ``OSError`` is named."""
    path, stale = tmp_path / "c.json", tmp_path / ".c.json.x.tmp"
    stale.write_text("stale")
    monkeypatch.setattr(overlay, "MAX_CANDIDATES", 3)
    for n in range(5):
        assert stage_candidates(path, [candidate(f"run:{n}:k")]).status == "staged:1"
    assert not stale.exists()
    assert [c["candidate_id"] for c in load(path)["candidates"]] == [
        "run:2:k",
        "run:3:k",
        "run:4:k",
    ]
    assert data_files(tmp_path) == ["c.json"]
    assert stage_candidates(tmp_path / "no" / "c.json", []).status == "io_error:FileNotFoundError"

    monkeypatch.setattr(overlay, "MAX_OBSERVATIONS_PER_KEY", 2)
    learned = tmp_path / "learned.json"
    assert merge_candidates(path, learned, "all").status == "merged"
    (entry,) = load(learned)["entries"]
    assert [o["candidate_id"] for o in entry["observations"]] == ["run:3:k", "run:4:k"]
    assert entry["sample_count"] == 2


def test_f11_without_fcntl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No ``fcntl``: ``lock_unavailable`` and nothing written."""
    monkeypatch.setattr(overlay, "fcntl", None)
    assert stage_candidates(tmp_path / "c.json", [candidate()]).status == "lock_unavailable"
    outcome = merge_candidates(tmp_path / "c.json", tmp_path / "l.json", "all")
    assert outcome.status == "lock_unavailable"
    assert list(tmp_path.glob("*.json")) == []


def test_router_statuses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The router prefixes the writer's bare status with ``skipped:``."""
    monkeypatch.setattr(overlay, "OVERLAY_LOCK_TIMEOUT_S", 0.2)
    path = tmp_path / "c.json"
    with locked_elsewhere(path):
        assert staged_route(path).diagnostics["learned"] == "skipped:locked"
    assert not path.exists()
    path.write_text("{not json")
    assert staged_route(path).diagnostics["learned"] == "skipped:unreadable"
    assert path.read_text() == "{not json"


# --------------------------------------------------------------------------- merge


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"motif_key": "nonsense"}, "bad_key"),
        ({"primitive_kind": "angle"}, "bad_key"),
        ({"value": None}, "not_finite"),
        ({"value": float("inf")}, "not_finite"),
        ({"provenance": {"irc_verified": True}}, "not_verified"),
        ({"provenance": {"irc_reaction_match": True, "irc_verified": 1}}, "not_verified"),
        *[
            (
                {"provenance": {"irc_verified": True, "irc_reaction_match": True, "theory": text}},
                "path",
            )
            for text in ("/opt/x", "~x", "C:x", "at " + "/home" + "/x", "a $HOME b", "a ~/b")
        ],
    ],
)
def test_refusals_write_nothing(tmp_path: Path, changes: dict[str, Any], reason: str) -> None:
    """Each refusal names the candidate and refuses the good one with it."""
    good = candidate("run:1:k")
    staging = candidates_file(tmp_path / "c.json", candidate(**changes), good)
    before = snapshot(staging)
    outcome = merge_candidates(staging, tmp_path / "learned.json", "all")
    assert outcome.status == "refused" and outcome.refused == (("run:0:k", reason),)
    assert (outcome.n_merged, outcome.into_written, outcome.remaining) == (0, False, 2)
    assert snapshot(staging) == before and not (tmp_path / "learned.json").exists()


def test_refusal_unknown_id_and_bad_accept(tmp_path: Path) -> None:
    """An unknown id refuses; ``accept`` is ids or ``"all"``."""
    staging = candidates_file(tmp_path / "c.json", candidate())
    outcome = merge_candidates(staging, tmp_path / "l.json", {"run:0:k", "zz"})
    assert outcome.refused == (("zz", "unknown_id"),)
    with pytest.raises(ValueError):
        merge_candidates(staging, tmp_path / "l.json", "run:0:k")
    assert not (tmp_path / "l.json").exists()


def test_merge_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, staged_bytes: bytes
) -> None:
    """A rerun after a failed candidates write counts nothing twice."""
    staging, learned = tmp_path / "c.json", tmp_path / "learned.json"
    staging.write_bytes(staged_bytes)
    original = overlay._write
    written: list[Path] = []

    def failing(path: Path, text: str) -> None:
        written.append(path)
        if len(written) == 2:
            raise OSError("patched")
        original(path, text)

    with monkeypatch.context() as patch:
        patch.setattr(overlay, "_write", failing)
        first = merge_candidates(staging, learned, "all")
    assert (first.status, first.into_written, first.n_merged) == ("io_error:OSError", True, 8)
    assert written == [learned, staging] and staging.read_bytes() == staged_bytes
    table = learned.read_bytes()

    second = merge_candidates(staging, learned, "all")
    assert (second.status, second.n_merged, second.already_merged) == ("merged", 0, 8)
    assert not second.into_written and learned.read_bytes() == table
    assert load(staging)["candidates"] == []
    multiplicity = Multiplicity(primitive_keys())
    assert {e["key"]: e["sample_count"] for e in load(learned)["entries"]} == multiplicity


# --------------------------------------------------------------------------- guards


def walk(value: Any) -> Iterator[Any]:
    """Every node of a JSON document."""
    yield value
    children: Sequence[Any] = []
    if isinstance(value, dict):
        children = [*value.keys(), *value.values()]
    elif isinstance(value, list):
        children = value
    for child in children:
        yield from walk(child)


def test_guard_no_geometry_and_no_home_path(tmp_path: Path, staged_bytes: bytes) -> None:
    """No file of the loop holds coordinates or a home path."""
    staging, learned = tmp_path / "c.json", tmp_path / "learned.json"
    staging.write_bytes(staged_bytes)
    first = load(staging)["candidates"][0]["candidate_id"]
    assert merge_candidates(staging, learned, {first}).status == "merged"
    banned = {"positions", "coordinates", "coords", "xyz", "geometry"}
    for text in (staged_bytes.decode(), staging.read_text(), learned.read_text()):
        assert HOME_PATH.search(text) is None and str(tmp_path) not in text
        for node in walk(json.loads(text)):
            if isinstance(node, dict):
                assert not banned & set(node)
            if isinstance(node, list) and node:
                assert not all(
                    isinstance(row, list) and all(isinstance(v, int | float) for v in row)
                    for row in node
                )


def test_f4_no_read_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Seeding is the same with and without staging; the router takes no learned table."""
    seeds: list[bytes] = []
    original = universal.seed_tier15

    def spy(*args: Any, **kwargs: Any) -> Any:
        seed = original(*args, **kwargs)
        seeds.append(np.asarray(seed.x).tobytes())
        return seed

    monkeypatch.setattr(universal, "seed_tier15", spy)
    for path in (None, tmp_path / "c.json"):
        router = UniversalTSRouter(
            cores=CoreTable.empty(),
            priors=surrogate_priors(),
            max_grad_calls=1,
            learned_staging_path=path,
        )
        route_surrogate(router, reactant=surrogate.reactant(), product=compact_product())
    assert len(seeds) == 2 and seeds[0] == seeds[1]
    parameters = inspect.signature(UniversalTSRouter).parameters
    assert not {"use_learned", "learned_priors_path"} & set(parameters)


def test_package_and_directory_paths_raise(tmp_path: Path) -> None:
    """A path inside the package, or a directory, is refused before any call."""
    inside = Path(eta_tsopt.__file__).parent / "library" / "never.json"
    for path in (inside, tmp_path):
        with pytest.raises(ValueError):
            UniversalTSRouter(learned_staging_path=path)
    staging = candidates_file(tmp_path / "c.json", candidate())
    with pytest.raises(ValueError):
        merge_candidates(staging, inside, "all")
    assert not inside.exists() and not Path(f"{inside}.lock").exists()
