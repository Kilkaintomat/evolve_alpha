# Factor `4365d8a0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`def4d358`; explore=`1749b4cc`; inspirations=`e90ddb9b`, `fcaca789`

## Why this mutation
The current signal suffers from high turnover and noise, so I introduced a volatility-adjusted overnight gap mechanism coupled with a stronger smoothing function. By normalizing the gap against the average daily range and conditioning it on market returns, we capture regime-dependent microstructure anomalies while significantly reducing signal churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][high]
- [microstructure_logic][rigid][medium]

## Concrete changes from the parent
1. **Implemented volatility-adjusted overnight gap normalization; divided the gap by the rolling 20-day average of (high-low)/close.** — Normalizing the gap against a rolling volatility measure ensures that the signal scale remains consistent regardless of the market environment, preventing extreme outliers that previously dominated the ranking.
2. **Added market-return conditioning to the gap signal; specifically incorporated mkt_ret to identify regime-dependent mean reversion.** — Conditioning on market-wide conditions helps distinguish between idiosyncratic company news and systemic moves, allowing the factor to better identify stocks that diverge from the market trend.
3. **Increased signal smoothing from EMA(21) to DECAYLINEAR(..., 60); extended the window significantly.** — A longer, non-uniform window like DECAYLINEAR reduces signal turnover by prioritizing recent data while maintaining a stable persistent signal, which is critical for surviving the T+1 execution lag and reducing turnover regularizer impact.

