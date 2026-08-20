# Factor `ac94d627` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d01b05a3`; explore=`653ae519`; inspirations=`05fdec37`, `cf7d3d3f`

## Why this mutation
The existing strategy suffers from extreme signal turnover (134.6) and high style correlation. I am introducing a liquidity-adjusted cross-sectional filter and reducing the momentum decay window to improve signal persistence and reduce turnover, while adding a gap-based component to diversify the anomaly source.

## Insights used
- [turnover_optimization]
- [mechanism_innovation]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Reduced the momentum decay window and introduced a liquidity-based filter.** — Shortening the decay window from 252 to 120 bars balances persistence with responsiveness, while the liquidity filter (using Amihud measure) prioritizes stable stocks to reduce turnover and transaction costs.
2. **Added an overnight gap component (open/close ratio).** — The gap component captures market-open inefficiencies uncorrelated with 60-day residual momentum, diversifying the alpha mechanism and improving signal robustness.
3. **Implemented rank-based macro regime adjustment.** — Replacing the additive multiplier with a rank-based normalization prevents extreme volatility in macro inputs from distorting the cross-sectional signals.

