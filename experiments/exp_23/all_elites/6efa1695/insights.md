# Factor `6efa1695` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e3cb5a34`; explore=`496ff073`; inspirations=`391cc1b6`, `b1ac8588`

## Why this mutation
The factor suffers from excessive turnover and brittle macro-conditioning. I am replacing the rigid 60-day USDRUB trend with a more robust intraday price pressure indicator (Close vs VWAP) while increasing the smoothing window to dampen churn, addressing the core fitness bottleneck.

## Insights used
- strategy_mutation[harmful][high]: Turnover is excessive (107.3) relative to the regularizer penalty, suppressing fitness. The current DECAYLINEAR(60) is insufficient for stability. Increase the smoothing window or implement a regime-switching floor.
- strategy_mutation[beneficial][high]: Integrate a new mechanism: Intraday price pressure indicator (close vs VWAP) to complement the existing volume ratio, focusing on microstructure frictions rather than just price-volume trends.

## Concrete changes from the parent
1. **Introduced a Close-to-VWAP microstructure indicator to target intraday price exhaustion.** — Comparing the closing price to the VWAP identifies intraday price pressure mismatches, which often precede mean reversion. This provides a structural signal independent of broader macro trends.
2. **Increased signal smoothing window and applied a ranking-based stabilization.** — Expanding the DECAYLINEAR window from 60 to 90 days reduces turnover and regularizer penalties. Using RANK as a final step ensures that the resulting signal remains robust to extreme volatility outliers.

