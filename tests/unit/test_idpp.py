"""Mechanics tests of IDPP path seeding: ``kabsch_align``, ``IDPPInterpolator``, ``IDPPPath``."""

import dataclasses

import numpy as np
import pytest

from eta_tsopt.opt.irc import kabsch_rmsd
from eta_tsopt.opt.neb_idpp import (
    IDPP_GTOL,
    IDPP_MAXITER,
    K_IMAGES,
    IDPPInterpolator,
    IDPPPath,
    _idpp_objective,
    kabsch_align,
)

H3_R = np.array([0.0, 0.0, 0.0, 0.742, 0.0, 0.0, 3.302, 0.0, 0.0])
H3_P = np.array([0.0, 0.0, 0.0, 2.56, 0.0, 0.0, 3.302, 0.0, 0.0])
SQUARE_R = np.array([[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 2.0, 0.0], [0.0, 0.0, 3.0]])
SQUARE_P = SQUARE_R[[1, 0, 2, 3]]


def _rotation(axis: np.ndarray, angle: float) -> np.ndarray:
    axis = axis / np.linalg.norm(axis)
    kx = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(angle) * kx + (1 - np.cos(angle)) * (kx @ kx)


def test_constants() -> None:
    """Mini-requirement 2: the module constants."""
    assert K_IMAGES == 9
    assert IDPP_GTOL == 1e-6
    assert IDPP_MAXITER == 2000


# --- kabsch_align ---------------------------------------------------------------------------------


def test_kabsch_returns_rotated_translated_copy_to_reference() -> None:
    """Kabsch: a rotated and translated copy returns to the reference."""
    rng = np.random.default_rng(3)
    ref = rng.normal(size=(6, 3)) * 2.0
    rot = _rotation(np.array([1.0, -2.0, 0.5]), 1.1)
    mobile = ref @ rot.T + np.array([3.0, -1.0, 7.0])
    out = kabsch_align(mobile, ref)
    assert out.shape == (18,)
    np.testing.assert_allclose(out, ref.reshape(-1), atol=1e-10, rtol=0)
    # the flat form gives the same answer
    np.testing.assert_allclose(kabsch_align(mobile.reshape(-1), ref.reshape(-1)), out, atol=1e-12)


def test_kabsch_does_not_reflect_a_mirror_image() -> None:
    """Kabsch: the rotation is proper, so a mirror image stays apart."""
    rng = np.random.default_rng(5)
    ref = rng.normal(size=(6, 3)) * 2.0
    mirror = ref * np.array([1.0, 1.0, -1.0])
    out = kabsch_align(mirror, ref)
    assert float(np.sqrt(np.mean((out.reshape(-1, 3) - ref) ** 2))) > 0.05


def test_kabsch_rmsd_agrees_with_the_aligned_residual() -> None:
    """Kabsch: irc.kabsch_rmsd equals the RMS of the aligned residual."""
    rng = np.random.default_rng(11)
    ref = rng.normal(size=(5, 3)) * 2.0
    mobile = rng.normal(size=(5, 3)) * 2.0
    aligned = kabsch_align(mobile, ref).reshape(-1, 3)
    rms = float(np.sqrt(np.mean(np.sum((aligned - ref) ** 2, axis=1))))
    assert abs(kabsch_rmsd(aligned, ref) - rms) < 1e-12


@pytest.mark.parametrize(
    ("mobile", "reference"),
    [
        (np.zeros((3, 3)), np.zeros((4, 3))),
        (np.zeros(9), np.zeros(12)),
        (np.array([np.nan, 0, 0, 1, 0, 0]), np.zeros(6)),
        (np.zeros(6), np.array([np.inf, 0, 0, 1, 0, 0])),
    ],
)
def test_kabsch_rejects_bad_input(mobile: np.ndarray, reference: np.ndarray) -> None:
    """Kabsch: mismatched shapes and non-finite values raise ValueError."""
    with pytest.raises(ValueError):
        kabsch_align(mobile, reference)


# --- IDPPInterpolator -----------------------------------------------------------------------------


def test_a_collinear_h3_stays_on_the_line_and_is_monotone() -> None:
    """(a) Collinear H3: images stay on the line and r_AB grows monotonically."""
    res = IDPPInterpolator().interpolate(H3_R, H3_P)
    assert all(res.converged)
    r_ab = []
    for row in res.path:
        aligned = kabsch_align(row, H3_R).reshape(-1, 3)
        assert np.max(np.abs(aligned[:, 1:])) < 1e-6
        r_ab.append(np.linalg.norm(row.reshape(-1, 3)[1] - row.reshape(-1, 3)[0]))
    assert np.all(np.diff(r_ab) > 0.0)


def test_b_end_points_are_exact_and_inputs_are_untouched() -> None:
    """(b) Row 0 is x_r bit for bit, the last row is the aligned x_p, and inputs are unchanged."""
    x_r = H3_R.copy()
    x_p = H3_P.copy()
    res = IDPPInterpolator().interpolate(x_r, x_p)
    assert np.array_equal(res.path[0], H3_R)
    np.testing.assert_allclose(res.path[-1], kabsch_align(H3_P, H3_R), atol=1e-12, rtol=0)
    assert np.array_equal(x_r, H3_R)
    assert np.array_equal(x_p, H3_P)


def test_c_gradient_matches_central_differences() -> None:
    """(c) The analytic gradient of S equals central differences."""
    rng = np.random.default_rng(7)
    while True:
        x = rng.uniform(-2.0, 2.0, size=15)
        pos = x.reshape(-1, 3)
        dmat = np.linalg.norm(pos[:, None] - pos[None], axis=2)
        if np.min(dmat[np.triu_indices(5, k=1)]) > 1.0:
            break
    ii, jj = np.triu_indices(5, k=1)
    target = rng.uniform(1.0, 3.0, size=len(ii))
    _, grad = _idpp_objective(x, target, ii, jj)
    h = 1e-6
    fd = np.empty_like(x)
    for q in range(x.size):
        e = np.zeros_like(x)
        e[q] = h
        fd[q] = (
            _idpp_objective(x + e, target, ii, jj)[0] - _idpp_objective(x - e, target, ii, jj)[0]
        ) / (2 * h)
    assert np.max(np.abs(grad - fd)) <= 1e-6 * np.max(np.abs(fd))


@pytest.mark.parametrize("k", [1, 3, 9])
def test_d_shapes_and_read_only(k: int) -> None:
    """(d) The path has K + 2 rows and is read-only."""
    res = IDPPInterpolator(k).interpolate(H3_R, H3_P)
    assert res.path.shape == (k + 2, 9)
    assert not res.path.flags.writeable
    assert len(res.converged) == len(res.n_iter) == k
    with pytest.raises(dataclasses.FrozenInstanceError):
        res.path = res.path  # type: ignore[misc]
    assert isinstance(res, IDPPPath)


def test_e_a_near_coincident_start_is_perturbed_and_recorded() -> None:
    """(e) A start with coincident atoms is nudged and recorded."""
    res = IDPPInterpolator(1).interpolate(SQUARE_R, SQUARE_P)
    assert res.perturbed_images == (1,)
    assert np.all(np.isfinite(res.path))
    atoms = res.path[1].reshape(-1, 3)
    assert np.linalg.norm(atoms[0] - atoms[1]) > 0.5


def test_f_errors() -> None:
    """(f) Identical end points, bad shapes and bad arguments raise ValueError."""
    interp = IDPPInterpolator()
    with pytest.raises(ValueError, match="identical"):
        interp.interpolate(H3_R, H3_R)
    # the same structure rotated and translated is still identical after alignment
    moved = (H3_R.reshape(-1, 3) @ _rotation(np.array([0.0, 1.0, 1.0]), 0.8).T + 2.0).reshape(-1)
    with pytest.raises(ValueError, match="identical"):
        interp.interpolate(H3_R, moved)
    with pytest.raises(ValueError):
        interp.interpolate(H3_R, np.zeros(12))
    with pytest.raises(ValueError):
        interp.interpolate(np.zeros(3), np.ones(3))
    with pytest.raises(ValueError):
        interp.interpolate(H3_R, np.full(9, np.nan))
    for bad in (0, -1, 2.5, True):
        with pytest.raises(ValueError):
            IDPPInterpolator(bad)  # type: ignore[arg-type]
    for bad_gtol in (0.0, -1e-6, float("nan")):
        with pytest.raises(ValueError):
            IDPPInterpolator(gtol=bad_gtol)
    for bad_iter in (0, -3, 1.5):
        with pytest.raises(ValueError):
            IDPPInterpolator(maxiter=bad_iter)  # type: ignore[arg-type]


def test_g_continuity_ratio_on_collinear_h3() -> None:
    """(g) The continuity ratio on collinear H3 lies in [1.0, 1.5]."""
    res = IDPPInterpolator().interpolate(H3_R, H3_P)
    assert 1.0 <= res.max_adjacent_rmsd_ratio <= 1.5


def test_h_two_calls_are_identical() -> None:
    """(h) Two calls with the same inputs give identical paths."""
    a = IDPPInterpolator().interpolate(SQUARE_R, SQUARE_P)
    b = IDPPInterpolator().interpolate(SQUARE_R, SQUARE_P)
    assert np.array_equal(a.path, b.path)
    assert a.converged == b.converged
    assert a.perturbed_images == b.perturbed_images
