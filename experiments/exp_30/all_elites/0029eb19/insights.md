# Factor `0029eb19` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62137944`; explore=`a95cdd40`; inspirations=`ebbd9cde`, `48bc6f91`

## Why this mutation
I am combining the high-performing idiosyncratic reversal mechanism from the Parent 1 lineage with the liquidity-pressure insights suggested by the exploration of Parent 2. By replacing the high-churn TS_CORR with an Amihud-based liquidity measure and applying a decay-smoothed reversal signal, I expect to maintain the stability found in successful variants while adding a fresh cross-sectional factor based on microstructure.

## Insights used
- Factor autocorrelation is 0.999, indicating extreme signal staleness. While this avoids turnover penalties, it limits responsiveness. Mutation should reduce the DECAYLINEAR window from 180 to 60-90 bars to improve RankIC.
- Implement an Amihud illiquidity measure (abs(ret)/value) or volume-weighted price pressure (vwap vs close) to replace the current price-volume correlation.
- The overnight gap signal (op/c_lag1) is often noisy. Combine it with an intraday momentum term (close/open) to distinguish between overnight sentiment shifts and intraday liquidity-driven reversals.

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure (abs(ret)/value) to filter out noise, combined with an intraday momentum/overnight gap interaction.** — This replaces the high-churn price-volume correlation. It targets stock-specific liquidity and sentiment, leading to more robust alpha than simple price-volume correlations.
2. **Reduced the smoothing window from 180 to 90 bars while maintaining DECAYLINEAR persistence.** — This balances the need for low turnover (to minimize penalties) with the need for signal responsiveness to capture short-term intraday anomalies.

