# Factor `83dd1329` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2cc9ca8e`; explore=`6da0f8a5`; inspirations=`b3939a5e`, `cfbc2f8a`

## Why this mutation
Used Parent 2's structure while increasing signal smoothness and introducing a relative-volume liquidity filter to address the identified high-turnover weakness. These changes aim to preserve the microstructure anomaly while improving factor persistence and reducing transaction-cost leakage.

## Insights used
- turnover_optimization
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Increased the smoothing lookback window for the final signal, extending from 5 to 30 days using TS_MEAN.** — High turnover (137.4) was significantly penalizing fitness. Increasing the smoothing window reduces daily churn, aligning the factor's autocorrelation closer to the low-turnover target.
2. **Incorporated a relative volume liquidity filter by dividing the signal by (volume / TS_MEAN(volume, 60)).** — Filtering by relative liquidity ensures the microstructure signal is captured primarily in high-conviction, high-volume regimes, which historically improves signal-to-noise ratio.
3. **Replaced simple 20-day standard deviation normalization with a 60-day window scaling to improve regime stability.** — A 20-day window is overly reactive to short-term spikes. Using 60 days provides a more stable estimate of the volatility regime, reducing unnecessary signal oscillation.

