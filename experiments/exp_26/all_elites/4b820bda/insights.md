# Factor `4b820bda` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`dcc1fcb8`; inspirations=`db959d79`, `e30b4e25`

## Why this mutation
The current strategy suffers from excessive turnover and sensitivity to noise due to aggressive signal freshness (EMA 3). We implement a 'Consensus' filter using a 20-day sign-sum of returns to ensure momentum alignment, and transition the volatility dampener to a softer square-root rank decay to prevent aggressive exclusion of liquid names. These changes stabilize the signal while maintaining its capture of information diffusion.

## Insights used
- High turnover (100.4) significantly penalizes fitness. The current signal uses small windows (EMA 3) and volatile components. Replace noisy EMA smoothing with a slow moving average to improve autocorrelation.
- The volatility dampener 1/(1+RANK(vol)^2) is too aggressive. Use a softer sigmoid or square root decay on the rank to ensure high-volatility names aren't completely excluded from the cross-section.
- Current Martin ratio (-3.173) is poor. Add a 'trend consensus' filter (e.g., TS_SUM(SIGN(ret), 20)) to ensure the momentum component aligns with wider market breadth before taking positions.

## Concrete changes from the parent
1. **Introduced a trend consensus filter by summing the sign of daily returns over a 20-day window, used as a gate for momentum signals.** — Ensures that the momentum signal is only acted upon when the broader trend is consistent, which helps filter out noise-driven price spikes and improves rank-consistency.
2. **Softened the volatility dampener from an inverse-rank-squared to an inverse-rank-sqrt decay.** — Reduces the aggressiveness of the volatility filter to prevent unintended exclusion of medium-volatility names, improving coverage and reducing signal churn.
3. **Increased the final signal smoothing window from EMA(3) to EMA(10).** — Stabilizes the final rank, reducing the high turnover (currently ~100) and improving the autocorrelation towards the 0.9 target.

