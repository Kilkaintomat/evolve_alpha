# Factor `2c5512ac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d887e8f7`; explore=`3c95b23f`; inspirations=`1701fb4e`, `88b7a847`

## Why this mutation
The signal turnover was excessively high due to the 25-day decay window. I increased the decay window and implemented a more robust volatility-scaling mechanism to dampen high-risk regimes, directly addressing the turnover penalty and drawdown issues observed in parent performance.

## Insights used
- strategy_mutation [beneficial] [high]: Current signal turnover (182.4) is very high, leading to a large turnover penalty. Increase the DECAYLINEAR window from 25 to 60+ to favor lower-frequency, more stable signals.
- strategy_mutation [fragile] [high]: The Martin ratio (-2.2) is negative, indicating drawdown issues. Introduce a volatility-scaling term using a longer-window realized vol (e.g., TS_STD(ret, 252)) to dampen exposure during high-volatility regimes.

## Concrete changes from the parent
1. **Increased signal smoothing window from 25 to 80 days and introduced a realized volatility dampener.** — Extending the decay window directly addresses the excessive turnover penalty inherent in short-window microstructure signals. Adding a TS_STD(ret, 252) dampener provides a structural guard against tail-risk volatility, improving the factor's drawdown profile and consistency.

