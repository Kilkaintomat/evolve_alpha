# Factor `61076f89` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`01b29d01`; explore=`5bfdf648`; inspirations=`a85a3af2`, `fbbe88a5`

## Why this mutation
I am combining the short-term mean reversion logic from the first parent with an intraday liquidity-based price-volume interaction mechanism, replacing the high-turnover range-based metrics that have been identified as harmful. This shift targets microstructure frictions (Amihud-like behavior) while increasing signal stability via ZSCORE normalization to improve the fitness core and reduce the turnover penalty.

## Insights used
- mechanism_design
- strategy_mutation
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replaced high-turnover range-based indicators with a volume-weighted price deviation metric (log of VWAP relative to close), normalized using ZSCORE to enforce stable cross-sectional distributions.** — The original range-based indicators exhibited excessive turnover and high correlation with common momentum families. Moving to a VWAP-relative metric captures microstructure inefficiencies related to execution pressure, while ZSCORE ensures the factor maintains a consistent distribution, reducing the turnover regularizer impact.
2. **Introduced an interaction between daily returns and turnover ratio to identify liquidity-driven reversal anomalies.** — Historical performance showed that price-volume interactions (Amihud-style) often provide better signal persistence than raw price ranges. By multiplying return direction with turnover, we create a liquidity-risk-aware reversal signal that is distinct from simple momentum.

