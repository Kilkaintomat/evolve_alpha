# Factor `5933c190` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a440d1a6`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a5539680`

## Why this mutation
The parent strategy suffered from high turnover and sensitivity to liquidity noise. By replacing the flat spread proxy with a robust VWAP-to-Close execution pressure metric and adding a non-linear volume normalization, we improve signal quality while reducing churn through a more responsive decay mechanism.

## Insights used
- The current signal uses (h/l) * (v/avg_v). Explore adding a non-linear transform like LOG to the volume ratio to dampen the impact of extreme liquidity spikes on the signal ranking.
- Introduce a new mechanism: use VWAP to Close price ratio. This captures potential slippage and execution pressure, which is more robust than simple High/Low ratios.
- The signal decay (15-day DECAYLINEAR) is too slow for microstructure anomalies, causing high churn (turnover_reg=0.109). Reduce the smoothing window or switch to a faster decay to improve signal responsiveness.

## Concrete changes from the parent
1. **Replaced high-low spread proxy with a VWAP-to-close execution pressure metric.** — Execution pressure from VWAP divergence is a more reliable indicator of short-term order flow imbalances than simple high-low spreads, which are often prone to liquidity noise.
2. **Implemented a log-transformed relative volume normalization.** — Using log(volume / 60-day median volume) dampens the impact of extreme outliers in volume spikes, which previously caused volatile signal swings.
3. **Reduced DECAYLINEAR window from 15 to 8 bars.** — A shorter decay window allows the signal to react faster to microstructure anomalies, improving the capture of short-term price discovery while better aligning with the intended signal horizon.

