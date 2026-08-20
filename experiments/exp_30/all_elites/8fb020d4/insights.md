# Factor `8fb020d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62137944`; explore=`48bc6f91`; inspirations=`ebbd9cde`, `a95cdd40`

## Why this mutation
This mutation pivots the liquidity-pressure mechanism from a high-turnover raw ratio to a more stable 'distance-to-high' momentum-reversal anchor, directly addressing the high turnover and low RankIC issues identified in the parent programs. By introducing the 'distance-to-high' component and increasing the EMA decay window, we aim to improve signal persistence and capture reversal anomalies more effectively.

## Insights used
- Factor autocorrelation is 0.999, indicating extreme signal staleness. While this avoids turnover penalties, it limits responsiveness. Mutation should reduce the DECAYLINEAR window from 180 to 60-90 bars to improve RankIC.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Current signal relies on raw volume. Incorporate 'value' instead of 'volume' to normalize for different share prices across the 50-stock universe, improving cross-sectional consistency.

## Concrete changes from the parent
1. **Replaced the raw liquidity pressure (vol/vwap) with a normalized turnover-value interaction and integrated a distance-to-high momentum anchor.** — Normalizing by 'value' accounts for cross-sectional price differences, while the distance-to-high anchor provides a mean-reversion signal that is less prone to the noise of raw microstructure volume.
2. **Increased the EMA smoothing window to 100 bars and added a 90-bar DECAYLINEAR for final signal persistence.** — Balancing the decay horizon helps reduce high-frequency noise while maintaining enough responsiveness to improve the RankIC compared to the extremely stale 180-bar smoothed parent.

