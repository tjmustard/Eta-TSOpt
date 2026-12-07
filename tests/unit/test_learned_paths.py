"""No path in the learned loop, and no duplicate keys (OPR.0.6.0.4, replan R4)."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_overlay import (
    candidate,
    candidates_file,
    dump,
    load,
    snapshot,
    staged_route,
)
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import LEARNED_SCHEMA, merge_candidates, review, stage_candidates
from eta_tsopt.router import UniversalTSRouter

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")


@pytest.mark.parametrize("theory", ["/" + "home/someone/basis", "~/basis", "$HOME/basis"])
def test_path_theory_is_refused_only_with_staging(tmp_path: Path, theory: str) -> None:
    """(i): a path-bearing theory raises with staging on and constructs with it off."""
    with pytest.raises(ValueError, match="theory must not be a path"):
        UniversalTSRouter(theory=theory, learned_staging_path=tmp_path / "c.json")
    UniversalTSRouter(theory=theory, learned_staging_path=None)
    assert list(tmp_path.glob("c.json*")) == []


@pytest.mark.parametrize("theory", ["GFN2-xTB", "B3LYP/def2-SVP"])
def test_clean_theory_stages(tmp_path: Path, theory: str) -> None:
    """(j): a label, also one holding a ``/``, is staged."""
    path = tmp_path / "c.json"
    assert staged_route(path, theory=theory).diagnostics["learned"] == "staged:8"
    assert {c["provenance"]["theory"] for c in load(path)["candidates"]} == {theory}


def test_stage_refuses_a_path(tmp_path: Path) -> None:
    """(k): one path-bearing candidate refuses the call; nothing is created."""
    bad = candidate("run:1:k", provenance={"calculator": "/" + "home/x"})
    path = tmp_path / "c.json"
    assert stage_candidates(path, [candidate(), bad]).status == "refused_path"
    assert list(tmp_path.glob("c.json*")) == []


@pytest.mark.parametrize(
    "motif_key",
    ["C_sp_cn2--forming:ring4--C_sp_cn2", "C_term_cn1--forming:ring4--C_term_cn1"],
)
def test_duplicate_learned_keys_are_unreadable(tmp_path: Path, motif_key: str) -> None:
    """(l): merging on the duplicated key or another writes nothing; ``review`` raises."""
    staging = candidates_file(tmp_path / "c.json", candidate(motif_key=motif_key))
    entry = {"key": candidate()["motif_key"], "kind": "bond", "observations": []}
    learned = tmp_path / "learned.json"
    entries = [{**entry, "approved": True}, {**entry, "approved": False}]
    dump(learned, {"schema": LEARNED_SCHEMA, "entries": entries})
    before = snapshot(staging), snapshot(learned)
    assert merge_candidates(staging, learned, "all").status == "unreadable"
    with pytest.raises(ValueError, match="unreadable"):
        review(staging, learned)
    assert (snapshot(staging), snapshot(learned)) == before
