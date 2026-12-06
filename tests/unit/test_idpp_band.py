"""Band IDPP and ``idpp_seed`` (OPR.0.4.0.6, TJ's Q5-A).

Test (f) measures the band's non-convergence rate on the committed Diels-Alder pair and prints it.
The count is a measurement, not a tuned value: a different count is reported, never fixed by
changing ``BAND_FTOL``, ``BAND_MAXITER`` or the FIRE constants.
"""

import json
import time
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray

from eta_tsopt.opt.neb_idpp import (
    K_IMAGES,
    IDPPBandInterpolator,
    IDPPInterpolator,
    idpp_seed,
    kabsch_align,
)

DATA = Path(__file__).resolve().parent.parent / "data" / "diels_alder"
FLOOR = 1.2
NEAREST_ITER_BOUND = 400  # measured 187
NEAREST_RATIO_BOUND = 2.0  # measured 1.53; 1.1 x the 1.54 maximum over two tolerances, up to 0.5

Coords = NDArray[np.float64]


def _read_xyz(name: str) -> Coords:
    lines = (DATA / name).read_text().splitlines()
    n = int(lines[0])
    rows = [ln.split() for ln in lines[2 : 2 + n]]
    return np.array([[float(v) for v in r[1:4]] for r in rows], dtype=np.float64).reshape(-1)


def _nonbonded() -> tuple[NDArray[np.intp], NDArray[np.intp]]:
    bonds = json.loads((DATA / "bonds.json").read_text())
    bonded = {tuple(b) for b in bonds["reactant"]} | {tuple(b) for b in bonds["product"]}
    n = _read_xyz("reactant.xyz").size // 3
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if (i, j) not in bonded]
    return (
        np.array([i for i, _ in pairs], dtype=np.intp),
        np.array([j for _, j in pairs], dtype=np.intp),
    )


def _min_nonbonded(path: Coords) -> float:
    ii, jj = _nonbonded()
    worst = np.inf
    for m in range(1, path.shape[0] - 1):
        pos = path[m].reshape(-1, 3)
        worst = min(worst, float(np.min(np.linalg.norm(pos[ii] - pos[jj], axis=1))))
    return float(worst)


def _col(a: float, b: float) -> Coords:
    return np.array([0, 0, 0, a, 0, 0, a + b, 0, 0], dtype=np.float64)


def _water() -> tuple[Coords, Coords]:
    r = np.array([[0.0, 0, 0], [1.0, 0, 0], [0.0, 1.2, 0], [0.5, 0.5, 1.0]])
    p = np.array([[0.0, 0, 0], [1.3, 0.2, 0], [0.1, 1.0, 0.2], [0.6, 0.4, 1.2]])
    return r.reshape(-1), p.reshape(-1)


def test_collinear_leps_band_is_the_linear_path() -> None:
    """V_IDPP = 0 on the linear path of collinear atoms, so the band converges at iteration 0."""
    xr, xp = _col(0.7423, 2.5601), _col(2.5601, 0.7423)
    band = IDPPBandInterpolator().interpolate(xr, xp)
    aligned = kabsch_align(xp, xr)
    linear = np.array(
        [(1 - m / (K_IMAGES + 1)) * xr + m / (K_IMAGES + 1) * aligned for m in range(K_IMAGES + 2)]
    )
    assert band.converged
    assert band.n_iter == 0
    assert np.max(np.abs(band.path - linear)) < 1e-12
    assert idpp_seed(xr, xp).method == "band"


def test_end_rows() -> None:
    """Row 0 is the reactant bit for bit and the last row is the aligned product."""
    xr, xp = _water()
    band = IDPPBandInterpolator(n_images=5).interpolate(xr, xp)
    assert band.path.shape == (7, xr.size)
    assert np.array_equal(band.path[0], xr)
    assert np.array_equal(band.path[6], kabsch_align(xp, xr))
    assert not band.path.flags.writeable


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"n_images": 0}, "n_images"),
        ({"n_images": True}, "n_images"),
        ({"maxiter": 0}, "maxiter"),
        ({"ftol": 0.0}, "ftol"),
        ({"ftol": float("nan")}, "ftol"),
        ({"k_spring": -1.0}, "k_spring"),
    ],
)
def test_constructor_validation(kwargs: dict[str, object], match: str) -> None:
    """An out-of-range constructor argument raises ``ValueError``."""
    with pytest.raises(ValueError, match=match):
        IDPPBandInterpolator(**kwargs)  # type: ignore[arg-type]


def test_endpoint_validation_matches_per_image() -> None:
    """The band and the seed reject end points with the per-image interpolator's messages."""
    xr, xp = _water()
    cases: list[tuple[Coords, Coords]] = [
        (xr, xp[:-3]),
        (np.array([0.0, 0, 0]), np.array([1.0, 0, 0])),
        (xr, np.where(np.arange(xr.size) == 0, np.nan, xp)),
        (xr, xr.copy()),
        (np.arange(5.0), np.arange(5.0)),
    ]
    for a, b in cases:
        with pytest.raises(ValueError) as per_image:
            IDPPInterpolator().interpolate(a, b)
        with pytest.raises(ValueError) as band:
            IDPPBandInterpolator().interpolate(a, b)
        with pytest.raises(ValueError) as seed:
            idpp_seed(a, b)
        assert str(band.value) == str(per_image.value) == str(seed.value)


def test_seed_rejects_mismatched_n_images() -> None:
    """``idpp_seed`` refuses a band and a per-image interpolator of different K."""
    xr, xp = _water()
    with pytest.raises(ValueError, match="n_images"):
        idpp_seed(xr, xp, band=IDPPBandInterpolator(n_images=5), per_image=IDPPInterpolator())


def test_fallback_mechanics_on_swapped_fixture() -> None:
    """A band stopped at one iteration falls back to exactly the per-image path."""
    xr, xp = _read_xyz("reactant.xyz"), _read_xyz("product_swapped.xyz")
    seed = idpp_seed(xr, xp, band=IDPPBandInterpolator(maxiter=1))
    assert seed.method == "per_image"
    assert not seed.band.converged
    assert seed.per_image is not None
    assert np.array_equal(seed.path, IDPPInterpolator().interpolate(xr, xp).path)
    assert seed.max_adjacent_rmsd_ratio == seed.per_image.max_adjacent_rmsd_ratio


def test_band_result_carries_no_fallback_when_converged() -> None:
    """A converged band is the seed and no per-image path is computed."""
    xr, xp = _col(0.7423, 2.5601), _col(2.5601, 0.7423)
    seed = idpp_seed(xr, xp)
    assert seed.per_image is None
    assert seed.band.converged
    assert np.array_equal(seed.path, seed.band.path)


def test_determinism() -> None:
    """Two runs give identical paths."""
    xr, xp = _read_xyz("reactant.xyz"), _read_xyz("product_nearest.xyz")
    a = IDPPBandInterpolator(maxiter=50).interpolate(xr, xp)
    b = IDPPBandInterpolator(maxiter=50).interpolate(xr, xp)
    assert np.array_equal(a.path, b.path)
    assert a.n_iter == b.n_iter


def test_band_nonconvergence_rate_diels_alder() -> None:
    """Measure the band's non-convergence rate on the committed pair (the 12-12 page's figure)."""
    xr = _read_xyz("reactant.xyz")
    not_converged = 0
    t0 = time.perf_counter()
    for name in ("nearest", "swapped"):
        seed = idpp_seed(xr, _read_xyz(f"product_{name}.xyz"))
        min_nb = _min_nonbonded(seed.path)
        print(
            f"IDPPband map={name} method={seed.method} band_converged={seed.band.converged} "
            f"band_iters={seed.band.n_iter} min_nb={min_nb:.3f} "
            f"ratio={seed.max_adjacent_rmsd_ratio:.2f}"
        )
        not_converged += 0 if seed.band.converged else 1
        assert min_nb > FLOOR
        if name == "nearest":
            assert seed.method == "band"
            assert seed.band.n_iter <= NEAREST_ITER_BOUND
            assert seed.band.max_adjacent_rmsd_ratio <= NEAREST_RATIO_BOUND
        else:
            assert seed.method == "per_image"
            assert not seed.band.converged
    print(f"IDPPband not_converged={not_converged}/2 time={time.perf_counter() - t0:.2f}s")
    assert not_converged == 1
