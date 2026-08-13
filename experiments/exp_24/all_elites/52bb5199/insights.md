# Factor `52bb5199` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b965ddc5`; explore=`b6f24fdf`; inspirations=`526c8d38`, `5468d356`

## Why this mutation
The existing signal suffered from high turnover and poor beta-neutral performance. I introduced an intraday overnight gap component and a liquidity-risk penalty (Amihud-based) to dampen signals in illiquid, high-noise regimes, while increasing the smoothing window to 120 days to reduce churn.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [policy_bias_optimization]

## Concrete changes from the parent
1. **Integrated an overnight gap component and an Amihud-based liquidity penalty to capture structural informational diffusion and filter ephemeral noise.** — Overnight gaps often contain unique information decoupled from intraday trends, and Amihud-based illiquidity filtering helps avoid trading in regimes where price moves are driven by transient liquidity gaps, improving robustness.
2. **Increased the smoothing EMA window from 60/120 to 120/180 bars and standardized the regime mask.** — Lower turnover (signal_turnover_ann > 50) was eroding fitness; increasing the persistence of the signal reduces the turnover regularizer penalty while stabilizing cross-sectional ranks.

