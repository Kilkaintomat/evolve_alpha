# Factor `f19682ae` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`28307bdb`; explore=`5a23bfa9`; inspirations=`a03c43d7`, `f45918e1`

## Why this mutation
This mutation improves Martin_recency and turnover efficiency by replacing linear vol-gates with a cross-sectional volatility-quantile normalization and introducing a sector-neutral idiosyncratic momentum component to reduce style clustering.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_improvement][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced static volatility scaling with a cross-sectional percentile normalization to make the volatility gate adaptive to market-wide regimes.** — Static thresholds or fixed-value scaling often lead to gate-freeze or over-sensitivity; by using cross-sectional percentiles, the signal maintains consistent distribution across varying market volatility regimes.
2. **Introduced an idiosyncratic residual momentum calculation by subtracting the market beta before applying a decay function.** — Separating specific stock performance from broad market beta filters out index-level noise, directly targeting the residual returns that drive the beta-neutral fitness metric.

