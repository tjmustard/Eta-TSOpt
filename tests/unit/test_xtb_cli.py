"""US-002 to US-005: the xtb subprocess calculator, against a fake binary."""

import json
import math
import stat
import sys
from pathlib import Path

import numpy as np
import pytest

from eta_tsopt.calculators import CalculatorProtocol
from eta_tsopt.calculators.xtb_cli import XTBCliCalculator, parse_energy, parse_gradient
from eta_tsopt.errors import CalculatorRunError, CalculatorUnavailableError
from eta_tsopt.types import Molecule
from eta_tsopt.units import BOHR_ANGSTROM

FORCE_CONSTANT = 0.4

# A fake xtb: a harmonic well E = k |x|^2 / 2 (Bohr) about the origin. ``config.json`` beside it
# says on which call (``fail_on``, 0 = every call) to apply ``fault``.
FAKE = """#!{python}
import json, os, sys, time
from pathlib import Path

here = Path(__file__).parent
config = json.loads((here / "config.json").read_text())
log = here / "calls.jsonl"
call = len(log.read_text().splitlines()) + 1 if log.exists() else 1
xyz = Path("input.xyz").read_text().splitlines()
env = {{k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OMP_STACKSIZE")}}
with log.open("a") as handle:
    record = {{"argv": sys.argv, "cwd": os.getcwd(), "env": env, "xyz": xyz}}
    handle.write(json.dumps(record) + "\\n")
fault = config["fault"] if config["fail_on"] in (0, call) else None
print("fake stdout marker")
print("fake stderr marker", file=sys.stderr)
if fault == "exit":
    sys.exit(3)
if fault == "sleep":
    time.sleep(30)
rows = [[float(v) / {bohr} for v in line.split()[1:]] for line in xyz[2:]]
k = {k}
energy = 0.5 * k * sum(v * v for row in rows for v in row)
if fault == "nan_energy":
    energy = float("nan")
if fault != "no_energy":
    text = "garbage" if fault == "bad_energy" else f"$energy\\n 1 {{energy!r}} 0 0\\n$end\\n"
    Path("energy").write_text(text)
grad = [" ".join(repr(k * v).replace("e", "D") for v in row) for row in rows]
if fault == "inf_gradient":
    grad[0] = "inf 0.0 0.0"
coords = [" ".join(repr(v) for v in row) + " h" for row in rows]
body = ["$grad", "  cycle = 1", *coords, *grad, "$end"]
if fault == "bad_gradient":
    body = ["nothing here"]
if fault != "no_gradient":
    Path("gradient").write_text("\\n".join(body) + "\\n")
"""


class FakeXTB:
    """The fake binary and its call log."""

    def __init__(self, folder: Path) -> None:
        """Write the executable into ``folder``."""
        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.path = folder / "xtb"
        source = FAKE.format(python=sys.executable, bohr=BOHR_ANGSTROM, k=FORCE_CONSTANT)
        self.path.write_text(source, encoding="utf-8")
        self.path.chmod(self.path.stat().st_mode | stat.S_IXUSR)
        self.configure()

    def configure(self, fault: str | None = None, fail_on: int = 0) -> None:
        """Choose the fault and the call it applies to."""
        config = json.dumps({"fault": fault, "fail_on": fail_on})
        (self.folder / "config.json").write_text(config, encoding="utf-8")

    @property
    def calls(self) -> list[dict]:
        """One record per invocation."""
        log = self.folder / "calls.jsonl"
        if not log.exists():
            return []
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


@pytest.fixture(autouse=True)
def bare_environment(monkeypatch, tmp_path):
    """No xtb in the environment or on PATH."""
    monkeypatch.delenv("ETA_TSOPT_XTB", raising=False)
    monkeypatch.delenv("ETA_RXNCAT_XTB", raising=False)
    empty = tmp_path / "empty-path"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))


@pytest.fixture
def fake(tmp_path):
    """A fake xtb binary."""
    return FakeXTB(tmp_path / "fake")


def water() -> Molecule:
    """Water, charge 0, singlet."""
    return Molecule(
        symbols=["O", "H", "H"],
        coordinates=[[0.0, 0.0, 0.1173], [0.0, 0.7572, -0.4692], [0.0, -0.7572, -0.4692]],
        charge=0,
        spin_multiplicity=1,
    )


def test_argument_beats_the_environment(tmp_path, monkeypatch):
    """Rung 1: the binary argument."""
    argument, other = FakeXTB(tmp_path / "a"), FakeXTB(tmp_path / "b")
    monkeypatch.setenv("ETA_TSOPT_XTB", str(other.path))
    assert XTBCliCalculator(binary=argument.path).binary == argument.path.resolve()


def test_tsopt_variable_beats_rxncat(tmp_path, monkeypatch):
    """Rung 2: ETA_TSOPT_XTB."""
    first, second = FakeXTB(tmp_path / "a"), FakeXTB(tmp_path / "b")
    monkeypatch.setenv("ETA_TSOPT_XTB", str(first.path))
    monkeypatch.setenv("ETA_RXNCAT_XTB", str(second.path))
    assert XTBCliCalculator().binary == first.path.resolve()


def test_rxncat_variable_beats_path(tmp_path, monkeypatch):
    """Rung 3: ETA_RXNCAT_XTB, with an empty ETA_TSOPT_XTB skipped."""
    first, second = FakeXTB(tmp_path / "a"), FakeXTB(tmp_path / "b")
    monkeypatch.setenv("ETA_TSOPT_XTB", "")
    monkeypatch.setenv("ETA_RXNCAT_XTB", str(first.path))
    monkeypatch.setenv("PATH", str(second.folder))
    assert XTBCliCalculator().binary == first.path.resolve()


def test_path_is_last(fake, monkeypatch):
    """Rung 4: xtb on PATH."""
    monkeypatch.setenv("PATH", str(fake.folder))
    assert XTBCliCalculator().binary == fake.path.resolve()


def test_non_executable_candidates_are_skipped(fake, tmp_path, monkeypatch):
    """A candidate that is not an executable file falls through to the next one."""
    plain = tmp_path / "plain"
    plain.write_text("not executable", encoding="utf-8")
    monkeypatch.setenv("ETA_TSOPT_XTB", str(tmp_path))
    monkeypatch.setenv("ETA_RXNCAT_XTB", str(fake.path))
    assert XTBCliCalculator(binary=plain).binary == fake.path.resolve()


def test_none_resolves():
    """The error names all four sources and the provisioning hint."""
    with pytest.raises(CalculatorUnavailableError) as caught:
        XTBCliCalculator()
    message = str(caught.value)
    for source in ("binary argument", "ETA_TSOPT_XTB", "ETA_RXNCAT_XTB", "PATH"):
        assert source in message
    assert "~/.local/share/eta-rxncat/xtb/6.8.0/" in message


@pytest.mark.parametrize(
    "settings",
    [{"method": "gfn1"}, {"timeout_s": 0}, {"timeout_s": -1.0}, {"n_threads": 0}],
)
def test_bad_settings(fake, settings):
    """Unusable settings raise ValueError."""
    with pytest.raises(ValueError):
        XTBCliCalculator(binary=fake.path, **settings)


@pytest.mark.parametrize("solvent", [None, "water"])
def test_argv_and_environment(fake, solvent):
    """The argv is exactly eta's, and the thread variables are set."""
    calculator = XTBCliCalculator(solvent=solvent, n_threads=3, binary=fake.path)
    cation = Molecule(
        symbols=["O", "H", "H"], coordinates=water().coordinates, charge=1, spin_multiplicity=2
    )
    calculator.evaluate(cation)
    (call,) = fake.calls
    alpb = ["--alpb", "water", "gsolv"] if solvent else []
    assert call["argv"] == [
        str(fake.path.resolve()),
        *["input.xyz", "--gfn", "2", "--chrg", "1", "--uhf", "1"],
        *["--acc", "1.0", "--etemp", "300.0"],
        *alpb,
        "--grad",
    ]
    assert call["env"] == {
        "OMP_NUM_THREADS": "3",
        "MKL_NUM_THREADS": "3",
        "OMP_STACKSIZE": "1G",
    }
    assert call["xyz"][0] == "3"
    assert [line.split()[0] for line in call["xyz"][2:]] == ["O", "H", "H"]


def test_energy_and_forces(fake):
    """Forces are the negated gradient; the molecule is untouched."""
    calculator = XTBCliCalculator(binary=fake.path)
    state = water()
    before = state.model_dump()
    result = calculator.evaluate(state)
    bohr = state.coords_array() / BOHR_ANGSTROM
    assert isinstance(calculator, CalculatorProtocol)
    assert result.energy_hartree == pytest.approx(0.5 * FORCE_CONSTANT * np.sum(bohr**2))
    np.testing.assert_allclose(result.forces_hartree_per_bohr, -FORCE_CONSTANT * bohr)
    assert result.hessian_hartree_per_bohr2 is None
    assert result.fd_gradient_runs == 0
    assert state.model_dump() == before
    energy_only = calculator.evaluate(state, forces=False)
    assert energy_only.forces_hartree_per_bohr is None


def test_hessian_is_finite_difference(fake):
    """1 + 6N gradient runs, and the exact harmonic Hessian."""
    result = XTBCliCalculator(binary=fake.path).evaluate(water(), forces=False, hessian=True)
    assert len(fake.calls) == 1 + 6 * 3
    assert result.fd_gradient_runs == 6 * 3
    assert result.hessian_method == "finite_difference"
    assert result.hessian_max_asymmetry is not None
    hessian = result.hessian_hartree_per_bohr2
    np.testing.assert_allclose(hessian, FORCE_CONSTANT * np.eye(9), atol=1e-8)
    assert np.array_equal(hessian, hessian.T)
    assert result.forces_hartree_per_bohr.shape == (3, 3)
    # The first displaced run moves one coordinate by the 0.005 Bohr step.
    moved = float(fake.calls[1]["xyz"][2].split()[1]) - float(fake.calls[0]["xyz"][2].split()[1])
    assert moved == pytest.approx(0.005 * BOHR_ANGSTROM)
    assert all("--grad" in call["argv"] and "--hess" not in call["argv"] for call in fake.calls)
    assert len({call["cwd"] for call in fake.calls}) == len(fake.calls)
    assert not any(Path(call["cwd"]).exists() for call in fake.calls)


def test_turbomole_gradient_with_d_exponents():
    """Fortran D exponents parse."""
    text = """$grad
  cycle =      1    SCF energy =    -5.0702   |dE/dxyz| =  0.006
    0.00000000000000      0.00000000000000      0.22166800000000      o
    0.00000000000000      1.43090000000000     -0.88667000000000      h
   0.0000000000000D+00   1.5000000000000D-03  -2.2500000000000D-02
  -1.0000000000000D-01   0.0000000000000D+00   3.0000000000000D+00
$end
"""
    assert parse_gradient(text, 2) == [[0.0, 0.0015, -0.0225], [-0.1, 0.0, 3.0]]
    assert parse_energy("$energy\n     1    -5.07054  -5.0  1.0\n$end\n") == -5.07054


@pytest.mark.parametrize(
    ("fault", "message"),
    [
        ("exit", "exited with 3"),
        ("sleep", "timed out"),
        ("no_energy", "no 'energy' file"),
        ("no_gradient", "no 'gradient' file"),
        ("bad_energy", "cannot parse"),
        ("bad_gradient", "cannot parse"),
        ("nan_energy", "non-finite"),
        ("inf_gradient", "non-finite"),
    ],
)
def test_failures(fake, fault, message):
    """Every failure is a CalculatorRunError with the output tail, and leaves no temp dir."""
    fake.configure(fault)
    timeout = 2.0 if fault == "sleep" else 60.0
    with pytest.raises(CalculatorRunError, match=message) as caught:
        XTBCliCalculator(binary=fake.path, timeout_s=timeout).evaluate(water())
    assert "--- stderr ---" in str(caught.value)
    assert "marker" in str(caught.value)
    assert not any(Path(call["cwd"]).exists() for call in fake.calls)


def test_launch_error(tmp_path, monkeypatch):
    """An executable that cannot be launched is a CalculatorRunError."""
    broken = tmp_path / "xtb"
    broken.write_text("#!/nonexistent/interpreter\n", encoding="utf-8")
    broken.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(work))
    with pytest.raises(CalculatorRunError, match="cannot run"):
        XTBCliCalculator(binary=broken).evaluate(water())
    assert not list(work.iterdir())


@pytest.mark.parametrize("k", [2, 7, 19])
def test_failed_displacement_aborts_the_hessian(fake, k):
    """A failure on the k-th run stops there and returns nothing."""
    fake.configure("exit", fail_on=k)
    result = None
    with pytest.raises(CalculatorRunError):
        result = XTBCliCalculator(binary=fake.path).evaluate(water(), hessian=True)
    assert result is None
    assert len(fake.calls) == k
    assert not any(Path(call["cwd"]).exists() for call in fake.calls)
    assert math.isfinite(XTBCliCalculator(binary=fake.path).evaluate(water()).energy_hartree)
