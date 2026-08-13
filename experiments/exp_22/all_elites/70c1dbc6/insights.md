# Factor `70c1dbc6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a73163fe`; explore=`eb622c68`; inspirations=`2121848d`, `999d9ee1`

## Why this mutation
The factor suffers from excessive autocorrelation (0.996) and a stale 60-day smoothing window, which kills responsiveness to recent alpha. I am introducing a dual-horizon approach by blending a short-term 5-day reversal component with the existing trend, while replacing the rigid binary FX-regime multiplier with a smooth tanh function to improve signal stability.

## Insights used
- The factor has extreme autocorrelation (0.996) and relies on slow DECAYLINEAR smoothing (60 bars). Current fitness is penalized by turnover regularity. Reduce smoothing window to improve responsiveness to residual alpha.
- The momentum component uses usd_regime as a binary multiplier. This is prone to regime-flip noise. Replace binary SIGN with a continuous, smoother indicator like tanh(usd_trend) to reduce signal flickering.
- Add a short-term (5-day) reversal component to complement the 60-day trend following for better RankIC.

## Concrete changes from the parent
1. **Replaced binary regime conditioning with a continuous activation function; specifically used `np.tanh(10 * usd_trend)` instead of `SIGN(usd_trend)`.** — Binary multipliers create sharp jumps in the factor signal during regime transitions, leading to unnecessary churn. A soft-thresholding tanh activation preserves the directional bias while smoothing the transition, improving signal consistency.
2. **Integrated a multi-horizon signal blend; added a 5-bar reversal component (`-ZSCORE(DELTA(ret, 5))`) to the existing 60-bar trend.** — Combining medium-term trending behavior with short-term mean reversion captures distinct alpha sources that are typically decorrelated. This improves RankIC by addressing both over-extension and momentum persistence.
3. **Reduced the primary smoothing window from 60 bars to 20 bars; applied `DECAYLINEAR(..., 20)`.** — A 60-bar window is too sluggish for capturing transient residual alpha, leading to the observed 0.996 autocorrelation. A 20-bar window balances responsiveness to new information with sufficient noise suppression.

