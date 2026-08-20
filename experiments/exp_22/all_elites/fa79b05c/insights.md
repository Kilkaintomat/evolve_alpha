# Factor `fa79b05c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`420f72f4`; explore=`63e56bc4`; inspirations=`cc7bf032`, `a71762e7`

## Why this mutation
I am combining the high-potential microstructure divergence signal (VWAP reversal) with a robust smoothing mechanism (EMA) to curb excessive turnover, addressing the core issue identified in the parent lineage. By additionally incorporating a 252-day trend filter, I enforce a directional bias that prevents the reversal mechanism from fighting strong macro trends, which should stabilize performance across market regimes.

## Insights used
- [strategy_mutation][harmful][high]: The current factor (low/close) is too volatile and churns excessively (turnover_ann=269.6). Use a time-series smoother like EMA or DECAYLINEAR to reduce signal noise and turnover.
- [strategy_mutation][beneficial][medium]: Incorporate volume-weighting. Use 'value' or 'volume' data to condition the 'low/close' ratio, focusing on liquidity-validated price movements to avoid trading at spurious price levels.
- [strategy_mutation][beneficial][medium]: Improve risk-adjusted performance by introducing a 'trend-filtered' component. Multiply the VWAP divergence by the sign of the 252-day trend to avoid counter-trending against long-term momentum.

## Concrete changes from the parent
1. **Integrated an EMA-based smoothing layer into the reversal signal to enforce signal persistence and reduce transaction-induced turnover.** — High churn in microstructure signals (like VWAP divergence) is detrimental when transaction costs are present; EMA smoothing forces the signal to capture persistent drift rather than daily noise.
2. **Conditioned the price divergence signal with volume-weighted participation (Value/Volume) and a long-term trend filter (252-day return sign).** — Validating microstructure anomalies against liquidity (Value) and macro-trend alignment (252-day trend) prevents the strategy from attempting mean-reversion against strong, ongoing market movements.

