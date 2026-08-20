# Factor `2992e7b7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`84457208`; explore=`93006e8d`; inspirations=`b9e1567e`, `f5f70a89`

## Why this mutation
I am introducing a non-linear VWAP-to-Close deviation factor to dampen outliers and a faster decay process to address the signal turnover penalty. These changes specifically target the identified need for microstructure-informed signal stability and regime sensitivity.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (352.1) relative to its slow autocorrelation (0.939).
- [strategy_mutation][beneficial][high]: VWAP/Close divergence is a strong microstructure indicator but is currently linear. Introduce a non-linear transform (e.g., SIGNEDPOWER or rank-based mapping) to dampen outliers and improve cross-sectional stability.
- [threshold_tuning][fragile][medium]: Parkinson volatility normalization (H/L) is currently a 20-bar mean. This is static; consider using a shorter lookback or a decay-weighted volatility estimate to better capture rapid microstructure regime shifts.

## Concrete changes from the parent
1. **Implemented a SIGNEDPOWER transformation on the VWAP-Close divergence signal.** — Non-linear transformation dampens the impact of extreme price-VWAP outliers which are often transient noise rather than persistent alpha, leading to improved cross-sectional stability.
2. **Replaced static 20-bar Parkinson volatility with a 10-bar EMA.** — A shorter, exponentially-weighted lookback captures rapid shifts in microstructure volatility, allowing the signal normalization to adapt more quickly to changing market conditions.
3. **Reduced the DECAYLINEAR smoothing window to 30 bars.** — Shortening the smoothing window improves signal responsiveness to regime shifts and helps balance the turnover vs. persistence trade-off indicated by the current high signal turnover.

