# Factor `60b7050f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`328fe90e`; explore=`d5f09d3b`; inspirations=`3b15289a`, `aca1bf4b`

## Why this mutation
This mutation preserves the stable idiosyncratic beta-neutral core of Parent 1 while integrating a Parkinson-volatility normalization mechanism, inspired by the desire to curb turnover and enhance risk-adjusted returns by filtering out lottery-like, high-volatility stocks. By combining idiosyncratic residual returns with a volatility-weighted microstructure pressure signal, we aim to improve signal persistence and reduce the heavy turnover penalty observed in parent signals.

## Insights used
- [turnover_optimization]
- [signal_decomposition]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated Parkinson volatility (High/Low range) as a conditioning factor to dampen signals in high-volatility regimes.** — High volatility often leads to noisy, unreliable signals. By dividing the signal by the trailing Parkinson range, we effectively penalize lottery-like stocks and prioritize more stable, predictable idiosyncratic alpha, which should improve the martin_recency metric.
2. **Replaced simple 60-bar DECAYLINEAR with a more robust conditional smoothing approach.** — The previous signal turnover was excessively high (102.2). By conditioning the alpha on a liquidity-weighted Parkinson range, we reduce the sensitivity to transient price gaps, leading to a more persistent and lower-turnover ranking.

