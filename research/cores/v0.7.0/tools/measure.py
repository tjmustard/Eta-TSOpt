"""Record and drive one measurement of the Phase G follow-up (release-0.7.0 slice 21).

``--item <1-7> --rxn <rxn>`` runs one (item, reaction) pair of ``PLAN`` once and writes its run
directory under ``research/cores/v0.7.0/measure/``. ``run.json`` is written first, with
``status: started``, the command and every setting, and rewritten with the results. A pair that has
a ``run.json`` is refused (exit 2) before a calculator exists.

None of these runs is a gate attempt. Exit 0: the item ran and was recorded, whatever it found.
Exit 1: it stopped on a calculator or coordinate error (recorded). Exit 2: refused. Exit 3: item 7
only, the local Ru files are absent or changed; nothing is written.
"""

import argparse
import hashlib
import inspect
import json
import math
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

import eta_tsopt
from eta_tsopt.calculators.base import CalculatorProtocol
from eta_tsopt.calculators.xtb_cli import XTBCliCalculator, resolve_binary
from eta_tsopt.coords.constants import COVALENT_FACTOR, COVALENT_RADII_ANG
from eta_tsopt.coords.geodesic import GeodesicInternals
from eta_tsopt.elements import ATOMIC_NUMBERS
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import covalent_graph, diff_reactant_product
from eta_tsopt.library.matcher import ReactionDiff
from eta_tsopt.library.schema import TRANSITION_Z
from eta_tsopt.opt.irc import IRCVerifier
from eta_tsopt.opt.lanczos import GeodesicLanczosRFO
from eta_tsopt.opt.minimize import FMAX_PHYSICAL, GeodesicMinimizer, MinimizeResult
from eta_tsopt.opt.neb_idpp import (
    BAND_FTOL,
    BAND_K_SPRING,
    BAND_MAXITER,
    CI_SWITCH_FPERP,
    FMAX_CI,
    IDPP_GTOL,
    IDPP_MAXITER,
    K_IMAGES,
    K_SPRING,
    ClimbingImageNEB,
    IDPPBandInterpolator,
    IDPPInterpolator,
    idpp_seed,
)
from eta_tsopt.opt.objective import Objective
from eta_tsopt.opt.prfo import GeodesicPRFOOptimizer
from eta_tsopt.probe.subspace_2n import FMAX_PROBE, Subspace2NProber
from eta_tsopt.router.universal import _reaction_match
from eta_tsopt.scan import FMAX_SCAN, BracketedBisectionScanner
from eta_tsopt.types import EvalResult, InternalPrimitive, Molecule
from eta_tsopt.units import forces_bohr_to_gradient_ang

REPO: Final = Path(__file__).resolve().parents[4]
CORES: Final = "research/cores/v0.7.0"
TOOLS: Final = f"{CORES}/tools"

PLAN: Final = (
    (1, "pd_oa_arcl"),
    (1, "rh_52_re"),
    (2, "pd_oa_arcl"),
    (2, "ni_oa_arcl"),
    (2, "rh_52_re"),
    (3, "rh_52_re"),
    (4, "pt_oa_sih"),
    (5, "ni_oa_arcl"),
    (5, "ru_22_form"),
    (6, "pd_oa_arcl"),
    (7, "ru_22_form"),
)
ITEM_DIRS: Final = {
    1: "1-prfo-guess",
    2: "2-a2-prfo",
    3: "3-probe",
    4: "4-pt-frozen",
    5: "5-band-iter",
    6: "6-lanczos",
    7: "7-ru-nh",
}
SI_H_TARGET_ANG: Final = 1.700


# ---------------------------------------------------------------------------------------------
# Settings: one table, every keyword of every constructed signature.
# ---------------------------------------------------------------------------------------------


class Data:
    """A setting whose value is a run input (a geometry, the symbols): recorded by description."""

    def __init__(self, what: str) -> None:
        """Describe the run input."""
        self.what = what


class Measure:
    """A value set for this measurement, with the reason."""

    def __init__(self, value: Any, why: str) -> None:
        """Hold the value and why it was set."""
        self.value = value
        self.why = why


_WHY_PRE_RELAX: Final = "replicates Subspace2NProber's pre-relax"

CALCULATOR: Final = (
    XTBCliCalculator,
    {"method": "gfn2", "solvent": None, "n_threads": 1, "binary": None, "timeout_s": 3600.0},
)
_MOLECULE: Final = (
    Molecule,
    {
        "symbols": Data("fixture r_run.xyz symbols"),
        "coordinates": Data("the item's starting geometry"),
        "charge": Data("fixture.json charge"),
        "spin_multiplicity": Data("fixture.json multiplicity"),
        "active_atom_indices": [],
        "metadata": {},
    },
)
_OBJECTIVE: Final = (
    Objective,
    {"calculator": Data("the recorded calculator"), "template": Data("the Molecule")},
)
_INTERNALS: Final = (
    GeodesicInternals,
    {"symbols": Data("fixture r_run.xyz symbols"), "active_primitives": ()},
)
_INTERNALS_ACTIVE: Final = (
    GeodesicInternals,
    {"symbols": Data("fixture r_run.xyz symbols"), "active_primitives": Data("the actives")},
)
_PRFO: Final = (
    GeodesicPRFOOptimizer,
    {
        "coords": Data("GeodesicInternals"),
        "trust_radius": 0.15,
        "fmax": FMAX_PHYSICAL,
        "max_steps": 100,
        "max_hessian_refreshes": 3,
        "initial_mode": None,
    },
)
_PRFO_WHY: Final = {
    "initial_mode": "follows the lowest mode; find_ts_b1 passes the band's tangent, which "
    "Phase G did not record"
}


def _minimizer(
    fmax: Any = FMAX_PHYSICAL, frozen: Any = (), max_steps: int = 200
) -> tuple[type, dict[str, Any]]:
    return (
        GeodesicMinimizer,
        {
            "coords": Data("GeodesicInternals"),
            "fmax": fmax,
            "max_steps": max_steps,
            "trust_radius": 0.15,
            "frozen_primitive_indices": frozen,
            "initial_hessian": "identity",
        },
    )


_IRC: Final = (
    IRCVerifier,
    {
        "minimizer_factory": Data("returns IRC.GeodesicMinimizer"),
        "mode": "frequencies",
        "masses": None,
        "rigid_modes": "auto",
        "displacement": 0.15,
        "imag_cutoff_cm1": -50.0,
        "eig_cutoff": -1e-3,
        "distinct_tol": 0.1,
    },
)
_SEARCH: Final = {
    "GeodesicInternals": _INTERNALS,
    "GeodesicPRFOOptimizer": _PRFO,
    "IRC.GeodesicMinimizer": _minimizer(),
    "IRCVerifier": _IRC,
}
_SCANNER: Final = (
    BracketedBisectionScanner,
    {
        "initial_step": None,
        "contraction": 0.5,
        "max_total_disp": 0.85,
        "max_points": 60,
        "uphill_tolerance": 1e-6,
        "fmax": FMAX_SCAN,
        "max_relax_steps": 200,
    },
)
# The tunable keywords of ``.scan``; its data arguments and output path are run inputs.
_SCAN_CALL: Final = (
    BracketedBisectionScanner.scan,
    {"masses": None, "k_eff": None, "motif_max_bound": None, "bystander_exempt": ()},
)
_PROBER: Final = (
    Subspace2NProber,
    {
        "mode": "relaxed",
        "deltas": None,
        "executor": "serial",
        "max_workers": None,
        "pre_relax": True,
        "fmax": FMAX_PROBE,
        "max_relax_steps": 200,
        "slip_rmsd": 0.25,
        "max_slip_halvings": 3,
        "negative_curvature_threshold": 1e-3,
    },
)

_COMMON: Final = {"XTBCliCalculator": CALCULATOR, "Molecule": _MOLECULE, "Objective": _OBJECTIVE}

SETTINGS: Final[dict[int, dict[str, tuple[Any, dict[str, Any]]]]] = {
    1: {**_COMMON, **_SEARCH},
    2: {
        **_COMMON,
        "BracketedBisectionScanner": _SCANNER,
        "BracketedBisectionScanner.scan": _SCAN_CALL,
        **_SEARCH,
    },
    3: {
        **_COMMON,
        "Subspace2NProber": _PROBER,
        "GeodesicInternals": _INTERNALS_ACTIVE,
        "GeodesicMinimizer": _minimizer(
            fmax=Measure(FMAX_PROBE, _WHY_PRE_RELAX),
            frozen=Measure(Data("range(len(actives))"), _WHY_PRE_RELAX),
        ),
    },
    4: {
        **_COMMON,
        "frozen.GeodesicInternals": _INTERNALS_ACTIVE,
        "frozen.GeodesicMinimizer": _minimizer(frozen=Measure((0,), "advisor item 4: Si-H frozen")),
        "release.GeodesicInternals": _INTERNALS,
        "release.GeodesicMinimizer": _minimizer(),
    },
    5: {
        **_COMMON,
        "IDPPBandInterpolator": (
            IDPPBandInterpolator,
            {
                "n_images": K_IMAGES,
                "k_spring": BAND_K_SPRING,
                "ftol": BAND_FTOL,
                "maxiter": BAND_MAXITER,
                "seed": 0,
            },
        ),
        "IDPPInterpolator": (
            IDPPInterpolator,
            {"n_images": K_IMAGES, "gtol": IDPP_GTOL, "maxiter": IDPP_MAXITER, "seed": 0},
        ),
        "ClimbingImageNEB": (
            ClimbingImageNEB,
            {
                "k_spring": K_SPRING,
                "ci_switch_fperp": CI_SWITCH_FPERP,
                "fmax_ci": FMAX_CI,
                "max_iter": Measure(
                    5000,
                    "5 x the default 1000, about 9 x the 576 iterations of the slowest band that "
                    "converged in Phase G (rh: (5186 - 2)/9); enough to show convergence or a "
                    "plateau in max_perp_force, at an expected wall of about 20 min (Ni) and "
                    "90 min (Ru).",
                ),
                "dt0": 0.1,
                "dt_max": 1.0,
                "max_atom_step": 0.1,
                "executor": "serial",
                "max_workers": None,
            },
        ),
    },
    6: {
        **_COMMON,
        "GeodesicInternals": _INTERNALS,
        "GeodesicLanczosRFO": (
            GeodesicLanczosRFO,
            {
                "coords": Data("GeodesicInternals"),
                "trust_radius": 0.15,
                "fmax": FMAX_PHYSICAL,
                "max_steps": 200,
                "max_lanczos": 6,
                "hvp_epsilon": 1e-4,
                "hvp_epsilon_cartesian": 1e-4,
                "lanczos_tol_abs": 1e-4,
                "seed": 0,
            },
        ),
    },
    7: {},
}


def _plain(value: Any) -> Any:
    """Return a setting's value as JSON."""
    if isinstance(value, Data):
        return f"<{value.what}>"
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    return value


# Defaults the library changed after these runs were measured (R39; ADR-0074 raised the cap to
# 500). The tool still passes each value explicitly; its label is checked against the default
# it was measured under, so every committed record stays as it ran.
_MEASURED_DEFAULTS: Final = {
    (BracketedBisectionScanner, "max_relax_steps"): 200,
    (Subspace2NProber, "max_relax_steps"): 200,
}


def settings_record(item: int) -> dict[str, dict[str, dict[str, Any]]]:
    """Return ``{object: {parameter: {value, source, why}}}`` for one item.

    ``required``: no signature default. ``default``: equal to it. ``measurement``: set for this
    measurement (a ``Measure`` entry), with the reason.
    """
    record: dict[str, dict[str, dict[str, Any]]] = {}
    for name, (target, values) in SETTINGS[item].items():
        parameters = inspect.signature(target).parameters
        rows: dict[str, dict[str, Any]] = {}
        for key, value in values.items():
            default = parameters[key].default if key in parameters else inspect.Parameter.empty
            if target is Molecule:
                field = Molecule.model_fields[key]
                default = (
                    inspect.Parameter.empty
                    if field.is_required()
                    else field.get_default(call_default_factory=True)
                )
            default = _MEASURED_DEFAULTS.get((target, key), default)
            why = None
            if isinstance(value, Data) and default is not inspect.Parameter.empty:
                continue  # a run input (the actives), recorded in the item's result fields
            if isinstance(value, Measure):
                source, why, value = "measurement", value.why, value.value
            elif default is inspect.Parameter.empty:
                source = "required"
            else:
                source = "default"
                if _plain(value) != _plain(default):
                    raise ValueError(f"{name}.{key}: {value!r} is not the default {default!r}")
            if why is None:
                why = _PRFO_WHY.get(key) if target is GeodesicPRFOOptimizer else None
            rows[key] = {"value": _plain(value), "source": source, "why": why}
        record[name] = rows
    if item == 4:
        record["geometry"] = {
            "si_h_target_ang": {
                "value": SI_H_TARGET_ANG,
                "source": "measurement",
                "why": "advisor item 4: Si-H frozen near 1.7 Å",
            }
        }
    return record


def _build(item: int, name: str, **data: Any) -> Any:
    """Construct (or call) one ``SETTINGS`` entry with every keyword of the table passed."""
    target, values = SETTINGS[item][name]
    arguments: dict[str, Any] = {}
    for key, value in values.items():
        if isinstance(value, Measure):
            value = value.value
        if isinstance(value, Data):
            value = data[key]
        arguments[key] = value
    return target(**arguments)


def _kwargs(item: int, name: str) -> dict[str, Any]:
    """Return the plain keywords of one ``SETTINGS`` entry."""
    return {
        key: value.value if isinstance(value, Measure) else value
        for key, value in SETTINGS[item][name][1].items()
    }


# ---------------------------------------------------------------------------------------------
# The recording wrapper and file helpers.
# ---------------------------------------------------------------------------------------------


def _finite(value: float) -> float | None:
    return float(value) if math.isfinite(value) else None


def _jsonable(value: Any) -> Any:
    """Return ``value`` as strict JSON: arrays to lists, non-finite floats to ``None``."""
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.ndarray):
        return _jsonable(value.tolist())
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return _finite(float(value))
    return value


class Recorder:
    """Forward every evaluation unchanged and record it.

    ``grad_calls`` and ``hess_calls`` count as ``Objective`` does: an evaluation that returned a
    Hessian counts in ``hess_calls``, one that returned a gradient and no Hessian in ``grad_calls``.
    """

    def __init__(self, calculator: CalculatorProtocol) -> None:
        """Wrap ``calculator`` with empty counts."""
        self.calculator = calculator
        self.part = "main"
        self.history: list[dict[str, Any]] = []
        self.grad_calls = 0
        self.hess_calls = 0
        self.fd_gradient_runs = 0
        self._previous: np.ndarray | None = None

    def evaluate(self, state: Any, *, forces: bool = True, hessian: bool = False) -> EvalResult:
        """Evaluate, record and return the calculator's result unchanged."""
        result = self.calculator.evaluate(state, forces=forces, hessian=hessian)
        x = np.array(state.coordinates, dtype=np.float64).ravel()
        step = None if self._previous is None else float(np.linalg.norm(x - self._previous))
        self._previous = x
        gradient_max = None
        if result.forces_hartree_per_bohr is not None:
            gradient = forces_bohr_to_gradient_ang(result.forces_hartree_per_bohr)
            gradient_max = float(np.abs(gradient).max())
        has_hessian = result.hessian_hartree_per_bohr2 is not None
        if has_hessian:
            self.hess_calls += 1
        elif gradient_max is not None:
            self.grad_calls += 1
        self.fd_gradient_runs += result.fd_gradient_runs
        self.history.append(
            {
                "part": self.part,
                "energy_eh": float(result.energy_hartree),
                "gradient_max_eh_per_ang": gradient_max,
                "hessian": has_hessian,
                "step_len_proxy": step,
            }
        )
        return result

    def new_part(self, part: str) -> None:
        """Tag what follows; its first step length has no predecessor."""
        self.part = part
        self._previous = None

    def counts(self) -> dict[str, int]:
        """Return the three counts."""
        return {
            "grad_calls": self.grad_calls,
            "hess_calls": self.hess_calls,
            "fd_gradient_runs": self.fd_gradient_runs,
        }


def scrub(text: str) -> str:
    """Replace the home directory, and any other home path, with ``<home>``."""
    home = str(Path.home())
    if len(home) > 1:
        text = text.replace(home, "<home>")
    return re.sub(r"/(?:home|Users)/[A-Za-z0-9_.-]+", "<home>", text)


def _write_json(path: Path, document: Any, mode: str = "w") -> None:
    text = scrub(json.dumps(_jsonable(document), sort_keys=True, indent=1, allow_nan=False))
    with path.open(mode, encoding="utf-8") as handle:
        handle.write(text + "\n")


def read_xyz(path: Path) -> tuple[list[str], np.ndarray]:
    """Read the symbols and the flat positions of an XYZ file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in lines[2 : 2 + int(lines[0])]]
    return [r[0] for r in rows], np.array([[float(v) for v in r[1:4]] for r in rows]).ravel()


def _frame(symbols: Sequence[str], x: np.ndarray, comment: str) -> str:
    rows = [
        f"{s} {a:.10f} {b:.10f} {c:.10f}"
        for s, (a, b, c) in zip(symbols, np.reshape(x, (-1, 3)), strict=True)
    ]
    return "\n".join([str(len(symbols)), comment, *rows]) + "\n"


class Run:
    """One run directory: its inputs, the molecule, the recorded calculator and the results."""

    def __init__(self, item: int, rxn: str, directory: Path) -> None:
        """Name the pair, its run directory and its input paths."""
        self.item, self.rxn, self.directory = item, rxn, directory
        self.inputs: dict[str, str] = {}
        self.fixture = f"tests/data/metal/{rxn}/H"
        self.band = f"{CORES}/{rxn}/H/band"

    def text(self, rel: str) -> str:
        """Read an input and record its sha256."""
        data = (REPO / rel).read_bytes()
        self.inputs[rel] = hashlib.sha256(data).hexdigest()
        return data.decode("utf-8")

    def xyz(self, rel: str) -> tuple[list[str], np.ndarray]:
        """Read an input geometry in the fixture's atom order."""
        self.text(rel)
        symbols, x = read_xyz(REPO / rel)
        if hasattr(self, "symbols") and symbols != self.symbols:
            raise ValueError(f"{rel}: atom order differs from the fixture")
        return symbols, x

    def load(self) -> None:
        """Read the fixture: symbols, charge, multiplicity and the declared bonds."""
        self.meta = json.loads(self.text(f"{self.fixture}/fixture.json"))
        self.symbols, self.r_run = self.xyz(f"{self.fixture}/r_run.xyz")
        _, self.p_run = self.xyz(f"{self.fixture}/p_run.xyz")
        self.declared = diff_reactant_product(self.symbols, self.r_run, self.p_run)

    def start(self, rel: str) -> np.ndarray:
        """Read an input geometry's coordinates."""
        return self.xyz(rel)[1]

    def relaxed_diff(self) -> tuple[ReactionDiff, np.ndarray, np.ndarray]:
        """Return the diff of the band's relaxed ends, and the ends."""
        r = self.start(f"{self.band}/r_relaxed.xyz")
        p = self.start(f"{self.band}/p_relaxed.xyz")
        return diff_reactant_product(self.symbols, r, p), r, p

    def molecule(self, x: np.ndarray) -> Molecule:
        """Build the molecule at ``x``."""
        return _build(
            self.item,
            "Molecule",
            symbols=list(self.symbols),
            coordinates=np.reshape(x, (-1, 3)).tolist(),
            charge=self.meta["charge"],
            spin_multiplicity=self.meta["multiplicity"],
        )

    def objective(self, calculator: Recorder, x: np.ndarray) -> Objective:
        """Build an objective on the recorded calculator."""
        return _build(self.item, "Objective", calculator=calculator, template=self.molecule(x))

    def internals(
        self, name: str = "GeodesicInternals", actives: Sequence[InternalPrimitive] = ()
    ) -> GeodesicInternals:
        """Build the geodesic internals of one settings entry."""
        return _build(self.item, name, symbols=self.symbols, active_primitives=tuple(actives))

    def minimizer(self, name: str, coords: GeodesicInternals, **data: Any) -> GeodesicMinimizer:
        """Build the minimiser of one settings entry."""
        return _build(self.item, name, coords=coords, **data)

    def save_xyz(self, name: str, x: np.ndarray, comment: str = "") -> None:
        """Write one geometry into the run directory."""
        (self.directory / name).write_text(
            _frame(self.symbols, x, comment or name.removesuffix(".xyz")), encoding="utf-8"
        )

    def graph_changes(self, x: np.ndarray, reference: np.ndarray) -> dict[str, list[list[int]]]:
        """Return the bonds ``x`` gains and loses against ``reference``."""
        here = covalent_graph(self.symbols, x)
        there = covalent_graph(self.symbols, reference)
        return {
            "gained": [list(e) for e in sorted(here - there)],
            "lost": [list(e) for e in sorted(there - here)],
        }


# ---------------------------------------------------------------------------------------------
# The items. Each returns (result fields, stop reason, outcome, stopped on an error).
# ---------------------------------------------------------------------------------------------

_ERRORS: Final = ("calculator_error", "coordinate_error")
Outcome = tuple[dict[str, Any], str, str, bool]


def _search_and_check(
    run: Run, calculator: Recorder, x0: np.ndarray, fields: dict[str, Any]
) -> Outcome:
    """Item 1(b) to (e): P-RFO from ``x0``, then the IRC and the reaction matches."""
    item = run.item
    calculator.new_part("prfo")
    optimizer = _build(item, "GeodesicPRFOOptimizer", coords=run.internals())
    ts = optimizer.optimize(run.objective(calculator, x0), x0)
    diagnostics = ts.diagnostics
    x_ts = ts.ts_molecule.coords_array().ravel()
    fields["prfo"] = {
        "converged": ts.converged,
        "stop_reason": diagnostics["stop_reason"],
        "n_steps": diagnostics["n_steps"],
        "n_hessian_refreshes": diagnostics["n_hessian_refreshes"],
        "trust_radius_final": diagnostics["trust_radius_final"],
        "energy_ha": ts.energy_ha,
        "followed_eigenvalue": diagnostics["followed_eigenvalue"],
        "n_negative_eigenvalues": diagnostics["n_negative_eigenvalues"],
        "error": diagnostics.get("error"),
    }
    run.save_xyz("ts.xyz", x_ts)
    fields["irc"] = fields["irc_reaction_match"] = fields["declared_reaction_match"] = None
    stop = diagnostics["stop_reason"]
    if not ts.converged:
        return fields, stop, "not_verified:not_converged", stop in _ERRORS

    relaxed_diff, _, _ = run.relaxed_diff()
    calculator.new_part("irc")
    verifier = _build(
        item,
        "IRCVerifier",
        minimizer_factory=lambda: run.minimizer("IRC.GeodesicMinimizer", run.internals()),
    )
    report = verifier.verify(run.objective(calculator, x_ts), x_ts)
    sides = {"forward": report.forward, "backward": report.backward}
    errored = report.error is not None
    side_records: dict[str, Any] = {}
    for name, side in sides.items():
        if side is None:
            continue
        run.save_xyz(f"irc_{name}.xyz", side.x)
        side_records[name] = _relax_record(side)
        errored |= side.diagnostics["stop_reason"] in _ERRORS
        side_records[name]["changes_vs_ts"] = run.graph_changes(side.x, x_ts)
        side_records[name]["changes_vs_r_run"] = run.graph_changes(side.x, run.r_run)
    fields["irc"] = {
        "irc_verified": report.irc_verified,
        "n_below_cutoff": report.n_below_cutoff,
        "imaginary_freq_cm1": report.imaginary_freq_cm1,
        "distinct": report.distinct,
        "both_below_ts": report.both_below_ts,
        "error": report.error,
        "sides": side_records,
    }
    match = declared = False
    if report.forward is not None and report.backward is not None:
        match = _reaction_match(run.symbols, relaxed_diff, report)
        declared = _reaction_match(run.symbols, run.declared, report)
    fields["irc_reaction_match"], fields["declared_reaction_match"] = match, declared
    failing = [
        name
        for name, ok in (
            ("irc_not_verified", report.irc_verified),
            (f"n_below_cutoff_{report.n_below_cutoff}", report.n_below_cutoff == 1),
            ("reaction_mismatch", match),
        )
        if not ok
    ]
    outcome = f"not_verified:{failing[0]}" if failing else "verified"
    return fields, stop, outcome, errored


def _relax_record(result: MinimizeResult) -> dict[str, Any]:
    diagnostics = result.diagnostics
    return {
        "converged": result.converged,
        "stop_reason": diagnostics["stop_reason"],
        "n_steps": diagnostics["n_steps"],
        "n_rejected": diagnostics["n_rejected"],
        "trust_radius_initial": diagnostics["trust_radius_initial"],
        "trust_radius_final": diagnostics["trust_radius_final"],
        "gradient_max": result.gradient_max,
        "energy_eh": result.energy_eh,
        "error": diagnostics.get("error"),
    }


def item1(run: Run, calculator: Recorder) -> Outcome:
    """P-RFO from the band's guess, then the check."""
    x0 = run.start(f"{run.band}/guess.xyz")
    return _search_and_check(run, calculator, x0, {})


def item2(run: Run, calculator: Recorder) -> Outcome:
    """The A2 scanner from the relaxed reactant, then P-RFO if it bracketed."""
    x0 = run.start(f"{run.band}/r_relaxed.xyz")
    actives = [bond.primitive for bond in run.declared.bonds]
    direction = [1.0 if bond.action == "breaking" else -1.0 for bond in run.declared.bonds]
    calculator.new_part("scan")
    scanner = _build(run.item, "BracketedBisectionScanner")
    scan = scanner.scan(
        run.objective(calculator, x0),
        x0,
        actives,
        direction,
        trajectory_path=run.directory / "scan.xyz",
        **_kwargs(run.item, "BracketedBisectionScanner.scan"),
    )
    diagnostics = scan.diagnostics
    fields: dict[str, Any] = {
        "scan": {
            "converged": scan.converged,
            "stop_reason": scan.stop_reason,
            "n_records": len(scan.records),
            "bracket": scan.bracket,
            "best_displacement": scan.best_displacement,
            "best_index": scan.best_index,
            "best_energy_eh": scan.best_energy_eh,
            "step_cutoff": scan.step_cutoff,
            "final_step": scan.final_step,
            "initial_step_resolved": diagnostics["initial_step"],
            "actives": [
                {"atoms": b.primitive.atoms, "action": b.action} for b in run.declared.bonds
            ],
            "direction": scan.direction,
            "q0_active_values": scan.q0_active_values,
            "error": diagnostics.get("error"),
            "bystander_pair": diagnostics.get("bystander_pair"),
            "records": [
                {
                    "step_idx": r.step_idx,
                    "displacement": r.displacement,
                    "energy_eh": r.energy_eh,
                    "phase": r.phase,
                    "outcome": r.outcome,
                    "relax_converged": r.relax_converged,
                    "active_values": r.active_values,
                }
                for r in scan.records
            ],
        }
    }
    if not scan.converged:
        return fields, scan.stop_reason, f"scan:{scan.stop_reason}", scan.stop_reason in _ERRORS
    return _search_and_check(run, calculator, np.array(scan.best_coords), fields)


def item3(run: Run, calculator: Recorder) -> Outcome:
    """The probe, then its pre-relax again, alone."""
    x0 = run.start(f"{run.band}/guess.xyz")
    diff, _, p_relaxed = run.relaxed_diff()
    actives = [bond.primitive for bond in diff.bonds]
    positions = p_relaxed.reshape(-1, 3)
    product = [
        float(np.linalg.norm(positions[i] - positions[j])) for i, j in (a.atoms for a in actives)
    ]
    calculator.new_part("probe")
    prober = _build(run.item, "Subspace2NProber")
    probe = prober.probe(run.objective(calculator, x0), x0, actives, product_active_values=product)
    calculator.new_part("relax")
    relax = run.minimizer(
        "GeodesicMinimizer",
        run.internals(actives=actives),
        frozen_primitive_indices=range(len(actives)),
    )
    result = relax.minimize(run.objective(calculator, x0), x0)
    run.save_xyz("relax_end.xyz", result.x)
    fields = {
        "actives": [{"atoms": b.primitive.atoms, "action": b.action} for b in diff.bonds],
        "product_active_values": product,
        "probe": {
            "converged": probe.converged,
            "stop_reason": probe.stop_reason,
            "decision": probe.decision,
            "error": probe.diagnostics.get("error"),
            "failed_task": probe.diagnostics.get("failed_task"),
            "n_grad_calls": probe.n_grad_calls,
        },
        "relax": _relax_record(result),
    }
    stop = result.diagnostics["stop_reason"]
    errored = stop in _ERRORS or probe.stop_reason in _ERRORS
    return fields, stop, probe.stop_reason, errored


def _si_h(run: Run, x: np.ndarray, silicon: int, hydrogen: int) -> dict[str, Any]:
    """Return Si-H, M-H and M-Si in Angstrom and as ratios to the bond cutoff."""
    positions = x.reshape(-1, 3)
    metals = [i for i, s in enumerate(run.symbols) if ATOMIC_NUMBERS[s] in TRANSITION_Z]
    pairs = {"si_h": (silicon, hydrogen)}
    if metals:
        pairs |= {"m_h": (metals[0], hydrogen), "m_si": (metals[0], silicon)}
    record = {}
    for name, (i, j) in pairs.items():
        distance = float(np.linalg.norm(positions[i] - positions[j]))
        cutoff = COVALENT_FACTOR * (
            COVALENT_RADII_ANG[run.symbols[i]] + COVALENT_RADII_ANG[run.symbols[j]]
        )
        record[name] = {"atoms": [i, j], "ang": distance, "ratio": distance / cutoff}
    return record


def item4(run: Run, calculator: Recorder) -> Outcome:
    """Si-H set to 1.700 A, relaxed frozen, then released."""
    silicon, hydrogen = run.meta["eta2_atoms"]
    bond = next(
        b.primitive for b in run.declared.bonds if set(b.primitive.atoms) == {silicon, hydrogen}
    )
    positions = run.r_run.reshape(-1, 3).copy()
    unit = positions[hydrogen] - positions[silicon]
    positions[hydrogen] = positions[silicon] + SI_H_TARGET_ANG * unit / np.linalg.norm(unit)
    x0 = positions.ravel()
    fields: dict[str, Any] = {
        "constructed_si_h_ang": float(np.linalg.norm(positions[hydrogen] - positions[silicon])),
        "distances": {"set": _si_h(run, x0, silicon, hydrogen)},
        "actives": [{"atoms": bond.atoms}],
    }

    calculator.new_part("frozen")
    frozen = run.minimizer(
        "frozen.GeodesicMinimizer",
        run.internals("frozen.GeodesicInternals", [bond]),
    ).minimize(run.objective(calculator, x0), x0)
    run.save_xyz("frozen.xyz", frozen.x)
    calculator.new_part("release")
    released = run.minimizer(
        "release.GeodesicMinimizer", run.internals("release.GeodesicInternals")
    ).minimize(run.objective(calculator, frozen.x), np.array(frozen.x))
    run.save_xyz("released.xyz", released.x)

    fields["frozen"] = _relax_record(frozen)
    fields["released"] = _relax_record(released)
    fields["distances"]["frozen"] = _si_h(run, np.array(frozen.x), silicon, hydrogen)
    fields["distances"]["released"] = _si_h(run, np.array(released.x), silicon, hydrogen)
    fields["released_vs_r_run"] = run.graph_changes(released.x, run.r_run)
    fields["released_vs_p_run"] = run.graph_changes(released.x, run.p_run)
    graph = covalent_graph(run.symbols, released.x)
    if tuple(sorted((silicon, hydrogen))) in graph:
        outcome = "stays"
    elif graph == covalent_graph(run.symbols, run.p_run):
        outcome = "falls_to_product"
    else:
        outcome = "other"
    stops = [r.diagnostics["stop_reason"] for r in (frozen, released)]
    return fields, stops[1], outcome, any(s in _ERRORS for s in stops)


def item5(run: Run, calculator: Recorder) -> Outcome:
    """The CI-NEB between the Phase G relaxed ends, at the higher iteration limit."""
    x_r = run.start(f"{run.band}/r_relaxed.xyz")
    x_p = run.start(f"{run.band}/p_relaxed.xyz")
    seed = idpp_seed(
        x_r,
        x_p,
        band=_build(run.item, "IDPPBandInterpolator"),
        per_image=_build(run.item, "IDPPInterpolator"),
    )
    calculator.new_part("band")
    band = _build(run.item, "ClimbingImageNEB").optimize(calculator, run.molecule(x_r), seed.path)
    # band_guess.py's rule: the climbing image, else the highest interior image.
    interior = band.energies_eh[1:-1]
    if band.climbing_index is not None:
        row = band.climbing_index
    elif np.any(np.isfinite(interior)):
        row = 1 + int(np.nanargmax(interior))
    else:
        row = 1 + (band.path.shape[0] - 2) // 2
    run.save_xyz("guess.xyz", band.path[row], f"guess image={row}")
    (run.directory / "band_final.xyz").write_text(
        "".join(_frame(run.symbols, x, f"image={i}") for i, x in enumerate(band.path)),
        encoding="utf-8",
    )
    _write_json(run.directory / "force_history.json", {"max_perp_force": band.max_perp_force})
    fields = {
        "band": {
            "converged": band.converged,
            "stop_reason": band.stop_reason,
            "n_iter": band.n_iter,
            "n_grad_calls": band.n_grad_calls,
            "climbing_index": band.climbing_index,
            "climb_started_at": band.climb_started_at,
            "image_energies_eh": band.energies_eh,
            "seed_method": seed.method,
            "guess_image": row,
            "max_perp_force_last": band.max_perp_force[-1] if band.max_perp_force else None,
        },
        "guess_vs_r_relaxed": run.graph_changes(band.path[row], x_r),
    }
    return fields, band.stop_reason, band.stop_reason, band.stop_reason in _ERRORS


def item6(run: Run, calculator: Recorder) -> Outcome:
    """Lanczos alone from the band's guess."""
    x0 = run.start(f"{run.band}/guess.xyz")
    calculator.new_part("lanczos")
    optimizer = _build(run.item, "GeodesicLanczosRFO", coords=run.internals())
    result = optimizer.optimize(run.objective(calculator, x0), x0)
    diagnostics = result.diagnostics
    run.save_xyz("lanczos_end.xyz", result.ts_molecule.coords_array())
    _write_json(
        run.directory / "curvature_history.json",
        {"lambda_min": diagnostics["lambda_min"], "lambda_2": diagnostics["lambda_2"]},
    )
    keys = (
        "stop_reason",
        "n_steps",
        "trust_radius_final",
        "lambda_min",
        "lambda_2",
        "lanczos_iterations",
        "lanczos_converged",
        "lanczos_residual",
        "n_hvp_gradient_calls",
    )
    fields = {
        "lanczos": {
            "converged": result.converged,
            "energy_ha": result.energy_ha,
            "error": diagnostics.get("error"),
            **{key: diagnostics[key] for key in keys},
        }
    }
    stop = diagnostics["stop_reason"]
    return fields, stop, stop, stop in _ERRORS


ITEMS: Final[dict[int, Callable[[Run, Recorder], Outcome]]] = {
    1: item1,
    2: item2,
    3: item3,
    4: item4,
    5: item5,
    6: item6,
}


# ---------------------------------------------------------------------------------------------
# Item 7: the Ru ligand's hydrogens and charge against the source TSs. Counts only.
# ---------------------------------------------------------------------------------------------

RU_CASES: Final = ("TS_trans", "TS_cis")
_SOURCES: Final = "tests/data/heldout/ru/SOURCES.md"


def _load_tool(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = REPO / TOOLS / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


def _formula(symbols: Sequence[str]) -> str:
    order = sorted(set(symbols), key=lambda s: (s != "C", s != "H", s))
    return "".join(f"{s}{symbols.count(s)}" for s in order)


def describe(symbols: Sequence[str], x: np.ndarray, charge: int) -> dict[str, Any]:
    """Return the counts of one Ru complex: the S ligand, the NHC, the charge and the parity."""
    graph = covalent_graph(symbols, x)
    adjacency: list[set[int]] = [set() for _ in symbols]
    for i, j in graph:
        adjacency[i].add(j)
        adjacency[j].add(i)
    ruthenium = symbols.index("Ru")

    def component(start: int) -> list[int]:
        seen, stack = {start}, [start]
        while stack:
            for j in adjacency[stack.pop()] - seen - {ruthenium}:
                seen.add(j)
                stack.append(j)
        return sorted(seen)

    def hydrogens(i: int) -> int:
        return sum(symbols[j] == "H" for j in adjacency[i])

    def count(atoms: Sequence[int], element: str) -> int:
        return sum(hydrogens(i) for i in atoms if symbols[i] == element)

    ligand = component(symbols.index("S"))
    carbene = next(
        c
        for c in sorted(adjacency[ruthenium])
        if symbols[c] == "C" and sum(symbols[j] == "N" for j in adjacency[c]) == 2
    )
    nhc = component(carbene)
    electrons = sum(ATOMIC_NUMBERS[s] for s in symbols) - charge
    return {
        "s_ligand": {
            "formula": _formula([symbols[i] for i in ligand]),
            "n_h_on_n": count(ligand, "N"),
            "n_h_on_s": count(ligand, "S"),
            "h_per_n_and_s": sorted(hydrogens(i) for i in ligand if symbols[i] in ("N", "S")),
        },
        "nhc": {"formula": _formula([symbols[i] for i in nhc]), "n_h_on_n": count(nhc, "N")},
        "system": {
            "formula": _formula(list(symbols)),
            "charge": charge,
            "electrons": electrons,
            "parity": "even" if electrons % 2 == 0 else "odd",
            "multiplicity_1_consistent": electrons % 2 == 0,
        },
        # Ids of the S ligand's N and S atoms; used only for the committed fixture.
        "_hetero": [(i, hydrogens(i)) for i in ligand if symbols[i] in ("N", "S")],
    }


def _differ(fixture: Sequence[tuple[int, int]], source: Sequence[tuple[int, int]]) -> list[int]:
    """Return the fixture ids whose H count has no match left in the source's multiset."""
    left = [h for _, h in source]
    unmatched = []
    for atom, h in fixture:
        if h in left:
            left.remove(h)
        else:
            unmatched.append(atom)
    return unmatched


def item7(run: Run, root: Path | None) -> int:
    """Compare the fixture with each source TS; write ``compare.json`` and ``run.json``."""
    helper = _load_tool("ru_heldout")
    started = time.perf_counter()
    try:
        paths = {case: helper.path(f"ru/{case}.xyz", root) for case in RU_CASES}
    except (helper.RuHeldoutAbsent, helper.RuHeldoutMismatch) as exc:
        print(scrub(f"MEASURE 7 {run.rxn} not run: {exc}"), file=sys.stderr)
        return 3
    meta = json.loads(run.text(f"{run.fixture}/fixture.json"))
    symbols, x = run.xyz(f"{run.fixture}/r_run.xyz")
    stated = re.search(r"Charge (-?\d+), multiplicity (\d+)", run.text(_SOURCES))
    if stated is None:
        raise ValueError(f"{_SOURCES}: no charge line")
    source_charge = int(stated.group(1))
    for case in RU_CASES:
        run.inputs[f"<heldout>/ru/{case}.xyz"] = helper.expected()[f"ru/{case}.xyz"]

    fixture = describe(symbols, x, meta["charge"])
    hetero = fixture.pop("_hetero")
    compare: dict[str, Any] = {
        "fixture": fixture,
        "source": {},
        "differ": {},
        "model": "N-methyl for N-aryl and H for the alkylidene substituent are modelled "
        "differences, expected",
    }
    for case in RU_CASES:
        source = describe(*read_xyz(paths[case]), source_charge)
        compare["differ"][case] = _differ(hetero, source.pop("_hetero"))
        compare["source"][case] = source
    run.directory.mkdir(parents=True, exist_ok=True)
    _write_json(run.directory / "compare.json", compare)
    record = _header(run, settings={}, version=None)
    record |= {
        "status": "finished",
        "exit": 0,
        "stop_reason": "compared",
        "outcome": "compared",
        "inputs": run.inputs,
        "counts": {"grad_calls": 0, "hess_calls": 0, "fd_gradient_runs": 0},
        # Whole seconds: item 7 writes no decimal number.
        "wall_s": int(round(time.perf_counter() - started)),
        "compare": compare,
    }
    _write_json(run.directory / "run.json", record, mode="x")
    print(_line(record), flush=True)
    return 0


# ---------------------------------------------------------------------------------------------
# The driver.
# ---------------------------------------------------------------------------------------------


def _header(run: Run, settings: dict[str, Any], version: str | None) -> dict[str, Any]:
    return {
        "item": run.item,
        "rxn": run.rxn,
        "command": [
            "python",
            f"{TOOLS}/measure.py",
            "--item",
            str(run.item),
            "--rxn",
            run.rxn,
        ],
        "settings": settings,
        "xtb_version": version,
        "eta_tsopt_version": eta_tsopt.__version__,
    }


def _line(record: dict[str, Any]) -> str:
    counts = record["counts"]
    return (
        f"MEASURE {record['item']} {record['rxn']} exit={record['exit']} "
        f"stop={record['stop_reason']} outcome={record['outcome']} grad={counts['grad_calls']} "
        f"hess={counts['hess_calls']} fd_grad={counts['fd_gradient_runs']} "
        f"wall_s={record['wall_s']}"
    )


def xtb_version_line() -> str:
    """Return the ``xtb version`` line of the binary the runs use."""
    completed = subprocess.run(
        [str(resolve_binary(None)), "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    for line in completed.stdout.splitlines():
        if "xtb version" in line:
            return line.strip(" *")
    raise ValueError("xtb --version printed no version")


def make_calculator() -> CalculatorProtocol:
    """Build the GFN2 calculator from the settings table."""
    return _build(1, "XTBCliCalculator")


def run_item(run: Run) -> int:
    """Record, run and record again one of items 1 to 6."""
    run.directory.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    run.load()
    record = _header(run, settings_record(run.item), xtb_version_line())
    record |= {"status": "started", "inputs": run.inputs}
    _write_json(run.directory / "run.json", record, mode="x")
    calculator: Recorder | None = None

    def finish(fields: dict[str, Any]) -> None:
        record.update(fields)
        record["counts"] = (
            calculator.counts()
            if calculator is not None
            else {"grad_calls": 0, "hess_calls": 0, "fd_gradient_runs": 0}
        )
        record["wall_s"] = round(time.perf_counter() - started, 3)
        history = calculator.history if calculator is not None else []
        # One evaluation per line: a band records tens of thousands.
        rows = ",\n".join(json.dumps(_jsonable(row), sort_keys=True) for row in history)
        (run.directory / "history.json").write_text(
            f'{{"evaluations": [\n{rows}\n]}}\n', encoding="utf-8"
        )
        _write_json(run.directory / "run.json", record)

    try:
        calculator = Recorder(make_calculator())
        fields, stop, outcome, errored = ITEMS[run.item](run, calculator)
    except (CalculatorError, CoordinateError) as exc:
        kind = "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"
        fields, stop, outcome, errored = {"error": str(exc)}, kind, kind, True
    except BaseException as exc:
        # Not a result: the record stays "started" and still counts as the attempt.
        finish({"exit": 1, "stop_reason": f"driver_error:{type(exc).__name__}", "error": str(exc)})
        raise
    code = int(errored)
    finish({**fields, "status": "finished", "exit": code, "stop_reason": stop, "outcome": outcome})
    print(_line(record), flush=True)
    return code


def main(argv: Sequence[str] | None = None, heldout_root: Path | None = None) -> int:
    """Run the pair of the command line."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0], allow_abbrev=False)
    parser.add_argument("--item", type=int, required=True)
    parser.add_argument("--rxn", required=True)
    args = parser.parse_args(argv)
    if (args.item, args.rxn) not in PLAN:
        print(f"MEASURE {args.item} {args.rxn} REFUSED reason=not_in_plan")
        return 2
    directory = REPO / CORES / "measure" / ITEM_DIRS[args.item] / args.rxn
    if (directory / "run.json").exists():
        print(f"MEASURE {args.item} {args.rxn} REFUSED reason=exists")
        return 2
    run = Run(args.item, args.rxn, directory)
    if args.item == 7:
        return item7(run, heldout_root)
    return run_item(run)


if __name__ == "__main__":
    sys.exit(main())
