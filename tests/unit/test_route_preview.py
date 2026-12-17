"""The router's ``only_stage`` and hard search budget ``max_grad_equiv`` (OPR.0.7.0.47).

Test surfaces only: the surrogate of ``test_router`` and LEPS H3. They prove the mechanics of the
two options, and no chemistry.
"""

from __future__ import annotations

from typing import Any

import core_surrogate as surrogate
import numpy as np
import pytest
from test_router import (
    compact_product,
    reasons,
    route_surrogate,
    surrogate_cores,
)
from v060_guards import guard_home  # noqa: F401

from eta_tsopt.calculators import LEPSCalculator
from eta_tsopt.calculators.analytical import leps_state
from eta_tsopt.errors import BudgetExhaustedError, CalculatorError
from eta_tsopt.library import CoreTable
from eta_tsopt.router import UniversalTSRouter
from eta_tsopt.types import TSResult

pytestmark = pytest.mark.usefixtures("no_network", "guard_home")

H3_X = np.array([-0.80, 0, 0, 0, 0, 0, 1.20, 0, 0], float)


def surrogate_route(**options: Any) -> TSResult:
    """Route the hindered surrogate from R to a compact product with ``options``."""
    router = UniversalTSRouter(cores=surrogate_cores(), irc_mode="eigenvalues", **options)
    return route_surrogate(
        router, hindered=True, reactant=surrogate.reactant(), product=compact_product()
    )


def h3_route(**options: Any) -> TSResult:
    """Route LEPS H3 near its saddle."""
    router = UniversalTSRouter(cores=CoreTable.empty(), **options)
    return router.route(leps_state(H3_X), LEPSCalculator())


def comparable(result: TSResult) -> dict[str, Any]:
    """The result without its wall times."""
    document = result.model_dump(mode="json")
    document.pop("wall_time_sec")
    return document


def test_budget_exhausted_error_is_a_calculator_error() -> None:
    """The refusal ends every optimizer cleanly: it is a ``CalculatorError``."""
    assert issubclass(BudgetExhaustedError, CalculatorError)


def test_only_stage_runs_that_stage_and_no_other() -> None:
    """``guess`` fails here, and no later stage starts."""
    assert surrogate_route().diagnostics["stages"] != ["guess"]
    result = surrogate_route(only_stage="guess")
    assert result.diagnostics["stages"] == ["guess"]
    assert result.tier_used == "guess" and result.method_used == "guess_prfo"
    assert [e["to"] for e in result.diagnostics["escalations"]] == [None]


def test_only_stage_three_runs_without_inputs() -> None:
    """Stage 3 needs no reactant or product."""
    result = h3_route(only_stage="3")
    assert result.diagnostics["stages"] == ["3"]
    assert result.converged and result.irc_verified


def test_ineligible_stage_is_stage_not_eligible() -> None:
    """``2:projected`` needs a projection: none here, so nothing runs."""
    result = h3_route(only_stage="2:projected")
    assert result.diagnostics["stages"] == []
    assert result.diagnostics["escalations"] == [
        {
            "from": None,
            "to": None,
            "reason": "stage_not_eligible",
            "detail": {"stage": "2:projected"},
        }
    ]
    assert (result.tier_used, result.method_used) == ("2", "subspace_2n")
    assert result.converged is False
    assert np.isnan(result.energy_ha)
    assert (result.n_grad_calls, result.n_hess_calls) == (0, 0)


def test_f6a_budget_runs_out_mid_prfo_is_budget_exhausted() -> None:
    """F6a: the refusal is labelled ``budget_exhausted``, the partial ``ts`` is kept, no check."""
    result = surrogate_route(only_stage="guess", max_grad_equiv=60)
    assert reasons(result) == ["budget_exhausted"]
    assert not any(r.startswith("exception:") or r == "calculator_error" for r in reasons(result))
    detail = result.diagnostics["escalations"][0]["detail"]
    budget = result.diagnostics["budget_equiv"]
    assert budget["exhausted"] is True and budget["max_grad_equiv"] == 60
    assert detail == {"max_grad_equiv": 60, "spent_equiv": budget["spent_equiv"]}
    assert result.diagnostics["checks"] == []
    assert np.isfinite(result.energy_ha)  # the optimizer's partial result, not the caller's guess
    assert result.converged is False


def test_hessians_count_six_n() -> None:
    """The spent figure is ``n_grad + 6 * n_atoms * n_hess``, and the overshoot is one call."""
    result = surrogate_route(only_stage="guess", max_grad_equiv=60)
    assert result.n_hess_calls >= 1
    n_atoms = len(surrogate.molecule(surrogate.reactant()).symbols)
    spent = result.n_grad_calls + 6 * n_atoms * result.n_hess_calls
    budget = result.diagnostics["budget_equiv"]
    assert budget["spent_equiv"] == spent
    assert spent >= 60 and spent - 6 * n_atoms < 60


def test_a_check_that_crosses_the_budget_still_runs_in_full() -> None:
    """TQ4 A: with the search spending exactly the budget, the whole check still runs."""
    free = h3_route(only_stage="3")
    (check,) = free.diagnostics["checks"]
    n_atoms = 3
    search = (free.n_grad_calls - check["n_grad_calls"]) + 6 * n_atoms * (
        free.n_hess_calls - check["n_hess_calls"]
    )
    assert check["n_grad_calls"] + 6 * n_atoms * check["n_hess_calls"] > 1
    result = h3_route(only_stage="3", max_grad_equiv=search)
    assert result.converged and result.irc_verified
    assert (result.n_grad_calls, result.n_hess_calls) == (free.n_grad_calls, free.n_hess_calls)
    assert result.diagnostics["budget_equiv"] == {
        "max_grad_equiv": search,
        "spent_equiv": search,
        "exhausted": False,
    }
    assert reasons(result) == []


def test_a_budget_one_short_stops_the_search_and_skips_the_check() -> None:
    """One short of the search's cost, the search is refused and no check runs."""
    free = h3_route(only_stage="3")
    (check,) = free.diagnostics["checks"]
    search = (free.n_grad_calls - check["n_grad_calls"]) + 18 * (
        free.n_hess_calls - check["n_hess_calls"]
    )
    result = h3_route(only_stage="3", max_grad_equiv=search - 1)
    assert reasons(result) == ["budget_exhausted"]
    assert result.diagnostics["checks"] == []


def test_f6a_parity_with_both_options_unset() -> None:
    """Unset, a route is today's: no ``budget_equiv``; a budget never reached changes only that."""
    plain = comparable(surrogate_route())
    again = comparable(surrogate_route(only_stage=None, max_grad_equiv=None))
    assert plain == again
    assert "budget_equiv" not in plain["diagnostics"]
    roomy = comparable(surrogate_route(max_grad_equiv=10**9))
    budget = roomy["diagnostics"].pop("budget_equiv")
    assert budget["exhausted"] is False and budget["max_grad_equiv"] == 10**9
    assert roomy == plain


@pytest.mark.parametrize(
    "kwargs",
    [
        {"only_stage": "4"},
        {"only_stage": ""},
        {"max_grad_equiv": 0},
        {"max_grad_equiv": 1.5},
        {"max_grad_equiv": True},
    ],
)
def test_constructor_validation(kwargs: dict[str, Any]) -> None:
    """Each bad setting raises."""
    with pytest.raises(ValueError):
        UniversalTSRouter(cores=CoreTable.empty(), **kwargs)
