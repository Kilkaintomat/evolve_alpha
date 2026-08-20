# Factor `43eec3b7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5b023ca6`; explore=`5da6211e`; inspirations=`d72c9034`, `856b7297`

## Why this mutation
I integrated microstructure-based liquidity controls (Amihud) to replace noisy volume-weighted returns, addressing the high signal turnover and poor IC. By incorporating a volatility-adjusted momentum mechanism and smoothing the signal to a 60-day horizon, I aim to improve recency-weighted consistency and reduce transaction cost impact on the beta-neutral book.

## Insights used
- strategy_mutation: The momentum signal is weak (RankIC 0.0044). The volume-weighted return calculation `ret * volume` is noisy. Replace with a liquidity-adjusted return via Amihud or direct turnover ratio normalization.
- threshold_tuning: Signal turnover is excessive at 45.0 (target <20). The EMA span 10 and 20-day mean are too reactive. Increase smoothing spans to 40-60 bars to reduce turnover and churn.
- mechanism_innovation: The factor relies on simple returns and correlations. Incorporate Amihud liquidity or Corwin-Schultz spread to capture microstructure frictions, which are currently underexploited in the current setup.

## Concrete changes from the parent
1. **Replaced volume-weighted price momentum with liquidity-adjusted idiosyncratic returns using Amihud illiquidity as a weighting factor.** — Simple volume-weighting creates noise when volume is transient; Amihud illiquidity better captures the cost of moving price, providing a more robust alpha signal that resists noise-driven turnover.
2. **Increased smoothing horizon from 10/20 bars to 60 bars using DECAYLINEAR to enforce long-term persistence.** — Excessive churn is the primary drag on the beta-neutral book fitness; longer-term decay smoothing forces the factor to capture structural trends rather than daily noise, directly lowering turnover costs.

