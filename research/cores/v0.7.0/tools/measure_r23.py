"""One-attempt R23 check (release-0.7.0 slice 32): the character of the Ru CH3 product's soft mode.

Part of the frequency check TJ authorized for slice 31, not a new Ru run and not a gate attempt.
``--item me-mode`` recomputes slice 31's UMA ``uma-s-1p2p1`` (omol) finite-difference Hessian once,
on the GPU, at slice 31's committed relaxed geometry (no relax), checks that its frequencies
reproduce slice 31's within 1.0 cm-1, and judges TJ's condition on every frequency in [-50, 0): its
Cartesian displacement must overlap the Ru6-H3 and Ru6-C0 stretches below 0.30. ``--report`` writes
``MEASURE_R23.md``. Slice 31's tools (``measure_r22`` and through it ``measure_r21``,
``measure_r14``, ``measure`` and ``measure_report``) are loaded unchanged by file path.

Exit 0: the run finished and was recorded, whatever it found. Exit 1: it stopped on a calculator
or coordinate error (recorded). Exit 2: refused, or a bad argument. Exit 4: the input check failed;
nothing is written.
"""

import importlib.metadata
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any, Final

import numpy as np

from eta_tsopt.calculators.uma_runtime import UMARuntimeCalculator
from eta_tsopt.errors import CalculatorError, CoordinateError
from eta_tsopt.library import covalent_graph
from eta_tsopt.opt.irc import CM1_PER_SQRT_EH_ANG2_AMU, rigid_mode_basis

TOOLS_DIR: Final = Path(__file__).resolve().parent


def _load(name: str) -> ModuleType:
    """Load a tool by file path, writing no bytecode."""
    path = TOOLS_DIR / f"{name}.py"
    module = ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


# Loading measure_r22 loads measure_r21, measure_r14 (which registers "rc"), measure and the report.
measure_r22: Final = _load("measure_r22")
measure_r21: Final = measure_r22.measure_r21
measure_r14: Final = measure_r22.measure_r14
measure: Final = measure_r22.measure
measure_report: Final = measure_r22.measure_report

ITEM: Final = "me-mode"
RXN: Final = measure_r22.RXN
R22: Final = measure_r22.RUN_DIR
OUT: Final = "research/cores/v0.7.0/measure-r23"
RUN_DIR: Final = f"{OUT}/ru-ch3-mode"
GEOMETRY: Final = f"{R22}/p_uma_relaxed.xyz"
REFERENCE: Final = f"{R22}/run.json"
SHA256: Final = {
    GEOMETRY: "e27d9898b402c67400b7651dd08a02b7baf6285a57deb0113bc85454f1560b6e",
    REFERENCE: "6ce8cecdfbbc3527daf00aeeab982fbfd74e91bfab2bb20bcaea5cef0de1e979",
    measure_r22.P_RUN: measure_r22.SHA256[measure_r22.P_RUN],
    measure_r22.FIXTURE: measure_r22.SHA256[measure_r22.FIXTURE],
}
BEGIN: Final = "<!-- BEGIN GENERATED: measure-r23 -->"
END: Final = "<!-- END GENERATED: measure-r23 -->"
TITLE: Final = (
    "# R23 check: the character of the Ru CH3 product's soft mode at UMA (not a gate attempt)"
)
N_MODES: Final = 141
STOP: Final = "completed"

# The fixed rule (item 4) and the reproduction tolerance (item 3).
PROJECTION: Final = "cartesian"
THRESHOLD: Final = 0.30
CONTACTS: Final = ((6, 3), (6, 0))
INFO_CONTACTS: Final = ((0, 3), (6, 1), (0, 7))
REPRODUCE_TOL_CM1: Final = 1.0
TOP_ATOMS: Final = 5
NAMES: Final = {0: "C0", 1: "C1", 3: "H3", 6: "Ru6", 7: "C7"}
CONDITION: Final = (
    "TJ, 'A: fail below -50 (Rec)' (relay row qitem-20261211003100-dad9c49d): each frequency in "
    "[-50, 0) is shown to be a rotor or ligand twist, not motion along Ru6...H3 / Ru6...C0; a soft "
    "mode along the agostic contact fails the check"
)
WHY_PROJECTION: Final = (
    "the question is whether the mode changes the Ru6-H3 or Ru6-C0 distance; d.s*sqrt(2) is that "
    "distance's rate of change per unit Cartesian displacement; mass weighting is reported, not "
    "judged"
)
WHY_THRESHOLD: Final = (
    "along the agostic contact means overlap >= 0.30 with Ru6-H3 or Ru6-C0 (H3 carrying at least "
    "18 % of the mode's squared amplitude along Ru6->H3); a random direction in 147 is about 0.08"
)
WHY_CONTACTS: Final = "TJ's condition: motion along Ru6...H3 / Ru6...C0 fails the check"
WHY_INFO: Final = "C0-H3, Ru6-C1 and C0-C7: for information, not judged"
WHY_TOL: Final = (
    "same geometry, code, checkpoint, device and FD step: equal up to GPU arithmetic order; far "
    "below the 32 cm-1 to the cutoff and the 33 cm-1 gap to the next mode"
)
WHY_TOP: Final = "the mode's five largest-moving atoms, by squared Cartesian amplitude"
WHY_ME_MODE: Final = (
    "TJ, 'A: fail below -50 (Rec)' (relay row qitem-20261211003100-dad9c49d): slice 31's UMA "
    "finite-difference Hessian recomputed once at its relaxed geometry, no relax, to read the soft "
    "mode's vector (part of the frequency check TJ authorized)"
)

# The check runs at slice 24 item 2's settings, as slice 31's: the same dict object as "rc".
measure.SETTINGS[ITEM] = measure.SETTINGS["rc"]


class InputError(ValueError):
    """The inputs are not what the item names."""


# ---------------------------------------------------------------------------------------------
# The modes, the overlaps and the rule.
# ---------------------------------------------------------------------------------------------


def modes(
    x: np.ndarray, hessian: np.ndarray, masses: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the frequencies (cm-1, ascending), the mass-weighted modes and the displacements.

    ``measure_r22.frequencies``' algebra with ``eigh`` in place of ``eigvalsh``. Column ``k`` of
    the second array is ``q_k = Q v_k`` (unit); of the third, ``d_k = M^-1/2 q_k`` scaled to unit
    norm, its largest-magnitude component positive.
    """
    inverse_root = np.repeat(1.0 / np.sqrt(masses), 3)
    weighted = np.asarray(hessian) * np.outer(inverse_root, inverse_root)
    rigid = rigid_mode_basis(x, masses, measure_r22.RIGID_MODES)
    complement = np.linalg.qr(rigid, mode="complete")[0][:, rigid.shape[1] :]
    values, vectors = np.linalg.eigh(complement.T @ weighted @ complement)
    nu = np.sign(values) * np.sqrt(np.abs(values)) * CM1_PER_SQRT_EH_ANG2_AMU
    q = complement @ vectors
    d = inverse_root[:, None] * q
    d = d / np.linalg.norm(d, axis=0)
    largest = d[np.argmax(np.abs(d), axis=0), np.arange(d.shape[1])]
    d = d * np.where(largest < 0.0, -1.0, 1.0)
    return np.asarray(nu), q, d


def stretch(x: np.ndarray, a: int, b: int) -> np.ndarray:
    """Return the unit 3N stretch of (a, b): ``-u`` on a, ``+u`` on b, over sqrt(2)."""
    xyz = np.reshape(x, (-1, 3))
    u = (xyz[b] - xyz[a]) / np.linalg.norm(xyz[b] - xyz[a])
    s = np.zeros_like(xyz)
    s[a], s[b] = -u, u
    return np.asarray(s.ravel() / np.sqrt(2.0))


def overlap(x: np.ndarray, d: np.ndarray, a: int, b: int) -> float:
    """Return ``|d . s_ab|``: the cosine of the displacement ``d`` with the (a, b) stretch."""
    return float(abs(np.dot(d, stretch(x, a, b))))


def overlap_mass_weighted(
    x: np.ndarray, q: np.ndarray, masses: np.ndarray, a: int, b: int
) -> float:
    """Return ``|q . g|``, ``g = M^-1/2 s_ab`` normalised (for information, not judged)."""
    g = np.repeat(1.0 / np.sqrt(masses), 3) * stretch(x, a, b)
    return float(abs(np.dot(q, g / np.linalg.norm(g))))


def shares(d: np.ndarray) -> np.ndarray:
    """Return each atom's share ``|d_a|^2`` of a unit displacement (they sum to 1)."""
    return np.asarray(np.sum(np.reshape(d, (-1, 3)) ** 2, axis=1))


def top_atoms(symbols: Sequence[str], d: np.ndarray, n: int = TOP_ATOMS) -> list[list[Any]]:
    """Return the ``n`` atoms of largest share, each ``[index, element, share]``, descending."""
    share = shares(d)
    order = sorted(range(len(share)), key=lambda i: (-share[i], i))[:n]
    return [[i, symbols[i], float(share[i])] for i in order]


def _pair(a: int, b: int) -> str:
    return f"{NAMES.get(a, a)}-{NAMES.get(b, b)}"


def character(
    symbols: Sequence[str],
    x: np.ndarray,
    masses: np.ndarray,
    nu: float,
    q: np.ndarray,
    d: np.ndarray,
    judged: bool,
) -> dict[str, Any]:
    """Return item 4's record of one soft mode."""
    judged_overlaps = {_pair(a, b): overlap(x, d, a, b) for a, b in CONTACTS}
    share = shares(d)
    return {
        "freq_cm1": float(nu),
        "overlap": judged_overlaps,
        "overlap_info": {_pair(a, b): overlap(x, d, a, b) for a, b in INFO_CONTACTS},
        "overlap_mass_weighted": {
            _pair(a, b): overlap_mass_weighted(x, q, masses, a, b) for a, b in CONTACTS
        },
        "top_atoms": top_atoms(symbols, d),
        "share_ru6_c0_h3": float(share[6] + share[0] + share[3]),
        "along_contact": any(v >= THRESHOLD for v in judged_overlaps.values()),
        "judged": bool(judged),
    }


def reproduction(freq: dict[str, Any], reference: dict[str, Any]) -> dict[str, Any]:
    """Return item 3's comparison of the recomputed ``freq`` with slice 31's."""
    ours, theirs = freq["frequencies_cm1"], reference["frequencies_cm1"]
    same_length = len(ours) == len(theirs)
    deviation = max(abs(a - b) for a, b in zip(ours, theirs, strict=True)) if same_length else None
    soft, soft_ref = freq["soft_negative_cm1"], reference["soft_negative_cm1"]
    soft_dev = abs(soft[0] - soft_ref[0]) if soft and soft_ref else None
    record = {
        "max_abs_dev_cm1": deviation,
        "soft_dev_cm1": soft_dev,
        "n_modes": [freq["n_modes"], reference["n_modes"]],
        "n_imaginary": [freq["n_imaginary"], reference["n_imaginary"]],
        "n_soft": [len(soft), len(soft_ref)],
        "tolerance_cm1": REPRODUCE_TOL_CM1,
    }
    record["reproduced"] = bool(
        all(a == b for a, b in (record["n_modes"], record["n_imaginary"], record["n_soft"]))
        and deviation is not None
        and deviation <= REPRODUCE_TOL_CM1
    )
    return record


def verdict_mode(
    hessian_method: str | None, reproduced: bool, characters: Sequence[dict[str, Any]]
) -> tuple[dict[str, bool], str]:
    """Return the checks and the verdict: PASS iff FD, reproduced and no mode along the contact."""
    checks = {
        "finite_difference": hessian_method == "finite_difference",
        "reproduced": bool(reproduced),
        "not_along_contact": not any(c["along_contact"] for c in characters),
    }
    names = (
        ("hessian_method", "finite_difference"),
        ("not_reproduced", "reproduced"),
        ("along_contact", "not_along_contact"),
    )
    failing = [name for name, key in names if not checks[key]]
    return checks, "PASS" if not failing else "FAIL:" + "+".join(failing)


# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------


def _measured(value: Any, why: str) -> dict[str, Any]:
    return {"value": value, "source": "measurement", "why": why}


def settings_r23() -> dict[str, Any]:
    """Return slice 31's calculator, molecule, objective and ``freq`` entries, plus ``mode``."""
    uma = measure_r22.settings_uma()
    record = {name: uma[name] for name in ("UMARuntimeCalculator", "Molecule", "Objective")}
    record["freq"] = uma["freq"]
    record["mode"] = {
        "projection": _measured(PROJECTION, WHY_PROJECTION),
        "threshold": _measured(THRESHOLD, WHY_THRESHOLD),
        "contacts": _measured([list(c) for c in CONTACTS], WHY_CONTACTS),
        "info_contacts": _measured([list(c) for c in INFO_CONTACTS], WHY_INFO),
        "reproduce_tol_cm1": _measured(REPRODUCE_TOL_CM1, WHY_TOL),
        "top_atoms": _measured(TOP_ATOMS, WHY_TOP),
    }
    record[ITEM] = {"calculator": _measured("UMARuntimeCalculator", WHY_ME_MODE)}
    return record


# ---------------------------------------------------------------------------------------------
# The input check.
# ---------------------------------------------------------------------------------------------


def read_inputs(run: Any) -> tuple[np.ndarray, dict[str, Any]]:
    """Check the geometry, the reference, ``p_run`` and ``fixture.json``; return x and the ref."""
    try:
        symbols, x = run.xyz(GEOMETRY)
        run.symbols = symbols
        reference = json.loads(run.text(REFERENCE))
        _, p_run = run.xyz(measure_r22.P_RUN)
        run.text(measure_r22.FIXTURE)
    except (OSError, ValueError, KeyError) as exc:
        raise InputError(str(exc)) from exc
    for rel, digest in SHA256.items():
        if run.inputs[rel] != digest:
            raise InputError(f"sha256:{rel}")
    if len(symbols) != measure_r22.N_ATOMS:
        raise InputError(f"atoms {len(symbols)}")
    for atom, element in measure_r22.ELEMENTS.items():
        if symbols[atom] != element:
            raise InputError(f"atom {atom}")
    if covalent_graph(symbols, x) != measure_r22.expected_graph(symbols, p_run):
        raise InputError("graph")
    freq = reference.get("freq") or {}
    if (
        reference.get("status") != "finished"
        or reference.get("verdict") != "PASS"
        or freq.get("n_modes") != N_MODES
        or freq.get("hessian_method") != "finite_difference"
    ):
        raise InputError("reference")
    for package, want in (
        ("fairchem-core", measure_r22.FAIRCHEM_VERSION),
        ("torch", measure_r22.TORCH_VERSION),
    ):
        try:
            version = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            version = ""
        ok = version == want if package == "fairchem-core" else version.startswith(want)
        if not ok:
            raise InputError(f"version:{package}")
    return x, reference


def check_install(reference: dict[str, Any]) -> str:
    """Return the tree sha256; ``InputError`` if stale or not slice 31's TS code."""
    try:
        tree_sha256 = str(measure_r22.install_check())
    except measure_r22.InputError as exc:
        raise InputError(str(exc)) from exc
    if tree_sha256 != reference.get("eta_tsopt_tree_sha256"):
        raise InputError("tree_changed")
    return tree_sha256


def build_calculator(reference: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Build slice 31's calculator; ``InputError`` if it fails or its record differs."""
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
    if described != reference.get("calculator"):
        raise InputError("calculator_differs")
    return calculator, described


# ---------------------------------------------------------------------------------------------
# The check.
# ---------------------------------------------------------------------------------------------


def measure_mode(
    run: Any, calculator: Any, x: np.ndarray, reference: dict[str, Any]
) -> tuple[dict[str, Any], str, str, bool]:
    """Take one Hessian at ``x`` (no relax), reproduce slice 31's spectrum, judge each soft mode."""
    symbols = run.symbols
    calculator.new_part("freq")
    objective = run.objective(calculator, x)
    fields: dict[str, Any] = {}
    try:
        value = objective.at(x, hessian=True)
    except (CalculatorError, CoordinateError) as exc:
        kind = "calculator_error" if isinstance(exc, CalculatorError) else "coordinate_error"
        fields["error"] = str(exc)
        return fields, kind, kind, True
    method = objective.last_hessian_method
    masses = measure_r22.masses_of(symbols)
    nu, q, d = modes(x, value.hessian_eh_per_ang2, masses)
    fields["freq"] = measure_r22.freq_record(nu, method, True)
    fields["gradient"] = {
        "gradient_max_eh_per_ang": float(np.abs(value.gradient_eh_per_ang).max()),
        "reference_relax_gradient_max": reference["relax"]["gradient_max"],
    }
    fields["reproduction"] = reproduction(fields["freq"], reference["freq"])
    judged = fields["reproduction"]["reproduced"]
    cutoff = measure_r22.IMAG_CUTOFF_CM1
    fields["character"] = [
        character(symbols, x, masses, nu[k], q[:, k], d[:, k], judged)
        for k in range(len(nu))
        if cutoff <= nu[k] < 0.0
    ]
    checks, verdict = verdict_mode(method, judged, fields["character"])
    fields["checks"], fields["verdict"] = checks, verdict
    return fields, STOP, verdict, False


def run_me_mode() -> int:
    """Refuse an existing run, check the inputs, record, recompute once, record again."""
    directory = measure.REPO / RUN_DIR
    if (directory / "run.json").exists():
        print(f"MEASURE {ITEM} {RXN} REFUSED reason=exists")
        return 2
    started = time.perf_counter()
    run = measure.Run(ITEM, RXN, directory)
    try:
        x, reference = read_inputs(run)
        tree_sha256 = check_install(reference)
        calculator, described = build_calculator(reference)
    except InputError as exc:
        print(measure.scrub(f"MEASURE {ITEM} {RXN} INPUT reason={exc}"))
        return 4
    run.meta = {"charge": measure_r21.CHARGE, "multiplicity": measure_r21.MULTIPLICITY}
    record = measure._header(run, settings_r23(), None) | {
        "item": ITEM,
        "command": ["python", f"{measure.TOOLS}/measure_r23.py", "--item", ITEM],
        "status": "started",
        "inputs": run.inputs,
        "electronic_state": reference["electronic_state"],
        "calculator": described,
        "eta_tsopt_tree_sha256": tree_sha256,
        "reference": {
            "run": REFERENCE,
            "sha256": run.inputs[REFERENCE],
            "verdict": "PASS",
        },
        "condition": CONDITION,
    }
    return int(
        measure_r14._run(
            run,
            record,
            started,
            lambda: calculator,
            lambda recorder: measure_mode(run, recorder, x, reference),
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
        raise ValueError("MEASURE_R23.md has no generated block")
    return head + block + tail


def report() -> int:
    """Write ``MEASURE_R23.md``; print the block; exit 0 iff the run is finished."""
    block, done = generate(measure.REPO)
    path = measure.REPO / OUT / "MEASURE_R23.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else f"{TITLE}\n\n{BEGIN}\n{END}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(text, block), encoding="utf-8")
    print(block)
    return 0 if done else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check, or write the report."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ["--item", ITEM]:
        return run_me_mode()
    if arguments == ["--report"]:
        return report()
    print("usage: measure_r23.py --item me-mode | --report", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
