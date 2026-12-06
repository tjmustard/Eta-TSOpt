**Decision.** After each relaxation, the prober makes one extra `Objective.at(result.x)` call to get the Cartesian gradient vector. The call is booked to that task; x0's re-evaluation goes to `x0_grad_calls`.
- Relaxed: `n_grad_calls = x0_grad_calls + Σ task.n_grad_calls`, where a task's count is its relaxation's calls + 1 and `x0_grad_calls` is the pre-relax calls + 1.
- Rigid: exactly 2N + 1.

**Why.** `MinimizeResult` has no gradient vector, and the minimiser may not change. A capturing objective would be fragile: the minimiser evaluates rejected trial points, and its result is the last good point. Re-evaluation is deterministic, and v0.9.0's per-task critical path needs exact counts.

**Alternatives.** Wrap the objective to capture the last good gradient; change `GeodesicMinimizer` (out of scope).

Source: mission release-0.3.0 §5.3, §2.3 F5.
