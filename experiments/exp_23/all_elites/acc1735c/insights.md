# Factor `acc1735c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44bc2643`; explore=`6b9a7402`; inspirations=`b9d5d384`, `3c1f2175`

## Why this mutation
The factor utilizes a combination of slow-decay momentum and mean-reversion, while introducing a new regime-switching macro-conditioner based on Brent/USDRUB to differentiate from momentum-only signals. Turnover is reduced by replacing rapid EMAs with a 120-bar decay linear window, directly addressing the turnover regularizer penalty.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-window momentum EMAs with 120-bar DECAYLINEAR smoothing.** — This increases signal persistence, reducing yearly turnover churn and the associated regularizer penalty, as documented in the turnover_optimization insight.
2. **Integrated an expanded macro-filter incorporating Brent oil returns alongside USDRUB volatility.** — MOEX exhibits high commodity cycle sensitivity; using both FX and oil shocks provides a more robust regime-adjustment than FX alone, as suggested by the strategy_mutation insight.
3. **Implemented a non-linear Amihud liquidity filter with a smoothed sigmoid transition.** — The previous threshold was too aggressive, limiting coverage; a smoother transition ensures high-quality execution without sacrificing universe breadth, improving signal consistency.

