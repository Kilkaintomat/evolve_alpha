# Factor `71924d18` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`868c33a9`; explore=`fabb53b6`; inspirations=`2f216b10`, `da4f5e5e`

## Why this mutation
The factor currently suffers from high churn and inadequate reactivity to microstructure signals (high autocorr, low IC). By replacing static long-window EMAs with a more dynamic combination of 5-day drift and volatility-adjusted gap reversals, we aim to improve both the information horizon and the risk-adjusted returns.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt by multiplying the factor by the sign of the USDRUB trend to adapt to FX-related volatility regimes common in MOEX.
- [threshold_tuning][beneficial][medium]: The factor currently misses short-term drift. Add a 5-day return component to capture short-term momentum.
- [strategy_mutation][beneficial][high]: The current alpha lacks a microstructure component. Add a 'price-vwap' spread: (close - vwap) / vwap.

## Concrete changes from the parent
1. **Introduced a short-term momentum component and a VWAP-based microstructure friction metric.** — Adding a 5-day return component helps capture short-term momentum that complements reversal signals, while the VWAP spread identifies institutional entry/exit pressure, making the factor more robust to MOEX-specific liquidity patterns.
2. **Applied a USDRUB-based macro regime filter to the final factor output.** — Multi-asset regimes (FX vs Equity) are critical for MOEX; scaling the factor by the sign of the USDRUB trend adapts the signal to regime-specific volatility shifts, improving consistency.

