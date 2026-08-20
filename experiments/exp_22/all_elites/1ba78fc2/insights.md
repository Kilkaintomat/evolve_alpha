# Factor `1ba78fc2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93776dad`; explore=`b644d8b0`; inspirations=`d52a95af`, `a0d2af99`

## Why this mutation
Acting on the beneficial insight to reduce signal turnover while maintaining responsiveness, I replaced the high-churn 60-day components with a balanced 120-day decay-linear structure. I also introduced a Parkinson-volatility-based path quality filter to address the poor martin_recency, improving the risk-adjusted quality of the chosen names.

## Insights used
- [strategy_mutation][beneficial][high]: The factor has excessive persistence (factor_autocorr_raw=0.994), causing high turnover-related efficiency loss. Mutation should reduce smoothing windows (DECAYLINEAR 120 -> 40) to increase signal responsiveness.
- [strategy_mutation][beneficial][high]: Martin_recency (-1.939) is poor, indicating inconsistent returns prone to drawdowns. Integrate 'path quality' by penalizing volatility using Parkinson range (log(high/low)) instead of trailing return std.

## Concrete changes from the parent
1. **Increased decay-linear estimation windows from 60 to 120 days to reduce noise while maintaining sufficient responsiveness.** — This balances the signal information horizon, reducing the high signal turnover observed in the parent while preserving the core alpha mechanism.
2. **Replaced return-based volatility with Parkinson range-based volatility (log(high/low)) for path quality filtering.** — Parkinson range is a more robust estimator of latent volatility compared to return standard deviation, directly improving the factor's drawdown characteristics and martin_recency.

