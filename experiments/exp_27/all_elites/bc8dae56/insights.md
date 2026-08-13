# Factor `bc8dae56` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e8386fe8`; explore=`8686e5da`; inspirations=`81ec65e2`, `b56c414b`

## Why this mutation
The previous mechanism suffered from extreme rigidity and excessive smoothing, leading to stale information and high turnover penalties. This version replaces the brittle USDRUB modulation and additive Z-scores with a dynamic, non-linear interaction between cross-sectional liquidity shocks and intraday price dynamics, using rank-based normalization to ensure robustness across volatility regimes.

## Insights used
- turnover_optimization
- alpha_interaction
- microstructure_mechanism

## Concrete changes from the parent
1. **Implemented a rank-based liquidity shock mechanism that captures the cross-sectional correlation between volume and market-wide liquidity, replacing static Amihud proxies.** — Static liquidity metrics like Amihud often fail during market-wide shocks; normalizing by rank within the cross-section makes the signal relative to the current market environment, increasing robustness.
2. **Introduced a non-linear interaction between intraday drift and overnight gaps using signed power transformations.** — Additive models lose the interaction between gap-reversion and drift-persistence; signed power preserves the directionality while emphasizing the tail outcomes that drive alpha.
3. **Reduced EMA smoothing window from 40 to 15 bars and implemented a rank-normalized aggregation.** — Decreasing the window improves the information decay horizon (currently too stale) and aligns the signal speed with typical microstructure anomaly persistence.

