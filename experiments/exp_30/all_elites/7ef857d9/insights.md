# Factor `7ef857d9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`82579af3`; explore=`2e3ab6af`; inspirations=`f409f5c4`, `0ab675f1`

## Why this mutation
I am combining the structure of price-gap momentum from Parent 1 with a liquidity-conditioned microstructure mechanism inspired by Parent 2's VWAP usage. By replacing the brittle 20-bar binary signal with a volatility-adjusted, volume-weighted momentum measure, I aim to lower turnover while capturing stock-specific alpha instead of market beta.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_bottleneck

## Concrete changes from the parent
1. **Replaced binary price-gap count with a continuous volume-weighted price momentum metric.** — Binary thresholds like GREATER(h-o) are brittle; replacing them with a continuous, volume-weighted signal (VWAP deviation from close) provides better ranking granularity and reduces the noise-induced turnover identified in the high factor_autocorr_raw.
2. **Introduced liquidity-adjusted residualization by normalizing price momentum against volume.** — Residualizing momentum by volume helps filter out low-conviction price moves, addressing the performance bottleneck where the original factor captured broad market beta instead of specific alpha.

