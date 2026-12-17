"""Write the ``template.json`` of one verified metal run (release-0.7.0 slice 12, item 6).

``--run <run dir>`` reads ``<run dir>/run.json`` and the fixture it names, and writes
``<run dir>/template.json`` with exactly the keys ``tools/check_cores.py derive`` reads. Nothing
is typed by hand: the core comes from rules over the fixture's graphs.

- **Core atoms:** the active atoms of the ``r_run`` to ``p_run`` diff, plus every heavy-atom
  neighbour of an active atom in the ``r_key`` graph.
- **Order** (``atom_map``): the active metal atoms ascending, then their ``r_key`` heavy neighbours
  ascending, then the other active atoms ascending, then the remaining neighbours ascending. An
  atom is placed once, at its first group.
- **Tie-break:** the atoms the rule leaves symmetric (the two ortho carbons, the two PH3) can
  be placed in more than one way. The order is then moved to the placement the router's matcher
  picks on the run's own relaxed reactant, with the template's coordinates taken from the run's
  ``ts.xyz``, repeated to a fixed point (``refine``). A run with no fixed point is an error,
  except a cycle of orders whose matches all fit equally (``TIE_RMSD_ANG``, R43): each order is a
  placement the matcher finds optimal on the run's own reactant, so ``refine`` returns the
  lexicographically smallest order of the cycle.
- **``core_smarts``:** one ``[#Z:i]`` per core atom (map number is position + 1), the ``r_key``
  bonds among core atoms written ``~``, fragments joined by ``.``.
- **``active_primitives``:** the diff's forming then breaking bonds, on core positions.

The module also holds the per-type table (``TYPES``) that ``build_core_table.py`` and
``panel_report.py`` read.
"""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray

from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.library import CoreTemplate3D, match_core
from eta_tsopt.library.matcher import covalent_graph, diff_reactant_product
from eta_tsopt.types import InternalPrimitive

REPO: Final = Path(__file__).resolve().parents[4]
FAMILIES: Final = ("pd", "ni", "ptir", "rh", "ru")
METALS: Final = frozenset({"Pd", "Ni", "Pt", "Ir", "Rh", "Ru"})
REFINE_MAX: Final = 8
TIE_RMSD_ANG: Final = 1e-9
"""Fits closer than this (angstrom) are equal: a cycle of such matches is a tie (R43, slice 49)."""
_ROLES: Final = ("guess", "reactant", "product")

# (family, rxn, template_id, model) in table order (mission section 5.10, slice 12 item 6). The
# model is the reaction of section 5.10 in ASCII; ``reaction_class`` is built from it (R11).
TYPES: Final = (
    ("pd", "pd_oa_arcl", "pd0_pph3x2_arcl_oa_v1", "Pd(PH3)2 + ArCl -> cis-Pd(Ar)(Cl)(PH3)2"),
    ("pd", "pd_oa_arbr", "pd0_pph3x2_arbr_oa_v1", "Pd(PH3)2 + ArBr -> cis-Pd(Ar)(Br)(PH3)2"),
    ("pd", "pd_oa_ari", "pd0_pph3x2_ari_oa_v1", "Pd(PH3)2 + ArI -> cis-Pd(Ar)(I)(PH3)2"),
    ("pd", "pd_re_arar", "pd2_pph3x2_arar_re_v1", "cis-Pd(Ar)(Ph)(PH3)2 -> Ar-Ph + Pd(PH3)2"),
    (
        "pd",
        "pd_re_arn",
        "pd2_pph3x2_arpyrrolyl_re_v1",
        "cis-Pd(Ar)(pyrrolyl)(PH3)2 -> Ar-pyrrole + Pd(PH3)2",
    ),
    ("ni", "ni_oa_arcl", "ni0_pph3x2_arcl_oa_v1", "Ni(PH3)2 + ArCl -> cis-Ni(Ar)(Cl)(PH3)2"),
    ("ni", "ni_oa_arbr", "ni0_pph3x2_arbr_oa_v1", "Ni(PH3)2 + ArBr -> cis-Ni(Ar)(Br)(PH3)2"),
    ("ni", "ni_re_mear", "ni2_pph3x2_mear_re_v1", "cis-Ni(Me)(Ar)(PH3)2 -> Ar-Me + Ni(PH3)2"),
    (
        "ptir",
        "pt_oa_arh",
        "pt0_dhpe_arh_oa_v1",
        "Pt(dhpe) + C6H5X -> eta2-arene -> cis-Pt(H)(C6H4X)(dhpe)",
    ),
    (
        "ptir",
        "ir_oa_hh",
        "ir1_clco_pph3x2_hh_oa_v1",
        "trans-IrCl(CO)(PH3)2 + H2 -> Ir(H)2Cl(CO)(PH3)2",
    ),
    ("ptir", "ir_oa_ch", "ir1_cp_pph3_ch_oa_v1", "CpIr(PH3) + CH3-Ar -> CpIr(H)(CH2Ar)(PH3)"),
    (
        "ptir",
        "pt_xa_cl",
        "pt2_me_pph3x2_cl_xa_v1",
        "trans-Pt(Cl)(CH3)(PH3)2 + H-SiH2Ar -> trans-Pt(H)(CH3)(PH3)2 + Cl-SiH2Ar",
    ),
    (
        "ptir",
        "pt_xa_br",
        "pt2_me_pph3x2_br_xa_v1",
        "trans-Pt(Br)(CH3)(PH3)2 + H-SiH2Ar -> trans-Pt(H)(CH3)(PH3)2 + Br-SiH2Ar",
    ),
    (
        "rh",
        "rh_52_cleave",
        "rh1_clco_vcp_cleave_v1",
        "RhCl(CO) + vinylcyclopropane -> rhodacyclohexene",
    ),
    (
        "rh",
        "rh_52_re",
        "rh3_clco_52_re_v1",
        "rhodacyclooctadiene RhCl(CO)(C7 chain) -> cycloheptadiene + RhCl(CO)",
    ),
    ("rh", "rh_cmd", "rh3_cp_oac_cmd_v1", "[CpRh(OAc)]+ + ArH -> [CpRh(Ar)(HOAc)]+"),
    (
        "ru",
        "ru_ins_ch3",
        "ru2_nhc_s_ch3_ins_v1",
        "[Ru(CH3)(eta2-CH2=CHR)(L)(S)]+ -> Ru-CHR-CH2-CH3, 1,2-insertion",
    ),
)

Coords = NDArray[np.float64]


def _read_xyz(path: Path) -> tuple[list[str], Coords]:
    """Read the symbols and positions (Angstrom) of an XYZ file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def core_atoms(
    symbols: Sequence[str],
    key_graph: frozenset[tuple[int, int]],
    active: Sequence[int],
) -> list[int]:
    """Return the core atoms of the template rule, in ``atom_map`` order.

    Args:
        symbols: Element symbols, one per atom.
        key_graph: The covalent graph of the ``r_key`` geometry.
        active: The atoms of the forming and breaking bonds.
    """
    nbrs: dict[int, set[int]] = {i: set() for i in range(len(symbols))}
    for i, j in key_graph:
        nbrs[i].add(j)
        nbrs[j].add(i)

    def heavy(atom: int) -> set[int]:
        return {j for j in nbrs[atom] if symbols[j] != "H"}

    actives = sorted(set(active))
    metals = [i for i in actives if symbols[i] in METALS]
    metal_nbrs = sorted(set().union(*(heavy(m) for m in metals)))
    others = [i for i in actives if i not in metals]
    rest = sorted(set().union(*(heavy(a) for a in actives)))
    order: list[int] = []
    for group in (metals, metal_nbrs, others, rest):
        order += [i for i in group if i not in order]
    return order


def core_smarts(
    symbols: Sequence[str], key_graph: frozenset[tuple[int, int]], atom_map: Sequence[int]
) -> str:
    """Return the mapped SMARTS of the core: ``[#Z:i]`` atoms, every bond ``~``.

    Each connected piece of the ``r_key`` graph restricted to the core is written depth-first from
    its lowest position, neighbours ascending, with branches in parentheses; a ring closes with
    ``~<digit>``. Pieces are joined by ``.``.
    """
    place = {atom: k for k, atom in enumerate(atom_map)}
    adjacent: dict[int, list[int]] = {k: [] for k in range(len(atom_map))}
    for i, j in sorted(key_graph):
        if i in place and j in place:
            adjacent[place[i]].append(place[j])
            adjacent[place[j]].append(place[i])
    for neighbours in adjacent.values():
        neighbours.sort()

    def text(k: int) -> str:
        return f"[#{ATOMIC_NUMBERS[symbols[atom_map[k]]]}:{k + 1}]"

    order: dict[int, int] = {}
    children: dict[int, list[int]] = {}
    closures: list[tuple[int, int]] = []

    def walk(k: int, parent: int | None) -> None:
        order[k] = len(order)
        children[k] = []
        for n in adjacent[k]:
            if n == parent:
                continue
            if n not in order:
                children[k].append(n)
                walk(n, k)
            elif order[n] < order[k]:
                closures.append((n, k))

    def write(k: int, digit: dict[tuple[int, int], int]) -> str:
        out = text(k)
        for (first, second), d in digit.items():
            if k == first:
                out += str(d)
            elif k == second:
                out += f"~{d}"
        kids = children[k]
        for n, kid in enumerate(kids):
            branch = write(kid, digit)
            out += f"~{branch}" if n == len(kids) - 1 else f"(~{branch})"
        return out

    pieces: list[str] = []
    for start in range(len(atom_map)):
        if start in order:
            continue
        before = len(closures)
        walk(start, None)
        digit = {edge: n + 1 for n, edge in enumerate(sorted(closures[before:]))}
        pieces.append(write(start, digit))
    return ".".join(pieces)


def refine(
    symbols: Sequence[str],
    graph: frozenset[tuple[int, int]],
    bonds: Sequence[tuple[int, int]],
    atom_map: Sequence[int],
    run_dir: Path,
) -> list[int]:
    """Return the ``atom_map`` the matcher reproduces on the run's own reactant.

    Raises:
        ValueError: If no placement is a fixed point after ``REFINE_MAX`` steps.
    """
    _, x_r = _read_xyz(run_dir / "band" / "r_relaxed.xyz")
    _, x_p = _read_xyz(run_dir / "band" / "p_relaxed.xyz")
    _, ts = _read_xyz(run_dir / "route" / "ts.xyz")
    relaxed = diff_reactant_product(list(symbols), x_r, x_p)
    required = {tuple(sorted(e)) for e in (*relaxed.forming, *relaxed.breaking)}
    current = list(atom_map)
    pattern = core_smarts(symbols, graph, current)  # the positions stay these SMARTS atoms
    place = {atom: k for k, atom in enumerate(current)}  # so do the active positions

    def step(order: Sequence[int]) -> tuple[bool, list[int], float]:
        core = ts[list(order)]
        template = CoreTemplate3D(
            template_id="x0_refine_v1",
            reaction_class="refine",
            core_smarts=pattern,
            core_symbols=[symbols[i] for i in order],
            core_coords=[[float(v) for v in row] for row in core - core.mean(axis=0)],
            active_primitives=[
                InternalPrimitive(kind="bond", atoms=(place[i], place[j]), weight=1.0)
                for i, j in bonds
            ],
            expected_imag_freq_range=None,
            approved=False,
            provenance=[],
        )
        match = match_core(list(symbols), x_r, template, required_bonds=required)
        return bool(match.matched), [int(k) for k in match.atom_map], float(match.fit_rmsd)

    return settle(current, step)


def settle(
    start: Sequence[int], step: Callable[[Sequence[int]], tuple[bool, list[int], float]]
) -> list[int]:
    """Return the order ``step`` reproduces, or the smallest order of an equal-fit cycle.

    ``step(order)`` returns ``(matched, atom_map, fit_rmsd)``. A match that is not matched, or
    that returns its own input, is a fixed point. A match that returns an order already visited
    closes a cycle: when every fit in the cycle is within ``TIE_RMSD_ANG`` of the others, the
    lexicographically smallest order of the cycle is returned (R43).

    Raises:
        ValueError: If a cycle has unequal fits, or no placement settles in ``REFINE_MAX`` steps.
    """
    path = [list(start)]
    fits: list[float] = []
    for _ in range(REFINE_MAX):
        matched, order, fit = step(path[-1])
        if not matched or order == path[-1]:
            return path[-1]
        fits.append(fit)
        if order in path:
            first = path.index(order)
            if max(fits[first:]) - min(fits[first:]) <= TIE_RMSD_ANG:
                return min(path[first:])
            break
        path.append(order)
    raise ValueError("no fixed-point atom order")


def _option(command: Sequence[str], name: str) -> str:
    """Return the value of ``name`` in a recorded command."""
    return command[list(command).index(name) + 1]


def template_of(run_dir: Path) -> dict[str, Any]:
    """Return the ``template.json`` document of the run in ``run_dir``.

    Raises:
        ValueError: A rxn with no template id, or a fixture whose atoms differ between files.
    """
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rxn = run["rxn"]
    row = next((t for t in TYPES if t[1] == rxn), None)
    if row is None:
        raise ValueError(f"{rxn}: no template id in TYPES")
    fixture = REPO / run["fixture"]["metadata"]
    symbols, x_r = _read_xyz(REPO / run["fixture"]["reactant"])
    symbols_p, x_p = _read_xyz(REPO / run["fixture"]["product"])
    symbols_k, x_k = _read_xyz(fixture.parent / "r_key.xyz")
    if not symbols == symbols_p == symbols_k:
        raise ValueError(f"{rxn}: atom order differs between the fixture files")
    diff = diff_reactant_product(symbols, x_r, x_p)
    bonds = [*diff.forming, *diff.breaking]
    active = sorted({a for edge in bonds for a in edge})
    graph = covalent_graph(symbols, x_k)
    start = core_atoms(symbols, graph, active)
    pattern = core_smarts(symbols, graph, start)
    atom_map = refine(symbols, graph, bonds, start, run_dir)
    place = {atom: k for k, atom in enumerate(start)}
    command = list(run["route_command"])
    return {
        "template_id": row[2],
        "reaction_class": f"{rxn} (model: {row[3]}, GFN2-xTB)",
        "core_smarts": pattern,
        "core_symbols": [symbols[i] for i in atom_map],
        "atom_map": atom_map,
        "active_primitives": [
            {"kind": "bond", "atoms": [place[i], place[j]], "weight": 1.0} for i, j in bonds
        ],
        "command": command,
        "inputs": {role: _option(command, f"--{role}") for role in _ROLES},
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Write ``template.json`` into the run directory."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--run", required=True, type=Path)
    args = parser.parse_args(argv)
    run_dir = args.run if args.run.is_absolute() else REPO / args.run
    document = template_of(run_dir)
    (run_dir / "template.json").write_text(
        json.dumps(document, sort_keys=True, indent=1) + "\n", encoding="utf-8"
    )
    print(f"TEMPLATE {document['template_id']} core={len(document['atom_map'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
