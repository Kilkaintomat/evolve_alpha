# Factor `83f6a281` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`27333dbc`; explore=`a3f841dd`; inspirations=`c13bf00c`, `ea750b00`

## Why this mutation
The current factor suffers from high signal turnover due to an overly responsive 8-bar decay and volatile intraday range components. I am introducing a more robust Parkinson-range volatility measure and scaling the signal with a macro-tilt (Brent trend) to lower style correlation and neutralize risk during volatile regimes, preserving responsiveness while reducing noise.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.901) combined with high annual turnover (48.8) indicates conflicting signals. Reduce DECAYLINEAR window or dampen sentiment volatility to improve responsiveness without excessive trading churn.
- [mechanism_selection][beneficial][high]: Style_max_corr (0.757) is high. The current composite relies on standard momentum and reversal. Introduce an exogenous macro-tilt, such as sensitivity to USDRUB or Brent trends, to lower style correlation.
- [parameter_tuning][fragile][medium]: The inverse volatility weighting uses TS_STD(c, 20). Replacing this with a more robust range-based volatility measure like Parkinson range (high/low) may stabilize the composite signal weightings when prices gap.

## Concrete changes from the parent
1. **Replaced standard time-series volatility with Parkinson range-based volatility normalization.** — Parkinson volatility uses high/low extremes, providing a more robust estimate of daily price range than close-to-close standard deviation, especially during overnight gaps. This stabilizes the signal weighting when price action is noisy.
2. **Incorporated a Brent crude trend-based macro tilt multiplier.** — Multiplying the composite signal by the sign of the 60-day Brent trend helps align the cross-sectional ranking with the current macro regime, which reduces correlation to pure idiosyncratic momentum models.
3. **Adjusted signal decay window and smoothing.** — Increased the smoothing decay slightly to dampen transient noise and reduce signal churning, addressing the high factor_autocorr_raw and turnover penalty observed in the original lineage.

