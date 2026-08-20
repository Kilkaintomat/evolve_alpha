# Factor `1ed12cfa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71f25561`; explore=`ab78e288`; inspirations=`5537adcb`, `af17aed1`

## Why this mutation
The parent factor's high style correlation and excessive turnover were addressed by introducing an intraday volatility-scaled gap reversal and shortening the decay window for better regime sensitivity. These changes leverage microstructure signals while preserving the proven momentum and macro-gating mechanisms to improve risk-adjusted returns and diversity.

## Insights used
- Factor uses high-persistence DECAYLINEAR(20) resulting in 0.992 autocorr. While this reduces turnover, it leads to style crowding (0.814). Shift toward shorter decay windows or multi-frequency combinations to improve style diversity.
- Introduce an intraday/overnight gap reversal mechanism. The current gap component uses a static log-return; testing a volatility-scaled gap reversal could decrease correlation with existing momentum clusters.

## Concrete changes from the parent
1. **Implemented a volatility-scaled gap reversal mechanism by normalizing the overnight gap with a trailing range-based volatility measure.** — Standard gap signals often suffer from high noise; scaling by recent range-based volatility ensures the signal prioritizes meaningful price dislocations over overnight noise, reducing style crowding.
2. **Reduced DECAYLINEAR smoothing window from 20 to 12 bars.** — Shorter decay increases signal responsiveness to recent market regime shifts, aiming to break the 0.99 autocorr ceiling and improve rank information recency.

