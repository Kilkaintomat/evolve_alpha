# Factor `7d358d35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`70e7d9ce`; explore=`1a71c15c`; inspirations=`775f0ce7`, `acd4a731`

## Why this mutation
The current factor is too stable (autocorr 0.997), leading to high turnover penalties and poor adaptability. I introduced a shorter-term mean-reversion component and replaced the rigid Amihud gate with a volatility-weighted signal to reduce style correlation while maintaining liquidity sensitivity.

## Insights used
- Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.
- The liquidity_gate using Amihud suppresses signal too aggressively (style_max_corr 0.837). Replace this with a relative volume rank or volatility-weighted signal to reduce style correlation.

## Concrete changes from the parent
1. **Reduced decay window and introduced mean-reversion component (TS_RANK(ret, 5)).** — Shortening the decay window increases signal responsiveness, while adding a short-term mean reversion term captures intraday reversal anomalies overlooked by the previous momentum-heavy drift.
2. **Replaced rigid Amihud gate with Parkinson range volatility normalization.** — Replacing a threshold-based Amihud gate with a continuous volatility-weighting mechanism reduces style correlation and prevents signal suppression in volatile but liquid regimes.

