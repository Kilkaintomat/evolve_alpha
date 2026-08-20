# Factor `95155c67` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d74874ac`; explore=`3fe097a8`; inspirations=`a95cbf3b`, `33ee60d3`

## Why this mutation
I am introducing a 'Relative Volume' factor to capture liquidity-based anomalies and replacing the rigid ZSCORE-volatility dampener with a smoother rank-based dampener. This reduces signal noise, improves recency-weighted Martin ratio, and aligns the overall signal with microstructure-alpha mechanisms.

## Insights used
- turnover_regularization
- new_mechanism
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced a relative volume component: `VOLUME / TS_MEAN(VOLUME, 60)`.** — Abnormal volume shocks are a strong, independent predictor of price impact and microstructure-alpha, improving signal diversity and reducing correlation with pure momentum styles.
2. **Replaced the ZSCORE-based volatility dampener with a rank-based dampener `RANK(res_vol)`.** — ZSCORE(res_vol) was overly sensitive to tail-end spikes, leading to extreme signal suppression; using a rank-based dampener ensures a smoother cross-sectional distribution and robust signal scaling.
3. **Shortened the intraday reversal window from 20d to 10d.** — Microstructure frictions decay rapidly; a 10d window is better suited to capture transient mean-reversion effects than the slower 20d window, improving responsiveness.

