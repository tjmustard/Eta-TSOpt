"""GFN2-xTB single points with gradients and Hessians, run in an isolated subprocess.

from Eta-RxnCat src/eta_rxncat/engines/xtb_subprocess.py @ 3b6d17b86c6bd28e4f8a0b86473d3cd801368cc6 (MIT), ported: Engine/StageConfig removed; TS calculator protocol; ETA_TSOPT_XTB first; --hess path dropped

The xtb binary (LGPL-3.0 with statically bundled Intel MKL / ifx runtime) is provided by the
user, never vendored, and only ever run as a separate process with file I/O in a fresh temporary
directory. No shell is used.

Every evaluation runs ``--grad``: that mode writes the ``energy`` and ``gradient`` files. The
Hessian is central differences of xtb's analytic gradients (6N more ``--grad`` runs). xtb's own
Hessian mode is never used: its file is a projected Hessian (translations and rotations
removed), not a Cartesian one.
"""  # noqa: E501

import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Final

from eta_tsopt.calculators._fd import fd_hessian
from eta_tsopt.errors import CalculatorRunError, CalculatorUnavailableError
from eta_tsopt.types import EvalResult, Molecule
from eta_tsopt.units import angstrom_to_bohr, bohr_to_angstrom

XTB_ENVS: Final = ("ETA_TSOPT_XTB", "ETA_RXNCAT_XTB")
"""Environment variables naming the xtb binary, in order (after the ``binary`` argument)."""

PROVISION_HINT: Final = (
    "download xtb 6.8.0 (xtb-6.8.0-linux-x86_64-ifx-mkl.tar.xz) to "
    "~/.local/share/eta-rxncat/xtb/6.8.0/ and pass binary=... or set ETA_TSOPT_XTB"
)
"""How to provision the binary (named in ``CalculatorUnavailableError``)."""

_FD_STEP_BOHR: Final = 0.005
_TAIL_CHARS: Final = 2000


def resolve_binary(binary: str | os.PathLike[str] | None) -> Path:
    """Return the first executable of the candidate xtb binaries.

    The candidates are ``binary``, ``$ETA_TSOPT_XTB``, ``$ETA_RXNCAT_XTB`` and ``xtb`` on
    ``PATH``. An empty variable, or a candidate that is not an executable file, is skipped.

    Raises:
        CalculatorUnavailableError: If none of them names an executable file.
    """
    from_env = [os.environ.get(name) or None for name in XTB_ENVS]
    for candidate in (binary, *from_env, shutil.which("xtb")):
        if candidate is None:
            continue
        path = Path(candidate).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve()
    raise CalculatorUnavailableError(
        "no executable xtb binary in the binary argument, $ETA_TSOPT_XTB, $ETA_RXNCAT_XTB "
        f"or PATH; {PROVISION_HINT}"
    )


def parse_energy(text: str) -> float:
    """Return the total energy (Eh) from xtb's ``energy`` file (``$energy`` block, 2nd column)."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    values = [row for row in lines if not row[0].startswith("$")]
    if not values:
        raise ValueError("xtb energy file has no data line")
    return float(values[-1][1])


def parse_gradient(text: str, n_atoms: int) -> list[list[float]]:
    """Return the gradient (Eh/Bohr, N x 3) from xtb's Turbomole-format ``gradient`` file."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip().startswith("$grad"))
    rows = lines[start + 2 + n_atoms : start + 2 + 2 * n_atoms]
    gradient = [[float(v.replace("D", "E")) for v in row.split()] for row in rows]
    if len(gradient) != n_atoms or any(len(row) != 3 for row in gradient):
        raise ValueError(f"xtb gradient file is not {n_atoms} x 3")
    return gradient


def _tail(out: str | bytes | None, err: str | bytes | None) -> str:
    """Return the ends of the captured stderr and stdout, for an error message."""

    def text(value: str | bytes | None) -> str:
        if value is None:
            return ""
        decoded = value.decode(errors="replace") if isinstance(value, bytes) else value
        return decoded[-_TAIL_CHARS:]

    return f"--- stderr ---\n{text(err)}\n--- stdout ---\n{text(out)}"


class XTBCliCalculator:
    """GFN2-xTB through the xtb command-line binary."""

    def __init__(
        self,
        method: str = "gfn2",
        solvent: str | None = None,
        n_threads: int = 1,
        binary: str | os.PathLike[str] | None = None,
        timeout_s: float = 3600.0,
    ) -> None:
        """Check the settings and locate the binary.

        Args:
            method: Only ``gfn2``.
            solvent: ALPB solvent name, or ``None`` for the gas phase.
            n_threads: OpenMP and MKL threads per run.
            binary: Path of the xtb executable; see ``resolve_binary``.
            timeout_s: Wall-time limit of each xtb run.

        Raises:
            ValueError: If the method, thread count or timeout is not usable.
            CalculatorUnavailableError: If no xtb binary is found.
        """
        if method != "gfn2":
            raise ValueError(f"method must be 'gfn2', got {method!r}")
        if not timeout_s > 0:
            raise ValueError(f"timeout_s must be > 0, got {timeout_s!r}")
        if n_threads < 1:
            raise ValueError(f"n_threads must be >= 1, got {n_threads!r}")
        self.method = method
        self.solvent = solvent
        self.n_threads = n_threads
        self.timeout_s = float(timeout_s)
        self.binary = resolve_binary(binary)

    def _argv(self, state: Molecule) -> list[str]:
        argv = [
            str(self.binary),
            "input.xyz",
            "--gfn",
            "2",
            "--chrg",
            str(state.charge),
            "--uhf",
            str(state.spin_multiplicity - 1),
            "--acc",
            "1.0",
            "--etemp",
            "300.0",
        ]
        if self.solvent:
            argv += ["--alpb", self.solvent, "gsolv"]
        return [*argv, "--grad"]

    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        env.update(
            {
                "OMP_NUM_THREADS": str(self.n_threads),
                "MKL_NUM_THREADS": str(self.n_threads),
                "OMP_STACKSIZE": "1G",
            }
        )
        return env

    def _grad_run(self, state: Molecule) -> tuple[float, list[list[float]]]:
        """Run xtb once in a fresh temp dir: energy (Eh) and gradient (Eh/Bohr, N x 3)."""
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            lines = [str(state.n_atoms), "eta-tsopt"]
            lines += [
                f"{s} {x!r} {y!r} {z!r}"
                for s, (x, y, z) in zip(state.symbols, state.coordinates, strict=True)
            ]
            (work / "input.xyz").write_text("\n".join(lines) + "\n", encoding="utf-8")
            argv = self._argv(state)
            try:
                proc = subprocess.run(
                    argv,
                    cwd=tmp,
                    env=self._env(),
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_s,
                    check=False,
                    shell=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise CalculatorRunError(
                    f"xtb timed out after {self.timeout_s} s\n{_tail(exc.stdout, exc.stderr)}"
                ) from exc
            except (OSError, UnicodeDecodeError) as exc:
                raise CalculatorRunError(f"cannot run {argv[0]}: {exc}") from exc
            tail = _tail(proc.stdout, proc.stderr)
            if proc.returncode != 0:
                raise CalculatorRunError(f"xtb exited with {proc.returncode}\n{tail}")
            try:
                energy = parse_energy((work / "energy").read_text(encoding="utf-8"))
                gradient = parse_gradient(
                    (work / "gradient").read_text(encoding="utf-8"), state.n_atoms
                )
            except FileNotFoundError as exc:
                name = Path(str(exc.filename)).name
                raise CalculatorRunError(f"xtb wrote no {name!r} file\n{tail}") from exc
            except (OSError, ValueError, IndexError, StopIteration) as exc:
                raise CalculatorRunError(f"cannot parse xtb output: {exc!r}\n{tail}") from exc
        if not all(math.isfinite(v) for v in (energy, *(v for row in gradient for v in row))):
            raise CalculatorRunError(f"xtb returned a non-finite value\n{tail}")
        return energy, gradient

    def evaluate(
        self, state: Molecule, *, forces: bool = True, hessian: bool = False
    ) -> EvalResult:
        """Evaluate ``state``; see ``CalculatorProtocol.evaluate``.

        A Hessian costs 6N further xtb runs. If any of them fails, no result is returned.

        Raises:
            CalculatorRunError: If an xtb run fails or its output is unusable.
        """
        energy, gradient = self._grad_run(state)
        if not (forces or hessian):
            return EvalResult(energy_hartree=energy)
        force_rows = [[-v for v in row] for row in gradient]
        if not hessian:
            return EvalResult(energy_hartree=energy, forces_hartree_per_bohr=force_rows)

        def forces_at(coords_bohr: list[list[float]]) -> list[list[float]]:
            displaced = state.with_coordinates(
                [[bohr_to_angstrom(v) for v in row] for row in coords_bohr]
            )
            return [[-v for v in row] for row in self._grad_run(displaced)[1]]

        coords = [[angstrom_to_bohr(v) for v in row] for row in state.coordinates]
        matrix, asym = fd_hessian(forces_at, coords, _FD_STEP_BOHR)
        return EvalResult(
            energy_hartree=energy,
            forces_hartree_per_bohr=force_rows,
            hessian_hartree_per_bohr2=matrix,
            hessian_method="finite_difference",
            hessian_max_asymmetry=asym,
            fd_gradient_runs=6 * state.n_atoms,
        )
