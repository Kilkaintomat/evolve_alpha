# Factor `35494060` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`2af1e80a`; inspirations=`1b718871`, `77c3943f`

## Why this mutation
I am preserving the multi-horizon residual trend structure (beneficial) while replacing the rigid, high-churn 15d EMA smoothing with a more responsive decay-based persistence mechanism. I have also replaced the global macro-regime tilt with a local, volatility-adjusted gap-momentum interaction to improve both Martin recency and signal responsiveness.

## Insights used
- The signal has high turnover (118.3) and high autocorr (0.814). The model relies heavily on momentum (40% weight). Introduce a slower, decay-based signal to reduce churn.
- Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance. Incorporate a volatility-adjustment based on Parkinson Range (High-Low) instead of just close-to-close returns.
- The gap factor (0.3 weight) is under-optimized relative to the residual trend signal. Experiment with increasing its weight or applying a non-linear transform to the gap before combining.

## Concrete changes from the parent
1. **Replaced the 15-day EMA final smoothing with a 20-day DECAYLINEAR decay process.** — Decay-based smoothing provides a more robust decay of information than an EMA, reducing signal noise and turnover while preserving the signal across a meaningful trading window.
2. **Shifted risk-scaling from a 252-day volatility window to a 60-day Parkinson-range volatility.** — Parkinson range volatility is more responsive to intraday microstructure regime shifts than close-to-close returns, directly addressing the negative Martin recency metric.

