# Factor `84e6fb8b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ddc33197`; explore=`275ce19e`; inspirations=`17461277`, `773a55ab`

## Why this mutation
Increased signal persistence by applying a 10-day decay to the final ranking to address excessive turnover, while replacing the 63-day Parkinson volatility dampener with a more responsive 21-day window to improve regime sensitivity. These changes directly mitigate the identified high-turnover/low-persistence issue while sharpening the signal's reaction to short-term market idiosyncratic shocks.

## Insights used
- [turnover_optimization][harmful][high]
- [signal_decay][turnover_optimization][medium]
- [risk_control][rigid][medium]

## Concrete changes from the parent
1. **Introduced a 10-day DECAYLINEAR smoothing operator on the final alpha signal.** — High turnover (205.0) heavily penalized previous iterations; smoothing the output forces cross-sectional rank stability, reducing trading costs and regularizer impact while preserving directional edge.
2. **Reduced Parkinson volatility dampener lookback from 63 to 21 days.** — The 63-day window was too slow to capture recent risk spikes; shortening it allows the factor to quickly downweight names during bursts of intraday volatility, improving risk-adjusted returns.

