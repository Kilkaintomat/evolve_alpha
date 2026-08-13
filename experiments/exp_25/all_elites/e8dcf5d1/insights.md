# Factor `e8dcf5d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`67fb8e92`; inspirations=`4fa38f87`, `ac5efc83`

## Why this mutation
I am introducing a dual-horizon mechanism to capture both short-term microstructure reversals and long-term liquidity trends, addressing the turnover inefficiency while preserving the lead-lag predictive power. By replacing the single 60-day decay with a weighted combination of a short 5-day and a long 60-day decay, the factor will naturally adapt to transient liquidity shocks without sacrificing its structural trend-following edge.

## Insights used
- strategy_mutation
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Implemented a dual-horizon signal decay mechanism (5-bar fast alpha, 60-bar slow trend) instead of a single 60-bar decay.** — High turnover (37.8) is primarily driven by the single-horizon smoothing being too slow for immediate microstructure reversals yet potentially too fast for stable trend capture. The dual-horizon approach allows the factor to react to transient VWAP-price divergence while retaining the long-term persistence that stabilizes the turnover regularizer.
2. **Incorporated abnormal volume as an intensity filter for the VWAP-price pressure signal.** — VWAP-price divergence is more predictive when supported by volume. Normalizing the current volume relative to a 60-bar moving average adds an 'intensity' dimension to the signal, filtering out noisy price deviations that lack trading volume support.

