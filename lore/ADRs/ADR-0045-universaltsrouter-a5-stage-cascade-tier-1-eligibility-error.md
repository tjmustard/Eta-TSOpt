**Decision: the UniversalTSRouter A5 cascade.**
- **The stages,** each run at most once: `1` (eligible template) → `2:projected` (after a Tier 1 failure with a projection) → `1.5` (R+P) → `2:direct` (caller actives, or the R/P diff bonds after a seed stop; skipped if `2:projected` ran) → `3` (Lanczos, always from the caller's `molecule`).
- **Tier 1 eligibility** (F1):
  - a match that is not truncated (maxMatches 10000);
  - a per-fragment fit RMSD ≤ 0.5 Å (a stated rule);
  - the template's active bonds equal the R/P diff's forming ∪ breaking, or the caller's bond actives.

  Candidates are ordered by `(fit_rmsd, template_id)`.
- **Errors** (F3): bad input raises `ValueError` before any calculator call (the R/P diff is computed up front). After the first call, a `TSOptError` or `ValueError` inside a stage is caught, recorded as `exception:<Class>`, and escalated. Any other exception type propagates.
- **Counts** (F15): exact, through a counting proxy around the caller's calculator. Non-serial prober executors are refused. `max_grad_calls` is an optional budget, checked between stages.
- **CLI conventions** (F17): exit 0 when converged and (verified or `--no-irc`), 1 otherwise, 2 on bad arguments; strict JSON with NaN → null; a fresh `--out`.
- **eta reach** (F16): through eta's scalar `options` sketch, only Tier 1 and Tier 3 are reachable; the field mapping is eta's adapter.

**Source:** mission release-0.6.0 §5.6, §5.9.
