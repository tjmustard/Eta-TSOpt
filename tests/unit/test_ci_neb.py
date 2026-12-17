"""The climbing-image NEB and ``find_ts_b1`` mechanics (OPR.0.4.0.3), on collinear LEPS H3.

Every test starts from the two relaxed collinear minima and the ``idpp_seed`` seed with K = 9, which
on LEPS is the band and equals the linear path.
"""

import threading

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.coords import GeodesicInternals
from eta_tsopt.errors import CalculatorRunError
from eta_tsopt.opt import (
    FMAX_PHYSICAL,
    NEB_STOP_REASONS,
    ClimbingImageNEB,
    GeodesicMinimizer,
    Objective,
    find_ts_b1,
    idpp_seed,
)
from eta_tsopt.opt.neb_idpp import CI_SWITCH_FPERP, NEB_EXECUTORS

Coords = NDArray[np.float64]
K = 9


def _collinear(a: float, b: float) -> Coords:
    return np.array([0, 0, 0, a, 0, 0, a + b, 0, 0], dtype=np.float64)


def _internals() -> GeodesicInternals:
    return GeodesicInternals(["H"] * 3)


@pytest.fixture(scope="module")
def minima() -> tuple[Coords, Coords]:
    """The two relaxed collinear H3 minima (0.742, 2.56) and its mirror."""
    ends = []
    for x0 in (_collinear(0.742, 2.0), _collinear(2.0, 0.742)):
        result = GeodesicMinimizer(_internals(), fmax=FMAX_PHYSICAL).minimize(
            Objective(LEPSCalculator(), leps_state(x0)), x0
        )
        assert result.converged
        ends.append(np.array(result.x, dtype=np.float64))
    return ends[0], ends[1]


@pytest.fixture(scope="module")
def seed_path(minima: tuple[Coords, Coords]) -> Coords:
    """The ``idpp_seed`` path between the minima: the band, equal to the linear path on LEPS."""
    return np.array(idpp_seed(*minima).path)


class Recording:
    """A LEPS calculator that records each energy and can raise on its n-th call."""

    def __init__(self, fail_on: int | None = None) -> None:
        """Wrap LEPS; ``fail_on`` is the 1-based call that raises."""
        self._inner = LEPSCalculator()
        self.fail_on = fail_on
        self.energies: list[float] = []

    def evaluate(self, state: object, *, forces: bool = True, hessian: bool = False) -> object:
        """Evaluate LEPS and record the energy, or raise on the planned call."""
        if self.fail_on is not None and len(self.energies) + 1 >= self.fail_on:
            self.energies.append(float("nan"))
            raise CalculatorRunError("planned failure")
        result = self._inner.evaluate(state, forces=forces, hessian=hessian)  # type: ignore[arg-type]
        self.energies.append(float(result.energy_hartree))
        return result


class RowFailing:
    """LEPS that raises ``boom at image`` for one row in one iteration, and keeps what it was sent.

    A call is assigned to the seed row it is nearest to, so the thread executor needs no call order.
    """

    def __init__(self, seed_path: Coords, row: int, iteration: int) -> None:
        """Fail row ``row`` (0 to K + 1) in its ``iteration``-th evaluation (0-based)."""
        self._inner = LEPSCalculator()
        self._seed = seed_path
        self.row, self.iteration = row, iteration
        self.seen: dict[int, int] = {}
        self.sent: Coords | None = None
        self._lock = threading.Lock()

    def evaluate(self, state: object, *, forces: bool = True, hessian: bool = False) -> object:
        """Evaluate LEPS, or raise for the planned row and iteration."""
        x = np.asarray(state.coords_array(), dtype=np.float64).reshape(-1)  # type: ignore[attr-defined]
        row = int(np.argmin(np.linalg.norm(self._seed - x, axis=1)))
        with self._lock:
            count = self.seen.get(row, 0)
            self.seen[row] = count + 1
            if row == self.row and count == self.iteration:
                self.sent = x.copy()
                raise CalculatorRunError("boom at image")
        return self._inner.evaluate(state, forces=forces, hessian=hessian)  # type: ignore[arg-type]


def test_constants() -> None:
    """The exported constants have their specified values."""
    assert NEB_EXECUTORS == ("serial", "thread", "process")
    assert NEB_STOP_REASONS == ("converged", "max_iter", "calculator_error")


def test_a_serial_converges_and_counts(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """(a) Serial converges, keeps the end points and counts one call per image per iteration."""
    template = leps_state(minima[0])
    result = ClimbingImageNEB().optimize(LEPSCalculator(), template, seed_path)

    assert result.stop_reason == "converged" and result.converged
    assert result.climbing_index is not None and 1 <= result.climbing_index <= K
    assert np.array_equal(result.path[0], seed_path[0])
    assert np.array_equal(result.path[-1], seed_path[-1])
    assert result.n_grad_calls == 2 + K * result.n_iter
    assert len(result.max_perp_force) == result.n_iter
    assert result.climb_started_at is not None
    assert not result.path.flags.writeable and not result.energies_eh.flags.writeable
    assert not result.tangent.flags.writeable
    assert result.tangent.shape == (9,) and np.linalg.norm(result.tangent) == pytest.approx(1.0)


def test_b_serial_vs_thread(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """(b) Threads give the serial result bit for bit."""
    template = leps_state(minima[0])
    serial = ClimbingImageNEB().optimize(LEPSCalculator(), template, seed_path)
    thread = ClimbingImageNEB(executor="thread", max_workers=3).optimize(
        LEPSCalculator(), template, seed_path
    )
    assert np.array_equal(serial.path, thread.path)
    assert np.array_equal(serial.energies_eh, thread.energies_eh)
    assert serial.n_grad_calls == thread.n_grad_calls
    assert serial.n_iter == thread.n_iter
    assert serial.climbing_index == thread.climbing_index


def test_c_process_smoke(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """(c) Spawned processes give the serial result bit for bit over three iterations."""
    template = leps_state(minima[0])
    serial = ClimbingImageNEB(max_iter=3).optimize(LEPSCalculator(), template, seed_path)
    process = ClimbingImageNEB(max_iter=3, executor="process", max_workers=2).optimize(
        LEPSCalculator(), template, seed_path
    )
    assert serial.stop_reason == "max_iter" == process.stop_reason
    assert np.array_equal(serial.path, process.path)
    assert np.array_equal(serial.energies_eh, process.energies_eh)
    assert serial.n_grad_calls == process.n_grad_calls == 2 + K * 3


def test_d_calculator_error_keeps_the_band(
    minima: tuple[Coords, Coords], seed_path: Coords
) -> None:
    """(d) A calculator error stops the run and keeps the last evaluated band."""
    template = leps_state(minima[0])
    result = ClimbingImageNEB().optimize(Recording(fail_on=20), template, seed_path)
    assert result.stop_reason == "calculator_error" and not result.converged
    assert np.all(np.isfinite(result.path))
    # 2 end points + 9 images in iteration 0 are 11 calls; the 20th is in iteration 1.
    assert result.n_iter == 1
    assert result.n_grad_calls == 2 + K * result.n_iter
    assert np.all(np.isfinite(result.energies_eh))


def test_d_calculator_error_in_the_first_round(
    minima: tuple[Coords, Coords], seed_path: Coords
) -> None:
    """(d) An error before any evaluation returns the input path with no iterations."""
    template = leps_state(minima[0])
    result = ClimbingImageNEB().optimize(Recording(fail_on=1), template, seed_path)
    assert result.stop_reason == "calculator_error"
    assert result.n_iter == 0 and result.n_grad_calls == 0
    assert np.array_equal(result.path, seed_path)


def test_e_validation(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """(e) Bad settings, paths and an unpicklable calculator raise ``ValueError``."""
    template = leps_state(minima[0])
    with pytest.raises(ValueError):
        ClimbingImageNEB(executor="gpu")
    with pytest.raises(ValueError):
        ClimbingImageNEB(executor="thread")
    with pytest.raises(ValueError):
        ClimbingImageNEB(executor="process", max_workers=0)
    with pytest.raises(ValueError):
        ClimbingImageNEB(k_spring=0.0)
    with pytest.raises(ValueError):
        ClimbingImageNEB(fmax_ci=float("nan"))
    with pytest.raises(ValueError):
        ClimbingImageNEB(max_iter=0)
    # max_workers is ignored for serial.
    assert ClimbingImageNEB(executor="serial", max_workers=0).max_workers is None

    neb = ClimbingImageNEB()
    with pytest.raises(ValueError):  # K = 0
        neb.optimize(LEPSCalculator(), template, seed_path[[0, -1]])
    with pytest.raises(ValueError):  # wrong width
        neb.optimize(LEPSCalculator(), template, seed_path[:, :6])
    bad = seed_path.copy()
    bad[3, 0] = np.nan
    with pytest.raises(ValueError):
        neb.optimize(LEPSCalculator(), template, bad)

    calculator = LEPSCalculator()
    calculator.unpicklable = lambda: None  # type: ignore[attr-defined]
    with pytest.raises(ValueError, match="picklable"):
        ClimbingImageNEB(executor="process", max_workers=2).optimize(
            calculator, template, seed_path
        )


def test_f_switch_and_climbing_image(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """(f) The switch fires at the first small perpendicular force and picks the highest image."""
    template = leps_state(minima[0])
    calculator = Recording()
    result = ClimbingImageNEB().optimize(calculator, template, seed_path)
    first = next(i for i, s in enumerate(result.max_perp_force) if s < CI_SWITCH_FPERP)
    assert result.climb_started_at == first
    # Serial order: 2 end-point calls, then K per iteration, in image order.
    at_switch = calculator.energies[2 + K * first : 2 + K * (first + 1)]
    assert result.climbing_index == 1 + int(np.argmax(at_switch))
    # The result's own energies are those of the last evaluated iteration.
    assert np.allclose(result.energies_eh[1:-1], calculator.energies[-K:])


def test_g_prfo_kwargs_are_checked_before_any_call(minima: tuple[Coords, Coords]) -> None:
    """(g) ``initial_mode`` and ``coords`` in ``prfo_kwargs`` raise before any evaluation."""
    x_r, x_p = minima
    template = leps_state(x_r)
    for key in ("initial_mode", "coords"):
        calculator = Recording()
        with pytest.raises(ValueError):
            find_ts_b1(
                calculator,
                template,
                x_r,
                x_p,
                coords_factory=_internals,
                prfo_kwargs={key: np.ones(9)},
            )
        assert calculator.energies == []


def test_band_calculator_error_result(minima: tuple[Coords, Coords]) -> None:
    """A calculator error in the band returns the highest image with no P-RFO."""
    x_r, x_p = minima
    result = find_ts_b1(Recording(fail_on=30), leps_state(x_r), x_r, x_p, coords_factory=_internals)
    assert not result.converged and not result.irc_verified
    assert result.tier_used == "none" and result.method_used == "idpp_ci_neb_prfo"
    assert result.imaginary_freq_cm1 is None and result.n_hess_calls == 0
    assert result.diagnostics["stop_reason"] == "calculator_error"
    assert result.diagnostics["idpp"]["method"] == "band"
    assert result.diagnostics["neb"]["stop_reason"] == "calculator_error"
    assert result.n_grad_calls == result.diagnostics["neb"]["n_grad_calls"]


@pytest.mark.parametrize("executor", ["serial", "thread"])
def test_calculator_error_keeps_text_and_geometry(
    minima: tuple[Coords, Coords], seed_path: Coords, executor: str
) -> None:
    """A row that raises in iteration 1 is named, with its text and the coordinates it was sent."""
    template = leps_state(minima[0])
    calculator = RowFailing(seed_path, row=4, iteration=1)
    neb = ClimbingImageNEB(executor=executor, max_workers=3)  # type: ignore[arg-type]
    result = neb.optimize(calculator, template, seed_path)
    assert result.stop_reason == "calculator_error" and not result.converged
    assert result.error == "CalculatorRunError: boom at image"
    assert result.failing_image == 4
    assert calculator.sent is not None
    assert np.array_equal(result.failing_coords, calculator.sent)
    assert not result.failing_coords.flags.writeable  # type: ignore[union-attr]
    # The band is iteration 0's, as for any calculator error.
    first = ClimbingImageNEB(max_iter=1).optimize(LEPSCalculator(), template, seed_path)
    assert result.n_iter == 1
    assert np.array_equal(result.path, first.path)
    assert np.array_equal(result.energies_eh, first.energies_eh)


def test_calculator_error_end_point(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """An end point that raises in the first round is row 0, with its coordinates."""
    template = leps_state(minima[0])
    calculator = RowFailing(seed_path, row=0, iteration=0)
    result = ClimbingImageNEB().optimize(calculator, template, seed_path)
    assert result.stop_reason == "calculator_error"
    assert result.error == "CalculatorRunError: boom at image"
    assert result.failing_image == 0
    assert np.array_equal(result.failing_coords, seed_path[0])
    assert result.n_iter == 0 and np.array_equal(result.path, seed_path)


def test_no_error_fields_when_converged(minima: tuple[Coords, Coords], seed_path: Coords) -> None:
    """The three fields are ``None`` on a converged band and on a ``max_iter`` stop."""
    template = leps_state(minima[0])
    done = ClimbingImageNEB().optimize(LEPSCalculator(), template, seed_path)
    capped = ClimbingImageNEB(max_iter=2).optimize(LEPSCalculator(), template, seed_path)
    assert done.stop_reason == "converged" and capped.stop_reason == "max_iter"
    for result in (done, capped):
        assert result.error is None
        assert result.failing_image is None
        assert result.failing_coords is None


def test_find_ts_b1_neb_info_error(minima: tuple[Coords, Coords]) -> None:
    """``diagnostics["neb"]`` carries the three fields after a band calculator error."""
    x_r, x_p = minima
    result = find_ts_b1(Recording(fail_on=30), leps_state(x_r), x_r, x_p, coords_factory=_internals)
    neb = result.diagnostics["neb"]
    assert neb["error"] == "CalculatorRunError: planned failure"
    assert isinstance(neb["failing_image"], int) and 0 <= neb["failing_image"] <= K + 1
    assert len(neb["failing_coords"]) == 9
    assert all(isinstance(v, float) for v in neb["failing_coords"])

    clean = find_ts_b1(LEPSCalculator(), leps_state(x_r), x_r, x_p, coords_factory=_internals)
    assert clean.diagnostics["neb"]["error"] is None
    assert clean.diagnostics["neb"]["failing_image"] is None
    assert clean.diagnostics["neb"]["failing_coords"] is None
