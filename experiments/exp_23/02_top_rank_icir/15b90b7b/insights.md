# Factor `15b90b7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d0098c4`; explore=`a872e1c4`; inspirations=`eab36a15`, `5c6bfd11`

## Why this mutation
The current factor suffers from high turnover and sensitivity to noise due to rapid decay and global Z-scoring of volatility. I am switching the regime gating to a cross-sectional percentile rank to improve relative stability and increasing the final smoothing window to 21 bars to dampen signal noise, which should improve martin_recency.

## Insights used
- [strategy_mutation][beneficial][medium]: The Parkinson volatility gate (regime_gate) uses a global ZSCORE. This may penalize high-volatility stocks unfairly. Switch to a cross-sectional percentile rank to better capture relative volatility regimes.
- [strategy_mutation][beneficial][medium]: To address poor recent performance (martin_recency -3.212), replace the 10-day smoothing window with a 21-day window to reduce noise and prevent overfitting to short-term micro-trends.

## Concrete changes from the parent
1. **Replaced global ZSCORE-based volatility gating with a cross-sectional percentile ranking; specifically used RANK(vol_proxy) to derive regime_gate.** — Global ZSCORE gating penalizes high-volatility names regardless of their market context, whereas percentile ranking captures relative volatility, ensuring the factor remains robust across different regimes.
2. **Increased the final signal smoothing window from 10 bars to 21 bars; specifically updated DECAYLINEAR(..., 10) to DECAYLINEAR(..., 21).** — Expanding the smoothing window reduces sensitivity to micro-trend noise, which is expected to improve signal stability and martin_recency metrics by filtering out transient, low-conviction noise.

