# Factor `e79945e3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b0fa8e9e`; explore=`7d0676b5`; inspirations=`1ff34a7a`, `7d879a52`

## Why this mutation
The existing signal suffered from high turnover and noise-based daily signals. I replaced the fragile overnight gap reversal with a robust multi-factor signal incorporating Parkinson volatility for range-based microstructure, abnormal volume for liquidity identification, and institutional flow correlation, smoothed over a 90-day horizon to reduce churn.

## Insights used
- The current factor is a standard RSI (momentum/reversal hybrid). With style_max_corr 0.868, it is a near-clone of existing momentum factors. Replace the mechanism with price-volume interplay or path quality metrics.
- High turnover (114.4) leads to high costs and low fitness. Factor_autocorr_raw is only 0.815. Use longer windows or EMA decay to slow down signal churn and reduce the turnover regularizer.
- The 6-bar window is too short, causing high noise and turnover. Extend the rolling SMA_CN windows to 20-60 bars to capture more persistent structural anomalies.

## Concrete changes from the parent
1. **Replaced short-term close-to-close reversal with a composite institutional flow and microstructure signal.** — Simple momentum/reversal is saturated; adding flow-volume correlation and Parkinson volatility captures institutional participation and noise better, diversifying the signal mechanism.
2. **Increased signal decay horizon from 6 bars to 90 bars.** — Longer decay horizons reduce signal churn and associated turnover costs, directly addressing the turnover regularizer and index autocorrelation issues.

