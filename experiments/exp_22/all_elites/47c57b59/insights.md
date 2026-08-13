# Factor `47c57b59` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3b654bd`; explore=`c1e1f625`; inspirations=`ccd713a0`, `55e4bfdf`

## Why this mutation
This factor departs from simple price-level momentum by combining relative price positioning (within the range) with liquidity-weighted volatility, addressing the high turnover and style-crowding of simple momentum models. By using a range-normalized price position and smoothing it with an EMA, we reduce turnover costs while maintaining sensitivity to microstructure dynamics.

## Insights used
- Introduce intraday microstructure features like VWAP vs Close deviations or high-low range volatility (Parkinson) to replace simple price-change signals, aiming to lower style_max_corr and improve RankIC.
- The high turnover (signal_turnover_ann=64.5) penalizes fitness unnecessarily. Incorporate a time-series decay (e.g., EMA) on the factor ranking to smooth transitions and reduce turnover regularization costs.
- The factor is a standard TS_RANK(close, 30), which is a saturated momentum/reversal clone (style_max_corr 0.927). Change the mechanism to price-volume interplay or liquidity-based anomalies to exit the overcrowded momentum family.

## Concrete changes from the parent
1. **Implemented a range-normalized price indicator combined with liquidity-adjusted volume flow.** — Moving away from simple price-differences to range-based metrics (Close relative to High-Low range) captures mean-reversion behavior within a channel, which is less style-crowded than linear momentum.
2. **Applied an EMA decay to the final signal calculation.** — This smooths the factor ranking over time, directly addressing the high turnover regularizer penalty by reducing daily churn without requiring a long-term lookback window.

