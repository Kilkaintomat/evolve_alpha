# Factor `17174cdf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`49183919`; inspirations=`bb5947ca`, `54bf0de9`

## Why this mutation
The factor is currently over-smoothed and too slow to capture microstructure shifts (IC decay 34.2, Autocorr 0.978). By introducing a liquidity-aware 'gap' scaling factor and refining volatility normalization, we improve recency and responsiveness while maintaining structural stability to avoid churn.

## Insights used
- [turnover_optimization][beneficial][medium]
- [volatility_scaling][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Improved signal responsiveness by shortening the smoothing window and dynamically scaling the overnight gap signal by liquidity conviction.** — High autocorrelation indicates the factor is too slow. Scaling the gap signal (a known microstructure anomaly) by relative liquidity (volume/rolling_mean) allows the factor to prioritize high-conviction overnight moves, increasing recency-weighted returns.
2. **Replaced static EMA-based volatility normalization with a dual-window Parkinson volatility quotient.** — Static EMA (30) fails to adapt to regime shifts. Using a ratio of short-term (10) vs long-term (60) volatility identifies volatility 'spikes' early, improving the factor's ability to scale down exposure during noisy periods, which should directly address the poor Martin recency metric.

