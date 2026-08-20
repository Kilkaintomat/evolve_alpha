# Factor `275ce19e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`33ee60d3`; explore=`fb0db57f`; inspirations=`92c58a5c`, `412d13d1`

## Why this mutation
This mutation targets the high turnover and low RankIC identified in the parent metrics by replacing the static Amihud ranking with a dynamic abnormal liquidity shock and introducing volume concentration to capture intense institutional flow. Volatility dampening is updated with a shorter 63-day window to remain responsive to market shifts while smoothing extreme outliers.

## Insights used
- [strategy_mutation] (beneficial) (high)
- [parameter_tuning] (beneficial) (medium)
- [feature_engineering] (beneficial) (high)

## Concrete changes from the parent
1. **Implemented abnormal liquidity shock and volume concentration.** — Replacing static ranking with relative deviations from rolling means allows the factor to capture idiosyncratic shifts in liquidity and institutional intensity, which is essential for consistent cross-sectional alpha.
2. **Reduced volatility dampener lookback window.** — Lowering the window from 252 to 63 days ensures risk adjustment is reactive to current market regimes rather than historical averages, preventing the model from ignoring recent volatility spikes.

