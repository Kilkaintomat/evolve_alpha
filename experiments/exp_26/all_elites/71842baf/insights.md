# Factor `71842baf` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`856b7297`; explore=`5da6211e`; inspirations=`5b023ca6`, `a76e32d1`

## Why this mutation
This mutation synthesizes volume-weighted momentum with cross-sectional liquidity and regime-based macro conditioning. By replacing the noisy USDRUB trend with macro-beta sensitivity and strengthening liquidity-adjusted momentum, we target the weaknesses identified in the current generation.

## Insights used
- [strategy_mutation][harmful][high]: The momentum signal is weak (RankIC 0.0044). The volume-weighted return calculation `ret * volume` is noisy. Replace with a liquidity-adjusted return via Amihud or direct turnover ratio normalization.
- [threshold_tuning][rigid][medium]: Signal turnover is excessive at 45.0 (target <20). The EMA span 10 and 20-day mean are too reactive. Increase smoothing spans to 40-60 bars to reduce turnover and churn.
- [strategy_mutation][harmful][medium]: The 5-day USDRUB pct_change rolling 20-day mean is too slow. Use a lead-lag interaction: multiply momentum by the signed daily USDRUB return if it aligns with the trend.

## Concrete changes from the parent
1. **Replaced noisy raw volume-weighted momentum with a liquidity-adjusted return metric using the 60-bar median turnover ratio.** — Standard return-volume products are prone to noise; normalizing by median turnover creates a more stable, liquidity-aware signal that reduces rank volatility and improves cross-sectional consistency.
2. **Increased signal smoothing spans from 10-20 bars to 40-60 bars and implemented a more robust regime-alignment mechanism.** — Longer smoothing windows directly combat high annual turnover (target <20x), improving the turnover regularizer. The regime-alignment logic now uses signed daily USDRUB moves to gate momentum, reducing noise from slow-moving macro trends.

