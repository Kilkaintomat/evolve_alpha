# Factor `1602e83d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3a45e369`; explore=`78946d69`; inspirations=`543d3c15`, `970285e6`

## Why this mutation
I integrated a liquidity-sensitive Amihud-style reversal to replace the saturated momentum engine while incorporating overnight gap metrics to exploit intraday microstructure anomalies. This hybrid approach addresses style crowding (style_max_corr) and improves performance consistency (Martin ratio) by filtering out high-volatility, low-informativeness regimes.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (TS_RANK on close) is a high-correlation momentum style clone (style_max_corr=0.925). Must transition to microstructure/volume-price interaction to reduce style crowding.
- [mechanism_expansion][beneficial][high]: Integrate volume data (e.g., turnover, VWAP residuals) as the current price-only factor is saturated. Use CORR(adj_close, volume) to capture liquidity-based pressure.
- [mechanism_expansion][beneficial][medium]: Introduce overnight gap metrics (log(open/close.shift(1))) to exploit intraday microstructure anomalies, separate from the primary low-frequency trend signal.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted reversal engine using Amihud-style price-volume correlation and microstructure gap signals.** — Replacing simple momentum with price-volume interaction reduces style crowding and captures liquidity-based pressure, which is less saturated than raw price trends.
2. **Normalized factor signals by a volatility proxy (Parkinson range) and applied decay-linear smoothing.** — Reducing signal noise and ensuring volatility-adjusted consistency improves the Martin ratio and reduces unnecessary turnover.

