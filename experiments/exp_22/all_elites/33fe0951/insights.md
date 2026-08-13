# Factor `33fe0951` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d824a586`; explore=`04c6c84b`; inspirations=`b37f8fc3`, `7ce8df27`

## Why this mutation
I am addressing the identified sluggishness (high factor_autocorr_raw) by replacing the slow 12-day EMA with a more responsive decay mechanism and integrating a VWAP-based price pressure indicator to better capture intraday microstructure frictions. This hybrid approach preserves the robust Amihud-based liquidity filtering while optimizing the signal's responsiveness to recent market regime changes.

## Insights used
- High factor_autocorr_raw (0.976) and high ic_decay_horizon_raw (32.8) suggest the signal is too sluggish, leading to poor recent performance indicated by negative martin_recency (-0.261).
- The negative martin_recency suggests poor consistency in recent regimes. Incorporate a cross-sectional volume-weighted price-pressure indicator (VWAP vs Close) to capture intraday execution friction.
- The 12-day EMA smoothing on the final rank likely contributes to the high autocorrelation. Reducing this smoothing window should improve responsiveness to recent market regime changes.

## Concrete changes from the parent
1. **Replaced the brittle 12-day EMA post-processing with a 5-day DECAYLINEAR to improve responsiveness to recent alpha.** — The previous EMA smoothing was too slow, leading to high autocorrelation and poor performance consistency (martin_recency). Reducing the smoothing window increases the signal's sensitivity to recent market regime shifts.
2. **Added a VWAP vs Close price pressure component to the raw alpha.** — Integrating intraday microstructure pressure allows the model to capture short-term execution anomalies, balancing the longer-term liquidity (Amihud) and trend components.
3. **Transitioned the USDRUB regime filter to a continuous tanh-scaled delta.** — Replacing a binary multiplier with a continuous function reduces the volatility of the factor during regime-flip points, preventing sharp, unnecessary changes in position sizing.

