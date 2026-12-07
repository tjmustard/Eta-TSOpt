"""The active rule picks the core match before the fit does (OPR.0.6.0.5 items 10-12, R7).

Per-fragment fitting lets a symmetry twin of a core (the diene reversed, the ethylene unchanged)
fit as well as the intended map, so float noise must not choose between them. No calculator runs.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray
from rdkit import Chem
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators.analytical import LEPSCalculator
from eta_tsopt.library import CoreTable, match_core, projection
from eta_tsopt.library.cores import CoreTemplate3D
from eta_tsopt.library.matcher import covalent_graph, diff_reactant_product
from eta_tsopt.router import universal
from eta_tsopt.types import Molecule

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

DATA = Path(__file__).resolve().parents[1] / "data" / "diels_alder"
DA_ID = "diels_alder_c6_4plus2_v1"
INTENDED = (0, 1, 2, 3, 4, 5)
TWIN = (3, 2, 1, 0, 4, 5)
Coords = NDArray[np.float64]


def _read_xyz(path: Path) -> tuple[list[str], Coords]:
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


SYMBOLS, X_R = _read_xyz(DATA / "reactant.xyz")
_, X_P = _read_xyz(DATA / "product_nearest.xyz")


def _template() -> CoreTemplate3D:
    (template,) = [t for t in CoreTable.load_shipped().templates if t.template_id == DA_ID]
    return template


def _required() -> set[tuple[int, ...]]:
    diff = diff_reactant_product(SYMBOLS, X_R, X_P)
    return {tuple(sorted(e)) for e in (*diff.forming, *diff.breaking)}


def _patch_fit(monkeypatch: pytest.MonkeyPatch, twin_rmsd: Callable[[float], float]) -> None:
    """Give the twin the fit ``twin_rmsd(<the intended map's fit>)``."""
    fit = projection._fit

    def _patched(
        positions: Any, components: Any, atom_map: tuple[int, ...], core: Any
    ) -> tuple[Any, float]:
        moved, rmsd = fit(positions, components, atom_map, core)
        if atom_map == TWIN:
            rmsd = twin_rmsd(fit(positions, components, INTENDED, core)[1])
        return moved, rmsd

    monkeypatch.setattr(projection, "_fit", _patched)


def _unrestricted(template: CoreTemplate3D) -> tuple[float, tuple[int, ...]]:
    """The lowest ``(fit_rmsd, atom_map)`` over every substructure match, computed directly."""
    flat = X_R.reshape(-1)
    edges = covalent_graph(SYMBOLS, flat)
    pattern = Chem.MolFromSmarts(template.core_smarts)
    order = [atom.GetAtomMapNum() - 1 for atom in pattern.GetAtoms()]
    found = projection._connectivity_mol(SYMBOLS, edges).GetSubstructMatches(
        pattern, uniquify=False
    )
    components = projection._components(projection._neighbours(len(SYMBOLS), edges))
    core = np.array(template.core_coords)
    fits = []
    for match in found:
        atom_map = tuple(t for _, t in sorted(zip(order, match, strict=True)))
        fits.append((projection._fit(X_R, components, atom_map, core)[1], atom_map))
    return min(fits)


@pytest.mark.parametrize("offset", [0.0, -1e-9], ids=["tie", "twin_lower"])
def test_da_twin(monkeypatch: pytest.MonkeyPatch, offset: float) -> None:
    """(a) The intended map is returned on the parent, however the twin's fit rounds."""
    template, required = _template(), _required()
    assert match_core(SYMBOLS, X_R, template, required_bonds=required).atom_map == INTENDED
    _patch_fit(monkeypatch, lambda rmsd: rmsd + offset)
    assert match_core(SYMBOLS, X_R, template, required_bonds=required).atom_map == INTENDED
    plain = match_core(SYMBOLS, X_R, template)
    assert (plain.fit_rmsd, plain.atom_map) == _unrestricted(template)


def test_clearly_better_twin_loses(monkeypatch: pytest.MonkeyPatch) -> None:
    """(b) A twin 0.01 Angstrom better still loses to the map that satisfies the rule."""
    template = _template()
    intended = match_core(SYMBOLS, X_R, template, required_bonds=_required()).fit_rmsd
    _patch_fit(monkeypatch, lambda rmsd: rmsd - 0.01)
    assert match_core(SYMBOLS, X_R, template).atom_map == TWIN
    match = match_core(SYMBOLS, X_R, template, required_bonds=_required())
    assert match.atom_map == INTENDED
    assert match.fit_rmsd == intended
    assert match.n_matches == 4


def test_no_matching_map_falls_back() -> None:
    """(c) A set no map can produce gives the unrestricted match."""
    template = _template()
    plain = match_core(SYMBOLS, X_R, template)
    match = match_core(SYMBOLS, X_R, template, required_bonds={(0, 1)})
    assert (match.atom_map, match.fit_rmsd, match.n_matches, match.truncated) == (
        plain.atom_map,
        plain.fit_rmsd,
        plain.n_matches,
        plain.truncated,
    )


class _Stop(Exception):
    pass


def test_router_passes_the_set(monkeypatch: pytest.MonkeyPatch) -> None:
    """(d) The projection gets the set eligibility used, so it picks the same map."""
    seen: dict[str, Any] = {}

    def _spy(objective: Any, x: Any, template: CoreTemplate3D, **kwargs: Any) -> None:
        seen.update(x=np.array(x), template=template, **kwargs)
        raise _Stop

    monkeypatch.setattr(universal, "project_conserved_core", _spy)
    molecule = Molecule(symbols=SYMBOLS, coordinates=X_R.tolist(), charge=0, spin_multiplicity=1)
    with pytest.raises(_Stop):
        universal.UniversalTSRouter().route(molecule, LEPSCalculator(), reactant=X_R, product=X_P)
    assert seen["template"].template_id == DA_ID
    assert seen["required_bonds"] == _required()
    match = match_core(SYMBOLS, seen["x"], seen["template"], required_bonds=seen["required_bonds"])
    assert match.atom_map == INTENDED
