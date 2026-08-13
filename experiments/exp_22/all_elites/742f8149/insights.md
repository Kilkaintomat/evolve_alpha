# Factor `742f8149` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`25844ca2`; explore=`e46a42f8`; inspirations=`6a1ce600`, `04eb3115`

## Why this mutation
The signal suffers from extreme turnover (102.8) and high rank autocorrelation, indicating a need for smoothing. I am introducing a DECAYLINEAR on the aggregate signal to enforce consistency and reducing the volatility lookback to capture regime shifts more dynamically, directly addressing the turnover and martin_recency issues.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][high]
- [policy_bias_optimization][neutral][low]

## Concrete changes from the parent
1. **Implemented a DECAYLINEAR smoothing wrapper on the final ranking to replace transient signal noise with trend-persistent ranks.** — High turnover and low martin_recency suggest the signal is too reactive; applying DECAYLINEAR forces a memory of past states, which should lower turnover and improve Sharpe/Martin metrics.
2. **Adjusted the Parkinson volatility lookback ratio from (20/126) to (10/60).** — Market conditions have shifted; shorter windows allow the Parkinson range to react faster to volatility spikes, preventing prolonged exposure to high-volatility, low-quality regimes.

