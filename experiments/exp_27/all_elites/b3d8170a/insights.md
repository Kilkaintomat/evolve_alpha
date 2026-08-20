# Factor `b3d8170a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d5ba88f5`; explore=`6e4b446a`; inspirations=`6d8cf445`, `e66b5fdf`

## Why this mutation
I integrated a volume-price microstructure signal (VWAP pressure) with the overnight gap to capture both intraday liquidity imbalances and structural overnight mean reversion. The use of DECAYLINEAR on the combined signal provides a more robust decay profile than the previous EMA, addressing the high signal turnover while maintaining the beneficial informational edge identified in successful inspirations.

## Insights used
- The current factor (volatility-to-price ratio) is highly persistent (autocorr 0.995) and suffers from poor IC performance (-0.013). Replace this static volatility measure with a dynamic microstructure signal like Amihud or Corwin-Schultz.
- The factor relies solely on 'close' price. Incorporate volume-price interplay (e.g., VWAP pressure: close/vwap - 1) to capture liquidity-driven alpha rather than just realized price volatility.
- High turnover (88.7) is penalizing fitness relative to the autocorr-implied slow signal. Replace the 20-bar EMA with a decay-linear or adaptive filter to improve information retention.

## Concrete changes from the parent
1. **Replaced simple price-based volatility with a multi-factor microstructure signal combining VWAP pressure and overnight return gap.** — VWAP pressure (close/vwap - 1) captures institutional buying/selling pressure that is more predictive of short-term alpha than realized volatility, while the overnight gap captures structural mean-reversion inefficiencies.
2. **Switched from EMA(20) to DECAYLINEAR(60) for signal smoothing.** — DECAYLINEAR provides a more balanced decay profile that retains longer-term information while reducing the churn associated with simple exponential moving averages, directly addressing the turnover penalty issue.

