# Factor `06f3b15a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f61b95f3`; explore=`48160e3e`; inspirations=`dfab20f2`, `9befcc03`

## Why this mutation
The prior parent had high turnover due to unweighted signal sums and inadequate smoothing. By integrating a decay-weighted combination and a rolling regression residual, we improve stationarity and stabilize signal churn, directly addressing the identified rigid/harmful patterns.

## Insights used
- [strategy_mutation][harmful][high]: The residual price component uses a cumulative sum of weighted returns, which can drift significantly. Replace cumulative residualization with a rolling regression residual for better stationarity.
- [strategy_mutation][fragile][high]: Current signal interaction uses unweighted ZSCORE sums, leading to excessive turnover (62.1). Introduce a decay-weighted combination or rank-based weighting to stabilize the signal.
- [threshold_tuning][rigid][medium]: The 10-period EMA for smoothing signal churn is inadequate given the 40-bar IC decay horizon. Increase the EMA window or use DECAYLINEAR for better persistence.

## Concrete changes from the parent
1. **Replaced cumulative residual return calculation with a rolling 252-window beta-neutral regression residual.** — Cumulative sums drift and cause non-stationarity in the signal. Rolling regression residuals ensure that the alpha component remains relative to the prevailing market beta, improving long-term signal quality.
2. **Implemented DECAYLINEAR (60-period) smoothing for the final composite signal.** — Increasing the smoothing window from 10 to 60 aids in reducing high-frequency noise and stabilizing rank ordering, which is essential to lowering signal turnover and improving RankICIR persistence.

