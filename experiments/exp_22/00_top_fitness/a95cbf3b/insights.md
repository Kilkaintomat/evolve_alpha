# Factor `a95cbf3b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ddc33197`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `d74874ac`

## Why this mutation
I am introducing a decay-linear smoothing mechanism to better capture recent information, as suggested by the insights, and refining the volatility-adjusted ensemble weights to dampen the high factor turnover observed. These changes preserve the strong momentum/reversal hybrid structure while improving the recency-weighted fitness components.

## Insights used
- strategy_mutation [beneficial] [high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- strategy_mutation [beneficial] [medium]: Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Replaced standard EMA smoothing with DECAYLINEAR for the final factor aggregation.** — Decay-linear weighting provides a more robust mechanism for prioritizing recent cross-sectional information compared to simple exponential windows, which is crucial for improving recency-weighted performance metrics.
2. **Reduced the smoothing window from 8 to 4 bars.** — Shortening the window increases responsiveness to rapid market shifts, helping to mitigate the observed high factor autocorrelation and turnover penalties.

