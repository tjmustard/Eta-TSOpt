"""US-001: ``lanczos_lowest`` finds the lowest Ritz pair from matrix-vector products."""

import numpy as np
import pytest

from eta_tsopt.opt import LanczosResult, lanczos_lowest


def symmetric_with_gap(n, seed):
    """Return a seeded random symmetric matrix whose lowest two eigenvalues differ by >= 0.1."""
    rng = np.random.default_rng(seed)
    a = rng.standard_normal((n, n))
    h = 0.5 * (a + a.T)
    values, vectors = np.linalg.eigh(h)
    values[0] = values[1] - 0.5
    return vectors @ np.diag(values) @ vectors.T


@pytest.mark.parametrize("n", [5, 12, 30])
def test_full_dimension_reproduces_the_lowest_eigenpair(n):
    """(a) At ``max_iter = n`` the Ritz pair is the exact lowest eigenpair."""
    a = symmetric_with_gap(n, seed=n)
    values, vectors = np.linalg.eigh(a)
    v0 = np.random.default_rng(100 + n).standard_normal(n)
    # Zero tolerances force the full Krylov space; the defaults stop at a residual of ~1e-2 |theta|.
    result = lanczos_lowest(lambda u: a @ u, v0, max_iter=n, tol_abs=0.0, tol_rel=0.0)
    assert isinstance(result, LanczosResult)
    assert result.converged
    assert result.theta1 == pytest.approx(values[0], abs=1e-8)
    assert abs(result.vector @ vectors[:, 0]) > 1.0 - 1e-8
    assert result.n_matvec == result.n_iter <= n
    assert np.linalg.norm(result.vector) == pytest.approx(1.0)
    assert not result.vector.flags.writeable


def test_breakdown_on_an_exact_eigenvector():
    """(b) Starting at the lowest eigenvector ends after one product with a vanishing residual."""
    a = symmetric_with_gap(12, seed=3)
    exact = np.linalg.eigh(a)[1][:, 0]
    result = lanczos_lowest(lambda u: a @ u, exact, max_iter=12)
    assert result.n_iter == 1
    assert result.converged
    assert result.residual <= 1e-10
    assert np.isnan(result.theta2)


def test_degenerate_lowest_pair_gives_one_copy():
    """(c) Krylov sees one vector of a degenerate eigenspace; it lies in that eigenspace."""
    a = np.diag([-1.0, -1.0, 2.0, 3.0])
    v0 = np.random.default_rng(7).standard_normal(4)
    result = lanczos_lowest(lambda u: a @ u, v0, max_iter=4)
    assert result.converged
    assert result.theta1 == pytest.approx(-1.0, abs=1e-10)
    assert np.linalg.norm(result.vector[2:]) < 1e-8


def test_partial_run_gives_upper_bounds():
    """(d) After four products the first two Ritz values bound the lowest two eigenvalues."""
    a = symmetric_with_gap(30, seed=11)
    values = np.linalg.eigvalsh(a)
    v0 = np.random.default_rng(12).standard_normal(30)
    result = lanczos_lowest(lambda u: a @ u, v0, max_iter=4)
    assert result.n_iter <= 4
    assert result.theta1 >= values[0] - 1e-12
    assert result.theta2 >= values[1] - 1e-12


def test_input_errors():
    """(e) A bad start vector, product or ``max_iter`` raises ``ValueError``."""
    a = np.eye(4)

    def matvec(u):
        return a @ u

    good = np.ones(4)
    with pytest.raises(ValueError):
        lanczos_lowest(matvec, np.zeros(4), max_iter=2)
    with pytest.raises(ValueError):
        lanczos_lowest(matvec, np.array([1.0, np.nan, 0.0, 0.0]), max_iter=2)
    with pytest.raises(ValueError):
        lanczos_lowest(matvec, np.ones((2, 2)), max_iter=2)
    with pytest.raises(ValueError):
        lanczos_lowest(matvec, good, max_iter=0)
    with pytest.raises(ValueError):
        lanczos_lowest(lambda u: np.ones(3), good, max_iter=2)
