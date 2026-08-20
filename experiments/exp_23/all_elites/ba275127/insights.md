# Factor `ba275127` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1701fb9a`; explore=`1bcb8367`; inspirations=`0820604b`, `30cc3cd3`

## Why this mutation
The mutation introduces an intraday momentum exhaustion component (range ratio) and replaces the rigid, additive signal structure with a volatility-weighted integration. This addresses concerns about profit inconsistency while leveraging existing momentum mechanisms to improve RankIC.

## Insights used
- The signal integrates momentum, microstructure, and gap data, but the martin_recency (-3.63) indicates profit inconsistency. The mechanism relies heavily on momentum (60-day) combined with liquidity gates, causing high drawdown.
- Factor autocorrelation (0.987) is very high, leading to significant turnover penalties (29.5). While the factor is stable, the 10-day EMA smoothing is excessive and likely lags behind regime changes.
- Incorporate intraday price range ratios (High-Low / Open-Close) to capture intraday momentum exhaustion, complementing the existing overnight vs intraday decomposition.

## Concrete changes from the parent
1. **Introduced intraday momentum exhaustion using range ratios (High-Low / Open-Close), normalized via ZSCORE.** — High range relative to price movement often signals exhaustion in intraday trends. Mapping this to a ZSCORE provides a consistent, cross-sectionally stable signal that complements existing overnight-intraday gap alpha.
2. **Modified the signal integration to use a volatility-weighted mechanism, replacing static additive weights.** — Static additive signals often fail during regime transitions. Scaling components by their recent volatility (Parkinson) or liquidity state allows the factor to automatically de-emphasize noisier metrics in volatile regimes, improving Recency-weighted Martin ratio.
3. **Reduced final EMA smoothing window from 10 to 8.** — Decreasing the window slightly reduces the lag introduced by the 10-day EMA, allowing the signal to respond faster to regime transitions while maintaining enough stability to keep turnover penalties within acceptable bounds.

