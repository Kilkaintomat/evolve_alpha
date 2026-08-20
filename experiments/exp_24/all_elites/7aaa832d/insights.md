# Factor `7aaa832d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b08b95a3`; explore=`0195e4f0`; inspirations=`d662eb15`, `58311449`

## Why this mutation
The mutation reduces signal turnover by doubling the smoothing window to 126 bars and refines risk-adjusted performance by tightening the vol-dampener clipping range. These adjustments directly target the high turnover penalty and poor Martin ratio observed in the parent, while preserving the proven beta-neutral liquidity-adjusted mechanism.

## Insights used
- [strategy_mutation][harmful][high]: The current signal turnover (46.8) is high relative to the autocorr (0.908), hurting fitness via the 0.0025 multiplier. Increase the EMA smoothing window from 63 to 126 to reduce churn.
- [threshold_tuning][fragile][medium]: The vol_dampener uses a clip(0, 5) on ZSCORE, which may be too loose for outlier suppression. Tightening to clip(0, 2) could improve the poor martin_recency (-0.516).

## Concrete changes from the parent
1. **Increased EMA smoothing window from 63 to 126 bars to reduce signal turnover.** — High turnover incurs a direct cost penalty; extending the low-pass EMA filter stabilizes the rank series, reducing churn and improving net fitness.
2. **Tightened vol-of-vol dampener ZSCORE clipping range from [0, 5] to [0, 2].** — A tighter bound suppresses extreme volatility outliers more aggressively, leading to a more consistent risk-adjusted return profile and better Martin ratio stability.

