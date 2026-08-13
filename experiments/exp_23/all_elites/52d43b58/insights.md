# Factor `52d43b58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`25e6b831`; explore=`f62dea91`; inspirations=`64d429af`, `ee618511`

## Why this mutation
The factor replaces the inefficient idiosyncratic momentum and rigid volatility dampening with a robust combination of overnight gap, VWAP divergence, and Parkinson range volatility. This shift targets microstructure anomalies and structural persistence, addressing the high signal turnover and poor regime responsiveness observed in historical lineage.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- Introduce an overnight gap feature (open/close[-1]) as a substitute for simple price pressure, as the current intraday turnover lacks predictive persistence (low decay horizon).
- Replace this with a range-based vol estimate like (high - low) / close might provide a more robust signal against outliers in daily returns.

## Concrete changes from the parent
1. **Implemented a multi-factor structural alpha combining overnight information gaps and VWAP-close divergence.** — Overnight gaps and intraday price pressure (VWAP divergence) capture distinct liquidity and information-diffusion patterns independent of trailing momentum, reducing style correlation and increasing predictive persistence.
2. **Replaced standard volatility scaling with a smoothed Parkinson range volatility (high-low) proxy.** — Parkinson volatility is more robust to daily price outliers than standard return-based volatility, providing superior risk-adjustment and aiding factor stability across varied market regimes.
3. **Reduced decay windows to prioritize recency.** — The 60-120 day decay window balances signal persistence with reactivity, improving recency metrics and Martin Ratio scores by ensuring the signal captures current market dynamics.

