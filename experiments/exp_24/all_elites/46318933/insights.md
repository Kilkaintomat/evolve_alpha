# Factor `46318933` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5539680`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a440d1a6`

## Why this mutation
I am shifting the mechanism from a high-turnover spread-based signal to a more robust microstructure-pressure model using VWAP divergence, which has history of higher fitness. By incorporating Parkinson range volatility as a dynamic scaling factor and normalizing the signal with a non-linear log transform, I aim to dampen extreme liquidity noise while preserving the idiosyncratic alpha signal.

## Insights used
- The signal decay (15-day DECAYLINEAR) is too slow for microstructure anomalies, causing high churn (turnover_reg=0.109). Reduce the smoothing window or switch to a faster decay to improve signal responsiveness.
- Introduce a new mechanism: use VWAP to Close price ratio. This captures potential slippage and execution pressure, which is more robust than simple High/Low ratios.
- The model uses REGBETA on the signal itself. This is mathematically incorrect for neutralizing beta risk. Apply the residualization to the pricing returns before ranking, using the orthogonal complement approach.

## Concrete changes from the parent
1. **Replaced the spread-based signal (High/Low) with a VWAP-divergence anomaly ((Close - VWAP) / Close), creating a direct measure of execution pressure.** — High/Low spreads are noisy and sensitive. VWAP divergence better captures order-flow exhaustion, which is a structural microstructure anomaly that persists across regimes.
2. **Implemented residual return calculation using REGBETA on raw returns before signal construction, rather than neutralizing the final factor.** — Neutralizing the final alpha signal often strips away the core signal structure. Neutralizing the underlying return series preserves the signal's information while removing systemic beta components.
3. **Added Parkinson range volatility scaling (log(H/L)^2) and a 10-day EMA decay smoothing.** — Parkinson range volatility is a robust, range-based proxy for the intraday volatility regime. Smoothing with a faster EMA (10-day) reduces the raw signal churn compared to the previous 15-day linear decay.

