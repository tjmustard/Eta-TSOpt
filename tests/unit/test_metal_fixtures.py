"""The metal fixtures and own held-outs (release-0.7.0 slice 08).

The goldens are the literal strings of the slice SPEC, item 7: graph facts derived from the stated
construction rules, never read from the generator's output.
"""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.library import ReactionDiff, diff_reactant_product, hyb_label

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / "tests/data"
PANEL = ("H", "Me", "OMe", "F", "CF3")
FILES = ("r_key.xyz", "p_key.xyz", "r_run.xyz", "p_run.xyz", "fixture.json")
OWN_HELDOUT = {"pd_oa_arcl": "pd", "ni_oa_arcl": "ni", "pt_oa_sih": "ptir", "rh_52_re": "rh"}
PD_PANEL = ("pd_oa_arbr", "pd_oa_ari", "pd_re_arar", "pd_re_arn")  # slice 12 adds these
RXNS = ("pd_oa_arcl", "ni_oa_arcl", "pt_oa_sih", "rh_52_re", "ru_22_form", *PD_PANEL)
HALIDE = {"pd_oa_arcl": "Cl", "ni_oa_arcl": "Cl", "pd_oa_arbr": "Br", "pd_oa_ari": "I"}
CASES = [(rxn, sub) for rxn in RXNS for sub in PANEL] + [(r, "heldout") for r in OWN_HELDOUT]

_RH_KEY = (
    "C_sp2_cn3--forming:ring3--C_sp3_cn4@Rh",
    "C_sp3_cn4--breaking:ring3--Rh_sd_cn4@Rh",
    "C_sp2_cn3--breaking:ring3--Rh_sd_cn4@Rh",
)
KEY_GOLDEN = {
    "pd_oa_arcl": (
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
        "Cl_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
        "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Pd",
    ),
    "ni_oa_arcl": (
        "C_sp2_cn3--forming:ring3--Ni_sd_cn2@Ni",
        "Cl_term_cn1--forming:ring3--Ni_sd_cn2@Ni",
        "C_sp2_cn3--breaking:ring3--Cl_term_cn1@Ni",
    ),
    "pd_oa_arbr": (
        "Br_term_cn1--breaking:ring3--C_sp2_cn3@Pd",
        "Br_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
    ),
    "pd_oa_ari": (
        "C_sp2_cn3--breaking:ring3--I_term_cn1@Pd",
        "C_sp2_cn3--forming:ring3--Pd_sd_cn2@Pd",
        "I_term_cn1--forming:ring3--Pd_sd_cn2@Pd",
    ),
    # Two Pd-C bonds break with one descriptor, so the arar key list holds it twice.
    "pd_re_arar": (
        "C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd",
        "C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd",
        "C_sp2_cn3--forming:ring3--C_sp2_cn3@Pd",
    ),
    "pd_re_arn": (
        "C_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd",
        "C_sp2_cn3--forming:ring3--N_sp2_cn3@Pd",
        "N_sp2_cn3--breaking:ring3--Pd_sd_cn4@Pd",
    ),
    "pt_oa_sih": (
        "Pt_sd_cn2--forming:ring3--Si_sp3_cn4@Pt",
        "H_s_cn1--forming:ring3--Pt_sd_cn2@Pt",
        "H_s_cn1--breaking:ring3--Si_sp3_cn4@Pt",
    ),
    "rh_52_re": _RH_KEY,
    "ru_22_form": (
        "C_sp2_cn3--forming:ring4--Ru_sd_cn3@Ru",
        "C_sp2_cn3--forming:ring4--C_sp2_cn3@Ru",
        "C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3--C_sp2_cn3@Ru",
        "C_sp2_cn3--C_sp2_cn3--C_sp2_cn3--Ru_sd_cn3@Ru",
    ),
}
RUN_GOLDEN = {
    "pd_oa_arcl": (
        "C_sp3_cn4--breaking:ring3--Cl_sp_cn2@Pd",
        "C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd",
    ),
    "ni_oa_arcl": (
        "Cl_term_cn1--forming:ring3--Ni_sd_cn4@Ni",
        "C_sp3_cn4--breaking:ring3--Ni_sd_cn4@Ni",
        "C_sp3_cn4--breaking:ring3--Cl_term_cn1@Ni",
        "C_sp3_cn4--Ni_sd_cn4--Cl_term_cn1@Ni",
    ),
    "pd_oa_arbr": (
        "Br_sp_cn2--breaking:ring3--C_sp3_cn4@Pd",
        "C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd",
    ),
    "pd_oa_ari": (
        "C_sp3_cn4--breaking:ring3--I_sp_cn2@Pd",
        "C_sp3_cn4--breaking:ring3--Pd_sd_cn5@Pd",
    ),
    "pd_re_arar": KEY_GOLDEN["pd_re_arar"],
    "pd_re_arn": KEY_GOLDEN["pd_re_arn"],
    "pt_oa_sih": ("H_s_cn2--breaking:ring3--Si_sp3_cn5@Pt",),
    "rh_52_re": _RH_KEY,
    "ru_22_form": (
        "C_sp2_cn3--forming:ring3--C_sp3_cn4@Ru",
        "C_sp3_cn4--breaking:ring3--Ru_sd_cn5@Ru",
    ),
}
CHARGE_MULT = {rxn: (0, 1) for rxn in RXNS}  # mission release-0.7.0, section 5.10


def _generator() -> ModuleType:
    path = REPO / "research/cores/v0.7.0/tools/make_metal_fixtures.py"
    spec = importlib.util.spec_from_file_location("make_metal_fixtures", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # No bytecode: check_cores scans research/cores, and a .pyc holds the checkout's path.
    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
    return module


def directory(rxn: str, sub: str) -> Path:
    """Return the committed directory of one fixture."""
    if sub == "heldout":
        return DATA / "heldout" / OWN_HELDOUT[rxn]
    return DATA / "metal" / rxn / sub


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    """Read the symbols and positions of an XYZ file."""
    lines = path.read_text().splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows])


def diff(rxn: str, sub: str, kind: str) -> tuple[list[str], ReactionDiff]:
    """Return the symbols and the ``key`` or ``run`` diff of one fixture."""
    d = directory(rxn, sub)
    symbols, x_r = read_xyz(d / f"r_{kind}.xyz")
    symbols_p, x_p = read_xyz(d / f"p_{kind}.xyz")
    assert symbols == symbols_p
    return symbols, diff_reactant_product(symbols, x_r, x_p)


def keys(result: ReactionDiff) -> list[str]:
    """Return every key of a diff, sorted."""
    return sorted(p.key for p in result.bonds + result.angles + result.dihedrals)


@pytest.mark.parametrize(("rxn", "sub"), CASES)
def test_fixtures_regenerate_identical(rxn: str, sub: str, tmp_path: Path) -> None:
    """Regeneration into ``tmp_path`` gives the committed bytes."""
    written = _generator().write(rxn, sub, tmp_path)
    for name in FILES:
        assert (written / name).read_bytes() == (directory(rxn, sub) / name).read_bytes(), name


@pytest.mark.parametrize(("rxn", "sub"), CASES)
def test_gate_key_diffs_golden(rxn: str, sub: str) -> None:
    """The key diff's keys are the golden ones; the changed bonds are the ones they name."""
    _, result = diff(rxn, sub, "key")
    golden = KEY_GOLDEN[rxn]
    assert keys(result) == sorted(golden)
    assert len(result.forming) == sum("--forming:" in k for k in golden)
    assert len(result.breaking) == sum("--breaking:" in k for k in golden)


@pytest.mark.parametrize(("rxn", "sub"), CASES)
def test_gate_run_diffs_golden(rxn: str, sub: str) -> None:
    """The run diff has the golden bonds (by atom) and keys, each with the metal token."""
    symbols, result = diff(rxn, sub, "run")
    record = json.loads((directory(rxn, sub) / "fixture.json").read_text())
    metal = next(i for i, s in enumerate(symbols) if s in ("Pd", "Ni", "Pt", "Rh", "Ru"))
    assert keys(result) == sorted(RUN_GOLDEN[rxn])
    assert all(k.endswith(f"@{symbols[metal]}") for k in keys(result))

    def pairs(edges: tuple[tuple[int, int], ...]) -> set[frozenset[int]]:
        return {frozenset(e) for e in edges}

    forming, breaking = pairs(result.forming), pairs(result.breaking)
    if rxn in HALIDE:
        ipso, ortho = record["eta2_atoms"]
        cl = next(
            i
            for e in result.breaking
            if ipso in e
            for i in e
            if i != ipso and symbols[i] == HALIDE[rxn]
        )
        assert breaking == {frozenset((ipso, cl)), frozenset((metal, ortho))}
        assert forming == (set() if rxn.startswith("pd_") else {frozenset((metal, cl))})
    elif rxn == "pt_oa_sih":
        assert forming == set()
        assert breaking == {frozenset(record["eta2_atoms"])}
    elif rxn == "ru_22_form":
        beta = 0  # the olefin's CH2 terminus
        (c1_beta,) = result.forming
        assert beta in c1_beta and symbols[sum(c1_beta) - beta] == "C"
        assert breaking == {frozenset((metal, beta))}
    else:
        d = directory(rxn, sub)
        assert (d / "r_run.xyz").read_bytes() == (d / "r_key.xyz").read_bytes()
        joined = [symbols[i] + symbols[j] for i, j in result.forming]
        assert joined == (["CN"] if rxn == "pd_re_arn" else ["CC"])
        assert len(breaking) == 2 and all(metal in e for e in breaking)
    d = directory(rxn, sub)
    assert (d / "p_run.xyz").read_bytes() == (d / "p_key.xyz").read_bytes()


@pytest.mark.parametrize("rxn", RXNS)
def test_active_descriptors_equal_across_substituents(rxn: str) -> None:
    """Each substituent gives the same active-atom descriptors."""

    def descriptors(sub: str) -> list[str]:
        symbols, result = diff(rxn, sub, "key")
        active = {i for e in result.forming + result.breaking for i in e}
        record = json.loads((directory(rxn, sub) / "fixture.json").read_text())
        assert record["active_atoms"] == sorted(active)
        return sorted(
            f"{symbols[i]}_{hyb_label(symbols[i], result.cn[i])}_cn{result.cn[i]}" for i in active
        )

    reference = descriptors("H")
    for sub in PANEL[1:]:
        assert descriptors(sub) == reference, sub


@pytest.mark.parametrize(("rxn", "sub"), CASES)
def test_charge_multiplicity(rxn: str, sub: str) -> None:
    """``fixture.json`` records the mission's charge and multiplicity and a relative command."""
    record = json.loads((directory(rxn, sub) / "fixture.json").read_text())
    assert (record["charge"], record["multiplicity"]) == CHARGE_MULT[rxn]
    assert record["multiplicity_reason"]
    assert record["rxn"] == rxn and record["sub"] == sub
    assert record["command"].startswith("uv run python research/")
    assert "/home/" not in record["command"]
