# Factor `eba808bb` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`328fe90e`; explore=`aca1bf4b`; inspirations=`3b15289a`, `b0df36cf`

## Why this mutation
The current signal suffers from high turnover and persistence issues due to the 60-bar rolling residual momentum. I am replacing the slow momentum filter with a combination of a fast 5-bar overnight-to-intraday reversal and a volatility-normalized liquidity filter to improve signal recency and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][harmful][high]
- [mechanism_design][neutral][medium]

## Concrete changes from the parent
1. **Replaced the slow 60-bar rolling residual momentum multiplier with a faster 5-bar overnight gap reversal and an intraday return reversal.** — The previous momentum signal created excessive persistence and high turnover; shifting to a faster mean-reversion mechanism targeting microstructure frictions should improve RankIC and reduce the turnover regularizer penalty.
2. **Refactored liquidity scaling from a noisy value-based ratio to a rank-based normalization using turnover.** — Simple value-based liquidity metrics are often prone to outliers; scaling the reversal signal by a rank-normalized turnover measure ensures more stable cross-sectional ordering and reduces the impact of illiquid, noisy names.

