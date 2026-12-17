"""AC2: the reactant/product graph diff, its canonical motif keys and the R/P fixtures.

The three ``test_ac2_*`` tests are release-gate evidence (mission release-0.5.0, section 5.12):
exact atom sets and literal golden keys on SN2, Diels-Alder and Pd. The fixtures are committed
XYZ files written by the generators next to them; no test runs a generator or RDKit.
"""

import itertools
import json
import re
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.library import (
    HYB_LABELS,
    ReactionDiff,
    canonical_order,
    covalent_graph,
    diff_reactant_product,
    hyb_label,
    parse_key,
)
from eta_tsopt.library.matcher import _pick_dihedral

pytestmark = pytest.mark.usefixtures("no_network")

DATA = Path(__file__).resolve().parents[1] / "data"
SEED = 20261206
FIXTURES = {
    "sn2": ("sn2_cl_ch3cl", "reactant.xyz", "product.xyz"),
    "diels_alder": ("diels_alder", "reactant.xyz", "product_nearest.xyz"),
    "pd_phcl": ("pd_phcl", "reactant.xyz", "product.xyz"),
}
Coords = NDArray[np.float64]


def read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read a standard XYZ file: count, comment, then ``symbol x y z`` rows."""
    lines = path.read_text().splitlines()
    n = int(lines[0])
    rows = [line.split() for line in lines[2 : 2 + n]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def load(name: str) -> tuple[list[str], Coords, Coords]:
    """Return the symbols, the reactant and the product positions of one fixture."""
    directory, reactant, product = FIXTURES[name]
    symbols, x_r = read_xyz(DATA / directory / reactant)
    symbols_p, x_p = read_xyz(DATA / directory / product)
    assert symbols == symbols_p
    return symbols, x_r, x_p


def up_to_reversal(atoms: tuple[int, ...]) -> tuple[int, ...]:
    """Return the smaller of an atom tuple and its reverse."""
    return min(atoms, atoms[::-1])


def ac2_line(rxn: str, diff: ReactionDiff) -> str:
    """Return the AC2 evidence line of one reaction."""
    angles = [item.primitive.atoms for item in diff.angles]
    dihedrals = [item.primitive.atoms for item in diff.dihedrals]
    return (
        f"AC2 rxn={rxn} forming={list(diff.forming)} breaking={list(diff.breaking)} "
        f"angles={angles} dihedrals={dihedrals}"
    )


def bond_keys(diff: ReactionDiff) -> dict[tuple[int, int], str]:
    """Map each active bond to its key."""
    return {(a.primitive.atoms[0], a.primitive.atoms[1]): a.key for a in diff.bonds}


# ----------------------------------------------------------------- AC2


def test_ac2_diff_sn2() -> None:
    """AC2 on SN2: one forming and one breaking bond, the angle between them, no dihedral."""
    symbols, x_r, x_p = load("sn2")
    diff = diff_reactant_product(symbols, x_r, x_p)
    assert diff.forming == ((0, 5),)
    assert diff.breaking == ((0, 1),)
    assert {up_to_reversal(a.primitive.atoms) for a in diff.angles} == {(1, 0, 5)}
    assert len(diff.angles) == 1
    assert diff.dihedrals == ()
    assert [a.key for a in diff.bonds] == [
        "C_sp3_cn4--forming:acyclic--Cl_none_cn0",
        "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
    ]
    assert [a.key for a in diff.angles] == ["Cl_none_cn0--C_sp3_cn4--Cl_term_cn1"]
    assert [a.action for a in diff.bonds] == ["forming", "breaking"]
    assert all(a.primitive.weight == 1.0 for a in (*diff.bonds, *diff.angles))
    print(ac2_line("sn2", diff))


def test_ac2_diff_diels_alder() -> None:
    """AC2 on Diels-Alder: two forming ring6 bonds, one dihedral across each, no angles."""
    symbols, x_r, x_p = load("diels_alder")
    diff = diff_reactant_product(symbols, x_r, x_p)
    assert diff.forming == ((0, 5), (3, 4))
    assert diff.breaking == ()
    assert diff.angles == ()
    assert {up_to_reversal(a.primitive.atoms) for a in diff.dihedrals} == {
        (1, 0, 5, 4),
        (2, 3, 4, 5),
    }
    assert len(diff.dihedrals) == 2
    assert [a.key for a in diff.bonds] == ["C_sp2_cn3--forming:ring6--C_sp2_cn3"] * 2
    assert [a.key for a in diff.dihedrals] == ["C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"] * 2
    print(ac2_line("diels_alder", diff))


def test_ac2_diff_pd_phcl() -> None:
    """AC2 on Pd: oxidative addition changes three bonds in one 3-ring; nothing else couples."""
    symbols, x_r, x_p = load("pd_phcl")
    diff = diff_reactant_product(symbols, x_r, x_p)
    assert diff.forming == ((0, 12), (1, 12))
    assert diff.breaking == ((0, 1),)
    assert diff.angles == ()
    assert diff.dihedrals == ()
    assert sorted(a.key for a in diff.bonds) == sorted(
        [
            "Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
            "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
            "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",
        ]
    )
    assert bond_keys(diff) == {
        (0, 12): "Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
        (1, 12): "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
        (0, 1): "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",
    }
    print(ac2_line("pd_phcl", diff))


# ----------------------------------------------------------------- metal context


def test_metal_context_emitted() -> None:
    """The Pd fixture emits exactly the three ``@Pd`` keys."""
    symbols, x_r, x_p = load("pd_phcl")
    assert key_set(diff_reactant_product(symbols, x_r, x_p)) == [
        "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
        "Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
    ]


def test_context_on_touching_metal() -> None:
    """A Pd bonded to an atom of the only active bond, in R or in P, tags every key."""
    symbols = ["C", "C", "Pd"]
    bound = np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0], [-2.0, 0.0, 0.0]])
    apart = np.array([[0.0, 0.0, 0.0], [5.0, 0.0, 0.0], [-2.0, 0.0, 0.0]])
    diff = diff_reactant_product(symbols, bound, apart)
    assert diff.breaking == ((0, 1),) and diff.forming == ()
    assert (0, 2) in diff.reactant_bonds and (0, 2) in diff.product_bonds
    assert key_set(diff) and all(k.endswith("@Pd") for k in key_set(diff))


def test_organic_keys_unchanged() -> None:
    """Keys with no metal are byte for byte those of the diff at ``f0f706a``."""
    ring = ["C_sp2_cn3--forming:ring6--C_sp2_cn3"] * 2
    ring += ["C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"] * 2
    golden = {
        ("diels_alder", "product_nearest.xyz"): ring,
        ("isoprene_ethylene", "product.xyz"): ring,
        ("sn2_cl_ch3cl", "product.xyz"): [
            "C_sp3_cn4--forming:acyclic--Cl_none_cn0",
            "C_sp3_cn4--breaking:acyclic--Cl_term_cn1",
            "Cl_none_cn0--C_sp3_cn4--Cl_term_cn1",
        ],
    }
    for (directory, product), keys in golden.items():
        symbols, x_r = read_xyz(DATA / directory / "reactant.xyz")
        _, x_p = read_xyz(DATA / directory / product)
        diff = diff_reactant_product(symbols, x_r, x_p)
        assert [a.key for a in (*diff.bonds, *diff.angles, *diff.dihedrals)] == keys, directory


# ----------------------------------------------------------------- fixtures


def pair_ratios(symbols: list[str], x: Coords) -> list[float]:
    """Return every pair's distance as a fraction of its 1.30 covalent threshold."""
    return [
        float(np.linalg.norm(x[i] - x[j]))
        / (COVALENT_FACTOR * (COVALENT_RADII_ANG[symbols[i]] + COVALENT_RADII_ANG[symbols[j]]))
        for i, j in itertools.combinations(range(len(symbols)), 2)
    ]


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_fixture_margins(name: str) -> None:
    """Every pair sits well inside or well outside its threshold, in R and in P."""
    symbols, x_r, x_p = load(name)
    for x in (x_r, x_p):
        for ratio in pair_ratios(symbols, x):
            assert ratio <= 0.90 or ratio >= 1.10, ratio


@pytest.mark.parametrize(
    ("directory", "atoms", "charge"), [("sn2_cl_ch3cl", 6, -1), ("pd_phcl", 21, 0)]
)
def test_fixture_provenance(directory: str, atoms: int, charge: int) -> None:
    """A generated XYZ says how it was made; meta.json agrees."""
    root = DATA / directory
    meta = json.loads((root / "meta.json").read_text())
    assert set(meta) == {"charge", "multiplicity", "atoms", "recipe"}
    assert meta["charge"] == charge and meta["multiplicity"] == 1 and meta["atoms"] == atoms
    assert isinstance(meta["recipe"], str) and meta["recipe"]
    for state, filename in (("reactant", "reactant.xyz"), ("product", "product.xyz")):
        lines = (root / filename).read_text().splitlines()
        assert int(lines[0]) == atoms and len(lines) == atoms + 2
        comment = lines[1]
        assert f"seed={SEED}" in comment
        assert f"state={state}" in comment
        assert f"charge={charge}" in comment and "multiplicity=1" in comment
        assert f"generator=tests/data/{directory}/generate.py" in comment
        assert re.match(r"^rdkit=\S+ ", comment)


# ----------------------------------------------------------------- invariance


def descriptors(symbols: list[str], diff: ReactionDiff, atoms: tuple[int, ...]) -> list[str]:
    """Return the descriptor strings of ``atoms``, from the reactant neighbour counts."""
    return [f"{symbols[a]}_{hyb_label(symbols[a], diff.cn[a])}_cn{diff.cn[a]}" for a in atoms]


def key_set(diff: ReactionDiff) -> list[str]:
    """Return every key the diff emits, sorted."""
    return sorted(a.key for a in (*diff.bonds, *diff.angles, *diff.dihedrals))


def atom_sets(diff: ReactionDiff, mapping: dict[int, int] | None = None) -> set[tuple[int, ...]]:
    """Return every primitive's atoms, mapped through ``mapping`` and normalised for orientation."""
    out: set[tuple[int, ...]] = set()
    for item in (*diff.bonds, *diff.angles, *diff.dihedrals):
        atoms = tuple(mapping[a] if mapping else a for a in item.primitive.atoms)
        out.add(tuple(sorted(atoms)) if item.primitive.kind == "bond" else up_to_reversal(atoms))
    return out


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_key_invariance(name: str) -> None:
    """Keys do not depend on atom numbering; angle and dihedral atoms follow the key."""
    symbols, x_r, x_p = load(name)
    base = diff_reactant_product(symbols, x_r, x_p)
    n = len(symbols)
    swap_ends = list(range(n))
    i, j = base.forming[0] if base.forming else base.breaking[0]
    swap_ends[i], swap_ends[j] = j, i
    rng = np.random.default_rng(SEED)
    for perm in (swap_ends, [int(k) for k in rng.permutation(n)]):
        # New atom k is old atom perm[k]; ``mapping`` takes an old index to its new one.
        mapping = {old: new for new, old in enumerate(perm)}
        permuted = diff_reactant_product([symbols[p] for p in perm], x_r[perm], x_p[perm])
        assert key_set(permuted) == key_set(base)
        assert atom_sets(permuted) == atom_sets(base, mapping)
    for item in (*base.angles, *base.dihedrals):
        tokens = item.key.split("--")
        assert descriptors(symbols, base, item.primitive.atoms) == tokens
        assert "--".join(canonical_order(tokens[::-1])) == item.key
        assert descriptors(symbols, base, item.primitive.atoms[::-1]) == tokens[::-1]
    for item in base.bonds:
        a, b = sorted(descriptors(symbols, base, item.primitive.atoms))
        assert item.key.startswith(a) and item.key.rsplit("@", 1)[0].endswith(b)
        assert parse_key(item.key).kind == "bond"


def _graph_with_hydrogens(
    heavy_edges: list[tuple[int, int]], hydrogens: dict[int, int], first_h: int
) -> tuple[list[tuple[int, int]], int]:
    """Append hydrogen edges to a heavy-atom edge list; return the edges and the atom count."""
    edges = list(heavy_edges)
    n = first_h
    for carbon, count in hydrogens.items():
        for _ in range(count):
            edges.append((carbon, n))
            n += 1
    return edges, n


def _pick_under_permutations(
    edges: list[tuple[int, int]],
    desc: list[str],
    forming: tuple[int, int],
) -> tuple[set[str], tuple[int, ...] | None]:
    """Pick the dihedral across ``forming`` for 50 seeded renumberings; return keys, first atoms."""
    n = len(desc)
    rng = np.random.default_rng(SEED)
    keys: set[str] = set()
    identity_atoms: tuple[int, ...] | None = None
    for trial in range(51):
        perm = list(range(n)) if trial == 0 else [int(v) for v in rng.permutation(n)]
        adj: list[set[int]] = [set() for _ in range(n)]
        for a, b in edges:
            adj[perm[a]].add(perm[b])
            adj[perm[b]].add(perm[a])
        renamed = [""] * n
        for old, new in enumerate(perm):
            renamed[new] = desc[old]
        pick = _pick_dihedral(adj, adj, renamed, perm[forming[0]], perm[forming[1]])
        assert pick is not None
        keys.add(pick[1])
        if trial == 0:
            identity_atoms = pick[0]
    return keys, identity_atoms


def test_dihedral_pick_is_numbering_independent() -> None:
    """The dihedral key across a forming bond does not depend on atom numbering (replan R2)."""
    # Norbornene from cyclopentadiene (C1-C5, C5 the CH2) + ethylene (C6, C7); atom 0 is unused.
    edges, n = _graph_with_hydrogens(
        [(1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (6, 7), (1, 6), (4, 7)],
        {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 2},
        first_h=8,
    )
    desc = ["X_none_cn0", *["C_sp2_cn3"] * 4, "C_sp3_cn4", "C_sp2_cn3", "C_sp2_cn3"]
    desc += ["H_s_cn1"] * (n - len(desc))
    # The smallest cycle through (1, 6) has 5 atoms and runs through the CH2 bridge.
    for forming in ((1, 6), (4, 7)):
        keys, _ = _pick_under_permutations(edges, desc, forming)
        assert keys == {"C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp3_cn4"}

    # The Diels-Alder graph: cyclohexene ring C0-C5 with its hydrogens.
    edges, n = _graph_with_hydrogens(
        [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)],
        {0: 2, 1: 1, 2: 1, 3: 2, 4: 2, 5: 2},
        first_h=6,
    )
    desc = ["C_sp2_cn3"] * 6 + ["H_s_cn1"] * (n - 6)
    golden = "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--C_sp2_cn3"
    for forming, atoms in (((0, 5), (1, 0, 5, 4)), ((3, 4), (2, 3, 4, 5))):
        keys, identity_atoms = _pick_under_permutations(edges, desc, forming)
        assert keys == {golden}
        assert identity_atoms == atoms


# ----------------------------------------------------------------- rejection and tables


def test_diff_rejects() -> None:
    """Bad inputs raise ValueError."""
    symbols, x_r, x_p = load("sn2")
    with pytest.raises(ValueError, match="shape"):
        diff_reactant_product(symbols, x_r, x_p[:-1])
    with pytest.raises(ValueError, match="shape"):
        diff_reactant_product(symbols[:-1], x_r, x_p)
    with pytest.raises(ValueError, match="shape"):
        diff_reactant_product(symbols, x_r.reshape(-1)[:-1], x_p.reshape(-1)[:-1])
    nan = x_p.copy()
    nan[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        diff_reactant_product(symbols, x_r, nan)
    with pytest.raises(ValueError, match="finite"):
        diff_reactant_product(symbols, np.full_like(x_r, np.inf), x_p)
    with pytest.raises(ValueError, match="no bond changes"):
        diff_reactant_product(symbols, x_r, x_r.copy())
    with pytest.raises(ValueError, match="unknown element"):
        diff_reactant_product(["Xx", *symbols[1:]], x_r, x_p)


def test_flat_and_rows_inputs_agree() -> None:
    """A ``(3N,)`` array and an ``(N, 3)`` array give the same diff and the same graph."""
    symbols, x_r, x_p = load("diels_alder")
    assert diff_reactant_product(symbols, x_r.reshape(-1), x_p.reshape(-1)) == (
        diff_reactant_product(symbols, x_r, x_p)
    )
    assert covalent_graph(symbols, x_r.reshape(-1)) == covalent_graph(symbols, x_r)
    assert diff_reactant_product(symbols, x_r, x_p).reactant_bonds == tuple(
        sorted(covalent_graph(symbols, x_r))
    )


@pytest.mark.parametrize(
    ("symbol", "cn", "label"),
    [
        ("H", 0, "s"),
        ("H", 1, "s"),
        ("Pd", 2, "sd"),
        ("Pd", 10, "sd"),
        ("Fe", 0, "sd"),
        ("La", 3, "sd"),
        ("Hf", 4, "sd"),
        ("Rf", 4, "sd"),
        ("Cl", 0, "none"),
        ("Cl", 1, "term"),
        ("O", 2, "sp"),
        ("C", 3, "sp2"),
        ("C", 4, "sp3"),
        ("P", 5, "sp3"),
        ("Zn", 2, "sd"),
        ("Ga", 3, "sp2"),
        ("Cd", 2, "sd"),
        ("In", 3, "sp2"),
        ("Lu", 3, "sd"),
        ("Hg", 2, "sd"),
        ("Tl", 3, "sp2"),
        ("Sc", 1, "sd"),
        ("Y", 1, "sd"),
        ("Ac", 1, "sd"),
        ("Cn", 1, "sd"),
        ("Nh", 1, "term"),
    ],
)
def test_hyb_table(symbol: str, cn: int, label: str) -> None:
    """The coordination-proxy table: H s, transition metals sd, others by neighbour count."""
    assert hyb_label(symbol, cn) == label
    assert label == "s" or label == "sd" or HYB_LABELS[min(cn, 4)] == label


def test_hyb_label_rejects() -> None:
    """An unknown element or a negative neighbour count raises."""
    with pytest.raises(ValueError, match="unknown element"):
        hyb_label("Xx", 1)
    with pytest.raises(ValueError, match="cn"):
        hyb_label("C", -1)
