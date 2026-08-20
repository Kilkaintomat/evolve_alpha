# Factor `b3455528` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`328fe90e`; explore=`aca1bf4b`; inspirations=`3b15289a`, `afe9f202`

## Why this mutation
I am replacing the brittle, high-autocorrelation residual momentum component with a more robust, liquidity-sensitive volatility-adjusted reversal mechanism. By incorporating a Parkinson range volatility filter and shifting to a faster decay horizon, I expect to reduce the turnover penalty and improve the signal's ability to capture intraday microstructure frictions.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_design

## Concrete changes from the parent
1. **Replaced slow residual momentum with a volatility-adjusted microstructure reversal signal; specifically introduced Parkinson range volatility as a denominator to dampen noisy signals in volatile regimes.** — High autocorrelation and turnover were eroding performance in previous iterations; normalizing by volatility rather than residual momentum persistence helps focus on genuine microstructure anomalies while naturally limiting signal churn.
2. **Shortened the DECAYLINEAR smoothing window from 60 to 10 bars and replaced complex product interactions with simpler additive components.** — Shortening the decay horizon aligns the signal with intraday alpha decay, and simplifying interactions reduces sensitivity to outliers in liquidity and residual return metrics, leading to more robust cross-sectional rankings.

