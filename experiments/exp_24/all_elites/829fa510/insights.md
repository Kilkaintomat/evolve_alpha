# Factor `829fa510` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`b63cacf7`; explore=`1c0b1545`; inspirations=`6c99b1f0`, `33e19dc7`

## Why this mutation
I am combining the microstructure insights from the high-performing parent with a new overnight/intraday return decomposition to break the current cycle of slow, high-autocorrelation signals. The goal is to improve market-neutrality (b2_sharpe) by removing beta exposure and reducing signal rigidity through more responsive intraday-sensitive components.

## Insights used
- turnover_optimization
- mechanism_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Integration of an overnight gap return component (previous close / open - 1) weighted by the sign of the daily return.** — Overnight/intraday return signatures provide independent alpha compared to pure liquidity metrics. This adds a structural anomaly (gap processing) that is less crowded than standard momentum.
2. **Market neutralization via REGBETA(..., 60) to explicitly residualize the factor signal.** — The previous factor had poor beta-neutral performance. Residualizing against the market return directly addresses the b2_sharpe deficit observed in the parent.
3. **Volatility-adjusted spread proxy using Parkinson range volatility instead of simple H/L ratio.** — Parkinson volatility captures intraday risk more accurately than a simple High/Low ratio, leading to a higher information-to-noise ratio and better tail performance.

