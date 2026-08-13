# Factor `a8d511ad` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a19a5c47`; explore=`d1bb097b`; inspirations=`1a3ad880`, `549f42c9`

## Why this mutation
I am combining the volatility-normalized momentum approach from Parent 1 with the liquidity-based abnormal turnover mechanism found in Parent 2 to capture both price trend and market microstructure anomalies. By integrating a multi-scale decay and a regime-aware filter, this strategy aims to improve signal stability and reduce the high turnover costs identified in the lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a dual-scale volatility-adjusted momentum signal with abnormal turnover to capture idiosyncratic liquidity anomalies.** — Combining abnormal turnover with beta-residualized momentum differentiates the strategy from pure price-momentum clones, improving style_max_corr and targeting idiosyncratic alpha.
2. **Replaced fixed-window decay with a hybrid persistence filter using weighted DECAYLINEAR (360/720) to enforce signal stability.** — Historical data shows that extended decay windows consistently reduce turnover costs while maintaining signal integrity at the cost of short-term sensitivity, which is suitable for T+1 execution.

