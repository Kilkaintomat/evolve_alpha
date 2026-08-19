# Factor `e0a592bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`62137944`; inspirations=`ebbd9cde`, `0a53e439`

## Why this mutation
I am shifting the focus from the overly static, slow-moving signal toward a more responsive microstructure-aware mechanism. By reducing the DECAYLINEAR smoothing window to 90 bars and introducing an Amihud-style illiquidity filter, I aim to improve the RankIC while maintaining acceptable turnover.

## Insights used
- Factor autocorrelation is 0.999, indicating extreme signal staleness. While this avoids turnover penalties, it limits responsiveness. Mutation should reduce the DECAYLINEAR window from 180 to 60-90 bars to improve RankIC.
- The signal relies on liquid names (50 limit) but ignores turnover-volume interactions. Introduce an Amihud-style illiquidity measure (abs(ret)/value) to filter out names where liquidity pressure is purely noise.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 180 to 90 bars to increase signal responsiveness.** — High signal staleness (autocorr ~0.999) was preventing the capture of transient alpha. Shorter smoothing increases RankIC potential by allowing the signal to react to new information faster.
2. **Added an Amihud-style illiquidity filter (abs(ret)/value) to normalize the raw reversal signal.** — By weighting the signal by inverse illiquidity, we reduce the impact of price moves driven purely by low-volume noise, focusing the ranking on reliable liquidity-driven price anomalies.

