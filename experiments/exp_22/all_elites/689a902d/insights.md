# Factor `689a902d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1232d049`; explore=`adcfb21c`; inspirations=`b37f8fc3`, `d824a586`

## Why this mutation
The signal was improved by replacing the brittle and high-turnover USDRUB regime-flipper with a smoother trend anchor, and by incorporating a Parkinson-range volatility penalty to capture low-volatility anomalies and stabilize the rank-order. A longer decay window (252d) was introduced to replace the high-frequency components that were driving excessive annual turnover and degrading RankIC stability.

## Insights used
- Turnover is excessive (180.4, regularizer 0.451). High signal churn destroys fitness. Shift toward slower decay windows (e.g., 252d) to improve stability and lower the turnover penalty.
- Integrate a structural volatility component (e.g., Parkinson range: ln(high/low)^2) to exploit low-volatility anomalies, effectively replacing or merging with the current Amihud liquidity filter.
- The usd_regime multiplier causes extreme jumps in signal direction, leading to high rank autocorrelation (0.584) and volatility. Use a smoother regime filter, like an EMA of the FX trend.

## Concrete changes from the parent
1. **Replaced high-frequency USDRUB regime-flipping with a smoothed EMA-based trend anchor.** — Binary regime filters cause excessive signal turnover; smoothed trend anchors provide more consistent directional conviction without inducing rapid, noisy rank reversals.
2. **Incorporated a Parkinson range volatility component into the signal construction.** — Parkinson range (ln(high/low)^2) provides a robust, low-volatility anomaly proxy that complements liquidity-based filters and improves the risk-adjusted ranking.
3. **Increased decay windows to 252 days for residual momentum components.** — Longer decay windows naturally dampen high-frequency signal noise and churn, improving rank stability and reducing the turnover penalty which previously hindered performance.

