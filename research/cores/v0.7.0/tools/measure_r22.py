"""One-attempt R22 check (release-0.7.0 slice 31); not a gate attempt.

``--item me-uma`` relaxes slice 30's GFN2 CH3 insertion product once at UMA ``uma-s-1p2p1``
(omol) on the GPU, at charge 1 and multiplicity 1, then takes one finite-difference Hessian at the
relaxed geometry and its frequencies as ``IRCVerifier._frequencies`` computes them, and judges
``verdict_uma``: a converged relax, no frequency below -50 cm-1, and the relaxed graph exactly the
declared beta-agostic product E. ``--report`` writes ``MEASURE_R22.md``. Slice 24's calculator
record and run wrapper (``measure_r14``) and slice 30's contacts (``measure_r21``) are loaded
unchanged by file path.

Exit 0: the run finished and was recorded, whatever it found. Exit 1: it stopped on a calculator
or coordinate error (recorded). Exit 2: refused, or a bad argument. Exit 4: the input check failed;
nothing is written.
"""

import hashlib
import importlib.metadata
import inspect
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np
from rdkit import Chem

import eta_tsopt
from eta_tsopt.calculators import uma_runtime
from eta_tsopt.calculators.uma_runtime import UMARuntimeCalculator
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import covalent_graph
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, IRCVerifier, rigid_mode_basis

TOOLS_DIR: Final = Path(__file__).resolve().parent


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS_DIR / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


# Loading measure_r21 loads measure_r14 (which registers measure.SETTINGS["rc"]) and measure.
measure_r21: Final = _load("measure_r21")
measure_r14: Final = measure_r21.measure_r14
measure: Final = measure_r14.measure
measure_report: Final = measure_r14.measure_report

ITEM: Final = "me-uma"
RXN: Final = "ru_ins_ch3"
R21: Final = "research/cores/v0.7.0/measure-r21/ru-ch3"
OUT: Final = "research/cores/v0.7.0/measure-r22"
RUN_DIR: Final = f"{OUT}/ru-ch3-uma"
START: Final = f"{R21}/relax/p_relaxed.xyz"
P_RUN: Final = f"{R21}/fixture/p_run.xyz"
FIXTURE: Final = f"{R21}/fixture/fixture.json"
GFN2_RUN: Final = f"{R21}/relax/run.json"
SHA256: Final = {
    START: "fc0c0a75e06beb3d37b1d428671990fb3982aff8517dfa78689adca6ecc04766",
    P_RUN: "3d4aa267c9fe9c23f6db5036f839ec16fc64ad75131a021d55008cc80971db22",
    FIXTURE: "80674d11653d8d954fde02b898d0b0b8da7d7b77635182c18ea0b2381ccdd9f6",
}
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r22 -->"
END: Final = "<!-- END GENERATED: measure-r22 -->"
TITLE: Final = (
    "# R22 check: Ru CH3 insertion product at UMA, relax and frequencies (not a gate attempt)"
)
N_ATOMS: Final = 49
ELEMENTS: Final = {0: "C", 1: "C", 7: "C", 6: "Ru", 29: "N", 3: "H", 8: "H", 40: "H", 48: "H"}
HN: Final = 48
ADDED: Final = ((0, 6), (3, 6))
FAIRCHEM_VERSION: Final = "2.26.0"
TORCH_VERSION: Final = "2.13.0"
IMAG_CUTOFF_CM1: Final = -50.0
RIGID_MODES: Final = "auto"
MASSES_SOURCE: Final = "rdkit-most-common-isotope"
N_LOWEST: Final = 7
RULING: Final = (
    "TJ, 'I agree with your recommendation of E + UMA' (advisor relay row "
    "qitem-20261210225339-d693f363): the CH3 gate item's expected product is the beta-agostic "
    "Ru(II) alkyl, Ru6-H3 and Ru6-C0 both declared; a ruling after slice 30's FAIL:diff, not a pass"
)
WHY_ME_UMA: Final = (
    "TJ, 'I agree with your recommendation of E + UMA' (advisor relay row "
    "qitem-20261210225339-d693f363): the CH3 product relaxed at UMA uma-s-1p2p1 (omol), then a "
    "frequency check"
)
WHY_FD_STEP: Final = "the frequency check's finite-difference Hessian"

# The check runs at slice 24 item 2's settings: the same dict object as "rc".
measure.SETTINGS[ITEM] = measure.SETTINGS["rc"]


class InputError(ValueError):
    """The inputs are not what the item names."""


# ---------------------------------------------------------------------------------------------
# The expected product, the frequencies and the rule.
# ---------------------------------------------------------------------------------------------


def expected_graph(symbols: Sequence[str], x_p_run: np.ndarray) -> frozenset[tuple[int, int]]:
    """Return E: ``p_run``'s covalent graph plus Ru6-C0 and Ru6-H3 (the beta-agostic pair)."""
    base = covalent_graph(symbols, x_p_run)
    assert not set(ADDED) & base, "an added edge is already in p_run's graph"
    return frozenset(base | set(ADDED))


def graph_vs(symbols: Sequence[str], x: np.ndarray, graph: frozenset[Any]) -> dict[str, Any]:
    """Return the edges ``x``'s graph gains and loses against ``graph``, as sorted pairs."""
    here = covalent_graph(symbols, x)
    return {
        "gained": [list(e) for e in sorted(here - graph)],
        "lost": [list(e) for e in sorted(graph - here)],
    }


def masses_of(symbols: Sequence[str]) -> np.ndarray:
    """Return RDKit's most common isotope mass of each element (``IRCVerifier``'s default)."""
    table = Chem.GetPeriodicTable()
    return np.array([table.GetMostCommonIsotopeMass(s) for s in symbols], dtype=np.float64)


def frequencies(x: np.ndarray, hessian: np.ndarray, masses: np.ndarray) -> np.ndarray:
    """Return the frequencies in cm-1, ascending, as ``IRCVerifier._frequencies`` computes them.

    The mass-weighted Hessian is projected off ``rigid_mode_basis(x, masses, "auto")``; each
    eigenvalue gives ``sign(l) * sqrt(|l|) * CM1_PER_SQRT_EH_ANG2_AMU``.
    """
    inverse_root = np.repeat(1.0 / np.sqrt(masses), 3)
    weighted = np.asarray(hessian) * np.outer(inverse_root, inverse_root)
    rigid = rigid_mode_basis(x, masses, RIGID_MODES)
    complement = np.linalg.qr(rigid, mode="complete")[0][:, rigid.shape[1] :]
    values = np.linalg.eigvalsh(complement.T @ weighted @ complement)
    return np.asarray(np.sign(values) * np.sqrt(np.abs(values)) * CM1_PER_SQRT_EH_ANG2_AMU)


def freq_record(
    nu: np.ndarray, hessian_method: str | None, at_stationary_point: bool
) -> dict[str, Any]:
    """Return the recorded ``freq`` block for the frequencies ``nu``."""
    values = [float(v) for v in nu]
    return {
        "n_modes": len(values),
        "frequencies_cm1": values,
        "lowest_cm1": values[:N_LOWEST],
        "n_imaginary": sum(v < IMAG_CUTOFF_CM1 for v in values),
        "soft_negative_cm1": [v for v in values if IMAG_CUTOFF_CM1 <= v < 0.0],
        "hessian_method": hessian_method,
        "at_stationary_point": bool(at_stationary_point),
        "masses_source": MASSES_SOURCE,
    }


def verdict_uma(
    converged: bool, n_imaginary: int, graph_check: dict[str, Any]
) -> tuple[dict[str, bool], str]:
    """Return the checks and the verdict: PASS iff converged, no imaginary mode and graph E."""
    graph_ok = not graph_check["gained"] and not graph_check["lost"]
    checks = {
        "converged": bool(converged),
        "no_imaginary": n_imaginary == 0,
        "graph_expected": graph_ok,
    }
    names = (
        ("not_converged", "converged"),
        ("imaginary", "no_imaginary"),
        ("graph", "graph_expected"),
    )
    failing = [name for name, key in names if not checks[key]]
    return checks, "PASS" if not failing else "FAIL:" + "+".join(failing)


# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------


def settings_uma() -> dict[str, Any]:
    """Return ``rc``'s settings with the calculator entry replaced, plus ``freq`` and ``me-uma``."""
    parameters = inspect.signature(uma_runtime.UMARuntimeCalculator).parameters
    chosen = {
        "model_name": (measure_r14.UMA_MODEL, None),
        "task_name": (measure_r14.UMA_TASK, None),
        "device": (measure_r14.UMA_DEVICE, measure_r14.WHY_DEVICE),
        "checkpoint": (None, "fairchem's Hugging Face cache, read with local_files_only=True"),
    }
    rows: dict[str, Any] = {}
    for key, (value, why) in chosen.items():
        source = "default" if value == parameters[key].default else "measurement"
        rows[key] = {"value": value, "source": source, "why": why}
    rows["_INFERENCE_SETTINGS"] = {
        "value": uma_runtime._INFERENCE_SETTINGS,
        "source": "default",
        "why": "module constant",
    }
    rows["_FD_STEP_BOHR"] = {
        "value": uma_runtime._FD_STEP_BOHR,
        "source": "default",
        "why": WHY_FD_STEP,
    }
    record = {
        ("UMARuntimeCalculator" if name == "XTBCliCalculator" else name): (
            rows if name == "XTBCliCalculator" else entry
        )
        for name, entry in measure.settings_record("rc").items()
    }
    irc = inspect.signature(IRCVerifier).parameters
    assert irc["imag_cutoff_cm1"].default == IMAG_CUTOFF_CM1
    assert irc["rigid_modes"].default == RIGID_MODES
    assert irc["masses"].default is None  # None: RDKit's most common isotope
    record["freq"] = {
        "hessians": {"value": 1, "source": "measurement", "why": "one Hessian at the relaxed end"},
        "imag_cutoff_cm1": {"value": IMAG_CUTOFF_CM1, "source": "default", "why": "IRCVerifier's"},
        "rigid_modes": {"value": RIGID_MODES, "source": "default", "why": "IRCVerifier's"},
        "masses": {"value": MASSES_SOURCE, "source": "default", "why": "IRCVerifier's"},
    }
    record[ITEM] = {
        "calculator": {"value": "UMARuntimeCalculator", "source": "measurement", "why": WHY_ME_UMA}
    }
    return record


# ---------------------------------------------------------------------------------------------
# The input check.
# ---------------------------------------------------------------------------------------------


def package_dir() -> Path:
    """Return the directory of the imported ``eta_tsopt`` package."""
    return Path(eta_tsopt.__file__).resolve().parent


def _tree(root: Path) -> list[str]:
    lines = []
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{path.relative_to(root).as_posix()} {digest}\n")
    return sorted(lines)


def install_check() -> str:
    """Return the sha256 of the installed package's tree; ``InputError`` if it differs from src."""
    installed = _tree(package_dir())
    if installed != _tree(measure.REPO / "src" / "eta_tsopt"):
        raise InputError("stale_install")
    return hashlib.sha256("".join(installed).encode("utf-8")).hexdigest()


def read_inputs(run: Any) -> tuple[np.ndarray, dict[str, Any], frozenset[Any]]:
    """Check the start, ``p_run`` and ``fixture.json``; return the start, fixture and E."""
    try:
        fixture_text = run.text(FIXTURE)
        symbols, x0 = run.xyz(START)
        run.symbols = symbols
        _, p_run = run.xyz(P_RUN)
        fixture = json.loads(fixture_text)
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    for rel, digest in SHA256.items():
        if run.inputs[rel] != digest:
            raise InputError(f"sha256:{rel}")
    if len(symbols) != N_ATOMS:
        raise InputError(f"atoms {len(symbols)}")
    for atom, element in ELEMENTS.items():
        if symbols[atom] != element:
            raise InputError(f"atom {atom}")
    if fixture.get("charge") != measure_r21.CHARGE:
        raise InputError("charge")
    if fixture.get("multiplicity") != measure_r21.MULTIPLICITY:
        raise InputError("multiplicity")
    graph = expected_graph(symbols, p_run)
    if covalent_graph(symbols, x0) != graph:
        raise InputError("start_graph")
    for package, want in (("fairchem-core", FAIRCHEM_VERSION), ("torch", TORCH_VERSION)):
        try:
            version = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            version = ""
        ok = version == want if package == "fairchem-core" else version.startswith(want)
        if not ok:
            raise InputError(f"version:{package}")
    return x0, fixture, graph


# ---------------------------------------------------------------------------------------------
# The check.
# ---------------------------------------------------------------------------------------------


def measure_uma(
    run: Any, calculator: Any, x0: np.ndarray, graph: frozenset[Any]
) -> tuple[dict[str, Any], str, str, bool]:
    """Relax the start once, take one Hessian at the end, and judge ``verdict_uma``."""
    symbols = run.symbols
    calculator.new_part("relax_p")
    result = run.minimizer("GeodesicMinimizer", run.internals()).minimize(
        run.objective(calculator, x0), x0
    )
    x = np.array(result.x, dtype=np.float64)
    run.save_xyz("p_uma_relaxed.xyz", x, "p_uma_relaxed")
    relax = {
        **measure._relax_record(result),
        "start": measure_r14._geometry(symbols, x0),
        "relaxed": measure_r14._geometry(symbols, x),
        "contacts": {
            "start": measure_r21.contacts_at(symbols, x0, HN),
            "relaxed": measure_r21.contacts_at(symbols, x, HN),
        },
        "graph_vs_expected": graph_vs(symbols, x, graph),
    }
    stop = relax["stop_reason"]
    fields: dict[str, Any] = {"relax": relax}
    if stop in measure._ERRORS:
        return fields, stop, stop, True
    calculator.new_part("freq")
    objective = run.objective(calculator, x)
    try:
        hessian = objective.at(x, hessian=True).hessian_eh_per_ang2
    except (CalculatorError, CoordinateError) as exc:
        kind = "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"
        fields["error"] = str(exc)
        return fields, stop, kind, True
    nu = frequencies(x, hessian, masses_of(symbols))
    fields["freq"] = freq_record(nu, objective.last_hessian_method, relax["converged"])
    checks, verdict = verdict_uma(
        relax["converged"], fields["freq"]["n_imaginary"], relax["graph_vs_expected"]
    )
    fields["checks"], fields["verdict"] = checks, verdict
    return fields, stop, verdict, False


def gfn2_reference(repo: Path) -> dict[str, Any]:
    """Return slice 30's GFN2 relaxed distances and contacts of the product, for comparison."""
    record = json.loads((repo / GFN2_RUN).read_text(encoding="utf-8"))
    return {
        "source": GFN2_RUN,
        "relaxed": record["relax"]["p"]["relaxed"],
        "contacts": record["contacts"]["p"]["relaxed"],
    }


def run_me_uma() -> int:
    """Refuse an existing run, check the inputs, record, run the check once, record again."""
    directory = measure.REPO / RUN_DIR
    if (directory / "run.json").exists():
        print(f"MEASURE {ITEM} {RXN} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(ITEM, RXN, directory)
    try:
        x0, fixture, graph = read_inputs(run)
        tree_sha256 = install_check()
        try:
            calculator = UMARuntimeCalculator(
                model_name=measure_r14.UMA_MODEL,
                task_name=measure_r14.UMA_TASK,
                device=measure_r14.UMA_DEVICE,
                checkpoint=None,
            )
            described = measure_r14.calculator_record(calculator)
        except Exception as exc:  # an environment failure, not an attempt
            raise InputError(f"calculator_unavailable:{exc}") from exc
    except InputError as exc:
        print(measure.scrub(f"MEASURE {ITEM} {RXN} INPUT reason={exc}"))
        return 4
    run.meta = {"charge": measure_r21.CHARGE, "multiplicity": measure_r21.MULTIPLICITY}
    record = measure._header(run, settings_uma(), None) | {
        "item": ITEM,
        "command": ["python", f"{measure.TOOLS}/measure_r22.py", "--item", ITEM],
        "status": "started",
        "inputs": run.inputs,
        "electronic_state": {
            "charge": measure_r21.CHARGE,
            "multiplicity": measure_r21.MULTIPLICITY,
            "reason": fixture["charge_reason"],
        },
        "calculator": described,
        "eta_tsopt_tree_sha256": tree_sha256,
        "expected_product": {
            "base": "covalent_graph(p_run)",
            "added": [list(e) for e in ADDED],
            "ruling": RULING,
        },
        "gfn2_reference": gfn2_reference(measure.REPO),
    }
    return int(
        measure_r14._run(
            run,
            record,
            started,
            lambda: calculator,
            lambda recorder: measure_uma(run, recorder, x0, graph),
            False,
        )
    )


# ---------------------------------------------------------------------------------------------
# The report.
# ---------------------------------------------------------------------------------------------


def generate(repo: Path) -> tuple[str, bool]:
    """Return the generated block, markers included, and whether the run is finished."""
    lines = [BEGIN, "```text"]
    path = repo / RUN_DIR / "run.json"
    record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    done = record.get("status") == "finished"
    if done:
        lines.append(measure._line(record))
        for key in sorted(set(record) - measure_report._COMMON):
            value = record[key]
            if key == "freq" and isinstance(value, dict) and "frequencies_cm1" in value:
                value = {**value, "frequencies_cm1": len(value["frequencies_cm1"])}
            lines.extend(f"  {row}" for row in measure_report._fields(key, value))
    else:
        lines.append(f"MEASURE {ITEM} missing")
    lines.extend(["```", END])
    return "\n".join(lines), done


def render(text: str, block: str) -> str:
    """Return ``text`` with its generated block replaced by ``block``."""
    head, begin, rest = text.partition(BEGIN)
    _, end, tail = rest.partition(END)
    if not begin or not end:
        raise ValueError("MEASURE_R22.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R22.md``; print the block; exit 0 iff the run is finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_R22.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ["--item", ITEM]:
        return run_me_uma()
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r22.py --item me-uma | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
