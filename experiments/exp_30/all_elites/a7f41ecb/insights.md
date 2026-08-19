# Factor `a7f41ecb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d70a220`; explore=`c175950c`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
The previous factor suffered from high turnover and noise due to direct residual-momentum signals. By incorporating Parkinson volatility for regime-based scaling and reducing the smoothing window, we stabilize the signal and improve execution efficiency.

## Insights used
- [turnover_optimization]
- [mechanism_design]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integrated Parkinson volatility (high/low range) as a conditioning term to down-weight noisy reversal signals during high-volatility regimes.** — High volatility often indicates unreliable price discovery; normalizing by range vol dampens signal strength during these periods to improve quality.
2. **Reduced signal smoothing window and switched to rank-based transformation.** — Decreasing the decay window improves signal recency and RankIC, while ranking before smoothing ensures a stable cross-sectional distribution, reducing sensitivity to outliers.

