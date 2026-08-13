# Factor `1b78c5fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`2313b27b`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This factor refines the range-based mean reversion mechanism by incorporating VWAP-midpoint pressure as a proxy for intraday liquidity imbalances and replacing static smoothing with a decay-linear filter. These changes improve signal stability and drawdown consistency while maintaining alignment with the structural liquidity anomalies identified in the lineage.

## Insights used
- turnover_optimization
- new_mechanism
- risk_management

## Concrete changes from the parent
1. **Incorporated a VWAP-based intraday pressure term to capture liquidity imbalances relative to the price range midpoint.** — Standard range-based mean reversion often misses the sign of the intraday pressure; comparing VWAP to the range midpoint provides a cleaner signal of hidden institutional volume flow.
2. **Replaced SMA_CN with DECAYLINEAR for signal filtering to prioritize recent information while maintaining smoothness.** — DECAYLINEAR allows for more responsive signal updates than simple moving averages, improving the recency-weighted RankICIR while still keeping signal turnover within acceptable bounds.

