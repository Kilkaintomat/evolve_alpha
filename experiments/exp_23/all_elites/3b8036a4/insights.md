# Factor `3b8036a4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7ca59a4`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
The signal suffers from high turnover and sensitivity to liquidity-regime shocks. I am introducing a turnover-relative spread component and dynamic liquidity-threshold gating while simultaneously shortening the smoothing window to improve responsiveness and decrease autocorrelation.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the Corwin-Schultz EMA spread proxy with a turnover-relative spread metric (Spread / Median(Turnover, 60)).** — Microstructure friction is best measured relative to liquidity flow. Using a turnover-normalized spread ensures we capture true transaction-cost drag rather than noise.
2. **Implemented dynamic liquidity gating using a 252-day trailing percentile for the Amihud-relative ratio.** — Static liquidity thresholds fail in a changing market. A dynamic percentile gate adapts to structural shifts in market-wide liquidity.
3. **Reduced final smoothing EMA window from 5 to 3 bars.** — Decreasing the smoothing window directly addresses the high lag (34.4 bars) and factor autocorrelation (0.911), improving signal reactivity to regime shifts.

