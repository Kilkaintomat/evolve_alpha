# Factor `efbd2b05` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b03fa05`; explore=`7fda4e78`; inspirations=`48bf0958`, `e6e93165`

## Why this mutation
The prior strategy suffered from excessive turnover due to short EMA smoothing and overly restrictive regime gates. I replaced the binary breadth gate with a continuous trend-strength score, extended the EMA smoothing to balance responsiveness with turnover, and normalized the Parkinson volatility dampener to ensure cross-sectional stability.

## Insights used
- strategy_mutation [harmful] [high]: Turnover is excessive (signal_turnover_ann=114). The EMA(3) smoothing in step 7 causes high churn. Mutate to a longer window or replace with a smoother decay function to reduce penalty.
- strategy_mutation [beneficial] [medium]: The breadth_filter (TS_SUM(SIGN(ret), 20)) is binary and noisy. Replacing this with a continuous look-back trend score may improve RankICIR (0.079), which is currently quite low.
- strategy_mutation [fragile] [low]: Volatility dampener (parkinson) is using absolute levels. Normalize this by its own trailing 252-day mean to ensure cross-sectional ranking remains stable across different volatility regimes.

## Concrete changes from the parent
1. **Replaced binary breadth filter with a continuous trend-strength score calculated using a rolling ZSCORE of returns.** — Binary filters like TS_SUM(SIGN(ret)) introduce abrupt signal flipping; a continuous ZSCORE of cumulative returns provides a smoother regime switch, preserving signal continuity and reducing turnover.
2. **Increased signal smoothing window from EMA(3) to EMA(20) and normalized the Parkinson volatility dampener by its 252-day rolling mean.** — Longer smoothing windows directly address high signal churn, while normalizing the volatility dampener ensures it adapts to asset-specific regime changes rather than relying on absolute levels that may drift over time.

