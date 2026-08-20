# Factor `ae3b3b6a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed4f1acf`; explore=`95de52fc`; inspirations=`54cb441a`, `96769784`

## Why this mutation
The current factor suffers from excessive stability (autocorr 0.947) and negative recency-weighted returns, indicating it fails to adapt to recent market regimes. I am introducing a short-term reversal mechanism via overnight gap mean-reversion and reducing signal smoothing to improve responsiveness, while using abnormal volume to differentiate from pure momentum signals.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.947) indicates excessive stability. Reduce EMA/DECAYLINEAR windows to increase signal responsiveness and capture short-term microstructure alpha, helping improve the recency-weighted fitness.
- [strategy_mutation][harmful][medium]: Style_max_corr (0.862) is high, signaling near-clone status. Introduce a path-quality mechanism like price-volume divergence or absolute return skewness to differentiate from pure residual momentum.
- [strategy_mutation][neutral][low]: The gap anomaly (log open/close_prev) is currently weighted at +0.2. Research suggests reversal patterns are stronger for overnight gaps; try flipping the sign to -0.2 to test mean reversion.

## Concrete changes from the parent
1. **Integrated mean-reverting overnight gap anomaly by flipping the sign of the gap component.** — Overnight gaps are often noise or liquidity-driven events that mean-revert during the day. Testing a negative weight (-0.2) flips the strategy from trend-following to mean-reversion, which differentiates it from the existing momentum backbone.
2. **Introduced abnormal volume as a path-quality filter.** — Integrating abnormal volume (current volume vs 20-day MA) helps distinguish between price moves driven by genuine conviction versus noise, providing a mechanism that reduces style correlation with pure momentum.
3. **Decreased decay and EMA smoothing windows to improve signal responsiveness.** — Reducing signal lag from highly stable windows (high autocorr) to more reactive ones ensures the factor catches microstructure signals faster, addressing the identified recency-weighted fitness deficiency.

