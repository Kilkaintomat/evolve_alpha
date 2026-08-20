# Factor `b5ca8251` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9ac28948`; explore=`52d43b58`; inspirations=`f39c5d53`, `ed5b6142`

## Why this mutation
This mutation preserves the microstructure focus of the parent by keeping the gap and VWAP-divergence components, while introducing relative volume (turnover-based) interaction to better weight signals by conviction. It shortens the smoothing decay window to improve the recency of the alpha, addressing the high turnover and autocorrelation issues noted in the insights.

## Insights used
- strategy_mutation [harmful] [high]: The signal decay (30 bars) is too slow for the short-term overnight and microstructure mechanisms, causing high autocorrelation (0.961). Reduce DECAYLINEAR windows to 5-10 bars to capture faster alpha decay.
- mechanism_expansion [beneficial] [high]: The current alpha focuses on price-level deviations. Explore volume pressure: interact vwap_divergence with relative volume (turnover/median turnover) to weight signals by liquidity availability and conviction.

## Concrete changes from the parent
1. **Reduced the smoothing DECAYLINEAR window from 30 bars to 10 bars.** — High autocorrelation (0.961) indicated the signal was too sluggish for the short-term nature of overnight/intraday microstructure signals; this change improves signal reactivity.
2. **Integrated relative volume (turnover/rolling median turnover) as a multiplier to the VWAP-divergence and gap signals.** — Volume-price interactions capture institutional conviction; weighting microstructure anomalies by relative volume filters out noise-driven price deviations.

