# Factor `1740f283` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6c934ec5`; explore=`f33cc73f`; inspirations=`1870ab1e`, `eb622c68`

## Why this mutation
I am introducing a macro-regime interaction term (USDRUB trend) to capture conditional risk-premia, satisfying the expansion insight while leveraging the stable historical performance of the Parent 2 mechanism. I am also increasing the smoothing windows to lower the signal turnover and improve the turnover-regularized fitness.

## Insights used
- strategy_mutation: High turnover (111.4) penalizes fitness; the current ensemble is too sensitive to short-term fluctuations. Increase EMA/window lengths in the components to stabilize rankings and reduce turnover.
- alpha_factor_expansion: The model lacks macro-regime interaction. Introduce a term interacting market return with USDRUB or Brent trends to capture conditional risk-premia, improving the IC beyond simple momentum.

## Concrete changes from the parent
1. **Introduced a USDRUB-trend macro interaction term to the signal ensemble.** — Adding macro context helps isolate regime-dependent alpha, reducing reliance on pure momentum and improving IC by capturing conditional risk premia.
2. **Lengthened EMA windows for volume and momentum components from 5-126 days to a uniform 126-252 days.** — Increasing smoothing windows reduces signal churn (turnover), which directly mitigates the high turnover penalty and improves the net fitness.

