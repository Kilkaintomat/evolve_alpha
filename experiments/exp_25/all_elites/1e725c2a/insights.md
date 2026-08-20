# Factor `1e725c2a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9de92bd4`; explore=`fcb9c4cf`; inspirations=`8253c0c7`, `9c2184e4`

## Why this mutation
I integrated a structural liquidity-price pressure proxy (VWAP-close gap) with a macro-conditional trend filter (Brent oil) to create a multi-factor mechanism that addresses the identified redundant momentum issue and the low IC of pure price-volume correlation. This approach reduces turnover by smoothing the combined signal and leverages established behavioral anomalies while maintaining distinctiveness from existing style library anchors.

## Insights used
- Factor ignores intraday price pressure. Incorporate VWAP-to-close deviation or abnormal volume (volume / rolling mean volume) to capture liquidity-based anomalies distinct from standard price momentum.
- Factor signal_turnover_ann is 83.3, causing a turnover_reg of 0.208, which significantly hurts the fitness score. Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- Current signal is a simple 20-day momentum. Introduce a structural macro-condition by multiplying the signal by the trend of USDRUB or Brent to capture regime-dependent performance.

## Concrete changes from the parent
1. **Implemented a liquidity-based price pressure indicator using the normalized VWAP-to-close deviation, smoothed via exponential moving average to reduce turnover.** — Moving from pure price momentum to microstructure indicators like VWAP deviation reduces style correlation with standard momentum and captures liquidity-related anomalies. EMA smoothing directly addresses the high turnover penalty observed in the parent strategy.
2. **Added a macro-regime interaction term by scaling the liquidity signal with the trend of Brent oil prices.** — Incorporating exogenous macro context like Brent oil prices differentiates the signal from pure price-volume strategies, making the mechanism robust to different market regimes.

