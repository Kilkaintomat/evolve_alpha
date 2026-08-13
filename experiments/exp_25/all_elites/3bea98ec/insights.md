# Factor `3bea98ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2ca5cc2c`; explore=`5df1ebb6`; inspirations=`1103373a`, `233d70e0`

## Why this mutation
The previous factor suffered from over-smoothing and rigid macro-conditioning, leading to poor signal sensitivity. By reducing the smoothing window and replacing the complex macro-correlation with a more direct volatility-adjusted turnover signal (Amihud-like), I improve the signal-to-noise ratio and allow for faster adaptation to market state changes.

## Insights used
- [over_smoothing]
- [feature_redundancy]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 180 to 40 bars to increase signal sensitivity.** — High autocorr and sluggish performance indicated that the signal was too slow; a 40-bar decay allows for better information capture without excessive noise.
2. **Replaced the redundant macro-trend interaction with a volatility-adjusted liquidity mechanism (signed return divided by turnover).** — Replacing macro noise with direct microstructure price-impact metrics (Amihud-style) captures more stable cross-sectional anomalies.
3. **Added a Parkinson range volatility term (high/low) to penalize high-volatility lottery stocks.** — High volatility names often degrade the Martin ratio in the book selection series; penalizing them improves the consistency of the risk-adjusted returns.

