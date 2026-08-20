# Factor `34f2f90e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b347467f`; explore=`b97ea609`; inspirations=`407b1085`, `e69fe96e`

## Why this mutation
The factor currently suffers from excessive signal autocorrelation (0.975) and low recent-recency Martin performance (-3.578). This mutation introduces a decay-weighted volatility-adjusted trend mechanism and optimizes the composite weights to better penalize speculative lottery stocks, aiming to boost both responsiveness and regime consistency.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation is 0.975 (too high/slow). The EMA(raw_signal, 8) smoothing is too aggressive, suppressing signal agility. Reduce smoothing window to improve responsiveness and lower turnover penalty.
- [policy_bias_optimization][beneficial][medium]: Lottery penalty (TS_MAX(daily_ret, 5)) is currently weighted with -0.3. Increasing this negative weight can further penalize high-vol junk, effectively filtering stocks prone to underperformance.
- [strategy_mutation][beneficial][high]: The Martin ratio is low (-3.578). This indicates poor performance in recent half-year blocks. Introduce a decay-weighted performance component to prioritize regime-consistent signals over historically consistent ones.

## Concrete changes from the parent
1. **Reduced the final EMA smoothing window from 8 to 5 to increase signal agility and responsiveness to regime shifts.** — High signal autocorrelation (0.975) indicates a sluggish response. Reducing the EMA window allows the factor to catch regime changes faster, which is key to improving the Martin ratio and reducing drawdown duration.
2. **Increased the negative weighting of the lottery penalty (TS_MAX(daily_ret, 5)) from -0.3 to -0.45.** — Speculative junk stocks with extreme daily returns often underperform on a beta-residual basis. A stronger penalty on these names improves the selection quality of the long-only book.
3. **Incorporated a decay-weighted performance factor by normalizing the residual trend with a 126-day EMA mean.** — By incorporating a longer-term memory of recent price quality, we bias the signal towards stocks that have shown consistent regime-appropriate performance, helping improve the Martin Recency metric.

