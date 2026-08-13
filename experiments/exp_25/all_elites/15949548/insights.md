# Factor `15949548` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8858b30`; explore=`164def90`; inspirations=`72be62d8`, `cb81f7a3`

## Why this mutation
To address the high turnover and near-zero RankIC, I am replacing the noisy Brent oil macro-interaction with a robust cross-sectional volume-price divergence mechanism. This approach captures microstructure frictions and microstructure-induced alpha, which historically improves RankICIR while maintaining a low-churn profile.

## Insights used
- strategy_mutation [beneficial] [high]: Add cross-sectional volume-price correlation logic (e.g., CORR(ret, volume, 20)) to exploit microstructure frictions, as current residual-momentum mechanism underperforms.
- strategy_mutation [harmful] [high]: Current signal turnover is 26.9, far exceeding the 10x target for slow signals. Reduce the DECAYLINEAR smoothing window to speed up signal responsiveness and reduce autocorrelation.
- feature_engineering [harmful] [high]: The Brent oil interaction (residual_ret * oil_trend) is likely too noisy. Replace oil_trend with a more stable, cross-sectional measure like Amihud liquidity or volatility metrics.

## Concrete changes from the parent
1. **Replaced the volatile oil-trend macro-factor with a cross-sectional volume-price correlation feature.** — Volume-price correlation (e.g., CORR(ret, volume, 20)) captures local microstructure frictions and price-discovery imbalances, which are significantly more robust than noisy commodity macro-trends for stock-specific alpha.
2. **Adjusted the signal smoothing mechanism by shortening the DECAYLINEAR window from 126 to 60 days.** — Shortening the window improves the responsiveness of the alpha factor to local price dynamics, helping to reduce the raw autocorrelation and annual turnover while maintaining a smooth enough profile to avoid excessive transaction costs.
3. **Switched from RANK to SCALE for signal normalization.** — SCALE preserves relative signal magnitude across the cross-section rather than flattening it to uniform intervals, allowing stronger alpha signals to have higher weights in the selection pool.

